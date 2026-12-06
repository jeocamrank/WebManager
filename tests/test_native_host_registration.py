import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


CHECK_SETUP = r"""
param([string]$ExistingPackage, [string]$NewPackage)
$ErrorActionPreference = 'Stop'
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class RegistryFixture {
    [DllImport("advapi32.dll")]
    public static extern int RegOverridePredefKey(IntPtr key, IntPtr replacement);
}
"@

$registry = [Microsoft.Win32.Registry]::CurrentUser
function Get-Registration([string]$Key) {
    $entry = $registry.OpenSubKey($Key)
    if ($null -eq $entry) { return $null }
    try { return $entry.GetValue('') }
    finally { $entry.Close() }
}

$fixtureKey = 'Software\WebManagerRegistrationTest-' + [guid]::NewGuid().ToString('N')
$fixture = $registry.CreateSubKey($fixtureKey)
$hkcu = [IntPtr](-2147483647)
try {
    $status = [RegistryFixture]::RegOverridePredefKey($hkcu, $fixture.Handle.DangerousGetHandle())
    if ($status -ne 0) { throw "Registry isolation failed ($status)." }

    $manifestDirectory = Join-Path $env:LOCALAPPDATA 'WebManager'
    $chromeKey = 'Software\Google\Chrome\NativeMessagingHosts\com.webmanager.bridge'
    $coccocKey = 'Software\CocCoc\Browser\NativeMessagingHosts\com.webmanager.bridge'
"""

CHECK_CONFLICT = r"""
    function Register-WithConflict {
        try { & $NewPackage -Browser Chrome,CocCoc | Out-Null }
        catch {
            if ($_ -notmatch 'different WebManager host') { throw }
            return
        }
        throw 'The conflicting Coccoc registration was accepted.'
    }

    & $ExistingPackage -Browser Chrome | Out-Null
    $manifestPath = Get-Registration $chromeKey
    $originalManifest = [IO.File]::ReadAllText($manifestPath)

    $otherManifest = Join-Path $env:LOCALAPPDATA 'other.json'
    $foreign = $registry.CreateSubKey($coccocKey)
    try { $foreign.SetValue('', $otherManifest) }
    finally { $foreign.Close() }

    Register-WithConflict
    if ([IO.File]::ReadAllText($manifestPath) -ne $originalManifest) {
        throw 'A rejected registration changed the existing Chrome manifest.'
    }
    if ((Get-Registration $chromeKey) -ne $manifestPath) {
        throw 'The existing Chrome registration changed.'
    }

    & $ExistingPackage -Browser Chrome -Unregister | Out-Null
    Register-WithConflict
    if ($null -ne (Get-Registration $chromeKey)) {
        throw 'A rejected registration left a new Chrome entry.'
    }
    if ((Get-Registration $coccocKey) -ne $otherManifest) {
        throw 'The conflicting Coccoc registration changed.'
    }
"""

CHECK_RELOCATION = r"""
    $originalHost = Join-Path (Split-Path -Parent $ExistingPackage) 'WebManagerHost\WebManagerHost.exe'
    $movedHost = Join-Path (Split-Path -Parent $NewPackage) 'WebManagerHost\WebManagerHost.exe'
    $legacyManifest = Join-Path $manifestDirectory 'native-host.json'
    $legacyDocument = @{ path = $originalHost } | ConvertTo-Json
    New-Item -Path $manifestDirectory -ItemType Directory -Force | Out-Null
    [IO.File]::WriteAllText($legacyManifest, $legacyDocument)
    foreach ($key in @($chromeKey, $coccocKey)) {
        $entry = $registry.CreateSubKey($key)
        try { $entry.SetValue('', $legacyManifest) }
        finally { $entry.Close() }
    }

    & $NewPackage -Browser Chrome | Out-Null
    $chromeManifest = Get-Registration $chromeKey
    if ($chromeManifest -eq $legacyManifest -or (Get-Content -Raw -LiteralPath $chromeManifest | ConvertFrom-Json).path -ne $movedHost) {
        throw 'Chrome did not migrate to the relocated host.'
    }
    if ((Get-Registration $coccocKey) -ne $legacyManifest -or [IO.File]::ReadAllText($legacyManifest) -ne $legacyDocument) {
        throw 'Relocating Chrome changed the legacy Coccoc registration.'
    }

    & $ExistingPackage -Browser CocCoc | Out-Null
    $coccocManifest = Get-Registration $coccocKey
    & $ExistingPackage -Browser Chrome | Out-Null
    & $NewPackage -Browser Chrome | Out-Null
    if ($coccocManifest -eq $chromeManifest -or $coccocManifest -eq $legacyManifest) {
        throw 'The browsers still share their manifest.'
    }
    if ((Get-Content -Raw -LiteralPath $chromeManifest | ConvertFrom-Json).path -ne $movedHost) {
        throw 'The existing Chrome manifest was not updated.'
    }
    if ((Get-Content -Raw -LiteralPath $coccocManifest | ConvertFrom-Json).path -ne $originalHost) {
        throw 'Updating Chrome retargeted Coccoc.'
    }
    & $NewPackage -Browser Chrome -Unregister | Out-Null
    if ((Get-Registration $coccocKey) -ne $coccocManifest -or $null -ne (Get-Registration $chromeKey)) {
        throw 'Unregistering Chrome affected the wrong browser.'
    }
"""

CHECK_CLEANUP = r"""
} finally {
    $status = [RegistryFixture]::RegOverridePredefKey($hkcu, [IntPtr]::Zero)
    $fixture.Close()
    if ($status -ne 0) { throw "Registry restoration failed ($status)." }
    $registry.DeleteSubKeyTree($fixtureKey, $false)
}
"""


@unittest.skipUnless(sys.platform == "win32", "Windows native host registration")
class NativeHostRegistrationTests(unittest.TestCase):
    def test_conflict_leaves_manifest_and_registry_unchanged(self):
        self.check_registration(CHECK_CONFLICT)

    def test_relocation_keeps_other_browser_on_original_host(self):
        self.check_registration(CHECK_RELOCATION)

    def check_registration(self, body):
        source = Path(__file__).resolve().parents[1] / "packaging" / "register-native-host.ps1"
        with tempfile.TemporaryDirectory(prefix="webmanager-registration-") as directory:
            root = Path(directory)
            packages = []
            for name in ("Existing portable", "New portable"):
                package = root / name
                host = package / "WebManagerHost"
                host.mkdir(parents=True)
                (host / "WebManagerHost.exe").touch()
                packages.append(shutil.copy(source, package))

            check = root / "check.ps1"
            check.write_text(CHECK_SETUP + body + CHECK_CLEANUP, encoding="ascii")
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-File", str(check), *packages],
                env={**os.environ, "LOCALAPPDATA": str(root / "Local App Data")},
                capture_output=True,
                text=True,
                errors="replace",
                timeout=25,
            )
            self.assertEqual(result.returncode, 0, result.stderr or result.stdout)

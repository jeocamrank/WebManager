param(
    [ValidateSet('Chrome', 'CocCoc')]
    [string[]]$Browser = @('Chrome'),
    [switch]$Unregister
)

$ErrorActionPreference = 'Stop'
$hostName = 'com.webmanager.bridge'
$roots = @{
    Chrome = 'Software\Google\Chrome\NativeMessagingHosts'
    CocCoc = 'Software\CocCoc\Browser\NativeMessagingHosts'
}
$manifestDirectory = Join-Path $env:LOCALAPPDATA 'WebManager'
$legacyManifest = Join-Path $manifestDirectory 'native-host.json'
$registry = [Microsoft.Win32.Registry]::CurrentUser

function Write-HostManifest([string]$Path, [string]$Document) {
    $temporary = "$Path.$([guid]::NewGuid().ToString('N')).tmp"
    try {
        [IO.File]::WriteAllText($temporary, $Document, [Text.UTF8Encoding]::new($false))
        if ([IO.File]::Exists($Path)) {
            [IO.File]::Replace($temporary, $Path, [NullString]::Value)
        } else {
            [IO.File]::Move($temporary, $Path)
        }
    } finally {
        [IO.File]::Delete($temporary)
    }
}

$registrations = foreach ($target in ($Browser | Select-Object -Unique)) {
    $key = "$($roots[$target])\$hostName"
    $manifestPath = Join-Path $manifestDirectory "native-host-$($target.ToLowerInvariant()).json"
    $existing = $registry.OpenSubKey($key)
    $previousManifest = $null
    if ($null -ne $existing) {
        try { $previousManifest = $existing.GetValue('') }
        finally { $existing.Close() }
    }
    [pscustomobject]@{
        Browser = $target
        Key = $key
        ManifestPath = $manifestPath
        PreviousManifest = $previousManifest
        Owned = $previousManifest -eq $manifestPath -or $previousManifest -eq $legacyManifest
    }
}

if (-not $Unregister) {
    $hostBinary = Join-Path $PSScriptRoot 'WebManagerHost\WebManagerHost.exe'
    if (-not (Test-Path -LiteralPath $hostBinary -PathType Leaf)) {
        throw 'Run this script next to the packaged WebManagerHost directory.'
    }
    foreach ($registration in $registrations) {
        if ($registration.PreviousManifest -and -not $registration.Owned) {
            throw "A different WebManager host is already registered for $($registration.Browser)."
        }
    }
    New-Item -Path $manifestDirectory -ItemType Directory -Force | Out-Null
    $manifest = @{
        name = $hostName
        description = 'WebManager desktop bridge'
        path = $hostBinary
        type = 'stdio'
        allowed_origins = @('chrome-extension://ebjoodjinplifnbmkhgipepldobhemao/')
    } | ConvertTo-Json
}

foreach ($registration in $registrations) {
    if ($Unregister) {
        if ($registration.Owned) {
            $registry.DeleteSubKey($registration.Key, $false)
            Write-Output "Unregistered WebManager for $($registration.Browser)."
        }
    } else {
        Write-HostManifest -Path $registration.ManifestPath -Document $manifest
        $writableKey = $registry.CreateSubKey($registration.Key)
        try { $writableKey.SetValue('', $registration.ManifestPath, [Microsoft.Win32.RegistryValueKind]::String) }
        finally { $writableKey.Close() }
        Write-Output "Registered WebManager for $($registration.Browser)."
    }
}

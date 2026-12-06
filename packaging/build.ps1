$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Create the project virtual environment and install .[build] first.'
}

$release = Join-Path $projectRoot 'dist\WebManagerPortable'
Push-Location $projectRoot
try {
    $options = @('--noconfirm', '--onedir', '--distpath', $release, '--workpath', 'build\pyinstaller', '--specpath', 'build')
    $idleScene = '{0}:webmanager/ui/assets' -f (Join-Path $projectRoot 'src\webmanager\ui\assets\pixel-lake.png')
    & $python -m PyInstaller @options --add-data $idleScene --windowed --name WebManager packaging\desktop.py
    if ($LASTEXITCODE -ne 0) { throw 'Desktop build failed.' }
    & $python -m PyInstaller @options --console --name WebManagerHost packaging\native_host.py
    if ($LASTEXITCODE -ne 0) { throw 'Native host build failed.' }

    $extensionDir = Join-Path $release 'extension'
    New-Item -ItemType Directory -Path $extensionDir -Force | Out-Null
    foreach ($file in @('manifest.json', 'background.js', 'popup.html', 'popup.js')) {
        Copy-Item -LiteralPath (Join-Path 'extension' $file) -Destination $extensionDir -Force
    }
    Copy-Item -LiteralPath 'packaging\register-native-host.ps1' -Destination $release -Force
    Copy-Item -LiteralPath @('README.md', 'PLAN.md', 'IMPLEMENTATION_PLAN.md') -Destination $release -Force
    $docsDir = Join-Path $release 'docs'
    New-Item -ItemType Directory -Path $docsDir -Force | Out-Null
    Copy-Item -LiteralPath 'docs\windows-test-results.md' -Destination $docsDir -Force
} finally {
    Pop-Location
}

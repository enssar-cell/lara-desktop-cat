# Builds Lara.exe: dist\Lara\Lara.exe (one folder) and dist\Lara-YYYYMMDD.zip to share.
# Usage (in the project folder):  powershell -ExecutionPolicy Bypass -File tools\build.ps1
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$py = Join-Path $root ".venv\Scripts\python.exe"
$assets = Join-Path $root "assets"
$icon = Join-Path $assets "cat.ico"
$src = Join-Path $root "src"

New-Item -ItemType Directory -Force (Join-Path $root "build") | Out-Null
$ErrorActionPreference = "Continue"   # PyInstaller writes its log to stderr
& $py -m PyInstaller --noconfirm --clean --noconsole --onedir `
    --name Lara `
    --icon "$icon" `
    --add-data "$assets;assets" `
    --paths "$src" `
    --exclude-module PySide6.QtWebEngineCore `
    --exclude-module PySide6.QtWebEngineWidgets `
    --exclude-module PySide6.QtPdf `
    --exclude-module pytest `
    --distpath (Join-Path $root "dist") --workpath (Join-Path $root "build") `
    --specpath (Join-Path $root "build") `
    (Join-Path $root "run.py") 2>&1 | Out-File -Encoding utf8 (Join-Path $root "build\pyinstaller.log")
if ($LASTEXITCODE -ne 0) { Write-Error "PyInstaller failed ($LASTEXITCODE), see build\pyinstaller.log"; exit 1 }

$zip = Join-Path $root ("dist\Lara-" + (Get-Date -Format "yyyyMMdd") + ".zip")
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path (Join-Path $root "dist\Lara") -DestinationPath $zip
$mb = [math]::Round((Get-Item $zip).Length / 1MB, 1)
Write-Host "Ready: dist\Lara\Lara.exe and $zip ($mb MB)"

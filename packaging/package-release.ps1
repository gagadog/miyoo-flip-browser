<#
.SYNOPSIS
  Build a Miyoo Flip browser SD-card zip from an installed App/QtBrowser folder.

.EXAMPLE
  .\package-release.ps1 -AppDir E:\App\QtBrowser -OutZip ..\MiyooFlip-Browser-SD.zip
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$AppDir,

    [string]$OutZip = "MiyooFlip-Browser-SD.zip"
)

$ErrorActionPreference = "Stop"
$AppDir = (Resolve-Path $AppDir).Path
$Repo = Split-Path $PSScriptRoot -Parent
if ([IO.Path]::IsPathRooted($OutZip)) {
    $OutZip = [IO.Path]::GetFullPath($OutZip)
} else {
    $OutZip = [IO.Path]::GetFullPath((Join-Path (Get-Location) $OutZip))
}

if (-not (Test-Path (Join-Path $AppDir "runtime\pyqt5"))) {
    throw "runtime\pyqt5 not found in $AppDir"
}
if (-not (Test-Path (Join-Path $Repo "qtbrowser\settings.example.json"))) {
    throw "qtbrowser\settings.example.json not found"
}

$stage = Join-Path ([IO.Path]::GetTempPath()) ("miyoo-browser-" + [guid]::NewGuid().ToString("N"))
$appOut = Join-Path $stage "App\QtBrowser"
$emuOut = Join-Path $stage "Emu\HTML"
$romOut = Join-Path $stage "Roms\HTML"
New-Item -ItemType Directory -Force -Path $appOut, $emuOut, $romOut | Out-Null

try {
    # Runtime files only (skip home cache, qtwebbrowser, logs)
    foreach ($name in @(
        "app.py", "launcher.py", "launch.sh", "pyqt-launch.sh",
        "config.json", "icon.png", "input.map", "pinyin.json"
    )) {
        Copy-Item (Join-Path $AppDir $name) (Join-Path $appOut $name) -Force
    }
    Copy-Item (Join-Path $AppDir "bin") (Join-Path $appOut "bin") -Recurse -Force
    Copy-Item (Join-Path $AppDir "runtime") (Join-Path $appOut "runtime") -Recurse -Force

    # Clean settings
    Copy-Item (Join-Path $Repo "qtbrowser\settings.example.json") (Join-Path $appOut "settings.json") -Force

    # Emu category
    Copy-Item (Join-Path $Repo "qtbrowser\emu\HTML\*") $emuOut -Force

    # Local HTML sample
    Copy-Item (Join-Path $PSScriptRoot "Roms\HTML\index.html") $romOut -Force

    # Root readme
    Copy-Item (Join-Path $PSScriptRoot "SD-README.txt") (Join-Path $stage "README.txt") -Force

    if (Test-Path $OutZip) { Remove-Item $OutZip -Force }
    tar -a -c -f $OutZip -C $stage App Emu Roms README.txt

    $zipItem = Get-Item $OutZip
    "OK: $($zipItem.FullName)"
    "Size: {0:N1} MB" -f ($zipItem.Length / 1MB)
    "SHA256: $((Get-FileHash $OutZip -Algorithm SHA256).Hash)"
}
finally {
    Remove-Item $stage -Recurse -Force -ErrorAction SilentlyContinue
}

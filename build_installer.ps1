$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".\dist\PFS-M-MEDIA-TOOLS.exe")) {
    throw "Eseguibile non trovato. Esegui prima build_windows.ps1."
}

$compiler = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (-not (Test-Path $compiler)) {
    $compiler = "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
}
if (-not (Test-Path $compiler)) {
    throw "Inno Setup 6 non trovato. Installa Inno Setup e riprova."
}

& $compiler ".\installer\PFSMMediaTools.iss"
Write-Host "Installer creato in dist-installer\PFS-M-MEDIA-TOOLS-Setup-1.4.0.exe"

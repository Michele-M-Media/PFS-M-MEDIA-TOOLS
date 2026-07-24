$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$Log = Join-Path $PSScriptRoot "build_windows.log"
"PFS-M-MEDIA TOOLS Windows build log`nStarted: $(Get-Date -Format o)" | Set-Content -LiteralPath $Log -Encoding utf8

function Write-Step([string]$Text) {
    Write-Host $Text -ForegroundColor Cyan
}

function Invoke-Logged {
    param(
        [Parameter(Mandatory)] [string]$FilePath,
        [Parameter(Mandatory)] [string[]]$Arguments
    )

    & $FilePath @Arguments 2>&1 | Tee-Object -FilePath $Log -Append
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed with exit code $LASTEXITCODE: $FilePath $($Arguments -join ' ')"
    }
}

try {
    if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
        throw "Python Launcher (py.exe) was not found. Install Python 3.12 x64 from python.org."
    }

    $PythonVersion = $null
    foreach ($Candidate in @("3.12", "3.13", "3.11", "3.14")) {
        & py "-$Candidate" -c "import sys" *> $null
        if ($LASTEXITCODE -eq 0) {
            $PythonVersion = $Candidate
            break
        }
    }
    if (-not $PythonVersion) {
        throw "No supported Python runtime was found. Recommended: Python 3.12 x64. Run 'py --list'."
    }

    Write-Step "[1/6] Using Python $PythonVersion"
    Invoke-Logged py @("-$PythonVersion", "--version")

    Write-Step "[2/6] Creating a clean virtual environment"
    Remove-Item -LiteralPath ".venv-build" -Recurse -Force -ErrorAction SilentlyContinue
    Invoke-Logged py @("-$PythonVersion", "-m", "venv", ".venv-build")

    $Python = Join-Path $PSScriptRoot ".venv-build\Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $Python)) {
        throw "The virtual-environment Python executable was not created."
    }

    Write-Step "[3/6] Installing build dependencies"
    Invoke-Logged $Python @("-m", "pip", "install", "--upgrade", "pip", "setuptools", "wheel")
    Invoke-Logged $Python @("-m", "pip", "install", ".[build]")

    Write-Step "[4/6] Running application tests"
    Invoke-Logged $Python @("-m", "pytest", "tests\studio")

    Write-Step "[5/6] Building PFS-M-MEDIA-TOOLS.exe"
    Remove-Item -LiteralPath "build", "dist" -Recurse -Force -ErrorAction SilentlyContinue
    Invoke-Logged $Python @("-m", "PyInstaller", "--noconfirm", "--clean", "PFSMMediaTools.spec")

    $Exe = Join-Path $PSScriptRoot "dist\PFS-M-MEDIA-TOOLS.exe"
    if (-not (Test-Path -LiteralPath $Exe)) {
        throw "PyInstaller completed but the EXE was not found at $Exe"
    }

    Write-Step "[6/6] Build completed successfully"
    $Size = (Get-Item -LiteralPath $Exe).Length
    Write-Host "EXE: $Exe" -ForegroundColor Green
    Write-Host "Size: $Size bytes"
    "Completed successfully: $(Get-Date -Format o)`nEXE: $Exe`nSize: $Size bytes" | Add-Content -LiteralPath $Log
}
catch {
    "FAILED: $(Get-Date -Format o)`n$($_.Exception.Message)" | Add-Content -LiteralPath $Log
    Write-Host "BUILD FAILED: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Detailed log: $Log" -ForegroundColor Yellow
    if (Test-Path -LiteralPath $Log) {
        Write-Host "`nLast 25 log lines:" -ForegroundColor Yellow
        Get-Content -LiteralPath $Log -Tail 25
    }
    exit 1
}

@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "LOG=%CD%\build_windows.log"
>"%LOG%" echo PFS-M-MEDIA TOOLS Windows build log
>>"%LOG%" echo Started: %DATE% %TIME%

echo ==============================================
echo PFS-M-MEDIA TOOLS - Windows EXE build
echo ==============================================
echo Build log: %LOG%
echo.

where py >nul 2>nul
if errorlevel 1 goto :no_launcher

set "PYVER="
for %%V in (3.12 3.13 3.11 3.14) do (
  if not defined PYVER (
    py -%%V -c "import sys; print(sys.version)" >nul 2>nul
    if not errorlevel 1 set "PYVER=%%V"
  )
)
if not defined PYVER goto :no_python

echo [1/6] Using Python %PYVER%
py -%PYVER% --version
py -%PYVER% --version >>"%LOG%" 2>&1

if exist ".venv-build" (
  echo [2/6] Removing the previous build environment...
  rmdir /s /q ".venv-build" >>"%LOG%" 2>&1
  if exist ".venv-build" goto :venv_remove_failed
) else (
  echo [2/6] Preparing a clean build environment...
)

py -%PYVER% -m venv .venv-build >>"%LOG%" 2>&1
if errorlevel 1 goto :venv_failed
set "PYTHON=%CD%\.venv-build\Scripts\python.exe"
if not exist "%PYTHON%" goto :venv_failed

echo [3/6] Installing build dependencies...
"%PYTHON%" -m pip install --upgrade pip setuptools wheel >>"%LOG%" 2>&1
if errorlevel 1 goto :dependency_failed
"%PYTHON%" -m pip install ".[build]" >>"%LOG%" 2>&1
if errorlevel 1 goto :dependency_failed

echo [4/6] Running application tests...
"%PYTHON%" -m pytest tests\studio >>"%LOG%" 2>&1
if errorlevel 1 goto :tests_failed

echo [5/6] Building PFS-M-MEDIA-TOOLS.exe...
if exist "build" rmdir /s /q "build" >>"%LOG%" 2>&1
if exist "dist" rmdir /s /q "dist" >>"%LOG%" 2>&1
"%PYTHON%" -m PyInstaller --noconfirm --clean PFSMMediaTools.spec >>"%LOG%" 2>&1
if errorlevel 1 goto :pyinstaller_failed

if not exist "dist\PFS-M-MEDIA-TOOLS.exe" goto :missing_exe

echo [6/6] Build completed successfully.
echo.
echo EXE created at:
echo %CD%\dist\PFS-M-MEDIA-TOOLS.exe
echo.
for %%F in ("dist\PFS-M-MEDIA-TOOLS.exe") do echo Size: %%~zF bytes
>>"%LOG%" echo Completed successfully: %DATE% %TIME%
exit /b 0

:no_launcher
echo ERROR: Python Launcher ^(py.exe^) was not found.
echo Install a 64-bit Python version from python.org and enable the launcher.
goto :failed

:no_python
echo ERROR: No supported 64-bit Python runtime was found.
echo Recommended: Python 3.12 x64. Supported build candidates: 3.11, 3.12, 3.13, 3.14.
echo Run: py --list
goto :failed

:venv_remove_failed
echo ERROR: Cannot remove .venv-build. Close programs using that folder and retry.
goto :failed

:venv_failed
echo ERROR: The virtual build environment could not be created.
goto :failed

:dependency_failed
echo ERROR: Build dependencies could not be installed.
goto :failed

:tests_failed
echo ERROR: The PFS-M-MEDIA TOOLS tests failed. The EXE was not built.
goto :failed

:pyinstaller_failed
echo ERROR: PyInstaller failed. The EXE was not built.
goto :failed

:missing_exe
echo ERROR: PyInstaller finished but dist\PFS-M-MEDIA-TOOLS.exe was not found.
goto :failed

:failed
echo.
echo Read the detailed log here:
echo %LOG%
echo.
echo Last 25 log lines:
powershell -NoProfile -Command "if (Test-Path -LiteralPath '%LOG%') { Get-Content -LiteralPath '%LOG%' -Tail 25 }"
>>"%LOG%" echo Failed: %DATE% %TIME%
exit /b 1

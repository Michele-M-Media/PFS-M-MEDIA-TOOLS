# Correzione build Windows — PFS-M-MEDIA TOOLS 1.3.1

La versione 1.2 eseguiva i test con `pytest`, ma non installava `pytest` nelle dipendenze di build. Su un ambiente virtuale nuovo la compilazione si interrompeva quindi prima di PyInstaller.

## Procedura

Aprire PowerShell nella cartella del progetto ed eseguire:

```powershell
Remove-Item -Recurse -Force .venv-build, build, dist -ErrorAction SilentlyContinue
.\build_windows.bat
```

Lo script seleziona automaticamente una versione Python supportata, preferendo Python 3.12, e scrive tutti i dettagli in:

```text
build_windows.log
```

In caso di successo l'eseguibile è:

```text
dist\PFS-M-MEDIA-TOOLS.exe
```

## Compilazione manuale

```powershell
py -3.12 -m venv .venv-build
.\.venv-build\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
.\.venv-build\Scripts\python.exe -m pip install ".[build]"
.\.venv-build\Scripts\python.exe -m pytest tests\studio
.\.venv-build\Scripts\python.exe -m PyInstaller --noconfirm --clean PFSMMediaTools.spec
Test-Path .\dist\PFS-M-MEDIA-TOOLS.exe
```

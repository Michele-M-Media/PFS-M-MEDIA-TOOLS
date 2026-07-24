# PFS-M-MEDIA TOOLS 1.4.0 — Smart Workflow

**PFS-M-MEDIA TOOLS** is a lightweight Windows desktop application built around **MkPFS 0.0.9** for creating, verifying, inspecting, and extracting PFS, PFSC, and exFAT images.

The interface deliberately keeps source, destination, and **Start** visible while technical controls remain inside the collapsed **Advanced options** section. It uses native Tk/ttk controls with no transparency, animated backgrounds, or heavy visual effects.

## Version 1.4.0 highlights

- automatic detection of files, folders, and `.exfat` images;
- automatic selection of Folder → `.ffpfsc` or File → `.ffpfsc`;
- automatic destination suggestion;
- ready-made PS5, PS4, Balanced, Fast, Maximum compression, and No compression presets;
- preflight checks for source availability, write permissions, and free space;
- existing-output protection through a numbered name or `.bak` backup;
- completion summary with output size, verification result, folder opening, and path copying;
- one-click verification after creation;
- optional `.sha256` sidecar generation;
- safe queue pausing, duration, path copying, and job retry;
- automatic removal of incomplete outputs after failure or cancellation;
- compact progress handling that avoids log flooding;
- Windows completion-state and `cp1252` Unicode fixes.

## Recommended workflow

1. Open **Create**.
2. Select **Choose file** or **Choose folder**.
3. Review the suggested destination.
4. Click **Start**.

Most users do not need to open **Advanced options**.

## Optional SHA-256

When enabled, the application creates:

```text
filename.ffpfsc.sha256
```

The checksum is calculated after conversion and may take additional time for very large files.

## Languages

English is the default, authoritative, and fallback language. Eighteen complete bundled catalogues contain **221 strings** each. External packs can be placed in:

```text
%APPDATA%\PFS-M-MEDIA-TOOLS\locales
```

## Build the Windows executable

Python 3.12 x64 is recommended. From the extracted project folder run:

```powershell
.\build_windows.bat
```

Output:

```text
dist\PFS-M-MEDIA-TOOLS.exe
```

Detailed output is written to `build_windows.log`.

## Optional installer

After building the EXE and installing Inno Setup 6:

```powershell
.\build_installer.ps1
```

Output:

```text
dist-installer\PFS-M-MEDIA-TOOLS-Setup-1.4.0.exe
```

## Run from source

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m mkpfs_studio
```

## License

PFS-M-MEDIA TOOLS incorporates and modifies MkPFS and is distributed under GPL-3.0. See `LICENSE` and `NOTICE.md`. Use the software only with content and systems for which you have the required authorization.

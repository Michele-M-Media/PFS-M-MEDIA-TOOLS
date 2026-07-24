# Changelog

## 1.4.0 — Smart Workflow

- Added automatic source detection and destination suggestions.
- Added PS5, PS4, Balanced, Fast, Maximum compression, and No compression presets.
- Added write-permission and conservative free-space preflight checks.
- Added safe existing-output handling with numbered filenames or `.bak` backups.
- Added a clear completion summary with open-folder, copy-path, and verify-again actions.
- Added optional SHA-256 sidecar generation.
- Added safe queue pause/resume, duration, copy-path, and retry actions.
- Added automatic cleanup of newly created partial outputs after failure or cancellation.
- Preserved the flat, lightweight Tk/ttk interface and compact progress handling.

## 1.3.1 — Windows completion-state and Unicode fix

- Prevented a Windows `cp1252` `UnicodeEncodeError` after successful pack/verify operations.
- Forced UTF-8-safe, ASCII-icon CLI output for GUI subprocesses.
- Replaced the literal celebration emoji with the logging helper fallback.
- Coalesced repetitive progress output so the final job state appears immediately.
- Reduced queue/log UI load during large single-file jobs.

## 1.3.0 — PFS-M-MEDIA TOOLS lightweight interface

- Adopted the final product name **PFS-M-MEDIA TOOLS** across the window, EXE, installer, metadata, build scripts, and documentation.
- Added the supplied metallic `M` logo as the application logo and multi-resolution Windows icon.
- Replaced the tab-heavy shell with a flat six-item sidebar and direct page navigation.
- Made Create the default startup page so the essential workflow is immediately available.
- Added a simple Home page with direct access to create, extract, verify, and inspect operations.
- Reduced the main creation workflow to source, destination, package type, Start, and Add to queue.
- Moved technical creation settings into an Advanced options section that is closed by default.
- Added a compact live summary, recent-job list, and log preview.
- Added a top-bar language selector and quick-help dialog.
- Kept the UI on standard Tk/ttk controls with flat colors and no transparency, glow, animated backgrounds, or extra GUI framework dependency.
- Disabled UPX in the default PyInstaller build for faster, more reliable startup and fewer antivirus false positives.
- Migrated legacy settings and history from `%APPDATA%\PFSStudio` into `%APPDATA%\PFS-M-MEDIA-TOOLS` on first launch.
- Expanded all 18 bundled catalogues and the language-pack template to 173 strings.

## 1.2.1 — Windows build reliability fix

- Added pytest to the Windows build dependencies so a clean build no longer stops before PyInstaller.
- Added automatic stable Python selection with Python 3.12 preferred.
- Added a persistent `build_windows.log` with the exact failure stage and the last log lines.
- Added explicit cleanup of stale `build`, `dist`, and `.venv-build` directories.
- Added verification that the expected EXE actually exists before reporting success.
- Removed the need to activate the virtual environment manually.

## 1.2.0 — Extensible world-language system

- Kept English as the default, authoritative, and fallback language.
- Moved translations from Python source into standalone UTF-8 JSON catalogues.
- Added 18 complete bundled language catalogues, each covering all 147 application strings.
- Added English, Italian, Spanish, French, German, Brazilian Portuguese, Dutch, Polish, Russian, Ukrainian, Turkish, Simplified Chinese, Traditional Chinese, Japanese, Korean, Arabic, Hindi, and Indonesian.
- Added BCP-47-aware language normalization and common Windows locale aliases.
- Added native and English language names in the selector.
- Added user-installed language packs from `%APPDATA%\PFSStudio\locales` with automatic English fallback.
- Added a reusable language-pack template and command-line catalogue validator.
- Added catalogue completeness and format-placeholder compatibility tests.
- Included every JSON catalogue in Python wheels and PyInstaller Windows builds.
- Widened the language selector for long native language names.

## 1.1.0 — Multilingual interface

- Made English the default, canonical, and fallback language.
- Added the complete Italian interface catalogue.
- Added a persistent language selector under Settings.
- Added immediate language switching without restarting the application.
- Preserved form values, selected tab, queue, selected job, and logs during a language switch.
- Localized validation errors, job titles, runner preflight messages, and job statuses.
- Replaced localized enum values with stable language-neutral job status identifiers.
- Added migration for history created by PFS-M-MEDIA TOOLS 1.0 with Italian status values.

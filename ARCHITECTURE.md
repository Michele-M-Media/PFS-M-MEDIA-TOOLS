# PFS-M-MEDIA TOOLS architecture

## Process model

The desktop process owns only forms, persistent state, the queue and log rendering. Work is performed by a child process launched through the frozen executable itself:

```text
PFS-M-MEDIA-TOOLS.exe --cli <MkPFS arguments>
```

The same path works from source through:

```text
python -m mkpfs_studio --cli <MkPFS arguments>
```

This design gives the GUI cancellation, crash isolation and a single distributable.

## Modules

- `i18n.py`: canonical English catalogue, additional languages and English fallback.
- `commands.py`: converts UI state into validated MkPFS arguments and localizes validation errors/job titles.
- `models.py`: serializable jobs and language-neutral status identifiers, with migration for legacy localized history.
- `runner.py`: preflight, sequential queue, child-process lifecycle and progress parsing.
- `storage.py`: atomic JSON settings/history under the user profile.
- `app.py`: ttk presentation layer and UI event loop.
- `__main__.py`: frozen/source dispatch between GUI and CLI mode.

## Security boundaries

- EKPFS keys are never written to settings or history.
- Child arguments are passed as a list, not through a shell.
- Output parent folders are created only after validation.
- The user receives a compatibility warning before compressed raw-PFS creation.

## Internationalisation

English (`en`) is the canonical source and fallback language. Translation keys are stored in `mkpfs_studio/i18n.py`; every secondary catalogue must contain the same keys as English. The selected language is saved in `settings.json`. The desktop UI can rebuild itself at runtime after a language change while preserving form variables, queue state, selected job and logs.

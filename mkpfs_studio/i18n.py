"""Extensible internationalisation support for PFS-M-MEDIA TOOLS.

English is the authoritative source language, application default, and fallback.
Bundled catalogues live in ``mkpfs_studio/locales``. Additional JSON language
packs can be placed in ``%APPDATA%/PFS-M-MEDIA-TOOLS/locales`` on Windows (or the
platform-equivalent application data directory) without changing the program.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from string import Formatter
from typing import Any, Iterable

DEFAULT_LANGUAGE = "en"

# Common Windows / BCP-47 aliases. Exact bundled codes always take priority.
_LANGUAGE_ALIASES: dict[str, str] = {
    "en-us": "en",
    "en-gb": "en",
    "it-it": "it",
    "es-es": "es",
    "es-mx": "es",
    "fr-fr": "fr",
    "fr-ca": "fr",
    "de-de": "de",
    "nl-nl": "nl",
    "pl-pl": "pl",
    "ru-ru": "ru",
    "uk-ua": "uk",
    "tr-tr": "tr",
    "pt": "pt-BR",
    "pt-br": "pt-BR",
    "pt-pt": "pt-PT",
    "zh": "zh-Hans",
    "zh-cn": "zh-Hans",
    "zh-sg": "zh-Hans",
    "zh-hans": "zh-Hans",
    "zh-tw": "zh-Hant",
    "zh-hk": "zh-Hant",
    "zh-mo": "zh-Hant",
    "zh-hant": "zh-Hant",
    "ja-jp": "ja",
    "ko-kr": "ko",
    "ar-sa": "ar",
    "he-il": "he",
    "iw": "he",
    "hi-in": "hi",
    "id-id": "id",
    "in": "id",
}


def _platform_data_dir() -> Path:
    if os.name == "nt":
        root = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys_platform() == "darwin":
        root = Path.home() / "Library" / "Application Support"
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return root / "PFS-M-MEDIA-TOOLS"


def sys_platform() -> str:
    """Small indirection that keeps platform lookup easy to test."""

    import sys

    return sys.platform


def bundled_locale_dir() -> Path:
    return Path(__file__).resolve().parent / "locales"


def user_locale_dir() -> Path:
    return _platform_data_dir() / "locales"


def legacy_user_locale_dir() -> Path:
    return _platform_data_dir().parent / "PFSStudio" / "locales"


def _iter_catalogue_files(extra_dirs: Iterable[Path] = ()) -> Iterable[Path]:
    seen: set[Path] = set()
    for directory in (bundled_locale_dir(), legacy_user_locale_dir(), user_locale_dir(), *extra_dirs):
        try:
            resolved = directory.resolve()
        except OSError:
            resolved = directory
        if resolved in seen or not directory.is_dir():
            continue
        seen.add(resolved)
        yield from sorted(directory.glob("*.json"))


def _read_catalogue(path: Path) -> tuple[str, dict[str, str], dict[str, Any]] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None

    if not isinstance(payload, dict):
        return None
    metadata = payload.get("meta", {})
    strings = payload.get("strings", {})
    if not isinstance(metadata, dict) or not isinstance(strings, dict):
        return None

    code = str(metadata.get("code") or path.stem).strip()
    if not code:
        return None
    clean_strings = {str(key): str(value) for key, value in strings.items() if isinstance(key, str) and isinstance(value, str)}
    clean_metadata = dict(metadata)
    clean_metadata["code"] = code
    clean_metadata.setdefault("name", code)
    clean_metadata.setdefault("native_name", clean_metadata["name"])
    clean_metadata.setdefault("direction", "ltr")
    return code, clean_strings, clean_metadata


def load_catalogues(extra_dirs: Iterable[Path] = ()) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, Any]]]:
    """Load bundled and user language packs.

    User catalogues are loaded after bundled ones, so a user can improve or
    replace a bundled translation while English remains the fallback.
    """

    translations: dict[str, dict[str, str]] = {}
    metadata: dict[str, dict[str, Any]] = {}
    for path in _iter_catalogue_files(extra_dirs):
        loaded = _read_catalogue(path)
        if loaded is None:
            continue
        code, strings, meta = loaded
        if code in translations:
            translations[code].update(strings)
            metadata[code].update(meta)
        else:
            translations[code] = strings
            metadata[code] = meta

    if DEFAULT_LANGUAGE not in translations:
        raise RuntimeError("The authoritative English language catalogue is missing.")
    return translations, metadata


TRANSLATIONS, LANGUAGE_METADATA = load_catalogues()


def _display_name(code: str) -> str:
    meta = LANGUAGE_METADATA.get(code, {})
    native = str(meta.get("native_name", code)).strip()
    english = str(meta.get("name", native)).strip()
    return native if native.casefold() == english.casefold() else f"{native} — {english}"


LANGUAGE_NAMES: dict[str, str] = {
    code: _display_name(code)
    for code in sorted(TRANSLATIONS, key=lambda item: _display_name(item).casefold())
}


def available_languages() -> tuple[tuple[str, str], ...]:
    """Return supported language codes and display names in UI order."""

    return tuple(LANGUAGE_NAMES.items())


def language_code_from_name(display_name: str) -> str:
    """Resolve a language chooser label back to its stable code."""

    return next((code for code, name in LANGUAGE_NAMES.items() if name == display_name), DEFAULT_LANGUAGE)


def normalize_language(language: str | None) -> str:
    """Return a supported BCP-47-like code, falling back to English."""

    if not language:
        return DEFAULT_LANGUAGE
    raw = str(language).strip().replace("_", "-")
    if raw in TRANSLATIONS:
        return raw

    casefold_map = {code.casefold(): code for code in TRANSLATIONS}
    folded = raw.casefold()
    if folded in casefold_map:
        return casefold_map[folded]

    alias = _LANGUAGE_ALIASES.get(folded)
    if alias and alias in TRANSLATIONS:
        return alias

    primary = folded.split("-", 1)[0]
    if primary in casefold_map:
        return casefold_map[primary]
    alias = _LANGUAGE_ALIASES.get(primary)
    return alias if alias in TRANSLATIONS else DEFAULT_LANGUAGE


def translate(key: str, language: str = DEFAULT_LANGUAGE, **values: Any) -> str:
    """Translate *key* and format it with *values*.

    Every missing translation falls back to authoritative English. A missing
    English key returns the key itself so catalogue mistakes remain visible.
    """

    code = normalize_language(language)
    template = TRANSLATIONS.get(code, {}).get(key) or TRANSLATIONS[DEFAULT_LANGUAGE].get(key, key)
    try:
        return template.format(**values)
    except (KeyError, ValueError):
        return template


def format_fields(template: str) -> set[str]:
    """Return format placeholder names used by a catalogue value."""

    fields: set[str] = set()
    for _, field_name, _, _ in Formatter().parse(template):
        if field_name:
            fields.add(field_name.split("!", 1)[0].split(":", 1)[0])
    return fields


def catalogue_coverage(language: str) -> float:
    """Return translated-key coverage relative to English, from 0.0 to 1.0."""

    code = normalize_language(language)
    english_keys = set(TRANSLATIONS[DEFAULT_LANGUAGE])
    if not english_keys:
        return 1.0
    return len(english_keys & set(TRANSLATIONS.get(code, {}))) / len(english_keys)

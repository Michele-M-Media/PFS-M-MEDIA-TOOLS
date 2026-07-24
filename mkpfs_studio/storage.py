"""Persistent settings and history storage."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

APP_NAME = "PFS-M-MEDIA-TOOLS"
LEGACY_APP_NAME = "PFSStudio"


def app_data_dir() -> Path:
    if os.name == "nt":
        root = Path(os.environ.get("APPDATA", Path.home()))
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    path = root / APP_NAME
    legacy = root / LEGACY_APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    # Preserve existing PFS Studio preferences/history on the first renamed run.
    for filename in ("settings.json", "history.json"):
        target = path / filename
        old = legacy / filename
        if not target.exists() and old.is_file():
            try:
                target.write_bytes(old.read_bytes())
            except OSError:
                pass
    return path


def _read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return default


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def load_settings() -> dict[str, Any]:
    defaults: dict[str, Any] = {
        "language": "en",
        "temp_folder": "",
        "default_preset": "ps5_recommended",
        "default_version": "PS5",
        "default_block_size": "auto",
        "default_compression_level": 9,
        "default_cpu_count": 0,
        "verify_after_pack": True,
        "generate_sha256": False,
        "show_completion_dialog": True,
        "theme": "dark",
        "history_limit": 100,
    }
    stored = _read_json(app_data_dir() / "settings.json", {})
    if isinstance(stored, dict):
        defaults.update(stored)
    return defaults


def save_settings(settings: dict[str, Any]) -> None:
    _write_json(app_data_dir() / "settings.json", settings)


def load_history() -> list[dict[str, Any]]:
    data = _read_json(app_data_dir() / "history.json", [])
    return data if isinstance(data, list) else []


def save_history(history: list[dict[str, Any]], limit: int = 100) -> None:
    _write_json(app_data_dir() / "history.json", history[-max(1, limit) :])

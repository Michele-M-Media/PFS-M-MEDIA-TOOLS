"""Smart, lightweight workflow helpers for the desktop UI."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class SourceDetection:
    """Result of inspecting a selected source path without reading its contents."""

    kind: str
    pack_mode: str
    suggested_suffix: str
    description_key: str


PRESETS: dict[str, dict[str, Any]] = {
    "ps5_recommended": {
        "version": "PS5",
        "block_size": "auto",
        "compression_level": 6,
        "cpu_count": 0,
        "compress": True,
        "verify": True,
    },
    "ps4_recommended": {
        "version": "PS4",
        "block_size": "auto",
        "compression_level": 6,
        "cpu_count": 0,
        "compress": True,
        "verify": True,
    },
    "balanced": {
        "version": "PS5",
        "block_size": "auto",
        "compression_level": 6,
        "cpu_count": 0,
        "compress": True,
        "verify": True,
    },
    "fast": {
        "version": "PS5",
        "block_size": "auto",
        "compression_level": 1,
        "cpu_count": 0,
        "compress": True,
        "verify": True,
    },
    "maximum": {
        "version": "PS5",
        "block_size": "auto-fit",
        "compression_level": 9,
        "cpu_count": 0,
        "compress": True,
        "verify": True,
    },
    "no_compression": {
        "version": "PS5",
        "block_size": "auto",
        "compression_level": 0,
        "cpu_count": 0,
        "compress": False,
        "verify": True,
    },
}


def detect_source(path: str | Path) -> SourceDetection:
    """Infer the safest creation mode from a path using only cheap metadata."""

    source = Path(path).expanduser()
    if source.is_dir():
        return SourceDetection("folder", "folder", ".ffpfsc", "smart.detected_folder")

    suffix = source.suffix.casefold()
    if suffix == ".exfat":
        return SourceDetection("exfat_file", "file", ".ffpfsc", "smart.detected_exfat_file")
    if suffix in {".ffpfs", ".ffpfsc", ".pfs", ".dat", ".bin", ".ffpkg"}:
        return SourceDetection("image_file", "file", ".ffpfsc", "smart.detected_image_file")
    return SourceDetection("file", "file", ".ffpfsc", "smart.detected_file")


def suggested_output(source: str | Path, mode: str, raw: bool = False) -> Path:
    """Return a destination beside *source* with the correct extension."""

    path = Path(source).expanduser()
    suffix = ".exfat" if mode == "exfat" else (".ffpfs" if raw else ".ffpfsc")
    base = path.stem if path.is_file() or mode == "file" else path.name
    return path.parent / f"{base}{suffix}"


def unique_output_path(path: str | Path) -> Path:
    """Return *path* or a numbered non-existing sibling without touching disk."""

    candidate = Path(path)
    if not candidate.exists():
        return candidate
    stem = candidate.stem
    suffix = candidate.suffix
    for index in range(1, 10_000):
        numbered = candidate.with_name(f"{stem} ({index}){suffix}")
        if not numbered.exists():
            return numbered
    raise RuntimeError("Could not find an available output filename.")


def apply_preset(key: str) -> dict[str, Any]:
    """Return a copy of a stable preset, falling back to balanced."""

    return dict(PRESETS.get(key, PRESETS["balanced"]))

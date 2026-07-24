"""Validate a PFS-M-MEDIA TOOLS JSON language pack against authoritative English."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from string import Formatter


def fields(text: str) -> set[str]:
    return {name.split("!", 1)[0].split(":", 1)[0] for _, name, _, _ in Formatter().parse(text) if name}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path, help="JSON language pack to validate")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    english = json.loads((root / "mkpfs_studio" / "locales" / "en.json").read_text(encoding="utf-8"))["strings"]
    payload = json.loads(args.pack.read_text(encoding="utf-8"))
    metadata = payload.get("meta")
    strings = payload.get("strings")
    errors: list[str] = []
    if not isinstance(metadata, dict) or not metadata.get("code"):
        errors.append("meta.code is required")
    if not isinstance(strings, dict):
        errors.append("strings must be a JSON object")
        strings = {}
    missing = sorted(set(english) - set(strings))
    extra = sorted(set(strings) - set(english))
    if missing:
        errors.append(f"missing {len(missing)} keys: {', '.join(missing)}")
    if extra:
        errors.append(f"unknown {len(extra)} keys: {', '.join(extra)}")
    for key in sorted(set(english) & set(strings)):
        if not isinstance(strings[key], str):
            errors.append(f"{key}: value must be a string")
        elif fields(strings[key]) != fields(english[key]):
            errors.append(f"{key}: placeholders must be {sorted(fields(english[key]))}")
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"OK: {args.pack} is a complete PFS-M-MEDIA TOOLS language pack ({len(english)} strings).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

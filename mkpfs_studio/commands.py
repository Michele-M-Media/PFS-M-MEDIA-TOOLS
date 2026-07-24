"""Validated construction of MkPFS command-line arguments."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .i18n import DEFAULT_LANGUAGE, normalize_language, translate

_HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")


class CommandError(ValueError):
    """Raised when the UI form cannot be converted into a valid command."""


def _language(values: dict[str, Any]) -> str:
    return normalize_language(str(values.get("language", DEFAULT_LANGUAGE)))


def _required_path(value: str, label_key: str, language: str) -> Path:
    value = value.strip().strip('"')
    if not value:
        raise CommandError(translate("error.required", language, label=translate(label_key, language)))
    return Path(value).expanduser()


def _validate_key(key: str, language: str) -> None:
    if key and not _HEX64.fullmatch(key.strip()):
        raise CommandError(translate("error.key_hex64", language))


def _append_pack_options(argv: list[str], values: dict[str, Any], *, folder: bool, language: str) -> None:
    if not values.get("compress", True):
        argv.append("--no-compress")
    argv.extend(["--block-size", str(values.get("block_size", "auto"))])
    argv.extend(["--version", str(values.get("version", "PS5"))])
    argv.extend(["--inode-bits", str(values.get("inode_bits", 32))])
    argv.extend(["--compression-level", str(values.get("compression_level", 9))])
    argv.extend(["--cpu-count", str(values.get("cpu_count", 0))])
    argv.extend(["--threshold-gain", str(values.get("threshold_gain", 0))])
    argv.extend(["--max-compressed-ratio", str(values.get("max_compressed_ratio", 100))])
    argv.extend(["--min-compress-size", str(values.get("min_compress_size", 0))])

    if values.get("case_sensitive"):
        argv.append("--case-sensitive")
    if values.get("signed"):
        argv.append("--signed")
    if values.get("encrypted"):
        argv.append("--encrypted")
    key = str(values.get("ekpfs_key", "")).strip()
    _validate_key(key, language)
    if key:
        argv.extend(["--ekpfs-key", key])
    temp_folder = str(values.get("temp_folder", "")).strip()
    if temp_folder:
        argv.extend(["--temp-folder", temp_folder])
    if values.get("verbose"):
        argv.append("--verbose")
    if values.get("dry_run"):
        argv.append("--dry-run")
    if values.get("verify", True):
        argv.append("--verify")
    if values.get("skip_verification"):
        argv.append("--skip-verification")
    if folder and values.get("require_game_files"):
        argv.append("--require-game-files")


def build_pack(values: dict[str, Any]) -> tuple[str, list[str], str, str]:
    language = _language(values)
    mode = str(values.get("mode", "folder"))
    source = _required_path(str(values.get("source", "")), "field.source", language)
    output = _required_path(str(values.get("output", "")), "field.destination", language)
    if source.resolve(strict=False) == output.resolve(strict=False):
        raise CommandError(translate("error.same_path", language))

    if mode == "folder":
        if source.exists() and not source.is_dir():
            raise CommandError(translate("error.source_folder", language))
        argv = ["pack", "folder", str(source), str(output)]
        _append_pack_options(argv, values, folder=True, language=language)
        if values.get("raw"):
            argv.append("--raw")
        if not values.get("ampr_index", True):
            argv.append("--no-ampr-index")
        title = translate("job.pack_folder", language)
    elif mode == "file":
        if source.exists() and not source.is_file():
            raise CommandError(translate("error.source_file", language))
        argv = ["pack", "file", str(source), str(output)]
        _append_pack_options(argv, values, folder=False, language=language)
        if values.get("use_spool"):
            argv.append("--use-spool")
        if not values.get("rename_inner_image", True):
            argv.append("--no-rename-inner-image")
        title = translate("job.pack_file", language)
    elif mode == "exfat":
        if source.exists() and not source.is_dir():
            raise CommandError(translate("error.exfat_source_folder", language))
        argv = ["pack", "exfat", str(source), str(output), "--cluster-size", str(values.get("cluster_size", "auto"))]
        if values.get("overwrite"):
            argv.append("--overwrite")
        if values.get("verbose"):
            argv.append("--verbose")
        title = translate("job.pack_exfat", language)
    else:
        raise CommandError(translate("error.invalid_pack_mode", language))
    return title, argv, str(source), str(output)


def build_verify(values: dict[str, Any]) -> tuple[str, list[str], str, str]:
    language = _language(values)
    image = _required_path(str(values.get("image", "")), "field.image", language)
    argv = ["verify", str(image), "--format", str(values.get("format", "auto"))]
    source_dir = str(values.get("source_dir", "")).strip()
    source_file = str(values.get("source_file", "")).strip()
    if source_dir and source_file:
        raise CommandError(translate("error.verify_source_exclusive", language))
    if source_dir:
        argv.extend(["--source-dir", source_dir])
    if source_file:
        argv.extend(["--source-file", source_file])
    key = str(values.get("ekpfs_key", "")).strip()
    _validate_key(key, language)
    if key:
        argv.extend(["--ekpfs-key", key])
    if values.get("require_game_files"):
        argv.append("--require-game-files")
    return translate("job.verify", language), argv, str(image), ""


def build_analyze(values: dict[str, Any], operation: str) -> tuple[str, list[str], str, str]:
    language = _language(values)
    image = _required_path(str(values.get("image", "")), "field.image", language)
    key = str(values.get("ekpfs_key", "")).strip()
    _validate_key(key, language)
    if operation == "inspect":
        argv = ["inspect", str(image), "--format", str(values.get("output_format", "text"))]
        title = translate("job.inspect", language)
    elif operation == "tree":
        argv = ["tree", str(image), "--format", str(values.get("format", "auto"))]
        if values.get("deep"):
            argv.append("--deep")
        title = translate("job.tree", language)
    else:
        raise CommandError(translate("error.invalid_analyze_operation", language))
    if key:
        argv.extend(["--ekpfs-key", key])
    return title, argv, str(image), ""


def build_extract(values: dict[str, Any]) -> tuple[str, list[str], str, str]:
    language = _language(values)
    image = _required_path(str(values.get("image", "")), "field.image", language)
    output = _required_path(str(values.get("output", "")), "field.output_folder", language)
    argv = ["unpack", str(image), str(output), "--format", str(values.get("format", "auto"))]
    if values.get("overwrite"):
        argv.append("--overwrite")
    if values.get("deep"):
        argv.append("--deep")
    only = str(values.get("only", "")).strip()
    if only:
        for item in [part.strip() for part in only.split(";") if part.strip()]:
            argv.extend(["--only", item])
    key = str(values.get("ekpfs_key", "")).strip()
    _validate_key(key, language)
    if key:
        argv.extend(["--ekpfs-key", key])
    return translate("job.extract", language), argv, str(image), str(output)

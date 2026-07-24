from pathlib import Path

from mkpfs_studio.workflow import apply_preset, detect_source, suggested_output, unique_output_path


def test_detects_folder_and_file(tmp_path: Path) -> None:
    folder = tmp_path / "game"
    folder.mkdir()
    file = tmp_path / "app0.exfat"
    file.write_bytes(b"x")
    assert detect_source(folder).pack_mode == "folder"
    assert detect_source(file).pack_mode == "file"
    assert detect_source(file).kind == "exfat_file"


def test_suggested_output_uses_expected_suffix(tmp_path: Path) -> None:
    file = tmp_path / "app0.exfat"
    assert suggested_output(file, "file") == tmp_path / "app0.ffpfsc"
    assert suggested_output(tmp_path / "game", "folder", raw=True) == tmp_path / "game.ffpfs"


def test_unique_output_path_numbers_existing_file(tmp_path: Path) -> None:
    target = tmp_path / "game.ffpfsc"
    target.write_bytes(b"x")
    assert unique_output_path(target) == tmp_path / "game (1).ffpfsc"


def test_presets_are_copied_and_safe() -> None:
    preset = apply_preset("fast")
    assert preset["compression_level"] == 1
    preset["compression_level"] = 9
    assert apply_preset("fast")["compression_level"] == 1

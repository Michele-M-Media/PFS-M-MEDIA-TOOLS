from pathlib import Path

import pytest

from mkpfs_studio.commands import CommandError, build_analyze, build_extract, build_pack, build_verify


def test_pack_folder_command(tmp_path: Path) -> None:
    source = tmp_path / "game"
    source.mkdir()
    output = tmp_path / "game.ffpfsc"
    title, argv, src, dst = build_pack(
        {
            "mode": "folder",
            "source": str(source),
            "output": str(output),
            "version": "PS5",
            "block_size": "auto-fit",
            "compression_level": 7,
            "cpu_count": 0,
            "inode_bits": 32,
            "threshold_gain": 1,
            "max_compressed_ratio": 100,
            "min_compress_size": 0,
            "verify": True,
        }
    )
    assert title == "Create image from folder"
    assert argv[:4] == ["pack", "folder", str(source), str(output)]
    assert "--verify" in argv
    assert src == str(source)
    assert dst == str(output)


def test_pack_rejects_same_path(tmp_path: Path) -> None:
    source = tmp_path / "same"
    source.mkdir()
    with pytest.raises(CommandError):
        build_pack({"mode": "folder", "source": str(source), "output": str(source)})


def test_key_validation(tmp_path: Path) -> None:
    image = tmp_path / "x.ffpfs"
    with pytest.raises(CommandError):
        build_verify({"image": str(image), "ekpfs_key": "abc"})


def test_verify_source_is_mutually_exclusive(tmp_path: Path) -> None:
    with pytest.raises(CommandError):
        build_verify({"image": str(tmp_path / "x.ffpfs"), "source_dir": "a", "source_file": "b"})


def test_tree_deep_command(tmp_path: Path) -> None:
    _, argv, _, _ = build_analyze({"image": str(tmp_path / "x.ffpfsc"), "deep": True, "format": "auto"}, "tree")
    assert argv[:2] == ["tree", str(tmp_path / "x.ffpfsc")]
    assert "--deep" in argv


def test_extract_only_paths(tmp_path: Path) -> None:
    _, argv, _, _ = build_extract(
        {
            "image": str(tmp_path / "x.ffpfsc"),
            "output": str(tmp_path / "out"),
            "deep": True,
            "only": "sce_sys; eboot.bin",
        }
    )
    assert argv.count("--only") == 2


def test_commands_can_be_localized_to_italian(tmp_path: Path) -> None:
    source = tmp_path / "game"
    source.mkdir()
    title, _argv, _src, _dst = build_pack(
        {
            "mode": "folder",
            "source": str(source),
            "output": str(tmp_path / "game.ffpfsc"),
            "language": "it",
        }
    )
    assert title == "Crea immagine da cartella"


def test_validation_errors_default_to_english(tmp_path: Path) -> None:
    with pytest.raises(CommandError, match="required"):
        build_verify({"image": ""})

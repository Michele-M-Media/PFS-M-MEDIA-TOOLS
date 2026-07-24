from pathlib import Path

from mkpfs_studio import __version__
from mkpfs_studio.app import APP_EXE_NAME, APP_NAME
from mkpfs_studio.storage import APP_NAME as DATA_DIR_NAME


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def test_final_product_name_and_version() -> None:
    assert APP_NAME == "PFS-M-MEDIA TOOLS"
    assert APP_EXE_NAME == "PFS-M-MEDIA-TOOLS.exe"
    assert __version__ == "1.4.0"
    assert DATA_DIR_NAME == "PFS-M-MEDIA-TOOLS"


def test_brand_assets_exist() -> None:
    root = project_root()
    assert (root / "assets" / "images" / "icon.ico").is_file()
    assert (root / "mkpfs_studio" / "assets" / "icon.png").is_file()
    assert (root / "mkpfs_studio" / "assets" / "logo.png").is_file()


def test_windows_packaging_uses_final_name() -> None:
    root = project_root()
    spec = (root / "PFSMMediaTools.spec").read_text(encoding="utf-8")
    build = (root / "build_windows.bat").read_text(encoding="utf-8")
    installer = (root / "installer" / "PFSMMediaTools.iss").read_text(encoding="utf-8")
    assert 'name="PFS-M-MEDIA-TOOLS"' in spec
    assert "dist\\PFS-M-MEDIA-TOOLS.exe" in build
    assert '#define MyAppName "PFS-M-MEDIA TOOLS"' in installer
    assert '#define MyAppExeName "PFS-M-MEDIA-TOOLS.exe"' in installer

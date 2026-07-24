# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules

hiddenimports = collect_submodules("cryptography") + collect_submodules("zlib_ng")

a = Analysis(
    ["pfs_studio_launcher.py"],
    pathex=["."],
    binaries=[],
    datas=[
        ("mkpfs_studio/assets/icon.png", "mkpfs_studio/assets"),
        ("mkpfs_studio/assets/logo.png", "mkpfs_studio/assets"),
        ("mkpfs_studio/locales/*.json", "mkpfs_studio/locales"),
    ],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="PFS-M-MEDIA-TOOLS",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="assets/images/icon.ico",
    version="version_info.txt",
)

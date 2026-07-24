"""PyInstaller-safe launcher."""

from mkpfs_studio.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())

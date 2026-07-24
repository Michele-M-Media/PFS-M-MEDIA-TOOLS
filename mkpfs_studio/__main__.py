"""Application entry point for source runs and frozen executables."""

from __future__ import annotations

import multiprocessing
import sys


def main() -> int:
    multiprocessing.freeze_support()
    argv = sys.argv[1:]
    if argv and argv[0] == "--cli":
        from mkpfs.cli import main as cli_main

        return int(cli_main(argv[1:]))

    from .app import launch

    launch()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Entry point for the packaged app: the same as `01world-montage ui`, with no terminal window."""
import multiprocessing
import sys

from o1montage.cli import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    sys.exit(main(["ui"] + sys.argv[1:]))

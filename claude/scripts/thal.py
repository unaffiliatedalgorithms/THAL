#!/usr/bin/env python3
"""THAL. Claude Code calls `thal.py hook`; by hand: `status`, `notebook [n]`, `rounds [n]`. The work is done in hearth/."""
import sys

sys.dont_write_bytecode = True
from hearth.cli import main

if __name__ == "__main__":
    main(sys.argv[1:])

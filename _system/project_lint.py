#!/usr/bin/env python3
"""Deprecated alias (v4.0.0, removed in v4.1.0). The project and presentation checks live in wikitools/zones.py.

Running this file runs `python3 _system/lint.py --zone projects`; use `--zone presentations` for talks.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikitools.zones import ProjectLint, PROJECT_TITLES, section_table, plain  # noqa: E402,F401

if __name__ == "__main__":
    import lint
    sys.exit(lint.main(zone="projects"))

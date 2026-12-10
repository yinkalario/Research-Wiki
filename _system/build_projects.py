#!/usr/bin/env python3
"""Deprecated alias (v4.0.0, removed in v4.1.0): runs `python3 _system/build.py --only boards`."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

if __name__ == "__main__":
    sys.exit(build.main(only="boards"))

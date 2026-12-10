#!/usr/bin/env python3
"""Deprecated alias (v4.0.0, removed in v4.1.0). The student checks live in wikitools/students.py.

Running this file runs `python3 _system/lint.py --zone students`.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikitools.common import (file_digest, is_office_owner_file, markdown_targets,  # noqa: E402,F401
                              normalized, valid_date)
from wikitools.students import STUDENT_TITLES, StudentLint  # noqa: E402,F401

if __name__ == "__main__":
    import lint
    sys.exit(lint.main(zone="students"))

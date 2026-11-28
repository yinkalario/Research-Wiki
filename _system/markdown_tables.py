"""Identify Markdown table headers and rows without interpreting cell contents."""
import re


DELIMITER = re.compile(r"[ \t]*\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*")


def table_rows(lines):
    fence = ""
    previous = ""
    in_table = False
    for i, line in enumerate(lines):
        line = line.rstrip("\r\n")
        stripped = line.lstrip(" ")
        marker = re.match(r"`{3,}|~{3,}", stripped) if len(line) - len(stripped) <= 3 else None
        if fence:
            if stripped.startswith(fence) and not stripped.rstrip().strip(fence[0]):
                fence = ""
            previous = ""
            continue
        if marker:
            fence = marker[0]
            in_table = False
        elif in_table and "|" in line and stripped:
            yield i
        elif "|" in previous and "|" in line and DELIMITER.fullmatch(line):
            yield i - 1
            in_table = True
        else:
            in_table = False
        previous = "" if fence else line

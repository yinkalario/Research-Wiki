"""Shared helpers for the Research Wiki tools: hashing, dates, Office owner files,
Markdown link targets and table rows (stdlib only)."""

import hashlib
import re
import unicodedata
from datetime import date

WORKSPACE = "02_项目实施"


def unmanaged(parts):
    """Skip at the project boundary, before resolving or opening a child."""
    return len(parts) >= 3 and parts[0] == "projects" and parts[2] == WORKSPACE


DELIMITER = re.compile(r"[ \t]*\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*")


def diagnostic(exc):
    """Keep actionable local checks without OS paths, source bytes or subprocess arguments."""
    if isinstance(exc, FileNotFoundError):
        return "File not found. Check the requested record and sync state"
    if isinstance(exc, FileExistsError):
        return "File already exists. Preserve the earlier copy and choose a new destination"
    if isinstance(exc, OSError):
        return "File operation failed. Check permissions, storage and sync state"
    if isinstance(exc, UnicodeError):
        return "Unreadable text. Check the UTF-8 encoding"
    if not isinstance(exc, ValueError):
        return "Invalid input or incomplete command. Check the record fields and local tools"
    message = str(exc)
    if re.search(r"(?:^|[\s'\"])(?:/(?:[^ /]+/)+|[A-Za-z]:[/\\])|zotero:user:\d+:", message, re.I):
        return "Check the specified local input and registered identity"
    # The full findings remain available in the explicitly requested local lint report.
    return re.sub(r"(?i)(?:students|projects|presentations|outputs|raw)/.*?(?:\.md(?=$|[\s,:])|$)",
                  "[private record]", message, flags=re.S)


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


OFFICE_OWNER_EXTENSIONS = {
    ".doc", ".docx", ".docm", ".docb", ".dot", ".dotx", ".dotm", ".rtf",
    ".ppt", ".pptx", ".pptm", ".pps", ".ppsx", ".ppsm", ".pot", ".potx", ".potm", ".sldx", ".sldm",
}
OLE_HEADER = bytes.fromhex("d0cf11e0a1b11ae1")


def is_office_owner_file(path):
    """Identify Word and PowerPoint owner files by name and document header."""
    if not path.name.startswith("~$") or path.suffix.lower() not in OFFICE_OWNER_EXTENSIONS:
        return False
    if path.is_symlink():
        return False
    try:
        with path.open("rb") as source:
            header = source.read(8)
    except FileNotFoundError:
        return True  # The document closed after the directory scan.
    except OSError:
        return False
    return not header.startswith((b"PK\x03\x04", OLE_HEADER, b"{\\rtf"))


def normalized(value):
    return unicodedata.normalize("NFC", value)


def valid_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except (ValueError, TypeError):
        return False


def file_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def markdown_targets(text):
    """Yield inline Markdown destinations, including angle-wrapped file names."""
    for match in re.finditer(r"(?<!\\)\]\(\s*", text):
        i = match.end()
        angle = text[i : i + 1] == "<"
        if angle:
            i += 1
        depth, parts = 0, []
        while i < len(text):
            ch = text[i]
            if ch == "\\" and i + 1 < len(text):
                parts.append(text[i + 1])
                i += 2
                continue
            if ch == "\n" or (angle and ch == ">"):
                break
            if not angle:
                if ch.isspace() or (ch == ")" and not depth):
                    break
                depth += (ch == "(") - (ch == ")")
            parts.append(ch)
            i += 1
        if parts:
            yield "".join(parts)

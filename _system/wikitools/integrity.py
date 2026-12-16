"""Read-only checks shared by operation receipts. No commands from a receipt are run."""
import hashlib
import json
from pathlib import PurePosixPath
import re

from .common import file_digest, normalized, unmanaged
from .records import unique_map


def require(ok, problem):
    if not ok:
        raise ValueError(problem)


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def sha(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def parse(data):
    return json.loads(data, object_pairs_hook=unique_map)


def fields(obj, required, optional=()):
    require(isinstance(obj, dict) and required <= set(obj) <= required.union(optional),
            "expected " + ", ".join(sorted(required)) + " and only documented optional fields")


def strings(values, *, empty=False):
    require(isinstance(values, list) and (empty or values) and
            all(isinstance(s, str) and s.strip() for s in values) and len(set(values)) == len(values),
            "expected distinct nonblank strings")


def local(root, rel, areas, *, exists=True):
    base = root.resolve()
    path = PurePosixPath(rel)
    require(len(path.parts) > 1 and path.parts[0] in areas and not unmanaged(path.parts)
            and path.as_posix() == normalized(rel) == rel
            and "\\" not in rel and all(ord(ch) >= 32 for ch in rel)
            and all(not p.startswith(".") and p.casefold() != "inbox" for p in path.parts),
            "use a canonical in-scope relative path outside Inbox")
    dest = base / path
    require(dest.resolve() == dest and (dest.is_file() or (not exists and not dest.exists())),
            "missing, unsafe or redirected file " + rel)
    return dest


def checked_digest(value):
    require(isinstance(value, str) and re.fullmatch("sha256:[a-f0-9]{64}", value), "expected sha256:<hex>")
    return value


def content(path):
    return "sha256:" + file_digest(path)


def page(root, rel, area):
    from lint import Lint
    from .reader import page_text
    local(root, rel, {area})
    text = page_text(root, rel, area)
    fm, body, errors = Lint(root).parse_frontmatter(text)
    require(not errors and fm is not None, rel + " invalid record metadata")
    return fm, body

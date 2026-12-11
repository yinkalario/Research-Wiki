"""Read-only checks for the optional Research Wiki student area (stdlib only)."""

import posixpath
import re
from collections import Counter, defaultdict
from urllib.parse import unquote, urlsplit

from .common import file_digest, is_office_owner_file, markdown_targets, normalized, table_rows, valid_date


LOCAL_PATH_RE = re.compile(r"/Users/[^/\s\"']+/|/home/[^/\s\"']+/|[A-Za-z]:\\\\?Users\\")

STUDENT_TITLES = {
    "E-STUDENT": "Student record violates the directory or metadata contract",
    "E-MATERIAL": "Meeting material registration is invalid or cannot be verified",
    "W-MATERIAL": "Meeting material explicitly recorded as unavailable",
}

# Originals live once per student in Materials/<category>/<YYYY-MM-DD|undated>_<original name>.
CATEGORIES = ("组会汇报", "外部报告", "学位汇报", "论文", "其他")
MATERIAL_NAME_RE = re.compile(r"(\d{4}-\d{2}-\d{2}|undated)_.+")


def material_name_ok(name):
    match = MATERIAL_NAME_RE.fullmatch(name)
    return bool(match) and (match.group(1) == "undated" or valid_date(match.group(1)))


class StudentLint:
    def __init__(self, lint):
        self.lint = lint
        self.stats = Counter()
        self.available = {}  # verified Vault path -> registered SHA-256
        self.registered = set()
        self.paths = []

    def scan(self):
        root = self.lint.root / "students"
        if root.is_symlink():
            self.lint.add("E-STUDENT", "students", "directory is a symbolic link")
            return
        if not root.exists():
            return
        if not root.is_dir():
            self.lint.add("E-STUDENT", "students", "expected a directory")
            return
        for path in sorted(root.rglob("*")):
            rel = normalized(path.relative_to(self.lint.root).as_posix())
            if path.is_symlink():
                self.lint.add("E-STUDENT", rel, "symbolic link in student material or records")
                continue
            if path.is_file():
                self.lint.files[rel] = path
                self.paths.append(rel)

    def resolve_relative(self, target, source):
        if target.startswith(("/", "\\")):
            return None, "path must be relative to the Vault"
        path = posixpath.normpath(posixpath.join(posixpath.dirname(source), normalized(target)))
        if path.startswith("../") or path == "..":
            return None, "path leaves the Vault"
        for candidate in (path, path + ".md"):
            if candidate in self.lint.files:
                return candidate, None
        return None, "relative target not found"

    @staticmethod
    def is_opaque(rel):
        parts = rel.split("/")
        return parts[0] == "students" and len(parts) > 3 and parts[2] in ("Materials", "Inbox")

    def _record(self, rel):
        fm, body, problems = self.lint.parse_frontmatter(self.lint.read(rel))
        for problem in problems:
            self.lint.add("E-STUDENT", rel, problem)
        return (fm or {}), body

    def _paths(self, rel, fm, key):
        value = fm.get(key, [])
        if not isinstance(value, list) or any(not isinstance(x, str) or not x.strip() for x in value):
            self.lint.add("E-MATERIAL", rel, "%s must be a list of nonempty strings" % key)
            return []
        return [normalized(x) for x in value]

    @staticmethod
    def _safe_local(path):
        return (not path.startswith(("/", "~")) and "\\" not in path
                and not re.match(r"^[a-z][a-z0-9+.\-]*:", path, re.I)
                and all(part not in ("", ".", "..") for part in path.split("/")))

    def _materials(self, rel, fm):
        targets = self._paths(rel, fm, "materials")
        hashes = self._paths(rel, fm, "material_hashes")
        missing = self._paths(rel, fm, "missing_materials")
        if len(hashes) != len(targets):
            self.lint.add("E-MATERIAL", rel, "materials and material_hashes must have the same length")
        if len(set(targets)) != len(targets) or len(set(missing)) != len(missing):
            self.lint.add("E-MATERIAL", rel, "a material is listed twice")
        expected_dir = "/".join(rel.split("/")[:2]) + "/Materials/"
        self.registered.update(targets)
        for target, expected in zip(targets, hashes):
            if not self._safe_local(target) or not target.startswith(expected_dir):
                self.lint.add("E-MATERIAL", rel, "material is outside this student's Materials/: %s" % target)
                continue
            if not re.fullmatch(r"sha256:[0-9a-f]{64}", expected):
                self.lint.add("E-MATERIAL", rel, "invalid SHA-256 for %s" % target)
                continue
            if target in missing:
                self.lint.add("E-MATERIAL", rel, "material marked both available and missing: %s" % target)
                continue
            if target not in self.lint.files:
                self.lint.add("E-MATERIAL", rel, "registered available material is missing: %s" % target)
                continue
            if self.lint.check_hash:
                try:
                    actual = "sha256:" + file_digest(self.lint.files[target])
                except OSError as error:
                    self.lint.add("E-MATERIAL", rel, "could not read %s: %s" % (target, error))
                    continue
                if actual != expected:
                    self.lint.add("E-MATERIAL", rel, "SHA-256 mismatch for %s" % target)
                    continue
            self.available[target] = expected
        for path in missing:
            if not self._safe_local(path):
                self.lint.add("E-MATERIAL", rel, "unsafe missing_materials reference: %s" % path)
            else:
                self.lint.add("W-MATERIAL", rel, "awaiting original: %s" % path)
                self.stats["missing_materials"] += 1

    def _links(self, rel, text, stems):
        text = self.lint.strip_code(text)
        lines = text.splitlines()
        for i in table_rows(lines):
            if re.search(r"\[\[[^\[\]]*?(?<!\\)\|[^\[\]]*\]\]", lines[i]):
                self.lint.add("E-LINK", rel, r"use \| for a wikilink alias in a Markdown table: " + lines[i][:100])
        if LOCAL_PATH_RE.search(text):
            self.lint.add("E-LOCALPATH", rel, "student page contains a machine-local path")
        for match in re.finditer(r"\[\[([^\[\]]+?)\]\]", text):
            target = re.split(r"\\?\|", match.group(1), maxsplit=1)[0]
            path, unused_separator, anchor = target.partition("#")
            hit, why = self.lint.resolve(path, stems, rel)
            if hit is None and path and not path.startswith(("./", "../")):
                hit, unused_reason = self.resolve_relative(path, rel)
            if hit is None:
                self.lint.add("E-LINK", rel, "[[%s]] — %s" % (target[:150], why))
            elif anchor and not anchor.startswith("^") and (hit or rel).endswith(".md") and not self.is_opaque(hit or rel):
                if self.lint.norm_heading(anchor) not in self.lint.headings(hit or rel):
                    self.lint.add("W-ANCHOR", rel, "[[%s]]" % target[:150])
        for target in markdown_targets(text):
            try:
                parsed = urlsplit(target)
            except ValueError:
                self.lint.add("E-LINK", rel, "invalid Markdown destination: %s" % target[:150])
                continue
            if parsed.scheme == "file":
                self.lint.add("E-LOCALPATH", rel, "file URI in student page")
                continue
            if parsed.netloc or parsed.scheme or not parsed.path:
                continue
            path = unquote(parsed.path)
            hit, why = self.resolve_relative(path, rel)
            if not hit:
                self.lint.add("E-LINK", rel, "%s — %s" % (target[:150], why))

    def check(self):
        if not self.paths:
            return
        stems = defaultdict(list)
        for path in self.lint.files:
            if path.endswith(".md") and not self.is_opaque(path) and not self.lint.project.is_project(path):
                stems[path.rsplit("/", 1)[-1][:-3]].append(path)
        profiles, owners, records = {}, set(), {}
        material_paths = set()
        for rel in self.paths:
            parts = rel.split("/")
            name = parts[-1]
            if name in (".gitkeep", ".DS_Store", "Thumbs.db"):
                continue
            if self.is_opaque(rel):
                if parts[2] == "Materials":
                    material_paths.add(rel)
                    if not is_office_owner_file(self.lint.files[rel]) and not (
                            len(parts) == 5 and parts[3] in CATEGORIES and material_name_ok(name)):
                        self.lint.add("E-MATERIAL", rel, "expected Materials/<%s>/<YYYY-MM-DD|undated>_<name> with a real date"
                                      % "|".join(CATEGORIES))
                continue
            if len(parts) >= 3 and parts[1] != "Library" and not name.endswith(".md"):
                self.lint.add("E-MATERIAL", rel, "original outside Materials/ or Inbox/")
                continue
            if name.endswith(".md") and (len(parts) == 2 or parts[1] == "Library"):
                # Private research and migration-history pages may retain their original types.
                # Their live links still have to resolve; they never become primary evidence.
                self._links(rel, self.lint.read(rel), stems)
                continue
            if len(parts) < 3 or not name.endswith(".md"):
                continue
            owner = parts[1]
            owners.add(owner)
            fm, body = self._record(rel)
            if len(parts) == 3:
                if fm.get("type") != "student":
                    self.lint.add("E-STUDENT", rel, "expected student profile")
                if owner in profiles:
                    self.lint.add("E-STUDENT", rel, "multiple profiles for student %s" % owner)
                profiles[owner] = rel
                self.stats["profiles"] += 1
            elif len(parts) == 4 and parts[2] == "Meetings":
                day = name[:10]
                if fm.get("type") != "meeting" or not valid_date(fm.get("date")) or fm.get("date") != day:
                    self.lint.add("E-STUDENT", rel, "expected meeting with a date matching its filename")
                if not valid_date(day) or name[10:11] != " ":
                    self.lint.add("E-STUDENT", rel, "meeting filename must be 'YYYY-MM-DD Name.md'")
                records[rel] = (owner, fm)
                self._materials(rel, fm)
                self.stats["meetings"] += 1
            elif len(parts) == 4 and parts[2] == "Notes":
                if fm.get("type") != "student_note" or ("date" in fm and fm["date"] and not valid_date(fm["date"])):
                    self.lint.add("E-STUDENT", rel, "expected student_note with an optional ISO date")
                if fm.get("student"):
                    records[rel] = (owner, fm)
                self._materials(rel, fm)
                self.stats["notes"] += 1
            else:
                self.lint.add("E-STUDENT", rel, "unexpected student record path")
            self._links(rel, body, stems)
        for owner in sorted(owners - profiles.keys()):
            self.lint.add("E-STUDENT", "students/" + owner, "student profile is missing")
        for rel, (owner, fm) in records.items():
            ref = re.fullmatch(r"\[\[([^\[\]#|]+)(?:\|[^\]]*)?\]\]", str(fm.get("student", "")))
            hit = self.lint.resolve(ref.group(1), stems, rel)[0] if ref else None
            if not hit or hit != profiles.get(owner):
                self.lint.add("E-STUDENT", rel, "student does not identify this student's profile")
        for rel in sorted(material_paths - self.registered):
            if not is_office_owner_file(self.lint.files[rel]):
                self.lint.add("E-MATERIAL", rel, "file is not registered in its meeting or note")
        self.stats["available_materials"] = len(self.available)

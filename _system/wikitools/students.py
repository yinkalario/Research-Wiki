"""Read-only checks for the optional Research Wiki student area (stdlib only)."""

import posixpath
import re
from collections import Counter, defaultdict
from urllib.parse import unquote, urlsplit

from .common import file_digest, is_office_owner_file, markdown_targets, normalized, table_rows, valid_date
from .reader import evidence_lines, headings
from .zones import section_table, plain


LOCAL_PATH_RE = re.compile(r"/Users/[^/\s\"']+/|/home/[^/\s\"']+/|[A-Za-z]:\\\\?Users\\")

STUDENT_TITLES = {
    "E-STUDENT": "Student record violates the directory or metadata contract",
    "E-MATERIAL": "Meeting material registration is invalid or cannot be verified",
    "W-MATERIAL": "Meeting material explicitly recorded as unavailable",
}

# The only optional level below a category is a stable paper directory.
CATEGORIES = ("组会汇报", "外部报告", "学位汇报", "论文", "其他")
MATERIAL_NAME_RE = re.compile(r"(\d{4}-\d{2}-\d{2}|undated)_.+")
PAPER_FIELDS = ("paper", "paper_version", "paper_stage", "paper_as_of", "paper_next", "paper_lead")
PAPER_MARKERS = PAPER_FIELDS + ("paper_archive",)


def short_name(value):
    return (isinstance(value, str) and bool(re.fullmatch(r"[\w][\w .+-]*", value))
            and not value.endswith((" ", ".")) and not value.lower().endswith(".md")
            and not re.fullmatch(r"(?i)(?:CON|PRN|AUX|NUL|(?:COM|LPT)[\d¹²³])(?:\..*)?", value))


def paper_lead(fm):
    match = re.fullmatch(r"\[\[(students/[^/\[\]|#]+/[^/\[\]|#]+)(?:\|[^\]]+)?\]\]",
                         str(fm.get("paper_lead", "")))
    return normalized(match[1]) + ".md" if match else None


def receipt_links(fm, lines, labels):
    """Detect explicit version labels attached to different registered bytes."""
    paths = {normalized(path): code for path, code in zip(fm.get("materials", []), fm.get("material_hashes", []))}
    destinations = defaultdict(set)
    for checksum, version in labels.items():
        destinations[normalized(version).casefold()].add(checksum)
    pattern = re.compile(r"\[\[([^\]#|\\]+)(?:#[^\]|\\]*)?\\?\|([^\]\n]+)\]\]")
    for number, line in evidence_lines(lines):
        if "[[" not in line or "|" not in line:
            continue
        visible = re.sub(r"<!--.*?-->|`[^`]*`", "", line)
        for match in pattern.finditer(visible):
            path, label = (normalized(v.strip()) for v in match.groups())
            if path not in paths:
                continue
            label = label.casefold()
            version = label
            while version not in destinations and " · " in version:
                version = version.rpartition(" · ")[0]
            if version in destinations and paths[path] not in destinations[version]:
                return ("line %d: version label points to another receipt. "
                        "Reopen the original and verify the link and label" % number)
    return None


def receipt_problem(fm, text, *, require=False):
    """Compare a separately recorded receipt decision to K1 and the displayed version.

    A filename, array order, a timestamp and even a matching generated table say
    nothing about which bytes the author reviewed. Keep unconverted notes readable.
    """
    title = "Archived versions"
    lines = text.splitlines()
    headers = list(headings(lines))
    count = sum(level == 2 and label.casefold() == title.casefold() for _, level, label in headers)
    columns = ["SHA-256", "Kind", "Version", "Role"]
    table = section_table(text, title) if count else None
    if "paper_archive" not in fm:
        if require:
            return "new or changed paper needs paper_archive: receipts"
        if not table or table[0] != columns:
            return None  # A legacy note may already have a prose heading of this name.
    if "paper_archive" in fm and fm["paper_archive"] != "receipts":
        return "expected paper_archive: receipts"
    if count != 1:
        return "need one Archived versions table for this paper"
    if not table or table[0] != columns:
        return "expected Archived versions columns SHA-256, Kind, Version, Role"
    hashes = fm.get("material_hashes", [])
    paths = fm.get("materials", [])
    if (not isinstance(hashes, list) or not isinstance(paths, list) or len(hashes) != len(paths)
            or any(not isinstance(s, str) for s in hashes + paths)
            or len(set(hashes)) != len(hashes)):
        return "pair each distinct original with its digest before recording versions"
    seen, current, labels = set(), [], {}
    for row in table[1:]:
        if len(row) != 4:
            return "malformed Archived versions row"
        key, kind, version, role = map(plain, row)
        version = version.replace(r"\|", "|")
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", key) or key in seen:
            return "invalid or repeated Archived versions digest"
        seen.add(key)
        if kind not in ("manuscript", "review", "response", "other"):
            return "expected manuscript, review, response or other in Archived versions"
        if not version or role not in ("current", "history", "parallel", "support"):
            return "review the version and role of each receipt before claiming completion"
        if role == "current":
            current.append(version)
        labels[key] = version
    if set(hashes) != seen:
        return "Archived versions must account for every registered digest exactly once"
    if len(current) > 1 or (not current and any(plain(r[3]) != "support" for r in table[1:])):
        return "mark one current receipt across all version lines"
    expected = current[0] if current else "unknown"
    if ((current and expected.casefold() == "unknown") or not isinstance(fm.get("paper_version"), str)
            or normalized(fm["paper_version"]) != expected):
        return "paper_version disagrees with Archived versions. Verify received bytes and role first"
    if fm.get("paper_archive") == "receipts":
        first = next((h.strip() for _, level, h in headers if level == 1), "")
        if " · " in first and not first.startswith(str(fm.get("paper"))+" · "):
            return "structured paper heading disagrees with paper key. Check original title and identity"
        if labels and "Materials/" in text and re.search(r"\[\[[^\]\n]+\|", text):
            return receipt_links(fm, lines, labels)
    return None


def paper_problem(rel, fm, text):
    key = fm.get("paper")
    if not short_name(normalized(key) if isinstance(key, str) else key) or rel.split("/")[2:] != ["Notes", normalized(key) + ".md"]:
        return "paper must match Notes/<stable short name>.md"
    active = False
    for line in text.split("\n---", 1)[0].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if active and line[0].isspace():
            return "paper fields must be on one line"
        name, _, raw = line.partition(":")
        active = name in PAPER_FIELDS
        if active and (raw.strip().startswith((">", "|")) or re.search(r"\\(?![\"'])", raw)):
            return "use plain single-line paper metadata"
    for field in PAPER_FIELDS:
        val = fm.get(field)
        if not isinstance(val, str) or not val.strip() or "\n" in val or "\r" in val:
            return "expected nonempty single-line " + field
    if "date" in fm and not valid_date(fm["date"]):
        return "omit an unknown first date"
    if not valid_date(fm.get("paper_as_of")) or (valid_date(fm.get("date")) and fm["paper_as_of"] < fm["date"]):
        return "invalid paper_as_of or earlier than first record"
    if not paper_lead(fm) and fm.get("paper_lead") != "unknown":
        return "paper_lead must be a full profile link or unknown"
    if not fm.get("student"):
        return "paper needs the original student's profile"
    if not fm.get("materials") and fm["paper_version"] != "unknown":
        return "use unknown for paper_version when no original is registered"
    return receipt_problem(fm, text)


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
        self.paper_files = set()
        self.outbound = defaultdict(set)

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
                    self.lint.add("E-MATERIAL", rel, "could not read %s: %s" % (target, error.strerror))
                    continue
                if actual != expected:
                    self.lint.add("E-MATERIAL", rel, "SHA-256 mismatch for %s" % target)
                    continue
            self.available[target] = expected
            if "paper" in fm:
                if target.split("/")[3:-1] != ["论文", normalized(str(fm["paper"]))]:
                    self.lint.add("E-MATERIAL", rel, "paper original outside its stable directory: " + target)
                else:
                    self.paper_files.add(target)
        for path in missing:
            if not self._safe_local(path):
                self.lint.add("E-MATERIAL", rel, "unsafe missing_materials reference: %s" % path)
            else:
                self.lint.add("W-MATERIAL", rel, "awaiting original: %s" % path)
                self.stats["missing_materials"] += 1

    def _links(self, rel, text, stems):
        text = re.sub(r"(?ms)^ {0,3}(~{3,})[^\n]*\n.*?(?:^ {0,3}\1~*[ \t]*$|\Z)", "", text)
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
            if hit:
                self.outbound[rel].add(hit)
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
            if hit:
                self.outbound[rel].add(hit)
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
                    layout_ok = ((len(parts) == 5 and parts[3] in CATEGORIES)
                                 or (len(parts) == 6 and parts[3] == "论文" and short_name(parts[4])))
                    if not is_office_owner_file(self.lint.files[rel]) and not (layout_ok and material_name_ok(name)):
                        self.lint.add("E-MATERIAL", rel, "expected dated or undated original under a category "
                                      "(one stable paper folder allowed under 论文)")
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
            if parts[2] != "Notes" and any(f in fm for f in PAPER_MARKERS):
                self.lint.add("E-STUDENT", rel, "paper metadata belongs on a stable note")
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
                if any(field in fm for field in PAPER_MARKERS):
                    problem = paper_problem(rel, fm, self.lint.read(rel))
                    if problem:
                        self.lint.add("E-STUDENT", rel, problem)
                    self._links(rel, "\n".join(str(fm.get(f, "")) for f in PAPER_FIELDS), stems)
                    self.stats["paper_notes"] += 1
                if fm.get("student"):
                    records[rel] = (owner, fm)
                self._materials(rel, fm)
                self.stats["notes"] += 1
            else:
                self.lint.add("E-STUDENT", rel, "unexpected student record path")
            self._links(rel, body, stems)
        for owner in sorted(owners - profiles.keys()):
            self.lint.add("E-STUDENT", "students/" + owner, "student profile is missing")
        profile_paths = set(profiles.values())
        for rel, (owner, fm) in records.items():
            ref = re.fullmatch(r"\[\[([^\[\]#|]+)(?:\|[^\]]*)?\]\]", str(fm.get("student", "")))
            hit = self.lint.resolve(ref.group(1), stems, rel)[0] if ref else None
            if not hit or hit != profiles.get(owner):
                self.lint.add("E-STUDENT", rel, "student does not identify this student's profile")
            if "paper" in fm and fm.get("paper_lead") != "unknown":
                lead = paper_lead(fm)
                if lead not in profile_paths:
                    self.lint.add("E-STUDENT", rel, "paper_lead does not resolve to a student profile")
                elif lead != profiles.get(owner) and rel not in self.outbound[lead]:
                    self.lint.add("E-STUDENT", lead, "successor profile must link to " + rel)
        paper_bytes = {digest for rel, digest in self.available.items() if rel.split("/")[3] == "论文"}
        byte_owner = {}
        for rel, digest in sorted(self.available.items()):
            parts = rel.split("/")
            if parts[3] == "论文":
                if len(parts) == 6 and rel not in self.paper_files:
                    self.lint.add("E-MATERIAL", rel, "register this paper original on its stable note")
            if digest in paper_bytes:
                first = byte_owner.setdefault(digest, rel)
                if first != rel:
                    self.lint.add("E-MATERIAL", rel, "duplicate paper bytes, link the existing original " + first)
        for rel in sorted(material_paths - self.registered):
            if not is_office_owner_file(self.lint.files[rel]):
                self.lint.add("E-MATERIAL", rel, "file is not registered in its meeting or note")
        self.stats["available_materials"] = len(self.available)

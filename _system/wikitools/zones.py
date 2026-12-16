"""Read-only checks for the optional private project and presentation workspaces (stdlib only).

`projects.md` defines `projects/`: project homes, the Markdown proposal master, and one
record per application with its official files and Office version drafts. `presentations.md`
defines `presentations/`: one record per talk with its materials and slide version drafts.
Binary originals are registered by SHA-256 in Markdown and never enter Git.
"""

import os
import posixpath
from pathlib import Path
import re
from collections import Counter, defaultdict
from urllib.parse import parse_qs, unquote, urlsplit

from .common import file_digest, is_office_owner_file, markdown_targets, normalized, table_rows, unmanaged, valid_date
from .reader import headings, visible_lines


PROJECT_TITLES = {
    "E-PROJECT": "Project or presentation record violates the directory or metadata contract of projects.md or presentations.md",
    "E-LIFECYCLE": "Check project identity, timeline, reporting scope, output relationship or target history",
    "E-PROJFILE": "Project or presentation original or version draft is unregistered, missing, or differs from its hash",
    "E-PRIVATE": "Private project, presentation or research output exposed outside its permitted scope",
    "W-PROJECT": "Project or presentation record needs attention (version gap, stale current version, unresolved block anchor, presentation Inbox copy already registered)",
    "I-INTAKE": "Verified presentation Inbox copy awaiting K2 review before cleanup",
}

TALK_BOARD = "presentations/报告.md"
TALK_STATUS = ("invited", "preparing", "ready", "delivered", "cancelled")
TALK_OPEN = ("invited", "preparing", "ready")
TALK_TYPES = ("invited", "keynote", "seminar", "workshop", "lecture", "internal")
TALK_OPAQUE = ("Inbox", "资料", "版本稿", "素材", "模板")
TALK_TEMPLATES = "presentations/Library/模板/"
TALK_REQUIRED = ("title", "event", "duration")
PRIVATE_ROOTS = ("projects", "presentations", "outputs")

PROJECT_STATUS = ("applying", "active", "completed", "declined", "none")
APP_AREAS = ("applications", "01_项目申请", "03_项目汇报")
REPORT_KINDS = ("midterm", "annual", "final", "report")
APPLICATION_STAGES = ("preparing", "ready", "submitted", "approved", "declined", "withdrawn")
OPEN_STAGES = ("preparing", "ready")
APPLICATION_KINDS = ("proposal", "resource", "renewal", "other") + REPORT_KINDS
MODULE_TYPES = ("project_module", "project_references")
OPAQUE_DIRS = ("Inbox", "内部资料", "官方资料", "版本稿", "figures", "证明材料")
BOARD = "projects/项目申请.md"
PROJECT_BOARD = "projects/科研项目.md"
MODULE_BUDGET = 25000
HASH_RE = re.compile(r"sha256:[0-9a-f]{64}")
VERSION_RE = re.compile(r"(.+)_v([1-9][0-9]*)(\.[A-Za-z0-9]+)")
IGNORED_NAMES = (".gitkeep", ".DS_Store", "Thumbs.db")
WIKILINK_RE = re.compile(r"\[\[([^\[\]]+?)\]\]")
LOCAL_PATH_RE = re.compile(r"/Users/[^/\s\"']+/|/home/[^/\s\"']+/|[A-Za-z]:\\\\?Users\\|file://")


def section_lines(body, heading):
    """Read the first real level-two section, ignoring quoted headings and HTML comments."""
    lines = body.splitlines()
    start = None
    end = len(lines)
    for number, level, label in headings(lines):
        if start is not None and level <= 2:
            end = number - 1
            break
        if level == 2 and label.casefold() == heading.casefold():
            start = number
    if start is None:
        return None
    return re.sub(r"<!--.*?(?:-->|\Z)", "", "\n".join(lines[start:end]), flags=re.S).splitlines()


def section_table(body, heading):
    """Rows of a Markdown table under a level-two heading, header first."""
    block = section_lines(body, heading)
    if block is None:
        return None
    rows = []
    for i in table_rows(block):
        line = block[i].strip()
        if re.fullmatch(r"\|?[\s:\-|]+\|?", line):
            continue
        if line.startswith("|"):
            line = line[1:]
        if line.endswith("|") and not line.endswith("\\|"):
            line = line[:-1]
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)]
        rows.append(cells)
    return rows


def plain(cell):
    """Strip code ticks and surrounding whitespace from a table cell."""
    return normalized(cell.strip().strip("`").strip())


def reference_links(text):
    """First definition wins for a normalized Markdown reference label."""
    result = {}
    for match in re.finditer(r"(?m)^ {0,3}\[([^\]^\n][^\]\n]*)\]:[ \t]*(?:\n[ \t]*)?(?:<([^>\n]+)>|(\S+))", text):
        result.setdefault(" ".join(match[1].casefold().split()), match[2] or match[3])
    return result


def link_targets(text, definitions=None):
    yield from markdown_targets(text)
    yield from re.findall(r"<(obsidian://[^>\s]+)>", text, re.I)
    if definitions is None:
        yield from reference_links(text).values()
    else:
        for match in re.finditer(r"(?<!\[)\[([^\[\]\n]+)\](?:\[([^\[\]\n]*)\])?", text):
            label = " ".join((match[2] or match[1]).casefold().split())
            if label in definitions:
                yield definitions[label]


def local_targets(target):
    """Decode local paths and Obsidian file parameters only, never open them."""
    try:
        parsed = urlsplit(target)
    except ValueError:
        return
    if parsed.scheme == "obsidian":
        paths = parse_qs(parsed.query).get("file", [])
    elif not parsed.netloc and not parsed.scheme:
        paths = [parsed.path]
    else:
        return
    for path in paths:
        path = unquote(path).replace("\\", "/").lstrip("/").partition("#")[0]
        if path:
            yield normalized(path)


def private_destination(source, target):
    """Cover local Markdown and Obsidian URIs without blocking public project URLs."""
    for path in local_targets(target):
        for candidate in (path, posixpath.join(posixpath.dirname(source), path)):
            if posixpath.normpath(candidate).split("/", 1)[0].casefold() in PRIVATE_ROOTS:
                return True
    return False


def reuse_errors(body, event_type, private_source):
    """Check the record of a decision. Only the owner determines its actual scope."""
    if sum(level == 2 and label.casefold() == "reuse" for _, level, label in headings(body.splitlines())) != 1:
        yield "requires exactly one Reuse section"
        return
    block = section_lines(body, "Reuse")
    rows = section_table(body, "Reuse") or []
    header = [plain(c).casefold() for c in rows[0]] if rows else []
    fields = ["slides", "source", "basis", "public", "note"]
    if header[:5] != fields or len(set(header)) != len(header):
        yield "requires a Reuse table with Slides, Source, Basis, Public, Note"
        return
    visible = [line for _, line in visible_lines(block) if line.strip()]
    if sum(line.rstrip() == "No reuse." for line in visible) != int(len(rows) == 1):
        yield "use No reuse. exactly once with an empty Reuse table only"
    if len(rows) == 1 and (len(visible) != 3 or visible[-1].rstrip() != "No reuse."):
        yield "an empty Reuse table must end with No reuse. and contain no unparsed claims"
    table_lines = set(table_rows(block))
    if any("|" in line and n - 1 not in table_lines and not re.fullmatch(r"[\s|:-]+", line)
           for n, line in visible_lines(block)):
        yield "unparsed Reuse row outside the table"
    for n, row in enumerate(rows[1:], 1):
        label = "Reuse row %d " % n
        if len(row) != len(header):
            yield label + "has missing or extra columns"
            continue
        values = {name: plain(value) for name, value in zip(header, row)}
        slides, source, basis, public, note = (values[name].casefold() for name in fields)
        empty = ("", "-", "—", "unknown", "pending", "ask", "n/a")
        if slides in empty or source in empty or basis not in ("published", "verified", "student-reported"):
            yield label + "needs slide scope, source and a defined basis"
        if public not in ("yes", "no"):
            yield label + "needs a resolved Public yes/no decision"
        elif public == "no":
            if slides != "excluded" and not (event_type == "internal" and note.startswith("internal only.")):
                yield label + "cannot put non-public material on public slides"
        elif basis == "student-reported" or private_source(values["source"]):
            if not valid_date(values.get("owner record")) or note in empty:
                yield label + "needs a dated Owner record and a scoped decision in Note"


def recorded_events(body, heading, drafts, *, proof=False, history=None):
    """Last dated event per deliverable. Never infer an event from version order."""
    rows = section_table(body, heading) or []
    events, errors = {}, []
    if not rows:
        return events, errors
    expected = ["date", "files", "channel", "receipt"] if heading == "Submissions" else ["date", "files", "evidence"]
    if [plain(s).casefold() for s in rows[0][:len(expected)]] != expected:
        return {}, [heading + " needs " + ", ".join(expected)]
    for row in rows[1:]:
        if not any(plain(v) not in ("", "-", "—") for v in row):
            continue
        if len(row) < 3 or not valid_date(plain(row[0])) or plain(row[2]).lower() in ("", "-", "—", "unknown"):
            errors.append(heading + " needs a date and evidence or channel")
            continue
        day, package = plain(row[0]), plain(row[1])
        names = [package] if package in drafts else [plain(x) for x in re.split(r"\s*[;,，；+、]\s*", package)]
        seen = set()
        for name in names:
            match = VERSION_RE.fullmatch(name)
            if not match or name not in drafts:
                errors.append(heading + " version is not registered: " + name)
                continue
            logical = match[1]
            if logical in seen:
                errors.append(heading + " repeats a file in one package: " + logical)
            seen.add(logical)
            if history is not None:
                history.append((day, name))
            if logical not in events or day >= events[logical][0]:
                event = (day, name, heading)
                if proof:
                    event += tuple(plain(v) for v in row[2:len(expected)])
                events[logical] = event
    return events, errors


class ProjectLint:
    def __init__(self, lint):
        from .projects import ProjectBook
        self.lint = lint
        self.stats = Counter()
        self.paths = []       # files under projects/
        self.talk_paths = []  # files under presentations/
        self.homes = {}  # project folder -> home path
        self.verified = {}  # sha256:<hex> -> registered path whose bytes were checked
        self.registered = {}  # path -> digest, preserving distinct roles of identical bytes
        self.book = ProjectBook(self)

    # ---------- scan and resolution ----------

    def scan(self):
        for top, bucket in (("projects", self.paths), ("presentations", self.talk_paths)):
            root = self.lint.root / top
            if root.is_symlink():
                self.lint.add("E-PROJECT", top, "directory is a symbolic link")
                continue
            if not root.exists():
                continue
            if not root.is_dir():
                self.lint.add("E-PROJECT", top, "expected a directory")
                continue
            def failed(_):
                self.lint.add("E-PROJECT", top, "unreadable private directory")

            for base, dirs, names in os.walk(root, topdown=True, onerror=failed):
                for name in sorted(dirs + names):
                    path = Path(base) / name
                    local = path.relative_to(self.lint.root)
                    if unmanaged(local.parts):
                        if name in dirs:
                            dirs.remove(name)
                        continue
                    rel = normalized(local.as_posix())
                    if path.is_symlink():
                        self.lint.add("E-PROJECT", rel, "symbolic link in a private workspace")
                    elif rel in self.lint.files:
                        self.lint.add("E-PROJECT", rel, "duplicate normalized path")
                    elif name not in dirs and path.is_file():
                        self.lint.files[rel] = path
                        bucket.append(rel)
            bucket.sort()

    @staticmethod
    def is_project(rel):
        """Private workspaces excluded from general basename resolution."""
        return rel.split("/", 1)[0] in PRIVATE_ROOTS and "/" in rel

    @staticmethod
    def is_opaque(rel):
        parts = rel.split("/")
        if parts[0] == "projects":
            return unmanaged(parts) or any(p in OPAQUE_DIRS for p in parts[1:-1])
        if parts[0] == "presentations":
            return any(p in TALK_OPAQUE for p in parts[1:-1])
        if parts[0] == "outputs":
            return any(p.casefold() in ("inbox", "materials") for p in parts[1:-1])
        return False

    def _record(self, rel):
        fm, body, problems = self.lint.parse_frontmatter(self.lint.read(rel))
        for problem in problems:
            self.lint.add("E-PROJECT", rel, problem)
        return (fm or {}), body

    def _link_target(self, value, rel, stems):
        m = re.fullmatch(r"\[\[([^\[\]#|]+)(?:\|[^\]]*)?\]\]", str(value or "").strip())
        if not m:
            return None
        return self.lint.resolve(m.group(1), stems, rel)[0]

    def _anchor_ok(self, target, anchor):
        text = self.lint.read(target)
        return re.search(r"(?:^|\s)\^%s\s*$" % re.escape(anchor), text, re.M) is not None

    def _links(self, rel, body, stems):
        if LOCAL_PATH_RE.search(body):
            self.lint.add("E-LOCALPATH", rel, "project page contains a machine-local path")
        text = self.lint.strip_code(body)
        for ref in link_targets(text):
            for target in local_targets(ref):
                if any(unmanaged(posixpath.normpath(dest).split("/"))
                       for dest in (target, posixpath.join(posixpath.dirname(rel), target))):
                    self.lint.add("E-LINK", rel, "cite managed evidence outside the implementation workspace")
        lines = text.splitlines()
        for i in table_rows(lines):
            if re.search(r"\[\[[^\[\]]*?(?<!\\)\|[^\[\]]*\]\]", lines[i]):
                self.lint.add("E-LINK", rel, r"use \| for a wikilink alias in a Markdown table: " + lines[i][:100])
        for match in WIKILINK_RE.finditer(text):
            target = re.split(r"\\?\|", match.group(1), maxsplit=1)[0]
            path, _sep, anchor = target.partition("#")
            hit, why = self.lint.resolve(path, stems, rel)
            if hit is None:
                self.lint.add("E-LINK", rel, "[[%s]] — %s" % (target[:150], why))
                continue
            hit = hit or rel
            if not anchor or not hit.endswith(".md") or self.is_opaque(hit):
                continue
            if anchor.startswith("^"):
                if not self._anchor_ok(hit, anchor[1:]):
                    self.lint.add("W-PROJECT", rel, "block anchor not found: [[%s]]" % target[:150])
            elif self.lint.norm_heading(anchor) not in self.lint.headings(hit):
                self.lint.add("W-ANCHOR", rel, "[[%s]]" % target[:150])

    def _paths(self, rel, fm, key):
        value = fm.get(key, [])
        if value is None:
            value = []
        if not isinstance(value, list) or any(not isinstance(x, str) or not x.strip() for x in value):
            self.lint.add("E-PROJFILE", rel, "%s must be a list of nonempty strings" % key)
            return []
        return [normalized(x) for x in value]

    def _verify(self, rel, target, expected):
        if not HASH_RE.fullmatch(expected or ""):
            self.lint.add("E-PROJFILE", rel, "invalid SHA-256 for %s" % target)
            return False
        if target not in self.lint.files:
            self.lint.add("E-PROJFILE", rel, "registered file is missing: %s" % target)
            return False
        if self.lint.check_hash:
            try:
                actual = "sha256:" + file_digest(self.lint.files[target])
            except OSError as error:
                self.lint.add("E-PROJFILE", rel, "could not read %s: %s" % (target, error.strerror))
                return False
            if actual != expected:
                self.lint.add("E-PROJFILE", rel, "SHA-256 mismatch for %s" % target)
                return False
            self.verified[actual] = target
        self.registered[target] = expected
        return True

    def _materials(self, rel, fm, directory):
        """Paired materials/material_hashes lists; every path under `directory`."""
        targets = self._paths(rel, fm, "materials")
        hashes = self._paths(rel, fm, "material_hashes")
        missing = self._paths(rel, fm, "missing_materials")
        if len(targets) != len(hashes):
            self.lint.add("E-PROJFILE", rel, "materials and material_hashes must have the same length")
        if len(set(targets)) != len(targets):
            self.lint.add("E-PROJFILE", rel, "a material is listed twice")
        registered = set()
        for target, expected in zip(targets, hashes):
            if not target.startswith(directory) or ".." in target.split("/"):
                self.lint.add("E-PROJFILE", rel, "material must be under %s: %s" % (directory, target))
                continue
            registered.add(target)
            if self._verify(rel, target, expected):
                self.stats["materials"] += 1
        for path in missing:
            self.lint.add("W-PROJECT", rel, "awaiting original: %s" % path)
        return registered

    # ---------- record types ----------

    def _home(self, rel, folder, fm, body):
        if fm.get("type") != "project":
            self.lint.add("E-PROJECT", rel, "expected type: project")
        if fm.get("status") not in PROJECT_STATUS:
            self.lint.add("E-PROJECT", rel, "status must be one of %s" % ", ".join(PROJECT_STATUS))
        self.stats["projects"] += 1
        return self._materials(rel, fm, "projects/%s/内部资料/" % folder)

    def _module(self, rel, folder, fm, stems):
        if fm.get("type") not in MODULE_TYPES:
            self.lint.add("E-PROJECT", rel, "master files need type project_module or project_references")
        if self._link_target(fm.get("project"), rel, stems) != self.homes.get(folder):
            self.lint.add("E-PROJECT", rel, "project does not identify this project's home")
        size = len(self.lint.read(rel).encode("utf-8"))
        if size > MODULE_BUDGET:
            self.lint.add("W-SIZE", rel, "%d bytes > %d (split the module)" % (size, MODULE_BUDGET))
        self.stats["modules"] += 1

    def _application(self, rel, folder, call, fm, body, stems):
        base = rel.rpartition("/")[0] + "/"
        if fm.get("type") != "application":
            self.lint.add("E-PROJECT", rel, "expected type: application")
        if fm.get("stage") not in APPLICATION_STAGES:
            self.lint.add("E-PROJECT", rel, "stage must be one of %s" % ", ".join(APPLICATION_STAGES))
        if fm.get("kind") not in APPLICATION_KINDS:
            self.lint.add("E-PROJECT", rel, "kind must be one of %s" % ", ".join(APPLICATION_KINDS))
        deadline = fm.get("deadline")
        if deadline not in (None, "") and not valid_date(deadline):
            self.lint.add("E-PROJECT", rel, "deadline must be an ISO date or empty")
        if self._link_target(fm.get("project"), rel, stems) != self.homes.get(folder):
            self.lint.add("E-PROJECT", rel, "project does not identify the home of the folder that holds it")
        projects = fm.get("projects") or []
        if not isinstance(projects, list):
            self.lint.add("E-PROJECT", rel, "projects must be a list")
            projects = []
        homes = set(self.homes.values())
        for value in projects:
            if self._link_target(value, rel, stems) not in homes:
                self.lint.add("E-PROJECT", rel, "projects entry is not a project home: %s" % value)
        official = self._materials(rel, fm, base + "官方资料/")
        drafts = self._versions(rel, base, body, official)
        self.stats["applications"] += 1
        return official, drafts

    def _versions(self, rel, base, body, official, materials_dir="官方资料/"):
        drafts = {}
        versions = section_table(body, "Versions")
        if versions is None:
            self.lint.add("E-PROJECT", rel, "record needs a ## Versions table")
            versions = []
        lines = {}  # logical file -> [numbers]
        for row in versions[1:]:
            if len(row) < 4:
                self.lint.add("E-PROJECT", rel, "Versions row needs File, Version, Date and SHA-256: %s" % "|".join(row)[:80])
                continue
            logical, name, day, digest = plain(row[0]), plain(row[1]), plain(row[2]), plain(row[3])
            if materials_dir == "资料/" and len(row) > 5:
                origin = plain(row[5])
                if origin.startswith("presentations/") and "sha256:" in origin.casefold():
                    path, _, expected = origin.rpartition(",")
                    path = normalized(path.strip())
                    if (not re.fullmatch(r"presentations/(?:Library/模板|[^/]+/版本稿)/[^/]+", path)
                            or any(p.startswith(".") for p in path.split("/"))):
                        self.lint.add("E-PROJFILE", rel, "check the registered template or earlier deck in Based on")
                    else:
                        self._verify(rel, path, expected.strip())
            m = VERSION_RE.fullmatch(name)
            if not m or normalized(m.group(1)) != logical:
                self.lint.add("E-PROJECT", rel, "version file must be named <File>_vN.<ext>: %s" % name)
                continue
            if name in drafts:
                self.lint.add("E-PROJECT", rel, "version registered twice: %s" % name)
                continue
            if day and not valid_date(day):
                self.lint.add("E-PROJECT", rel, "invalid date for %s" % name)
            target = base + "版本稿/" + name
            drafts[name] = target
            self._verify(rel, target, digest)
            lines.setdefault(logical, []).append(int(m.group(2)))
            self.stats["versions"] += 1
        latest = {}
        for logical, numbers in lines.items():
            if numbers != sorted(numbers) or len(set(numbers)) != len(numbers):
                self.lint.add("E-PROJECT", rel, "versions of %s must increase in table order" % logical)
            ordered = sorted(set(numbers))
            gaps = [n for n in range(ordered[0], ordered[-1] + 1) if n not in ordered]
            if gaps:
                self.lint.add("W-PROJECT", rel, "%s skips version(s) %s" % (logical, ", ".join("v%d" % g for g in gaps)))
            latest[logical] = ordered[-1]
        files = section_table(body, "Files")
        if files is None:
            self.lint.add("E-PROJECT", rel, "record needs a ## Files table")
            files = []
        listed = set()
        for row in files[1:]:
            if len(row) < 3:
                self.lint.add("E-PROJECT", rel, "Files row needs File, Template and Current: %s" % "|".join(row)[:80])
                continue
            logical, template, current = plain(row[0]), plain(row[1]), plain(row[2])
            if logical in listed:
                self.lint.add("E-PROJECT", rel, "duplicate Files row: " + logical)
            listed.add(logical)
            if materials_dir == "资料/" and template not in ("", "—", "-"):
                self.lint.add("E-PROJECT", rel, "presentation Files Template stays —; the slide template is in frontmatter template: %s" % template)
            elif template and template not in ("—", "-") and base + materials_dir + template not in official:
                self.lint.add("E-PROJECT", rel, "template is not a registered material in %s: %s" % (materials_dir, template))
            if not current or current in ("—", "-"):
                continue
            m = VERSION_RE.fullmatch(current)
            if current not in drafts or not m or m[1] != logical:
                self.lint.add("E-PROJECT", rel, "current version is not registered: %s" % current)
            elif int(m.group(2)) != latest.get(logical):
                self.lint.add("W-PROJECT", rel, "current version of %s is not its latest registered version" % logical)
        for logical in sorted(set(lines) - listed):
            self.lint.add("E-PROJECT", rel, "versioned file is missing from the Files table: %s" % logical)
        for heading in ("Confirmations", "Deliveries" if materials_dir == "资料/" else "Submissions"):
            _, errors = recorded_events(body, heading, drafts)
            for message in errors:
                self.lint.add("E-PROJECT", rel, message)
        return set(drafts.values())

    # ---------- driver ----------

    def check(self):
        if not self.paths and not self.talk_paths:
            return
        stems = defaultdict(list)
        for path in self.lint.files:
            if path.endswith(".md") and not self.lint.student.is_opaque(path) and not self.is_opaque(path):
                stems[path.rsplit("/", 1)[-1][:-3]].append(path)
        self._check_projects(stems)
        self._check_talks(stems)
        proof = "/04_项目成果/证明材料/"
        known = set(self.lint.student.available.values())
        known.update(digest for path, digest in self.registered.items() if proof not in path)
        for path, digest in self.registered.items():
            if proof in path:
                if digest in known:
                    self.lint.add("E-PROJFILE", path, "project-only proof duplicates an existing registration")
                known.add(digest)
        self.book.check()

    def _check_projects(self, stems):
        # Homes first, so that modules and applications can be checked against them.
        for rel in self.paths:
            parts = rel.split("/")
            if len(parts) == 3 and parts[1] != "Library" and parts[2].endswith(".md"):
                folder = parts[1]
                if not re.fullmatch(r"\d{4}_.+", folder):
                    self.lint.add("E-PROJECT", rel, "project folder must be named YYYY_<short name>")
                elif parts[2] in (folder.split("_", 1)[1] + ".md", "项目主页.md"):
                    if folder in self.homes:
                        self.lint.add("E-LIFECYCLE", rel, "two homes in one folder. Retain the original home")
                    else:
                        self.homes[folder] = rel
        registered, opaque = set(), []
        folders = set()
        for rel in self.paths:
            parts = rel.split("/")
            name = parts[-1]
            if name in IGNORED_NAMES:
                continue
            if self.is_opaque(rel):
                if "Inbox" not in parts[1:-1] and "figures" not in parts[1:-1]:
                    opaque.append(rel)
                continue
            if not name.endswith(".md"):
                if len(parts) > 2 and parts[1] != "Library":
                    self.lint.add("E-PROJECT", rel, "non-Markdown file outside 内部资料/, 证明材料/, 官方资料/, 版本稿/, figures/ or Inbox/")
                continue
            if rel == BOARD or parts[1] == "Library" or len(parts) == 2:
                self._links(rel, self.lint.read(rel), stems)
                continue
            folder = parts[1]
            folders.add(folder)
            fm, body = self._record(rel)
            if len(parts) == 3:
                if self.homes.get(folder) == rel:
                    registered |= self._home(rel, folder, fm, body)
                elif name == "项目历程.md":
                    self.book.add(rel, fm, body, "project_timeline")
                elif folder not in self.homes or name not in (folder.split("_", 1)[-1] + ".md", "项目主页.md"):
                    self.lint.add("E-PROJECT", rel, "unexpected file beside the project home")
            elif len(parts) == 4 and parts[2] == "母本":
                self._module(rel, folder, fm, stems)
            elif len(parts) == 5 and parts[2] in APP_AREAS and name == parts[3] + ".md":
                official, drafts = self._application(rel, folder, parts[3], fm, body, stems)
                registered |= official | drafts
                self.book.add(rel, fm, body, "application")
            elif len(parts) == 4 and parts[2] == "04_项目成果" and name in ("项目成果.md", "考核指标.md"):
                kind = "project_outputs" if name == "项目成果.md" else "project_targets"
                self.book.add(rel, fm, body, kind)
                if kind == "project_outputs":
                    registered |= self._materials(rel, fm, "projects/%s/04_项目成果/证明材料/" % folder)
            elif len(parts) == 4 and parts[2] == "03_项目汇报":
                self.book.add(rel, fm, body, "project_summary")
            elif len(parts) >= 4 and parts[2] in APP_AREAS and fm.get("type") != "application":
                pass  # ancillary notes in an application folder
            else:
                self.lint.add("E-PROJECT", rel, "unexpected project record path")
            self._links(rel, body, stems)
        for folder in sorted(folders - set(self.homes)):
            self.lint.add("E-PROJECT", "projects/" + folder, "project home is missing")
        for rel in sorted(set(opaque) - registered):
            if not is_office_owner_file(self.lint.files[rel]):
                self.lint.add("E-PROJFILE", rel, "file is not registered in its project home or application record")

    # ---------- presentations (presentations.md) ----------

    def _talk(self, rel, folder, fm, body, stems):
        base = "presentations/%s/" % folder
        if fm.get("type") != "presentation":
            self.lint.add("E-PROJECT", rel, "expected type: presentation")
        if fm.get("status") not in TALK_STATUS:
            self.lint.add("E-PROJECT", rel, "status must be one of %s" % ", ".join(TALK_STATUS))
        if fm.get("event_type") not in TALK_TYPES:
            self.lint.add("E-PROJECT", rel, "event_type must be one of %s" % ", ".join(TALK_TYPES))
        day = str(fm.get("date") or "")
        if not valid_date(day):
            self.lint.add("E-PROJECT", rel, "date must be an ISO date")
        elif folder[:10] != day:
            self.lint.add("W-PROJECT", rel, "folder date differs from date %s" % day)
        for key in TALK_REQUIRED:
            if not str(fm.get(key) or "").strip():
                self.lint.add("E-PROJECT", rel, "%s is required" % key)
        template = normalized(str(fm.get("template") or "").strip())
        if template and (not template.startswith(TALK_TEMPLATES) or template not in self.lint.files):
            self.lint.add("E-PROJECT", rel, "template must be an existing file under %s: %s" % (TALK_TEMPLATES, template))
        homes = set(self.homes.values())
        for key in ("projects", "students"):
            values = fm.get(key) or []
            if not isinstance(values, list):
                self.lint.add("E-PROJECT", rel, "%s must be a list" % key)
                continue
            for value in values:
                hit = self._link_target(value, rel, stems)
                if key == "projects" and hit not in homes:
                    self.lint.add("E-PROJECT", rel, "projects entry is not a project home: %s" % value)
                elif key == "students" and not hit:
                    self.lint.add("E-PROJECT", rel, "students entry does not resolve: %s" % value)
        materials = self._materials(rel, fm, base + "资料/")
        drafts = self._versions(rel, base, body, materials, "资料/")
        if fm.get("status") in ("ready", "delivered"):
            definitions = reference_links(self.lint.strip_code(body))
            def private(source):
                return self._private_source(source, rel, stems, definitions)
            for message in reuse_errors(body, fm.get("event_type"), private):
                self.lint.add("E-PROJECT", rel, message)
        self.stats["presentations"] += 1
        return materials | drafts

    def _private_source(self, source, rel, stems, definitions):
        """Include Wiki citations to private evidence, even when labels or aliases hide the path."""
        local = re.sub(r"https?://[^\s)\]]+", "", source, flags=re.I)
        if re.search(r"(?<!\w)(?:projects|students|outputs)/", unquote(local).replace("\\", "/"), re.I):
            return True
        targets = [re.split(r"\\?\|", m[1], maxsplit=1)[0] for m in WIKILINK_RE.finditer(source)]
        targets.extend(link_targets(source, definitions))
        for dest in targets:
            for path in local_targets(dest):
                for candidate in (posixpath.normpath(path), posixpath.normpath(posixpath.join(posixpath.dirname(rel), path))):
                    if candidate.split("/", 1)[0].casefold() in ("students", "projects", "outputs"):
                        return True
                    hit, _ = self.lint.resolve(candidate, stems, rel)
                    if hit and (hit.startswith(("projects/", "students/", "outputs/")) or
                                any(s.startswith("students/") for s in self.lint.lst(hit, "sources"))):
                        return True
        return False

    def _check_talks(self, stems):
        registered, opaque, folders, records, inbox = set(), [], set(), set(), []
        for rel in self.talk_paths:
            parts = rel.split("/")
            name = parts[-1]
            if name in IGNORED_NAMES:
                continue
            if parts[1] == "Inbox":
                inbox.append(rel)
            elif parts[1:3] == ["Library", "模板"] and len(parts) == 4 and self.lint.check_hash:
                self.verified.setdefault("sha256:" + file_digest(self.lint.files[rel]), rel)
            if self.is_opaque(rel):
                if not {"Inbox", "素材", "模板"} & set(parts[1:-1]):
                    opaque.append(rel)
                continue
            if not name.endswith(".md"):
                self.lint.add("E-PROJECT", rel, "non-Markdown file outside 资料/, 版本稿/, 素材/, Library/模板/ or Inbox/")
                continue
            if rel == TALK_BOARD or parts[1] == "Library":
                self._links(rel, self.lint.read(rel), stems)
                continue
            if len(parts) != 3:
                self.lint.add("E-PROJECT", rel, "unexpected presentation record path")
                continue
            folder = parts[1]
            folders.add(folder)
            fm, body = self._record(rel)
            if name == folder + ".md":
                records.add(folder)
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}_.+", folder):
                    self.lint.add("E-PROJECT", rel, "presentation folder must be named YYYY-MM-DD_<short name>")
                registered |= self._talk(rel, folder, fm, body, stems)
                if fm.get("projects"):
                    self.book.add(rel, fm, body, "presentation")
            # Other Markdown beside the record is a free working note.
            self._links(rel, body, stems)
        for folder in sorted(folders - records):
            self.lint.add("E-PROJECT", "presentations/" + folder, "presentation record <folder>.md is missing")
        for rel in sorted(set(opaque) - registered):
            if not is_office_owner_file(self.lint.files[rel]):
                self.lint.add("E-PROJFILE", rel, "file is not registered in its presentation record")
        # Filed Inbox copies are cleared under K2 once the registering commit exists (presentations.md, Slides).
        for rel in sorted(inbox) if self.lint.check_hash else ():
            try:
                twin = self.verified.get("sha256:" + file_digest(self.lint.files[rel]))
            except OSError:
                continue
            if twin:
                self.lint.add("I-INTAKE" if self.lint.pre_cleanup else "W-PROJECT", rel,
                              "Inbox copy is already registered as %s; clear it under K2" % twin)

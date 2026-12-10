"""Read-only checks for the optional private project and presentation workspaces (stdlib only).

`projects.md` defines `projects/`: project homes, the Markdown proposal master, and one
record per application with its official files and Office version drafts. `presentations.md`
defines `presentations/`: one record per talk with its materials and slide version drafts.
Binary originals are registered by SHA-256 in Markdown and never enter Git.
"""

import re
from collections import Counter, defaultdict

from .common import file_digest, is_office_owner_file, normalized, table_rows, valid_date


PROJECT_TITLES = {
    "E-PROJECT": "Project or presentation record violates the directory or metadata contract of projects.md or presentations.md",
    "E-PROJFILE": "Project or presentation original or version draft is unregistered, missing, or differs from its hash",
    "E-PRIVATE": "Wiki page links into the private projects/ or presentations/ workspace",
    "W-PROJECT": "Project or presentation record needs attention (version gap, stale current version, unresolved block anchor, presentation Inbox copy already registered)",
}

TALK_BOARD = "presentations/报告.md"
TALK_STATUS = ("invited", "preparing", "ready", "delivered", "cancelled")
TALK_OPEN = ("invited", "preparing", "ready")
TALK_TYPES = ("invited", "keynote", "seminar", "workshop", "lecture", "internal")
TALK_OPAQUE = ("Inbox", "资料", "版本稿", "素材", "模板")
TALK_TEMPLATES = "presentations/Library/模板/"
TALK_REQUIRED = ("title", "event", "duration")
PRIVATE_ROOTS = ("projects", "presentations")

PROJECT_STATUS = ("applying", "active", "completed", "declined")
APPLICATION_STAGES = ("preparing", "ready", "submitted", "approved", "declined", "withdrawn")
OPEN_STAGES = ("preparing", "ready")
APPLICATION_KINDS = ("proposal", "midterm", "final", "renewal", "other")
MODULE_TYPES = ("project_module", "project_references")
OPAQUE_DIRS = ("Inbox", "内部资料", "官方资料", "版本稿", "figures")
BOARD = "projects/项目申请.md"
MODULE_BUDGET = 25000
HASH_RE = re.compile(r"sha256:[0-9a-f]{64}")
VERSION_RE = re.compile(r"(.+)_v([1-9][0-9]*)(\.[A-Za-z0-9]+)")
IGNORED_NAMES = (".gitkeep", ".DS_Store", "Thumbs.db")
WIKILINK_RE = re.compile(r"\[\[([^\[\]]+?)\]\]")
LOCAL_PATH_RE = re.compile(r"/Users/[^/\s\"']+/|/home/[^/\s\"']+/|[A-Za-z]:\\\\?Users\\|file://")


def section_table(body, heading):
    """Rows of the first Markdown table under `## heading`, as lists of cells (header first)."""
    lines = body.splitlines()
    start = None
    for i, line in enumerate(lines):
        if re.match(r"^##\s+%s\s*$" % re.escape(heading), line.strip(), re.I):
            start = i + 1
            break
    if start is None:
        return None
    end = len(lines)
    for j in range(start, len(lines)):
        if re.match(r"^#{1,2}\s", lines[j]):
            end = j
            break
    block = lines[start:end]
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


class ProjectLint:
    def __init__(self, lint):
        self.lint = lint
        self.stats = Counter()
        self.paths = []       # files under projects/
        self.talk_paths = []  # files under presentations/
        self.homes = {}  # project folder -> home path
        self.verified = {}  # sha256:<hex> -> registered path whose bytes were checked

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
            for path in sorted(root.rglob("*")):
                rel = normalized(path.relative_to(self.lint.root).as_posix())
                if path.is_symlink():
                    self.lint.add("E-PROJECT", rel, "symbolic link in a private workspace")
                    continue
                if path.is_file():
                    self.lint.files[rel] = path
                    bucket.append(rel)

    @staticmethod
    def is_project(rel):
        """True for any page in a private workspace (projects/ or presentations/)."""
        return rel.split("/", 1)[0] in PRIVATE_ROOTS and "/" in rel

    @staticmethod
    def is_opaque(rel):
        parts = rel.split("/")
        if parts[0] == "projects":
            return any(p in OPAQUE_DIRS for p in parts[1:-1])
        if parts[0] == "presentations":
            return any(p in TALK_OPAQUE for p in parts[1:-1])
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
                self.lint.add("E-PROJFILE", rel, "could not read %s: %s" % (target, error))
                return False
            if actual != expected:
                self.lint.add("E-PROJFILE", rel, "SHA-256 mismatch for %s" % target)
                return False
            self.verified[actual] = target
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
        base = "projects/%s/applications/%s/" % (folder, call)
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
            listed.add(logical)
            if materials_dir == "资料/" and template not in ("", "—", "-"):
                self.lint.add("E-PROJECT", rel, "presentation Files Template stays —; the slide template is in frontmatter template: %s" % template)
            elif template and template not in ("—", "-") and base + materials_dir + template not in official:
                self.lint.add("E-PROJECT", rel, "template is not a registered material in %s: %s" % (materials_dir, template))
            if not current or current in ("—", "-"):
                continue
            m = VERSION_RE.fullmatch(current)
            if current not in drafts or not m:
                self.lint.add("E-PROJECT", rel, "current version is not registered: %s" % current)
            elif int(m.group(2)) != latest.get(logical):
                self.lint.add("W-PROJECT", rel, "current version of %s is not its latest registered version" % logical)
        for logical in sorted(set(lines) - listed):
            self.lint.add("E-PROJECT", rel, "versioned file is missing from the Files table: %s" % logical)
        subs = section_table(body, "Submissions") or []
        for row in subs[1:]:
            if len(row) < 2:
                continue
            for token in re.split(r"\s*[;,，；+、]\s*", plain(row[1])):
                token = plain(token)
                if VERSION_RE.fullmatch(token) and token not in drafts:
                    self.lint.add("E-PROJECT", rel, "submitted version is not registered: %s" % token)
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

    def _check_projects(self, stems):
        # Homes first, so that modules and applications can be checked against them.
        for rel in self.paths:
            parts = rel.split("/")
            if len(parts) == 3 and parts[1] != "Library" and parts[2].endswith(".md"):
                folder = parts[1]
                if not re.fullmatch(r"\d{4}_.+", folder):
                    self.lint.add("E-PROJECT", rel, "project folder must be named YYYY_<short name>")
                elif parts[2] == folder.split("_", 1)[1] + ".md":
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
                    self.lint.add("E-PROJECT", rel, "non-Markdown file outside 内部资料/, 官方资料/, 版本稿/, figures/ or Inbox/")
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
                else:
                    self.lint.add("E-PROJECT", rel, "unexpected file beside the project home")
            elif len(parts) == 4 and parts[2] == "母本":
                self._module(rel, folder, fm, stems)
            elif len(parts) == 5 and parts[2] == "applications" and name == parts[3] + ".md":
                official, drafts = self._application(rel, folder, parts[3], fm, body, stems)
                registered |= official | drafts
            elif len(parts) >= 4 and parts[2] == "applications":
                pass  # free working notes inside an application folder
            else:
                self.lint.add("E-PROJECT", rel, "unexpected project record path")
            self._links(rel, body, stems)
        for folder in sorted(folders - set(self.homes)):
            self.lint.add("E-PROJECT", "projects/" + folder, "project home <short name>.md is missing")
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
        reuse = section_table(body, "Reuse") or []
        if fm.get("status") in ("ready", "delivered") and reuse:
            header = [plain(c).lower() for c in reuse[0]]
            if "public" in header:
                col = header.index("public")
                for row in reuse[1:]:
                    if len(row) > col and plain(row[col]).lower() == "ask":
                        self.lint.add("E-PROJECT", rel, "Reuse row still awaits the owner's public-use decision: %s" % "|".join(row)[:80])
        self.stats["presentations"] += 1
        return materials | drafts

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
                self.lint.add("W-PROJECT", rel, "Inbox copy is already registered as %s; clear it under K2" % twin)

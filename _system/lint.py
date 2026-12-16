#!/usr/bin/env python3
"""Offline, read-only lint for a Research Wiki Vault.

Usage:
    python3 _system/lint.py [--root PATH] [--no-hash] [--strict] [--verbose] [--json]
    python3 _system/lint.py --zone students|projects|presentations|outputs|knowledge
    python3 _system/lint.py --codes

This is the single lint entry point: it runs the knowledge, manifest, student, project and
presentation checks. Machine-checkable protocol rules are authoritative here; `--codes` prints
every finding code with its meaning.
It never writes, repairs, or contacts Zotero. It needs only the Python
standard library (3.8+). An agent without Python performs the same checks by
hand; the protocol does not depend on this file being runnable.

Severity:
    ERROR  a protocol invariant (AGENTS.md, area files, contracts.md) is violated.
    WARN   report-only; needs agent or human judgment.
    INFO   statistics that support maintenance decisions (--verbose lists items).

Not covered (still an agent task): unsourced numbers or quotations, possible
duplicate pages, scientific conflict, and every live Zotero check (attachment
availability, current bytes, live collection membership).

Exit status: 0 when there is no ERROR (and, with --strict, no WARN); 1 otherwise;
2 when the Vault root cannot be read.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

# Keep the read-only checker from leaving __pycache__ in the Vault.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikitools import evidence_reviews, zotero_state  # noqa: E402
from wikitools.reader import visible_lines  # noqa: E402
from wikitools.records import unique_map  # noqa: E402
from wikitools.common import diagnostic, is_office_owner_file, valid_date  # noqa: E402
from wikitools.index import CATALOG_BUDGET, catalog_parts, private_identity, private_locator  # noqa: E402
from wikitools.students import StudentLint, STUDENT_TITLES  # noqa: E402
from wikitools.outputs import OutputLint, TITLES as OUTPUT_TITLES  # noqa: E402
from wikitools.zones import ProjectLint, PROJECT_TITLES, link_targets, private_destination  # noqa: E402

PAGE_DIRS = {
    "wiki/sources": "source",
    "wiki/concepts": "concept",
    "wiki/entities": "entity",
    "wiki/questions": "question",
    "wiki/syntheses": "synthesis",
}
REQUIRED_KEYS = [
    "title", "type", "summary", "aliases", "tags", "sources",
    "status", "needs_review", "created", "updated",
]
LIST_KEYS = ["aliases", "tags", "sources", "source_refs"]
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HASH_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
EXT_KEY_RE = re.compile(r"^zotero:user:(\d+):([A-Z0-9]{8}):([0-9a-f]{64})$")
LOCAL_PATH_RE = re.compile(
    r"/Users/[^/\s\"']+/|/home/[^/\s\"']+/|[A-Za-z]:\\\\?Users\\|file://|Zotero/storage/[A-Z0-9]{8}"
)
EXTERNAL_FIELDS = [
    "provider", "library", "item_key", "attachment_key", "title", "canonical_id",
    "source_url", "paper_version", "content_hash", "open_uri", "captured_at",
    "ingested_at", "ingest_status", "disposition", "duplicate_of", "pages_created",
    "pages_updated", "coverage", "annotations",
]
SOURCE_FIELDS = [
    "source_url", "canonical_id", "content_hash", "captured_at", "ingested_at",
    "disposition", "pages_created", "pages_updated",
]
ITEM_FIELDS = [
    "source_refs", "classification_status", "rules_revision", "memberships_before",
    "planned_add", "planned_remove", "memberships_after", "inbox_status", "reason",
    "updated_at",
]
VALID_DQ_ESCAPES = set('0abtnvfre "/\\N_LPxuU\t')
SUMMARY_SOFT_LIMIT = 200
# Size budgets in UTF-8 bytes (knowledge.md, Budgets). Exceeding one asks for consolidation or a split.
SIZE_BUDGETS = {"concept": 25000, "entity": 12000}
SOURCE_REMINDER = 30000  # I-LONGSOURCE: a reminder, never a reason to compress
# Concepts and Entities at this share of their budget get I-BUDGET: propose a split before squeezing.
NEAR_BUDGET = 0.95
# A hub Entity (a shared model family or dataset) links at least HUB_MIN_SOURCES distinct Source
# pages and grows with every ingest that uses it, so it gets a wider budget (accepted 2026-12-07).
HUB_MIN_SOURCES = 10
HUB_ENTITY_BUDGET = 20000
SOURCE_LINK_RE = re.compile(r"\[\[(wiki/sources/[^\]|#]+)")
FILE_BUDGETS = {"wiki/Home.md": 8000, "_system/STATE.md": 4000}
RELATED_HEADING_RE = re.compile(r"^##\s+(Related Wiki pages|相关\s*Wiki\s*页面|相关页面)\s*$", re.M | re.I)
DATED_HEADING_RE = re.compile(r"^#{2,3}\s+.*\d{4}-\d{2}-\d{2}", re.M)
INJECT_RE = re.compile(
    r"ignore (?:all |any )?(?:previous|prior|above|earlier) (?:instructions|prompts|rules)"
    r"|disregard (?:the |all |any )?(?:previous|prior|above) (?:instructions|prompts|rules)"
    r"|do not (?:tell|inform) the user|you are now (?:a|an|the) "
    r"|(?:忽略|无视)(?:之前|以上|先前|上述|前面)(?:的)?(?:所有)?(?:指令|指示|规则|提示)"
    r"|<\s*/?\s*(?:system|instructions?)\s*>",
    re.I,
)
EVIDENCE_TOKEN_RE = re.compile(r"zotero://[a-z-]+/library/items/[A-Z0-9]{8}(?:\?page=\d+)?|\[\[(raw/[^\]|]+)")

TITLES = {
    "E-EVIDENCE-REVIEW": "Invalid evidence review record",
    "E-FM": "Frontmatter missing, malformed, or violating the page templates (knowledge.md)",
    "E-NAME": "Basename not unique across wiki/",
    "E-LINK": "Wikilink does not resolve",
    "E-FOOTNOTE": "Footnote reference without a definition",
    "E-TWOWAY": "Concept/Entity links a Source that does not link back",
    "E-REF": "Page evidence pointer does not resolve",
    "E-INDEX": "index.md out of sync with wiki pages",
    "E-MANIFEST": "manifest.json record violates reference/manifest.md",
    "E-RAWHASH": "Raw file bytes differ from the registered hash",
    "E-LOCALPATH": "Machine-local path persisted in durable state",
    "W-ANCHOR": "Wikilink heading anchor not found in the target file",
    "W-FOOTNOTE": "Footnote definition never referenced",
    "W-RAW": "Raw file or page source not registered in the manifest",
    "W-DUPHASH": "Same content hash registered more than once without duplicate_of",
    "W-REVIEW": "Page flagged needs_review",
    "W-EVIDENCE": "evidence_basis may be stale or page has no registered evidence",
    "W-PENDING": "Unfinished ingest, annotation, or classification stage",
    "W-SCOPE": "Planned collection change outside the configured managed tree",
    "W-INDEX": "index.md entry needs attention",
    "W-SIZE": "Concept, Entity or system file over its size budget (propose a split)",
    "W-APPEND": "Section appended after Related Wiki pages, or a dated heading (integrate into the body)",
    "W-INJECT": "Instruction-like text aimed at an agent inside a Wiki page",
    "W-CATALOG": "index.md Catalog page over its first-read budget",
    "I-NEARDUP": "Same title or alias on two pages of one type (possible duplicate; merge needs the user)",
    "I-SUMMARY": "Summaries longer than %d characters" % SUMMARY_SOFT_LIMIT,
    "I-ORPHAN": "Non-Source pages with no inbound Wiki link",
    "I-LOCATOR": "Concept/Entity pages with no original-evidence locator in the body",
    "I-BUDGET": "Concept/Entity at 95%+ of its size budget (propose a split or a Synthesis before compressing)",
    "I-LONGSOURCE": "Source page over 30 KB (reminder only; never compress equations, thresholds or setup detail to fit)",
}


TITLES.update(STUDENT_TITLES)
TITLES.update(PROJECT_TITLES)
TITLES.update(OUTPUT_TITLES)


def nfc(s):
    return unicodedata.normalize("NFC", s)


class Lint:
    def __init__(self, root, check_hash=True):
        self.pre_cleanup = False
        self.root = root
        self.check_hash = check_hash
        self.findings = []  # (severity, code, where, message)
        self.files = {}     # NFC posix relative path -> Path
        self.meta = {}      # page -> frontmatter dict
        self.body = {}      # page -> body text
        self.pages = []     # ordinary knowledge pages
        self.stats = {}
        self.evidence_hashes = {}
        self.matched_reviews = 0
        self.student = StudentLint(self)
        self.project = ProjectLint(self)
        self.outputs = OutputLint(self)
        self._headings = {}

    def add(self, code, where, message):
        sev = {"E": "ERROR", "W": "WARN", "I": "INFO"}[code[0]]
        self.findings.append((sev, code, where, message))

    # ---------- file system ----------

    def scan(self):
        for top in ("wiki", "raw", "_system", "inbox", "assets"):
            base = self.root / top
            if not base.is_dir():
                continue
            for p in base.rglob("*"):
                if p.is_file():
                    self.files[nfc(p.relative_to(self.root).as_posix())] = p
        for p in self.root.iterdir():
            if p.is_file():
                self.files[nfc(p.name)] = p

    def read(self, rel):
        return self.files[rel].read_text(encoding="utf-8", errors="replace")

    # ---------- frontmatter ----------

    @staticmethod
    def _dq(s, problems):
        out, i = [], 1
        while i < len(s):
            c = s[i]
            if c == "\\":
                if i + 1 >= len(s):
                    problems.append("dangling backslash in double-quoted scalar")
                    break
                n = s[i + 1]
                if n not in VALID_DQ_ESCAPES:
                    problems.append("invalid escape \\%s in double-quoted scalar" % n)
                out.append(n)
                i += 2
                continue
            if c == '"':
                rest = s[i + 1:].strip()
                if rest and not rest.startswith("#"):
                    problems.append("text after closing quote: %r" % rest[:30])
                return "".join(out)
            out.append(c)
            i += 1
        problems.append("unterminated double-quoted scalar")
        return "".join(out)

    @classmethod
    def _scalar(cls, raw, problems):
        v = raw.strip()
        if v == "" or v in ("~", "null"):
            return None
        if v.startswith('"'):
            return cls._dq(v, problems)
        if v.startswith("'"):
            m = re.match(r"^'((?:[^']|'')*)'\s*(#.*)?$", v)
            if not m:
                problems.append("malformed single-quoted scalar")
                return v
            return m.group(1).replace("''", "'")
        if v.startswith("["):
            if not v.endswith("]"):
                problems.append("unterminated flow list")
                return []
            inner, items, cur, quote = v[1:-1], [], "", None
            for ch in inner:
                if quote:
                    cur += ch
                    if ch == quote and not cur.endswith("\\" + quote):
                        quote = None
                elif ch in "\"'":
                    quote = ch
                    cur += ch
                elif ch == ",":
                    items.append(cur)
                    cur = ""
                else:
                    cur += ch
            if cur.strip():
                items.append(cur)
            return [cls._scalar(x, problems) for x in items if x.strip()]
        v = re.sub(r"\s+#.*$", "", v)
        if v in ("true", "True"):
            return True
        if v in ("false", "False"):
            return False
        return v

    def parse_frontmatter(self, text):
        problems = []
        text = text.lstrip("\ufeff").replace("\r\n", "\n")
        if not text.startswith("---\n"):
            return None, text, ["no frontmatter block"]
        end = text.find("\n---\n", 3)
        if end < 0:
            if text.rstrip().endswith("\n---"):
                end = text.rstrip().rfind("\n---")
            else:
                return None, text, ["frontmatter block is not closed"]
        block, body = text[4:end], text[end + 5:]
        data, key, mode = {}, None, None
        for line in block.split("\n"):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:\s+(.*)|\s*)$", line)
            if m and not line[0].isspace():
                key, val = m.group(1), (m.group(2) or "").strip()
                if key in data:
                    problems.append("duplicate key %s" % key)
                if val in ("|", ">", "|-", ">-", "|+", ">+"):
                    data[key], mode = "", "block"
                elif val == "":
                    data[key], mode = None, "open"
                else:
                    data[key], mode = self._scalar(val, problems), "done"
                continue
            if key is None:
                problems.append("unparsed line: %r" % line[:40])
                continue
            item = re.match(r"^\s*-(?:\s+(.*))?$", line)
            if item and mode in ("open", "list"):
                if not isinstance(data[key], list):
                    data[key] = []
                data[key].append(self._scalar(item.group(1) or "", problems))
                mode = "list"
            elif line[0].isspace() and mode == "block":
                data[key] = (data[key] + " " + line.strip()).strip()
            elif line[0].isspace() and mode in ("done", "open") and not isinstance(data[key], (list, bool)):
                data[key] = ((data[key] or "") + " " + line.strip()).strip()
            else:
                problems.append("unparsed line: %r" % line[:40])
        return data, body, problems

    def load_pages(self):
        for rel in sorted(self.files):
            if not (rel.startswith("wiki/") and rel.endswith(".md")):
                continue
            fm, body, problems = self.parse_frontmatter(self.read(rel))
            self.body[rel] = body
            if rel == "wiki/Home.md":
                self.meta[rel] = fm or {}
                continue
            self.pages.append(rel)
            self.meta[rel] = fm or {}
            for p in problems:
                self.add("E-FM", rel, p)
            if fm is not None:
                self.check_frontmatter(rel, fm)

    def check_frontmatter(self, rel, fm):
        for k in REQUIRED_KEYS:
            if k not in fm:
                self.add("E-FM", rel, "missing required key %s" % k)
        expected = PAGE_DIRS.get(rel.rsplit("/", 1)[0])
        if expected is None:
            self.add("E-FM", rel, "page is outside the five type directories")
        elif fm.get("type") != expected:
            self.add("E-FM", rel, "type %r does not match directory (%s)" % (fm.get("type"), expected))
        if "status" in fm and fm["status"] not in ("active", "archived"):
            self.add("E-FM", rel, "status %r is not active|archived" % fm["status"])
        if "needs_review" in fm and not isinstance(fm["needs_review"], bool):
            self.add("E-FM", rel, "needs_review %r is not a boolean" % fm["needs_review"])
        for k in ("created", "updated"):
            if k in fm and not DATE_RE.match(str(fm[k])):
                self.add("E-FM", rel, "%s %r is not YYYY-MM-DD" % (k, fm[k]))
        if DATE_RE.match(str(fm.get("created", ""))) and DATE_RE.match(str(fm.get("updated", ""))):
            if str(fm["updated"]) < str(fm["created"]):
                self.add("E-FM", rel, "updated is earlier than created")
        for k in ("title", "summary"):
            if k in fm and not (isinstance(fm[k], str) and fm[k].strip()):
                self.add("E-FM", rel, "%s is empty" % k)
        for k in LIST_KEYS:
            if k in fm and fm[k] is not None and not isinstance(fm[k], list):
                self.add("E-FM", rel, "%s is not a list" % k)
        if "evidence_basis" in fm:
            if fm["evidence_basis"] != "single-source":
                self.add("E-FM", rel, "evidence_basis %r is not single-source" % fm["evidence_basis"])
            elif fm.get("type") not in ("concept", "entity"):
                self.add("E-FM", rel, "evidence_basis is defined only for Concept and Entity pages")
        if "question_status" in fm and fm["question_status"] not in ("open", "provisional", "answered", "closed"):
            self.add("E-FM", rel, "question_status %r is not a defined value" % fm["question_status"])

    def lst(self, rel, key):
        v = self.meta.get(rel, {}).get(key)
        return [str(x) for x in v] if isinstance(v, list) else []

    # ---------- links and footnotes ----------

    @staticmethod
    def strip_code(text):
        text = "\n".join(line for _, line in visible_lines([""] + text.splitlines()))
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        return re.sub(r"`[^`\n]*`", "", text)

    @staticmethod
    def norm_heading(s):
        s = re.sub(r"[#|^:\[\]]|%%", " ", nfc(s))
        return re.sub(r"\s+", " ", s).strip().casefold()

    def headings(self, rel):
        cache = self._headings
        if rel not in cache:
            cache[rel] = {
                self.norm_heading(m.group(1))
                for m in re.finditer(r"^#{1,6}\s+(.*?)\s*#*\s*$", self.read(rel), re.M)
            }
        return cache[rel]

    def resolve(self, target, stems, source=None):
        t = nfc(target).strip()
        if not t:
            return "", None
        if source and (t.startswith("./") or t.startswith("../")):
            return self.student.resolve_relative(t, source)
        for cand in (t, t + ".md"):
            if cand in self.files:
                return cand, None
        if "/" not in t:
            hits = stems.get(t[:-3] if t.endswith(".md") else t, [])
            if len(hits) == 1:
                return hits[0], None
            if len(hits) > 1:
                return None, "ambiguous basename (%d candidates)" % len(hits)
        return None, "target not found"

    def check_links(self):
        stems = defaultdict(list)
        for rel in self.files:
            # Private workspaces resolve only by full path from outside them.
            if rel.endswith(".md") and not self.student.is_opaque(rel) and not self.project.is_project(rel):
                stems[rel.rsplit("/", 1)[-1][:-3]].append(rel)
        wiki_stems = Counter(r.rsplit("/", 1)[-1] for r in self.files if r.startswith("wiki/") and r.endswith(".md"))
        for name, n in sorted(wiki_stems.items()):
            if n > 1:
                self.add("E-NAME", name, "%d pages share this basename" % n)

        self.out = defaultdict(set)
        self.inn = defaultdict(set)
        for rel in ["wiki/Home.md"] + self.pages:
            if rel not in self.body:
                continue
            if private_identity(self.read(rel)):
                self.add("E-PRIVATE", rel, "project or output identity in a knowledge page")
            text = self.strip_code(self.body[rel])
            targets = [*link_targets(text), *self.lst(rel, "sources")]
            for target in targets:
                if private_destination(rel, target):
                    self.add("E-PRIVATE", rel, "private workspace destination in Markdown or sources")
            for m in re.finditer(r"\[\[([^\[\]]+?)\]\]", text):
                raw = m.group(1)
                target = re.split(r"\\?\|", raw, maxsplit=1)[0]
                path, _, anchor = target.partition("#")
                hit, why = self.resolve(path, stems, rel)
                if hit is None:
                    if private_destination(rel, path):
                        self.add("E-PRIVATE", rel, "unresolved private workspace target")
                    self.add("E-LINK", rel, "[[%s]] — %s" % (raw[:120], why))
                    continue
                if hit == "":
                    hit = rel
                if self.project.is_project(hit):
                    self.add("E-PRIVATE", rel, "[[%s]]" % raw[:120])
                    continue
                if anchor and not anchor.startswith("^") and hit.endswith(".md") and not self.student.is_opaque(hit):
                    if self.norm_heading(anchor) not in self.headings(hit):
                        self.add("W-ANCHOR", rel, "[[%s]]" % raw[:120])
                if hit != rel and hit.startswith("wiki/") and hit.endswith(".md"):
                    self.out[rel].add(hit)
                    self.inn[hit].add(rel)

            refs = set(re.findall(r"\[\^([^\]\s]+)\](?!:)", text))
            defs = set(re.findall(r"^\[\^([^\]\s]+)\]:", text, re.M))
            for r in sorted(refs - defs):
                self.add("E-FOOTNOTE", rel, "[^%s] has no definition" % r)
            for d in sorted(defs - refs):
                self.add("W-FOOTNOTE", rel, "[^%s] is defined but never referenced" % d)

        for rel in self.pages:
            if self.meta[rel].get("type") not in ("concept", "entity"):
                continue
            for tgt in sorted(self.out[rel]):
                if self.meta.get(tgt, {}).get("type") == "source" and rel not in self.out[tgt]:
                    self.add("E-TWOWAY", rel, "-> %s" % tgt)

    # ---------- index ----------

    def check_index(self):
        if "_system/index.md" not in self.files:
            self.add("E-INDEX", "_system/index.md", "file is missing")
            return
        text = self.read("_system/index.md")
        if private_locator(text):
            self.add("E-PRIVATE", "_system/index.md", "private locator in knowledge metadata")
            return
        entries = {}
        for line in text.splitlines():
            m = re.match(r"^- \[\[([^\]]+)\]\]\s*—\s*(.*)$", line)
            if not m:
                continue
            rel = nfc(m.group(1).split("|")[0].strip())
            rel = rel if rel.endswith(".md") else rel + ".md"
            if rel in entries:
                self.add("E-INDEX", rel, "listed more than once")
            d = re.search(r"updated (\d{4}-\d{2}-\d{2})\s*$", m.group(2))
            entries[rel] = d.group(1) if d else None
        for rel in self.pages:
            if rel not in entries:
                self.add("E-INDEX", rel, "page is missing from the index")
            elif entries[rel] is None:
                self.add("W-INDEX", rel, "index entry has no trailing 'updated YYYY-MM-DD'")
            elif entries[rel] != str(self.meta[rel].get("updated")):
                self.add("E-INDEX", rel, "index date %s != page updated %s" % (entries[rel], self.meta[rel].get("updated")))
        for rel in entries:
            if rel not in self.files:
                self.add("E-INDEX", rel, "index entry has no page")
        if "## Catalog" in text:
            for number, part in enumerate(catalog_parts(text), 1):
                size = len(part.encode())
                if size > CATALOG_BUDGET:
                    self.add("W-CATALOG", "_system/index.md",
                             "Catalog page %d is %d bytes > %d" % (number, size, CATALOG_BUDGET))
        m = re.search(r"^Knowledge pages:\s*(\d+)", text, re.M)
        if m and int(m.group(1)) != len(self.pages):
            self.add("E-INDEX", "_system/index.md", "declares %s knowledge pages, found %d" % (m.group(1), len(self.pages)))

    # ---------- manifest ----------

    def collection_config(self):
        rel = "_system/zotero-collections.md"
        if rel not in self.files:
            return None
        text = "\n".join(line for _, line in visible_lines(self.read(rel).splitlines()))
        inbox, protected, keyed = set(), set(), set()
        parents = {}

        def register(label, key, *, tree=False):
            low = label.strip().casefold()
            if low == "inbox":
                inbox.add(key)
            elif low.startswith("protected"):
                protected.add(key)
            elif tree or low.startswith("managed "):
                keyed.add(key)

        # Both literal starter replacements and Markdown code spans are supported.
        for label, _, key in re.findall(r"^- ([^:\n`]+):[ \t]*(`?)([A-Z0-9]{8})\2(?=[ \t]|$)", text, re.M):
            register(label, key)
        cell = re.compile(r"(`?)([A-Z0-9]{8})\1")
        for line in text.splitlines():
            if not line.startswith("|"):
                continue
            fields = [part.strip() for part in line.split("|")]
            if len(fields) < 4 or not cell.fullmatch(fields[2]):
                continue
            key = fields[2].strip("`")
            register(fields[1], key, tree=True)
            parent = cell.fullmatch(fields[3])
            if parent:
                parents.setdefault(parent[2], set()).add(key)
        # Respect known ancestry even if a child appears first or a table repeats a key.
        pending = list(protected)
        while pending:
            children = parents.get(pending.pop(), set()) - protected
            protected.update(children)
            pending.extend(children)
        managed = keyed - inbox - protected
        user = re.search(r"^- Stable account user ID:[ \t]*(`?)(\d+)\1[ \t]*$", text, re.M)
        if not managed and not inbox and not user and not protected:
            return None
        return {"managed": managed, "inbox": inbox, "protected": protected, "account": user[2] if user else None}

    def check_manifest(self):
        rel = "_system/manifest.json"
        if rel not in self.files:
            self.add("E-MANIFEST", rel, "file is missing")
            self.S, self.E, self.Z = {}, {}, {}
            return
        try:
            M = json.loads(self.read(rel), object_pairs_hook=unique_map)
            if not isinstance(M, dict):
                raise ValueError("expected an object")
            for name in ("sources", "external_sources", "zotero_items"):
                data = M.get(name, {})
                if not isinstance(data, dict) or not all(isinstance(r, dict) for r in data.values()):
                    raise ValueError(name + " must map keys to records")
        except ValueError as e:
            self.add("E-MANIFEST", rel, "invalid JSON: %s" % e)
            self.S, self.E, self.Z = {}, {}, {}
            return
        if M.get("version") not in (1, 2):
            self.add("E-MANIFEST", rel, "version %r is not 1 or 2" % M.get("version"))
        S = self.S = M.get("sources") or {}
        E = self.E = M.get("external_sources") or {}
        Z = self.Z = M.get("zotero_items") or {}
        if private_identity(json.dumps(M, ensure_ascii=False)):
            self.add("E-PRIVATE", rel, "project or output identity in the literature registry")
        if LOCAL_PATH_RE.search(self.read(rel)):
            self.add("E-LOCALPATH", rel, "contains a machine-local path")

        def date_ok(v, nullable=False):
            return (v is None and nullable) or valid_date(v)

        def missing(key, rec, fields):
            gone = [f for f in fields if f not in rec]
            if gone:
                self.add("E-MANIFEST", key, "missing field(s): %s" % ", ".join(gone))

        def pages_ok(key, rec):
            for field in ("pages_created", "pages_updated"):
                values = rec.get(field)
                if not isinstance(values, list) or not all(isinstance(p, str) for p in values):
                    self.add("E-MANIFEST", key, field + " must be a list of page paths")
                    continue
                for p in values:
                    if nfc(p) not in self.files:
                        self.add("E-MANIFEST", key, "%s points to a missing page: %s" % (field, p))
                    elif (p != "wiki/Home.md" and (p.rsplit("/", 1)[0] not in PAGE_DIRS or not p.endswith(".md"))):
                        self.add("E-MANIFEST", key, "%s must point to a knowledge page: %s" % (field, p))

        def completed(key):
            if key in S:
                return S[key].get("ingested_at") is not None
            return key in E and E[key].get("ingest_status") == "complete"

        def dup_ok(key, rec):
            tgt = rec.get("duplicate_of")
            if not tgt:
                return
            seen, cur = {key}, tgt
            while cur:
                if not isinstance(cur, str):
                    self.add("E-MANIFEST", key, "duplicate_of must be a record key")
                    return
                if cur in seen:
                    self.add("E-MANIFEST", key, "duplicate_of forms a cycle or self-reference")
                    return
                seen.add(cur)
                nxt = S.get(cur) or E.get(cur)
                if nxt is None:
                    self.add("E-MANIFEST", key, "duplicate_of target is not registered: %s" % cur)
                    return
                cur = nxt.get("duplicate_of")
            target = S.get(tgt) or E.get(tgt)
            if target.get("content_hash") != rec.get("content_hash"):
                self.add("E-MANIFEST", key, "duplicate_of target has a different content_hash")
            if not completed(tgt):
                self.add("E-MANIFEST", key, "duplicate_of target is not a completed record")

        # Vault raw records
        for key, rec in S.items():
            missing(key, rec, SOURCE_FIELDS)
            if not nfc(key).startswith("raw/"):
                self.add("E-MANIFEST", key, "sources key is not a raw/ path")
            if nfc(key) not in self.files:
                self.add("E-MANIFEST", key, "registered raw file is missing on disk")
            elif HASH_RE.fullmatch(str(rec.get("content_hash"))):
                digest = rec["content_hash"]
                if self.check_hash:
                    try:
                        digest = "sha256:" + hashlib.sha256(self.files[nfc(key)].read_bytes()).hexdigest()
                    except OSError as err:
                        self.add("E-RAWHASH", key, "could not read registered raw file: %s" % err.strerror)
                        digest = None
                if digest == rec["content_hash"]:
                    self.evidence_hashes[key] = digest
                elif digest is not None:
                    self.add("E-RAWHASH", key, "registered %s…, actual %s…" % (rec["content_hash"][:19], digest[:19]))
            if not HASH_RE.match(str(rec.get("content_hash"))):
                self.add("E-MANIFEST", key, "content_hash is not sha256:<64 hex>")
            if rec.get("disposition") not in ("new", "update", "disputed", "no_material", "duplicate", None):
                self.add("E-MANIFEST", key, "disposition %r is not a defined value" % rec.get("disposition"))
            if not date_ok(rec.get("captured_at")) or not date_ok(rec.get("ingested_at"), True):
                self.add("E-MANIFEST", key, "captured_at/ingested_at is not YYYY-MM-DD")
            if rec.get("snapshot_kind") is None and (rec.get("disposition") == "duplicate") != bool(rec.get("duplicate_of")):
                self.add("E-MANIFEST", key, "disposition duplicate and duplicate_of must appear together")
            if rec.get("ingested_at") is None:
                self.add("W-PENDING", key, "raw record has no ingested_at")
            pages_ok(key, rec)
            dup_ok(key, rec)
            if rec.get("snapshot_kind") is not None:
                if rec["snapshot_kind"] != "zotero_annotations":
                    self.add("E-MANIFEST", key, "snapshot_kind %r is not zotero_annotations" % rec["snapshot_kind"])
                if not isinstance(rec.get("source_ref"), str) or rec["source_ref"] not in E:
                    self.add("E-MANIFEST", key, "snapshot source_ref is not a registered external source")
                if not HASH_RE.match(str(rec.get("payload_hash"))):
                    self.add("E-MANIFEST", key, "snapshot payload_hash is not sha256:<64 hex>")

        # External (Zotero) records
        waived = {}
        if any(isinstance(r.get("annotations"), dict) and r["annotations"].get("status") == "failed"
               for r in E.values()) and "_system/log.md" in self.files:
            waived = zotero_state.waivers(self.read("_system/log.md"))
        for key, rec in E.items():
            m = EXT_KEY_RE.match(key)
            if not m:
                self.add("E-MANIFEST", key, "key is not zotero:user:<id>:<attachment>:<sha256>")
            missing(key, rec, EXTERNAL_FIELDS)
            library = rec.get("library")
            if not isinstance(library, dict):
                library = {}
            if rec.get("provider") != "zotero" or library.get("type") != "user":
                self.add("E-MANIFEST", key, "expected provider zotero and a personal user library")
            if m:
                uid, att, digest = m.groups()
                if rec.get("content_hash") != "sha256:" + digest:
                    self.add("E-MANIFEST", key, "content_hash does not match the key digest")
                if rec.get("attachment_key") != att:
                    self.add("E-MANIFEST", key, "attachment_key does not match the key")
                if str(library.get("id")) != uid:
                    self.add("E-MANIFEST", key, "library.id does not match the key")
                if (rec.get("content_hash") == "sha256:" + digest and rec.get("attachment_key") == att
                        and str(library.get("id")) == uid):
                    self.evidence_hashes[key] = rec["content_hash"]
                if rec.get("open_uri") != "zotero://open-pdf/library/items/" + att:
                    self.add("E-MANIFEST", key, "open_uri does not open the registered attachment")
            status, disp = rec.get("ingest_status"), rec.get("disposition")
            if status not in ("incomplete", "complete"):
                self.add("E-MANIFEST", key, "ingest_status %r is not incomplete|complete" % status)
            if disp not in ("new", "update", "disputed", "no_material", "duplicate", None):
                self.add("E-MANIFEST", key, "disposition %r is not a defined value" % disp)
            if status == "complete" and (disp is None or rec.get("ingested_at") is None):
                self.add("E-MANIFEST", key, "complete record lacks disposition or ingested_at")
            if status == "incomplete":
                self.add("W-PENDING", key, "ingest incomplete: %s" % str(rec.get("title"))[:60])
                if disp is not None:
                    self.add("E-MANIFEST", key, "incomplete record already has disposition")
                if rec.get("ingested_at") is not None:
                    self.add("E-MANIFEST", key, "incomplete record already has ingested_at")
            if (disp == "duplicate") != bool(rec.get("duplicate_of")):
                self.add("E-MANIFEST", key, "disposition duplicate and duplicate_of must appear together")
            if not date_ok(rec.get("captured_at")) or not date_ok(rec.get("ingested_at"), True):
                self.add("E-MANIFEST", key, "captured_at/ingested_at is not YYYY-MM-DD")
            cov = rec.get("coverage") if isinstance(rec.get("coverage"), dict) else {}
            if status == "complete" and disp != "duplicate" and not (cov.get("text_pages") or cov.get("visual_pages")):
                self.add("E-MANIFEST", key, "completed non-duplicate has no recorded PDF coverage")
            if cov.get("mode") not in ("standard", "deep", "exhaustive"):
                self.add("E-MANIFEST", key, "coverage.mode %r is not standard|deep|exhaustive" % cov.get("mode"))
            for f in ("text_pages", "visual_pages"):
                v = cov.get(f)
                if not isinstance(v, list) or any(not isinstance(x, int) or isinstance(x, bool) or x < 1 for x in v):
                    self.add("E-MANIFEST", key, "coverage.%s is not a list of 1-based page numbers" % f)
            ann = rec.get("annotations") if isinstance(rec.get("annotations"), dict) else {}
            if ann.get("status") not in ("not_checked", "complete", "failed"):
                self.add("E-MANIFEST", key, "annotations.status %r is not a defined value" % ann.get("status"))
            elif ann["status"] != "complete" and not (ann["status"] == "failed" and key in waived):
                self.add("W-PENDING", key, "annotations %s: %s" % (ann["status"], str(rec.get("title"))[:60]))
            for sp in sorted(zotero_state.list_field(ann, "snapshot_paths",
                                                      lambda msg: self.add("E-MANIFEST", key, msg))):
                if nfc(sp) not in self.files:
                    self.add("E-MANIFEST", key, "annotation snapshot is missing on disk: %s" % sp)
                elif S.get(sp, {}).get("source_ref") != key:
                    self.add("E-MANIFEST", key, "annotation snapshot is not registered back to this source: %s" % sp)
            pages_ok(key, rec)
            dup_ok(key, rec)

        by_hash = defaultdict(list)
        for mp in (S, E):
            for key, rec in mp.items():
                if not rec.get("duplicate_of"):
                    by_hash[str(rec.get("content_hash") or "")].append(key)
        for h, keys in by_hash.items():
            if h and len(keys) > 1:
                self.add("W-DUPHASH", str(h)[:19] + "…", "; ".join(k[-40:] for k in keys))

        # Item classification records
        for key, rec in Z.items():
            missing(key, rec, ITEM_FIELDS)
        zotero_state.check_items(Z, E, self.collection_config(), waived, self.add)

        for r in sorted(self.files):
            if not r.startswith("raw/") or r in S:
                continue
            path = self.files[r]
            if path.name not in (".gitkeep", ".DS_Store", "Thumbs.db") and not is_office_owner_file(path):
                self.add("W-RAW", r, "raw file is not registered in the manifest")

    # ---------- page evidence ----------

    def check_evidence(self):
        reviews = evidence_reviews.read_reviews(self)
        state = self.read("_system/STATE.md") if "_system/STATE.md" in self.files else ""
        for rel in self.pages:
            fm = self.meta[rel]
            srcs, refs = self.lst(rel, "sources"), self.lst(rel, "source_refs")
            for s in srcs:
                if nfc(s) not in self.files:
                    self.add("E-REF", rel, "sources path is missing on disk: %s" % s)
                elif s.startswith("students/") and nfc(s) not in self.student.available:
                    self.add("E-REF", rel, "student evidence must be an original registered in a meeting or note: %s" % s)
                elif s not in self.S and nfc(s) not in self.student.available:
                    self.add("W-RAW", rel, "sources path is not registered in the manifest: %s" % s)
            for r in refs:
                if r not in self.E:
                    self.add("E-REF", rel, "source_refs key is not in external_sources: %s…" % r[:44])
            if LOCAL_PATH_RE.search(self.body.get(rel, "")):
                self.add("E-LOCALPATH", rel, "page body contains a machine-local path")
            n = len(set(srcs) | set(refs))
            if n == 0:
                self.add("W-EVIDENCE", rel, "neither sources nor source_refs is set")
            if rel in reviews:
                current = evidence_reviews.snapshot(self, rel)
                difference = evidence_reviews.changes(reviews[rel], current)
                if difference:
                    self.add("W-EVIDENCE", rel, "evidence changed since review; reassess: " + difference)
                elif not evidence_reviews.eligible(self, rel):
                    self.add("W-EVIDENCE", rel, "review no longer applies to this page type or evidence_basis; reconcile the record")
                else:
                    self.matched_reviews += 1
            elif fm.get("evidence_basis") == "single-source" and n > 1:
                self.add("W-EVIDENCE", rel, "marked single-source but lists %d evidence records" % n)
            if fm.get("type") in ("concept", "entity") and n == 1 and "evidence_basis" not in fm:
                self.add("W-EVIDENCE", rel, "one evidence record but evidence_basis is not set")
            if fm.get("needs_review") is True:
                stem = rel.rsplit("/", 1)[-1][:-3]
                note = "" if stem in state else " (not linked from STATE.md)"
                self.add("W-REVIEW", rel, "needs_review: true" + note)

    # ---------- statistics ----------

    def collect_stats(self):
        types = Counter(self.meta[r].get("type") for r in self.pages)
        self.stats = {
            "pages": len(self.pages),
            "by_type": {t: types.get(t, 0) for t in PAGE_DIRS.values()},
            "matched_evidence_reviews": self.matched_reviews,
            "raw_records": len(self.S),
            "external_records": len(self.E),
            "zotero_items": len(self.Z),
        }
        for rel in self.pages:
            fm = self.meta[rel]
            s = fm.get("summary")
            if isinstance(s, str) and len(s) > SUMMARY_SOFT_LIMIT:
                self.add("I-SUMMARY", rel, "%d characters" % len(s))
            if fm.get("type") != "source" and not (self.inn[rel] - {"wiki/Home.md"}):
                self.add("I-ORPHAN", rel, "no inbound link from another knowledge page")
            if fm.get("type") in ("concept", "entity"):
                if not re.search(r"zotero://open-pdf|\[\[raw/|\[\^", self.body.get(rel, "")):
                    self.add("I-LOCATOR", rel, "no PDF page link, raw link, or footnote")

    # ---------- hygiene: size, accretion, injection, near-duplicates ----------

    def check_hygiene(self):
        for rel in self.pages:
            typ = self.meta[rel].get("type")
            size = len(self.read(rel).encode("utf-8"))
            body = self.strip_code(self.body.get(rel, ""))
            if typ in SIZE_BUDGETS:
                budget, note = SIZE_BUDGETS[typ], ""
                if typ == "entity":
                    linked = {nfc(s.strip()) for s in SOURCE_LINK_RE.findall(body)}
                    if len(linked) >= HUB_MIN_SOURCES:
                        budget, note = HUB_ENTITY_BUDGET, " (hub Entity, %d Sources)" % len(linked)
                if size > budget:
                    self.add("W-SIZE", rel, "%d bytes > %d%s" % (size, budget, note))
                elif size >= NEAR_BUDGET * budget:
                    self.add("I-BUDGET", rel, "%d bytes of %d%s" % (size, budget, note))
            elif typ == "source" and size > SOURCE_REMINDER:
                self.add("I-LONGSOURCE", rel, "%d bytes > %d" % (size, SOURCE_REMINDER))
            m = RELATED_HEADING_RE.search(body)
            if m:
                later = re.findall(r"^##\s+(.+?)\s*$", body[m.end():], re.M)
                if later:
                    self.add("W-APPEND", rel, "after Related Wiki pages: %s" % "; ".join(later))
            for d in DATED_HEADING_RE.finditer(body):
                self.add("W-APPEND", rel, "dated heading: %s" % d.group(0).strip()[:80])
            for i, line in enumerate(body.splitlines(), 1):
                if INJECT_RE.search(line):
                    self.add("W-INJECT", rel, "body line %d: %s" % (i, line.strip()[:80]))
        for rel, budget in FILE_BUDGETS.items():
            if rel in self.files:
                size = len(self.read(rel).encode("utf-8"))
                if size > budget:
                    self.add("W-SIZE", rel, "%d bytes > %d" % (size, budget))
        keys = defaultdict(set)
        for rel in self.pages:
            fm = self.meta[rel]
            for name in [fm.get("title")] + list(fm.get("aliases") or []):
                k = re.sub(r"[\W_]+", "", nfc(str(name or "")).casefold())
                if len(k) >= 3:
                    keys[(fm.get("type"), k)].add(rel)
        seen = set()
        for (typ, k), rels in sorted(keys.items()):
            group = tuple(sorted(rels))
            if len(group) > 1 and group not in seen:
                seen.add(group)
                self.add("I-NEARDUP", group[0], "shares %r with %s" % (k, ", ".join(group[1:])))

    def run(self):
        self.scan()
        self.student.scan()
        self.project.scan()
        self.outputs.scan()
        self.load_pages()
        self.check_links()
        self.student.check()
        self.project.check()
        self.check_index()
        self.check_manifest()
        self.outputs.check()
        self.check_evidence()
        self.check_hygiene()
        self.collect_stats()
        if self.student.stats:
            self.stats["students"] = dict(self.student.stats)
        if self.project.stats:
            self.stats["projects"] = dict(self.project.stats)  # includes presentations
        if self.outputs.stats:
            self.stats["outputs"] = dict(self.outputs.stats)


def evidence_tokens(lint, text):
    """Evidence pointers in one page text: Zotero URIs with page, raw links, frontmatter evidence."""
    fm, body, _ = lint.parse_frontmatter(text)
    tokens = set()
    for m in EVIDENCE_TOKEN_RE.finditer(body):
        tokens.add(nfc(m.group(1).strip()) if m.group(1) else m.group(0))
    for key in ("sources", "source_refs"):
        for v in (fm or {}).get(key) or []:
            tokens.add("%s: %s" % (key, v))
    return tokens


def compare_evidence(lint, root, old, page):
    """Report evidence pointers present in OLD (a file path or a git revision) but missing now."""
    old_path = Path(old)
    if old_path.is_file():
        before = old_path.read_text(encoding="utf-8")
    else:
        r = subprocess.run(["git", "-C", str(root), "show", "%s:%s" % (old, page)],
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            print("Cannot read the earlier page. Check the revision, file and Vault-relative page.", file=sys.stderr)
            return 2
        before = r.stdout
    now_path = root / page
    if not now_path.is_file():
        print("Page not found. Check the Vault-relative page.", file=sys.stderr)
        return 2
    a, b = evidence_tokens(lint, before), evidence_tokens(lint, now_path.read_text(encoding="utf-8"))
    removed, added = sorted(a - b), sorted(b - a)
    print("Evidence pointers in %s: before %d, now %d" % (page, len(a), len(b)))
    for label, items in (("REMOVED", removed), ("added", added)):
        for t in items:
            print("  %s %s" % (label, t))
    print("Result: %s" % ("evidence pointers removed; restore them or justify each removal" if removed else "no evidence pointer removed"))
    return 1 if removed else 0


ZONES = ("knowledge", "students", "projects", "presentations", "outputs")


def zone_of(where):
    head = str(where).split("/", 1)[0]
    return head if head in ZONES[1:] else "knowledge"


def print_codes():
    for code in sorted(TITLES, key=lambda c: ("EWI".index(c[0]), c)):
        print("%-18s %s" % (code, TITLES[code]))
    return 0


def main(argv=None, zone=None):
    ap = argparse.ArgumentParser(description="Offline, read-only lint for a Research Wiki Vault.")
    ap.add_argument("--root", default=None, help="Vault root (default: parent of this script's directory)")
    ap.add_argument("--no-hash", action="store_true", help="skip re-hashing raw files")
    ap.add_argument("--review-snapshot", metavar="PAGE", help="print current evidence JSON for one single-source Concept or Entity")
    ap.add_argument("--compare-evidence", nargs=2, metavar=("OLD", "PAGE"),
                    help="compare evidence pointers of PAGE with OLD (a file path or git revision); exit 1 if any were removed")
    ap.add_argument("--strict", action="store_true", help="exit 1 on warnings as well as errors")
    ap.add_argument("--pre-cleanup", action="store_true",
                    help="strict intake stage only. Report verified presentation Inbox twins as pending K2")
    ap.add_argument("--verbose", "-v", action="store_true", help="list INFO items instead of counts")
    ap.add_argument("--json", action="store_true", help="print findings as JSON")
    ap.add_argument("--zone", choices=ZONES, help="report only one area's findings")
    ap.add_argument("--codes", action="store_true", help="print every finding code with its meaning and exit")
    args = ap.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    if args.codes:
        return print_codes()
    zone = args.zone or zone
    if args.pre_cleanup and (not args.strict or args.no_hash or zone or args.compare_evidence or args.review_snapshot):
        ap.error("--pre-cleanup needs a complete --strict run with hashes")
    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent
    if not (root / "wiki").is_dir() or not (root / "_system").is_dir():
        print("Check --root. The Vault needs wiki and _system directories.", file=sys.stderr)
        return 2

    lint = Lint(root, check_hash=not args.no_hash)
    lint.pre_cleanup = args.pre_cleanup
    try:
        if args.compare_evidence:
            return compare_evidence(lint, root, *args.compare_evidence)
        lint.run()
    except (OSError, UnicodeError) as exc:
        print("Lint incomplete. "+diagnostic(exc), file=sys.stderr)
        return 2
    if args.review_snapshot is not None:
        page = args.review_snapshot
        if not evidence_reviews.eligible(lint, page):
            ap.error("expected a Vault-relative .md path to a single-source Concept or Entity")
        current = evidence_reviews.snapshot(lint, page)
        if not evidence_reviews.valid_snapshot(current):
            ap.error("a review requires multiple cited records and verifiable evidence identities and hashes")
        print(json.dumps(current, ensure_ascii=False, indent=2))
        return 0
    if zone:
        lint.findings = [f for f in lint.findings if zone_of(f[2]) == zone]
    counts = Counter(f[0] for f in lint.findings)
    failed = bool(counts["ERROR"] or (args.strict and counts["WARN"]))

    if args.json:
        print(json.dumps({
            "stats": lint.stats,
            "counts": dict(counts),
            "findings": [dict(zip(("severity", "code", "where", "message"), f)) for f in lint.findings],
        }, ensure_ascii=False, indent=2))
        return 1 if failed else 0

    s = lint.stats
    print("Research Wiki lint (offline, read-only)")
    print("Pages: %d (%s) | raw records %d | external records %d | zotero_items %d%s" % (
        s["pages"], ", ".join("%s %d" % kv for kv in s["by_type"].items()),
        s["raw_records"], s["external_records"], s["zotero_items"],
        "" if lint.check_hash else " | raw hashes not rechecked"))
    if lint.matched_reviews:
        print("Unchanged evidence reviews: %d" % lint.matched_reviews)
    grouped = defaultdict(list)
    for sev, code, where, msg in lint.findings:
        grouped[(sev, code)].append((where, msg))
    for sev in ("ERROR", "WARN", "INFO"):
        for (gs, code), items in sorted(grouped.items()):
            if gs != sev:
                continue
            print("\n%s %s (%d) — %s" % (sev, code, len(items), TITLES.get(code, "")))
            if sev == "INFO" and not args.verbose:
                continue
            for where, msg in items:
                print("  %s: %s" % (where, msg))
    print("\nResult: %d error(s), %d warning(s), %d info item(s)." % (counts["ERROR"], counts["WARN"], counts["INFO"]))
    if not counts["ERROR"] and not counts["WARN"]:
        print("Offline checks pass. Live Zotero availability and semantic review are not covered.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

"""Private group output cards. One record per work, dated events and owned files."""
from collections import Counter, defaultdict
from itertools import combinations
from dataclasses import dataclass
from pathlib import Path
import os
import re

from .common import file_digest, is_office_owner_file, markdown_targets, normalized, valid_date
from .integrity import require, strings
from .reader import headings, narrative
from .records import DOI
from .zones import (HASH_RE, IGNORED_NAMES, LOCAL_PATH_RE, WIKILINK_RE,
                    plain, section_lines, section_table)

BOARD = "outputs/科研成果.md"
KINDS = {"paper": "论文", "patent": "专利", "award": "获奖", "software": "软件与系统",
         "dataset": "数据集", "other": "其他成果"}
STAGES = {"tracking": "跟踪中", "preprint": "预印本", "submitted": "已投稿", "review": "评审中",
          "rejected": "未录用", "accepted": "已录用", "published": "已发表", "filed": "已申请",
          "granted": "已授权", "nominated": "已提名", "awarded": "已获奖", "testing": "测试中",
          "released": "已发布", "delivered": "已交付", "verified": "已验收", "withdrawn": "已撤回",
          "retired": "停止跟踪"}
SPECIFIC = {"paper": {"preprint", "submitted", "accepted", "published", "rejected"},
            "patent": {"filed", "granted"}, "award": {"nominated", "awarded"}}
EVENT_HEAD = ["Date", "Event", "Version", "Source", "Evidence"]
RELATIONS = {"based-on": "基于", "uses": "使用", "implements": "实现", "extends": "扩展",
             "registers": "登记确权", "related": "相关", "distinct-from": "已核为不同成果"}
IDENTIFIERS = {"doi", "volume-doi", "submission", "patent", "grant", "award", "release",
               "registration", "accession", "other"}
TITLES = {"E-OUTPUT": "Invalid output identity, path, event or relationship",
          "E-OUTFILE": "Invalid, missing or unregistered output evidence",
          "W-OUTPUT": "Possible duplicate or incomplete output evidence. Review without merging"}
ID = re.compile(r"OUT-(?:[0-9]{4}|[1-9][0-9]{4,})")
EMPTY = ("", "-", "—", "unknown", "pending", "待核", "未知")
EXTERNAL = re.compile(r"zotero:user:\d+:[A-Z0-9]{8}:[0-9a-f]{64}")


def card_path(rel):
    parts = rel.split("/")
    if len(parts) != 3 or parts[0] != "outputs" or parts[1] not in KINDS.values():
        return False
    match = re.fullmatch(r"(OUT-[0-9]+)-([^\[\]#|^/\\:\x00-\x1f]+)\.md", parts[2])
    return bool(match and ID.fullmatch(match[1]) and match[1] != "OUT-0000" and match[2].strip())


def table(body, heading, header, optional=False):
    """Fail closed on ambiguous headings, broken separators and unparsed rows."""
    count = sum(1 for _, level, name in headings(body.splitlines())
                if level == 2 and name.casefold() == heading.casefold())
    if not count and optional:
        return []
    require(count == 1, "expected one " + heading + " section")
    block = section_lines(body, heading)
    rows = section_table(body, heading)
    require(rows and rows[0] == header and len([s for s in block if s.strip()]) == len(rows) + 1,
            "use exactly one table in " + heading + " with " + ", ".join(header))
    require(all(len(r) == len(header) and all(plain(c) for c in r) for r in rows[1:]),
            "missing or extra field in " + heading)
    return [[plain(c) for c in row] for row in rows[1:]]


def event_rows(body):
    return table(body, "Events", EVENT_HEAD)


def target(value):
    """Keep the full Vault path. Never try basename fallback on a private record."""
    path = re.split(r"\\?\|", value, maxsplit=1)[0].partition("#")[0].strip()
    parts = path.split("/")
    require(len(parts) > 1 and all(p and not p.startswith(".") and p.casefold() != "inbox" for p in parts)
            and "\\" not in path and not any(ord(c) < 32 for c in path), "use a full, safe record link")
    return normalized(path)


def dated(value, as_of):
    if not re.fullmatch(r"[0-9]{4}(?:-[0-9]{2}){0,2}", value):
        return False
    return valid_date(value + {4: "-01-01", 7: "-01", 10: ""}[len(value)]) and value <= as_of


def check_events(fm, rows):
    """Only a supported event may advance a stage. Pending claims stay separate."""
    require(rows, "record a stage with evidence or an explicit tracking decision")
    stage, seen, previous = None, set(), ""
    for day, event, version, source, evidence in rows:
        require(dated(day, fm["as_of"]) or (day == "unknown" and source == "pending"),
                "event date is invalid or later than as_of")
        require(event in STAGES or event in ("revision", "note"), "unknown event")
        require(all(event not in choices or fm["kind"] == key for key, choices in SPECIFIC.items()),
                "event belongs to another kind")
        require(source in ("file", "record", "zotero", "owner", "decision", "pending"),
                "unknown event source")
        require(source != "decision" or event == "tracking", "a tracking decision cannot prove an outcome")
        require(evidence.casefold() not in EMPTY and version.casefold() not in EMPTY,
                "state version or round and evidence, including what remains unknown")
        if source == "pending":
            continue
        occurrence = ("" if event == "submitted" else day, event, version.casefold())
        require(occurrence not in seen, "duplicate event, distinguish submission rounds")
        seen.add(occurrence)
        require(day >= previous or previous.startswith(day), "keep confirmed events in chronological order")
        previous = day
        if event in STAGES:
            stage = event
    require(stage and stage == fm["stage"], "stage differs from the last evidenced stage")


def identifier(value):
    """Compare only identifiers in the same namespace. Volume DOIs are context."""
    scheme, _, token = value.partition(":")
    token = " ".join(normalized(token).casefold().split())
    require(scheme in IDENTIFIERS and token not in EMPTY, "use a scoped external identifier")
    if scheme in ("doi", "volume-doi"):
        doi = DOI.fullmatch(token)
        require(doi, "unrecognized DOI")
        token = doi[1]
    if scheme in ("submission", "award"):
        parts = token.split("/")
        require(len(parts) >= (3 if scheme == "submission" else 4) and all(p.strip() for p in parts),
                "qualify the submission or award by its full scope")
    return scheme, token


def relation_rows(body):
    return table(body, "Relations", ["Relation", "Target", "Basis"], optional=True)


def relations(body):
    edges = []
    for relation, link, basis in relation_rows(body):
        match = WIKILINK_RE.fullmatch(link)
        require(relation in RELATIONS and match and basis.casefold() not in EMPTY,
                "state a named relation, linked output and basis")
        dest = target(match[1]).removesuffix(".md") + ".md"
        require(card_path(dest), "relation must point to a compiled output card")
        edges.append((relation, dest, basis))
    return edges


@dataclass
class Card:
    path: str
    meta: dict
    body: str
    events: list
    edges: list

    @property
    def key(self):
        return self.meta["id"]


def parse_card(lint, rel, text):
    fm, body, issues = lint.parse_frontmatter(text)
    require(not issues and fm and fm.get("type") == "research_output", "invalid output frontmatter")
    for key in ("id", "kind", "title", "stage", "as_of"):
        require(isinstance(fm.get(key), str) and fm[key].strip(), "missing or invalid " + key)
    require(card_path(rel) and ID.fullmatch(fm["id"]) and rel.split("/")[-1].startswith(fm["id"] + "-")
            and KINDS.get(fm["kind"]) == rel.split("/")[1], "kind or permanent ID differs from path")
    require(valid_date(fm["as_of"]) and fm["stage"] in STAGES, "invalid stage or as_of")
    require(fm.get("share", "none") == "none", "sharing is disabled")
    require(not LOCAL_PATH_RE.search(text), "machine-local path on output card")
    for key in ("aliases", "identifiers", "participants", "materials", "material_hashes", "missing_materials"):
        strings(fm.get(key), empty=key != "participants")
    require(all(" · " in p and all(s.strip() for s in p.split(" · ", 1)) for p in fm["participants"]),
            "name each participant and role")
    require(fm["title"].strip().casefold() not in EMPTY and
            all(not re.search(r"[\n\r]|[{}]{2}", s)
                for s in [fm["title"], *fm["aliases"], *fm["participants"]]), "unsafe or placeholder label")
    titles = [label for _, level, label in headings(body.splitlines()) if level == 1]
    require(titles == [fm["title"]], "match the heading to the current output title")
    visible = narrative(body)
    contribution = "\n".join(section_lines(visible, "Contribution") or []).strip()
    require(contribution.casefold() not in EMPTY, "describe the group's contribution")
    rows = event_rows(visible)
    check_events(fm, rows)
    require(len(set(map(identifier, fm["identifiers"]))) == len(fm["identifiers"]),
            "duplicate external identifier")
    return Card(rel, fm, visible, rows, relations(visible))


class OutputLint:
    """The optional output tree is separate from the general knowledge file set."""
    def __init__(self, lint):
        self.lint = lint
        self.cards = {}
        self.files = {}
        self.materials = {}
        self.stats = Counter()

    def error(self, rel, message, code="E-OUTPUT"):
        self.lint.add(code, rel, message)

    def scan(self):
        root = self.lint.root / "outputs"
        if root.is_symlink() or (root.exists() and not root.is_dir()):
            self.error("outputs", "expected an ordinary directory")
            return
        if not root.exists():
            return

        def failed(_):
            self.error("outputs", "unreadable output directory")

        for base, dirs, names in os.walk(root, onerror=failed):
            folder = Path(base)
            for name in sorted(dirs + names):
                path = folder / name
                rel = normalized(path.relative_to(self.lint.root).as_posix())
                if path.is_symlink():
                    self.error(rel, "symbolic link in output workspace")
                    if name in dirs:
                        dirs.remove(name)
                elif name in dirs:
                    if rel == "outputs/Inbox":
                        dirs.remove(name)
                elif name not in IGNORED_NAMES:
                    if not path.is_file() or rel in self.files or rel in self.lint.files:
                        self.error(rel, "unsafe file or duplicate normalized path")
                    elif is_office_owner_file(path):
                        continue
                    elif rel == BOARD or card_path(rel):
                        self.lint.files[rel] = path
                    elif "/Materials/" in rel:
                        self.files[rel] = path
                    else:
                        self.error(rel, "expected an output card or registered original")

    def _register(self, card):
        fm, rel = card.meta, card.path
        keys, hashes = fm["materials"], fm["material_hashes"]
        if len(keys) != len(hashes):
            self.error(rel, "pair every material with its digest", "E-OUTFILE")
        for name, value in zip(keys, hashes):
            name = normalized(name)
            if (not name.startswith(rel[:-3] + "/Materials/") or name not in self.files
                    or any(p.startswith(".") or p.casefold() == "inbox" for p in name.split("/"))
                    or "\\" in name or not HASH_RE.fullmatch(value)):
                self.error(rel, "unsafe, missing or incorrectly registered material", "E-OUTFILE")
                continue
            if self.lint.check_hash:
                try:
                    if "sha256:" + file_digest(self.files[name]) != value:
                        self.error(rel, "material SHA-256 mismatch", "E-OUTFILE")
                        continue
                except OSError:
                    self.error(rel, "unreadable material", "E-OUTFILE")
                    continue
            self.materials[name] = value
        if fm["missing_materials"]:
            if set(fm["missing_materials"]) & set(keys):
                self.error(rel, "file marked present and missing", "E-OUTFILE")
            self.error(rel, "awaiting original, keep its locator", "W-OUTPUT")

    def _references(self, card, existing, external):
        """Resolve links without opening inboxes or following links into another vault."""
        lint = self.lint
        require(all(t.startswith(("https://", "http://", "#")) for t in markdown_targets(card.body)),
                "use full Vault wikilinks for local evidence and records")
        used = set()
        for link in WIKILINK_RE.findall(card.body):
            ref = target(link)
            if ref in existing:
                used.add(ref)
                continue
            if ref.startswith("outputs/"):
                require(ref.removesuffix(".md") + ".md" in self.cards, "dangling output link")
            elif external:
                dest = ref.removesuffix(".md") + ".md"
                require(ref.startswith(("students/", "wiki/", "projects/", "presentations/"))
                        and dest in lint.files and not lint.student.is_opaque(dest)
                        and not lint.project.is_opaque(dest), "missing or unregistered reference")
                _, sep, anchor = re.split(r"\\?\|", link, maxsplit=1)[0].partition("#")
                if sep:
                    require(anchor and not anchor.startswith("^") and
                            lint.norm_heading(anchor) in lint.headings(dest), "missing referenced heading")
        require(set(map(normalized, card.meta["materials"])) <= used, "link each independent original from its card")
        for _, _, _, source, proof in card.events:
            if source == "zotero":
                key = proof.split()[0]
                require(EXTERNAL.fullmatch(key) and (not external or key in lint.evidence_hashes),
                        "unregistered Zotero attachment")
            if source in ("file", "record"):
                refs = WIKILINK_RE.findall(proof)
                require(len(refs) == 1, "cite one exact linked original or record per event")
                ref = target(refs[0])
                if source == "file":
                    require(ref in existing or (not external and not ref.startswith("outputs/")),
                            "file source requires a registered original")
                else:
                    require(ref not in existing and re.match(r"(?:students/[^/]+/(?:Notes|Meetings)|wiki/sources)/", ref)
                            and ("#" in refs[0] or proof.replace("[[" + refs[0] + "]]", "").strip()),
                            "cite a student note, meeting or Source with a precise locator")

    def _relationships(self):
        """Never infer a relation or personal entitlement from names or a file match."""
        declared, seen = set(), set()
        for rel, card in self.cards.items():
            for kind, dest, _ in card.edges:
                if dest == rel or dest not in self.cards:
                    self.error(rel, "self-reference or missing relation target")
                    continue
                pair = frozenset((rel, dest))
                if (kind, pair) in seen:
                    self.error(rel, "duplicate or mirrored relation")
                seen.add((kind, pair))
                if kind in ("distinct-from", "extends"):
                    declared.add(pair)
        labels, ids = defaultdict(set), defaultdict(set)
        for rel, card in self.cards.items():
            fm = card.meta
            for value in [fm["title"], *fm["aliases"]]:
                label = re.sub(r"[\W_]+", "", normalized(value).casefold())
                if label:
                    labels[fm["kind"], label].add(rel)
            for value in fm["identifiers"]:
                scheme, token = identifier(value)
                if scheme not in ("volume-doi", "other"):
                    ids[scheme, token].add(rel)
        for (scheme, _), paths in ids.items():
            if len(paths) > 1:
                self._candidate(paths, "shared " + scheme)
        for paths in labels.values():
            for pair in combinations(sorted(paths), 2):
                if frozenset(pair) not in declared:
                    self._candidate(pair, "title or alias overlap")

    def _candidate(self, paths, reason):
        keys = sorted(self.cards[p].key for p in paths)
        self.error(min(paths), reason + " across " + ", ".join(keys) + ". Check evidence", "W-OUTPUT")

    def _duplicate_files(self, external):
        known = set()
        if external:
            known.update(self.lint.student.available.values())
            known.update(self.lint.project.registered.values())
            known.update(self.lint.evidence_hashes.values())
        for name, digest in self.materials.items():
            if digest in known:
                self.error(name, "bytes already registered. Reuse the original, review identity separately", "E-OUTFILE")
            known.add(digest)

    def check(self, *, external=True):
        for rel in sorted(self.lint.files):
            if not card_path(rel):
                continue
            try:
                card = parse_card(self.lint, rel, self.lint.files[rel].read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                self.error(rel, str(exc) if isinstance(exc, ValueError) and not isinstance(exc, UnicodeError)
                           else "unreadable output card")
                continue
            self.cards[rel] = card
            self.stats[card.meta["kind"]] += 1
            self._register(card)
        for rel in sorted(self.files.keys() - self.materials.keys()):
            self.error(rel, "unregistered output original", "E-OUTFILE")
        self._duplicate_files(external)
        self._relationships()
        existing = set(self.materials)
        if external:
            existing.update(self.lint.student.available)
            existing.update(self.lint.evidence_hashes)
            existing.update(self.lint.project.registered)
        ids = set()
        for rel, card in self.cards.items():
            if card.key in ids:
                self.error(rel, "duplicate permanent OUT identifier")
            ids.add(card.key)
            try:
                self._references(card, existing, external)
            except ValueError as exc:
                self.error(rel, str(exc), "E-OUTFILE")
        if self.materials:
            self.stats["originals"] = len(self.materials)

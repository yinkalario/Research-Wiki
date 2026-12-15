"""Reconcile private deliveries with pinned roles, exact bytes and generated entry points."""
import re

from .boards import version_rows
from .integrity import checked_digest, content, fields, local, page, require, sha, strings
from .reader import narrative, page_text
from .student_boards import publications
from .students import PAPER_MARKERS, paper_lead, receipt_problem
from .zones import BOARD, TALK_BOARD, plain, recorded_events, section_table

AREAS = {"students", "projects", "presentations"}


def material_map(fm):
    refs, hashes = fm.get("materials") or [], fm.get("material_hashes") or []
    require(isinstance(refs, list) and isinstance(hashes, list) and len(refs) == len(hashes)
            and len(set(refs)) == len(refs), "pair each distinct original with its digest")
    return dict(zip(refs, hashes))


def drafts(body):
    rows = (section_table(body, "Versions") or [])[1:]
    result = {}
    for row in rows:
        require(len(row) >= 4, "incomplete version row")
        name, digest = plain(row[1]), plain(row[3])
        require(name not in result and "/" not in name, "repeated or unsafe version identifier")
        result[name] = checked_digest(digest)
    return result


def profiles(spec):
    paper = spec["paper"]
    return list(dict.fromkeys([p for p in (paper["owner"], paper["lead"]) if p]))


def manual(text):
    body = re.sub(r"(?ms)^<!-- generated:(papers|students) sha256=[a-f0-9]{64} -->\r?\n.*?"
                  r"^<!-- /generated:\1 -->(?=\r?$)", "", text)
    return sha(body.rstrip("\r\n").encode())


def protected(root, spec):
    result = {}
    for rel in profiles(spec) + ["students/index.md"]:
        p = local(root, rel, {"students"}, exists=False)
        if p.exists():
            result[rel] = manual(page_text(root, rel, "students"))
    return result


def meeting_dates(root, spec):
    result = {}
    for profile in profiles(spec):
        folder = local(root, profile, {"students"}, exists=False).parent / "Meetings"
        require(folder.resolve() == folder, "unexpected meeting directory")
        result[profile] = sorted(p.name for p in folder.glob("*.md"))
    return result


def originals(root, area, expected, *, incoming=False):
    for path, digest in expected.items():
        checked_digest(digest)
        target = local(root, path, {area}, exists=not incoming)
        if target.exists():
            require(content(target) == digest, "original missing, changed or colliding " + path)


def require_paper(spec, metadata):
    incoming = any(re.fullmatch(r"students/[^/]+/Materials/论文/[^/]+/[^/]+", name)
                   for name in spec["materials"])
    require("paper" in spec or not (incoming or any(k in metadata for k in PAPER_MARKERS)),
            "supply a paper plan and receipts for manuscript intake or updates")


def plan(root, spec):
    fields(spec, {"page", "materials"}, {"drafts", "files", "paper", "keep", "expect", "aliases"})
    rel = spec["page"]
    area = rel.partition("/")[0]
    path = local(root, rel, AREAS, exists=False)
    require(rel.endswith(".md") and isinstance(spec["materials"], dict), "name a compiled record and its materials")
    for key in ("keep", "expect", "aliases"):
        strings(spec.get(key, []), empty=True)
    old, text = page(root, rel, area) if path.exists() else ({}, "")
    visible = narrative(text)
    require(all(s in visible for s in spec.get("keep", [])), "protected text absent before change")
    pinned = {"materials": material_map(old), "drafts": {}, "manual": {}}
    if area == "students":
        require("files" not in spec and "drafts" not in spec, "student records use K1 originals")
        require_paper(spec, old)
        if "paper" in spec:
            fields(spec["paper"], {"owner", "lead", "version", "stage", "receipts"})
            pinned["manual"] = protected(root, spec)
            pinned["meetings"] = meeting_dates(root, spec)
        else:
            require(spec["materials"] or spec.get("expect"), "supply evidence for the student record")
    elif area == "projects" and len(rel.split("/")) == 3:
        require(not ({"paper", "files", "drafts"} & set(spec)) and (spec["materials"] or spec.get("expect")),
                "project home intake requires an original or passage. Register versions on the application")
    else:
        require("paper" not in spec and isinstance(spec.get("files"), dict),
                "state the three roles for each deliverable")
        pinned["drafts"] = drafts(text)
        require(spec["files"] or not (spec.get("drafts") or pinned["drafts"]), "name every versioned deliverable")
        for line in spec["files"].values():
            fields(line, {"current", "confirmed", "actual"})
    for key in ("materials", "drafts"):
        old_map, additions = pinned[key], spec.get(key, {})
        require(isinstance(additions, dict), "expected a file to digest map")
        for name in set(old_map) & set(additions):
            require(old_map[name] == additions[name], "cannot replace prior bytes " + name)
        convert = lambda m: m if key == "materials" else {draft_name(rel, k): v for k, v in m.items()}
        originals(root, area, convert(old_map))
        originals(root, area, convert(additions), incoming=True)
    return pinned


def draft_name(rel, filename):
    require(filename and "/" not in filename, "use a version basename")
    return rel.rpartition("/")[0] + "/版本稿/" + filename


def paper_check(root, spec, before, fm, body):
    rel, expected = spec["page"], spec["paper"]
    error = receipt_problem(fm, page_text(root, rel, "students"), require=True)
    require(not error, rel + " " + str(error))
    owner = expected["owner"]
    require(fm.get("type") == "student_note" and owner.rpartition("/")[0] + "/Notes/" == rel.rpartition("/")[0] + "/"
            and paper_lead(fm) == expected["lead"], "paper owner or current lead differs")
    recorded = re.fullmatch(r"\[\[([^\[\]#|]+)(?:\|[^\]]+)?\]\]", str(fm.get("student")))
    require(recorded and recorded[1].removesuffix(".md") in (owner[:-3], owner.split("/")[-1][:-3]),
            "wrong original student profile")
    require(meeting_dates(root, spec) == before["meetings"], "paper operation changed the meeting list")
    require(fm.get("paper_version") == expected["version"] and fm.get("paper_stage") == expected["stage"],
            "wrong paper version or reported stage " + rel)
    rows = section_table(body, "Archived versions")[1:]
    actual = {plain(row[0]): [plain(v).replace(r"\|", "|") for v in row[1:]] for row in rows}
    require(actual == expected["receipts"], "receipt kind, version or role differs " + rel)
    now = protected(root, spec)
    for path, digest in before["manual"].items():
        require(now.get(path) == digest, "manual text changed " + path)
    author = owner.rpartition("/")[0]
    expected_row = publications([(rel, author, fm)], {author: (owner,)})[-1]
    for profile in profiles(spec):
        text = page_text(root, profile, "students")
        require(text.splitlines().count(expected_row) == 1, "unreachable or stale profile entry " + profile)
    directory = page_text(root, "students/index.md", "students")
    require(rel[:-3] in directory, "missing student directory entry " + rel)


def office_check(root, spec, before, body, area):
    rel = spec["page"]
    talk = area == "presentations"
    versions = drafts(body)
    if talk:
        for row in (section_table(body, "Versions") or [])[1:]:
            if len(row) > 5 and plain(row[1]) not in before["drafts"]:
                based_on = plain(row[5])
                if based_on.startswith("presentations/"):
                    origin, _, expected = based_on.rpartition(",")
                    require(re.fullmatch(r"presentations/(?:Library/模板|[^/]+/版本稿)/[^/]+", origin),
                            "unrecognized slide base or missing hash")
                    originals(root, area, {origin: expected.strip()})
    require(versions == {**before["drafts"], **spec.get("drafts", {})}, "wrong version inventory " + rel)
    originals(root, area, {draft_name(rel, k): v for k, v in versions.items()})
    rows = (section_table(body, "Files") or [])[1:]
    current = {plain(row[0]): plain(row[2]) for row in rows}
    require(len(rows) == len(current) and set(current) == set(spec["files"]), "deliverable list differs")
    for name, key in (("Confirmations", "confirmed"), ("Deliveries" if talk else "Submissions", "actual")):
        events, errors = recorded_events(body, name, versions, proof=True)
        require(not errors, "; ".join(errors))
        for logical, line in spec["files"].items():
            latest = None if current[logical] in ("", "—", "-") else current[logical]
            require(line["current"] == latest and (not latest or latest in versions), "wrong current " + logical)
            event = events.get(logical)
            fact = [event[0], event[1], *event[3:]] if event else None
            require(line[key] == fact, "wrong " + name + " version, date or proof for " + logical)
    board = page_text(root, TALK_BOARD if talk else BOARD, area).splitlines()
    require(any("[["+rel[:-3]+"\\" in row for row in board), "missing record on board " + rel)
    for row in version_rows(rel, body, talk):
        require(board.count(row) == 1, "missing, stale or repeated board row for " + rel)


def check(root, spec, before, observed=None):
    rel = spec["page"]
    area = rel.partition("/")[0]
    fm, body = page(root, rel, area)
    actual = material_map(fm)
    require(actual == {**before["materials"], **spec["materials"]}, "wrong material identity or registration")
    originals(root, area, actual)
    visible = narrative(body)
    for text in spec.get("keep", []) + spec.get("expect", []):
        require(text in visible, "missing passage in " + rel)
    require(all(alias in (fm.get("aliases") or []) for alias in spec.get("aliases", [])), "record lost an alias")
    if area == "students":
        require_paper(spec, fm)
        if "paper" in spec:
            paper_check(root, spec, before, fm, body)
    elif area == "projects" and len(rel.split("/")) == 3:
        require(fm.get("type") == "project", "expected a project home record")
        require("[["+rel[:-3]+"\\" in page_text(root, BOARD, area), "missing project on board " + rel)
    else:
        require(fm.get("type") == ("application" if area == "projects" else "presentation"), "record type differs")
        if fm.get("status") == "delivered" or fm.get("stage") == "submitted":
            require(any(line["actual"] for line in spec["files"].values()),
                    "claimed submission or delivery without a recorded event")
        office_check(root, spec, before, body, area)
    return dict(page=rel, originals=len(actual), verified_against_intent=True)

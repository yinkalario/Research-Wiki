#!/usr/bin/env python3
"""Replay a synthetic Research Wiki walkthrough with the deployed, offline lint.

Run from a clean v4 starter: python3 tests/student_workflow_smoke.py
Optional: --starter PATH, or --keep NEW_DIRECTORY to inspect both walkthroughs.
Only v3 tool/template files are copied. No academic or student data is read.

Two disposable examples are constructed by explicit reference filing decisions.
The real lint runs as a subprocess; the remaining checks read the saved files.
For agent/user acceptance, open the retained example and try these READ-ONLY
prompts. The fixture does not implement or evaluate a chat/recommendation model.

  student-only: Prepare the next meeting. What changed between 2030-03-04
    and 2030-03-11? Identify the open task, late source and reading note.
    Expected: one run -> three; timing offset remains; the late note belongs
    with the first morning report; the independent reading note stays separate.
  with-paper: Which paper was suggested? What made it unsuitable here?
    Prepare the next meeting and explain any suppressed repeat.
    Expected: Paper A used two reference channels; only one is available.
    With no new evidence to revisit this, return zero papers. Follow up asking
    which evidence would make a second-channel approach worth reconsidering.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

NAME = "Researcher A"
OWNER = "students/2030_Researcher A"
PROFILE = OWNER + "/Researcher A.md"
EARLY = "2030-03-04"
LATER = "2030-03-11"
PAPER = "wiki/sources/Synthetic Paper A.md"
PAPER_LINK = "[[wiki/sources/Synthetic Paper A]]"
RAW = "raw/other/synthetic-paper-a.txt"
PAPER_TEXT = "Synthetic Paper A. Fixture only. Section 2: offset estimation requires two independent reference channels.\n"
OPEN_TASK = "Estimate the timing offset with one reference channel."
REASON = "Only one reference channel is available."
REPORT = "Morning: one run completed. Open task: estimate the timing offset.\n"
LATE = "Late note for the morning session: the available device has a single reference channel.\n"


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def save(root, relative, value):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def read(root, relative):
    return (root / relative).read_text(encoding="utf-8")


def digest(path):
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def note_path(date, suffix=""):
    return f"{OWNER}/Meetings/{date} {NAME}{suffix}.md"


def link(relative):
    return "[[" + (relative[:-3] if relative.endswith(".md") else relative) + "]]"


def initialize(starter, root):
    # An allowlist prevents copying any private knowledge or local configuration.
    tools = ["_system/lint.py", "_system/build.py", "_system/student_lint.py", "_system/project_lint.py"]
    tools += sorted("_system/wikitools/" + p.name for p in (starter / "_system/wikitools").glob("*.py"))
    for relative in (*tools,
                     "_system/templates/student.md", "_system/templates/meeting.md",
                     "_system/templates/student_note.md", "_system/templates/source.md",
                     "_system/knowledge.md", "_system/students.md", "_system/contracts.md",
                     "_system/DECISIONS.md", "AGENTS.md"):
        destination = root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(starter / relative, destination)
    for directory in ("wiki/sources", "_system", "raw/other", f"{OWNER}/Inbox", f"{OWNER}/Notes"):
        (root / directory).mkdir(parents=True, exist_ok=True)
    save(root, "_system/index.md", "# Fixture index\n\nKnowledge pages: 0\n")
    save(root, "_system/manifest.json", json.dumps(
        {"version": 2, "last_updated": None, "sources": {}, "external_sources": {}, "zotero_items": {}}))
    template = read(root, "_system/templates/student.md")
    for marker, value in {"{{name}}": NAME, "{{year}}": "2030"}.items():
        template = template.replace(marker, value)
    save(root, PROFILE, template)


def register(root, delivery, existing, date, category="组会汇报"):
    """Model one explicit filing decision in the example; preserve inbox copies."""
    supplied = root / OWNER / "Inbox" / delivery
    fingerprint = digest(supplied)
    for prior in existing:
        if digest(root / prior) == fingerprint:
            return prior
    target = f"{OWNER}/Materials/{category}/{date or 'undated'}_{supplied.name}"
    target_path = root / target
    target_path.parent.mkdir(parents=True, exist_ok=True)
    check(not target_path.exists(), "fixture unexpectedly attempted to overwrite a material")
    shutil.copyfile(supplied, target_path)
    existing.append(target)
    return target


def record(root, relative, template_name, date, materials, body):
    value = read(root, f"_system/templates/{template_name}.md")
    for marker, replacement in {"{{date}}": date, "{{name}}": NAME, "{{year_name}}": "2030_Researcher A",
                                "{{title}}": "Independent reading"}.items():
        value = value.replace(marker, replacement)
    for field, values in (("materials", materials), ("material_hashes", [digest(root / m) for m in materials])):
        if values:
            value = value.replace("\n" + field + ": []", "\n" + field + ":\n" + "\n".join("  - " + json.dumps(v, ensure_ascii=False) for v in values))
    save(root, relative, value + "\n" + body + "\n")


def first_meetings(root):
    location = note_path(EARLY)
    attachments = []
    save(root, OWNER + "/Inbox/report.txt", REPORT)
    primary = register(root, "report.txt", attachments, EARLY)
    body = "Morning report, line 1: one run completed.\nOpen task: " + OPEN_TASK
    record(root, location, "meeting", EARLY, attachments, body)
    # A renamed delivery arrives after the initial record exists.
    save(root, OWNER + "/Inbox/copy-of-report.txt", REPORT)
    duplicate = register(root, "copy-of-report.txt", attachments, EARLY)
    check(duplicate == primary and len(attachments) == 1, "renamed identical report was filed twice")
    save(root, OWNER + "/Inbox/late-note.txt", LATE)
    register(root, "late-note.txt", attachments, EARLY)
    record(root, location, "meeting", EARLY, attachments, body + "\nLate correction: see late-note.txt, line 1.")
    afternoon = note_path(EARLY, " - afternoon")
    save(root, OWNER + "/Inbox/afternoon.txt", "Afternoon: reviewed equipment availability. No new run.\n")
    second = []
    register(root, "afternoon.txt", second, EARLY)
    record(root, afternoon, "meeting", EARLY, second, "Separate afternoon discussion: reviewed equipment availability.")
    standalone = OWNER + "/Notes/Independent reading.md"
    save(root, OWNER + "/Inbox/reading-excerpt.txt", "Independent reading exercise. Log clock settings for each run.\n")
    note_material = []
    register(root, "reading-excerpt.txt", note_material, "", "其他")
    record(root, standalone, "student_note", "", note_material, "Undated reading note. Record clock settings on every run.")
    save(root, PROFILE, read(root, PROFILE) + "\n" + "\n".join(map(link, (location, afternoon, standalone))) + "\n")
    return primary


def next_meeting(root):
    location = note_path(LATER)
    save(root, OWNER + "/Inbox/week-two.txt", "Three runs completed. Timing offset remains unresolved.\n")
    attachments = []
    register(root, "week-two.txt", attachments, LATER)
    record(root, location, "meeting", LATER, attachments,
           f"Compared with {link(note_path(EARLY))}, three runs completed. Open task: {OPEN_TASK}")
    save(root, PROFILE, read(root, PROFILE) + f"\n{link(location)} — three runs completed. Open task: {OPEN_TASK}\n")


def add_paper_and_decision(root):
    date = "2030-03-05"
    save(root, RAW, PAPER_TEXT)
    value = read(root, "_system/templates/source.md").replace("{{date}}", date).replace("{{title}}", "Synthetic Paper A")
    metadata = value.split("---\n", 2)[1].replace('summary: ""', 'summary: "An artificial two-channel offset test."')
    metadata = metadata.replace("sources: []", "sources:\n  - " + RAW)
    save(root, PAPER, "---\n" + metadata + "---\n\n# Synthetic Paper A\n\nSection 2 describes a two-channel control.[^paper]\n\n[^paper]: " + RAW + ", Section 2.\n")
    manifest = json.loads(read(root, "_system/manifest.json"))
    manifest["last_updated"] = date
    manifest["sources"][RAW] = {"source_url": None, "canonical_id": None, "content_hash": digest(root / RAW),
        "captured_at": date, "ingested_at": date, "disposition": "new", "pages_created": [PAPER], "pages_updated": []}
    save(root, "_system/manifest.json", json.dumps(manifest, indent=2) + "\n")
    save(root, "_system/index.md", "# Fixture index\n\nKnowledge pages: 1\n\n- " + PAPER_LINK + " — Two-channel control. updated " + date + "\n")
    # The advisor explicitly saves a recommendation and its later rejection.
    save(root, PROFILE, read(root, PROFILE) + "\n## Recorded reading decision\n\n| Date | Paper | Decision | Reason |\n"
        + "|---|---|---|---|\n| 2030-03-05 | " + PAPER_LINK + " | Suggested | Timing offset, section 2. |\n"
        + "| 2030-03-06 | " + PAPER_LINK + " | Unsuitable | " + REASON + " |\n")


def run_lint(root, error=None):
    command = [sys.executable, str(root / "_system/lint.py"), "--root", str(root), "--json", "--strict"]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    result = subprocess.run(command, capture_output=True, text=True, env=env)
    if result.returncode not in (0, 1):
        raise RuntimeError(result.stderr or result.stdout)
    report = json.loads(result.stdout)
    if error:
        check(result.returncode == 1 and any(f["code"] == error for f in report["findings"]), str(report))
    else:
        check(result.returncode == 0, str(report["findings"]))
    return report["stats"]


def saved_state(root, paper):
    morning = read(root, note_path(EARLY))
    afternoon = read(root, note_path(EARLY, " - afternoon"))
    shelf = root / OWNER / "Materials" / "组会汇报"
    early = sorted(p.name for p in shelf.iterdir() if p.name.startswith(EARLY))
    check(early == [EARLY + "_afternoon.txt", EARLY + "_late-note.txt", EARLY + "_report.txt"],
          "duplicate delivery, late attachment, or afternoon attachment misfiled")
    check("late-note.txt" in morning and "afternoon.txt" not in morning and "afternoon.txt" in afternoon,
          "same-day record boundaries were lost")
    check(OPEN_TASK in morning and OPEN_TASK in read(root, note_path(LATER)), "open task did not carry forward")
    check("three runs" in read(root, note_path(LATER)), "week-two progress missing")
    check("date:" not in read(root, OWNER + "/Notes/Independent reading.md").split("---\n")[1],
          "unknown date of independent note was guessed")
    profile = read(root, PROFILE)
    check(link(note_path(LATER)) in profile and link(OWNER + "/Notes/Independent reading.md") in profile,
          "profile lacks a meeting or an independent note")
    stats = run_lint(root)
    check(stats["students"]["meetings"] == 3 and stats["students"]["notes"] == 1, str(stats))
    if not paper:
        check(stats["pages"] == 0 and not list((root / "wiki/sources").glob("*.md")), "student-only path created a paper")
        return
    check(NAME not in read(root, PAPER) + read(root, "_system/index.md"), "literature index or paper leaks student name")
    decisions = [row.split(" | ") for row in profile.splitlines() if row.startswith("| 2030-") and PAPER_LINK in row]
    check([row[2] for row in decisions] == ["Suggested", "Unsuitable"], "advisor decision was lost or repeated")
    check(REASON in decisions[-1][3], "the reason for declining the paper was lost")
    # This deterministic reference view reads the decision written before meeting 2.
    # It only checks a recorded rejection; suitability of a paper needs human/agent review.
    shortlist = [PAPER_LINK] if decisions[-1][2] != "Unsuitable" else []
    check(not shortlist, "repeat proposal despite unchanged reason")
    check(PAPER_LINK not in read(root, note_path(LATER)), "week-two meeting silently renewed a declined recommendation")


def replay(starter, destination):
    for scenario in ("student-only", "with-paper"):
        root = destination / scenario
        initialize(starter, root)
        primary = first_meetings(root)
        if scenario == "with-paper":
            add_paper_and_decision(root)
        next_meeting(root)
        saved_state(root, scenario == "with-paper")
        # Negative control proves that the actual deployed lint examines these bytes.
        original = (root / primary).read_bytes()
        (root / primary).write_bytes(original + b"Changed after registration.\n")
        run_lint(root, "E-MATERIAL")
        (root / primary).write_bytes(original)
        run_lint(root)
        print(scenario + ": PASS (saved state, strict full-hash lint, tamper detection, restored strict lint)")
    print("Discussion and paper relevance require the manual prompts in this file's header.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--starter", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--keep", type=Path, help="create a new directory for inspecting the two synthetic Vaults")
    args = parser.parse_args()
    if args.keep:
        args.keep.mkdir(parents=True, exist_ok=False)
        replay(args.starter, args.keep)
    else:
        with TemporaryDirectory(prefix="research-wiki-smoke-") as folder:
            replay(args.starter, Path(folder))


if __name__ == "__main__":
    main()

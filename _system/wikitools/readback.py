"""Read-only round-trip from natural prompts using the ordinary lookup CLI."""
import json
from pathlib import Path
import re
import subprocess
import sys

from .integrity import fields, local, require, strings
from .reader import ZONES, page_text

SYSTEM = Path(__file__).resolve().parents[1]


def targets(plan):
    required = {s["page"] for s in plan.get("records", [])}
    for spec in plan.get("sources", []):
        required.update(spec["pages"])
    for spec in plan.get("protect", []):
        required.update(spec["into"])
    return required


def validate(plan):
    required = targets(plan)
    covered = set()
    for ask in plan.get("find", []):
        fields(ask, {"area", "question", "targets"})
        area = ask["area"]
        require(area in ZONES, "choose a single area")
        question = ask["question"]
        strings([question])
        require(".md" not in question.casefold() and not any(a+"/" in question for a in ZONES)
                and not re.search(r"[\r\n\x00]|[a-f0-9]{64}", question, re.I),
                "ask a natural question without a path or digest")
        strings(ask["targets"])
        for path in ask["targets"]:
            require(path.startswith(area+"/") and path.endswith(".md"), "target outside question scope")
            covered.add(path)
    require(required <= covered, "add independent find questions for " + ", ".join(sorted(required-covered)))


def run(root, *args):
    argv = [sys.executable, "-B", str(SYSTEM/"lookup.py"), "--root", str(root), *args]
    result = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=90)
    require(result.returncode == 0 and b"Stale or missing index" not in result.stderr,
            "lookup incomplete or stale, rebuild and retry " + args[0])
    return result.stdout.decode()


def locate(root, area, question, expanded):
    """Only the authorized area and natural wording cross into the search process."""
    prompt = "--question=" + question
    if area == "wiki":
        if expanded:
            output = run(root, "search", "--expand", "--all", "--paths-only", prompt)
            paths = json.loads(output)
        else:
            output = run(root, "search", "--verify", prompt)
            paths = [p+".md" for p in re.findall(r"^- \[\[(wiki/[^#|\]]+)\]\] — ", output, re.M)]
            if "- [[Home]] · semantic navigation" in output:
                paths.append("wiki/Home.md")
    else:
        output = run(root, "records", "--area", area, prompt, *(["--all"] if expanded else []))
        paths = re.findall("^(" + area + r"/.+?\.md) · ", output, re.M)
    return paths, len(output.encode())


def verify(root, plan):
    validate(plan)
    report = []
    for ask in plan.get("find", []):
        area, question = ask["area"], ask["question"]
        found, byte_count = locate(root, area, question, False)
        missing = set(ask["targets"]) - set(found)
        expanded_positions = []
        calls = 1
        if missing:
            more, size = locate(root, area, question, True)
            expanded_positions = [n for n, candidate in enumerate(more, 1) if candidate in missing]
            byte_count += size
            calls += 1
            found = list(dict.fromkeys(found+more))
        require(set(ask["targets"]) <= set(found), "readback missed " +
                ", ".join(sorted(set(ask["targets"])-set(found))) + ". Inspect the record and its entry points")
        for discovered in found:
            if discovered in ask["targets"]:
                local(root, discovered, {area})
                value = run(root, "read", discovered, "--area", area, "--all")
                require(value and value == page_text(root, discovered, area), "readback changed " + discovered)
                calls += 1
                byte_count += len(value.encode())
        report.append(dict(area=area, matched=len(ask["targets"]), expanded=bool(missing),
                           expanded_positions=expanded_positions, calls=calls, stdout_bytes=byte_count))
    return report


def committed(root, revision, receipt):
    require(re.fullmatch(r"HEAD|[a-f0-9]{7,64}", revision), "use HEAD or a local commit hash")

    def git(*args):
        result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, timeout=90)
        require(result.returncode == 0, "cannot verify local Git snapshot, keep originals and check on commit machine")
        return result.stdout

    require(Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve() == root.resolve(),
            "the Vault must be the repository root")
    actual = git("rev-parse", "--verify", revision+"^{commit}").decode().strip()
    require(actual == git("rev-parse", "HEAD").decode().strip(), "post-check requires the current commit")
    plan = receipt["plan"]
    names = targets(plan)
    originals = {s["ref"] for s in plan.get("sources", []) if s["ref"].startswith("raw/")}
    if plan.get("sources"):
        names.update({"_system/manifest.json", "_system/index.md"})
    for position, record in enumerate(plan.get("records", [])):
        rel = record["page"]
        originals.update(record["materials"])
        originals.update(rel.rpartition("/")[0]+"/版本稿/"+p for p in record.get("drafts", {}))
        if "paper" in record:
            names.update(["students/index.md", record["paper"]["owner"]])
            if record["paper"]["lead"]:
                names.add(record["paper"]["lead"])
        if rel.startswith("projects/"):
            names.update(["projects/项目申请.md", "projects/科研项目.md"])
            if rel.endswith("/04_项目成果/项目成果.md") and (root/"outputs").is_dir():
                names.add("outputs/科研成果.md")
        if rel.startswith("presentations/"):
            names.add("presentations/报告.md")
            if (root/"projects").is_dir():
                names.add("projects/科研项目.md")
        if rel.startswith("outputs/"):
            names.add("outputs/科研成果.md")
            originals.update(receipt["before"]["records"][position]["materials"])
            originals.update(record["output"].get("linked", {}))
    for name in names:
        require(git("show", actual+":"+name) == (root/name).read_bytes(), "uncommitted or changed " + name)
    if originals:
        require(not git("--literal-pathspecs", "ls-files", "-z", "--", *sorted(originals)),
                "original files unexpectedly entered Git, stop before cleanup")
    require(not git("status", "--porcelain", "--untracked-files=normal", "--", "wiki", "_system",
                    "students", "projects", "presentations", "outputs"), "inspect uncommitted records before completion")
    return actual


def gate(root):
    """Independent read-only checks. Regeneration remains a deliberate writer operation."""
    for script, flag in (("build.py", "--check"), ("lint.py", "--strict")):
        flags = [flag, "--pre-cleanup", "--json"] if script == "lint.py" else [flag]
        result = subprocess.run([sys.executable, "-B", str(SYSTEM/script), "--root", str(root), *flags],
                                capture_output=True)
        require(result.returncode == 0, "run _system/" + script + " " + flag + " and inspect the findings")
    return sum(f["code"] == "I-INTAKE" for f in json.loads(result.stdout)["findings"])

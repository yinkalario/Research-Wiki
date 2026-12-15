"""Deterministic student directory and manuscript tables in protected Markdown regions."""
from collections import defaultdict
import hashlib
import re

from .boards import cell, link
from .common import normalized, valid_date
from .students import PAPER_MARKERS, paper_lead, paper_problem

DIRECTORY = "students/index.md"


def digest(text):
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def replace_region(rel, text, name, lines):
    """Preserve all content outside a single marker pair. Do not swallow manual edits."""
    start = "<!-- generated:" + name
    stop = "<!-- /generated:" + name + " -->"
    value = "\n".join(lines).rstrip() + "\n"
    block = "%s sha256=%s -->\n%s%s" % (start, digest(value), value, stop)
    if start not in text and stop not in text:
        return text + ("" if not text or text.endswith("\n\n") else "\n" if text.endswith("\n") else "\n\n") + block + "\n"
    match = re.search(r"(?ms)^" + re.escape(start) + r" sha256=([0-9a-f]{64}) -->\r?\n(.*?)^"
                      + re.escape(stop) + r"(?=\r?$)", text)
    if (not match or text.count(start) != 1 or text.count(stop) != 1 or digest(match[2]) != match[1]):
        raise ValueError(rel + " has an edited or damaged " + name + " region. Preserve edits before rebuilding")
    return text[:match.start()] + block + text[match.end():]


def student_records(lint):
    profiles, meetings, papers = {}, defaultdict(list), {}
    stems = defaultdict(list)
    records = []
    lint.student.scan()
    if any(code == "E-STUDENT" for _, code, _, _ in lint.findings):
        raise ValueError("Unsafe student tree. Run lint first")
    for rel in sorted(lint.student.paths):
        parts = rel.split("/")
        if (not rel.endswith(".md") or len(parts) not in (3, 4) or parts[1] == "Library"
                or parts[2] in ("Inbox", "Materials")):
            continue
        text = lint.files[rel].read_bytes().decode("utf-8")
        fm, _, issues = lint.parse_frontmatter(text)
        if issues or not fm:
            raise ValueError("Cannot read student record " + rel)
        owner = parts[1]
        if len(parts) == 3:
            if fm.get("type") != "student" or owner in profiles:
                raise ValueError("Ambiguous student profile " + rel)
            profiles[owner] = (rel, fm, text)
            stems[parts[-1][:-3]].append(rel)
        elif parts[2] == "Meetings":
            day = fm.get("date")
            if (fm.get("type") != "meeting" or not valid_date(day) or not parts[3].startswith(day + " ")):
                raise ValueError("Invalid meeting date " + rel)
            meetings[owner].append((day, rel))
            records.append((rel, owner, fm))
        elif parts[2] == "Notes" and any(k in fm for k in PAPER_MARKERS):
            problem = paper_problem(rel, fm, text)
            if problem or fm.get("type") != "student_note":
                raise ValueError(rel + ": " + (problem or "wrong record type"))
            papers[rel] = (owner, fm)
            records.append((rel, owner, fm))
    for rel, owner, fm in records:
        match = re.fullmatch(r"\[\[([^\[\]#|]+)(?:\|[^\]]*)?\]\]", str(fm.get("student", "")))
        if (not match or owner not in profiles or
                lint.resolve(match[1], stems, rel)[0] != profiles[owner][0]):
            raise ValueError("Check profile ownership before building " + rel)
    return profiles, meetings, papers


def recent(rows):
    if not rows:
        return "暂无记录"
    day = max(date for date, _ in rows)
    latest = sorted(path for date, path in rows if day == date)
    return " · ".join(link(path, day if len(latest) == 1 else path.rsplit("/", 1)[-1][:-3]) for path in latest)


def publications(rows, profiles):
    lines = ["## 论文进展", ""]
    if not rows:
        return lines + ["暂无单独登记的论文档案。"]
    lines += ["| 论文 | 已归档版本 | 阶段 | 截至 | 下一步 | 当前负责人 | 原始归属 |", "|---|---|---|---|---|---|---|"]
    for rel, owner, fm in rows:
        lead = paper_lead(fm)
        home = profiles[owner][0]
        fields = [link(rel, normalized(fm["paper"])), cell(fm["paper_version"]), cell(fm["paper_stage"]),
                  fm["paper_as_of"], cell(fm["paper_next"]), profile_link(lead) if lead else "待确认",
                  profile_link(home)]
        lines.append("| " + " | ".join(fields) + " |")
    return lines


def profile_link(path):
    return link(path, path.rsplit("/", 1)[-1][:-3])


def generate(lint):
    profiles, meetings, papers = student_records(lint)
    path = lint.root / DIRECTORY
    text = path.read_bytes().decode("utf-8") if path.is_file() else "# 学生研究目录\n"
    if not profiles:
        if "<!-- generated:students" in text:
            raise ValueError("All student profiles missing. Check sync before rebuilding")
        return
    by_profile = defaultdict(list)
    owners = {row[0]: k for k, row in profiles.items()}
    for rel, (owner, fm) in papers.items():
        lead = paper_lead(fm)
        if lead and lead not in owners:
            raise ValueError("Unresolved manuscript lead on " + rel)
        for profile in {owner, owners.get(lead, owner)}:
            by_profile[profile].append((rel, owner, fm))
    groups = defaultdict(list)
    for owner, (rel, fm, original) in sorted(profiles.items()):
        rows = by_profile[owner]
        rows.sort(key=lambda r: r[2]["paper_as_of"], reverse=True)
        if rows or "generated:papers" in original:
            yield rel, replace_region(rel, original, "papers", publications(rows, profiles))
        status = fm.get("status")
        if status not in ("active", "graduated", "left", None):
            raise ValueError("Unknown student status on " + rel)
        name = fm.get("name") or rel.rsplit("/", 1)[-1][:-3]
        aliases = fm.get("aliases") or []
        if isinstance(aliases, list) and aliases:
            name += "（" + "、".join(str(a) for a in aliases) + "）"
        label = {"left": "已离开", "graduated": "已毕业", "active": "在读"}.get(status, "状态待核")
        fields = [link(rel, cell(name)), cell(fm.get("current_topic")), recent(meetings[owner]),
                  " · ".join(link(p, normalized(item["paper"])) for p, _, item in rows) or "—"]
        groups[label].append("| " + " | ".join(fields) + " |")
    lines = []
    for group in ("在读", "已毕业", "已离开", "状态待核"):
        if groups[group]:
            lines += ["## %s（%d）" % (group, len(groups[group])), "",
                      "| 学生 | 当前课题与交接 | 最近组会或周报 | 论文档案 |", "|---|---|---|---|",
                      *groups[group], ""]
    yield DIRECTORY, replace_region(DIRECTORY, text, "students", lines)

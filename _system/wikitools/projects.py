"""Private project records. Derive views from their owners without walking workspaces."""
from collections import defaultdict
from dataclasses import dataclass, field
import re

from .common import normalized, valid_date
from .integrity import local, page, require, strings
from .outputs import card_path, parse_card, table
from .reader import narrative
from .zones import REPORT_KINDS, WIKILINK_RE, plain, recorded_events, section_table

STATES = {"exploring": "探索", "active": "推进", "paused": "暂停", "closed": "结束"}
ADMIN = {"none": "无正式立项", "applying": "申报中", "active": "在研", "completed": "已结题", "declined": "未获批"}
UNKNOWN = ("", "—", "-", "unknown", "pending", "未记录", "未知", "待定", "待核")
CURRENT = {"Question", "Judgment", "Limits", "Evidence", "Goal", "Blocker", "Next", "Milestone", "Pending"}
HISTORY = ["Key", "Date", "Recorded", "Event", "Evidence", "Reason", "Next", "Corrects", "Affected"]
KEY = re.compile(r"RP-(?:[0-9]{4}|[1-9][0-9]{4,})")
FEEDBACK = {"suggested": "建议", "adopted": "采纳", "implemented": "执行", "verified": "核验"}
OUTCOMES = ("approved", "declined", "withdrawn")
ASSOCIATIONS = ["Output", "Goals", "Contribution", "Mention", "Support", "Funding", "Evidence"]
TARGETS = ["ID", "Goal", "Period", "Rule", "Original", "Source", "Unit", "Target", "Include", "Exclude", "Dedup"]
ASSESSMENTS = ["ID", "Period", "Rule", "Output", "Verdict", "Date", "Reviewer", "Evidence"]
MENTION = {"yes": "有", "no": "无", "pending": "待核"}
SUPPORT = {"funded": "经费", "in-kind": "资源", "none": "无", "pending": "待核"}
FUNDING = {"acknowledged": "已标注", "absent": "未见标注", "pending": "待核", "none": "不适用"}
VERDICTS = {"eligible": "已认定", "ineligible": "不计入", "pending": "待核"}


def known(text):
    return isinstance(text, str) and text.strip().casefold() not in UNKNOWN and "{{" not in text


def record(value):
    """Resolve a single full record link, never a basename, URL or relative traversal."""
    link = WIKILINK_RE.fullmatch(str(value))
    require(link, "use one full Vault-relative record link")
    path = re.split(r"\\?\|", link[1], maxsplit=1)[0].partition("#")[0]
    parts = path.split("/")
    require(len(parts) > 1 and all(p and not p.startswith(".") for p in parts)
            and "\\" not in path, "invalid project record path")
    return normalized(path.removesuffix(".md") + ".md")


def reverse_projects(root, cards):
    """Read only the named association records and their homes, including for --only outputs."""
    reverse = defaultdict(list)
    base = root.resolve() / "projects"
    require(not base.is_symlink(), "unsafe project area")
    if not base.exists():
        return reverse
    for folder in sorted(base.iterdir()):
        if not re.fullmatch(r"\d{4}_.+", folder.name):
            continue
        name = normalized(folder.name)
        parent = "projects/" + name + "/"
        rel = parent + "04_项目成果/项目成果.md"
        path = local(root, rel, {"projects"}, exists=False)
        if not path.exists():
            continue
        fm, body = page(root, rel, "projects")
        home = record(fm.get("project"))
        require(fm.get("type") == "project_outputs" and home in
                (parent + "项目主页.md", parent + name.split("_", 1)[1] + ".md"),
                "check project association owner")
        meta, _ = page(root, home, "projects")
        key = meta.get("id") or name
        require(meta.get("type") == "project" and (not meta.get("id") or
                isinstance(key, str) and KEY.fullmatch(key)), "invalid project home")
        for ref, *_ in table(narrative(body), "Outputs", ASSOCIATIONS):
            dest = record(ref)
            require(dest in cards and (rel, key) not in reverse[dest], "unknown or duplicate project OUT link")
            reverse[dest].append((rel, key))
    return reverse


@dataclass
class Association:
    path: str
    goals: list
    contribution: str
    mention: str
    support: str
    funding: str
    evidence: str
    uses: list = field(default_factory=list)


@dataclass
class Target:
    goal: str
    unit: str
    target: str
    dedup: str
    reviews: dict = field(default_factory=dict)

    def candidates(self, results):
        return {key: self.reviews[key][1] if key in self.reviews else "pending"
                for key, result in results.items() if self.goal in result.goals}


@dataclass
class Matter:
    path: str
    kind: str
    meta: dict
    body: str = ""
    feedback: list = field(default_factory=list)
    corrections: list = field(default_factory=list)


@dataclass
class Project:
    path: str
    meta: dict
    body: str
    current: dict = field(default_factory=dict)
    goals: dict = field(default_factory=dict)
    timeline: list = field(default_factory=list)
    matters: dict = field(default_factory=dict)
    results: dict = field(default_factory=dict)
    targets: dict = field(default_factory=dict)

    @property
    def key(self):
        return self.meta.get("id") or self.path.split("/")[1]

    @property
    def latest(self):
        return max(reversed(self.timeline), key=lambda row: (row[1], row[2]), default=None)


class ProjectBook:
    def __init__(self, zone):
        self.zone = zone
        self.lint = zone.lint
        self.projects = {}
        self.records = defaultdict(dict)
        self.calls = set()
        self.cards = {}

    def error(self, path, message):
        self.lint.add("E-LIFECYCLE", path, message)

    def add(self, path, fm, body, kind):
        if fm.get("type") != kind:
            self.error(path, "expected type: " + kind)
            return
        self.records[kind][path] = (fm, narrative(body))

    def check(self):
        keys = set()
        for folder, path in self.zone.homes.items():
            fm, body, problems = self.lint.parse_frontmatter(self.lint.read(path))
            item = Project(path, fm or {}, narrative(body))
            self.projects[folder] = item
            try:
                require(not problems and item.meta.get("type") == "project", "invalid project home")
                if (path.endswith("/项目主页.md") or "id" in item.meta or "research_state" in item.meta
                        or item.meta.get("status") == "none"):
                    self.home(item)
                    self.goals(item)
                require(item.key not in keys, "duplicate RP identifier")
                keys.add(item.key)
            except ValueError as exc:
                self.error(path, str(exc))
        for kind in ("project_timeline", "project_outputs", "project_targets", "application",
                     "project_summary", "presentation"):
            for path, (fm, body) in self.records[kind].items():
                try:
                    if kind == "presentation":
                        self.matter(path, fm, body)
                        continue
                    folder = path.split("/")[1]
                    require(folder in self.projects, "project record without a home")
                    item = self.projects[folder]
                    if kind == "project_timeline":
                        require(item.current, "adopt the existing home before adding a timeline")
                    if kind != "application" or path.split("/")[2] != "applications":
                        require(record(fm.get("project")) == item.path,
                                "link the single home of this project")
                    if kind == "application":
                        self.matter(path, fm, body, item)
                    elif kind == "project_outputs":
                        self.associations(item, body)
                    elif kind == "project_targets":
                        self.targets(item, body)
                    elif kind == "project_summary":
                        self.report_fields(fm)
                        require(known(fm.get("title")) and
                                (known(fm.get("feedback")) or fm.get("feedback") == "unknown"),
                                "give the summary title and feedback or unknown")
                        item.matters[path] = Matter(path, "summary", fm)
                except ValueError as exc:
                    self.error(path, str(exc))
        for item in self.projects.values():
            try:
                if item.current:
                    self.student_reports(item)
                for row in item.timeline:
                    if row[8] == "—":
                        continue
                    require(row[7] != "—", "name the earlier event for a report correction")
                    for ref in row[8].split(";"):
                        target = record(ref.strip())
                        require(target in item.matters, "affected report must belong to the project")
                        item.matters[target].corrections.append(row[0])
            except ValueError as exc:
                self.error(item.path, str(exc))

    @staticmethod
    def report_fields(fm):
        require(all(known(fm.get(k)) for k in ("audience", "coverage", "basis"))
                and valid_date(fm.get("cutoff")), "record audience, coverage, evidence cutoff and basis")

    def student_reports(self, item):
        for ref, audience, period, cutoff, basis, feedback in table(item.body, "Other reports",
                ["Student record", "Audience", "Coverage", "Cutoff", "Basis", "Feedback"], optional=True):
            path = record(ref)
            require(re.fullmatch(r"students/[^/]+/(?:Meetings|Notes)/[^/]+\.md", path)
                    and path not in item.matters, "link one owning student meeting or note")
            local(self.lint.root, path, {"students"})
            fields = dict(audience=audience, coverage=period, cutoff=cutoff, basis=basis, feedback=feedback)
            self.report_fields(fields)
            item.matters[path] = Matter(path, "student", fields)

    def matter(self, path, fm, body, primary=None):
        """Keep the original application or talk as owner for every supporting project."""
        talk = primary is None
        old = not talk and path.split("/")[2] == "applications"
        raw = fm.get("projects") or []
        require(isinstance(raw, list), "projects must be a list of home links")
        homes = [record(p) for p in raw]
        if not talk:
            if not old:
                require(not homes or homes[0] == primary.path, "put the primary project first")
            if primary.path not in homes:
                homes.insert(0, primary.path)
        lookup = {project.path: project for project in self.projects.values()}
        require(len(homes) == len(set(homes)) and all(h in lookup for h in homes),
                "duplicate or missing supporting project")
        kind = "talk" if talk else fm.get("kind")
        require(isinstance(kind, str), "missing matter kind")
        if not talk:
            call = path.split("/")[3]
            for owner in homes:
                require((owner, call) not in self.calls, "duplicate call. Link the original record")
                self.calls.add((owner, call))
            if not old:
                require((kind in REPORT_KINDS) == (path.split("/")[2] == "03_项目汇报"),
                        "place formal reports in 03 and other applications in 01")
                if kind in REPORT_KINDS:
                    self.report_fields(fm)
                    goals = {key for h in homes for key in lookup[h].goals}
                    progress = table(body, "Progress", ["Goal", "Commitment", "Added", "Cumulative",
                                                       "Evidence", "Gap", "Next"], optional=True)
                    require(all(r[0] in goals for r in progress), "progress must cite a recorded goal")
                    if goals and fm.get("stage") in ("submitted", "approved"):
                        require(progress, "record progress against the formal commitments")
                results = table(body, "Outcomes", ["Date", "Result", "Evidence"], optional=True)
                require(all(valid_date(day) and result in OUTCOMES and known(evidence)
                            for day, result, evidence in results), "outcome needs a date and evidence")
                if results or fm.get("stage") in OUTCOMES:
                    require(results and max(reversed(results), key=lambda r: r[0])[1] == fm.get("stage"),
                            "stage differs from the latest evidenced outcome")
        versions = {plain(r[1]) for r in (section_table(body, "Versions") or [])[1:] if len(r) > 1}
        history = []
        heading = "Deliveries" if talk else "Submissions"
        _, errors = recorded_events(body, heading, versions, history=history)
        require(not errors, "check " + heading + " and the registered filenames")
        if not old and not talk and fm.get("stage") == "submitted":
            require(history, "submitted requires a recorded package")
        feedback = []
        if not talk and not old:
            feedback = table(body, "Feedback", ["Date", "Stage", "Note", "Evidence"], optional=True)
            for day, step, note, proof in feedback:
                require(valid_date(day) and step in FEEDBACK and known(note) and known(proof),
                        "feedback needs a separate dated stage and evidence")
        for owner in homes:
            lookup[owner].matters[path] = Matter(path, kind, fm, body, feedback)
        uses = set()
        for out, name, locator, ref in table(body, "Output use",
                                            ["Output", "Version", "Locator", "Project"], optional=True):
            require(name in versions and known(locator), "name the exact registered version and locator")
            owner = homes[0] if ref == "—" and len(homes) == 1 else record(ref)
            require(owner in homes and out in lookup[owner].results,
                    "identify the supporting project and its OUT relationship")
            require((owner, out, name, locator) not in uses, "duplicate output use")
            uses.add((owner, out, name, locator))
            for day, sent in history:
                if sent == name:
                    lookup[owner].results[out].uses.append((day, path, heading, name, locator))

    @staticmethod
    def goals(item):
        for goal, commitment, evidence in table(item.body, "Goals", ["Goal", "Commitment", "Evidence"], optional=True):
            require(re.fullmatch(r"G[0-9]{2,}", goal) and goal not in item.goals and known(commitment),
                    "each goal needs one key and commitment")
            item.goals[goal] = (commitment, evidence)

    def associations(self, item, body):
        for ref, goals, contribution, mention, support, funding, proof in table(body, "Outputs", ASSOCIATIONS):
            path = record(ref)
            require(card_path(path), "link one full OUT card per project relationship")
            if path not in self.cards:
                source = local(self.lint.root, path, {"outputs"})
                self.cards[path] = parse_card(self.lint, path, source.read_text(encoding="utf-8"))
            key = self.cards[path].key
            require(key not in item.results, "duplicate project relationship for " + key)
            keys = [] if goals == "—" else [s.strip() for s in goals.split(";")]
            require(len(keys) == len(set(keys)) and all(k in item.goals for k in keys),
                    "use each recorded goal once or —")
            require(mention in MENTION and support in SUPPORT and funding in FUNDING,
                    "separate mention, support and funding acknowledgment")
            require(known(contribution) and known(proof), "describe contribution and basis or pending check")
            item.results[key] = Association(path, keys, contribution, mention, support, funding, proof)

    @staticmethod
    def targets(item, body):
        for code, goal, period, rule, original, source, unit, amount, include, exclude, dedup in table(
                body, "Targets", TARGETS):
            key = (code, period, rule)
            require(re.fullmatch(r"T[0-9]{2,}", code) and goal in item.goals and key not in item.targets,
                    "use a distinct indicator, period and rule for a recorded goal")
            require(all(known(v) for v in (period, rule, original, source, unit, include, exclude)),
                    "record original wording, scope, unit, source locator and criteria")
            require(dedup == "manual" or (dedup == "OUT" and re.fullmatch(r"[1-9][0-9]*", amount)),
                    "use a positive whole OUT target or manual review")
            item.targets[key] = Target(goal, unit, amount, dedup)
        for code, period, rule, out, verdict, day, reviewer, proof in table(body, "Assessments", ASSESSMENTS):
            target = item.targets.get((code, period, rule))
            require(target and out in item.results and target.goal in item.results[out].goals,
                    "assessment needs an exact target, period, rule and linked output goal")
            require(verdict in VERDICTS and valid_date(day) and known(reviewer) and known(proof),
                    "record an explicit decision, review date, reviewer and evidence or pending check")
            if out not in target.reviews or day >= target.reviews[out][0]:
                target.reviews[out] = (day, verdict)

    def home(self, item):
        fm, body = item.meta, item.body
        require(isinstance(fm.get("id"), str) and KEY.fullmatch(item.key) and item.key != "RP-0000",
                "expected permanent RP identifier")
        require(known(fm.get("title")) and fm.get("status") in tuple(ADMIN)
                and fm.get("research_state") in tuple(STATES) and valid_date(fm.get("as_of")),
                "need title, separate research and administrative states, and as_of")
        strings(fm.get("aliases", []), empty=True)
        rows = table(body, "Current", ["Field", "Value"])
        values = item.current = dict(rows)
        require(len(rows) == len(values) and CURRENT <= values.keys(), "incomplete or duplicate Current fields")
        require(known(values["Question"]) and known(values["Goal"]), "state the research question and goal")
        if fm["research_state"] != "closed":
            require(known(values["Next"]), "open research needs a next action")
        path = item.path.rsplit("/", 1)[0] + "/项目历程.md"
        require(path in self.records["project_timeline"], "missing project timeline")
        rows = table(self.records["project_timeline"][path][1], "Timeline", HISTORY)
        seen = set()
        for key, day, logged, event, proof, why, action, corrects, affected in rows:
            require(re.fullmatch(r"E[0-9]{2,}", key) and key not in seen, "duplicate or invalid event key")
            require(valid_date(day) and valid_date(logged) and day <= logged and day <= fm["as_of"],
                    "invalid occurrence, entry or as-of date")
            require(known(event) and known(why) and known(action), "state the event, reasoning and next action")
            if corrects != "—":
                require(corrects in seen and known(proof), "correction needs an earlier event and evidence")
            seen.add(key)
        item.timeline = rows
        if fm["research_state"] == "paused":
            require(rows and known(values["Blocker"]) and known(values.get("Resume")),
                    "record the pause, cause and resumption condition")

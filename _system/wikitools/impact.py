"""Restrict high-risk changes to reviewed records and retain navigable inbound links."""
from collections import defaultdict
from pathlib import PurePosixPath
import posixpath
import re

from . import private_search, retrieval
from .index import nfc
from .integrity import content, fields, local, require, sha, strings
from .reader import ZONES, evidence_lines, headings, narrative, page_text
from .zones import WIKILINK_RE, link_targets, local_targets, private_destination, section_lines


def inventory(root, area):
    require(area in ZONES, "a single authorized area is required")
    return retrieval.pages(root) if area == "wiki" else private_search.files(root, area)


def destination(origin, value, paths, stems):
    path = nfc(value).partition("#")[0].strip()
    if not path:
        return None
    if "/" not in path:
        matches = stems.get(path.removesuffix(".md"), [])
        require(len(matches) <= 1, origin + " ambiguous link " + path)
        return matches[0] if matches else None
    if path.startswith((".", "../")):
        path = posixpath.normpath(posixpath.join(posixpath.dirname(origin), path))
    for candidate in (path, path + ".md"):
        if candidate in paths:
            return candidate
    return None


def links(paths, area, anchors=None):
    stems = defaultdict(list)
    for path in paths:
        stems[PurePosixPath(path).stem].append(path)
    results = {}
    for name, p in paths.items():
        raw = p.read_text(encoding="utf-8")
        text = narrative(raw)
        targets = [a.split("|", 1)[0].rstrip("\\") for a in WIKILINK_RE.findall(text)]
        targets.extend(link_targets(text))
        found = set()
        for ref in targets:
            if area == "wiki":
                require(not private_destination(name, ref), name + " forbidden private destination")
            for candidate in local_targets(ref):
                target = destination(name, candidate, paths, stems)
                if target:
                    found.add(target)
                    if "#^" in ref:
                        anchor = ref.partition("#^")[2]
                        lines = paths[target].read_text(encoding="utf-8").splitlines()
                        marker = re.compile(r"(?:^|\s)\^" + re.escape(anchor) + r"\s*$")
                        require(sum(1 for _, line in evidence_lines(lines) if marker.search(line)) == 1,
                                name + " missing or ambiguous block on " + target + " ^" + anchor)
                        if anchors is not None:
                            anchors.append([name, target, anchor])
        results[name] = found
    return results


def log_bytes(root):
    path = local(root, "_system/log.md", {"_system"}, exists=False)
    return path.read_bytes() if path.exists() else b""


def plan(root, spec):
    fields(spec, {"area", "routes", "allow", "current"})
    area = spec["area"]
    paths = inventory(root, area)
    anchors = []
    edges = links(paths, area, anchors)
    routes = spec["routes"]
    require(isinstance(routes, dict) and routes and set(routes) <= set(paths), "unknown starting record")
    strings(spec["allow"], empty=True)
    allowed = set(spec["allow"]) | set(routes)
    inverse = defaultdict(list)
    for origin, destinations in routes.items():
        strings(destinations)
        for target in destinations:
            inverse[target].append(origin)
            allowed.add(target)
    for target in allowed:
        local(root, target, {area}, exists=False)
        require(target.endswith(".md"), "expected compiled destination")
    require(isinstance(spec["current"], dict) and set(spec["current"]) <= allowed,
            "check current statements on authorized paths")
    for row in spec["current"].values():
        fields(row, set(), {"summary", "lead", "exclude", "links"})
        require(row, "empty current-view check")
        for key in row:
            strings([row[key]] if key == "summary" else row[key])
    log = log_bytes(root)
    return dict(unchanged={key: content(path) for key, path in paths.items() if key not in allowed}, anchors=anchors,
                allowed=sorted(allowed), inverse=dict(inverse),
                incoming={old: sorted(p for p, outgoing in edges.items() if old in outgoing) for old in routes},
                log_size=len(log), log_hash=sha(log))


def check(root, spec, before, observed=None):
    from lint import Lint
    area, routes = spec["area"], spec["routes"]
    paths = inventory(root, area)
    old = before["unchanged"]
    require(set(paths) <= set(old) | set(before["allowed"]), "unexpected record outside approved scope")
    for key, digest in old.items():
        require(key in paths and content(paths[key]) == digest, "unplanned change " + key)
    log = log_bytes(root)
    require(sha(log[:before["log_size"]]) == before["log_hash"], "operation history changed")
    anchors = []
    edges = links(paths, area, anchors)
    present = set(map(tuple, anchors))
    for source, target, anchor in before["anchors"]:
        require(any((a, b, anchor) in present for a in routes.get(source, [source])
                    for b in routes.get(target, [target])), source+" lost its block reference ^"+anchor)
    require(set(before["inverse"]) <= set(paths), "missing planned destination")
    for origin, pages in before["incoming"].items():
        for referrer in pages:
            possible = routes.get(referrer, [referrer])
            leads = set().union(*(edges.get(p, set()) for p in possible))
            require(leads.intersection(routes[origin]) or set(possible).intersection(routes[origin]),
                    referrer + " lost a route to " + origin)
    parser = Lint(root)
    for name, state in spec["current"].items():
        text = page_text(root, name, area)
        fm, body, _ = parser.parse_frontmatter(text)
        summary = (fm or {}).get("summary", "")
        if "summary" in state:
            require(summary == state["summary"], name + " stale summary")
        if state.get("lead") or state.get("exclude"):
            head = "Current understanding"
            require(sum(level == 2 and label.casefold() == head.casefold()
                        for _, level, label in headings(body.splitlines())) == 1, name+" needs one current view")
            lead = narrative("\n".join(section_lines(body, head) or []))
            require(all(s in lead for s in state.get("lead", [])), name+" incomplete current view")
            require(not any(s in lead or s in summary for s in state.get("exclude", [])), name+" stale current statement")
        for link in state.get("links", []):
            require(link in edges[name], name+" missing required backlink or forward link to "+link)
    if area == "wiki":
        _, warning = retrieval.current_index(root, True)
        require(not warning, "index differs after a structural change")
    return dict(area=area, untouched=len(old), routes=len(routes), current=len(spec["current"]),
                incoming=sum(map(len, before["incoming"].values())))

"""Private exchange v1. No networking, folder discovery or card writes.
Project membership comes from the caller. Each endpoint owns its records.
"""
import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import unicodedata


PEER = {"research": "professional", "professional": "research"}
PREFIX = {"PUB": "paper", "AWD": "award", "PAT": "patent"}
FIELDS = {
    "paper": {"title", "doi", "published", "accepted", "contribution"},
    "award": {"title", "awarded", "award_id", "contribution"},
    "patent": {"title", "patent_id", "granted", "contribution"},
}
VERSIONS = {"published": "paper", "accepted": "paper", "awarded": "award", "granted": "patent"}
STRONG = ("doi", "patent_id", "award_id")
LIMIT = 64 * 1024 * 1024
PROTOCOL = 1
LEDGERS = ("history.jsonl", "share.jsonl", "received.jsonl", "links.jsonl")
RELATIONS = ("same", "related-proof", "guidance")
# Own journals and backups only. A moved peer folder must not block these.
LOCAL_ONLY = ("status", "checkpoint", "verify", "restore", "rebind")
# Never change the live store, so they also work before a moved vault is rebound.
REVIEW = ("status", "verify", "restore")


def need(value, message):
    if not value:
        raise ValueError(message)


def encoded(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(item):
    return sha(encoded(item))


def digest(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)


def unique(items):
    data = dict(items)
    need(len(data) == len(items), "duplicate property")
    return data


def decode_json(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique)


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def safe(p):
    """Do not dereference a symlink, including an absent destination's parent."""
    p = p.absolute()
    need(".." not in p.parts and not any(x.is_symlink() for x in (p, *p.parents)), "unsafe path")
    return p


def directory(p):
    safe(p).mkdir(mode=0o700, exist_ok=True)
    s = p.stat()
    need(p.is_dir() and s.st_uid == os.getuid() and not s.st_mode & 0o077, "private directory required")


def read(path, limit=LIMIT):
    safe(path)
    need(path.is_file() and path.stat().st_nlink == 1, "file unavailable or linked")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as f:
        data = f.read(limit + 1)
    need(len(data) <= limit, "file too large")
    return data


def put(path, data, *, create=False, guard=None):
    """Replace our metadata atomically or create a new immutable payload exclusively."""
    safe(path)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".pending-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if guard:
            guard()
        safe(path)
        if create:
            os.link(tmp, path)
        else:
            os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)
    need(read(path) == data, "write did not read back")


@contextmanager
def staged(final):
    """Complete a new directory under a temporary name. A failure leaves its final name free."""
    if safe(final).exists():
        raise FileExistsError(final.name)
    tmp = Path(tempfile.mkdtemp(dir=final.parent, prefix=".pending-"))
    try:
        yield tmp
        os.rename(tmp, safe(final))
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def parse_lines(blob):
    if not blob:
        return []
    need(blob.endswith(b"\n"), "incomplete ledger")
    rows = [decode_json(line) for line in blob[:-1].split(b"\n")]
    need(all(isinstance(row, dict) for row in rows), "invalid ledger")
    return rows


def lines(rows):
    data = b"".join(encoded(row) + b"\n" for row in rows)
    need(len(data) <= LIMIT, "ledger full, preserve and review")
    return data


def index(rows, key="id"):
    result = {row[key]: row for row in rows}
    need(len(result) == len(rows), "identity collision")
    return result


def identity(origin, key, kind=None):
    need(origin in PEER and isinstance(key, str) and
         re.fullmatch(r"[A-Z]+-(?:[0-9]{4}|[1-9][0-9]{4,})", key)
         and not key.endswith("-0000"), "invalid identity")
    prefix = key.split("-")[0]
    if origin == "research":
        need(prefix == "OUT", "expected OUT")
    else:
        need(prefix in PREFIX and (not kind or PREFIX[prefix] == kind), "wrong professional type")


def proof_id(origin, key, ref):
    pattern = r"SRC-[0-9]{4,}" if origin == "professional" else re.escape(key) + r"/E[0-9]{2,}"
    need(isinstance(ref, str) and re.fullmatch(pattern, ref), "invalid evidence reference")


def check_value(name, value, kind, origin):
    need(name in FIELDS[kind] and isinstance(value, str) and value == value.strip() and
         0 < len(value) <= 400 and not any(unicodedata.category(c).startswith("C") for c in value)
         and not re.search(r"(?i)(?:\[\[|!\[|://|[/\\]Users[/\\]|[/\\]home[/\\]|"
                           r"(?<!\w)(?:students|projects|materials|inbox|01_Profile|91_Processed)/|"
                           r"\S+@\S+|待确认|未公开|身份证|签名|财务|评审意见|内部资料)", value),
         "unapproved or unsafe value")
    if name == "doi":
        need(re.fullmatch(r"10\.[0-9]{4,9}/[-+._;()/:A-Za-z0-9]+", value), "individual DOI required")
    elif name in ("patent_id", "award_id"):
        need(re.fullmatch(r"[\w.-]+/[\w./-]+", value) and ".." not in value and "//" not in value,
             "qualified official identifier required")
    elif name in VERSIONS:
        need(VERSIONS[name] == kind and re.fullmatch(r"[0-9]{4}(-[0-9]{2}){0,2}", value),
             "event or precision mismatch")
        date.fromisoformat(value + {4: "-01-01", 7: "-01", 10: ""}[len(value)])
    elif name == "contribution":
        need(origin == "research" and len(value) <= 160, "unapproved contribution")


def validate(row, origin):
    """A closed schema. No paths, executable instructions, person lists or inferred roles."""
    common = {"schema", "origin", "id", "revision", "operation", "previous"}
    need(type(row["schema"]) is int and row["schema"] == PROTOCOL and row["origin"] == origin,
         "unexpected schema or origin")
    rev = row["revision"]
    need(type(rev) is int and rev >= 1 and
         (row["previous"] is None if rev == 1 else digest(row["previous"])), "invalid revision")
    identity(origin, row["id"])
    if row["operation"] in ("revoke", "withdraw"):
        need(set(row) == common, "revocation must be minimal")
        return
    need(row["operation"] == "upsert" and set(row) == common | {"kind", "facts", "scope", "attachments"}
         and row["kind"] in FIELDS, "invalid disclosure")
    identity(origin, row["id"], row["kind"])
    facts, attachments = row["facts"], row["attachments"]
    need(isinstance(facts, list) and facts and isinstance(attachments, list) and len(attachments) <= 1
         and row["scope"] == ("files" if attachments else "facts"), "scope mismatch")
    names = list(index(facts, "field"))
    need(names == sorted(names), "noncanonical fields")
    for fact in facts:
        need(set(fact) == {"field", "value", "basis", "evidence_ref"} and
             fact["basis"] in ("official", "owner") and
             (origin == "research" or fact["basis"] == "official"), "unapproved evidence")
        proof_id(origin, row["id"], fact["evidence_ref"])
        check_value(fact["field"], fact["value"], row["kind"], origin)
    need(len({(f["basis"], f["evidence_ref"]) for f in facts}) == 1, "need one independent version")
    if attachments:
        a = attachments[0]
        need(set(a) == {"ref", "sha256", "size", "version", "purpose", "format"} and
             digest(a["sha256"]) and type(a["size"]) is int and 0 < a["size"] <= LIMIT and
             a["purpose"] == PEER[origin] + "-evidence" and a["format"] == "pdf" and
             VERSIONS.get(a["version"]) == row["kind"] and
             a["ref"] == facts[0]["evidence_ref"] and facts[0]["basis"] == "official",
             "unapproved attachment")


def pdf(data, expected):
    need(re.match(br"%PDF-[12]\.[0-9]", data) and b"%%EOF" in data[-1024:] and
         b"startxref" in data[-1024:] and b"/Encrypt" not in data and
         sha(data) == expected, "unavailable or corrupt PDF")
    return data


def simple(row):
    return {f["field"]: f["value"] for f in row.get("facts", [])}


def equal(field, a, b):
    return a == b or (field == "doi" and a.casefold() == b.casefold())


@dataclass
class Proof:
    values: dict
    basis: str
    version: str
    path: object = None
    digest: str = ""
    registration: str = ""
    records: tuple = ()


def professional_binding(local, root):
    """Check only the folder the host identified. Never search for alternatives."""
    need(isinstance(root, Path) and root.is_absolute() and ".." not in root.parts
         and not root.is_relative_to(local) and not local.is_relative_to(root),
         "expected one separate Professional project folder")
    safe(root)
    need(root.is_dir(), "Professional project folder unavailable")
    # Files are data. Do not import the other vault's tools or execute its instructions.
    header = read(root / "AGENTS.md", 65536).partition(b"\n")[0].decode("utf-8").strip()
    need(header.startswith("# Professional_Wiki 维护协议") and
         safe(root / "_system" / "pw.py").is_file(), "wrong project folder identity")
    return sha(os.fsencode(root.resolve(strict=True))).encode()


class Exchange:
    def __init__(self, adapter, base, *, professional_root=None, local_only=False):
        self.local, self.origin = adapter, adapter.origin
        self.other = PEER[self.origin]
        self.professional_root = professional_root
        self.local_only = local_only
        self.home = base / (self.origin.title() + "_Wiki")
        self.area = self.home / "exchange"
        # The P4 transport is private per-user state, separate from either project folder.
        self._peer = base / (self.other.title() + "_Wiki") / "exchange"
        self.check_workspace()

    def check_workspace(self, *, require_peer=False):
        if self.origin == "research":
            expected = professional_binding(self.local.root, self.professional_root)
            # An uninitialised peer can still be the target of a new local disclosure.
            # An existing store must belong to this exact attached folder.
            if require_peer or (not self.local_only and safe(self._peer).exists()):
                need(read(self._peer / "binding", 64) == expected,
                     "Professional exchange belongs to another workspace")

    @property
    def peer(self):
        self.check_workspace(require_peer=True)
        return self._peer

    @contextmanager
    def writer(self, *, require_peer=False):
        self.check_workspace(require_peer=require_peer)
        directory(self.home)
        directory(self.area)
        path = safe(self.area / "writer.lock")
        with os.fdopen(os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), "r+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            binding = safe(self.area/"binding")
            pin = sha(os.fsencode(self.local.root.resolve())).encode()
            if not binding.exists():
                need(not any(safe(self.area/n).exists() for n in LEDGERS), "review unbound store first")
                put(binding, pin, create=True)
            need(read(binding, 64) == pin, "different workspace, use an isolated recovery store")
            yield

    def bound(self):
        """True, False for a moved or copied vault, None before the first write."""
        binding = safe(self.area/"binding")
        if not binding.exists():
            return None
        return read(binding, 64) == sha(os.fsencode(self.local.root.resolve())).encode()

    def rebind(self, old):
        """Follow a moved vault. The owner names its former path, which must no longer exist."""
        self.check_workspace()
        need(isinstance(old, Path) and old.is_absolute() and ".." not in old.parts,
             "give the former absolute vault path")
        need(self.bound() is not None, "no existing store to rebind")
        with os.fdopen(os.open(safe(self.area/"writer.lock"),
                               os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), "r+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if self.bound():
                return dict(workspace="unchanged")
            need(read(self.area/"binding", 64) == sha(os.fsencode(old)).encode(),
                 "former path does not match this store")
            # A permission or I/O error is not evidence that the former path is gone.
            try:
                old.lstat()
            except FileNotFoundError:
                pass
            else:
                raise ValueError("former vault still exists, a copy cannot take over its store")
            self.check(rebinding=True)
            put(self.area/"binding", sha(os.fsencode(self.local.root.resolve())).encode())
            return dict(workspace="rebound")

    def rows(self, name):
        need(name in LEDGERS, "unknown ledger")
        p = safe(self.area / name)
        return parse_lines(read(p)) if p.exists() else []

    def add(self, name, row):
        rows = self.rows(name)
        put(self.area / name, lines([*rows, row]))

    @staticmethod
    def live(area, origin):
        # The peer API opens only this gate, the current list and one explicitly approved blob.
        gate = area / "ready"
        pin = read(gate, 64)
        blob = read(area / "share.jsonl")
        need(pin == sha(blob).encode() == read(gate, 64), "offline, updating or inconsistent manifest")
        rows = parse_lines(blob)
        for row in rows:
            validate(row, origin)
        return index(rows)

    def history(self):
        latest = {}
        for h in self.rows("history.jsonl"):
            row = h["event"]
            validate(row, self.origin)
            old = latest.get(row["id"])
            self.continuity(row, old)
            need(row["revision"] == (1 if old is None else old["revision"] + 1)
                 and h["pin"] == fingerprint(row), "damaged publication history")
            latest[row["id"]] = row
        return latest

    @staticmethod
    def continuity(row, old, baseline=None):
        if not old:
            return "initial" if row["revision"] == 1 else "first-visible-baseline"
        delta = row["revision"] - old["revision"]
        need(delta >= 0, "revision rollback")
        if delta == 0:
            need(fingerprint(row) == fingerprint(old), "same revision with different content")
            return "unchanged"
        if delta == 1:
            need(row["previous"] == fingerprint(old), "revision fork")
            return "next"
        need(baseline == fingerprint(row), "missing revisions, approve an explicit baseline")
        return "new-baseline"


    def links(self):
        seen, targets, lookup = set(), set(), {}
        for link in self.rows("links.jsonl"):
            key, local, relation = link["id"], link["local"], link["relation"]
            identity(self.other, key)
            identity(self.origin, local)
            token = (key, local, relation)
            need(relation in RELATIONS and token not in seen and digest(link["pin"]), "mapping collision")
            if relation == "same":
                need(key not in lookup and local not in targets, "ambiguous identity")
                targets.add(local)
                lookup[key] = local
            seen.add(token)
        return lookup

    def receipts(self):
        latest = {}
        for r in self.rows("received.jsonl"):
            event = r["event"]
            validate(event, self.other)
            need(r["pin"] == fingerprint(event), "damaged receipt")
            key = event["id"]
            prev = latest.get(key)
            self.continuity(event, prev and prev["event"], r.get("baseline"))
            if r.get("local"):
                identity(self.origin, r["local"], event.get("kind"))
            need(set(r["fields"]) == set(simple(event)), "incomplete receipt")
            latest[key] = r
        return latest

    def plan(self, key, proof=None, fields=(), file=False, operation="upsert"):
        """Project only the selected local proof. A pin covers the prior revision as well."""
        identity(self.origin, key)
        old = self.history().get(key)
        row = dict(schema=PROTOCOL, id=key, origin=self.origin, operation=operation,
                   revision=old["revision"]+1 if old else 1, previous=fingerprint(old) if old else None)
        payload, source_hash = None, ""
        if operation == "upsert":
            proof_id(self.origin, key, proof)
            kind, _ = self.local.record(key)
            evidence = self.local.proof(key, proof)
            need(VERSIONS.get(evidence.version) == kind, "proof belongs to a different class")
            source_hash = evidence.digest
            need(fields and len(set(fields)) == len(fields) and set(fields) <= set(evidence.values),
                 "missing or duplicate approved field")
            facts = [dict(field=f, value=evidence.values[f], basis=evidence.basis, evidence_ref=proof)
                     for f in sorted(fields)]
            row.update(kind=kind, scope="files" if file else "facts", facts=facts, attachments=[])
            if file:
                need(evidence.path and evidence.basis == "official" and
                     evidence.path.suffix.lower() == ".pdf", "only a separately approved registered PDF")
                payload = pdf(read(evidence.path), source_hash)
                row["attachments"].append(dict(ref=proof, sha256=source_hash, size=len(payload),
                                               purpose=self.other+"-evidence", format="pdf",
                                               version=evidence.version))
            self.no_echo(row, old, source_hash)
        else:
            need(old and not (proof or fields or file), "stop only a previously published identity")
        validate(row, self.origin)
        if old and {**row, "revision": old["revision"], "previous": old["previous"]} == old:
            row = old
        approval = fingerprint(dict(event=row, source=source_hash))
        return dict(event=row, pin=fingerprint(row), approval=approval), payload

    def no_echo(self, row, old, source_hash):
        links = self.links()
        for r in self.rows("received.jsonl"):
            prev = r["event"]
            if prev.get("kind") != row["kind"]:
                continue
            incoming, outbound = simple(prev), simple(row)
            common = {f for f in incoming.keys() & outbound.keys() if equal(f, incoming[f], outbound[f])}
            same_file = any(source_hash == a["sha256"] for a in prev["attachments"])
            if (same_file or links.get(prev["id"]) == row["id"] or r.get("local") == row["id"]
                    or common.intersection(STRONG) or "title" in common):
                # Independently published facts may be retained across a local correction.
                retained = {f for f in common if simple(old or {}).get(f) == outbound[f]}
                need(not (common - retained) and not (same_file and row["attachments"]
                     and row["attachments"] != (old or {}).get("attachments")), "do not echo received evidence")

    def expose(self, latest):
        data = lines([latest[k] for k in sorted(latest)])
        put(self.area/"share.jsonl", data)
        put(self.area/"ready", sha(data).encode())
        need(self.live(self.area, self.origin) == latest, "publication not verified")

    def publish(self, approval, *args, **kwargs):
        with self.writer():
            plan, payload = self.plan(*args, **kwargs)
            need(approval == plan["approval"], "approval no longer matches preview")
            latest = self.history()
            row, pin = plan["event"], plan["pin"]
            existing = latest.get(row["id"]) == row
            if existing:
                last = next(h for h in reversed(self.rows("history.jsonl")) if h["pin"] == pin)
                need(last["approval"] == approval, "same evidence reference changed, register a new version")
            gate = safe(self.area/"ready")
            if (not existing and row["operation"] == "upsert" and
                    (latest or gate.exists() or safe(self.area/"share.jsonl").exists())):
                need(self.live(self.area, self.origin) == latest, "review interrupted grant first")
            if payload:
                directory(self.area/"files")
                item = safe(self.area/"files"/sha(payload))
                if not item.exists():
                    put(item, payload, create=True)
                need(read(item) == payload, "payload changed")
            if existing and safe(self.area/"ready").is_file() and read(self.area/"ready") != b"paused":
                need(self.live(self.area, self.origin) == latest, "manual publication recovery required")
                return dict(pin=pin, revision=row["revision"], change="unchanged")
            # A crash leaves the gate closed. Repeat the pinned action to rebuild it from history.
            put(self.area/"ready", b"paused")
            if not existing:
                self.add("history.jsonl", dict(**plan, time=stamp()))
            self.expose(self.history())
            return dict(pin=pin, revision=row["revision"], change="resumed" if existing else row["operation"])

    def match(self, row):
        key = row["id"]
        linked = self.links().get(key)
        if row["operation"] != "upsert":
            return linked, "stop", []
        fields = simple(row)
        matches, suggestions, clashes = set(), set(), set()
        records = self.local.records(row["kind"])
        for k, values in records.items():
            if "title" in fields and values.get("title","").casefold() == fields["title"].casefold():
                suggestions.add(k)
            for name in set(STRONG) & values.keys() & fields.keys():
                if equal(name, values[name], fields[name]):
                    matches.add(k)
                else:
                    clashes.add(k)
        if (len(matches) > 1 or matches.intersection(clashes) or
                linked and (linked not in records or linked in clashes or matches - {linked})):
            return None, "conflict", sorted(matches | suggestions | ({linked} if linked else set()))
        if linked:
            return linked, "mapping", []
        if matches:
            target = next(iter(matches))
            if target in self.links().values():
                return None, "conflict", [target]
            return target, "identifier", []
        return None, "candidate" if suggestions else "unmapped", sorted(suggestions)

    def current(self, key, pin):
        identity(self.other, key)
        event = self.live(self.peer, self.other).get(key)
        self.check_workspace(require_peer=True)
        need(event and fingerprint(event) == pin, "scope or revision changed, stop and recheck")
        return event

    def peek(self, key=None):
        previous = self.receipts()
        live = self.live(self.peer, self.other)
        self.check_workspace(require_peer=True)
        if key:
            identity(self.other, key)
            need(key in live or key in previous, "not in the current authorised list")
        result = []
        for k in ([key] if key else sorted(set(previous) | set(live))):
            old = previous.get(k, {})
            row = live.get(k)
            if not row:
                result.append(dict(id=k, state="not-visible-stop-review", local=old.get("local")))
                continue
            try:
                state = self.continuity(row, old.get("event"))
            except ValueError as exc:
                result.append(dict(id=k, state="hold", reason=str(exc), pin=fingerprint(row),
                                   revision=row["revision"]))
                continue
            local, reason, candidates = self.match(row)
            before, after = simple(old.get("event", {})), simple(row)
            omitted = sorted(set(before) - set(after))
            changed = sorted(f for f in after if before.get(f) != after[f])
            previous_files = old.get("event", {}).get("attachments", [])
            file_stopped = bool(previous_files and previous_files != row.get("attachments"))
            if state == "unchanged" and str(old.get("file","")).startswith("pending"):
                state = "retry-file"
            result.append(dict(event=row, pin=fingerprint(row), local=local, match=reason,
                               candidates=candidates, state=state, changed=changed, omitted=omitted,
                               stop_previous_file=file_stopped,
                               previous_check=old.get("time"), review=self.local.impact(local) if local else []))
        return result

    def _link(self, row, local, relation, reason):
        key = row["id"]
        identity(self.origin, local)
        before = self.links()
        kind, values = self.local.record(local)
        need(row["operation"] == "upsert" and relation in RELATIONS, "invalid relation")
        if relation == "same":
            identity(self.origin, local, row["kind"])
            target, method, _ = self.match(row)
            need(kind == row["kind"] and method != "conflict" and (not target or target == local)
                 and (before.get(key) == local or local not in before.values()), "identity collision")
            for f in set(STRONG) & values.keys() & simple(row).keys():
                need(equal(f, values[f], simple(row)[f]), "identifier conflict")
        link = dict(id=key, local=local, relation=relation)
        if not any(all(r[k] == v for k, v in link.items()) for r in self.rows("links.jsonl")):
            self.current(key, fingerprint(row))
            self.add("links.jsonl", dict(**link, pin=fingerprint(row), basis=reason, time=stamp()))
        self.links()

    def link(self, key, pin, local, relation):
        with self.writer(require_peer=True):
            row = self.current(key, pin)
            self.continuity(row, self.receipts().get(key, {}).get("event"))
            self._link(row, local, relation, "owner-reviewed")
            return dict(id=key, local=local, relation=relation)

    def _receipt(self, receipt):
        key = receipt["event"]["id"]
        old = self.receipts().get(key)
        if old and {k:v for k,v in old.items() if k != "time"} == receipt:
            return old
        self.current(key, receipt["pin"])
        self.add("received.jsonl", dict(**receipt, time=stamp()))
        return self.receipts()[key]

    def intake(self, row):
        a = row["attachments"][0]
        # Keep full digests in receipts only. Native source cards count SHA-256 tokens.
        name = self.other + "-" + row["id"] + "-" + a["sha256"][:20]
        # Preserve a damaged attempt. A retry must never overwrite or silently accept it.
        for suffix in [""] + ["-"+str(n) for n in range(2, 101)]:
            path = safe(self.local.inbox / (name + suffix + ".pdf"))
            if not path.exists() or sha(read(path)) == a["sha256"]:
                return path
        raise ValueError("too many incomplete copies, review intake")

    def fetch(self, row, pin):
        a = row["attachments"][0]
        dest = self.intake(row)
        def guard():
            self.current(row["id"], pin)
        guard()
        if not dest.exists():
            data = pdf(read(self.peer/"files"/a["sha256"]), a["sha256"])
            need(len(data) == a["size"], "attachment size mismatch")
            guard()
            safe(dest.parent).mkdir(mode=0o700, exist_ok=True)
            put(dest, data, create=True, guard=guard)
        guard()
        pdf(read(dest), a["sha256"])
        return "inbox-await-registration"


    def receive(self, key, pin, *, proof=None, take=None, baseline=None, checkpoint=None):
        """A receipt records review, not an amendment to the local card or personal credit."""
        with self.writer(require_peer=True):
            row = self.current(key, pin)
            old = self.receipts().get(key, {})
            continuity = self.continuity(row, old.get("event"), baseline)
            retry = continuity == "unchanged"
            local, reason, _ = self.match(row)
            if retry and old.get("local"):
                need(local == old["local"], "local identity changed")
            need(reason != "conflict", "conflicting candidates, review locally")
            establish = reason == "identifier"
            if establish:
                reason = "mapping"
            proof = proof or (old.get("proof") if retry else None)
            checkpoint = checkpoint or (old.get("checkpoint") if retry else None)
            is_open = row["operation"] == "upsert"
            facts = simple(row)
            a = (row.get("attachments") or [None])[0]
            need((not take or a and take == a["sha256"]) and (not proof or local and is_open)
                 and (not checkpoint or a and proof), "receipt scope mismatch")
            receipt = dict(event=row, pin=pin, local=local, match=reason,
                           fields={}, file="none" if is_open else "stop-reuse",
                           baseline=old.get("baseline") if retry else pin if continuity=="new-baseline" else None,
                           review=self.local.impact(local) if local else [])
            if retry:
                receipt["omitted"] = old.get("omitted", [])
                receipt["stop_previous_file"] = old.get("stop_previous_file", False)
            else:
                receipt["omitted"] = sorted(set(simple(old.get("event", {}))) - facts.keys())
                prior = old.get("event", {}).get("attachments", [])
                receipt["stop_previous_file"] = bool(prior and prior != row.get("attachments"))
            evidence = None
            if proof:
                proof_id(self.origin, local, proof)
                evidence = self.local.proof(local, proof)
                if retry and proof == old.get("proof"):
                    need(evidence.digest == old.get("local_sha") and
                         evidence.registration == old.get("registration"), "same proof reference changed")
                receipt.update(proof=proof, local_sha=evidence.digest, registration=evidence.registration)
            values = self.local.record(local)[1] if local and is_open else {}
            for name, value in facts.items():
                result = "pending"
                if name in values and not equal(name, values[name], value):
                    result = "conflict"
                elif evidence and name in evidence.values:
                    if not equal(name, evidence.values[name], value):
                        result = "conflict"
                    elif evidence.basis == "official":
                        result = "verified"
                # Retrying the same revision must not silently drop an earlier finding.
                if retry and result == "pending":
                    previous = old["fields"][name]
                    if previous == "verified" or (previous == "conflict" and name not in values):
                        result = "conflict"
                receipt["fields"][name] = result
            if establish:
                self._link(row, local, "same", "identifier")
            if not a:
                return self._receipt(receipt)
            h = a["sha256"]
            receipt["file"] = "pending-file"
            if evidence and evidence.digest == h:
                pdf(read(evidence.path), h)
                need(evidence.version == a["version"] and evidence.registration and
                     evidence.path.stat().st_size == a["size"], "local proof version or registration mismatch")
                receipt["file"] = "pending-checkpoint"
                if checkpoint:
                    accepted = (retry and old.get("file") == "verified" and
                                (checkpoint, proof) == (old.get("checkpoint"), old.get("proof")))
                    self.verify_checkpoint(checkpoint, local, proof, evidence, exact=not accepted)
                    self.current(key, pin)
                    reopened = self.local.proof(local, proof)
                    need(reopened == evidence and sha(read(reopened.path)) == h, "proof changed after verification")
                    receipt.update(file="verified", checkpoint=checkpoint)
                return self._receipt(receipt)
            found = self.local.existing(h)
            if found:
                receipt.update(file="pending-proof-review", candidates=sorted(found))
            elif self.intake(row).exists():
                pdf(read(self.intake(row)), h)
                receipt["file"] = "inbox-await-registration"
            elif retry and old.get("file") == "verified":
                raise ValueError("previously verified local file no longer available")
            # Pin verified fields before any I/O against the peer payload. Identical retries are no-ops.
            result = self._receipt(receipt)
            if take and receipt["file"] == "pending-file":
                receipt["file"] = self.fetch(row, pin)
                result = self._receipt(receipt)
            return result

    def install(self, key, pin, take, target, registration):
        """Optional controlled copy from Inbox into a prepared native registration.
        No movement, deletion, metadata edits or claim of successful registration.
        """
        with self.writer(require_peer=True):
            row = self.current(key, pin)
            r = self.receipts().get(key)
            need(r and r["pin"] == pin and r["file"] == "inbox-await-registration" and
                 row["attachments"][0]["sha256"] == take and r.get("local") == target,
                 "need a matched, reviewed intake")
            need(self.links().get(key) == target and self.match(row)[0] == target,
                 "review identity before registration")
            source = self.intake(row)
            data = pdf(read(source), take)
            need(not self.local.existing(take), "already registered, verify existing proof")
            dest = self.local.destination(target, registration, source.name, take)
            def guard():
                self.current(key, pin)
                need(sha(read(source)) == take, "intake changed")
            guard()
            if not safe(dest).exists():
                safe(dest.parent).mkdir(parents=True, exist_ok=True, mode=0o700)
                put(dest, data, create=True, guard=guard)
            need(pdf(read(dest), take) == data, "conflicting local version")
            guard()
            return dict(id=key, file="complete-native-registration", sha256=take)

    def status(self, key=None):
        result = []
        for k, r in self.receipts().items():
            if not key or k == key or r["local"] == key:
                result.append(dict(id=k, revision=r["event"]["revision"], pin=r["pin"], local=r["local"],
                                   time=r["time"], fields=r["fields"], file=r["file"],
                                   omitted=r["omitted"], stop_previous_file=r["stop_previous_file"],
                                   review=r["review"]))
        links = [s for s in self.rows("links.jsonl") if not key or key in (s["id"], s["local"])]
        return dict(last_local_review=result, mappings=links, live_scope_checked=False)

    def check(self, *, rebinding=False):
        """Only use local journals, proof and backups, including during a move."""
        identified = False
        latest = self.history()
        if latest or safe(self.area/"ready").exists() or safe(self.area/"share.jsonl").exists():
            need(self.live(self.area, self.origin) == latest, "history and manifest differ")
        approvals = {h["pin"]:h["approval"] for h in self.rows("history.jsonl")}
        for row in latest.values():
            if row["operation"] == "upsert":
                proof = row["facts"][0]["evidence_ref"]
                preview, _ = self.plan(row["id"], proof, list(simple(row)), bool(row["attachments"]))
                need(preview["event"] == row and preview["approval"] == approvals[fingerprint(row)],
                     "active disclosure differs from source, review and correct or revoke")
                identified = True
            for a in row.get("attachments", []):
                data = pdf(read(self.area/"files"/a["sha256"]), a["sha256"])
                need(len(data) == a["size"], "wrong payload size")
        links = self.links()
        receipts = self.receipts()
        conflicts = [key + "/" + field for key, r in sorted(receipts.items())
                     for field, state in sorted(r["fields"].items()) if state == "conflict"]
        # A conflict needs a fresh receive, which needs a binding. It stays on the receipt.
        need(rebinding or not conflicts, "unresolved field conflicts: " + ", ".join(conflicts))
        for link in self.rows("links.jsonl"):
            self.local.record(link["local"])
        for key, r in receipts.items():
            if r["local"]:
                need(links.get(key) == r["local"], "orphan receipt")
                if rebinding and r["event"]["operation"] == "upsert":
                    kind, local = self.local.record(r["local"])
                    facts = simple(r["event"])
                    strong = set(STRONG).intersection(facts, local)
                    need(kind == r["event"]["kind"] and self.match(r["event"])[0] == r["local"],
                         "moved record identity mismatch")
                    identified = identified or bool(strong)
            if r["file"] == "verified" or "verified" in r["fields"].values():
                proof = self.local.proof(r["local"], r["proof"])
                need(proof.digest == r["local_sha"] and proof.registration == r["registration"],
                     "local proof changed")
                identified = identified or bool(proof.digest)
                for name, value in simple(r["event"]).items():
                    if r["fields"][name] == "verified":
                        need(name in proof.values and equal(name, proof.values[name], value), "field changed")
                if r["file"] == "verified":
                    a = r["event"]["attachments"][0]
                    need(proof.digest == a["sha256"] and proof.version == a["version"], "proof mismatch")
                    self.verify_checkpoint(r["checkpoint"], r["local"], r["proof"], proof, exact=False)
            if r["file"] == "inbox-await-registration":
                pdf(read(self.intake(r["event"])), r["event"]["attachments"][0]["sha256"])
        if rebinding:
            need(identified, "insufficient local evidence to identify this vault, keep the old binding")
        return dict(published=len(latest), mapped=len(links), received=len(receipts))

    def checkpoint_path(self, name):
        need(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", name),
             "invalid checkpoint name")
        return safe(self.home/"exchange-backups"/name)

    def checkpoint(self, name, local=None, proof=None):
        """Private journal backup. An optional registered proof includes its native evidence chain."""
        with self.writer():
            folder = self.checkpoint_path(name)
            need(bool(local) == bool(proof), "specify both local identity and proof")
            paths = {}
            for n in (*LEDGERS, "ready", "binding"):
                if safe(self.area/n).exists():
                    paths["exchange/"+n] = self.area/n
            for h in self.rows("history.jsonl"):
                for a in h["event"].get("attachments", []):
                    paths["exchange/files/"+a["sha256"]] = self.area/"files"/a["sha256"]
            for r in self.receipts().values():
                if r["file"] == "inbox-await-registration":
                    path = self.intake(r["event"])
                    if path.exists():
                        paths["intake/"+path.name] = path
            if local:
                identity(self.origin, local)
                proof_id(self.origin, local, proof)
                evidence = self.local.proof(local, proof)
                need(evidence.path and evidence.registration, "local original not yet registered")
                for path in (*evidence.records, evidence.path):
                    rel = safe(path).relative_to(self.local.root).as_posix()
                    paths["vault/"+rel] = path
            need(paths, "nothing to preserve")
            directory(folder.parent)
            inventory = {}
            with staged(folder) as tmp:
                for k, path in sorted(paths.items()):
                    data = read(path)
                    dst = safe(tmp/k)
                    dst.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
                    put(dst, data, create=True)
                    inventory[k] = sha(data)
                meta = dict(origin=self.origin, local=local, proof=proof, files=inventory)
                need(all(sha(read(p)) == inventory[k] for k,p in paths.items()), "source changed during backup")
                put(tmp/"manifest.json", encoded(meta), create=True)
                put(tmp/"verified", fingerprint(meta).encode(), create=True)
            return self.verify_checkpoint(name)

    def verify_checkpoint(self, name, local=None, proof=None, evidence=None, restore=False, exact=True):
        """Reread an archive. The original must always match. With exact=False the archived card
        may predate later edits, whose effect on the receipt the caller checks field by field."""
        folder = self.checkpoint_path(name)
        meta = decode_json(read(folder/"manifest.json"))
        need(meta["origin"] == self.origin and fingerprint(meta).encode() == read(folder/"verified"),
             "incomplete or damaged checkpoint")
        if evidence:
            need((meta["local"],meta["proof"]) == (local,proof), "different checkpoint identity")
            for p in (*evidence.records, evidence.path):
                rel = safe(p).relative_to(self.local.root).as_posix()
                archived = meta["files"].get("vault/"+rel)
                need(archived and (archived == sha(read(p)) or not exact and p != evidence.path),
                     "archived proof mismatch")
        members = meta["files"]
        for rel, expected in members.items():
            need(rel.startswith(("exchange/", "intake/", "vault/")) and "\\" not in rel and
                 all(x and not x.startswith(".") for x in rel.split("/")), "unsafe archive member")
            need(sha(read(folder/rel)) == expected, "damaged backup")
        if restore:
            out = safe(self.home/"exchange-review"/name)
            directory(out.parent)
            with staged(out) as tmp:
                for rel, expected in members.items():
                    data = read(folder/rel)
                    need(sha(data) == expected, "damaged backup")
                    dst = safe(tmp/rel)
                    dst.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
                    put(dst, data, create=True)
        return dict(checkpoint=name, files=len(members), review_copy=restore, sha256=fingerprint(meta))


def main(adapter, argv=None):
    """Research requires a fresh project folder on every invocation."""
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    if adapter.origin == "research":
        p.add_argument("--professional-root", type=Path, action="append", metavar="FOLDER",
                       help="only the Professional folder explicitly included in this project")
    sub = p.add_subparsers(dest="action", required=True)
    if adapter.origin == "research":
        sub.add_parser("mode", help="check project context without opening either exchange store")
    for action in ("plan", "publish"):
        s = sub.add_parser(action, help="preview a grant or apply its exact approval digest")
        s.add_argument("key")
        s.add_argument("--proof")
        s.add_argument("--fields", nargs="+")
        s.add_argument("--file", action="store_true", help="authorise one reviewed official PDF")
        s.add_argument("--operation", choices=("upsert", "revoke", "withdraw"), default="upsert")
        if action == "publish":
            s.add_argument("--approve", required=True)
    for name in ("peek", "status"):
        sub.add_parser(name).add_argument("key", nargs="?")
    for name in ("link", "receive", "install", "guard"):
        s = sub.add_parser(name)
        s.add_argument("key")
        s.add_argument("--pin", required=True)
        if name == "link":
            s.add_argument("--local", required=True)
            s.add_argument("--relation", required=True, choices=RELATIONS)
        elif name == "receive":
            s.add_argument("--proof")
            s.add_argument("--take", help="explicitly approved attachment SHA-256")
            s.add_argument("--baseline", help="approved replacement baseline fingerprint")
            s.add_argument("--checkpoint")
        elif name == "install":
            s.add_argument("--take", required=True)
            s.add_argument("--local", required=True)
            s.add_argument("--registration", required=True)
    sub.add_parser("check")
    for name in ("checkpoint", "verify", "restore"):
        s = sub.add_parser(name)
        s.add_argument("name")
        if name == "checkpoint":
            s.add_argument("--local")
            s.add_argument("--proof")
    s = sub.add_parser("rebind", help="reconnect this vault's own store after its folder moved")
    s.add_argument("--from", dest="former", type=Path, required=True, metavar="OLD_FOLDER",
                   help="former absolute path, which must no longer exist. Never saved")
    a = p.parse_args(argv)
    action = a.action
    try:
        peer_root = None
        if adapter.origin == "research":
            if not a.professional_root:
                # No home lookup, lock, binding, manifest, private receipt or directory probe.
                need(action in ("mode", "peek", "status", "check"),
                     "research-only project: exchange disabled")
                print(json.dumps(dict(mode="research-only", exchange_checked=False)))
                return
            need(len(a.professional_root) == 1, "ambiguous Professional project folders")
            peer_root = a.professional_root[0]
            professional_binding(adapter.root, peer_root)
            if action == "mode":
                print(json.dumps(dict(mode="paired", exchange_checked=False)))
                return
        need(Path.cwd().resolve() == adapter.root and adapter.root.name == adapter.origin.title()+"_Wiki",
             "run only from the designated live vault root")
        service = Exchange(adapter, Path.home()/"Library"/"Application Support",
                           professional_root=peer_root, local_only=action in LOCAL_ONLY)
        moved = service.bound() is False
        need(not moved or action in REVIEW or action == "rebind",
             "vault moved or copied, see Recovery. Only status, verify, restore and rebind are available")
        if action in ("plan", "publish"):
            selection = (a.key, a.proof, a.fields or (), a.file, a.operation)
            if action == "plan":
                result = service.plan(*selection)[0]
            else:
                result = service.publish(a.approve, *selection)
        elif action == "guard":
            row = service.current(a.key, a.pin)
            need(row["operation"] == "upsert", "scope withdrawn")
            result = dict(id=a.key, current=a.pin)
        elif action == "link":
            result = service.link(a.key, a.pin, a.local, a.relation)
        elif action == "receive":
            result = service.receive(a.key, a.pin, proof=a.proof, take=a.take,
                                     baseline=a.baseline, checkpoint=a.checkpoint)
        elif action == "install":
            result = service.install(a.key, a.pin, a.take, a.local, a.registration)
        elif action == "checkpoint":
            result = service.checkpoint(a.name, a.local, a.proof)
        elif action in ("verify", "restore"):
            result = service.verify_checkpoint(a.name, restore=action == "restore")
        elif action == "check":
            result = service.check()
        elif action == "rebind":
            result = service.rebind(a.former)
        else:
            result = getattr(service, action)(a.key)
        if moved and action in REVIEW:
            result["workspace"] = "moved-or-copied"
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    except BlockingIOError:
        p.error("another local writer, stop")
    except FileExistsError:
        p.error("that name is already in use, keep it and choose a new one")
    except (OSError, KeyError, TypeError, IndexError, AttributeError, UnicodeError):
        p.error("offline, unreadable or invalid input, retain evidence and check local status")
    except ValueError as exc:
        p.error(str(exc))

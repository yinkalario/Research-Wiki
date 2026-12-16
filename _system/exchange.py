"""Research adapter. The only live channel is separate from the synced vault."""
from pathlib import Path
import re

from exchange_core import FIELDS, VERSIONS, Proof, main, need, pdf, read, safe
from lint import Lint
from wikitools import outputs
from wikitools.projects import reverse_projects
from wikitools.zones import WIKILINK_RE, section_lines


def values(card):
    fm = card.meta
    result = {"title": fm["title"]}
    if fm["kind"] in FIELDS:
        for scheme, field in [("doi", "doi"), ("patent", "patent_id")]:
            ids = [v.partition(":")[2] for v in fm["identifiers"] if v.startswith(scheme+":")]
            if len(ids) == 1 and field in FIELDS[fm["kind"]]:
                result[field] = ids[0]
        # award: may include the recipient's name. It is never exported as a certificate number.
        for event in VERSIONS:
            days = [d for d,e,_,source,_ in card.events if e == event and source != "pending"]
            if days:
                result[event] = min(days)
    return result


class Research:
    origin = "research"

    def __init__(self, root=None):
        self.root = root if root else Path(__file__).resolve().parents[1]
        self.inbox = self.root/"outputs/Inbox"

    def cards(self, kind=None, key=None):
        lint = Lint(self.root, check_hash=False)
        cards = {}
        for k, category in outputs.KINDS.items():
            if kind and k != kind:
                continue
            area = safe(self.root/"outputs"/category)
            for path in area.glob((key or "OUT-*")+"-*.md"):
                rel = path.relative_to(self.root).as_posix()
                need(outputs.card_path(rel), "invalid output identity")
                card = outputs.parse_card(lint, rel, read(path).decode("utf-8"))
                need(card.key not in cards, "duplicate local identity")
                cards[card.key] = card
        return cards

    def card(self, key):
        need(outputs.ID.fullmatch(key), "invalid output number")
        card = self.cards(key=key).get(key)
        need(card and card.meta["kind"] in FIELDS, "unsupported or missing output")
        return card

    def record(self, key):
        c = self.card(key)
        return c.meta["kind"], values(c)

    def records(self, kind):
        return {key:values(c) for key, c in self.cards(kind).items()}

    def proof(self, key, ref):
        c = self.card(key)
        number = int(ref.partition("/E")[2])
        need(0 < number <= len(c.events) and ref == "%s/E%02d" % (key,number), "unregistered event")
        day, event, version, source, evidence = c.events[number-1]
        need(VERSIONS.get(event) == c.meta["kind"] and source in ("file", "owner")
             and c.meta["stage"] not in ("withdrawn","retired"), "unsupported or pending evidence")
        data = {k:v for k,v in values(c).items() if k not in VERSIONS}
        data[event] = day
        if event != "published":
            data.pop("doi", None)
        contribution = "\n".join(section_lines(c.body, "Contribution") or []).strip()
        if contribution:
            data["contribution"] = contribution
        records = (self.root/c.path,)
        if source == "owner":
            return Proof(data, "owner", event, registration=ref, records=records)
        targets = [outputs.target(x) for x in WIKILINK_RE.findall(evidence)]
        need(len(targets) == 1 and targets[0].startswith(c.path[:-3]+"/Materials/"),
             "only the output's own official original is eligible")
        name = targets[0]
        materials, hashes = c.meta["materials"], c.meta["material_hashes"]
        need(len(materials) == len(hashes) and materials.count(name) == 1, "register this version first")
        token = hashes[materials.index(name)]
        need(re.fullmatch("sha256:[a-f0-9]{64}", token) and name.lower().endswith(".pdf"),
             "official PDF proof required")
        h = token[7:]
        path = safe(self.root/name)
        need(self.existing(h) == [key], "ambiguous evidence owner")
        pdf(read(path), h)
        return Proof(data, "official", event, path, h, ref, records)

    def existing(self, h):
        return sorted(c.key for c in self.cards().values() if "sha256:"+h in c.meta["material_hashes"])

    def impact(self, key):
        cards = self.cards()
        path = cards[key].path
        projects = reverse_projects(self.root, {c.path for c in cards.values()})
        direct = [c.key for c in cards.values() if any(p == path for _,p,_ in c.edges)]
        return sorted(set(direct + [k for _,k in projects[path]]))

    def destination(self, target, registration, name, h):
        need(registration == target, "a confirmed OUT owner is required")
        card = self.card(target)
        return self.root/card.path[:-3]/"Materials"/name


if __name__ == "__main__":
    main(Research())

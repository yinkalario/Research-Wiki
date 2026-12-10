#!/usr/bin/env python3
"""Copy a legacy student wiki into a private Research Wiki v3 vault.

Only files under the supplied destination and the explicitly selected report are
written. Existing user-edited files are never overwritten. Write ownership and
input/output checksums are retained in _system/migrations/archive/student-migration-state.json.
"""
import argparse
import ast
from collections import Counter, defaultdict
from datetime import date
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from wikitools.common import table_rows  # noqa: E402

WIKILINK = re.compile(r'\[\[([^\[\]\n]+)\]\]')
ALIAS_SEPARATOR = re.compile(r'\\?\|')
STUDENT_DIRS = ('00_Inbox', '01_Raw', '02_Meetings')
KNOWLEDGE_DIRS = ('Papers', 'Concepts', 'Topics', 'Ideas')
STATE = '_system/migrations/archive/student-migration-state.json'


def sha(data):
    return 'sha256:' + hashlib.sha256(data).hexdigest()


def stable_json(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode()


def relative_file(root, path):
    candidate = Path(root) / path
    if Path(path).is_absolute() or '..' in Path(path).parts or not candidate.resolve().is_relative_to(root):
        raise ValueError('Unsafe vault path: ' + str(path))
    return candidate


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.student-migration-', delete=False) as fp:
        temp = Path(fp.name)
        try:
            fp.write(data)
            fp.flush()
            os.fsync(fp.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def parts(s):
    """Split only the document's first YAML block, retaining all original text."""
    m = re.match(r'\A---\r?\n(.*?)^---[ \t]*\r?\n?', s, re.M | re.S)
    return (m[1].rstrip('\r\n'), s[m.end():]) if m else ('', s)


def field(fm, name):
    m = re.search(r'^' + re.escape(name) + r':[ \t]*(.*)$', fm, re.M)
    return m[1].strip() if m else ''


def scalar(v):
    if v[:1] in ('"', "'"):
        try:
            return ast.literal_eval(v)
        except (ValueError, SyntaxError):
            return v.strip('"\'')
    return v


def array(fm, name):
    v = field(fm, name)
    if v.startswith('['):
        try:
            parsed = ast.literal_eval(v)
            return [str(x) for x in parsed]
        except (ValueError, SyntaxError):
            if v.endswith(']'):
                return [scalar(x.strip()) for x in v[1:-1].split(',') if x.strip()]
            raise ValueError('Unrecognized array in ' + name)
    if v:
        return [str(scalar(v))]
    m = re.search(r'^' + re.escape(name) + r':[ \t]*\r?\n((?:[ \t]*-[ \t]+[^\n]*\n?)+)', fm, re.M)
    return [scalar(re.sub(r'^\s*-\s+', '', x)) for x in m[1].splitlines()] if m else []


def replace_field(fm, key, value):
    line = key + ': ' + json.dumps(value, ensure_ascii=False)
    pat = r'^' + re.escape(key) + r':[^\n]*(?:\n[ \t]*-[ \t]+[^\n]*)*'
    return re.sub(pat, lambda _: line, fm, count=1, flags=re.M) if re.search(pat, fm, re.M) else fm.rstrip() + '\n' + line


def remove_field(fm, key):
    return re.sub(r'^' + re.escape(key) + r':[^\n]*(?:\n[ \t]*-[ \t]+[^\n]*)*\n?', '', fm, count=1, flags=re.M).rstrip()


def doc(fm, body):
    return '---\n' + fm.strip('\n') + '\n---\n' + body


def wikilink(path, label=''):
    name = str(path)
    target = name[:-3] if name.endswith('.md') else name
    return '[[' + target + ('|' + label if label else '') + ']]'


def normalize(text):
    return unicodedata.normalize('NFC', text).casefold().strip()


def files(root):
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError('Symlink requires manual review: ' + str(path.relative_to(root)))
        if path.is_file() and not any(x in ('.git', '.DS_Store', '.gitkeep') for x in path.relative_to(root).parts):
            yield path


def identities(v):
    """Extract only DOI/arXiv metadata supplied by the work, never its references."""
    found = set()
    for m in re.finditer(r'(?i)(?:arxiv\s*:\s*|arxiv\.org/(?:abs|pdf)/)(\d{4}\.\d{4,5})(?:v\d+)?', v):
        found.add('arxiv:' + m[1])
    for m in re.finditer(r'(?i)\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+', v):
        found.add('doi:' + m[0].rstrip('.,;)').lower())
    return found


def paper_index(vault):
    path = vault / '_system/manifest.json'
    if not path.exists():
        return {}
    manifest = json.loads(path.read_text())
    by_id = defaultdict(set)
    records = manifest.get('external_sources', {})
    libraries = {(str(r.get('library', {}).get('type', '')), str(r.get('library', {}).get('id', '')))
                 for r in records.values() if r.get('provider') == 'zotero'}
    one_personal = len(libraries) == 1 and next(iter(libraries))[0] == 'user'
    for record in list(records.values()) + list(manifest.get('sources', {}).values()):
        # Ingest may also update unrelated Source notes. Only an unambiguous
        # primary page, or the sole explicitly updated Source, can identify a work.
        def sources(key):
            return {p for p in record.get(key, []) if p.startswith('wiki/sources/') and
                    p.endswith('.md') and relative_file(vault, p).is_file()}
        hits = sources('pages_created') or sources('pages_updated')
        if len(hits) != 1:
            continue
        ids = identities(str(record.get('canonical_id') or '') + ' ' + str(record.get('source_url') or ''))
        if one_personal and record.get('provider') == 'zotero' and record.get('item_key'):
            ids.add('zotero:' + record['item_key'])
        for ident in ids:
            by_id[ident].update(hits)
    return by_id


def match_paper(fm, index):
    candidates = identities(' '.join(field(fm, n) for n in ('venue', 'doi', 'arxiv', 'canonical_id')))
    z = re.fullmatch(r'zotero://select/library/items/([A-Z0-9]{8})', str(scalar(field(fm, 'zotero'))))
    if z:
        candidates.add('zotero:' + z[1])
    matched = {k: sorted(index[k]) for k in sorted(candidates) if k in index}
    hits = {p for values in matched.values() for p in values}
    status = 'verified-identity' if len(hits) == 1 else 'identity-conflict' if hits else 'legacy-only'
    return {'status': status, 'identities': sorted(candidates), 'matched': matched,
            'source': next(iter(hits)) if len(hits) == 1 else None}


class Migration:
    def __init__(self, source, vault, student=None, all_students=False):
        self.src = source.resolve()
        self.dst = vault.resolve()
        if self.src.is_relative_to(self.dst) or self.dst.is_relative_to(self.src):
            raise ValueError('Source and destination must be separate directory trees.')
        if not (self.src / '01_Students').is_dir() or not (self.src / '00_Wiki').is_dir():
            raise ValueError('Source must contain 01_Students and 00_Wiki.')
        if not self.dst.is_dir():
            raise ValueError('Destination vault must already exist.')
        self.state_file = relative_file(self.dst, STATE)
        self.previous = json.loads(self.state_file.read_text()) if self.state_file.is_file() else {}
        if self.previous and self.previous.get('version') != 1:
            raise ValueError('Unknown migration state version.')
        self.students = sorted(d.name for d in (self.src / '01_Students').iterdir() if d.is_dir() and d.name != '.git')
        if student and student not in self.students:
            raise ValueError('Unknown student directory: ' + student)
        self.full = all_students or self.previous.get('complete_scope', False)
        before = set(self.previous.get('students', []))
        self.selected = set(self.students) if self.full else before | {student}
        if self.selected - set(self.students):
            raise ValueError('Previously migrated student directory is missing in this source.')
        self.inputs = {f.relative_to(self.src).as_posix(): f for f in files(self.src)}
        self.pages = {}
        self.meetings = {}
        self.materials = {}
        self.active = set()
        self.names = defaultdict(set)
        self.pending = []
        self.missing = []
        self.matches = {}
        self.outputs = {}
        self.dirs = set()
        self.classification = {}
        self.input_hashes = {}
        self.origin_targets = defaultdict(list)
        self.by_id = paper_index(self.dst)
        self.plan_names()

    def digest(self, name):
        if name not in self.input_hashes:
            self.input_hashes[name] = sha(self.inputs[name].read_bytes())
        return self.input_hashes[name]

    def name(self, src, dst, category):
        self.pages[src] = dst
        self.classification[src] = category
        for alias in (src, src.removesuffix('.md'), PurePosixPath(src).stem):
            self.names[normalize(alias)].add(src)

    def plan_names(self):
        for src, fp in self.inputs.items():
            p = PurePosixPath(src)
            if p.parts[0] == '00_Wiki':
                if len(p.parts) == 2 and p.name in ('index.md', 'log.md'):
                    self.name(src, 'students/Library/History/Legacy student ' + p.name, 'historical-navigation')
                elif len(p.parts) >= 3 and p.parts[1] in KNOWLEDGE_DIRS and fp.suffix == '.md':
                    self.name(src, 'students/Library/' + '/'.join(p.parts[1:]), 'legacy-' + p.parts[1].lower())
                continue
            if p.parts[0] != '01_Students' or len(p.parts) < 3:
                continue
            student = p.parts[1]
            prefix = 'students/' + student
            if len(p.parts) == 3 and fp.suffix == '.md':
                fm, _ = parts(fp.read_text())
                if scalar(field(fm, 'type')) == 'student' or p.stem == student.partition('_')[2]:
                    self.name(src, prefix + '/' + p.name, 'profile')
                else:
                    self.name(src, prefix + '/Notes/' + p.name, 'student-note')
            elif p.parts[2] == '02_Meetings' and len(p.parts) == 4 and fp.suffix == '.md':
                fm, _ = parts(fp.read_text())
                meeting_date = str(scalar(field(fm, 'date'))) or p.name[:10]
                date.fromisoformat(meeting_date)
                dest = prefix + '/Meetings/' + meeting_date + '/' + p.name
                self.name(src, dest, 'meeting')
                self.meetings[src] = array(fm, 'raw')
        for src in self.pages:
            fm, _ = parts(self.inputs[src].read_text())
            for alias in array(fm, 'aliases'):
                self.names[normalize(alias)].add(src)
        if self.full:
            self.active = set(self.pages)
        else:
            self.active = {s for s in self.pages if s.startswith('01_Students/') and PurePosixPath(s).parts[1] in self.selected}
            selected_pages = set(self.active)
            for src in sorted(selected_pages):
                for target in self.link_targets(self.inputs[src].read_text()):
                    if target.startswith('00_Wiki/') and self.classification[target].startswith('legacy-'):
                        self.active.add(target)
            # Some reading notes only have a backlink to the meeting. Include
            # their exact old group use even if the meeting omitted the paper.
            for src in self.pages:
                if self.classification[src] == 'legacy-papers' and set(self.link_targets(self.inputs[src].read_text())) & selected_pages:
                    self.active.add(src)
        self.claim_materials()

    def lookup(self, link):
        base = ALIAS_SEPARATOR.split(link, maxsplit=1)[0].split('#', 1)[0].strip()
        hits = self.names.get(normalize(base), set())
        return next(iter(hits)) if len(hits) == 1 else None

    def link_targets(self, text):
        return [target for m in WIKILINK.finditer(text) if (target := self.lookup(m[1]))]

    def rewrite(self, text, src):
        def link(m, separator):
            v = m[1]
            pieces = ALIAS_SEPARATOR.split(v, maxsplit=1)
            original = pieces[0]
            label = pieces[1] if len(pieces) == 2 else None
            base, anchor, heading = original.partition('#')
            if not base.strip():
                return m[0]
            target = self.lookup(v)
            if target in self.active:
                dest = self.pages[target].removesuffix('.md')
                caption = base if label is None else label
                if separator == r'\|':
                    caption = re.sub(r'(?<!\\)\|', lambda _: r'\|', caption)
                return '[[' + dest + (anchor + heading if anchor else '') + separator + caption + ']]'
            if not target and src.startswith('00_Wiki/') and self.full:
                self.pending.append({'origin':src,'target':v,'status':'unresolved-legacy-link'})
            elif target:
                self.pending.append({'origin':src,'target':target,'status':'outside-pilot'})
            else:
                self.pending.append({'origin':src,'target':v,'status':'unresolved-legacy-link'})
            return (v if label is None else label) + '（旧库链接待接入）'

        lines = text.splitlines(keepends=True)
        rows = set(table_rows(lines))
        for i, line in enumerate(lines):
            separator = r'\|' if i in rows else '|'
            lines[i] = WIKILINK.sub(lambda match: link(match, separator), line)
        return ''.join(lines)

    def claim_materials(self):
        slots = {}
        for meeting in sorted(self.meetings):
            if meeting not in self.active:
                continue
            student = PurePosixPath(meeting).parts[1]
            base = self.src / '01_Students' / student
            records = []
            for ref in self.meetings[meeting]:
                ref = str(ref)
                raw = PurePosixPath(ref)
                if raw.is_absolute() or '..' in raw.parts:
                    found = None
                else:
                    choices = [base / raw, self.src / raw, base / '01_Raw' / raw.name]
                    found = next((x.relative_to(self.src).as_posix() for x in choices if x.resolve().is_relative_to(base)
                                  and x.is_file() and x.relative_to(self.src).as_posix() in self.inputs), None)
                if found:
                    canonical = self.materials.get(found)
                    if not canonical:
                        base_target = PurePosixPath(self.pages[meeting]).parent / 'materials' / raw.name
                        candidate = base_target
                        version = 1
                        digest = self.digest(found)
                        while normalize(str(candidate)) in slots and slots[normalize(str(candidate))][1] != digest:
                            version += 1
                            candidate = base_target.with_name(base_target.stem + ' (' + str(version) + ')' + base_target.suffix)
                        canonical, _ = slots.setdefault(normalize(str(candidate)), (str(candidate), digest))
                        self.materials[found] = canonical
                        self.classification[found] = 'meeting-material'
                    records.append({'reference':ref, 'source':found, 'target':canonical,
                                    'sha256':self.digest(found), 'status':'available'})
                else:
                    rec = {'meeting':self.pages[meeting], 'reference':ref, 'status':'missing-in-source-copy'}
                    self.missing.append(rec)
                    records.append(rec)
            self.meetings[meeting] = records

    def add(self, dst, data, origin, role):
        if isinstance(data, str):
            data = data.encode()
        if dst in self.outputs:
            old = self.outputs[dst]
            if old['data'] == data and role == old['role'] == 'meeting-material':
                if dst not in self.origin_targets[origin]:
                    self.origin_targets[origin].append(dst)
                return
            if old['data'] != data or old['origin'] != origin:
                raise ValueError('Two inputs map to the same destination: ' + dst)
            return
        self.outputs[dst] = {'data':data,'origin':origin,'role':role,'sha256':sha(data)}
        self.origin_targets[origin].append(dst)

    def render(self):
        for student in self.selected:
            self.dirs.update('students/' + student + '/' + d for d in ['Inbox', 'Meetings', 'Notes'])
        for src in sorted(self.active):
            dst = self.pages[src]
            cat = self.classification[src]
            text = self.inputs[src].read_text()
            fm, body = parts(text)
            body = self.rewrite(body, src)
            if cat == 'meeting':
                # Rewrite only navigation, leave all other authorship and data intact.
                fm = self.rewrite(fm, src)
                fm = remove_field(fm, 'raw')
                records = self.meetings[src]
                available = list({x['target']: x for x in records if x['status'] == 'available'}.values())
                missing = [x for x in records if x['status'] != 'available']
                for k, val in [('materials',[x['target'] for x in available]),('material_hashes',[x['sha256'] for x in available]),
                               ('missing_materials',[x['reference'] for x in missing])]:
                    fm = replace_field(fm, k, val)
                # Original notes may also quote the old relative raw paths. Keep their
                # wording, update exact available references, show unavailable originals separately.
                for r in available:
                    body = body.replace(r['reference'], r['target'])
                if records:
                    lines = [wikilink(r['target'], PurePosixPath(r['target']).name) for r in available]
                    lines.extend('未定位原件 `' + r['reference'] + '`' for r in missing)
                    body = body.rstrip() + '\n\n## 会议材料\n\n' + '\n'.join('- ' + l for l in lines) + '\n'
            elif cat.startswith('legacy-'):
                # Only factual group-use belongs here; linkage never promotes a historical note to evidence.
                if cat == 'legacy-papers':
                    match = match_paper(fm, self.by_id)
                    self.matches[dst] = match
                    fm = replace_field(fm, 'identity_match', match['status'])
                    if match['source']:
                        body = body.rstrip() + '\n\n## 文献库记录\n\n' + wikilink(match['source'], '同一文献的研究库笔记') + '\n'
                fm = self.rewrite(fm, src)
                fm = replace_field(fm, 'legacy_record', True)
            elif cat == 'historical-navigation':
                self.add(dst, body if not fm else doc(self.rewrite(fm, src),body), src, cat)
                continue
            else:
                fm = self.rewrite(fm, src)
            self.add(dst, doc(fm,body) if fm else body, src, cat)
        for src, dst in self.materials.items():
            self.add(dst, self.inputs[src].read_bytes(), src, 'meeting-material')
        for src, path in self.inputs.items():
            p = PurePosixPath(src)
            if src in self.pages or src in self.materials:
                continue
            if p.parts[0]=='01_Students' and len(p.parts)>=3 and p.parts[1] in self.selected:
                student = p.parts[1]
                prefix = 'students/'+student+'/'
                if p.parts[2] == '00_Inbox':
                    self.classification[src]='pending-inbox'
                    self.add(prefix+'Inbox/'+'/'.join(p.parts[3:]),path.read_bytes(),src,'pending-inbox')
                else:
                    self.loose_note(src, student)
            elif self.full and p.parts[0]=='00_Wiki':
                dst = 'students/Library/History/Other/'+'/'.join(p.parts[1:])
                self.classification[src]='unclassified-library-material'
                self.add(dst, path.read_bytes(),src,'unclassified-library-material')
            elif self.full and len(p.parts) == 1:
                # These are historical documents/data, never nested active agent
                # instructions or Git settings. Keep the exact original bytes.
                dst = 'students/Library/History/Legacy root ' + p.name + '.txt'
                self.classification[src] = 'historical-root-document'
                self.add(dst, path.read_bytes(), src, 'historical-root-document')
        return self

    def loose_note(self, src, student):
        p = PurePosixPath(src)
        stub = p.stem + ' — ' + self.digest(src)[7:15]
        prefix = 'students/' + student + '/Notes/'
        dest = prefix + 'materials/' + '/'.join(p.parts[2:])
        home = next((self.pages[k] for k in self.pages if k.startswith('01_Students/'+student+'/') and self.classification[k]=='profile'),None)
        fm = 'type: student_note'
        if home:
            fm = replace_field(fm, 'student', wikilink(home, PurePosixPath(home).stem))
        for k,val in [('materials',[dest]),('material_hashes',[self.digest(src)]),('missing_materials',[])]:
            fm = replace_field(fm,k,val)
        body = '\n# ' + p.stem + '\n\n旧库保存的独立材料，尚未确认所属组会。\n\n' + wikilink(dest,p.name)+'\n'
        self.classification[src]='unassigned-student-material'
        self.add(dest,self.inputs[src].read_bytes(),src,'unassigned-student-material')
        self.add(prefix+stub+'.md',doc(fm,body),src,'student-note')

    def run(self, dry_run):
        old = self.previous.get('outputs', {})
        conflicts = []
        events = {}
        next_state = dict(old)
        for dst, row in sorted(self.outputs.items()):
            file = relative_file(self.dst,dst)
            existing = sha(file.read_bytes()) if file.is_file() else None
            if file.exists() and not file.is_file():
                conflicts.append(dst)
                continue
            if existing == row['sha256']:
                action = 'unchanged'
            elif existing is None:
                action = 'create'
            elif old.get(dst, {}).get('sha256') == existing:
                action = 'update-generated'
            else:
                conflicts.append(dst)
                continue
            events[dst] = action
            next_state[dst] = {k:row[k] for k in ('origin','role','sha256')}
            next_state[dst]['source_sha256'] = self.digest(row['origin'])
        if conflicts:
            raise ValueError('Existing files changed or unowned; no writes made: ' + ', '.join(conflicts))
        if not dry_run:
            for d in sorted(self.dirs):
                relative_file(self.dst,d).mkdir(parents=True,exist_ok=True)
            for dst, action in events.items():
                if action != 'unchanged':
                    put(relative_file(self.dst,dst),self.outputs[dst]['data'])
            state = {'version':1,'complete_scope':self.full,'students':sorted(self.selected),'outputs':next_state}
            data = stable_json(state)
            if not self.state_file.is_file() or self.state_file.read_bytes()!=data:
                put(self.state_file,data)
        source_inventory=[]
        for key in sorted(self.inputs):
            dest = self.origin_targets.get(key,[])
            classifier=self.classification.get(key)
            classification=classifier or ('historical-protocol-in-source' if '/' not in key else 'outside-selection')
            included=bool(dest)
            source_inventory.append({'path':key,'sha256':self.digest(key),'category':classification,'included':included,'targets':dest})
        return {'version':1,'scope':'all' if self.full else 'pilot','dry_run':dry_run,'students':sorted(self.selected),
            'input_files':source_inventory, 'outputs':[{**next_state[k],'path':k,'action':v} for k,v in events.items()],
            'output_counts':dict(Counter(events.values())), 'meetings':{self.pages[k]:v for k,v in self.meetings.items() if k in self.active},
            'missing_materials':self.missing,'legacy_paper_matches':self.matches,'pending_links':self.pending,
            'state_file':STATE}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source',type=Path,required=True)
    ap.add_argument('--vault',type=Path,required=True)
    sel=ap.add_mutually_exclusive_group(required=True)
    sel.add_argument('--student',metavar='YEAR_NAME'); sel.add_argument('--all',action='store_true')
    ap.add_argument('--report',type=Path,required=True,help='Private JSON reconciliation path')
    ap.add_argument('--dry-run',action='store_true',help='Write only the requested report')
    a=ap.parse_args()
    try:
        migr=Migration(a.source,a.vault,a.student,a.all).render()
        report_path=a.report.resolve()
        if report_path.is_relative_to(migr.src) or (report_path.is_relative_to(migr.dst) and
          (report_path.relative_to(migr.dst).as_posix() in migr.outputs or report_path==migr.state_file)):
            raise ValueError('Report path collides with source or managed data.')
        report=migr.run(a.dry_run)
        put(report_path,stable_json(report))
        print(json.dumps({'report':str(report_path),'counts':report['output_counts'],'students':len(report['students']),
                   'missing_refs':len(report['missing_materials']),'paper_status':dict(Counter(v['status'] for v in report['legacy_paper_matches'].values())),
                   'pending_links':len(report['pending_links'])},ensure_ascii=False))
    except (OSError,UnicodeError,ValueError,TypeError,KeyError) as e:
        ap.exit(1,'Migration stopped: '+str(e)+'\n')


if __name__=='__main__':
    main()

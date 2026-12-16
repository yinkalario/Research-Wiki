"""Private exchange and project context. All files and grants are synthetic."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"_system"))
import exchange_core as x
from exchange import Research
from test_outputs import OutputFixture


def document(note):
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 100 100] /Resources << >> >>"]
    pdf = b"%PDF-1.4\n%"+note.encode()+b"\n"
    offsets = []
    for n,obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n" % n + obj + b"\nendobj\n"
    start = len(pdf)
    return (pdf+b"xref\n0 4\n0000000000 65535 f \n"+
            b"".join(b"%010d 00000 n \n" % i for i in offsets)+
            b"trailer\n<< /Size 4 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % start)


def mark_professional(root):
    (root/"_system").mkdir(parents=True, exist_ok=True)
    (root/"AGENTS.md").write_text("# Professional_Wiki 维护协议 v1.2.0\n", encoding="utf-8")
    (root/"_system/pw.py").write_text("raise AssertionError('must never execute')\n")
    return root


class Mini:
    def __init__(self, base, role):
        self.origin = role
        self.root = base / role
        self.inbox = self.root/"Inbox"
        self.inbox.mkdir(parents=True)
        if role == "professional":
            mark_professional(self.root)
        self.items, self.proofs = {}, {}

    def add(self, key, ref, values, source="sample", kind="paper"):
        path = self.root/key/"source.pdf"
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(document(source))
        self.items[key] = (kind, values)
        self.proofs[key,ref] = x.Proof(values, "official", "awarded" if kind=="award" else "published",
                                       path,x.sha(path.read_bytes()),ref)

    def record(self, key):
        return self.items[key]

    def records(self, kind):
        return {k:v for k,(typ,v) in self.items.items() if typ == kind}

    def proof(self, key, ref):
        proof = self.proofs[key,ref]
        x.pdf(x.read(proof.path),proof.digest)
        return proof

    def existing(self, h):
        return [k for (k,_),p in self.proofs.items() if p.digest == h]

    def impact(self, key):
        return ["local-review"]

    def destination(self, target, reg, name, h):
        return self.root/target/"Materials"/name


PUB, SRC, OUT, EVENT = "PUB-0001", "SRC-0001", "OUT-0001", "OUT-0001/E01"
FIELDS = {"title":"Synthetic record", "doi":"10.9999/example", "published":"2030-02-01"}


def send(service, *args, **kwargs):
    plan = service.plan(*args, **kwargs)[0]
    result = service.publish(plan["approval"], *args, **kwargs)
    assert result["pin"] == plan["pin"]
    return plan["pin"]


class ProjectFolders(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.local = self.root/"Lab"/"Research_Wiki"
        self.local.mkdir(parents=True)
        self.home = self.root/"profile"
        self.base = self.home/"Library"/"Application Support"
        self.base.mkdir(parents=True)
        # A non-adjacent, renamed folder with spaces. The peer CLI is never imported.
        self.pro = Mini(self.root/"Other drive"/"职业 档案","professional")
        self.pro.add(PUB,SRC,FIELDS.copy())
        self.peer = x.Exchange(self.pro,self.base)
        self.pin = send(self.peer,PUB,SRC,list(FIELDS))
        self.folder = ["--professional-root",str(self.pro.root)]

    def invoke(self, *args, error=False):
        out, err = StringIO(), StringIO()
        with patch.object(Path,"cwd",return_value=self.local), patch.object(x.os,"umask"), \
                redirect_stdout(out), redirect_stderr(err):
            if error:
                with self.assertRaises(SystemExit) as raised:
                    x.main(Research(self.local),args)
                self.assertNotEqual(raised.exception.code,0)
                self.assertEqual(out.getvalue(),"")
                return err.getvalue()
            x.main(Research(self.local),args)
        return json.loads(out.getvalue())

    def test_standalone_is_silent_even_with_sibling_and_prior_grant(self):
        mark_professional(self.local.parent/"Professional_Wiki")
        with patch.object(Path,"home",side_effect=AssertionError("private store probe")), \
                patch.object(x,"read",side_effect=AssertionError("unexpected read")), \
                patch.object(x,"safe",side_effect=AssertionError("unexpected path probe")):
            for command in ("mode","peek","check","status"):
                self.assertEqual(self.invoke(command),{"mode":"research-only","exchange_checked":False})
            for args in [("plan",OUT),("publish",OUT,"--approve",self.pin),
                         ("receive",PUB,"--pin",self.pin),("guard",PUB,"--pin",self.pin),
                         ("link",PUB,"--pin",self.pin,"--local",OUT,"--relation","same"),
                         ("install",PUB,"--pin",self.pin,"--local",OUT,"--take",self.pin,
                          "--registration",OUT),("checkpoint","a"),("restore","a"),("verify","a"),
                         ("rebind","--from","/former")]:
                self.assertIn("exchange disabled",self.invoke(*args,error=True))
            with self.assertRaises(ValueError):
                x.Exchange(Research(self.local),self.base)

    def test_pair_is_per_command_and_never_attached_by_name(self):
        with patch.object(Path,"home",return_value=self.home):
            self.assertEqual(self.invoke(*self.folder,"mode"),{"mode":"paired","exchange_checked":False})
            self.assertEqual(self.invoke(*self.folder,"peek",PUB)[0]["pin"],self.pin)
            self.assertEqual(self.invoke("peek")["mode"],"research-only")
            self.assertEqual(self.invoke(*self.folder,"peek",PUB)[0]["pin"],self.pin)
        self.assertFalse((self.base/"Research_Wiki").exists())
        self.assertFalse(list(self.local.iterdir()))

    def test_ambiguous_unsafe_or_wrong_folder_never_opens_store(self):
        wrong = self.root/"Professional_Wiki"
        wrong.mkdir()
        (wrong/"AGENTS.md").write_text("# Other vault")
        link = self.root/"alias"
        link.symlink_to(self.pro.root)
        with patch.object(Path,"home",side_effect=AssertionError("private store probe")):
            for path in [wrong,link,self.local,self.local.parent,self.local/"nested",
                         self.root/"gone",Path("relative"),self.pro.root/".."]:
                self.invoke("--professional-root",str(path),"peek",error=True)
            self.invoke(*self.folder,*self.folder,"peek",error=True)

    def test_wrong_copy_or_replaced_binding_stops_before_manifest_or_receipt(self):
        clone = mark_professional(self.root/"copy"/self.pro.root.name)
        r = x.Exchange(Research(self.local),self.base,professional_root=self.pro.root)
        actual_read = x.read
        def checked(path,*args):
            self.assertNotIn(path.name,("ready","share.jsonl","received.jsonl","links.jsonl"))
            return actual_read(path,*args)
        with patch.object(Path,"home",return_value=self.home), patch.object(x,"read",side_effect=checked):
            err = self.invoke("--professional-root",str(clone),"peek",error=True)
            self.assertIn("another workspace",err)
            self.assertNotIn(str(clone),err)
            (self.peer.area/"binding").write_text("0"*64)
            with self.assertRaises(ValueError):
                r.receive(PUB,self.pin)
            (self.peer.area/"binding").rename(self.peer.area/"missing")
            self.invoke(*self.folder,"peek",error=True)
        self.assertFalse(r.home.exists())


    def test_moved_research_vault_keeps_review_and_rebinds_explicitly(self):
        with patch.object(Path,"home",return_value=self.home):
            fixture = OutputFixture()
            fixture.root = self.local
            fixture.card(1,title=FIELDS["title"],identifiers=["doi:"+FIELDS["doi"]])
            self.invoke(*self.folder,"receive",PUB,"--pin",self.pin)
            self.invoke(*self.folder,"checkpoint","before")
            former = self.local
            self.local = self.root/"New place"/"Research_Wiki"
            self.local.parent.mkdir()
            former.rename(self.local)
            store = self.base/"Research_Wiki"/"exchange"
            before = {p.name:p.read_bytes() for p in store.iterdir()}
            for command in (["status"],["verify","before"],["restore","before"]):
                self.assertEqual(self.invoke(*self.folder,*command)["workspace"],"moved-or-copied")
            for command in (["peek"],["check"],["checkpoint","after"],["receive",PUB,"--pin",self.pin]):
                self.assertIn("rebind",self.invoke(*self.folder,*command,error=True))
            self.assertIn("does not match",self.invoke(*self.folder,"rebind","--from",
                                                       str(self.root/"Elsewhere"),error=True))
            former.mkdir()
            self.assertIn("still exists",self.invoke(*self.folder,"rebind","--from",str(former),error=True))
            former.rmdir()
            self.assertEqual({p.name:p.read_bytes() for p in store.iterdir()},before)
            rebind = [*self.folder,"rebind","--from",str(former)]
            self.assertEqual(self.invoke(*rebind),{"workspace":"rebound"})
            self.assertEqual(self.invoke(*rebind),{"workspace":"unchanged"})
            self.assertEqual(self.invoke(*self.folder,"check")["received"],1)
            self.assertNotIn("workspace",self.invoke(*self.folder,"status"))
            self.assertEqual(self.invoke(*self.folder,"peek",PUB)[0]["state"],"unchanged")
            for file in store.iterdir():
                self.assertNotIn(str(former).encode(),file.read_bytes())

    def test_rebind_checks_the_destination_before_changing_the_binding(self):
        with patch.object(Path,"home",return_value=self.home):
            fixture = OutputFixture()
            fixture.root = self.local
            fixture.card(1,title=FIELDS["title"],identifiers=["doi:"+FIELDS["doi"]])
            self.invoke(*self.folder,"receive",PUB,"--pin",self.pin)
            former = self.local
            former.rename(former.with_name("actual-move"))
            self.local = self.root/"Other"/"Research_Wiki"
            self.local.mkdir(parents=True)
            fixture.root = self.local
            binding = self.base/"Research_Wiki/exchange/binding"
            before = binding.read_bytes()
            for number, doi in [(2,FIELDS["doi"]), (1,"10.9999/different")]:
                fixture.card(number,identifiers=["doi:"+doi])
                self.invoke(*self.folder,"rebind","--from",str(former),error=True)
                self.assertEqual(binding.read_bytes(),before)

    def test_conflict_survives_a_move_and_can_then_be_resolved(self):
        with patch.object(Path,"home",return_value=self.home):
            fixture = OutputFixture()
            fixture.root = self.local
            fixture.card(1,title="Local title",identifiers=["doi:"+FIELDS["doi"]])
            receive = [*self.folder,"receive",PUB,"--pin",self.pin]
            self.assertEqual(self.invoke(*receive)["fields"]["title"],"conflict")
            former = self.local
            self.local = self.root/"New place"/"Research_Wiki"
            self.local.parent.mkdir()
            former.rename(self.local)
            fixture.root = self.local
            store = self.base/"Research_Wiki"/"exchange"
            before = {p.name:p.read_bytes() for p in store.iterdir() if p.name != "binding"}
            rebind = [*self.folder,"rebind","--from",str(former)]
            # A conflict never excuses a wrong identity.
            fixture.card(1,title="Local title",identifiers=["doi:10.9999/different"])
            self.assertIn("identity mismatch",self.invoke(*rebind,error=True))
            fixture.card(1,title="Local title",identifiers=["doi:"+FIELDS["doi"]])
            self.assertEqual(self.invoke(*rebind),{"workspace":"rebound"})
            self.assertEqual({p.name:p.read_bytes() for p in store.iterdir() if p.name != "binding"},before)
            self.assertIn(PUB+"/title",self.invoke(*self.folder,"check",error=True))
            fixture.card(1,title=FIELDS["title"],identifiers=["doi:"+FIELDS["doi"]])
            self.assertNotEqual(self.invoke(*receive)["fields"]["title"],"conflict")
            self.assertEqual(self.invoke(*self.folder,"check")["received"],1)

    def test_unmatched_receipt_alone_cannot_identify_a_moved_vault(self):
        with patch.object(Path,"home",return_value=self.home):
            self.invoke(*self.folder,"receive",PUB,"--pin",self.pin)
            former = self.local
            self.local = self.root/"Research_Wiki"
            former.rename(self.local)
            error = self.invoke(*self.folder,"rebind","--from",str(former),error=True)
            self.assertIn("insufficient local evidence",error)
            self.assertEqual(self.invoke(*self.folder,"status")["workspace"],"moved-or-copied")

    def test_moved_professional_vault_leaves_local_recovery_available(self):
        with patch.object(Path,"home",return_value=self.home):
            self.invoke(*self.folder,"receive",PUB,"--pin",self.pin)
            moved = self.root/"Moved archive"
            self.pro.root.rename(moved)
            folder = ["--professional-root",str(moved)]
            self.assertFalse(self.invoke(*folder,"status")["live_scope_checked"])
            self.invoke(*folder,"checkpoint","offline")
            self.invoke(*folder,"verify","offline")
            self.invoke(*folder,"restore","offline")
            for command in (["peek"],["check"],["guard",PUB,"--pin",self.pin],
                            ["receive",PUB,"--pin",self.pin]):
                self.assertIn("another workspace",self.invoke(*folder,*command,error=True))


class Contract(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.base = Path(scratch.name).resolve()
        self.p = x.Exchange(Mini(self.base,"professional"),self.base)
        self.r = x.Exchange(Mini(self.base,"research"),self.base,professional_root=self.p.local.root)
        self.p.local.add(PUB, SRC, FIELDS.copy())
        self.r.local.add(OUT, EVENT, FIELDS.copy(), "alternate")
        self.args = (PUB, SRC, list(FIELDS))
        self.h = self.p.local.proof(PUB, SRC).digest

    def test_discovery_mapping_no_echo_and_two_local_ids(self):
        with self.assertRaises(ValueError):
            self.r.peek()
        self.assertFalse(self.r.home.exists())
        pin = send(self.p, *self.args)
        event = self.r.peek(PUB)[0]
        self.assertEqual(event["match"],"identifier")
        self.assertFalse(self.r.home.exists())
        self.assertEqual(event["event"]["attachments"],[])
        first = self.r.receive(PUB, pin, proof=EVENT)
        self.assertEqual(set(first["fields"].values()), {"verified"})
        self.assertEqual(self.r.status(OUT)["mappings"][0]["local"],OUT)
        self.assertEqual(self.r.receive(PUB,pin),first)
        self.assertEqual(len(self.r.rows("received.jsonl")),1)
        self.assertEqual(send(self.p,*self.args), pin)
        self.assertEqual(len(self.p.rows("history.jsonl")),1)
        with self.assertRaisesRegex(ValueError,"echo"):
            self.r.plan(OUT,EVENT,["title"])
        self.assertEqual(self.r.check(),dict(published=0,mapped=1,received=1))
        self.assertEqual(self.p.check(),dict(published=1,mapped=0,received=0))

    def test_explicit_only_minimal_evidence_and_collision(self):
        for bad in ["authors","path","eligibility","project","identity","volume-doi"]:
            with self.assertRaises(ValueError):
                self.p.plan(PUB,SRC,["title",bad])
        with self.assertRaises(ValueError):
            self.p.publish("0"*64,*self.args)
        self.assertFalse((self.p.area/"share.jsonl").exists())
        pin = send(self.p,PUB,SRC,["title"])
        self.assertEqual(self.r.peek()[0]["match"],"candidate")
        self.assertIsNone(self.r.receive(PUB,pin)["local"])
        self.r.link(PUB,pin,OUT,"related-proof")
        self.assertFalse(self.r.links())
        self.r.link(PUB,pin,OUT,"guidance")
        self.assertFalse(self.r.links())
        self.r.local.add("OUT-0002","OUT-0002/E01",FIELDS.copy())
        pin = send(self.p,*self.args)
        with self.assertRaisesRegex(ValueError,"conflicting"):
            self.r.receive(PUB,pin)
        self.assertFalse(self.r.links())

    def test_file_retry_and_checkpoint(self):
        pin = send(self.p,*self.args,file=True)
        path = self.p.area/"files"/self.h
        original = path.read_bytes()
        path.write_bytes(document("changed"))
        with self.assertRaisesRegex(ValueError,"corrupt"):
            self.r.receive(PUB,pin,take=self.h,proof=EVENT)
        receipt = self.r.receipts()[PUB]
        self.assertEqual(receipt["file"],"pending-file")
        self.assertEqual(set(receipt["fields"].values()),{"verified"})
        self.assertFalse(list(self.r.local.inbox.iterdir()))
        path.write_bytes(original)
        staged = self.r.receive(PUB,pin,take=self.h)
        self.assertEqual(staged["file"],"inbox-await-registration")
        self.assertEqual(self.r.receive(PUB,pin,take=self.h),staged)
        self.assertEqual(len(self.r.rows("received.jsonl")),2)
        self.assertEqual(len(list(self.r.local.inbox.iterdir())),1)
        self.r.install(PUB,pin,self.h,OUT,OUT)
        self.r.install(PUB,pin,self.h,OUT,OUT)
        self.r.local.add(OUT,"OUT-0001/E02",FIELDS.copy())
        self.assertEqual(self.r.receive(PUB,pin,proof="OUT-0001/E02")["file"],"pending-checkpoint")
        self.r.checkpoint("proof",OUT,"OUT-0001/E02")
        done = self.r.receive(PUB,pin,proof="OUT-0001/E02",checkpoint="proof")
        self.assertEqual(done["file"],"verified")
        self.assertEqual(self.r.receive(PUB,pin),done)
        self.r.checkpoint("done")
        self.r.verify_checkpoint("done",restore=True)
        self.assertEqual((self.r.home/"exchange-review/done/exchange/received.jsonl").read_bytes(),
                         (self.r.area/"received.jsonl").read_bytes())
        self.r.check()
        with self.assertRaises(FileExistsError):
            self.r.verify_checkpoint("done",restore=True)

    def test_interrupted_checkpoint_or_restore_leaves_the_name_free(self):
        pin = send(self.p,*self.args)
        self.r.receive(PUB,pin,proof=EVENT)
        real_put = x.put
        for action in (lambda: self.r.checkpoint("again"),
                       lambda: self.r.verify_checkpoint("again",restore=True)):
            calls = []
            def crash(*args, **kwargs):
                calls.append(args)
                if len(calls) == 2:
                    raise OSError("crash")
                return real_put(*args,**kwargs)
            with patch.object(x,"put",crash):
                with self.assertRaisesRegex(OSError,"crash"):
                    action()
            self.assertFalse(list(self.r.home.rglob(".pending-*")))
            self.assertEqual(action()["checkpoint"],"again")
        with self.assertRaises(FileExistsError):
            self.r.checkpoint("again")

    def test_history_shrink_withdrawal_offline_and_revocation(self):
        pin = send(self.p,*self.args,file=True)
        self.r.receive(PUB,pin,proof=EVENT)
        self.p.local.items[PUB][1]["published"] = "2030-02-03"
        newer = send(self.p,*self.args)
        change = self.r.peek()[0]
        self.assertEqual(change["changed"],["published"])
        self.assertTrue(change["stop_previous_file"])
        self.assertEqual(change["review"],["local-review"])
        self.assertEqual(self.r.receive(PUB,newer,proof=EVENT)["fields"]["published"],"conflict")
        with self.assertRaisesRegex(ValueError,"PUB-0001.*published"):
            self.r.check()
        reduced = send(self.p,PUB,SRC,["doi"])
        self.assertEqual(self.r.receive(PUB,reduced)["omitted"],["published","title"])
        self.assertEqual(self.r.check()["received"],1)
        self.assertEqual(self.r.local.record(OUT)[1]["published"],"2030-02-01")
        for op in ["withdraw","revoke"]:
            stopped = send(self.p,PUB,operation=op)
            self.assertNotIn(b"example",(self.p.area/"share.jsonl").read_bytes())
            self.assertEqual(self.r.receive(PUB,stopped)["file"],"stop-reuse")
        self.assertEqual(len(self.r.rows("received.jsonl")),5)
        self.p.area.rename(self.p.home/"offline")
        self.assertFalse(self.r.status()["live_scope_checked"])
        with self.assertRaises(ValueError):
            self.r.receive(PUB,pin,take=self.h)

    def test_frozen_manifest_cannot_authorise_materialisation(self):
        pin = send(self.p,*self.args,file=True)
        real_put = x.put
        def interrupt(path, data, **kwargs):
            if path.suffix == ".pdf":
                send(self.p,PUB,operation="revoke")
            return real_put(path,data,**kwargs)
        with patch.object(x,"put",interrupt):
            with self.assertRaisesRegex(ValueError,"revision changed"):
                self.r.receive(PUB,pin,take=self.h)
        self.assertFalse(list(self.r.local.inbox.iterdir()))
        self.r.receive(PUB,self.r.peek(PUB)[0]["pin"])
        pin = send(self.p,*self.args,file=True)
        self.r.receive(PUB,pin,take=self.h)
        with patch.object(x,"put",interrupt):
            with self.assertRaisesRegex(ValueError,"revision changed"):
                self.r.install(PUB,pin,self.h,OUT,OUT)
        self.assertFalse(list(self.r.local.root.glob("*/Materials/*.pdf")))
        self.assertEqual(len(list(self.r.local.inbox.iterdir())),1)

    def test_rollback_gap_changed_revision_and_hostile_link(self):
        pin = send(self.p,*self.args,file=True)
        original = self.p.history()[PUB]
        self.r.receive(PUB,pin)
        data = self.p.area/"files"/self.h
        before = data.rename(data.with_suffix(".store"))
        data.symlink_to(before)
        with self.assertRaisesRegex(ValueError,"unsafe path"):
            self.r.receive(PUB,pin,take=self.h)
        self.assertFalse(list(self.r.local.inbox.iterdir()))
        altered = dict(original, facts=[original["facts"][0]])
        self.p.expose({PUB:altered})
        with self.assertRaisesRegex(ValueError,"same revision"):
            self.r.receive(PUB,x.fingerprint(altered))
        self.p.expose({PUB:original})
        send(self.p,PUB,SRC,["title"])
        third = send(self.p,*self.args)
        self.assertEqual(self.r.peek()[0]["state"],"hold")
        with self.assertRaisesRegex(ValueError,"missing revisions"):
            self.r.receive(PUB,third)
        self.r.receive(PUB,third,baseline=third)
        self.p.expose({PUB:original})
        with self.assertRaisesRegex(ValueError,"rollback"):
            self.r.receive(PUB,pin)
        self.assertEqual(len(self.r.rows("received.jsonl")),2)

    def test_stale_grant_and_interrupted_publication(self):
        with patch.object(self.p,"expose",side_effect=OSError("crash")):
            with self.assertRaises(OSError):
                send(self.p,*self.args)
        with self.assertRaises(ValueError):
            self.r.peek()
        pin = send(self.p,*self.args)
        self.assertEqual(len(self.p.rows("history.jsonl")),1)
        self.p.local.items[PUB][1]["published"] = "2030-02-12"
        with self.assertRaisesRegex(ValueError,"differs from source"):
            self.p.check()
        self.assertEqual(self.r.peek()[0]["pin"],pin)
        self.assertNotEqual(send(self.p,*self.args),pin)
        self.assertEqual(self.p.check()["published"],1)

    def test_preserve_same_named_damaged_attempt(self):
        pin = send(self.p,*self.args,file=True)
        row = self.p.history()[PUB]
        old = self.r.intake(row)
        old.write_bytes(b"earlier attempt")
        first = self.r.receive(PUB,pin,take=self.h)
        self.assertEqual(old.read_bytes(),b"earlier attempt")
        self.assertEqual(x.sha(self.r.intake(row).read_bytes()),self.h)
        self.assertEqual(self.r.receive(PUB,pin,take=self.h),first)
        self.assertEqual(len(list(self.r.local.inbox.iterdir())),2)

    def test_locks_and_existing_original(self):
        self.r.local.add(OUT,EVENT,FIELDS.copy())
        with self.p.writer():
            with self.assertRaises(BlockingIOError):
                send(self.p,*self.args)
        pin = send(self.p,*self.args,file=True)
        self.assertEqual(self.r.receive(PUB,pin,take=self.h)["file"],"pending-proof-review")
        self.assertFalse(list(self.r.local.inbox.iterdir()))
        self.assertEqual(self.r.receive(PUB,pin,proof=EVENT)["file"],"pending-checkpoint")
        self.assertFalse(list(self.r.local.inbox.iterdir()))


class ResearchSide(OutputFixture):
    def setUp(self):
        super().setUp()
        external = tempfile.TemporaryDirectory()
        self.addCleanup(external.cleanup)
        self.base = Path(external.name).resolve()
        self.p = x.Exchange(Mini(self.base,"professional"), self.base)
        self.r = x.Exchange(Research(self.root), self.base, professional_root=self.p.local.root)

    def test_earlier_event_needs_new_proof_and_separately_approved_revision(self):
        rel = "outputs/论文/OUT-0001-Example/Materials/official.pdf"
        blob = document("official")
        self.put(rel,blob)
        published = ["2030-02-01","published","issue","file","[["+rel+"]] page 1"]
        accepted = ["2030-01-01","accepted","final","owner","Confirmed by the owner on 2030-03-01"]
        def card(*events):
            self.card(1,title=FIELDS["title"],identifiers=["doi:"+FIELDS["doi"]],
                      files={rel:"sha256:"+x.sha(blob)},events=list(events))
        moved = "OUT-0001/E02"
        # Receiving side.
        card(published)
        self.p.local.add(PUB,SRC,FIELDS.copy())
        (self.p.local.root/PUB/"source.pdf").write_bytes(blob)
        self.p.local.proofs[PUB,SRC].digest = x.sha(blob)
        pin = send(self.p,PUB,SRC,list(FIELDS),file=True)
        self.r.receive(PUB,pin,proof=EVENT)
        self.r.checkpoint("first",OUT,EVENT)
        self.r.receive(PUB,pin,proof=EVENT,checkpoint="first")
        self.r.check()
        card(accepted,published)
        with self.assertRaisesRegex(ValueError,"local proof changed"):
            self.r.check()
        with self.assertRaisesRegex(ValueError,"different checkpoint"):
            self.r.receive(PUB,pin,proof=moved)
        self.r.checkpoint("second",OUT,moved)
        self.assertEqual(self.r.receive(PUB,pin,proof=moved,checkpoint="second")["file"],"verified")
        self.r.check()
        # Publishing side, a separate card history.
        other = x.Exchange(Research(self.root),self.base/"other",professional_root=self.p.local.root)
        (self.base/"other").mkdir()
        card(published)
        send(other,OUT,EVENT,["title","doi"])
        shared = (other.area/"share.jsonl").read_bytes()
        card(accepted,published)
        with self.assertRaises(ValueError):
            other.check()
        preview = other.plan(OUT,moved,["title","doi"])[0]
        with self.assertRaisesRegex(ValueError,"approval"):
            other.publish("0"*64,OUT,moved,["title","doi"])
        self.assertEqual((other.area/"share.jsonl").read_bytes(),shared)
        self.assertEqual(preview["event"]["revision"],2)
        self.assertEqual({f["field"] for f in preview["event"]["facts"]},{"title","doi"})
        other.publish(preview["approval"],OUT,moved,["title","doi"])
        self.assertEqual(other.check()["published"],1)

    def test_output_publishing_build_is_local_and_restores(self):
        rel = "outputs/论文/OUT-0001-Example/Materials/official.pdf"
        blob = document("official")
        self.put(rel,blob)
        self.card(1,title=FIELDS["title"],identifiers=["volume-doi:10.9999/volume","doi:"+FIELDS["doi"]],
                  files={rel:"sha256:"+x.sha(blob)},events=[["2030-02-01","published","issue",
                  "file","[["+rel+"]] page 1"]])
        self.board()
        self.assertFalse(self.r.home.exists())
        pin = send(self.r,OUT,EVENT,["title","doi","published","contribution"],file=True)
        self.assertEqual(self.p.peek()[0]["pin"],pin)
        self.assertEqual(self.p.peek()[0]["match"],"unmapped")
        self.assertFalse(self.p.home.exists())
        shared = (self.r.area/"share.jsonl").read_text()
        for private in ["Materials","Lin","volume","official.pdf","aliases"]:
            self.assertNotIn(private,shared)
        self.r.checkpoint("preflight", OUT, EVENT)
        self.r.verify_checkpoint("preflight", restore=True)
        self.assertEqual((self.r.home/"exchange-review/preflight/vault"/rel).read_bytes(),blob)
        self.board()
        self.assertEqual((self.r.area/"share.jsonl").read_text(),shared)
        self.put(rel, document("changed"))
        with self.assertRaises(ValueError):
            self.r.plan(OUT, EVENT, ["title"])
        self.assertEqual((self.r.area/"share.jsonl").read_text(),shared)

    def test_later_card_edits_keep_a_verified_receipt(self):
        rel = "outputs/论文/OUT-0001-Example/Materials/official.pdf"
        blob = document("official")
        self.put(rel,blob)
        base = dict(title=FIELDS["title"],files={rel:"sha256:"+x.sha(blob)},stage="published")
        doi = ["doi:"+FIELDS["doi"]]
        events = [["2030-02-01","published","issue","file","[["+rel+"]] page 1"]]
        self.card(1,identifiers=doi,events=events,**base)
        self.p.local.add(PUB,SRC,FIELDS.copy(),"official")
        pin = send(self.p,PUB,SRC,list(FIELDS),file=True)
        self.r.receive(PUB,pin,proof=EVENT)
        self.r.checkpoint("first",OUT,EVENT)
        events.append(["2030-02-02","note","issue","owner","Unrelated note"])
        self.card(1,identifiers=doi,events=events,**base)
        # A new acceptance still needs the exact card. An accepted one tolerates unrelated edits.
        with self.assertRaisesRegex(ValueError,"archived proof mismatch"):
            self.r.receive(PUB,pin,proof=EVENT,checkpoint="first")
        self.r.checkpoint("second",OUT,EVENT)
        done = self.r.receive(PUB,pin,proof=EVENT,checkpoint="second")
        self.assertEqual(done["file"],"verified")
        events.append(["2030-02-03","note","issue","owner","Another note"])
        self.card(1,identifiers=doi,events=events,**base)
        self.assertEqual(self.r.check()["received"],1)
        self.assertEqual(self.r.receive(PUB,pin),done)
        self.card(1,identifiers=doi,events=events,**dict(base,title="Changed title"))
        self.assertEqual(self.r.receive(PUB,pin)["fields"]["title"],"conflict")
        with self.assertRaisesRegex(ValueError,"PUB-0001.*title"):
            self.r.check()
        self.card(1,identifiers=doi,events=events,**base)
        self.r.receive(PUB,pin)
        self.assertEqual(self.r.check()["received"],1)
        self.card(1,identifiers=["doi:10.9999/other"],events=events,**base)
        with self.assertRaisesRegex(ValueError,"field changed"):
            self.r.check()
        self.card(1,identifiers=doi,events=events,**base)
        self.put(rel,document("changed"))
        with self.assertRaises(ValueError):
            self.r.check()

    def test_award_discovery_keeps_project_and_personal_credit_separate(self):
        self.p.local.add("AWD-0007",SRC,{"title":"Example prize","awarded":"2030"},"award","award")
        pin = send(self.p,"AWD-0007",SRC,["title","awarded"],file=True)
        before = set(self.root.rglob("*"))
        self.assertEqual(self.r.peek()[0]["match"],"unmapped")
        self.assertEqual(set(self.root.rglob("*")),before)
        self.card(1,kind="award",title="Example prize",events=[["2030","awarded","announcement",
                  "owner","Group title confirmed only"]])
        self.assertEqual(self.r.peek()[0]["match"],"candidate")
        self.r.link("AWD-0007",pin,OUT,"same")
        h = self.p.local.proof("AWD-0007",SRC).digest
        got = self.r.receive("AWD-0007",pin,take=h,proof=EVENT)
        self.assertEqual(set(got["fields"].values()),{"pending"})
        self.assertEqual(got["review"],[])
        self.assertFalse((self.root/"projects").exists())
        self.r.install("AWD-0007",pin,h,OUT,OUT)
        original = next(self.root.glob("outputs/获奖/*/Materials/*.pdf"))
        rel = original.relative_to(self.root).as_posix()
        self.card(1,kind="award",title="Example prize",files={rel:"sha256:"+h},
                  events=[["2030","awarded","announcement","owner","Group title confirmed only"],
                          ["2030","awarded","certificate","file","[["+rel+"]] page 1"]])
        self.board()
        self.lint()
        cert = "OUT-0001/E02"
        self.r.checkpoint("award", OUT, cert)
        done = self.r.receive("AWD-0007",pin,proof=cert,checkpoint="award")
        self.assertEqual(done["file"],"verified")
        self.assertEqual(set(done["fields"].values()),{"verified"})
        self.assertEqual(self.r.receive("AWD-0007",pin),done)
        with self.assertRaisesRegex(ValueError,"echo"):
            self.r.plan(OUT,cert,["title"])
        self.r.check()
        self.assertFalse((self.r.area/"share.jsonl").exists())

    def test_output_external_and_restricted_sources_never_exposed(self):
        for source, proof in [("record","[[students/Example/Notes/Private]] page 1"),
                              ("file","[[students/Example/Materials/file.pdf]] page 1"),
                              ("file","[[outputs/论文/OUT-0001-Example/Materials/../secret.pdf]]")]:
            self.card(1,title="Synthetic preprint",events=[["2030","published","v1",source,proof]])
            with self.assertRaises(ValueError):
                self.r.plan(OUT, EVENT, ["title"], file=True)
        self.card(1, title="Restricted [[students/Private]]", events=[
            ["2030","published","v2","owner","Verified year"]])
        with self.assertRaises(ValueError):
            self.r.plan(OUT,EVENT,["title"])
        self.assertFalse(self.r.area.exists())

    def test_project_review_follows_only_evidenced_links(self):
        import test_project_lifecycle as setup
        setup.Lifecycle.home(self)
        setup.Lifecycle.home(self,setup.B,"RP-0002",legacy=True)
        path = self.card(42, title=FIELDS["title"], identifiers=["doi:"+FIELDS["doi"]],
                         events=[["2030-02-01","published","v1","owner","Dated confirmation"]])
        self.p.local.add(PUB,SRC,FIELDS.copy())
        send(self.p,PUB,SRC,list(FIELDS))
        self.assertEqual(self.r.peek()[0]["review"],[])
        setup.Lifecycle.connect(self,setup.A,path)
        setup.Lifecycle.connect(self,setup.B,path,legacy=True,verdict="pending")
        self.put(setup.A+"/02_项目实施/untouched.md",b"\x80")
        self.assertEqual(self.r.peek()[0]["review"],["RP-0001","RP-0002"])
        self.assertFalse(self.r.area.exists())

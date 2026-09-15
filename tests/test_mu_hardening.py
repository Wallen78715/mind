"""MU-PLATFORM-01 teflon hardening battery: nothing half-written, nothing lost under contention,
nothing oversized, nothing inside a checkout, nothing decided twice."""
import fcntl
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from captain_mind.audit import AuditLedger
from captain_mind.authority import Actor, AuthorityModel, StatementType
from captain_mind.persistence import Store

from mind_universe import adapters_readonly as ro, epistemic as ep, evidence as ev, film_mind as fm, ingest as ig
from mind_universe import knowledge as kn, ownership as own, production_mind as pm, runtime_root as rr, universe as uv

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def prov(uid="u1"):
    return ep.make_provenance("script:v1", "SCRIPT", uid, "v1", "read")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-hard-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        self.u = uv.Universe(self.root.path, "u1", self.audit)
        self.store = own.GovernedStore(self.root.path, "MIND", "u1", self.audit)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def spawn(self, body, n):
        """n processes that wait for a go-file then run `body` (a code string using ROOT)."""
        go = os.path.join(self.tmp, "go")
        prog = ("import os, sys, time\nsys.path.insert(0, %r)\nROOT = %r\nwhile not os.path.exists(%r): time.sleep(0.005)\n" % (REPO, self.root.path, go)) + body
        procs = [subprocess.Popen([sys.executable, "-c", prog.replace("IDX", str(i))], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for i in range(n)]
        time.sleep(0.5)
        open(go, "w").close()
        return [p.communicate(timeout=90) for p in procs]


class AtomicWriteTests(_Base):
    def test_crash_before_rename_leaves_old_document_intact_and_no_shadow_store(self):
        self.store.write_json("doc.json", {"v": 1})
        real_replace = os.replace

        def boom(src, dst):
            raise OSError("simulated crash between temp write and rename")
        os.replace = boom
        try:
            with self.assertRaises(OSError):
                self.store.write_json("doc.json", {"v": 2})
        finally:
            os.replace = real_replace
        self.assertEqual(self.store.read_json("doc.json"), {"v": 1})            # old document intact
        self.assertEqual(self.store.list_names(), ["doc.json"])                 # .tmp and dotfiles never listed as stores
        self.store.write_json("doc.json", {"v": 3})
        self.assertEqual(self.store.read_json("doc.json"), {"v": 3})

    def test_lock_and_tmp_artifacts_are_not_stores(self):
        self.store.mutate("a.json", lambda d: d.update(x=1))
        names = os.listdir(self.store.base)
        self.assertIn(".mutate.lock", names)
        self.assertEqual(self.store.list_names(), ["a.json"])


class ConcurrencyTests(_Base):
    def test_concurrent_evidence_registrations_lose_nothing(self):
        n = 6
        outs = self.spawn("from captain_mind.audit import AuditLedger\nfrom mind_universe import universe as uv, evidence as ev\n"
                          "a = AuditLedger(os.path.join(ROOT, '_audit', 'racer-IDX.jsonl'))\nu = uv.Universe(ROOT, 'u1', a)\n"
                          "ev.EvidenceRegistry(ROOT, u, a).register_source('src-IDX:', 'NOTES', '1', 'racer-IDX', family_prefix=True)\nprint('OK')\n", n)
        self.assertEqual([o[0].strip() for o in outs], ["OK"] * n, outs)
        reg = ev.EvidenceRegistry(self.root.path, self.u, self.audit).sources()["sources"]
        self.assertEqual(sorted(s["source_id"] for s in reg), sorted("src-%d:" % i for i in range(n)))   # no lost update

    def test_namespace_lock_blocks_deterministically(self):
        prog = ("import sys\nsys.path.insert(0, %r)\nfrom captain_mind.audit import AuditLedger\nfrom mind_universe import ownership as own\n"
                "s = own.GovernedStore(%r, 'MIND', 'u1', AuditLedger(%r))\ns.mutate('x.json', lambda d: d.update(child=True))\nprint('DONE')\n"
                % (REPO, self.root.path, os.path.join(self.tmp, "child-audit.jsonl")))
        with open(os.path.join(self.store.base, ".mutate.lock"), "a+") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            child = subprocess.Popen([sys.executable, "-c", prog], stdout=subprocess.PIPE, text=True)
            time.sleep(1.0)
            self.assertIsNone(child.poll(), "child completed while the namespace lock was held")
            fcntl.flock(fh, fcntl.LOCK_UN)
        self.assertEqual(child.communicate(timeout=30)[0].strip(), "DONE")

    def test_concurrent_scene_registration_same_screen_order_exactly_one_wins(self):
        n = 5
        outs = self.spawn("from captain_mind.audit import AuditLedger\nfrom mind_universe import universe as uv, knowledge as kn, film_mind as fm, epistemic as ep\n"
                          "a = AuditLedger(os.path.join(ROOT, '_audit', 'racer-IDX.jsonl'))\nu = uv.Universe(ROOT, 'u1', a); k = kn.KnowledgeEngine(ROOT, u, a); f = fm.FilmMind(ROOT, u, k, a)\n"
                          "p = ep.make_provenance('script:v1', 'SCRIPT', 'u1', 'v1', 'read')\n"
                          "try:\n    f.register_scene('S-IDX', 1, None, p); print('WON')\nexcept fm.FilmMindError as e:\n    print('LOST')\n", n)
        results = [o[0].strip() for o in outs]
        self.assertEqual(results.count("WON"), 1, outs)
        f = fm.FilmMind(self.root.path, self.u, kn.KnowledgeEngine(self.root.path, self.u, self.audit), self.audit)
        self.assertEqual(len(f._load("scenes")), 1)


class BoundsAndRootTests(_Base):
    def test_oversized_and_non_str_screenplays_refused_not_truncated(self):
        k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        f = fm.FilmMind(self.root.path, self.u, k, self.audit)
        from mind_universe import character_mind as cm
        c = cm.CharacterMind(self.root.path, self.u, k, f, self.audit)
        ing = ig.FountainIngestor(self.u, f, c, self.audit)
        big = "INT. ROOM - DAY\n\n" + ("A" * (ing.MAX_SOURCE_BYTES + 1))
        with self.assertRaises(ig.IngestError):
            ing.ingest(big, name="huge.fountain")
        with self.assertRaises(ig.IngestError):
            ing.ingest(b"INT. ROOM - DAY\n", name="bytes.fountain")
        self.assertEqual(f._load("scenes"), {})                                            # nothing partially ingested
        self.assertTrue(any(e["event"] == "INGEST_REFUSED" and "oversized" in e["reason"] for e in self.audit.entries()))

    def test_runtime_root_inside_a_git_checkout_refused(self):
        fake_repo = os.path.join(self.tmp, "somerepo")
        os.makedirs(os.path.join(fake_repo, ".git"))
        with self.assertRaises(rr.RuntimeRootError):
            rr.IsolatedRuntimeRoot(os.path.join(fake_repo, "runtime"))
        with self.assertRaises(rr.RuntimeRootError):
            rr.IsolatedRuntimeRoot(os.path.join(fake_repo, "deep", "er", "runtime"))
        rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "outside", "runtime"))                 # outside any checkout: fine


class DecisionTests(_Base):
    def test_decision_cannot_be_decided_twice(self):
        cap = os.path.join(self.root.path, "captain")
        authority = AuthorityModel(Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl")))
        reader = ro.AuthorityReadAdapter(authority, "u1")
        from mind_universe import causality as cz, character_mind as cm, staging_mind as sm, camera_mind as cam, editorial_mind as em
        k = kn.KnowledgeEngine(self.root.path, self.u, self.audit); f = fm.FilmMind(self.root.path, self.u, k, self.audit)
        c = cm.CharacterMind(self.root.path, self.u, k, f, self.audit); z = cz.WorldCausality(self.root.path, self.u, self.audit, knowledge=k)
        s = sm.StagingMind(self.root.path, self.u, k, f, c, z, self.audit); m = cam.CameraMind(self.root.path, self.u, f, c, s, self.audit)
        e = em.EditorialMind(self.root.path, self.u, f, m, self.audit)
        p = pm.ProductionMind(self.root.path, self.u, k, z, f, c, s, m, e, self.audit)
        d = p.decision("lock location", provenance=prov())
        sid = authority.record(Actor.EBRAHIM, StatementType.EBRAHIM_APPROVAL, "d", "ok")["id"]
        p.decide(d["decision_id"], sid, reader)
        sid2 = authority.record(Actor.EBRAHIM, StatementType.EBRAHIM_APPROVAL, "d", "again")["id"]
        with self.assertRaises(pm.ProductionMindError):
            p.decide(d["decision_id"], sid2, reader)
        self.assertEqual(p._load("decisions")[d["decision_id"]]["decided_by"], sid)              # first decision stands
        self.assertTrue(any(x["event"] == "DECISION_ALREADY_DECIDED" for x in self.audit.entries()))


if __name__ == "__main__":
    unittest.main()

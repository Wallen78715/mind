"""MIND-DEV-001 regression battery (EXP-MIND-005).

Baseline defect (EXP-MIND-004, commit f46f71a): public Universe mutators did an
unserialised read-modify-write and every writer shared one temp file, so
concurrent writers lost success-reported records and corrupted documents.
Each test asserts on DATA (records present, documents valid) — a crash alone
is never counted as detection.
"""
import json
import multiprocessing as mp
import os
import shutil
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from captain_mind.audit import AuditLedger                      # noqa: E402
from captain_mind.authority import AuthorityModel                # noqa: E402
from captain_mind.persistence import Store                       # noqa: E402
from mind_universe import adapters_readonly as ro, epistemic as ep, ownership as own  # noqa: E402
from mind_universe import runtime_root as rr, universe as uv     # noqa: E402

P, K = 4, 12


def _prov():
    return ep.make_provenance("script:v1", "SCRIPT", "u1", "v1", "read")


def _build(tmp):
    root = rr.IsolatedRuntimeRoot(os.path.join(tmp, "runtime"))
    audit = AuditLedger(os.path.join(root.subdir("_audit"), "audit.jsonl"))
    cap = os.path.join(root.path, "captain")
    authority = AuthorityModel(Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl")))
    return uv.Universe(root.path, "u1", audit, authority_reader=ro.AuthorityReadAdapter(authority, "u1"),
                       project_id="dev-001")


def _worker(tmp, barrier, q, wid, op, ctxd):
    done, errs = [], []
    try:
        u = _build(tmp)
        barrier.wait(timeout=30)
        for i in range(K):
            tag = "w%d-%03d" % (wid, i)
            try:
                if op == "create_entity":
                    done.append(u.create_entity("CHARACTER", tag, _prov())["entity_id"])
                elif op == "relate":
                    done.append(u.relate(ctxd["a"], ctxd["b"], ctxd["rel"], _prov())["relation_id"])
                elif op == "record_event":
                    done.append(u.record_event(tag, i, _prov(), participants=[ctxd["a"]])["event_id"])
                elif op == "assert_fact":
                    done.append(u.assert_fact(ctxd["a"], "p", tag, _prov())["item_id"])
                elif op == "add_alias":
                    u.add_alias(ctxd["a"], tag); done.append(tag)
                elif op == "rename_entity":
                    u.rename_entity(ctxd["a"], tag, "race"); done.append(tag)
                elif op == "create_branch":
                    done.append(u.create_branch("ALTERNATE", tag)["branch_id"])
                elif op == "canon_vs_assert":
                    if wid == 0:
                        fid = ctxd["facts"][i]
                        u.transition_fact(fid, "FACT", "c", evidence_id="script:v2"); done.append(("T", fid))
                    else:
                        done.append(("A", u.assert_fact(ctxd["a"], "q", tag, _prov())["item_id"]))
            except Exception as ex:                      # recorded, asserted on by the parent
                errs.append("%s: %s" % (type(ex).__name__, str(ex)[:80]))
    except Exception as ex:
        errs.append("SETUP %s: %s" % (type(ex).__name__, str(ex)[:80]))
    q.put((done, errs))


def _store_writer(base_args, barrier, q, wid):
    errs = []
    try:
        store = own.GovernedStore(*base_args[:3], AuditLedger(base_args[3]))
        barrier.wait(timeout=30)
        for i in range(40):
            try:
                store.write_json("doc.json", {"writer": wid, "i": i, "pad": "x" * 4000})
            except Exception as ex:
                errs.append(type(ex).__name__)
    except Exception as ex:
        errs.append("SETUP " + type(ex).__name__)
    q.put(errs)


class _Race(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mind-dev-001-")
        self.u = _build(self.tmp)
        self.a = self.u.create_entity("CHARACTER", "A", _prov())["entity_id"]
        self.b = self.u.create_entity("CHARACTER", "B", _prov())["entity_id"]
        self.ctxd = {"a": self.a, "b": self.b, "rel": sorted(uv.RELATION_KINDS)[0]}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def race(self, op):
        ctx = mp.get_context("fork")
        barrier, q = ctx.Barrier(P), ctx.Queue()
        procs = [ctx.Process(target=_worker, args=(self.tmp, barrier, q, w, op, self.ctxd)) for w in range(P)]
        for p in procs:
            p.start()
        res = [q.get(timeout=120) for _ in procs]
        for p in procs:
            p.join(timeout=30)
        done = [d for ds, _ in res for d in ds]
        errs = [e for _, es in res for e in es]
        return done, errs

    def doc(self, key):
        with open(self.u.store._target(self.u.FILES[key]), encoding="utf-8") as f:
            return json.load(f)                          # invalid JSON fails the test here

    def assert_all_present(self, op, key):
        done, errs = self.race(op)
        doc = self.doc(key)
        missing = [d for d in done if d not in doc]
        self.assertEqual(missing, [], "%d success-reported %s records lost" % (len(missing), op))
        self.assertEqual(len(done), P * K, "writers failed: %r" % errs[:3])
        self.assertEqual(errs, [])
        leftovers = [n for n in os.listdir(self.u.store.base) if n.endswith(".tmp")]
        self.assertEqual(leftovers, [], "temp files left behind")


class ConcurrentMutatorTests(_Race):
    def test_concurrent_create_entity_loses_nothing(self):
        self.assert_all_present("create_entity", "entities")

    def test_concurrent_relate_loses_nothing(self):
        self.assert_all_present("relate", "relations")

    def test_concurrent_record_event_loses_nothing(self):
        self.assert_all_present("record_event", "events")

    def test_concurrent_assert_fact_loses_nothing(self):
        self.assert_all_present("assert_fact", "facts")

    def test_concurrent_create_branch_loses_nothing(self):
        self.assert_all_present("create_branch", "branches")

    def test_concurrent_add_alias_loses_nothing(self):
        done, errs = self.race("add_alias")
        aliases = set(self.doc("entities")[self.a]["aliases"])
        self.assertEqual(sorted(set(done) - aliases), [])
        self.assertEqual((len(done), errs), (P * K, []))

    def test_concurrent_rename_keeps_every_name_in_history(self):
        done, errs = self.race("rename_entity")
        hist = set(self.doc("entities")[self.a]["names_history"])
        self.assertEqual(sorted(set(done) - hist), [])
        self.assertEqual((len(done), errs), (P * K, []))

    def test_canon_transition_and_plain_mutator_do_not_lose_each_other(self):
        self.ctxd["facts"] = [self.u.assert_fact(self.a, "p", "v%d" % i, _prov())["item_id"] for i in range(K)]
        done, errs = self.race("canon_vs_assert")
        facts = self.doc("facts")
        lost_asserts = [d for kind, d in done if kind == "A" and d not in facts]
        lost_transitions = [d for kind, d in done if kind == "T" and facts[d]["truth"] != "FACT"]
        self.assertEqual((lost_asserts, lost_transitions), ([], []))
        self.assertEqual((len(done), errs), (P * K, []))

    def test_taking_the_lock_adds_no_file_to_the_store(self):
        before = sorted(os.listdir(self.u.store.base))
        self.u.add_alias(self.a, "Z")
        self.assertEqual(sorted(os.listdir(self.u.store.base)), before)


class StoreTempFileTests(unittest.TestCase):
    def test_unlocked_concurrent_write_json_never_fails_or_corrupts(self):
        """write_json is documented as atomic: even WITHOUT a lock, concurrent
        writers of one document must each succeed and leave one whole document."""
        tmp = tempfile.mkdtemp(prefix="mind-dev-001-s-")
        try:
            root = rr.IsolatedRuntimeRoot(os.path.join(tmp, "runtime"))
            ledger = os.path.join(root.subdir("_audit"), "audit.jsonl")
            args = (root.path, "UNIVERSE", "u1", ledger)
            store = own.GovernedStore(*args[:3], AuditLedger(ledger))
            ctx = mp.get_context("fork")
            barrier, q = ctx.Barrier(P), ctx.Queue()
            procs = [ctx.Process(target=_store_writer, args=(args, barrier, q, w)) for w in range(P)]
            for p in procs:
                p.start()
            errs = [e for _ in procs for e in q.get(timeout=120)]
            for p in procs:
                p.join(timeout=30)
            doc = store.read_json("doc.json")
            self.assertEqual(sorted(doc), ["i", "pad", "writer"])
            self.assertEqual(errs, [])
            self.assertEqual([n for n in os.listdir(store.base) if n.endswith(".tmp")], [])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()

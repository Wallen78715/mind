"""U1 — Universe Foundation battery. Every epistemic absolute is tested as a
forbidden state; every promotion path proves source, transition, authority,
evidence and durable result (§143)."""
import itertools
import json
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

from mind_universe import adapters_readonly as ro
from mind_universe import epistemic as ep
from mind_universe import ownership as own
from mind_universe import runtime_root as rr
from mind_universe import universe as uv

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def prov(uid="u1", src="script:v1", fam=None, derivation="read"):
    return ep.make_provenance(src, "SCRIPT", uid, "v1", derivation, source_family=fam)


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-u1-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        cap = os.path.join(self.root.path, "captain")
        self.cap_store = Store(cap)
        self.cap_audit = AuditLedger(os.path.join(cap, "audit.jsonl"))
        self.authority = AuthorityModel(self.cap_store, self.cap_audit)
        self.reader = ro.AuthorityReadAdapter(self.authority, "u1")
        self.u = uv.Universe(self.root.path, "u1", self.audit, authority_reader=self.reader, project_id="film-01")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def founder(self, subject="canon", detail="approve"):
        return self.authority.record(Actor.EBRAHIM, StatementType.EBRAHIM_APPROVAL, subject, detail)["id"]

    def captain_statement(self):
        return self.authority.record(Actor.CAPTAIN, StatementType.CAPTAIN_RECOMMENDATION, "canon", "rec")["id"]

    def refusals(self, event):
        return [e for e in self.audit.entries() if e["event"] == event]


# ------------------------------------------------------------- epistemic

class EpistemicContractTests(_Base):
    def test_nine_classes_exact(self):
        self.assertEqual(set(ep.ALL_CLASSES), {"FACT", "CANON", "OBSERVATION", "INFERENCE", "CREATIVE_JUDGMENT",
                                               "HYPOTHESIS", "PROPOSAL", "UNKNOWN", "CONFLICTED"})
        with self.assertRaises(ValueError):
            ep.Truth("VERIFIED")

    def test_every_forbidden_promotion_refused_and_audited(self):
        eng = ep.TransitionEngine(self.audit, self.reader)
        fid = self.founder()
        for frm, to in ep.FORBIDDEN_EXAMPLES:
            item = ep.EpistemicItem("i", {"x": 1}, frm, prov()) if frm not in ("FACT", "CANON") else None
            if item is None:
                continue
            with self.assertRaises(ep.ForbiddenTransition, msg="%s->%s" % (frm, to)):
                eng.transition(item, to, "try", evidence_id="ev1", founder_statement_id=fid, adjudication_id=fid)
            self.assertEqual(item.truth, frm)
        self.assertGreaterEqual(len(self.refusals("EPISTEMIC_TRANSITION_REFUSED")), len(ep.FORBIDDEN_EXAMPLES) - 2)

    def test_pairwise_table_is_explicit_no_hidden_path(self):
        eng = ep.TransitionEngine(self.audit, self.reader)
        fid = self.founder()
        for frm, to in itertools.product(ep.ALL_CLASSES, ep.ALL_CLASSES):
            if frm == to:
                continue
            allowed = (frm, to) in ep.TRANSITIONS
            if frm in ("FACT", "CANON"):
                d = ep.EpistemicItem("i", {"x": 1}, "OBSERVATION", prov()).to_dict()
                d["truth"] = frm; d["provenance"]["authority_level"] = "FOUNDER"
                item = ep.EpistemicItem.from_dict(d)
            else:
                item = ep.EpistemicItem("i", {"x": 1}, frm, prov())
            try:
                eng.transition(item, to, "probe", evidence_id="ev-independent", founder_statement_id=fid,
                               adjudication_id=fid)
                reached = True
            except ep.ForbiddenTransition:
                reached = False
            self.assertEqual(reached, allowed, "%s->%s reachable=%s allowed=%s" % (frm, to, reached, allowed))
            if reached:
                self.assertEqual(item.truth, to)
                self.assertEqual(item.history[-1]["from"], frm)
                self.assertEqual(item.history[-1]["required"], ep.TRANSITIONS[(frm, to)].value)

    def test_inference_to_fact_impossible_even_with_founder_and_evidence(self):
        eng = ep.TransitionEngine(self.audit, self.reader)
        item = ep.EpistemicItem("i", {"x": 1}, "INFERENCE", prov(), conf=ep.confidence("ESTIMATED", 0.95))
        with self.assertRaises(ep.ForbiddenTransition):
            eng.transition(item, "FACT", "very confident", evidence_id="e", founder_statement_id=self.founder())
        self.assertEqual(item.truth, "INFERENCE")

    def test_confidence_cannot_promote_and_cannot_fake_certainty(self):
        for bad in (0, 0.951, 1.0, 2, -0.1, True, None, "0.9"):
            with self.assertRaises(ep.EpistemicError):
                ep.confidence("ESTIMATED", bad)
        self.assertEqual(ep.confidence("ESTIMATED", 0.949)["value"], 0.95)
        item = ep.EpistemicItem("i", {"x": 1}, "HYPOTHESIS", prov(), conf=ep.confidence("ESTIMATED", 0.95))
        self.assertEqual(item.truth, "HYPOTHESIS")
        self.assertFalse(ep.is_known(item.truth))

    def test_fact_and_canon_cannot_be_created_directly(self):
        for t in ("FACT", "CANON"):
            with self.assertRaises(ep.AuthorityRequired):
                ep.EpistemicItem("i", {"x": 1}, t, prov())

    def test_observation_to_fact_needs_independent_evidence(self):
        eng = ep.TransitionEngine(self.audit, self.reader)
        item = ep.EpistemicItem("i", {"x": 1}, "OBSERVATION", prov(fam="famA"))
        with self.assertRaises(ep.AuthorityRequired):
            eng.transition(item, "FACT", "no evidence")
        with self.assertRaises(ep.AuthorityRequired):
            eng.transition(item, "FACT", "self-support", evidence_id="i")
        rec = eng.transition(item, "FACT", "corroborated", evidence_id="other-source")
        self.assertEqual(item.truth, "FACT")
        self.assertEqual(rec["required"], "EVIDENCE")
        self.assertEqual(item.provenance["authority_level"], "EVIDENCE")
        self.assertIn("other-source", item.evidence_ids)

    def test_canon_requires_real_founder_statement_not_captain(self):
        eng = ep.TransitionEngine(self.audit, self.reader)
        item = ep.EpistemicItem("i", {"x": 1}, "PROPOSAL", prov())
        with self.assertRaises(ep.AuthorityRequired):
            eng.transition(item, "CANON", "no statement")
        with self.assertRaises(ep.AuthorityRequired):
            eng.transition(item, "CANON", "forged id", founder_statement_id="not-a-real-id")
        with self.assertRaises(ep.AuthorityRequired):
            eng.transition(item, "CANON", "captain", founder_statement_id=self.captain_statement())
        self.assertEqual(item.truth, "PROPOSAL")
        eng.transition(item, "CANON", "founder", founder_statement_id=self.founder())
        self.assertEqual(item.truth, "CANON")

    def test_proposal_to_canon_needs_founder_and_proposal_never_becomes_fact(self):
        eng = ep.TransitionEngine(self.audit, self.reader)
        item = ep.EpistemicItem("i", {"x": 1}, "PROPOSAL", prov())
        with self.assertRaises(ep.ForbiddenTransition):
            eng.transition(item, "FACT", "a proposal is not a fact", evidence_id="e", founder_statement_id=self.founder())
        with self.assertRaises(ep.AuthorityRequired):
            eng.transition(item, "CANON", "no founder")
        self.assertEqual(item.truth, "PROPOSAL")
        eng.transition(item, "CANON", "founder", founder_statement_id=self.founder())
        self.assertEqual(item.truth, "CANON")

    def test_conflicted_resolves_only_by_adjudication_never_to_canon(self):
        eng = ep.TransitionEngine(self.audit, self.reader)
        item = ep.EpistemicItem("i", {"x": 1}, "OBSERVATION", prov())
        eng.transition(item, "CONFLICTED", "contradiction", evidence_id="counter")
        self.assertEqual(item.truth, "CONFLICTED")
        with self.assertRaises(ep.AuthorityRequired):
            eng.transition(item, "OBSERVATION", "just resolve it")
        with self.assertRaises(ep.ForbiddenTransition):
            eng.transition(item, "CANON", "resolve to canon", adjudication_id=self.founder(), founder_statement_id=self.founder())
        eng.transition(item, "OBSERVATION", "adjudicated", adjudication_id=self.founder())
        self.assertEqual(item.truth, "OBSERVATION")

    def test_unknown_stays_unknown_without_evidence(self):
        eng = ep.TransitionEngine(self.audit, self.reader)
        item = ep.EpistemicItem("i", {"x": None}, "UNKNOWN", prov())
        for to in ("FACT", "CANON"):
            with self.assertRaises(ep.ForbiddenTransition):
                eng.transition(item, to, "promote", evidence_id="e", founder_statement_id=self.founder())
        with self.assertRaises(ep.AuthorityRequired):
            eng.transition(item, "OBSERVATION", "no evidence")
        self.assertEqual(item.truth, "UNKNOWN")

    def test_repeated_claims_one_source_family(self):
        items = [ep.EpistemicItem("i%d" % i, {"x": i}, "INFERENCE", prov(fam="scene12")) for i in range(5)]
        fams = ep.evidence_families(items)
        self.assertEqual((fams["independent_count"], fams["item_count"]), (1, 5))

    def test_provenance_required_fields(self):
        for kw in ({"source_id": ""}, {"source_type": ""}, {"source_version": ""}, {"derivation": ""}):
            args = dict(source_id="s", source_type="SCRIPT", universe_id="u1", source_version="v1", derivation="d")
            args.update(kw)
            with self.assertRaises(ep.ProvenanceRequired):
                ep.make_provenance(**args)
        p = ep.make_provenance("s", "SCRIPT", "u1", "v1", "d")
        self.assertTrue(p["write_back_forbidden"])
        self.assertEqual(p["invalidation"], "source_version_change")

    def test_transition_record_proves_promotion(self):
        eng = ep.TransitionEngine(self.audit, self.reader)
        item = ep.EpistemicItem("i", {"x": 1}, "OBSERVATION", prov())
        rec = eng.transition(item, "FACT", "corroborated", evidence_id="ev")
        for k in ("from", "to", "required", "evidence_id", "before_hash", "after_hash", "prev_version"):
            self.assertIn(k, rec)
        self.assertNotEqual(rec["before_hash"], rec["after_hash"])
        self.assertEqual(item.version, 2)
        ev = [e for e in self.audit.entries() if e["event"] == "EPISTEMIC_TRANSITION"]
        self.assertEqual(ev[-1]["to"], "FACT")


# --------------------------------------------------------------- universe

class UniverseIdentityTests(_Base):
    def test_identity_survives_rename_alias_title_translation(self):
        e = self.u.create_entity("CHARACTER", "Alex Mercer", prov(), aliases=("Lex",))
        eid = e["entity_id"]
        self.u.rename_entity(eid, "Alexander Mercer", "reveal of full name")
        self.u.add_alias(eid, "Captain Mercer", kind="TITLE")
        self.u.add_alias(eid, "Алекс", kind="TRANSLATION")
        e2 = self.u.entity(eid)
        self.assertEqual(e2["entity_id"], eid)
        self.assertEqual(e2["display_name"], "Alexander Mercer")
        for name in ("Alex Mercer", "Lex", "Captain Mercer", "Алекс", "Alexander Mercer"):
            self.assertEqual(self.u.resolve_name(name)["candidates"], [eid], name)
        self.assertNotEqual(eid, "Alex Mercer")

    def test_alias_collision_is_ambiguous_never_silently_picked(self):
        a = self.u.create_entity("CHARACTER", "Sam", prov())["entity_id"]
        b = self.u.create_entity("CHARACTER", "Samantha", prov(), aliases=("Sam",))["entity_id"]
        r = self.u.resolve_name("Sam")
        self.assertEqual(r["resolution"], "AMBIGUOUS")
        self.assertEqual(r["candidates"], sorted([a, b]))
        self.assertEqual(self.u.resolve_name("Nobody")["resolution"], "NONE")

    def test_unknown_kinds_refused(self):
        with self.assertRaises(uv.UniverseError):
            self.u.create_entity("THING", "x", prov())
        a = self.u.create_entity("LOCATION", "Harbour", prov())["entity_id"]
        b = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        with self.assertRaises(uv.UniverseError):
            self.u.relate(a, b, "RELATED_TO_SOMEHOW", prov())
        with self.assertRaises(uv.UnknownEntity):
            self.u.relate(a, "ent_000000000000", "CONTAINS", prov())

    def test_relations_and_facts_never_created_as_fact_or_canon(self):
        a = self.u.create_entity("LOCATION", "Harbour", prov())["entity_id"]
        b = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        for t in ("FACT", "CANON"):
            with self.assertRaises(ep.AuthorityRequired):
                self.u.relate(b, a, "LOCATED_IN", prov(), truth=t)
            with self.assertRaises(ep.AuthorityRequired):
                self.u.assert_fact(b, "condition", "intact", prov(), truth=t)
        r = self.u.relate(b, a, "LOCATED_IN", prov())
        self.assertEqual(r["truth"], "OBSERVATION")
        self.assertEqual(self.u.relations_of(a, "LOCATED_IN")[0]["src"], b)


class UniverseTemporalTests(_Base):
    def setUp(self):
        super().setUp()
        self.key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]

    def test_temporal_law_and_unknown_time(self):
        with self.assertRaises(uv.TemporalError):
            self.u.assert_fact(self.key, "condition", "intact", prov(), valid_from=10, valid_to=5)
        with self.assertRaises(uv.TemporalError):
            self.u.assert_fact(self.key, "condition", "intact", prov(), valid_from=10, known_from=5)
        with self.assertRaises(uv.TemporalError):
            self.u.assert_fact(self.key, "condition", "intact", prov(), valid_from="soon")
        f = self.u.assert_fact(self.key, "condition", "intact", prov())
        self.assertIsNone(f["valid_from"]); self.assertIsNone(f["event_time"])

    def test_historical_truth_is_not_current_truth(self):
        f1 = self.u.assert_fact(self.key, "condition", "intact", prov(), valid_from=0)
        old, new = self.u.supersede_fact(f1["item_id"], "broken", prov(src="script:v2"), "key breaks", at=50)
        self.assertEqual(old["valid_to"], 50); self.assertEqual(old["superseded_by"], new["item_id"])
        self.assertEqual(new["valid_from"], 50)
        at10 = [x["value"] for x in self.u.world_state(10)["facts"] if x["predicate"] == "condition"]
        at60 = [x["value"] for x in self.u.world_state(60)["facts"] if x["predicate"] == "condition"]
        self.assertEqual((at10, at60), (["intact"], ["broken"]))
        self.assertEqual(self.u.world_state(60)["truth"], "DERIVED_VIEW")
        with self.assertRaises(uv.UniverseError):
            self.u.supersede_fact(f1["item_id"], "again", prov(), "double")

    def test_world_state_excludes_unknown_and_conflicted_but_lists_them(self):
        f = self.u.assert_fact(self.key, "owner", None, prov(), truth="UNKNOWN")
        g = self.u.assert_fact(self.key, "colour", "red", prov())
        self.u.transition_fact(g["item_id"], "CONFLICTED", "another source says blue", evidence_id="script:v3")
        ws = self.u.world_state(100)
        self.assertEqual(ws["facts"], [])
        self.assertEqual(ws["unknown"], [f["item_id"]]); self.assertEqual(ws["conflicted"], [g["item_id"]])


class UniverseCanonTests(_Base):
    def setUp(self):
        super().setUp()
        self.key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        self.f = self.u.assert_fact(self.key, "condition", "intact", prov(), valid_from=0)

    def test_unauthorized_canon_mutation_refused(self):
        fid = self.f["item_id"]
        self.u.transition_fact(fid, "FACT", "corroborated", evidence_id="script:v2")
        for kw in ({}, {"founder_statement_id": "forged"}, {"founder_statement_id": self.captain_statement()}):
            with self.assertRaises(ep.AuthorityRequired):
                self.u.transition_fact(fid, "CANON", "make canon", **kw)
        self.assertEqual(self.u.fact(fid)["truth"], "FACT")
        self.assertEqual(self.u.summary()["canon_version"], 0)
        self.assertGreaterEqual(len(self.refusals("CANON_MUTATION_REFUSED")), 3)

    def test_canon_version_records_previous_new_authority_reason_deps(self):
        fid = self.f["item_id"]
        loc = self.u.create_entity("LOCATION", "Harbour", prov())["entity_id"]
        rel = self.u.relate(self.key, loc, "LOCATED_IN", prov())
        self.u.transition_fact(fid, "FACT", "corroborated", evidence_id="script:v2")
        sid = self.founder()
        self.u.transition_fact(fid, "CANON", "founder approved", founder_statement_id=sid, expected_version=0)
        cvs = list(self.u._load("canon_versions").values())
        self.assertEqual(len(cvs), 1)
        cv = cvs[0]
        self.assertEqual((cv["previous"], cv["new"], cv["authority"], cv["reason"]), ("FACT", "CANON", sid, "founder approved"))
        self.assertEqual(cv["affected_dependencies"], [rel["relation_id"]])
        self.assertEqual((cv["from_version"], cv["to_version"]), (0, 1))
        self.assertEqual(self.u.summary()["canon_version"], 1)

    def test_cas_prevents_lost_update(self):
        fid = self.f["item_id"]
        self.u.transition_fact(fid, "FACT", "corroborated", evidence_id="script:v2")
        self.u.transition_fact(fid, "CANON", "ok", founder_statement_id=self.founder(), expected_version=0)
        with self.assertRaises(uv.VersionConflict):
            self.u.supersede_fact(fid, "broken", prov(), "stale writer", founder_statement_id=self.founder(), expected_version=0)
        self.assertEqual(self.u.fact(fid)["superseded_at"], None)
        self.assertEqual(len(self.refusals("CANON_VERSION_CONFLICT")), 1)
        self.u.supersede_fact(fid, "broken", prov(), "fresh writer", founder_statement_id=self.founder(), expected_version=1)
        self.assertEqual(self.u.summary()["canon_version"], 2)

    def test_superseding_canon_without_founder_refused(self):
        fid = self.f["item_id"]
        self.u.transition_fact(fid, "FACT", "c", evidence_id="script:v2")
        self.u.transition_fact(fid, "CANON", "ok", founder_statement_id=self.founder())
        with self.assertRaises(ep.AuthorityRequired):
            self.u.supersede_fact(fid, "broken", prov(), "sneaky")
        self.assertEqual(self.u.fact(fid)["truth"], "CANON")

    def test_concurrent_canon_transitions_exactly_one_wins(self):
        """Concurrency probe: N processes attempt the same CAS transition."""
        fid = self.f["item_id"]
        self.u.transition_fact(fid, "FACT", "c", evidence_id="script:v2")
        sid = self.founder()
        go = os.path.join(self.tmp, "go")
        prog = (
            "import os, sys, time\n"
            "sys.path.insert(0, %r)\n"
            "from captain_mind.audit import AuditLedger\n"
            "from captain_mind.authority import AuthorityModel\n"
            "from captain_mind.persistence import Store\n"
            "from mind_universe import universe as uv, adapters_readonly as ro\n"
            "while not os.path.exists(%r): time.sleep(0.005)\n"
            "audit = AuditLedger(%r)\n"
            "auth = AuthorityModel(Store(%r), AuditLedger(%r))\n"
            "u = uv.Universe(%r, 'u1', audit, authority_reader=ro.AuthorityReadAdapter(auth, 'u1'))\n"
            "try:\n"
            "    u.transition_fact(%r, 'CANON', 'race', founder_statement_id=%r, expected_version=0); print('WON')\n"
            "except Exception as e:\n"
            "    print('LOST', type(e).__name__)\n"
        ) % (REPO, go, os.path.join(self.tmp, "racer-audit-%d.jsonl"), self.cap_store.root, self.cap_audit.path,
             self.root.path, fid, sid)
        procs = []
        for i in range(5):
            p = prog.replace("racer-audit-%d", "racer-audit-" + str(i))
            procs.append(subprocess.Popen([sys.executable, "-c", p], stdout=subprocess.PIPE, text=True))
        time.sleep(0.4)
        open(go, "w").close()
        outs = [p.communicate(timeout=60)[0].strip() for p in procs]
        self.assertEqual(sum(o == "WON" for o in outs), 1, outs)
        self.assertEqual(self.u.summary()["canon_version"], 1)
        self.assertEqual(self.u.fact(fid)["truth"], "CANON")


class CanonLockTests(_Base):
    def test_canon_lock_blocks_concurrent_transition_deterministically(self):
        """Hold the universe canon lock in the parent; a child's canon transition
        must block until release (proof the lock exists, independent of timing)."""
        import fcntl
        key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        f = self.u.assert_fact(key, "condition", "intact", prov(), valid_from=0)
        self.u.transition_fact(f["item_id"], "FACT", "c", evidence_id="script:v2")
        sid = self.founder()
        prog = (
            "import sys\nsys.path.insert(0, %r)\n"
            "from captain_mind.audit import AuditLedger\nfrom captain_mind.authority import AuthorityModel\n"
            "from captain_mind.persistence import Store\nfrom mind_universe import universe as uv, adapters_readonly as ro\n"
            "auth = AuthorityModel(Store(%r), AuditLedger(%r))\n"
            "u = uv.Universe(%r, 'u1', AuditLedger(%r), authority_reader=ro.AuthorityReadAdapter(auth, 'u1'))\n"
            "u.transition_fact(%r, 'CANON', 'child', founder_statement_id=%r, expected_version=0); print('DONE')\n"
        ) % (REPO, self.cap_store.root, self.cap_audit.path, self.root.path,
             os.path.join(self.tmp, "child-audit.jsonl"), f["item_id"], sid)
        lock_path = os.path.join(self.u.store.base, "CANON.lock")
        with open(lock_path, "a+") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            child = subprocess.Popen([sys.executable, "-c", prog], stdout=subprocess.PIPE, text=True)
            time.sleep(1.0)
            self.assertIsNone(child.poll(), "child completed while the canon lock was held")
            self.assertEqual(self.u.fact(f["item_id"])["truth"], "FACT")
            fcntl.flock(fh, fcntl.LOCK_UN)
        out = child.communicate(timeout=30)[0].strip()
        self.assertEqual(out, "DONE")
        self.assertEqual(self.u.fact(f["item_id"])["truth"], "CANON")


class BranchTests(_Base):
    def setUp(self):
        super().setUp()
        self.key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        self.f = self.u.assert_fact(self.key, "condition", "intact", prov(), valid_from=0)

    def test_counterfactual_branch_isolated_and_never_canon(self):
        b = self.u.create_branch("COUNTERFACTUAL", "what if the key broke", shadow_facts=(self.f["item_id"],))
        cf = self.u.assert_fact(self.key, "condition", "broken", prov(derivation="counterfactual"), branch=b["branch_id"], valid_from=0)
        self.assertEqual([x["value"] for x in self.u.world_state(10)["facts"]], ["intact"])
        self.assertEqual([x["value"] for x in self.u.world_state(10, branch=b["branch_id"])["facts"]], ["broken"])
        with self.assertRaises(uv.BranchViolation):
            self.u.merge_branch(b["branch_id"], founder_statement_id=self.founder())
        with self.assertRaises(ep.AuthorityRequired):
            self.u.transition_fact(cf["item_id"], "CANON", "promote counterfactual", founder_statement_id="forged")
        self.assertEqual(self.u.fact(cf["item_id"])["branch"], b["branch_id"])
        self.assertEqual(self.u.summary()["canon_version"], 0)
        self.assertEqual(len(self.refusals("BRANCH_MERGE_REFUSED")), 1)

    def test_experimental_never_merges_main_never_created_as_branch(self):
        x = self.u.create_branch("EXPERIMENTAL", "lab")
        with self.assertRaises(uv.BranchViolation):
            self.u.merge_branch(x["branch_id"], founder_statement_id=self.founder())
        with self.assertRaises(uv.BranchViolation):
            self.u.create_branch("MAIN_CANON", "second main")
        with self.assertRaises(uv.BranchViolation):
            self.u.merge_branch(uv.MAIN, founder_statement_id=self.founder())

    def test_alternate_merge_needs_founder_and_is_versioned(self):
        a = self.u.create_branch("ALTERNATE", "alt ending")
        nf = self.u.assert_fact(self.key, "owner", "Sam", prov(), branch=a["branch_id"])
        with self.assertRaises(ep.AuthorityRequired):
            self.u.merge_branch(a["branch_id"])
        self.assertEqual(self.u.fact(nf["item_id"])["branch"], a["branch_id"])
        cv = self.u.merge_branch(a["branch_id"], founder_statement_id=self.founder(), expected_version=0)
        self.assertEqual(cv["kind"], "BRANCH_MERGED"); self.assertEqual(cv["affected_dependencies"], [nf["item_id"]])
        self.assertEqual(self.u.fact(nf["item_id"])["branch"], uv.MAIN)
        self.assertIn("merged_from:", self.u.fact(nf["item_id"])["provenance"]["derivation"])
        with self.assertRaises(uv.BranchViolation):
            self.u.assert_fact(self.key, "x", 1, prov(), branch=a["branch_id"])  # merged branch closed

    def test_branch_sees_main_facts_before_branch_point_only(self):
        b = self.u.create_branch("ALTERNATE", "later")
        time.sleep(0.01)
        later = self.u.assert_fact(self.key, "colour", "red", prov(), valid_from=0)
        ws = self.u.world_state(10, branch=b["branch_id"])
        ids = [x["fact_id"] for x in ws["facts"]]
        self.assertIn(self.f["item_id"], ids); self.assertNotIn(later["item_id"], ids)


class CrossUniverseTests(_Base):
    def test_cross_universe_negative_control(self):
        u2 = uv.Universe(self.root.path, "u2", self.audit, authority_reader=ro.AuthorityReadAdapter(self.authority, "u2"))
        k1 = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        k2 = u2.create_entity("OBJECT", "Key", prov("u2"))["entity_id"]
        self.u.assert_fact(k1, "colour", "red", prov(), valid_from=0)
        fp2 = own.fingerprint([u2.store.base])
        with self.assertRaises(uv.UnknownEntity):
            self.u.assert_fact(k2, "colour", "blue", prov(), valid_from=0)  # u2 entity unknown in u1
        with self.assertRaises(uv.UnknownEntity):
            self.u.relate(k1, k2, "CONTAINS", prov())
        self.assertEqual(u2.world_state(10)["facts"], [])
        self.assertEqual(self.u.resolve_name("Key")["candidates"], [k1])
        own.assert_unchanged(fp2, own.fingerprint([u2.store.base]))
        self.assertEqual(self.u.meta["project_id"], "film-01"); self.assertEqual(u2.meta["project_id"], "u2")

    def test_restart_preserves_everything(self):
        k = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        f = self.u.assert_fact(k, "colour", "red", prov(), valid_from=0)
        self.u.transition_fact(f["item_id"], "FACT", "c", evidence_id="script:v2")
        self.u.transition_fact(f["item_id"], "CANON", "ok", founder_statement_id=self.founder())
        n = len(self.audit.entries())
        audit2 = AuditLedger(self.audit.path)
        u2 = uv.Universe(self.root.path, "u1", audit2, authority_reader=self.reader)
        self.assertEqual(u2.summary()["canon_version"], 1)
        self.assertEqual(u2.fact(f["item_id"])["truth"], "CANON")
        self.assertEqual(u2.fact(f["item_id"])["history"][-1]["to"], "CANON")
        self.assertEqual(u2.entity(k)["display_name"], "Key")
        self.assertEqual(audit2.verify_chain(), n)


if __name__ == "__main__":
    unittest.main()

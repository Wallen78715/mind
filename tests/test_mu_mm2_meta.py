"""Meta-Mind package 2 battery (§5.11-§5.20)."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from captain_mind.authority import Actor, AuthorityModel, StatementType
from captain_mind.capability import CapabilityRegistry, CapabilityState
from captain_mind.persistence import Store

from mind_universe import adapters_readonly as ro, camera_mind as cam, causality as cz, character_mind as cm
from mind_universe import cross_checks as xc, decision_mind as dm, editorial_mind as em, epistemic as ep
from mind_universe import film_mind as fm, knowledge as kn, meta_mind as mm, meta_mind2 as mm2, ownership as own
from mind_universe import production_mind as pm, runtime_root as rr, staging_mind as sm, universe as uv


def prov(uid="u1"):
    return ep.make_provenance("script:v1", "SCRIPT", uid, "v1", "read")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-mm2-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        cap = os.path.join(self.root.path, "captain")
        cap_store, cap_audit = Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl"))
        self.authority = AuthorityModel(cap_store, cap_audit)
        self.registry = CapabilityRegistry(cap_store, cap_audit)
        self.registry.register("render_farm", CapabilityState.NOT_CONNECTED, evidence="none")
        self.registry.register("local_store", CapabilityState.LOCAL_REAL, evidence="tests")
        self.reader = ro.AuthorityReadAdapter(self.authority, "u1")
        self.cap = ro.CapabilityReadAdapter(self.registry, "u1")
        self.u = uv.Universe(self.root.path, "u1", self.audit, authority_reader=self.reader)
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.f = fm.FilmMind(self.root.path, self.u, self.k, self.audit)
        self.c = cm.CharacterMind(self.root.path, self.u, self.k, self.f, self.audit)
        self.z = cz.WorldCausality(self.root.path, self.u, self.audit, knowledge=self.k)
        self.s = sm.StagingMind(self.root.path, self.u, self.k, self.f, self.c, self.z, self.audit)
        self.m = cam.CameraMind(self.root.path, self.u, self.f, self.c, self.s, self.audit)
        self.e = em.EditorialMind(self.root.path, self.u, self.f, self.m, self.audit)
        self.p = pm.ProductionMind(self.root.path, self.u, self.k, self.z, self.f, self.c, self.s, self.m, self.e, self.audit, capability_reader=self.cap)
        self.x = xc.CrossChecks(self.u, self.k, self.f, self.c)
        self.d = dm.DecisionMind(self.root.path, self.u, self.k, self.f, self.c, self.p, self.x, self.audit, authority_reader=self.reader)
        self.m1 = mm.MetaMind(self.root.path, self.u, self.audit)
        self.m2 = mm2.MetaMind2(self.root.path, self.u, self.m1, production=self.p, decision=self.d, capability_reader=self.cap, audit=self.audit)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.f.register_scene("sc1", 1, 5.0, prov(), characters=[self.alex])
        self.c.observe(self.alex, "sc1", "GOAL", "escape", "e1", prov())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def founder(self):
        return self.authority.record(Actor.EBRAHIM, StatementType.EBRAHIM_APPROVAL, "d", "ok")["id"]


class ScorecardAndQualityTests(_Base):
    def test_scorecard_is_structured_without_single_score(self):
        sc = self.m2.scorecard(test_counts={"battery": 918, "mutants": 236})
        self.assertIsNone(sc["single_score"])
        dims = sc["dimensions"]
        self.assertEqual(dims["provenance_coverage"]["ratio"], 1.0)
        self.assertEqual(dims["provenance_coverage"]["structural_records"], 1)   # the SCENE graph node
        self.assertEqual(dims["stale_state_count"], 0)
        self.assertEqual(dims["unknown_preservation"]["unknown_promoted"], 0)
        self.assertEqual(dims["test_coverage"]["battery"], 918)
        self.m1.advance_source("script:v1", "v2", "delivery")
        self.assertEqual(self.m2.scorecard()["dimensions"]["stale_state_count"], 2)

    def test_decision_quality_needs_evidence(self):
        d = self.p.decision("lock harbour", deadline=10, provenance=prov())
        with self.assertRaises(mm2.MetaMind2Error):
            self.m2.record_recommendation("dec_nope", "x", ["e"])
        with self.assertRaises(mm2.MetaMind2Error):
            self.m2.record_recommendation(d["decision_id"], "x", [])
        r = self.m2.record_recommendation(d["decision_id"], "lock it now", ["sched:1"], acquisition_cost=3)
        self.assertEqual(self.m2.decision_quality()["truth"], "UNKNOWN")
        with self.assertRaises(mm2.MetaMind2Error):
            self.m2.record_outcome(r["rec_id"], True, False, "")
        self.m2.record_outcome(r["rec_id"], True, True, "postmortem:1", value_realised=1)
        q = self.m2.decision_quality()
        self.assertEqual((q["avoidable_rework"], q["unknowns_were_material"], q["acquisition_not_worth_it"]), (1, 1, 1))


class AttentionAndRouterTests(_Base):
    def test_attention_compressor_orders_and_limits(self):
        d1 = self.p.decision("late irreversible", deadline=10, reversibility="IRREVERSIBLE", provenance=prov())
        d2 = self.p.decision("open minor", deadline=999, provenance=prov())
        self.d.register_unknown("harbour available?", "PRODUCTION", [d2["decision_id"]], provenance=prov())
        self.m1.critique("SCENE:sc1", "RIGHTS", "song not cleared", ["cue:1"], severity="BLOCKER")
        self.p.require("a", "LOCATION", self.alex, "location", "x", "e1", prov())
        self.p.require("b", "LOCATION", self.alex, "location", "y", "e2", prov())
        a = self.m2.attention(now=50, limit=3)
        self.assertEqual(a["total_signals"], 5); self.assertEqual(a["suppressed"], 2)
        self.assertEqual([i["kind"] for i in a["for_founder"]], ["IMPOSSIBLE", "DECISION", "BLOCKER"])
        self.assertEqual(a["for_founder"][1]["ref"], d1["decision_id"])
        self.assertEqual(self.m2.attention(now=50, limit=10)["suppressed"], 0)

    def test_router_never_sends_authority_to_a_model(self):
        with self.assertRaises(mm2.MetaMind2Error):
            self.m2.route("MAGIC")
        self.assertEqual(self.m2.route("AUTHORITY")["chosen"], "HUMAN_AUTHORITY")
        self.assertEqual(self.m2.route("JUDGMENT", authority_risk=True)["chosen"], "HUMAN_AUTHORITY")
        self.assertEqual(self.m2.route("LOOKUP")["chosen"], "RETRIEVAL")
        self.assertEqual(self.m2.route("GRAPH")["chosen"], "GRAPH_QUERY")
        self.assertEqual(self.m2.route("CONSTRAINT")["chosen"], "SOLVER")
        self.assertEqual(self.m2.route("SUMMARY", uncertainty="HIGH")["chosen"], "STRONGER_MODEL")
        r = self.m2.route("JUDGMENT", uncertainty="LOW")
        self.assertEqual((r["chosen"], r["output_truth_ceiling"]), ("LIGHTWEIGHT_MODEL", "PROPOSAL"))
        self.assertEqual(self.m2.route("AUTHORITY")["output_truth_ceiling"], "FOUNDER")


class CapabilityAndCounterfactualTests(_Base):
    def test_capability_aware_recommendation(self):
        with self.assertRaises(mm2.MetaMind2Error):
            self.m2.check_recommendation("render overnight on the farm", ["render_farm"])
        self.assertEqual(len([e for e in self.audit.entries() if e["event"] == "RECOMMENDATION_ON_UNAVAILABLE_CAPABILITY"]), 1)
        with self.assertRaises(mm2.MetaMind2Error):
            self.m2.check_recommendation("use the teleporter", ["teleporter"])
        r = self.m2.check_recommendation("store locally", ["local_store"])
        self.assertTrue(r["allowed"]); self.assertEqual(r["truth"], "PROPOSAL")
        m2_no = mm2.MetaMind2(self.root.path, self.u, self.m1, audit=self.audit)
        with self.assertRaises(mm2.MetaMind2Error):
            m2_no.check_recommendation("x", ["local_store"])

    def test_counterfactual_quality(self):
        key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        self.u.assert_fact(key, "location", "harbour", prov(), valid_from=0)
        b = self.u.create_branch("COUNTERFACTUAL", "what if")
        self.u.assert_fact(key, "location", "attic", prov(), branch=b["branch_id"], valid_from=0)
        q = self.m2.counterfactual_quality(b["branch_id"], intended_subjects=[key])
        self.assertEqual((q["verdict"], q["isolation_kept"], q["unintended_changes"]), ("OK", True, []))
        self.u.assert_fact(self.alex, "status", "dead", prov(), branch=b["branch_id"], valid_from=0)
        q = self.m2.counterfactual_quality(b["branch_id"], intended_subjects=[key])
        self.assertEqual(q["verdict"], "FINDINGS"); self.assertEqual(len(q["unintended_changes"]), 1)
        with self.assertRaises(mm2.MetaMind2Error):
            self.m2.counterfactual_quality("brn_nope")


class SkepticMinerAmbiguityBudgetTests(_Base):
    def test_causal_skeptic_challenges_weak_links_only(self):
        a = self.u.record_event("storm", 1, prov()); b = self.u.record_event("collapse", 2, prov())
        self.z.link(a["event_id"], b["event_id"], "CAUSES", "structural", "e1", prov(), strength="ESTABLISHED")
        self.assertEqual(self.m2.causal_skeptic(self.z)["count"], 0)
        c = self.u.record_event("stranded", 3, prov())
        self.z.link(b["event_id"], c["event_id"], "ENABLES", "no crossing", "e2", prov(), strength="POSSIBLE")
        r = self.m2.causal_skeptic(self.z)
        self.assertEqual(r["count"], 1); self.assertEqual(r["challenged"][0]["challenge"], "HYPOTHESIS_GRADE")
        self.assertEqual(len(self.z._load("links")), 2)   # nothing deleted

    def test_assumption_mining_and_ambiguity(self):
        r = self.m2.mine_assumptions("Obviously the harbour will be free; we just assume the crane is fine.")
        self.assertEqual(sorted(a["marker"] for a in r["assumptions"]), ["assume", "just", "obviously", "will be"])
        self.assertEqual(self.m2.mine_assumptions("The harbour is booked per contract H-7.")["count"], 0)
        amb = self.m2.detect_ambiguity("Is the scene ready and approved? Follow the order.")
        self.assertEqual(sorted(a["term"] for a in amb["ambiguities"]), ["approved", "ready", "the order"])
        self.assertFalse(self.m2.detect_ambiguity("The picture is PICTURE_LOCKED per statement S-3.")["typed_required"])
        with self.assertRaises(mm2.MetaMind2Error):
            self.m2.type_term("ready", "KINDA_READY")
        with self.assertRaises(mm2.MetaMind2Error):
            self.m2.type_term("banana", "x")
        self.assertEqual(self.m2.type_term("ready", "SET_READY")["typed"], "SET_READY")

    def test_confidence_budget_degrades_and_exhausts(self):
        chain = [{"step": "a", "supported": True}, {"step": "b", "supported": False}, {"step": "c", "supported": True}]
        r = self.m2.confidence_budget(chain)
        self.assertEqual((r["final_band"], r["conclusion_truth"], r["exhausted"]), ("MEDIUM", "INFERENCE", False))
        chain += [{"step": "d", "supported": False}, {"step": "e", "supported": False}]
        r = self.m2.confidence_budget(chain)
        self.assertEqual((r["final_band"], r["conclusion_truth"], r["exhausted"]), ("NONE", "UNKNOWN", True))
        self.assertEqual(self.m2.confidence_budget([{"step": "x", "supported": True}] * 20)["final_band"], "HIGH")
        with self.assertRaises(mm2.MetaMind2Error):
            self.m2.confidence_budget([], start_band="CERTAIN")

    def test_canon_untouched(self):
        fp = own.fingerprint([self.u.store.base])
        self.m2.scorecard(); self.m2.attention(); self.m2.route("SUMMARY"); self.m2.causal_skeptic(self.z)
        self.m2.detect_ambiguity("ready"); self.m2.confidence_budget([{"step": "a", "supported": False}])
        own.assert_unchanged(fp, own.fingerprint([self.u.store.base]), "universe canon")


if __name__ == "__main__":
    unittest.main()

import tempfile
import time
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.world import WorldError, WorldAuthorityError
from captain_mind.mission import (MissionError, MissionAuthorityError,
                                  MAX_NODES)


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def ev(self, eclass="TEST_EVIDENCE", ref="battery:x", **kw):
        return self.k.world.add_evidence(eclass, ref, **kw)["evidence_id"]


class TestClaimModel(Case):
    def test_captain_can_never_derive_founder_approval(self):
        for ct in ("FOUNDER_APPROVAL", "FOUNDER_INSTRUCTION",
                   "FOUNDER_FACT", "FOUNDER_REVOCATION"):
            with self.assertRaises(WorldAuthorityError):
                self.k.world.add_claim("pilot", "approved", True, ct,
                                       "DERIVED", "captain-reasoning")
            with self.assertRaises(WorldAuthorityError):
                self.k.world.add_claim("pilot", "approved", True, ct,
                                       "FOUNDER_STATEMENT", "s",
                                       authority_statement_id=None)
        st = self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                     subject="pilot")
        c = self.k.world.add_claim("pilot", "approved", True,
                                   "FOUNDER_APPROVAL", "FOUNDER_STATEMENT",
                                   "EBRAHIM",
                                   authority_statement_id=st["id"])
        self.assertEqual(c["authority_class"], "FOUNDER")

    def test_confidence_never_makes_facts(self):
        with self.assertRaises(WorldError):
            self.k.world.add_claim("hz", "connected", True, "OBSERVED_FACT",
                                   "GUESS", "captain", confidence=0.95)
        c = self.k.world.add_claim("hz", "connected", False,
                                   "DERIVED_INFERENCE", "REASONING",
                                   "captain", confidence=0.95)
        self.assertEqual(c["claim_type"], "DERIVED_INFERENCE")
        with self.assertRaises(WorldError):
            self.k.world.promote_to_observed_fact(c["claim_id"])  # no evidence

    def test_promotion_requires_verified_evidence_not_confidence(self):
        c = self.k.world.add_claim("provider", "available", True,
                                   "DERIVED_INFERENCE", "REASONING", "cap",
                                   confidence=0.99)
        weak = self.ev("EXTERNAL_SOURCE", "blog-post")
        self.k.world.verify_claim(c["claim_id"], weak)
        self.assertEqual(self.k.world.strength(c["claim_id"]), "SUPPORTED")
        with self.assertRaises(WorldError):
            self.k.world.promote_to_observed_fact(c["claim_id"])
        strong = self.ev("TEST_EVIDENCE", "t1")
        self.k.world.verify_claim(c["claim_id"], strong)
        promoted = self.k.world.promote_to_observed_fact(c["claim_id"])
        self.assertEqual(promoted["claim_type"], "OBSERVED_FACT")
        self.assertEqual(self.k.world.claim(c["claim_id"])["status"],
                         "SUPERSEDED")

    def test_strength_is_derived_not_settable(self):
        c = self.k.world.add_claim("x", "y", 1, "CAPTAIN_BELIEF", "R", "c")
        self.assertEqual(self.k.world.strength(c["claim_id"]), "ASSERTED")
        self.assertFalse(hasattr(self.k.world, "set_strength"))
        e1 = self.ev("EXTERNAL_SOURCE", "web")
        self.k.world.verify_claim(c["claim_id"], e1)
        self.assertEqual(self.k.world.strength(c["claim_id"]), "SUPPORTED")
        e2 = self.ev("TEST_EVIDENCE", "t")
        self.k.world.verify_claim(c["claim_id"], e2)
        self.assertEqual(self.k.world.strength(c["claim_id"]), "VERIFIED")
        e3 = self.ev("REPOSITORY_EVIDENCE", "repo")
        self.k.world.verify_claim(c["claim_id"], e3)
        self.assertEqual(self.k.world.strength(c["claim_id"]), "PROVEN")

    def test_limitation_yields_proven_with_limitation(self):
        c = self.k.world.add_claim("bridge", "proven", "local",
                                   "SYSTEM_STATE", "REPO", "ccb")
        self.k.world.verify_claim(c["claim_id"], self.ev(
            "TEST_EVIDENCE", "battery"))
        self.k.world.verify_claim(c["claim_id"], self.ev(
            "REPOSITORY_EVIDENCE", "tag", limitation="local only"))
        self.assertEqual(self.k.world.strength(c["claim_id"]),
                         "PROVEN_WITH_LIMITATION")

    def test_evidence_cannot_be_invented(self):
        with self.assertRaises(WorldError):
            self.k.world.add_evidence("IMAGINED_EVIDENCE", "x")
        with self.assertRaises(WorldError):
            self.k.world.add_claim("a", "b", 1, "CAPTAIN_BELIEF", "R", "c",
                                   evidence_ids=("ev-nonexistent",))


class TestTemporalTruth(Case):
    def test_stale_and_supersession(self):
        c = self.k.world.add_claim("grant", "open", True, "EXTERNAL_CLAIM",
                                   "WEB", "src",
                                   valid_until=time.time() - 5)
        self.assertEqual(self.k.world.currentness(c["claim_id"]), "STALE")
        c2 = self.k.world.add_claim("test", "passed", True, "SYSTEM_STATE",
                                    "BATTERY", "run1",
                                    evidence_ids=(self.ev(),))
        self.assertEqual(
            self.k.world.currentness(c2["claim_id"],
                                     stale_after=0.0001,
                                     now=time.time() + 1), "STALE")
        c3 = self.k.world.add_claim("test", "passed", True, "SYSTEM_STATE",
                                    "BATTERY", "run2",
                                    evidence_ids=(self.ev(),),
                                    supersedes=c2["claim_id"])
        self.assertEqual(self.k.world.currentness(c2["claim_id"]),
                         "SUPERSEDED")
        self.assertEqual(self.k.world.claim(c2["claim_id"])
                         ["superseded_by"], c3["claim_id"])

    def test_unknown_currentness_for_unanchored_external(self):
        c = self.k.world.add_claim("provider", "up", True, "EXTERNAL_CLAIM",
                                   "WEB", "src")
        self.assertEqual(self.k.world.currentness(c["claim_id"]),
                         "UNKNOWN_CURRENTNESS")

    def test_revocation_requires_authority(self):
        st = self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                     subject="pilot2")
        c = self.k.world.add_claim("pilot2", "approved", True,
                                   "FOUNDER_APPROVAL", "FOUNDER_STATEMENT",
                                   "EBRAHIM",
                                   authority_statement_id=st["id"])
        with self.assertRaises(WorldAuthorityError):
            self.k.world.revoke_claim(c["claim_id"], None)
        rv = self.k.authority.record("EBRAHIM", "EBRAHIM_REVOCATION",
                                     subject="pilot2")
        self.k.world.revoke_claim(c["claim_id"], rv["id"])
        self.assertEqual(self.k.world.currentness(c["claim_id"]), "REVOKED")


class TestContradictionEngine(Case):
    def test_contradictions_preserved_not_overwritten(self):
        a = self.k.world.add_claim("hz", "connection", "CONNECTED",
                                   "EXTERNAL_CLAIM", "RUMOR", "somewhere")
        b = self.k.world.add_claim("hz", "connection", "NOT CONNECTED",
                                   "SYSTEM_STATE", "REGISTRY",
                                   "capabilities",
                                   evidence_ids=(self.ev(
                                       "REPOSITORY_EVIDENCE", "registry"),))
        opens = self.k.world.open_contradictions("hz")
        self.assertEqual(len(opens), 1)
        self.assertEqual(self.k.world.currentness(a["claim_id"]),
                         "CONTRADICTED")
        self.assertEqual(self.k.world.currentness(b["claim_id"]),
                         "CONTRADICTED")
        # both claims still exist — nothing silently overwritten
        self.assertEqual(self.k.world.claim(a["claim_id"])["status"],
                         "ACTIVE")
        self.assertEqual(self.k.world.claim(b["claim_id"])["status"],
                         "ACTIVE")

    def test_resolution_respects_authority_rank(self):
        st = self.k.authority.record("EBRAHIM", "EBRAHIM_INSTRUCTION",
                                     subject="asset")
        f = self.k.world.add_claim("asset", "state", "AWAITING",
                                   "FOUNDER_INSTRUCTION",
                                   "FOUNDER_STATEMENT", "EBRAHIM",
                                   authority_statement_id=st["id"])
        cap = self.k.world.add_claim("asset", "state", "READY",
                                     "CAPTAIN_BELIEF", "HOPE", "captain")
        x = self.k.world.open_contradictions("asset")[0]
        with self.assertRaises(WorldAuthorityError):
            self.k.world.resolve_contradiction(
                x["contradiction_id"], cap["claim_id"],
                "captain prefers ready")  # lower rank cannot win w/o founder
        r = self.k.world.resolve_contradiction(
            x["contradiction_id"], f["claim_id"], "founder authority wins")
        self.assertEqual(r["resolution"]["winner"], f["claim_id"])
        # loser retained with resolved status, not erased
        self.assertEqual(self.k.world.claim(cap["claim_id"])["status"],
                         "CONTRADICTED_RESOLVED")

    def test_explain_query_paths(self):
        c = self.k.world.add_claim("dpia", "complete", False,
                                   "OBSERVED_FACT", "AUDIT", "audit-scan",
                                   evidence_ids=(self.ev("AUDIT_EVIDENCE",
                                                         "audit:1"),))
        ex = self.k.world.explain(c["claim_id"])
        self.assertEqual(ex["who_said"], "audit-scan")
        self.assertEqual(len(ex["evidence"]), 1)
        self.assertIn("currentness", ex)
        self.assertTrue(ex["what_would_change"])
        self.assertIn("am_i_sure", ex)
        u = self.k.world.add_claim("us-entity", "exists", None, "UNKNOWN",
                                   "GAP", "intent-compiler")
        self.assertEqual(len(self.k.world.unknowns("us-entity")), 1)


class TestMissionBrain(Case):
    def mk(self):
        return self.k.missions.create_mission(
            "HealthKidz US Launch", "get HealthKidz ready for a serious "
            "US launch", "founder-command", scope="PRODUCT:healthkidz")

    def test_state_machine_enforced(self):
        m = self.mk()
        with self.assertRaises(MissionError):
            self.k.missions.transition(m["mission_id"], "COMPLETED",
                                       "skip to done")
        with self.assertRaises(MissionError):
            self.k.missions.transition(m["mission_id"], "INTERPRETING", "")
        self.k.missions.transition(m["mission_id"], "INTERPRETING",
                                   "intent compilation begun")
        self.assertEqual(
            self.k.missions.mission(m["mission_id"])["history"][-1]
            ["reason"], "intent compilation begun")

    def test_completed_is_hard(self):
        m = self.mk()
        mid = m["mission_id"]
        for s, r in (("INTERPRETING", "r"), ("PLANNING", "r"),
                     ("READY", "r"), ("ACTIVE", "r"), ("VERIFYING", "r")):
            self.k.missions.transition(mid, s, r)
        ev = self.ev("RUNTIME_EVIDENCE", "pilot-report")
        # 1: no gates defined -> engine NOT_ASSESSED -> refused
        with self.assertRaises(MissionError):
            self.k.missions.transition(mid, "COMPLETED", "done",
                                       evidence_ids=(ev,))
        # D15 regression: caller-asserted readiness is not even a parameter
        with self.assertRaises(TypeError):
            self.k.missions.transition(mid, "COMPLETED", "done",
                                       evidence_ids=(ev,),
                                       readiness={"level": "READY"})
        # 2: real engine-derived READY via a satisfied mandatory gate
        g = self.k.readiness.define_gate(mid, "pilot gate", True, 1)
        cl = self.k.world.add_claim("pilot", "ready", True, "SYSTEM_STATE",
                                    "REPORT", "pilot-run",
                                    evidence_ids=(self.ev(),))
        self.k.readiness.attach_gate_claim(g["gate_id"], cl["claim_id"])
        # still refused: no founder acceptance
        with self.assertRaises(MissionAuthorityError):
            self.k.missions.transition(mid, "COMPLETED", "done",
                                       evidence_ids=(ev,))
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                subject=f"mission:{mid}:completion")
        # 3: hard blocker still caps
        b = self.k.missions.raise_blocker(mid, "NEEDS_EBRAHIM",
                                          "pilot scope undecided")
        with self.assertRaises(MissionError):
            self.k.missions.transition(mid, "COMPLETED", "done",
                                       evidence_ids=(ev,))
        self.k.missions.resolve_blocker(b["blocker_id"], "decided",
                                        evidence_ids=(ev,))
        # 4: no evidence
        with self.assertRaises(MissionError):
            self.k.missions.transition(mid, "COMPLETED", "done")
        done = self.k.missions.transition(mid, "COMPLETED", "all gates",
                                          evidence_ids=(ev,))
        self.assertEqual(done["status"], "COMPLETED")

    def test_d15_detached_readiness_engine_fails_closed(self):
        m = self.mk()
        mid = m["mission_id"]
        for s in ("INTERPRETING", "PLANNING", "READY", "ACTIVE",
                  "VERIFYING"):
            self.k.missions.transition(mid, s, "r")
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                subject=f"mission:{mid}:completion")
        self.k.missions.readiness_provider = None
        with self.assertRaises(MissionError) as cm:
            self.k.missions.transition(mid, "COMPLETED", "done",
                                       evidence_ids=(self.ev(),))
        self.assertIn("fail closed", str(cm.exception))

    def test_criterion_founder_acceptance_needs_statement(self):
        m = self.mk()
        with self.assertRaises(MissionAuthorityError):
            self.k.missions.add_criterion(m["mission_id"], "privacy ready",
                                          status="FOUNDER_ACCEPTED_CRITERION")
        st = self.k.authority.record("EBRAHIM", "EBRAHIM_INSTRUCTION",
                                     subject="criteria")
        c = self.k.missions.add_criterion(
            m["mission_id"], "privacy ready",
            status="FOUNDER_ACCEPTED_CRITERION",
            authority_statement_id=st["id"])
        self.assertEqual(c["status"], "FOUNDER_ACCEPTED_CRITERION")

    def test_decomposition_hierarchy_and_bounds(self):
        m = self.mk()
        mid = m["mission_id"]
        p = self.k.missions.add_node(mid, "PROGRAM", "US readiness")
        with self.assertRaises(MissionError):
            self.k.missions.add_node(mid, "TASK", "orphan task",
                                     parent_id=p["node_id"])  # wrong parent
        w = self.k.missions.add_node(mid, "WORKSTREAM", "privacy",
                                     parent_id=p["node_id"])
        o = self.k.missions.add_node(mid, "OBJECTIVE", "DPIA",
                                     parent_id=w["node_id"])
        t = self.k.missions.add_node(mid, "TASK", "draft DPIA",
                                     parent_id=o["node_id"])
        self.assertEqual(self.k.missions.node(t["node_id"])["kind"], "TASK")

    def test_node_limit_prevents_runaway(self):
        m = self.mk()
        mid = m["mission_id"]
        self.k.missions._m(mid)["node_ids"] = ["x"] * MAX_NODES
        with self.assertRaises(MissionError):
            self.k.missions.add_node(mid, "PROGRAM", "one too many")

    def test_task_done_is_never_outcome_proven(self):
        m = self.mk()
        p = self.k.missions.add_node(m["mission_id"], "PROGRAM", "p")
        with self.assertRaises(MissionError):
            self.k.missions.set_node_status(p["node_id"], "PROVEN_DONE",
                                            "looks done")
        marked = self.k.missions.set_node_status(p["node_id"],
                                                 "OBSERVED_DONE",
                                                 "observed locally")
        self.assertEqual(marked["status"], "OBSERVED_DONE")
        ev = self.ev("TEST_EVIDENCE", "gate-test")
        proven = self.k.missions.set_node_status(p["node_id"],
                                                 "PROVEN_DONE", "battery",
                                                 evidence_ids=(ev,))
        self.assertEqual(proven["status"], "PROVEN_DONE")

    def test_dependency_cycle_detection(self):
        m = self.mk()
        a = self.k.missions.add_node(m["mission_id"], "PROGRAM", "a")
        b = self.k.missions.add_node(m["mission_id"], "PROGRAM", "b")
        c = self.k.missions.add_node(m["mission_id"], "PROGRAM", "c")
        self.k.missions.add_dependency(a["node_id"], b["node_id"])
        self.k.missions.add_dependency(b["node_id"], c["node_id"])
        with self.assertRaises(MissionError):
            self.k.missions.add_dependency(c["node_id"], a["node_id"])
        with self.assertRaises(MissionError):
            self.k.missions.add_dependency(a["node_id"], a["node_id"])
        with self.assertRaises(MissionError):
            self.k.missions.add_dependency(a["node_id"], "nd-ghost")

    def test_critical_path_and_parallelizable(self):
        m = self.mk()
        mid = m["mission_id"]
        launch = self.k.missions.add_node(mid, "PROGRAM", "launch")
        pilot = self.k.missions.add_node(mid, "PROGRAM", "pilot approval")
        privacy = self.k.missions.add_node(mid, "PROGRAM", "privacy")
        free = self.k.missions.add_node(mid, "PROGRAM", "website copy")
        self.k.missions.add_dependency(launch["node_id"], pilot["node_id"])
        self.k.missions.add_dependency(pilot["node_id"], privacy["node_id"])
        cp = self.k.missions.critical_path(mid)
        self.assertEqual(cp["high_leverage"][0]["node_id"],
                         privacy["node_id"])
        self.assertEqual(cp["high_leverage"][0]["unlocks"], 2)
        self.assertIn(free["node_id"], cp["parallelizable"])
        self.assertNotIn(launch["node_id"], cp["parallelizable"])

    def test_blocker_taxonomy_and_hard_resolution(self):
        m = self.mk()
        with self.assertRaises(MissionError):
            self.k.missions.raise_blocker(m["mission_id"], "VIBES_BAD", "x")
        b = self.k.missions.raise_blocker(
            m["mission_id"], "LEGAL_UNKNOWN", "COPPA applicability",
            possible_resolutions=["counsel review"],
            authority_required="EBRAHIM")
        with self.assertRaises(MissionError):
            self.k.missions.resolve_blocker(b["blocker_id"], "feels fine")
        r = self.k.missions.resolve_blocker(
            b["blocker_id"], "counsel memo",
            evidence_ids=(self.ev("DOCUMENT_EVIDENCE", "memo-1"),))
        self.assertEqual(r["status"], "RESOLVED")


class TestDecisionsAndOwnerActions(Case):
    def test_captain_cannot_choose_founder_decisions(self):
        m = self.k.missions.create_mission("t", "i", "o")
        d = self.k.missions.create_decision(
            m["mission_id"], "Pilot age range?", ["6-8", "9-12"],
            recommendation="9-12", tradeoffs=["consent flow blocked"])
        with self.assertRaises(MissionAuthorityError):
            self.k.missions.resolve_decision(d["decision_id"], "9-12",
                                             actor="CAPTAIN")
        with self.assertRaises(MissionAuthorityError):
            self.k.missions.resolve_decision(d["decision_id"], "9-12",
                                             actor="EBRAHIM")  # no statement
        st = self.k.authority.record("EBRAHIM", "EBRAHIM_INSTRUCTION",
                                     subject="pilot-age")
        r = self.k.missions.resolve_decision(
            d["decision_id"], "9-12", actor="EBRAHIM",
            authority_statement_id=st["id"])
        self.assertEqual(r["founder_choice"], "9-12")
        with self.assertRaises(MissionError):
            self.k.missions.create_decision(m["mission_id"], "q", ["a"],
                                            recommendation="not-an-option")

    def test_decision_brief_and_needs_ebrahim(self):
        m = self.k.missions.create_mission("t", "i", "o")
        d = self.k.missions.create_decision(
            m["mission_id"], "Scope?", ["small", "large"],
            recommendation="small", context="pilot starts next month",
            tradeoffs=["delay compounds"])
        brief = self.k.missions.decision_brief(d["decision_id"])
        self.assertEqual(brief["DECISION"], "Scope?")
        self.assertIn("never become founder approval", brief["NOTE"])
        na = self.k.missions.needs_ebrahim()
        self.assertEqual(len(na["items"]), 1)
        item = na["items"][0]
        for f in ("action", "why", "unlocks", "if_delayed", "after"):
            self.assertIn(f, item)
        self.assertIn(m["mission_id"], na["batched_by_mission"])


class TestPlansAndRegisters(Case):
    def test_plan_versions_append_only_with_reasons(self):
        m = self.k.missions.create_mission("t", "i", "o")
        with self.assertRaises(MissionError):
            self.k.missions.add_plan_version(m["mission_id"], "", ["x"])
        v1 = self.k.missions.add_plan_version(m["mission_id"],
                                              "initial plan", ["baseline"])
        v2 = self.k.missions.add_plan_version(
            m["mission_id"], "provider capability disappeared",
            ["route via local planning"])
        mm = self.k.missions.mission(m["mission_id"])
        self.assertEqual([p["plan_version"] for p in mm["plans"]], [1, 2])
        self.assertEqual(v2["supersedes"], v1["plan_version"])
        exp = self.k.missions.explain_plan_change(m["mission_id"])
        self.assertTrue(exp["changed"])
        self.assertEqual(exp["reason"],
                         "provider capability disappeared")

    def test_counterfactuals_labeled_not_predictions(self):
        m = self.k.missions.create_mission("t", "i", "o")
        c = self.k.missions.counterfactual(
            m["mission_id"], "IF funding is delayed 30 days",
            ["pilot slips", "hiring pauses"])
        self.assertIn("NOT a prediction", c["label"])

    def test_risk_bounds_and_assumption_replan_trigger(self):
        m = self.k.missions.create_mission("t", "i", "o")
        with self.assertRaises(MissionError):
            self.k.missions.add_risk(m["mission_id"], "x", "legal",
                                     0.7314, "HIGH")  # fake precision
        r = self.k.missions.add_risk(m["mission_id"], "COPPA risk",
                                     "legal", "MEDIUM", "HIGH")
        self.assertEqual(r["uncertainty"], "HIGH")  # no evidence
        a = self.k.missions.add_assumption(m["mission_id"],
                                           "US entity exists",
                                           critical=True)
        with self.assertRaises(MissionError):
            self.k.missions.set_assumption_status(a["assumption_id"],
                                                  "DISPROVEN")
        self.k.missions.set_assumption_status(
            a["assumption_id"], "DISPROVEN",
            evidence_ids=(self.ev("DOCUMENT_EVIDENCE", "registry-check"),))
        self.assertTrue(self.k.missions.mission(m["mission_id"])
                        ["replan_required"])

    def test_questions_are_first_class_and_confidence_needs_evidence(self):
        m = self.k.missions.create_mission("t", "i", "o")
        q = self.k.missions.add_question(m["mission_id"],
                                         "Which states first?",
                                         "affects legal scope")
        with self.assertRaises(MissionError):
            self.k.missions.answer_question(q["question_id"], "CA+NY", 0.9)
        ans = self.k.missions.answer_question(
            q["question_id"], "CA+NY", 0.9,
            evidence_ids=(self.ev("DOCUMENT_EVIDENCE", "analysis"),))
        self.assertEqual(ans["status"], "ANSWERED")


class TestReadiness(Case):
    def mission_with_gates(self):
        m = self.k.missions.create_mission("launch", "i", "o")
        g1 = self.k.readiness.define_gate(m["mission_id"],
                                          "privacy readiness", True, 3)
        g2 = self.k.readiness.define_gate(m["mission_id"],
                                          "gtm readiness", False, 1)
        return m, g1, g2

    def test_no_gates_no_fake_percentage(self):
        m = self.k.missions.create_mission("t", "i", "o")
        r = self.k.readiness.readiness(m["mission_id"])
        self.assertEqual(r["level"], "NOT_ASSESSED")
        p = self.k.readiness.percentage(m["mission_id"])
        self.assertIsNone(p["percentage"])
        self.assertIn("refused", p["reason"])
        with self.assertRaises(MissionError):
            self.k.readiness.define_gate(m["mission_id"], "x", True, 0)

    def test_readiness_derives_from_evidence_and_percentage_explains(self):
        m, g1, g2 = self.mission_with_gates()
        self.assertEqual(self.k.readiness.readiness(m["mission_id"])
                         ["level"], "NOT_READY")
        c = self.k.world.add_claim("privacy", "ready", True, "SYSTEM_STATE",
                                   "DPIA", "doc",
                                   evidence_ids=(self.ev("TEST_EVIDENCE",
                                                         "privacy-suite"),))
        self.k.readiness.attach_gate_claim(g1["gate_id"], c["claim_id"])
        r = self.k.readiness.readiness(m["mission_id"])
        self.assertEqual(r["level"], "READY")  # all mandatory satisfied
        p = self.k.readiness.percentage(m["mission_id"])
        self.assertEqual(p["percentage"], 75.0)  # 3 of 4 weighted — explain
        self.assertEqual(p["derivation"]["satisfied_weight"], 3)
        self.assertEqual(p["derivation"]["total_weight"], 4)

    def test_hard_blocker_caps_readiness(self):
        m, g1, g2 = self.mission_with_gates()
        c = self.k.world.add_claim("privacy", "ready", True, "SYSTEM_STATE",
                                   "DPIA", "doc",
                                   evidence_ids=(self.ev(),))
        self.k.readiness.attach_gate_claim(g1["gate_id"], c["claim_id"])
        self.k.missions.raise_blocker(m["mission_id"], "NEEDS_EBRAHIM",
                                      "pilot scope undecided")
        r = self.k.readiness.readiness(m["mission_id"])
        self.assertEqual(r["level"], "PARTIALLY_READY")
        self.assertIn("capped", r["cap_note"])

    def test_stale_gate_evidence_not_ready(self):
        m, g1, _ = self.mission_with_gates()
        c = self.k.world.add_claim("privacy", "ready", True,
                                   "SYSTEM_STATE", "DPIA", "doc",
                                   evidence_ids=(self.ev(),),
                                   valid_until=time.time() - 1)
        self.k.readiness.attach_gate_claim(g1["gate_id"], c["claim_id"])
        r = self.k.readiness.readiness(m["mission_id"])
        self.assertNotEqual(r["level"], "READY")


class TestIntentAndFounderModel(Case):
    def test_interpretation_is_not_instruction_expansion(self):
        hyp = self.k.intent.compile(
            "Captain, get HealthKidz ready for a serious US launch.",
            scope="PRODUCT:healthkidz")
        self.assertEqual(hyp["explicit_request"],
                         hyp["founder_text_verbatim"])
        interp = hyp["captain_interpretation"]
        self.assertIn("NOT what Ebrahim requested", interp["label"])
        self.assertTrue(interp["ambiguities"])
        self.assertTrue(any("child safety" in c
                            for c in interp["system_required_criteria"]))
        m = self.k.intent.instantiate_mission(self.k.missions, hyp,
                                              "HealthKidz US")
        statuses = {c["status"] for c in m["success_conditions"]}
        self.assertIn("PROPOSED_CRITERION", statuses)
        self.assertIn("SYSTEM_REQUIRED_CRITERION", statuses)
        self.assertTrue(m["question_ids"])  # unknowns are first-class

    def test_founder_predictions_are_patterns_never_approvals(self):
        scope = "PRODUCT:captain_world"
        empty = self.k.founder_model.predict("visual?", scope)
        self.assertEqual(empty["confidence"], 0.0)
        self.assertEqual(empty["basis"], "NO_PATTERN")
        for _ in range(4):
            self.k.authority.record("EBRAHIM", "EBRAHIM_PREFERENCE",
                                    subject=f"style:{scope}",
                                    detail="dark cinematic")
        pred = self.k.founder_model.predict("visual?", scope)
        self.assertEqual(pred["basis"], "OBSERVED_PATTERN")
        self.assertEqual(pred["sample_size"], 4)
        self.assertLessEqual(pred["confidence"], 0.9)
        self.assertIn("predict", pred["phrasing"])
        self.assertIn("not an approval", pred["phrasing"])
        self.assertNotIn("You approved", pred["phrasing"])
        # scope leakage prevented
        other = self.k.founder_model.predict("clinical policy?",
                                             "PRODUCT:healthkidz")
        self.assertEqual(other["basis"], "NO_PATTERN")
        self.assertEqual(other["confidence"], 0.0)

    def test_standing_preference_update_needs_confirmation(self):
        self.k.founder_model.set_standing_preference("scope-a", "X")
        with self.assertRaises(MissionError):
            self.k.founder_model.set_standing_preference("scope-a", "Y")
        st = self.k.authority.record("EBRAHIM", "EBRAHIM_INSTRUCTION",
                                     subject="pref-update")
        upd = self.k.founder_model.set_standing_preference(
            "scope-a", "Y", founder_statement_id=st["id"])
        self.assertEqual(len(upd["history"]), 2)  # evolution tracked
        chg = self.k.founder_model.detect_change("scope-a",
                                                 ["Z", "Z", "Z"])
        self.assertTrue(chg["changed"])
        self.assertIn("explicit confirmation", chg["proposal"])
        self.assertIn("evolution", chg["note"])


class TestLessonsAndReview(Case):
    def test_lessons_proposed_until_evidence_threshold(self):
        with self.assertRaises(MissionError):
            self.k.lessons.propose("X always fails", (), falsifier="")
        e1 = self.k.world.add_evidence("RUNTIME_EVIDENCE",
                                       "run1")["evidence_id"]
        l = self.k.lessons.propose("Provider X fails on large payloads",
                                   (e1,),
                                   falsifier="a large-payload success run")
        self.assertEqual(l["status"], "PROPOSED")
        self.assertEqual(self.k.lessons.evaluate(l["lesson_id"])["status"],
                         "PROPOSED")  # one class => VERIFIED, not PROVEN
        e2 = self.k.world.add_evidence("TEST_EVIDENCE",
                                       "regression")["evidence_id"]
        self.k.world.verify_claim(
            self.k.lessons._d["lessons"][l["lesson_id"]]["claim_id"], e2)
        self.assertEqual(self.k.lessons.evaluate(l["lesson_id"])["status"],
                         "ACCEPTED")
        e3 = self.k.world.add_evidence("RUNTIME_EVIDENCE",
                                       "success-run")["evidence_id"]
        ref = self.k.lessons.refute(l["lesson_id"], e3, "falsified")
        self.assertEqual(ref["status"], "REFUTED")

    def test_post_mission_review_never_rewrites_history(self):
        m = self.k.missions.create_mission("t", "original intent", "o")
        mid = m["mission_id"]
        self.k.missions.add_plan_version(mid, "initial", ["v1"])
        self.k.missions.add_plan_version(mid, "replan after failure",
                                         ["v2"])
        for s in ("INTERPRETING", "PLANNING", "READY", "ACTIVE", "FAILED"):
            self.k.missions.transition(mid, s, f"to {s}")
        with self.assertRaises(MissionError):
            self.k.lessons.post_mission_review(self.k.missions, "mi-ghost")
        rev = self.k.lessons.post_mission_review(self.k.missions, mid)
        self.assertEqual(rev["original_intent"], "original intent")
        self.assertEqual(rev["outcome"], "FAILED")
        self.assertEqual(len(rev["actual_sequence"]), 6)  # verbatim history
        self.assertIn("does not rewrite history", rev["note"])

    def test_founder_status_report_is_reconstructable(self):
        m = self.k.missions.create_mission("HealthKidz US", "launch", "o")
        self.k.missions.create_decision(m["mission_id"], "Pilot scope?",
                                        ["s", "l"])
        rep = self.k.missions.founder_status_report(self.k.readiness)
        self.assertEqual(len(rep["missions"]), 1)
        e = rep["missions"][0]
        self.assertIn("mission_id", e)
        self.assertEqual(e["readiness"]["level"], "NOT_ASSESSED")
        self.assertEqual(len(rep["needs_ebrahim"]), 1)
        self.assertIn("persisted state", rep["derived_from"])


class TestRestartContinuity(Case):
    def test_world_and_missions_survive_restart(self):
        c = self.k.world.add_claim("x", "y", 1, "CAPTAIN_BELIEF", "R", "c")
        m = self.k.missions.create_mission("t", "i", "o")
        self.k.missions.add_plan_version(m["mission_id"], "initial", ["v1"])
        g = self.k.readiness.define_gate(m["mission_id"], "gate", True, 1)
        k2 = CaptainMind(self.dir.name)
        self.assertEqual(k2.world.claim(c["claim_id"])["value"], 1)
        self.assertEqual(k2.missions.mission(m["mission_id"])["plans"][0]
                         ["plan_version"], 1)
        self.assertEqual(k2.readiness._d["gates"][g["gate_id"]]["title"],
                         "gate")


if __name__ == "__main__":
    unittest.main()


class TestD16MutantKillers(Case):
    def test_founder_claim_with_statement_but_wrong_source_refused(self):
        """Kills world_founder_derivation_guard_disabled: a real statement
        id must not launder a non-founder source into FOUNDER_*."""
        st = self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                     subject="anything")
        with self.assertRaises(WorldAuthorityError):
            self.k.world.add_claim("pilot", "approved", True,
                                   "FOUNDER_APPROVAL", "DERIVED",
                                   "captain-reasoning",
                                   authority_statement_id=st["id"])

    def test_illegal_non_completed_transitions_refused(self):
        """Kills mission_transition_validation_disabled: illegal jumps
        that never reach the completion checks must still be refused."""
        m = self.k.missions.create_mission("t", "i", "o")
        mid = m["mission_id"]
        with self.assertRaises(MissionError):
            self.k.missions.transition(mid, "ACTIVE", "skip planning")
        with self.assertRaises(MissionError):
            self.k.missions.transition(mid, "VERIFYING", "skip everything")
        self.k.missions.transition(mid, "CANCELLED", "terminal")
        with self.assertRaises(MissionError):
            self.k.missions.transition(mid, "INTERPRETING",
                                       "resurrect terminal state")

    def test_completion_refused_purely_on_readiness_level(self):
        """Kills mission_completion_readiness_consult_disabled: with
        acceptance, evidence and zero blockers all satisfied, a non-READY
        engine level must alone refuse COMPLETED."""
        m = self.k.missions.create_mission("t", "i", "o")
        mid = m["mission_id"]
        for s in ("INTERPRETING", "PLANNING", "READY", "ACTIVE",
                  "VERIFYING"):
            self.k.missions.transition(mid, s, "r")
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                subject=f"mission:{mid}:completion")
        g = self.k.readiness.define_gate(mid, "unsatisfied mandatory",
                                         True, 1)
        with self.assertRaises(MissionError) as cm:
            self.k.missions.transition(mid, "COMPLETED", "try",
                                       evidence_ids=(self.ev(),))
        self.assertIn("engine says", str(cm.exception))

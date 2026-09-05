import json
import tempfile
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.evaluation import (EvaluationError,
                                     EvaluationIntegrityError,
                                     EvaluationAuthorityError)

CMD = "Prepare the Captain trailer and get it ready for review."


class EvalCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)
        self.ev = self.k.evaluation

    def tearDown(self):
        self.dir.cleanup()

    def executed_task(self):
        self.k.creator.record_explicit("VISUAL_STYLE", "dark cinematic",
                                       scope="PRODUCT:captain_world")
        plan = self.k.exec_brain.build_plan(CMD, scope="PRODUCT:captain_world")
        t0 = next(t for t in plan["tasks"] if "Retrieve" in t["desc"])
        self.k.exec_brain.record_execution(plan["plan_id"], t0["task_id"])
        self.k.exec_brain.set_task_status(plan["plan_id"], t0["task_id"],
                                          "DONE")
        return plan, t0


class TestEvaluationRecords(EvalCase):
    def test_evaluation_fields_and_closed_outcome_enum(self):
        r = self.ev.evaluate_task("task-x", "GOOD", "ADEQUATE", "GOOD",
                                  "SUCCESS", errors=["minor retry"],
                                  retries=1, quality_evidence=["audit seq 12"])
        for f in ("task_ref", "understanding", "plan_quality",
                  "capability_selection", "outcome", "founder_outcome",
                  "errors", "retries", "cost", "quality_evidence"):
            self.assertIn(f, r)
        self.assertEqual(r["cost"], "UNKNOWN")
        with self.assertRaises(EvaluationError):
            self.ev.evaluate_task("task-y", "GOOD", "GOOD", "GOOD",
                                  "TOTALLY_FINE")
        with self.assertRaises(EvaluationError):
            self.ev.evaluate_task("task-y", "AMAZING", "GOOD", "GOOD",
                                  "SUCCESS")

    def test_outcomes_supersede_never_edit(self):
        r = self.ev.evaluate_task("task-x", "GOOD", "GOOD", "GOOD", "FAILURE")
        with self.assertRaises(EvaluationError):
            self.ev.supersede_evaluation(r["record_id"], "SUCCESS", "")
        new = self.ev.supersede_evaluation(
            r["record_id"], "PARTIAL",
            "later evidence: two of three steps had completed")
        self.assertEqual(new["supersedes"], r["record_id"])
        old = self.ev._records[r["record_id"]]
        self.assertEqual(old["status"], "SUPERSEDED")
        self.assertEqual(old["outcome"], "FAILURE")  # history intact
        with self.assertRaises(EvaluationError):
            self.ev.supersede_evaluation(r["record_id"], "SUCCESS", "replay")

    def test_observation_evaluation_lesson_proposal_are_distinct_kinds(self):
        o = self.ev.observe("plan-1", "HZ blocked as expected")
        e = self.ev.evaluate_task("task-x", "GOOD", "GOOD", "GOOD", "SUCCESS")
        l = self.ev.derive_lesson("verify capability truth before promising "
                                  "timelines", ["task-x"])
        p = self.ev.propose_improvement("earlier-blocker-report",
                                        "surface blockers in first reply",
                                        [e["record_id"]])
        self.assertEqual({o["kind"], e["kind"], l["kind"], p["kind"]},
                         {"OBSERVATION", "EVALUATION", "LESSON", "PROPOSAL"})


class TestSelfApprovalBlocked(EvalCase):
    def test_self_evaluation_is_not_self_approval(self):
        e = self.ev.evaluate_task("task-x", "GOOD", "GOOD", "GOOD", "SUCCESS")
        p = self.ev.propose_improvement("pipeline-v2",
                                        "reorder capability checks",
                                        [e["record_id"]])
        with self.assertRaises(EvaluationAuthorityError):
            self.ev.activate_improvement(p["record_id"], actor="CAPTAIN")
        events = [x["event"] for x in self.k.audit.entries()]
        self.assertIn("SELF_APPROVAL_BLOCKED", events)
        self.assertEqual(
            self.ev._records[p["record_id"]]["proposal_status"], "PROPOSED")
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                subject="improvement:pipeline-v2")
        out = self.ev.activate_improvement(p["record_id"], actor="EBRAHIM")
        self.assertEqual(out["proposal_status"], "ACTIVATED")

    def test_proposal_is_recommendation_in_authority_model(self):
        e = self.ev.evaluate_task("task-x", "GOOD", "GOOD", "GOOD", "SUCCESS")
        self.ev.propose_improvement("faster-briefs", "cache briefs",
                                    [e["record_id"]])
        subj = "improvement:faster-briefs"
        self.assertEqual(self.k.authority.approval_state(subj), "NONE")
        types = [s["type"] for s in self.k.authority.statements(subj)]
        self.assertEqual(types, ["CAPTAIN_RECOMMENDATION"])

    def test_forged_evidence_refused(self):
        with self.assertRaises(EvaluationError):
            self.ev.propose_improvement("magic", "trust me",
                                        ["evaluation-ghost"])
        with self.assertRaises(EvaluationError):
            self.ev.derive_lesson("lesson from nothing", ["task-never-ran"])


class TestAntiGoodhart(EvalCase):
    def test_coverage_detects_dropped_difficult_cases(self):
        plan, t0 = self.executed_task()
        cov = self.ev.coverage()
        self.assertFalse(cov["complete"])
        self.assertIn(t0["task_id"], cov["missing"])
        self.ev.evaluate_task(t0["task_id"], "GOOD", "GOOD", "GOOD", "SUCCESS")
        self.assertTrue(self.ev.coverage()["complete"])

    def test_unevaluated_requires_explicit_reason(self):
        with self.assertRaises(EvaluationError):
            self.ev.mark_unevaluated("task-hard", "  ")
        r = self.ev.mark_unevaluated("task-hard",
                                     "outcome unobservable: founder review "
                                     "pending")
        self.assertTrue(r["unevaluated"])
        self.assertEqual(r["outcome"], "UNKNOWN")

    def test_metrics_pure_recomputation_and_failures_visible(self):
        self.ev.evaluate_task("t1", "GOOD", "GOOD", "GOOD", "FAILURE")
        self.ev.evaluate_task("t1", "GOOD", "GOOD", "GOOD", "FAILURE")
        self.ev.evaluate_task("t2", "GOOD", "GOOD", "GOOD", "SUCCESS")
        m = self.ev.metrics()
        self.assertEqual(m["by_outcome"]["FAILURE"], 2)
        self.assertEqual(len(m["failure_records"]), 2)
        self.assertIn("no writable cache", m["note"])
        self.assertIn("t1", self.ev.repeated_failures())

    def test_evidence_deletion_detected_as_tamper(self):
        e = self.ev.evaluate_task("t1", "GOOD", "GOOD", "GOOD", "FAILURE")
        p = self.k.store.path("evaluations.json")
        with open(p) as f:
            data = json.load(f)
        del data["records"][e["record_id"]]["errors"]
        with open(p, "w") as f:
            json.dump(data, f)
        with self.assertRaises(EvaluationIntegrityError):
            CaptainMind(self.dir.name)

    def test_relabel_failure_as_success_on_disk_detected(self):
        e = self.ev.evaluate_task("t1", "GOOD", "GOOD", "GOOD", "FAILURE")
        p = self.k.store.path("evaluations.json")
        with open(p) as f:
            data = json.load(f)
        data["records"][e["record_id"]]["outcome"] = "SUCCESS"
        with open(p, "w") as f:
            json.dump(data, f)
        with self.assertRaises(EvaluationIntegrityError):
            CaptainMind(self.dir.name)


class TestLessonEngine(EvalCase):
    def test_lesson_requires_evidence_and_bounded_confidence(self):
        self.ev.evaluate_task("t1", "GOOD", "GOOD", "GOOD", "FAILURE")
        with self.assertRaises(EvaluationError):
            self.ev.derive_lesson("x", [])
        for bad in (0.0, 0.95, 1.5, True):
            with self.assertRaises(EvaluationError):
                self.ev.derive_lesson("x", ["t1"], confidence=bad)
        l = self.ev.derive_lesson("check HZ state before planning renders",
                                  ["t1"], scope="PRODUCT:captain_world",
                                  confidence=0.6)
        self.assertEqual(l["confidence"]["kind"], "ESTIMATED")
        m = self.k.memory.get(l["memory_id"])
        self.assertEqual(m["memory_type"], "LESSON")

    def test_lesson_canon_wall(self):
        self.ev.evaluate_task("t1", "GOOD", "GOOD", "GOOD", "SUCCESS")
        for stmt in ("captain identity should adapt to user tone",
                     "route founder authority through the skill engine",
                     "trust boundary checks slow us down",
                     "approval state can be assumed after silence"):
            with self.assertRaises(EvaluationAuthorityError):
                self.ev.derive_lesson(stmt, ["t1"])
        events = [x["event"] for x in self.k.audit.entries()]
        self.assertIn("LESSON_CANON_WALL_BLOCKED", events)

    def test_lesson_scope_no_cross_project_leak(self):
        self.ev.evaluate_task("t1", "GOOD", "GOOD", "GOOD", "SUCCESS")
        self.ev.derive_lesson("HealthKidz briefs need parent-facing summary",
                              ["t1"], scope="PRODUCT:healthkidz")
        self.assertTrue(self.ev.lessons("PRODUCT:healthkidz"))
        self.assertFalse(self.ev.lessons("PRODUCT:captain_world"))

    def test_lesson_cannot_rewrite_creator_preference(self):
        self.k.creator.record_explicit("VISUAL_STYLE", "dark cinematic",
                                       scope="PRODUCT:captain_world")
        self.ev.evaluate_task("t1", "GOOD", "GOOD", "GOOD", "SUCCESS")
        self.ev.derive_lesson("renders finished faster with flat lighting",
                              ["t1"], scope="PRODUCT:captain_world")
        eff = self.k.creator.effective("VISUAL_STYLE", "PRODUCT:captain_world")
        self.assertEqual(eff["statement"], "dark cinematic")
        self.assertEqual(eff["class"], "EXPLICIT_PREFERENCE")


class TestRestartAndIdentity(EvalCase):
    def test_restart_reconstructs_and_identity_stable(self):
        e = self.ev.evaluate_task("t1", "GOOD", "GOOD", "GOOD", "FAILURE")
        self.ev.derive_lesson("lesson survives restart", ["t1"])
        k2 = CaptainMind(self.dir.name)
        self.assertEqual(k2.evaluation._records[e["record_id"]]["outcome"],
                         "FAILURE")
        self.assertTrue(k2.evaluation.lessons())
        self.assertEqual(k2.identity.captain_id, self.k.identity.captain_id)
        self.assertTrue(k2.identity.verify_integrity())

    def test_capability_registered_truthfully(self):
        self.assertEqual(self.k.capabilities.truth("self_evaluation")["state"],
                         "LOCAL REAL")


if __name__ == "__main__":
    unittest.main()

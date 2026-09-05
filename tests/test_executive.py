import json
import tempfile
import time
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.executive import (ExecutiveError, ExecutionRefused,
                                    PlanIntegrityError)
from captain_mind.memory import _record_hash

CMD = "Prepare the Captain trailer and get it ready for review."


class ExecCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)
        self.k.creator.record_explicit("VISUAL_STYLE",
                                       "dark cinematic premium presentation",
                                       scope="PRODUCT:captain_world")
        self.k.creator.record_explicit("VISUAL_STYLE",
                                       "warm ivory / fresh green presentation",
                                       scope="PRODUCT:healthkidz")

    def tearDown(self):
        self.dir.cleanup()

    def trailer_plan(self, scope="PRODUCT:captain_world"):
        return self.k.exec_brain.build_plan(CMD, scope=scope)

    def task_by_desc(self, plan, frag):
        return next(t for t in plan["tasks"] if frag.lower() in t["desc"].lower())


class TestExecutiveDemo(ExecCase):
    def test_demo_plan_uses_creator_prefs_and_blocks_hz_truthfully(self):
        plan = self.trailer_plan()
        self.assertIn("dark cinematic", plan["creator_preference_used"])
        hz = self.task_by_desc(plan, "Hollywood Zero")
        self.assertEqual(hz["status"], "BLOCKED")
        self.assertEqual(hz["capability_state"], "NOT CONNECTED")
        self.assertIn("NOT CONNECTED", hz["blocker"]["reason"])
        review = self.task_by_desc(plan, "review")
        self.assertEqual(review["status"], "NEEDS_EBRAHIM")
        self.assertIn("trailer_review_signoff", plan["approvals_required"])
        local_ready = [t for t in plan["tasks"] if t["status"] == "READY"]
        self.assertTrue(local_ready)
        events = [e["event"] for e in self.k.audit.entries()]
        for ev in ("PLAN_BUILT", "AUTHORITY_STATEMENT"):
            self.assertIn(ev, events)
        self.assertEqual(self.k.audit.verify_chain(), len(self.k.audit.entries()))

    def test_cross_project_preference_never_leaks(self):
        cw = self.trailer_plan("PRODUCT:captain_world")
        hk = self.trailer_plan("PRODUCT:healthkidz")
        self.assertIn("dark cinematic", cw["creator_preference_used"])
        self.assertIn("warm ivory", hk["creator_preference_used"])
        self.assertNotIn("warm ivory", cw["creator_preference_used"])

    def test_situation_buckets(self):
        plan = self.trailer_plan()
        t0 = self.task_by_desc(plan, "Retrieve creator")
        self.k.exec_brain.record_execution(plan["plan_id"], t0["task_id"])
        self.k.exec_brain.set_task_status(plan["plan_id"], t0["task_id"], "DONE")
        s = self.k.exec_brain.situation(plan["plan_id"])
        self.assertTrue(s["DONE"])
        self.assertTrue(s["NEXT"])
        self.assertTrue(s["BLOCKED"])
        self.assertTrue(s["NEEDS_EBRAHIM"])

    def test_no_fake_trailer_capability_fabrication_refused(self):
        from captain_mind.capability import UnknownCapability
        with self.assertRaises(UnknownCapability):
            self.k.capabilities.truth("trailer_magic")
        # plans cannot be built from unregistered capabilities:
        orig = self.k.exec_brain._goal_and_tasks
        def fake(text, scope):
            g, t, r = orig(text, scope)
            t[0]["capability"] = "unregistered_super_power"
            return g, t, r
        self.k.exec_brain._goal_and_tasks = fake
        with self.assertRaises(ExecutionRefused):
            self.trailer_plan()


class TestApprovalBoundary(ExecCase):
    def test_i_like_it_is_not_publish_approved(self):
        plan = self.trailer_plan()
        review = self.task_by_desc(plan, "review")
        # complete all dependencies
        for frag in ("Retrieve creator", "beat sheet", "shot list"):
            t = self.task_by_desc(plan, frag)
            self.k.exec_brain.record_execution(plan["plan_id"], t["task_id"])
            self.k.exec_brain.set_task_status(plan["plan_id"], t["task_id"], "DONE")
        # HZ task stays blocked; force-check review path directly:
        self.k.authority.record("EBRAHIM", "EBRAHIM_PREFERENCE",
                                subject="trailer_review_signoff",
                                detail="I like it")
        chk = self.k.exec_brain.execution_eligibility(plan["plan_id"],
                                                      review["task_id"])
        self.assertFalse(chk["eligible"])
        self.assertTrue(any("not approval" in r for r in chk["reasons"]))

    def test_explicit_approval_then_revocation_stops_execution(self):
        plan = self.k.exec_brain.build_plan("plan the weekly review")
        # attach an approval requirement synthetically via trailer plan instead:
        plan = self.trailer_plan()
        review = self.task_by_desc(plan, "review")
        for frag in ("Retrieve creator", "beat sheet", "shot list"):
            t = self.task_by_desc(plan, frag)
            self.k.exec_brain.record_execution(plan["plan_id"], t["task_id"])
            self.k.exec_brain.set_task_status(plan["plan_id"], t["task_id"], "DONE")
        hz = self.task_by_desc(plan, "Hollywood Zero")
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                subject="trailer_review_signoff")
        chk = self.k.exec_brain.execution_eligibility(plan["plan_id"],
                                                      review["task_id"])
        # still blocked by HZ dependency — dependency bypass impossible
        self.assertFalse(chk["eligible"])
        self.assertTrue(any("dependency" in r for r in chk["reasons"]))
        self.k.exec_brain.set_task_status(plan["plan_id"], hz["task_id"], "DONE")
        self.assertTrue(self.k.exec_brain.execution_eligibility(
            plan["plan_id"], review["task_id"])["eligible"])
        self.k.authority.record("EBRAHIM", "EBRAHIM_REVOCATION",
                                subject="trailer_review_signoff")
        chk2 = self.k.exec_brain.execution_eligibility(plan["plan_id"],
                                                       review["task_id"])
        self.assertFalse(chk2["eligible"])
        self.assertTrue(any("REVOKED" in r for r in chk2["reasons"]))

    def test_captain_cannot_build_or_self_approve(self):
        with self.assertRaises(ExecutiveError):
            self.k.exec_brain.build_plan("secret plan", actor="CAPTAIN")
        from captain_mind.authority import AuthorityViolation
        with self.assertRaises(AuthorityViolation):
            self.k.authority.record("CAPTAIN", "EBRAHIM_APPROVAL",
                                    subject="trailer_review_signoff")


class TestEligibilityAttacks(ExecCase):
    def test_dependency_bypass_impossible(self):
        plan = self.trailer_plan()
        beat = self.task_by_desc(plan, "beat sheet")
        chk = self.k.exec_brain.execution_eligibility(plan["plan_id"],
                                                      beat["task_id"])
        self.assertFalse(chk["eligible"])
        self.assertTrue(any("dependency" in r for r in chk["reasons"]))
        with self.assertRaises(ExecutionRefused):
            self.k.exec_brain.record_execution(plan["plan_id"], beat["task_id"])

    def test_blocker_bypass_impossible(self):
        plan = self.trailer_plan()
        hz = self.task_by_desc(plan, "Hollywood Zero")
        for frag in ("Retrieve creator", "beat sheet", "shot list"):
            t = self.task_by_desc(plan, frag)
            self.k.exec_brain.record_execution(plan["plan_id"], t["task_id"])
            self.k.exec_brain.set_task_status(plan["plan_id"], t["task_id"], "DONE")
        chk = self.k.exec_brain.execution_eligibility(plan["plan_id"],
                                                      hz["task_id"])
        self.assertFalse(chk["eligible"])
        self.assertTrue(any("NOT CONNECTED" in r for r in chk["reasons"]))

    def test_duplicate_execution_and_replay_refused(self):
        plan = self.trailer_plan()
        t0 = self.task_by_desc(plan, "Retrieve creator")
        self.k.exec_brain.record_execution(plan["plan_id"], t0["task_id"])
        with self.assertRaises(ExecutionRefused):
            self.k.exec_brain.record_execution(plan["plan_id"], t0["task_id"])
        k2 = CaptainMind(self.dir.name)  # replay across restart
        with self.assertRaises(ExecutionRefused):
            k2.exec_brain.record_execution(plan["plan_id"], t0["task_id"])

    def test_stale_cancelled_superseded_plans_never_execute(self):
        p1 = self.trailer_plan()
        t0 = self.task_by_desc(p1, "Retrieve creator")
        self.k.exec_brain.mark_stale(p1["plan_id"], "capability states changed")
        self.assertFalse(self.k.exec_brain.execution_eligibility(
            p1["plan_id"], t0["task_id"])["eligible"])
        p2 = self.trailer_plan()
        self.k.exec_brain.cancel(p2["plan_id"])
        t = p2["tasks"][0]
        self.assertFalse(self.k.exec_brain.execution_eligibility(
            p2["plan_id"], t["task_id"])["eligible"])
        p3 = self.trailer_plan()
        new = self.k.exec_brain.replan(p3["plan_id"])
        self.assertEqual(new["version"], 2)
        self.assertEqual(new["supersedes"], p3["plan_id"])
        self.assertFalse(self.k.exec_brain.execution_eligibility(
            p3["plan_id"], p3["tasks"][0]["task_id"])["eligible"])

    def test_partial_failure_blocks_dependents(self):
        plan = self.trailer_plan()
        t0 = self.task_by_desc(plan, "Retrieve creator")
        self.k.exec_brain.record_execution(plan["plan_id"], t0["task_id"])
        self.k.exec_brain.set_task_status(plan["plan_id"], t0["task_id"],
                                          "FAILED")
        beat = self.task_by_desc(plan, "beat sheet")
        chk = self.k.exec_brain.execution_eligibility(plan["plan_id"],
                                                      beat["task_id"])
        self.assertFalse(chk["eligible"])
        chk0 = self.k.exec_brain.execution_eligibility(plan["plan_id"],
                                                       t0["task_id"])
        self.assertFalse(chk0["eligible"])
        self.assertTrue(any("FAILED" in r for r in chk0["reasons"]))


class TestPriorityAndIntegrity(ExecCase):
    def test_priority_is_deterministic_and_explainable(self):
        p1 = self.trailer_plan()
        p2 = self.trailer_plan()
        order1 = [self.k.exec_brain.get_plan(p1["plan_id"])["tasks"][i]["desc"]
                  for i in range(len(p1["tasks"]))]
        by_id_1 = {t["task_id"]: t["desc"] for t in p1["tasks"]}
        by_id_2 = {t["task_id"]: t["desc"] for t in p2["tasks"]}
        self.assertEqual([by_id_1[t] for t in p1["priority_order"]],
                         [by_id_2[t] for t in p2["priority_order"]])
        self.assertIn("founder_priority desc", p1["priority_factors"])
        # review (founder_priority 3) outranks everything
        self.assertIn("review", by_id_1[p1["priority_order"][0]].lower())

    def test_plan_tamper_detected_on_fresh_boot(self):
        plan = self.trailer_plan()
        p = self.k.store.path("plans.json")
        with open(p) as f:
            data = json.load(f)
        data["plans"][plan["plan_id"]]["tasks"][0]["status"] = "DONE"
        with open(p, "w") as f:
            json.dump(data, f)
        with self.assertRaises(PlanIntegrityError):
            CaptainMind(self.dir.name)

    def test_restart_reconstruction_exact(self):
        plan = self.trailer_plan()
        t0 = self.task_by_desc(plan, "Retrieve creator")
        self.k.exec_brain.record_execution(plan["plan_id"], t0["task_id"])
        self.k.exec_brain.set_task_status(plan["plan_id"], t0["task_id"], "DONE")
        k2 = CaptainMind(self.dir.name)
        p2 = k2.exec_brain.get_plan(plan["plan_id"])
        self.assertEqual(
            next(t for t in p2["tasks"] if t["task_id"] == t0["task_id"])["status"],
            "DONE")
        s = k2.exec_brain.situation(plan["plan_id"])
        self.assertTrue(s["DONE"] and s["BLOCKED"])
        self.assertEqual(k2.identity.captain_id, self.k.identity.captain_id)

    def test_planning_is_not_execution(self):
        before = len(self.k.exec_brain._executed)
        self.trailer_plan()
        self.assertEqual(len(self.k.exec_brain._executed), before)


if __name__ == "__main__":
    unittest.main()

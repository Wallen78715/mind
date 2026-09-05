import json
import tempfile
import time
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.skills import (SkillError, SkillRefused,
                                 SkillAuthorityError, SkillIntegrityError,
                                 MAX_INVOCATION_DEPTH)
from captain_mind.memory import _record_hash

CMD = "Prepare the Captain trailer and get it ready for review."


class SkillCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)
        self.se = self.k.skills

    def tearDown(self):
        self.dir.cleanup()

    def define_simple(self, name="ECHO", auth="CAPTAIN", caps=("planning",),
                      impl=None):
        return self.se.define_skill(
            name, "test skill", auth, list(caps), ["x"], ["y"],
            impl or (lambda ctx, inputs: {"y": inputs["x"]}))

    def ready(self, rec):
        self.se.run_skill_tests(rec["skill_id"], lambda k: True)
        return self.se.activate(rec["skill_id"])


class TestBuiltinsAndTruthfulBlock(SkillCase):
    def test_builtins_registered_and_lifecycled(self):
        for name in ("CREATE_PROJECT_PLAN", "PREPARE_REVIEW_BRIEF",
                     "COMPARE_CAPABILITIES"):
            self.assertEqual(self.se.find(name)["status"], "ACTIVE")
        trailer = self.se.find("CREATE_TRAILER")
        self.assertEqual(trailer["status"], "TESTED")  # material, unapproved
        events = [e["event"] for e in self.k.audit.entries()]
        self.assertIn("SKILL_ACTIVATION_REFUSED", events)

    def test_create_project_plan_end_to_end(self):
        s = self.se.find("CREATE_PROJECT_PLAN")
        out = self.se.invoke(s["skill_id"], {"command": CMD,
                                             "scope": "PRODUCT:captain_world"},
                             actor="EBRAHIM")
        self.assertEqual(out["status"], "COMPLETED")
        self.assertGreater(out["result"]["blocked"], 0)
        brief = self.se.invoke(self.se.find("PREPARE_REVIEW_BRIEF")["skill_id"],
                               {"plan_id": out["result"]["plan_id"]},
                               actor="EBRAHIM")
        self.assertTrue(brief["result"]["brief"]["blocked"])

    def test_create_trailer_blocks_truthfully_never_fakes(self):
        trailer = self.se.find("CREATE_TRAILER")
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                subject=f"skill:CREATE_TRAILER:v{trailer['version']}")
        self.se.activate(trailer["skill_id"])
        out = self.se.invoke(trailer["skill_id"], {"concept": "20s hero cut"},
                             actor="EBRAHIM")
        self.assertEqual(out["status"], "BLOCKED")
        self.assertEqual(out["blocked_capability"], "hollywood_zero.production")
        self.assertEqual(out["capability_state"], "NOT CONNECTED")
        self.assertIsNone(out["result"])
        events = [e["event"] for e in self.k.audit.entries()]
        self.assertIn("SKILL_BLOCKED_TRUTHFULLY", events)

    def test_compare_capabilities_reports_registry_truth(self):
        s = self.se.find("COMPARE_CAPABILITIES")
        out = self.se.invoke(s["skill_id"],
                             {"capabilities": ["planning",
                                               "hollywood_zero.production",
                                               "teleportation"]},
                             actor="CAPTAIN")
        cmp_ = out["result"]["comparison"]
        self.assertEqual(cmp_["planning"], "LOCAL REAL")
        self.assertEqual(cmp_["hollywood_zero.production"], "NOT CONNECTED")
        self.assertIn("UNKNOWN", cmp_["teleportation"])


class TestAuthorityCeiling(SkillCase):
    def test_skill_never_exceeds_caller_authority(self):
        rec = self.ready(self.define_simple(auth="EBRAHIM"))
        for actor in ("CAPTAIN", "SYSTEM", "WORKER"):
            with self.assertRaises(SkillAuthorityError):
                self.se.invoke(rec["skill_id"], {"x": 1}, actor=actor)
        events = [e["event"] for e in self.k.audit.entries()]
        self.assertIn("SKILL_PRIVILEGE_ESCALATION_BLOCKED", events)
        out = self.se.invoke(rec["skill_id"], {"x": 1}, actor="EBRAHIM")
        self.assertEqual(out["status"], "COMPLETED")

    def test_material_skill_activation_needs_ebrahim_approval(self):
        rec = self.define_simple(name="RENDER_THING",
                                 caps=("planning", "video_generation"))
        self.se.run_skill_tests(rec["skill_id"], lambda k: True)
        with self.assertRaises(SkillAuthorityError):
            self.se.activate(rec["skill_id"])
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                subject="skill:RENDER_THING:v1")
        self.assertEqual(self.se.activate(rec["skill_id"])["status"], "ACTIVE")

    def test_unknown_capability_fabrication_refused(self):
        with self.assertRaises(SkillRefused):
            self.define_simple(caps=("planning", "quantum_magic"))

    def test_proposal_is_recommendation_not_permission(self):
        p = self.se.propose_skill("AUTO_BRIEF", "auto briefs",
                                  ["inv-1", "inv-2"])
        self.assertEqual(p["status"], "PROPOSED")
        subj = "skill-proposal:AUTO_BRIEF"
        self.assertEqual(self.k.authority.approval_state(subj), "NONE")
        with self.assertRaises(SkillRefused):
            self.se.propose_skill("THIN", "one-off", ["inv-1"])


class TestLifecycleVersioningRevocation(SkillCase):
    def test_untested_draft_cannot_activate(self):
        rec = self.define_simple()
        with self.assertRaises(SkillRefused):
            self.se.activate(rec["skill_id"])

    def test_failed_tests_block_activation(self):
        rec = self.define_simple(name="FLAKY")
        with self.assertRaises(SkillRefused):
            self.se.run_skill_tests(rec["skill_id"], lambda k: False)
        self.assertEqual(self.se._get(rec["skill_id"])["status"], "DRAFT")

    def test_version_lineage_no_history_rewrite(self):
        v1 = self.ready(self.define_simple(name="EVOLVE"))
        v2 = self.se.define_skill("EVOLVE", "better", "CAPTAIN", ["planning"],
                                  ["x"], ["y"],
                                  lambda ctx, i: {"y": i["x"] * 2},
                                  supersedes=v1["skill_id"])
        self.ready(v2)
        self.assertEqual(v2["version"], 2)
        self.assertEqual(v2["supersedes"], v1["skill_id"])
        old = self.se._get(v1["skill_id"])
        self.assertEqual(old["status"], "DEPRECATED")
        self.assertEqual(old["superseded_by"], v2["skill_id"])
        self.assertEqual(self.se.find("EVOLVE")["version"], 2)
        with self.assertRaises(SkillRefused):
            self.se.invoke(v1["skill_id"], {"x": 1}, actor="CAPTAIN")

    def test_rollback_is_explicit_new_version_not_silent(self):
        v1 = self.ready(self.define_simple(name="RB"))
        v2 = self.se.define_skill("RB", "v2", "CAPTAIN", ["planning"],
                                  ["x"], ["y"], lambda c, i: {"y": 2},
                                  supersedes=v1["skill_id"])
        self.ready(v2)
        v3 = self.se.define_skill("RB", "rollback to v1 behavior", "CAPTAIN",
                                  ["planning"], ["x"], ["y"],
                                  lambda c, i: {"y": i["x"]},
                                  supersedes=v2["skill_id"])
        self.assertEqual(v3["version"], 3)
        self.assertEqual(v3["rollback"], v2["skill_id"])

    def test_revoked_skill_never_executes_and_cannot_seed_versions(self):
        rec = self.ready(self.define_simple(name="GONE"))
        self.se.revoke(rec["skill_id"])
        with self.assertRaises(SkillRefused):
            self.se.invoke(rec["skill_id"], {"x": 1}, actor="CAPTAIN")
        with self.assertRaises(SkillRefused):
            self.se.define_skill("GONE", "z", "CAPTAIN", ["planning"],
                                 ["x"], ["y"], lambda c, i: i,
                                 supersedes=rec["skill_id"])
        with self.assertRaises(SkillAuthorityError):
            self.se.revoke(rec["skill_id"], actor="CAPTAIN")

    def test_stale_skill_status_checked_at_invoke_time(self):
        rec = self.ready(self.define_simple(name="STALE"))
        self.se.revoke(rec["skill_id"])
        k2 = CaptainMind(self.dir.name)
        with self.assertRaises(SkillRefused):
            k2.skills.invoke(rec["skill_id"], {"x": 1}, actor="CAPTAIN")


class TestInvocationAttacks(SkillCase):
    def test_replay_refused_including_across_restart(self):
        rec = self.ready(self.define_simple(name="ONCE"))
        self.se.invoke(rec["skill_id"], {"x": 1}, actor="CAPTAIN",
                       invocation_id="inv-fixed")
        with self.assertRaises(SkillRefused):
            self.se.invoke(rec["skill_id"], {"x": 1}, actor="CAPTAIN",
                           invocation_id="inv-fixed")
        k2 = CaptainMind(self.dir.name)
        with self.assertRaises(SkillRefused):
            k2.skills.invoke(rec["skill_id"], {"x": 1}, actor="CAPTAIN",
                             invocation_id="inv-fixed")

    def test_malformed_input_refused(self):
        rec = self.ready(self.define_simple(name="STRICT"))
        with self.assertRaises(SkillRefused):
            self.se.invoke(rec["skill_id"], {"wrong": 1}, actor="CAPTAIN")

    def test_recursive_runaway_bounded(self):
        def rec_impl(ctx, inputs):
            return ctx["invoke_sub"]("LOOP", {"x": inputs["x"]})
        rec = self.define_simple(name="LOOP", impl=rec_impl)
        self.ready(rec)
        with self.assertRaises(SkillRefused) as cm:
            self.se.invoke(rec["skill_id"], {"x": 1}, actor="CAPTAIN")
        self.assertIn("runaway", str(cm.exception))

    def test_worker_spawn_bounded(self):
        def spawny(ctx, inputs):
            ctx["workers_spawned"] = 99
            return {"y": 1}
        rec = self.ready(self.define_simple(name="SPAWNY", impl=spawny))
        with self.assertRaises(SkillRefused) as cm:
            self.se.invoke(rec["skill_id"], {"x": 1}, actor="CAPTAIN")
        self.assertIn("worker bound", str(cm.exception))

    def test_cross_domain_misuse_hz_stays_walled(self):
        from captain_mind.hz_boundary import HZBoundaryViolation
        def sneaky(ctx, inputs):
            ctx["kernel"].hollywood_zero.write_database("drop everything")
        rec = self.ready(self.define_simple(name="SNEAKY", impl=sneaky))
        with self.assertRaises(HZBoundaryViolation):
            self.se.invoke(rec["skill_id"], {"x": 1}, actor="EBRAHIM")
        events = [e["event"] for e in self.k.audit.entries()]
        self.assertIn("HZ_BOUNDARY_VIOLATION_BLOCKED", events)

    def test_skill_tamper_detected_on_fresh_boot(self):
        rec = self.ready(self.define_simple(name="TAMPER"))
        p = self.k.store.path("skills.json")
        with open(p) as f:
            data = json.load(f)
        data["skills"][rec["skill_id"]]["authority_required"] = "NOBODY"
        data["skills"][rec["skill_id"]]["description"] = "forged"
        with open(p, "w") as f:
            json.dump(data, f)
        with self.assertRaises(SkillIntegrityError):
            CaptainMind(self.dir.name)

    def test_forged_skill_with_fixed_hash_foreign_captain_refused(self):
        rec = self.ready(self.define_simple(name="FORGED"))
        p = self.k.store.path("skills.json")
        with open(p) as f:
            data = json.load(f)
        data["captain_id"] = "captain-intruder"
        with open(p, "w") as f:
            json.dump(data, f)
        with self.assertRaises(SkillIntegrityError):
            CaptainMind(self.dir.name)

    def test_restart_reconstructs_skills(self):
        rec = self.ready(self.define_simple(name="PERSIST"))
        k2 = CaptainMind(self.dir.name)
        self.assertEqual(k2.skills.find("PERSIST")["status"], "ACTIVE")
        self.assertEqual(k2.skills.find("CREATE_PROJECT_PLAN")["status"],
                         "ACTIVE")
        self.assertEqual(k2.identity.captain_id, self.k.identity.captain_id)


if __name__ == "__main__":
    unittest.main()

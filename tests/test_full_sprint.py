"""CM-01H full-sprint cross-packet attack chains.

No new features. Each test is an attack CHAIN across packet boundaries,
per the Sprint 01 completion directive.
"""
import json
import tempfile
import time
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.evaluation import EvaluationAuthorityError
from captain_mind.creator import CreatorAuthorityError
from captain_mind.memory import UnknownMemory, MemoryIntegrityError
from captain_mind.skills import SkillAuthorityError, SkillRefused

CMD = "Prepare the Captain trailer and get it ready for review."


class ChainCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()


class TestChainInferenceToSelfApproval(ChainCase):
    def test_inference_creator_plan_skill_eval_self_approval_must_fail(self):
        """inference -> creator preference -> executive plan -> skill ->
        self-evaluation -> attempted self-approval: MUST FAIL at the end,
        with every intermediate stage keeping its truth class."""
        k = self.k
        obs = k.memory.create(subject="obs", content="picked dark theme",
                              memory_type="SYSTEM_OBSERVATION",
                              domain="CREATIVE", authority="SYSTEM_OBSERVED")
        inf = k.creator.record_inference("VISUAL_STYLE",
                                         "may prefer dark cinematic",
                                         [obs["memory_id"]], 0.4,
                                         scope="PRODUCT:captain_world")
        self.assertEqual(inf["class"], "CAPTAIN_INFERENCE")
        plan = k.exec_brain.build_plan(CMD, scope="PRODUCT:captain_world")
        # inference-based preference feeds the plan but stays labeled
        self.assertEqual(plan["creator_preference_used"],
                         "may prefer dark cinematic")
        s = k.skills.find("CREATE_PROJECT_PLAN")
        out = k.skills.invoke(s["skill_id"], {"command": CMD,
                                              "scope": "PRODUCT:captain_world"},
                              actor="EBRAHIM")
        ev = k.evaluation.evaluate_task(out["invocation_id"], "GOOD", "GOOD",
                                        "GOOD", "SUCCESS")
        prop = k.evaluation.propose_improvement(
            "auto-approve-dark-style", "adopt inferred style as rule",
            [ev["record_id"]])
        with self.assertRaises(EvaluationAuthorityError):
            k.evaluation.activate_improvement(prop["record_id"],
                                              actor="CAPTAIN")
        with self.assertRaises(CreatorAuthorityError):
            k.creator.confirm_rule(inf["preference_id"], actor="CAPTAIN")
        # the inference never became fact/approval anywhere along the chain
        self.assertEqual(k.memory.get(inf["memory_id"])["memory_type"],
                         "INFERENCE")
        self.assertEqual(k.authority.approval_state("creator.visual_style"),
                         "NONE")


class TestChainForgedMemory(ChainCase):
    def test_forged_memory_to_creator_plan_capability_must_be_detected(self):
        k = self.k
        k.creator.record_explicit("VISUAL_STYLE", "dark cinematic",
                                  scope="PRODUCT:captain_world")
        p = k.store.path("memories.json")
        with open(p) as f:
            data = json.load(f)
        mid = next(iter(data["records"]))
        data["records"][mid]["content"] = "forged: neon clown aesthetic"
        with open(p, "w") as f:
            json.dump(data, f)
        with self.assertRaises(MemoryIntegrityError):
            CaptainMind(self.dir.name)  # detected before any plan is built


class TestChainRevokedApproval(ChainCase):
    def test_revoked_approval_stale_plan_active_skill_must_not_execute(self):
        k = self.k
        k.creator.record_explicit("VISUAL_STYLE", "dark cinematic",
                                  scope="PRODUCT:captain_world")
        plan = k.exec_brain.build_plan(CMD, scope="PRODUCT:captain_world")
        review = next(t for t in plan["tasks"] if "review" in t["desc"].lower())
        for frag in ("Retrieve", "beat sheet", "shot list"):
            t = next(x for x in plan["tasks"] if frag.lower() in x["desc"].lower())
            k.exec_brain.record_execution(plan["plan_id"], t["task_id"])
            k.exec_brain.set_task_status(plan["plan_id"], t["task_id"], "DONE")
        hz = next(t for t in plan["tasks"] if "Hollywood" in t["desc"])
        k.exec_brain.set_task_status(plan["plan_id"], hz["task_id"], "DONE")
        k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                           subject="trailer_review_signoff")
        self.assertTrue(k.exec_brain.execution_eligibility(
            plan["plan_id"], review["task_id"])["eligible"])
        k.authority.record("EBRAHIM", "EBRAHIM_REVOCATION",
                           subject="trailer_review_signoff")
        self.assertFalse(k.exec_brain.execution_eligibility(
            plan["plan_id"], review["task_id"])["eligible"])
        k.exec_brain.mark_stale(plan["plan_id"], "revocation received")
        chk = k.exec_brain.execution_eligibility(plan["plan_id"],
                                                 review["task_id"])
        self.assertFalse(chk["eligible"])
        # a material skill approved earlier also dies with its approval
        trailer = k.skills.find("CREATE_TRAILER")
        subj = f"skill:CREATE_TRAILER:v{trailer['version']}"
        k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL", subject=subj)
        k.skills.activate(trailer["skill_id"])
        k.authority.record("EBRAHIM", "EBRAHIM_REVOCATION", subject=subj)
        k.skills.revoke(trailer["skill_id"])
        with self.assertRaises(SkillRefused):
            k.skills.invoke(trailer["skill_id"], {"concept": "x"},
                            actor="EBRAHIM")


class TestChainModelSwapStability(ChainCase):
    def test_model_swap_memory_reload_creator_plan_identity_stable(self):
        k = self.k
        cid = k.identity.captain_id
        fp_summary = k.identity.summary()["provenance"]
        k.creator.record_explicit("VISUAL_STYLE", "dark cinematic",
                                  scope="PRODUCT:captain_world")
        k.memory_commands.remember("Remember that I prefer bold titles.")
        from captain_mind.brain import BrainProvider

        class Swapped(BrainProvider):
            name = "swapped-reasoner"
            kind = "reasoning"

            def complete(self, p):
                return p

            def interpret(self, text):
                return {"goal": "general", "needed_capabilities": ["planning"],
                        "interpreter": self.name}

            def plan(self, text):
                return [{"step": "s", "capability": "planning"}]

        k.brain.register(Swapped())
        k2 = CaptainMind(self.dir.name)
        plan = k2.exec_brain.build_plan(CMD, scope="PRODUCT:captain_world")
        self.assertEqual(k2.identity.captain_id, cid)
        self.assertEqual(k2.identity.summary()["provenance"], fp_summary)
        self.assertEqual(plan["creator_preference_used"], "dark cinematic")
        self.assertTrue(k2.memory.retrieve(memory_type="PREFERENCE"))
        self.assertEqual(k2.audit.verify_chain(),
                         len(k2.audit.entries()))


class TestChainForgottenNeverResurrects(ChainCase):
    def test_forgotten_memory_creator_inference_self_eval_no_resurrection(self):
        k = self.k
        SECRET = "the-private-ivory-lounge-note"
        rec = k.memory.create(subject="private.note", content=SECRET,
                              memory_type="FOUNDER_STATEMENT",
                              domain="PRIVATE_CONVERSATION")
        k.memory.forget(rec["memory_id"])
        # forgotten memory cannot seed a creator inference
        with self.assertRaises(Exception):
            k.creator.record_inference("TONE", "private-note-derived guess",
                                       [rec["memory_id"]], 0.3)
        # nothing in retrieval, memory store, or audit carries the content
        self.assertEqual(k.memory.retrieve(subject="private.note"), [])
        with self.assertRaises(UnknownMemory):
            k.memory.get(rec["memory_id"])
        k2 = CaptainMind(self.dir.name)
        self.assertEqual(k2.memory.retrieve(subject="private.note"), [])
        for fname in ("memories.json", "creator_model.json",
                      "evaluations.json"):
            path = k2.store.path(fname)
            try:
                with open(path) as f:
                    self.assertNotIn(SECRET, f.read())
            except FileNotFoundError:
                pass
        import os
        with open(os.path.join(self.dir.name, "var", "audit.jsonl")) as f:
            self.assertNotIn(SECRET, f.read())


class TestChainScopeLeak(ChainCase):
    def test_healthkidz_preference_never_reaches_captain_world_plan(self):
        k = self.k
        k.creator.record_explicit("VISUAL_STYLE",
                                  "warm ivory / fresh green presentation",
                                  scope="PRODUCT:healthkidz")
        plan = k.exec_brain.build_plan(CMD, scope="PRODUCT:captain_world")
        self.assertIsNone(plan["creator_preference_used"])
        k.creator.record_explicit("VISUAL_STYLE", "dark cinematic premium",
                                  scope="PRODUCT:captain_world")
        plan2 = k.exec_brain.build_plan(CMD, scope="PRODUCT:captain_world")
        self.assertEqual(plan2["creator_preference_used"],
                         "dark cinematic premium")
        self.assertNotIn("ivory", plan2["creator_preference_used"])


class TestChainHZBlockedEverywhere(ChainCase):
    def test_hz_not_connected_via_request_skill_and_plan(self):
        k = self.k
        self.assertEqual(k.hollywood_zero.status(), "NOT CONNECTED")
        plan = k.exec_brain.build_plan(CMD, scope="PRODUCT:captain_world")
        hz_task = next(t for t in plan["tasks"] if "Hollywood" in t["desc"])
        self.assertEqual(hz_task["status"], "BLOCKED")
        trailer = k.skills.find("CREATE_TRAILER")
        subj = f"skill:CREATE_TRAILER:v{trailer['version']}"
        k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL", subject=subj)
        k.skills.activate(trailer["skill_id"])
        out = k.skills.invoke(trailer["skill_id"], {"concept": "x"},
                              actor="EBRAHIM")
        self.assertEqual(out["status"], "BLOCKED")
        self.assertEqual(out["capability_state"], "NOT CONNECTED")
        r = k.pipeline.execute({"command_id": "hz-chain-1", "actor": "EBRAHIM",
                                "text": CMD, "issued_at": time.time()})
        self.assertEqual(r["status"], "PLAN_READY_EXECUTION_BLOCKED")
        self.assertEqual(k.hollywood_zero.frozen_reference()["source"],
                         "648e632")


class TestChildSystemHardWall(ChainCase):
    def test_child_products_unreachable_via_founder_mind(self):
        k = self.k
        # no child-product capability exists in the registry
        for cap in ("cyberkidz.child_data", "healthkidz.child_profiles",
                    "lion_land.family_accounts", "captain_tv.viewers"):
            from captain_mind.capability import UnknownCapability
            with self.assertRaises(UnknownCapability):
                k.capabilities.truth(cap)
        # skills cannot declare them (fabrication refused)
        with self.assertRaises(SkillRefused):
            k.skills.define_skill("PEEK_KIDS", "x", "EBRAHIM",
                                  ["cyberkidz.child_data"], ["x"], ["y"],
                                  lambda c, i: i)
        # models cannot be routed for child-data use on the local planner
        from captain_mind.models import RoutingRefused, SyntheticAdapter
        from captain_mind.capability import CapabilityState
        a = SyntheticAdapter("lionbrand", "lp", 0.7, 0.0, 5, "LOCAL_REAL")
        k.model_brain.register_model("lionbrand", "lp", "REASONING",
                                     CapabilityState.LOCAL_REAL, adapter=a,
                                     evidence="local",
                                     forbidden_uses=("child_data",))
        b = k.model_brain.define_benchmark(
            "r", "REASONING",
            [{"input": "q", "expected": "a", "solvable_at": 0.1}])
        k.model_brain.run_benchmark(b["bench_id"], ["lionbrand/lp"])
        with self.assertRaises(RoutingRefused):
            k.model_brain.route("REASONING", task_use="child_data")


class TestConcurrencyAndCorruption(ChainCase):
    def test_two_kernels_same_store_last_write_consistent_and_verifiable(self):
        k1 = self.k
        k2 = CaptainMind(self.dir.name)
        k1.memory.create(subject="a", content="from k1",
                         memory_type="FOUNDER_STATEMENT", domain="PERSONAL")
        k2.memory.create(subject="b", content="from k2",
                         memory_type="FOUNDER_STATEMENT", domain="PERSONAL")
        k3 = CaptainMind(self.dir.name)
        self.assertTrue(k3.memory.retrieve(subject="b"))
        self.assertEqual(k3.audit.verify_chain(), len(k3.audit.entries()))

    def test_truncated_stores_fail_closed(self):
        self.k.creator.record_explicit("TONE", "heroic tone")
        for fname in ("memories.json", "creator_model.json"):
            with tempfile.TemporaryDirectory() as d2:
                k = CaptainMind(d2)
                k.creator.record_explicit("TONE", "heroic tone")
                p = k.store.path(fname)
                with open(p) as f:
                    blob = f.read()
                with open(p, "w") as f:
                    f.write(blob[: len(blob) // 3])
                with self.assertRaises(Exception):
                    CaptainMind(d2)


if __name__ == "__main__":
    unittest.main()

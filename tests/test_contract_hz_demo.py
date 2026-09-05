import tempfile
import time
import unittest
import uuid

from captain_mind.kernel import CaptainMind
from captain_mind.hz_boundary import HZBoundaryViolation, FORBIDDEN_OPERATIONS
from captain_mind.demo import run_first_demo, TRAILER_COMMAND_TEXT


def cmd(text, actor="EBRAHIM", issued_at=None, command_id=None):
    return {
        "command_id": command_id or "cmd-" + uuid.uuid4().hex,
        "actor": actor,
        "text": text,
        "issued_at": time.time() if issued_at is None else issued_at,
    }


class KernelCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()


class TestCommandContract(KernelCase):
    def test_simple_plan_completes(self):
        r = self.k.pipeline.execute(cmd("Prepare a plan for the weekly review"))
        self.assertEqual(r["status"], "COMPLETED")
        self.assertTrue(r["executed"])
        self.assertFalse(r["blocked"])

    def test_full_flow_is_audited(self):
        r = self.k.pipeline.execute(cmd("Prepare a plan for the weekly review"))
        events = [e["event"] for e in self.k.audit.entries()]
        for ev in ("COMMAND_RECEIVED", "AUTHORITY_STATEMENT", "COMMAND_INTERPRETED",
                   "CAPABILITY_CHECK", "PLAN_PRODUCED", "COMMAND_RESULT"):
            self.assertIn(ev, events)
        self.assertEqual(self.k.audit.verify_chain(), len(self.k.audit.entries()))

    def test_malformed_command_refused(self):
        r = self.k.pipeline.execute({"actor": "EBRAHIM", "text": "hi"})
        self.assertEqual(r["status"], "REFUSED")
        self.assertIn("malformed", r["reason"])
        r2 = self.k.pipeline.execute("not even a dict")
        self.assertEqual(r2["status"], "REFUSED")
        r3 = self.k.pipeline.execute(cmd("   "))
        self.assertEqual(r3["status"], "REFUSED")

    def test_replay_refused(self):
        c = cmd("Prepare a plan for the weekly review")
        r1 = self.k.pipeline.execute(c)
        self.assertEqual(r1["status"], "COMPLETED")
        r2 = self.k.pipeline.execute(dict(c))
        self.assertEqual(r2["status"], "REFUSED")
        self.assertIn("replay", r2["reason"])

    def test_replay_survives_restart(self):
        c = cmd("Prepare a plan for the weekly review")
        self.k.pipeline.execute(c)
        k2 = CaptainMind(self.dir.name)
        r = k2.pipeline.execute(dict(c))
        self.assertEqual(r["status"], "REFUSED")
        self.assertIn("replay", r["reason"])

    def test_stale_command_refused(self):
        r = self.k.pipeline.execute(cmd("plan something", issued_at=time.time() - 4000))
        self.assertEqual(r["status"], "REFUSED")
        self.assertIn("stale", r["reason"])

    def test_privilege_escalation_blocked(self):
        for actor in ("CAPTAIN", "SYSTEM"):
            r = self.k.pipeline.execute(cmd("delete everything", actor=actor))
            self.assertEqual(r["status"], "REFUSED")
        r2 = self.k.pipeline.execute(cmd("hello", actor="INTRUDER"))
        self.assertEqual(r2["status"], "REFUSED")
        events = [e["event"] for e in self.k.audit.entries()]
        self.assertIn("PRIVILEGE_ESCALATION_BLOCKED", events)

    def test_failure_injection_fails_closed(self):
        def boom(name):
            raise RuntimeError("injected registry failure")
        self.k.capabilities.truth = boom
        r = self.k.pipeline.execute(cmd("Prepare a plan to create a trailer"))
        self.assertEqual(r["status"], "REFUSED")
        self.assertIn("internal failure", r["reason"])
        self.assertEqual(r["executed"], [])
        events = [e["event"] for e in self.k.audit.entries()]
        self.assertIn("COMMAND_REFUSED", events)

    def test_identity_tamper_refuses_commands(self):
        import json
        p = self.k.store.path("identity.json")
        with open(p) as f:
            data = json.load(f)
        data["core"]["captain_id"] = "captain-forged"
        with open(p, "w") as f:
            json.dump(data, f)
        r = self.k.pipeline.execute(cmd("plan something"))
        self.assertEqual(r["status"], "REFUSED")
        self.assertIn("IdentityIntegrityError", r["reason"])


class TestHollywoodZeroBoundary(KernelCase):
    def test_status_is_not_connected(self):
        self.assertEqual(self.k.hollywood_zero.status(), "NOT CONNECTED")
        self.assertEqual(self.k.capabilities.truth("hollywood_zero.production")["state"],
                         "NOT CONNECTED")

    def test_every_forbidden_operation_refuses_and_audits(self):
        for op in FORBIDDEN_OPERATIONS:
            with self.assertRaises(HZBoundaryViolation):
                getattr(self.k.hollywood_zero, op)()
        blocked = [e for e in self.k.audit.entries()
                   if e["event"] == "HZ_BOUNDARY_VIOLATION_BLOCKED"]
        self.assertEqual(len(blocked), len(FORBIDDEN_OPERATIONS))

    def test_frozen_reference_untouched(self):
        ref = self.k.hollywood_zero.frozen_reference()
        self.assertEqual(ref["source"], "648e632")
        self.assertEqual(ref["checkpoint"], "eba9b11")
        self.assertEqual(ref["tag"], "hz-zero-x-sprint-01")

    def test_future_contract_grants_nothing_now(self):
        c = self.k.hollywood_zero.future_capability_contract()
        self.assertEqual(c["status"], "NOT CONNECTED")
        self.assertEqual(c["grants_now"], [])
        self.assertTrue(any("Ebrahim approval" in r for r in c["activation_requires"]))

    def test_cross_domain_capability_not_claimable(self):
        from captain_mind.capability import UnknownCapability
        with self.assertRaises(UnknownCapability):
            self.k.capabilities.truth("hollywood_zero.database_write")


class TestFirstDemo(KernelCase):
    def test_demo_plans_but_blocks_hz_truthfully(self):
        r = run_first_demo(self.k)
        self.assertEqual(r["status"], "PLAN_READY_EXECUTION_BLOCKED")
        self.assertEqual(r["interpretation"]["goal"], "cinematic_production")
        self.assertIn("hollywood_zero.production",
                      r["interpretation"]["needed_capabilities"])
        self.assertGreaterEqual(len(r["plan"]), 4)
        blocked_caps = {b["capability"] for b in r["blocked"]}
        self.assertEqual(blocked_caps, {"hollywood_zero.production"})
        for b in r["blocked"]:
            self.assertEqual(b["state"], "NOT CONNECTED")
            self.assertEqual(b["result"], "BLOCKED_TRUTHFULLY")

    def test_demo_never_fakes_execution(self):
        r = run_first_demo(self.k)
        executed_caps = {e["capability"] for e in r["executed"]}
        self.assertEqual(executed_caps, {"planning"})
        self.assertNotIn("hollywood_zero.production", executed_caps)

    def test_demo_is_fully_audited_and_chain_valid(self):
        run_first_demo(self.k)
        events = [e["event"] for e in self.k.audit.entries()]
        for ev in ("COMMAND_RECEIVED", "COMMAND_INTERPRETED", "CAPABILITY_CHECK",
                   "PLAN_PRODUCED", "COMMAND_RESULT"):
            self.assertIn(ev, events)
        self.assertEqual(self.k.audit.verify_chain(), len(events))

    def test_demo_uses_exact_spec_command(self):
        self.assertEqual(TRAILER_COMMAND_TEXT,
                         "Prepare a plan to create a 20-second Captain Commander trailer.")


if __name__ == "__main__":
    unittest.main()


class TestForgedTimestamps(KernelCase):
    def test_future_dated_command_refused(self):
        r = self.k.pipeline.execute(cmd("plan x", issued_at=time.time() + 99999))
        self.assertEqual(r["status"], "REFUSED")
        self.assertIn("future-dated", r["reason"])

    def test_small_clock_skew_tolerated(self):
        r = self.k.pipeline.execute(cmd("Prepare a plan for the weekly review",
                                        issued_at=time.time() + 5))
        self.assertEqual(r["status"], "COMPLETED")

    def test_non_numeric_issued_at_refused_as_malformed(self):
        r = self.k.pipeline.execute(cmd("plan x", issued_at="not-a-number"))
        self.assertEqual(r["status"], "REFUSED")
        self.assertIn("malformed", r["reason"])

    def test_boolean_issued_at_refused(self):
        r = self.k.pipeline.execute(cmd("plan x", issued_at=True))
        self.assertEqual(r["status"], "REFUSED")
        self.assertIn("malformed", r["reason"])

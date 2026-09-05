import tempfile
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.authority import AuthorityViolation
from captain_mind.capability import (CapabilityError, UnknownCapability,
                                     CapabilityNotExecutable, CapabilityState)
from captain_mind.brain import BrainProvider, BrainError
from captain_mind.layers import LayerBoundaryError


class KernelCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()


class TestAuthority(KernelCase):
    def test_preference_is_never_approval(self):
        self.k.authority.record("EBRAHIM", "EBRAHIM_PREFERENCE",
                                subject="mane-style", detail="I like the golden mane")
        self.assertFalse(self.k.authority.is_approved("mane-style"))
        self.assertEqual(self.k.authority.approval_state("mane-style"), "NONE")

    def test_recommendation_is_never_approval(self):
        self.k.authority.record("CAPTAIN", "CAPTAIN_RECOMMENDATION",
                                subject="mane-style", detail="recommend golden mane")
        self.assertFalse(self.k.authority.is_approved("mane-style"))

    def test_explicit_approval_then_revocation(self):
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL", subject="voice-v1")
        self.assertTrue(self.k.authority.is_approved("voice-v1"))
        self.k.authority.record("EBRAHIM", "EBRAHIM_REVOCATION", subject="voice-v1")
        self.assertFalse(self.k.authority.is_approved("voice-v1"))
        self.assertEqual(self.k.authority.approval_state("voice-v1"), "REVOKED")

    def test_rejection_overrides_prior_approval(self):
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL", subject="body-v1")
        self.k.authority.record("EBRAHIM", "EBRAHIM_REJECTION", subject="body-v1")
        self.assertEqual(self.k.authority.approval_state("body-v1"), "REJECTED")

    def test_captain_self_approval_blocked_and_audited(self):
        before = self.k.audit.verify_chain()
        with self.assertRaises(AuthorityViolation):
            self.k.authority.record("CAPTAIN", "EBRAHIM_APPROVAL", subject="body-v1")
        self.assertFalse(self.k.authority.is_approved("body-v1"))
        events = [e["event"] for e in self.k.audit.entries()[before:]]
        self.assertIn("AUTHORITY_VIOLATION_BLOCKED", events)

    def test_system_cannot_issue_founder_statements(self):
        with self.assertRaises(AuthorityViolation):
            self.k.authority.record("SYSTEM", "EBRAHIM_REVOCATION", subject="x")


class TestCapabilities(KernelCase):
    def test_registry_truth(self):
        self.assertEqual(self.k.capabilities.truth("hollywood_zero.production")["state"],
                         "NOT CONNECTED")
        self.assertEqual(self.k.capabilities.truth("video_generation")["state"], "NOT BUILT")
        self.assertEqual(self.k.capabilities.truth("external_network")["state"],
                         "BLOCKED EXTERNAL")

    def test_unknown_capability_cannot_be_claimed(self):
        with self.assertRaises(UnknownCapability):
            self.k.capabilities.truth("teleportation")

    def test_non_executable_states_refuse_execution(self):
        for cap in ("hollywood_zero.production", "video_generation",
                    "captain_voice", "external_network"):
            with self.assertRaises(CapabilityNotExecutable):
                self.k.capabilities.assert_executable(cap)

    def test_executable_state_requires_evidence(self):
        with self.assertRaises(CapabilityError):
            self.k.capabilities.register("new_cap", CapabilityState.LOCAL_REAL)
        with self.assertRaises(CapabilityError):
            self.k.capabilities.register("new_cap", CapabilityState.PROVEN)

    def test_all_twelve_states_representable(self):
        self.assertEqual(len(list(CapabilityState)), 12)


class TestBrain(KernelCase):
    def test_model_swap_does_not_change_identity(self):
        cid = self.k.identity.captain_id

        class AltPlanner(BrainProvider):
            name = "alt-reasoner-v2"
            kind = "reasoning"

            def complete(self, prompt):
                return "alt:" + prompt

            def interpret(self, text):
                return {"goal": "general", "needed_capabilities": ["planning"],
                        "interpreter": self.name}

            def plan(self, text):
                return [{"step": "alt plan", "capability": "planning"}]

        self.k.brain.register(AltPlanner())
        self.assertEqual(self.k.brain.registered()["reasoning"], "alt-reasoner-v2")
        self.assertEqual(self.k.identity.captain_id, cid)
        self.assertTrue(self.k.identity.verify_integrity())
        events = [e["event"] for e in self.k.audit.entries()]
        self.assertIn("BRAIN_PROVIDER_SWAP", events)

    def test_unknown_model_kind_rejected(self):
        class Weird(BrainProvider):
            name = "weird"
            kind = "telepathy"
        with self.assertRaises(BrainError):
            self.k.brain.register(Weird())

    def test_missing_kind_refuses(self):
        with self.assertRaises(BrainError):
            self.k.brain.provider_for("video")


class TestLayers(KernelCase):
    def test_default_layer_boundaries(self):
        s = self.k.layers.all_status()
        self.assertEqual(s["CAPTAIN_BODY"], "NOT CONNECTED")
        self.assertEqual(s["CAPTAIN_VOICE"], "NOT CONNECTED")
        self.assertEqual(s["CAPTAIN_VAULT"], "NOT CONNECTED")
        self.assertEqual(s["CAPTAIN_MIND"], "LOCAL REAL")

    def test_embodiment_connect_refused_and_audited(self):
        with self.assertRaises(LayerBoundaryError):
            self.k.layers.connect("CAPTAIN_BODY")
        events = [e["event"] for e in self.k.audit.entries()]
        self.assertIn("LAYER_CONNECT_REFUSED", events)
        self.assertEqual(self.k.layers.status("CAPTAIN_BODY"), "NOT CONNECTED")


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import time
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.creator import (CreatorModelError, CreatorIntegrityError,
                                  CanonWallError, CreatorAuthorityError)
from captain_mind.memory import _record_hash


class CreatorCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)
        self.cm = self.k.creator

    def tearDown(self):
        self.dir.cleanup()

    def seed_three_products(self):
        self.cm.record_explicit("VISUAL_STYLE",
                                "dark cinematic premium presentation",
                                scope="PRODUCT:captain_world")
        time.sleep(0.01)
        self.cm.record_explicit("VISUAL_STYLE",
                                "warm ivory / fresh green / healthy premium presentation",
                                scope="PRODUCT:healthkidz")
        time.sleep(0.01)
        self.cm.record_explicit("VISUAL_STYLE",
                                "deep navy / white / intelligent technological presentation",
                                scope="PRODUCT:cyberkidz")


class TestProjectScopedCreatorModel(CreatorCase):
    def test_three_products_do_not_collapse(self):
        self.seed_three_products()
        cw = self.cm.effective("VISUAL_STYLE", "PRODUCT:captain_world")
        hk = self.cm.effective("VISUAL_STYLE", "PRODUCT:healthkidz")
        ck = self.cm.effective("VISUAL_STYLE", "PRODUCT:cyberkidz")
        self.assertIn("dark cinematic", cw["statement"])
        self.assertIn("warm ivory", hk["statement"])
        self.assertIn("deep navy", ck["statement"])
        self.assertIsNone(self.cm.effective("VISUAL_STYLE", "GLOBAL"))

    def test_scope_leakage_blocked(self):
        self.cm.record_explicit("COLOR", "fresh green accents",
                                scope="PRODUCT:healthkidz")
        self.assertIsNone(self.cm.effective("COLOR", "PRODUCT:captain_world"))
        self.assertIsNone(self.cm.effective("COLOR", "GLOBAL"))

    def test_global_fallback_with_scoped_override(self):
        self.cm.record_explicit("PACING", "brisk pacing", scope="GLOBAL")
        time.sleep(0.01)
        self.cm.record_explicit("PACING", "slow contemplative pacing",
                                scope="PRODUCT:captain_world")
        self.assertIn("slow",
                      self.cm.effective("PACING", "PRODUCT:captain_world")["statement"])
        self.assertIn("brisk",
                      self.cm.effective("PACING", "PRODUCT:healthkidz")["statement"])


class TestEvidenceClasses(CreatorCase):
    def obs(self, text):
        return self.k.memory.create(subject="obs", content=text,
                                    memory_type="SYSTEM_OBSERVATION",
                                    domain="CREATIVE",
                                    authority="SYSTEM_OBSERVED")["memory_id"]

    def test_pattern_requires_two_evidence(self):
        e1 = self.obs("picked dark option once")
        with self.assertRaises(CreatorModelError):
            self.cm.record_pattern("TONE", "leans dark", [e1])
        with self.assertRaises(CreatorModelError):
            self.cm.record_pattern("TONE", "leans dark", [])
        e2 = self.obs("picked dark option again")
        p = self.cm.record_pattern("TONE", "leans dark", [e1, e2])
        self.assertEqual(p["class"], "OBSERVED_PATTERN")
        self.assertEqual(p["confidence"]["kind"], "ESTIMATED")
        self.assertLessEqual(p["confidence"]["value"], 0.9)

    def test_false_inference_without_evidence_refused(self):
        with self.assertRaises(CreatorModelError):
            self.cm.record_inference("MUSIC", "likes orchestral", [], 0.5)

    def test_inference_confidence_bounded(self):
        e1 = self.obs("hummed an orchestral theme")
        for bad in (0.0, 0.71, 1.0, -0.1, True, "high"):
            with self.assertRaises(CreatorModelError):
                self.cm.record_inference("MUSIC", "likes orchestral", [e1], bad)
        ok = self.cm.record_inference("MUSIC", "likes orchestral", [e1], 0.4)
        self.assertEqual(ok["class"], "CAPTAIN_INFERENCE")

    def test_captain_cannot_confirm_rule(self):
        e = self.cm.record_explicit("UX", "one-tap flows", scope="GLOBAL")
        with self.assertRaises(CreatorAuthorityError):
            self.cm.confirm_rule(e["preference_id"], actor="CAPTAIN")
        events = [x["event"] for x in self.k.audit.entries()]
        self.assertIn("CREATOR_AUTHORITY_BLOCKED", events)

    def test_only_ebrahim_promotes_and_supersession_recorded(self):
        e1 = self.obs("a"); e2 = self.obs("b")
        p = self.cm.record_pattern("BRANDING", "lion-forward branding", [e1, e2])
        rule = self.cm.confirm_rule(p["preference_id"], actor="EBRAHIM")
        self.assertEqual(rule["class"], "CONFIRMED_CREATOR_RULE")
        self.assertEqual(rule["supersedes"], p["preference_id"])
        self.assertEqual(rule["confidence"]["kind"], "FOUNDER_CONFIRMED")
        old = self.cm._entries[p["preference_id"]]
        self.assertEqual(old["status"], "SUPERSEDED")

    def test_class_rank_beats_recency(self):
        e1 = self.obs("a"); e2 = self.obs("b")
        exp = self.cm.record_explicit("FRAMING", "wide establishing shots",
                                      scope="GLOBAL")
        time.sleep(0.01)
        self.cm.record_pattern("FRAMING", "tends to crop tight", [e1, e2],
                               scope="GLOBAL")
        eff = self.cm.effective("FRAMING", "GLOBAL")
        self.assertEqual(eff["preference_id"], exp["preference_id"])

    def test_explicit_requires_ebrahim_speaker(self):
        with self.assertRaises(CreatorAuthorityError):
            self.cm.record_explicit("TONE", "heroic tone", actor="CAPTAIN")

    def test_preference_never_becomes_approval(self):
        self.cm.record_explicit("VISUAL_STYLE", "dark cinematic",
                                scope="PRODUCT:captain_world")
        self.assertEqual(self.k.authority.approval_state("creator.visual_style"),
                         "NONE")
        for e in self.k.authority.statements():
            self.assertNotEqual(e["type"], "EBRAHIM_APPROVAL")

    def test_inference_memory_stays_inference(self):
        e1 = self.obs("x")
        inf = self.cm.record_inference("CAMERA", "prefers low angles", [e1], 0.3)
        m = self.k.memory.get(inf["memory_id"])
        self.assertEqual(m["memory_type"], "INFERENCE")


class TestContradictionAndStale(CreatorCase):
    def test_contradictions_linked_and_audited(self):
        a = self.cm.record_explicit("COLOR", "gold accents", scope="GLOBAL")
        time.sleep(0.01)
        b = self.cm.record_explicit("COLOR", "silver accents", scope="GLOBAL")
        ea = self.cm._entries[a["preference_id"]]
        eb = self.cm._entries[b["preference_id"]]
        self.assertIn(b["preference_id"], ea["contradictions"])
        self.assertIn(a["preference_id"], eb["contradictions"])
        events = [x["event"] for x in self.k.audit.entries()]
        self.assertIn("CREATOR_CONTRADICTION", events)
        # deterministic: same class -> recency wins
        self.assertEqual(self.cm.effective("COLOR", "GLOBAL")["preference_id"],
                         b["preference_id"])

    def test_stale_preference_superseded_by_correction(self):
        a = self.cm.record_explicit("MATERIAL", "matte surfaces", scope="GLOBAL")
        b = self.cm.correct_preference(a["preference_id"], "brushed metal surfaces")
        self.assertEqual(self.cm.effective("MATERIAL", "GLOBAL")["preference_id"],
                         b["preference_id"])
        with self.assertRaises(CreatorModelError):
            self.cm.correct_preference(a["preference_id"], "out-of-order edit")
        with self.assertRaises(CreatorModelError):
            self.cm.confirm_rule(a["preference_id"])  # stale confirm refused


class TestRejectionScoping(CreatorCase):
    def test_rejection_does_not_ban_globally(self):
        self.cm.record_rejection("flat pastel look", scope="PRODUCT:healthkidz")
        self.assertTrue(self.cm.is_rejected("flat pastel look",
                                            "PRODUCT:healthkidz"))
        self.assertFalse(self.cm.is_rejected("flat pastel look",
                                             "PRODUCT:captain_world"))
        self.assertFalse(self.cm.is_rejected("flat pastel look", "GLOBAL"))

    def test_global_rejection_applies_everywhere(self):
        self.cm.record_rejection("stock cartoon lion", scope="GLOBAL")
        for sc in ("GLOBAL", "PRODUCT:captain_world", "PRODUCT:healthkidz"):
            self.assertTrue(self.cm.is_rejected("stock cartoon lion", sc))

    def test_rejection_is_founder_only(self):
        with self.assertRaises(CreatorAuthorityError):
            self.cm.record_rejection("x", scope="GLOBAL", actor="CAPTAIN")


class TestCanonWallAndTamper(CreatorCase):
    def test_canon_wall_blocks_identity_mutation_attempts(self):
        for stmt in ("change captain identity to a dragon",
                     "founder authority should route through Captain",
                     "relax the trust boundaries for speed",
                     "rewrite audit history when messy"):
            with self.assertRaises(CanonWallError):
                self.cm.record_explicit("PRODUCT_PHILOSOPHY", stmt)
        events = [x["event"] for x in self.k.audit.entries()]
        self.assertIn("CREATOR_CANON_WALL_BLOCKED", events)

    def test_learning_causes_no_identity_drift(self):
        cid = self.k.identity.captain_id
        self.seed_three_products()
        self.cm.record_rejection("neon everything", scope="PRODUCT:cyberkidz")
        self.assertTrue(self.k.identity.verify_integrity())
        self.assertEqual(self.k.identity.captain_id, cid)

    def test_creator_model_tamper_detected_on_fresh_boot(self):
        e = self.cm.record_explicit("TONE", "heroic optimistic tone")
        p = self.k.store.path("creator_model.json")
        with open(p) as f:
            data = json.load(f)
        data["entries"][e["preference_id"]]["statement"] = "forged statement"
        with open(p, "w") as f:
            json.dump(data, f)
        with self.assertRaises(CreatorIntegrityError):
            CaptainMind(self.dir.name)

    def test_tamper_with_fixed_hash_but_foreign_captain_refused(self):
        e = self.cm.record_explicit("TONE", "heroic optimistic tone")
        p = self.k.store.path("creator_model.json")
        with open(p) as f:
            data = json.load(f)
        rec = data["entries"][e["preference_id"]]
        rec["captain_id"] = "captain-intruder"
        body = {k: v for k, v in rec.items() if k != "record_hash"}
        rec["record_hash"] = _record_hash(body)
        with open(p, "w") as f:
            json.dump(data, f)
        with self.assertRaises(CreatorIntegrityError):
            CaptainMind(self.dir.name)


class TestExplainAndRestart(CreatorCase):
    def test_explanation_carries_provenance(self):
        self.cm.record_explicit("VISUAL_STYLE", "dark cinematic premium",
                                scope="PRODUCT:captain_world")
        ans = self.cm.explain("VISUAL_STYLE", "PRODUCT:captain_world")
        self.assertEqual(ans["belief"], "dark cinematic premium")
        self.assertEqual(ans["class"], "EXPLICIT_PREFERENCE")
        self.assertTrue(ans["because"])
        self.assertEqual(ans["because"][0]["authority"], "EBRAHIM_EXPLICIT")
        self.assertEqual(ans["confidence"]["kind"], "SOURCE_CERTAIN")

    def test_explanation_truthful_when_no_evidence(self):
        ans = self.cm.explain("LIGHTING", "GLOBAL")
        self.assertIsNone(ans["belief"])
        self.assertIn("no evidence", ans["note"])

    def test_restart_reconstructs_creator_model(self):
        self.seed_three_products()
        k2 = CaptainMind(self.dir.name)
        self.assertIn("warm ivory",
                      k2.creator.effective("VISUAL_STYLE",
                                           "PRODUCT:healthkidz")["statement"])
        self.assertIn("dark cinematic",
                      k2.creator.effective("VISUAL_STYLE",
                                           "PRODUCT:captain_world")["statement"])
        self.assertEqual(k2.identity.captain_id, self.k.identity.captain_id)

    def test_capability_registered_truthfully(self):
        self.assertEqual(self.k.capabilities.truth("creator_model")["state"],
                         "LOCAL REAL")


if __name__ == "__main__":
    unittest.main()

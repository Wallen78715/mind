import json
import tempfile
import time
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.memory import (MemoryType, MemoryDomain, WriteAuthority,
                                 MemoryValidationError, MemoryIntegrityError,
                                 MemoryAuthorityError, StaleMemoryUpdate,
                                 UnknownMemory)


class MemCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)
        self.mc = self.k.memory

    def tearDown(self):
        self.dir.cleanup()

    def mk(self, subject="s", content="c", mtype="FOUNDER_STATEMENT",
           domain="PERSONAL", **kw):
        return self.mc.create(subject=subject, content=content,
                              memory_type=mtype, domain=domain, **kw)


class TestCreateRetrieve(MemCase):
    def test_create_has_all_spec_fields(self):
        r = self.mk()
        for f in ("memory_id", "captain_id", "memory_type", "subject", "content",
                  "source_type", "source_reference", "confidence", "created_at",
                  "observed_at", "updated_at", "version", "status", "sensitivity",
                  "scope", "authority", "provenance", "supersedes", "superseded_by"):
            self.assertIn(f, r)
        self.assertEqual(r["captain_id"], self.k.identity.captain_id)
        self.assertEqual(r["version"], 1)
        self.assertEqual(r["status"], "ACTIVE")

    def test_retrieve_by_id_subject_domain_type_scope(self):
        a = self.mk(subject="x.design", content="dark",
                    mtype="PREFERENCE", domain="PREFERENCE",
                    scope="PRODUCT:captain_world")
        self.assertEqual(self.mc.get(a["memory_id"])["content"], "dark")
        self.assertEqual(len(self.mc.retrieve(subject="x.design")), 1)
        self.assertEqual(len(self.mc.retrieve(domain="PREFERENCE")), 1)
        self.assertEqual(len(self.mc.retrieve(memory_type="PREFERENCE")), 1)
        self.assertEqual(len(self.mc.retrieve(scope="PRODUCT:captain_world")), 1)
        self.assertEqual(len(self.mc.retrieve(scope="PRODUCT:healthkidz")), 0)

    def test_unknown_memory_raises(self):
        with self.assertRaises(UnknownMemory):
            self.mc.get("mem-nope")

    def test_duplicate_id_refused(self):
        a = self.mk()
        with self.assertRaises(MemoryIntegrityError):
            self.mk(memory_id=a["memory_id"])

    def test_invalid_enums_and_scope_refused(self):
        with self.assertRaises(ValueError):
            self.mk(mtype="VIBES")
        with self.assertRaises(ValueError):
            self.mk(domain="NONSENSE")
        for bad in ("PRODUCT:", "COSMIC:x", "GLOBAL:x", 7):
            with self.assertRaises(MemoryValidationError):
                self.mk(scope=bad)

    def test_empty_subject_or_content_refused(self):
        with self.assertRaises(MemoryValidationError):
            self.mk(subject="  ")
        with self.assertRaises(MemoryValidationError):
            self.mk(content="")


class TestTypeTruthRules(MemCase):
    def test_founder_statement_is_not_fact(self):
        with self.assertRaises(MemoryValidationError):
            self.mk(mtype="FACT")  # EBRAHIM_EXPLICIT fact refused

    def test_fact_requires_verification_source(self):
        r = self.mk(mtype="FACT", authority=WriteAuthority.TOOL_RESULT,
                    source_reference="render probe v1")
        self.assertEqual(r["memory_type"], "FACT")

    def test_inference_requires_derived_authority_and_support(self):
        with self.assertRaises(MemoryValidationError):
            self.mk(mtype="INFERENCE")
        with self.assertRaises(MemoryValidationError):
            self.mk(mtype="INFERENCE", authority=WriteAuthority.CAPTAIN_DERIVED,
                    confidence=0.6)  # no supporting
        base = self.mk(subject="obs", content="Ebrahim picked dark twice")
        r = self.mk(subject="inf", content="Ebrahim may prefer dark themes",
                    mtype="INFERENCE", authority=WriteAuthority.CAPTAIN_DERIVED,
                    confidence=0.6, supporting=[base["memory_id"]])
        self.assertEqual(r["provenance"]["supporting"], [base["memory_id"]])

    def test_derived_memory_cannot_cite_inactive_evidence(self):
        """D12 regression: forgotten/superseded evidence never seeds
        new derived memories."""
        base = self.mk(subject="ev", content="observed once")
        self.mc.forget(base["memory_id"])
        with self.assertRaises(MemoryValidationError):
            self.mk(subject="i", content="guess", mtype="INFERENCE",
                    authority=WriteAuthority.CAPTAIN_DERIVED,
                    confidence=0.4, supporting=[base["memory_id"]])
        b2 = self.mk(subject="ev2", content="v1")
        self.mc.correct(b2["memory_id"], "v2")
        with self.assertRaises(MemoryValidationError):
            self.mk(subject="i2", content="guess", mtype="INFERENCE",
                    authority=WriteAuthority.CAPTAIN_DERIVED,
                    confidence=0.4, supporting=[b2["memory_id"]])

    def test_derived_confidence_bounded_no_fake_precision(self):
        base = self.mk()
        for bad in (None, 0.0, 1.0, 1.5, -0.2, True):
            with self.assertRaises(MemoryValidationError):
                self.mk(subject="i", content="x", mtype="INFERENCE",
                        authority=WriteAuthority.CAPTAIN_DERIVED,
                        confidence=bad, supporting=[base["memory_id"]])

    def test_founder_confidence_is_source_certainty(self):
        r = self.mk()
        self.assertEqual(r["confidence"]["kind"], "SOURCE_CERTAIN")
        self.assertIn("not a claim", r["confidence"]["meaning"])

    def test_inference_not_promotable_by_captain(self):
        base = self.mk()
        inf = self.mk(subject="i", content="x", mtype="INFERENCE",
                      authority=WriteAuthority.CAPTAIN_DERIVED,
                      confidence=0.5, supporting=[base["memory_id"]])
        with self.assertRaises(MemoryAuthorityError):
            self.mc.promote_to_fact(inf["memory_id"], actor="CAPTAIN")
        self.assertEqual(self.mc.get(inf["memory_id"])["memory_type"], "INFERENCE")

    def test_founder_promotion_supersedes_with_provenance(self):
        base = self.mk()
        inf = self.mk(subject="i", content="x", mtype="INFERENCE",
                      authority=WriteAuthority.CAPTAIN_DERIVED,
                      confidence=0.5, supporting=[base["memory_id"]])
        fact = self.mc.promote_to_fact(inf["memory_id"], actor="EBRAHIM",
                                       verification_reference="Ebrahim confirmed")
        self.assertEqual(fact["memory_type"], "FACT")
        self.assertEqual(fact["supersedes"], inf["memory_id"])
        with self.assertRaises(UnknownMemory):
            self.mc.get(inf["memory_id"])  # superseded, hidden from normal get

    def test_preference_is_never_approval(self):
        out = self.k.memory_commands.remember(
            "Remember that I prefer cinematic dark presentation for Captain World.")
        subj = out["classification"]["subject"]
        self.assertEqual(out["stored"]["memory_type"], "PREFERENCE")
        self.assertFalse(self.k.authority.is_approved(subj))
        self.assertEqual(self.k.authority.approval_state(subj), "NONE")


class TestScopeAndConflicts(MemCase):
    def test_scoped_preference_does_not_leak_globally(self):
        self.mk(subject="design", content="dark", mtype="PREFERENCE",
                domain="PREFERENCE", scope="PRODUCT:captain_world")
        self.assertIsNone(self.mc.effective("design", "GLOBAL"))
        self.assertIsNone(self.mc.effective("design", "PRODUCT:healthkidz"))

    def test_scope_isolation_same_subject(self):
        self.mk(subject="design", content="dark cinematic", mtype="PREFERENCE",
                domain="PREFERENCE", scope="PRODUCT:captain_world")
        time.sleep(0.01)
        self.mk(subject="design", content="warm ivory and green", mtype="PREFERENCE",
                domain="PREFERENCE", scope="PRODUCT:healthkidz")
        cw = self.mc.effective("design", "PRODUCT:captain_world")
        hk = self.mc.effective("design", "PRODUCT:healthkidz")
        self.assertEqual(cw["content"], "dark cinematic")
        self.assertEqual(hk["content"], "warm ivory and green")

    def test_global_fallback_and_scoped_override(self):
        self.mk(subject="design", content="global default", mtype="PREFERENCE",
                domain="PREFERENCE", scope="GLOBAL")
        time.sleep(0.01)
        self.mk(subject="design", content="scoped override", mtype="PREFERENCE",
                domain="PREFERENCE", scope="PRODUCT:healthkidz")
        self.assertEqual(self.mc.effective("design", "PRODUCT:captain_world")["content"],
                         "global default")
        self.assertEqual(self.mc.effective("design", "PRODUCT:healthkidz")["content"],
                         "scoped override")

    def test_conflict_resolution_is_deterministic_and_audited(self):
        a = self.mk(subject="design", content="v1", mtype="PREFERENCE",
                    domain="PREFERENCE", scope="PRODUCT:healthkidz")
        time.sleep(0.01)
        b = self.mk(subject="design", content="v2", mtype="PREFERENCE",
                    domain="PREFERENCE", scope="PRODUCT:healthkidz")
        for _ in range(3):
            self.assertEqual(self.mc.effective("design", "PRODUCT:healthkidz")["memory_id"],
                             b["memory_id"])
        events = [e for e in self.k.audit.entries()
                  if e["event"] == "MEMORY_CONFLICT_RESOLUTION"]
        self.assertTrue(events)
        self.assertEqual(events[-1]["winner"], b["memory_id"])
        self.assertIn(a["memory_id"], events[-1]["considered"])

    def test_domain_isolation(self):
        self.mk(subject="x", content="pref", mtype="PREFERENCE", domain="PREFERENCE")
        self.mk(subject="y", content="proj", mtype="PROJECT_KNOWLEDGE", domain="PROJECT")
        self.assertEqual([r["content"] for r in self.mc.retrieve(domain="PREFERENCE")],
                         ["pref"])
        self.assertEqual([r["content"] for r in self.mc.retrieve(domain="PROJECT")],
                         ["proj"])

    def test_type_isolation(self):
        self.mk(subject="x", content="a", mtype="DECISION", domain="DECISION")
        self.mk(subject="x", content="b", mtype="HYPOTHESIS", domain="CREATIVE")
        self.assertEqual(len(self.mc.retrieve(subject="x", memory_type="DECISION")), 1)
        self.assertEqual(len(self.mc.retrieve(subject="x", memory_type="HYPOTHESIS")), 1)


class TestTemporaryContext(MemCase):
    def test_temporary_requires_valid_expiry(self):
        with self.assertRaises(MemoryValidationError):
            self.mk(mtype="TEMPORARY_CONTEXT", domain="PRIVATE_CONVERSATION")
        with self.assertRaises(MemoryValidationError):
            self.mk(mtype="TEMPORARY_CONTEXT", domain="PRIVATE_CONVERSATION",
                    expires_at=time.time() - 10)
        with self.assertRaises(MemoryValidationError):
            self.mk(expires_at=time.time() + 100)  # non-temporary may not expire

    def test_expired_context_not_used(self):
        r = self.mk(subject="tmp", content="use blue today",
                    mtype="TEMPORARY_CONTEXT", domain="PRIVATE_CONVERSATION",
                    expires_at=time.time() + 0.2)
        self.assertEqual(len(self.mc.retrieve(subject="tmp")), 1)
        time.sleep(0.3)
        self.assertEqual(self.mc.retrieve(subject="tmp"), [])
        self.assertIsNone(self.mc.effective("tmp"))

    def test_expiry_survives_restart_and_is_audited(self):
        self.mk(subject="tmp", content="short lived",
                mtype="TEMPORARY_CONTEXT", domain="PRIVATE_CONVERSATION",
                expires_at=time.time() + 0.2)
        time.sleep(0.3)
        k2 = CaptainMind(self.dir.name)
        self.assertEqual(k2.memory.retrieve(subject="tmp"), [])
        events = [e["event"] for e in k2.audit.entries()]
        self.assertIn("MEMORY_EXPIRE", events)


class TestVersioningCorrection(MemCase):
    def test_correction_supersedes_not_mutates(self):
        a = self.mk(subject="s", content="old value")
        b = self.mc.correct(a["memory_id"], "new value")
        self.assertEqual(b["version"], 2)
        self.assertEqual(b["supersedes"], a["memory_id"])
        hidden = self.mc.get(a["memory_id"], include_hidden=True)
        self.assertEqual(hidden["status"], "SUPERSEDED")
        self.assertEqual(hidden["superseded_by"], b["memory_id"])
        self.assertEqual(hidden["content"], "old value")  # reconstructable
        cur = self.mc.retrieve(subject="s")
        self.assertEqual(len(cur), 1)
        self.assertEqual(cur[0]["content"], "new value")

    def test_correction_preserves_type_scope_domain(self):
        base = self.mk()
        inf = self.mk(subject="i", content="guess", mtype="INFERENCE",
                      authority=WriteAuthority.CAPTAIN_DERIVED, confidence=0.4,
                      supporting=[base["memory_id"]], scope="PRODUCT:healthkidz",
                      domain="CREATIVE")
        fixed = self.mc.correct(inf["memory_id"], "better guess", actor="EBRAHIM")
        self.assertEqual(fixed["memory_type"], "INFERENCE")  # no silent conversion
        self.assertEqual(fixed["scope"], "PRODUCT:healthkidz")
        self.assertEqual(fixed["domain"], "CREATIVE")

    def test_stale_and_out_of_order_correction_refused(self):
        a = self.mk(subject="s", content="v1")
        self.mc.correct(a["memory_id"], "v2")
        with self.assertRaises(StaleMemoryUpdate):
            self.mc.correct(a["memory_id"], "v3-out-of-order")

    def test_captain_cannot_rewrite_founder_statement(self):
        a = self.mk(subject="s", content="founder said this")
        with self.assertRaises(MemoryAuthorityError):
            self.mc.correct(a["memory_id"], "captain rewrite", actor="CAPTAIN",
                            authority=WriteAuthority.CAPTAIN_DERIVED)
        self.assertEqual(self.mc.get(a["memory_id"])["content"], "founder said this")

    def test_provenance_chain_full_history(self):
        a = self.mk(subject="s", content="v1")
        b = self.mc.correct(a["memory_id"], "v2")
        c = self.mc.correct(b["memory_id"], "v3")
        chain = self.mc.provenance_chain(a["memory_id"])
        self.assertEqual([x["version"] for x in chain], [1, 2, 3])
        self.assertEqual(chain[-1]["memory_id"], c["memory_id"])
        chain2 = self.mc.provenance_chain(c["memory_id"])
        self.assertEqual([x["memory_id"] for x in chain2],
                         [x["memory_id"] for x in chain])


if __name__ == "__main__":
    unittest.main()

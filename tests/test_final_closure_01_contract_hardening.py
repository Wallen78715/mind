"""FINAL CLOSURE §5.1–§5.4 — the bridge contract fails closed. Owning checks with positive and negative controls:
version mismatch/missing (5.1), truth-class demands (5.2), WHY/evidence shape (5.3), authority by text (5.4).
The validators check shape and authority only and never connect anything (platform law) — that stays true here."""
import unittest

from mind_universe import contracts as ct
from mind_universe.platform import MindPlatform, PLATFORM_API_VERSION

REQ = {"request_id": "r1", "platform_api_version": PLATFORM_API_VERSION, "domain": "WORLD", "purpose": "p", "minimum_data": [],
       "epistemic_class_required": "OBSERVATION", "evidence_ids": [], "provenance": {}, "authority": "NONE", "expiry": 1}
RESP = {"request_id": "r1", "platform_api_version": PLATFORM_API_VERSION, "payload": {}, "epistemic_class": "OBSERVATION",
        "evidence_ids": [], "provenance": {}, "limitations": [], "authority": "NONE"}


class VersionFailClosedTests(unittest.TestCase):          # §5.1
    def test_positive_control_exact_version_is_valid(self):
        self.assertEqual(ct.validate_bridge_request(REQ), [])
        self.assertEqual(ct.validate_bridge_response(RESP), [])

    def test_missing_version_is_not_assumed_compatible(self):
        v = ct.validate_bridge_request({k: x for k, x in REQ.items() if k != "platform_api_version"})
        self.assertTrue(any("missing platform_api_version" in s and "never assumed" in s for s in v), v)

    def test_wrong_major_fails_closed(self):
        v = ct.validate_bridge_request(dict(REQ, platform_api_version="2.0.0"))
        self.assertTrue(any("MAJOR" in s and "fail closed" in s for s in v), v)

    def test_newer_minor_than_this_platform_fails_closed(self):
        maj, mn, _ = (int(x) for x in PLATFORM_API_VERSION.split("."))
        v = ct.validate_bridge_request(dict(REQ, platform_api_version="%d.%d.0" % (maj, mn + 1)))
        self.assertTrue(any("newer than this platform" in s for s in v), v)

    def test_older_minor_is_compatible_by_the_declared_additive_policy(self):
        maj, mn, _ = (int(x) for x in PLATFORM_API_VERSION.split("."))
        if mn == 0:
            self.skipTest("no older minor exists for MAJOR %d" % maj)
        self.assertEqual(ct.validate_bridge_request(dict(REQ, platform_api_version="%d.%d.0" % (maj, mn - 1))), [])

    def test_malformed_and_non_string_versions_fail_closed(self):
        for bad in ("latest", "1.4", 1.4, None, "", "v1.4.0"):
            v = ct.validate_bridge_request(dict(REQ, platform_api_version=bad))
            self.assertTrue(v and "platform_api_version" in v[0], (bad, v))

    def test_a_response_must_be_stamped_with_the_exact_platform_version(self):
        self.assertTrue(ct.validate_bridge_response({k: x for k, x in RESP.items() if k != "platform_api_version"}))
        self.assertTrue(ct.validate_bridge_response(dict(RESP, platform_api_version="1.0.0")))
        self.assertEqual(ct.validate_bridge_response(RESP), [])

    def test_the_policy_is_declared_not_invented(self):
        self.assertIn("MAJOR must match", ct.PLATFORM_API_VERSION_POLICY)
        self.assertIn("minors are additive", ct.PLATFORM_API_VERSION_POLICY)


class TruthClassLaunderingTests(unittest.TestCase):       # §5.2
    def test_a_request_cannot_demand_fact_or_canon(self):
        for c in ("FACT", "CANON"):
            self.assertTrue(any("cannot demand FACT/CANON" in s for s in ct.validate_bridge_request(dict(REQ, epistemic_class_required=c))), c)

    def test_a_response_cannot_assert_fact_or_canon(self):
        for c in ("FACT", "CANON"):
            self.assertTrue(any("never asserts FACT/CANON" in s for s in ct.validate_bridge_response(dict(RESP, epistemic_class=c))), c)

    def test_observation_and_derived_classes_pass(self):
        for c in ("OBSERVATION", "DERIVED_VIEW", "UNKNOWN"):
            self.assertEqual(ct.validate_bridge_request(dict(REQ, epistemic_class_required=c)), [], c)
            self.assertEqual(ct.validate_bridge_response(dict(RESP, epistemic_class=c)), [], c)


class WhyProvenanceShapeTests(unittest.TestCase):          # §5.3
    def test_stripped_or_malformed_evidence_ids_do_not_serialize_as_valid(self):
        for bad in (None, "ev-1", [""], [1], [{"id": "x"}]):
            self.assertTrue(ct.validate_bridge_response(dict(RESP, evidence_ids=bad)), bad)
            self.assertTrue(ct.validate_bridge_request(dict(REQ, evidence_ids=bad)), bad)

    def test_provenance_must_be_a_mapping(self):
        for bad in (None, "screenplay", []):
            self.assertTrue(any("provenance must be a mapping" in s for s in ct.validate_bridge_response(dict(RESP, provenance=bad))), bad)

    def test_well_formed_evidence_passes(self):
        self.assertEqual(ct.validate_bridge_response(dict(RESP, evidence_ids=["ev-1", "ev-2"], provenance={"source": "screenplay:x"})), [])


class AuthorityByTextTests(unittest.TestCase):             # §5.4
    def test_authority_words_confer_nothing(self):
        for word in ("APPROVED", "AUTHORIZED", "LIVE", "SAFE", "CERTIFIED", "REVIEWED", "EXECUTE", "FOUNDER", "EBRAHIM", "captain", ""):
            v = ct.validate_bridge_request(dict(REQ, authority=word))
            self.assertTrue(any("confer nothing" in s for s in v), (word, v))

    def test_only_none_or_a_founder_statement_id_shape_is_accepted(self):
        self.assertEqual(ct.validate_bridge_request(dict(REQ, authority="NONE")), [])
        self.assertEqual(ct.validate_bridge_request(dict(REQ, authority=None)), [])
        self.assertEqual(ct.validate_bridge_request(dict(REQ, authority="0123456789abcdef0123456789abcdef")), [])
        self.assertTrue(ct.validate_bridge_request(dict(REQ, authority="0123456789ABCDEF0123456789ABCDEF")))   # not the id alphabet

    def test_responses_never_carry_authority_whatever_the_text(self):
        for word in ("APPROVED", "FOUNDER", "0123456789abcdef0123456789abcdef"):
            self.assertTrue(any("carry no authority" in s for s in ct.validate_bridge_response(dict(RESP, authority=word))), word)

    def test_validating_still_connects_nothing(self):
        r = MindPlatform.validate_bridge_request(REQ)
        self.assertEqual((r["valid"], r["truth"]), (True, "OBSERVATION"))
        self.assertNotIn("connected", r)


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------------------------------
# §020/§041 — the assurance instrument itself: a no-op control must survive and the campaign must say so
# ---------------------------------------------------------------------------------------------------
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "scripts"))
import mu_mutation as _mm


class HarnessControlAwarenessTests(unittest.TestCase):
    RESTORED = {"worktree_restored": True, "index_restored": True, "head_unchanged": True, "tags_unchanged": True}

    def _ev(self, **counts):
        s = {k: 0 for k in _mm.VERDICTS}; s.update({"CONTROL_SURVIVED": 0, "CONTROL_KILLED": 0}); s.update(counts)
        return {"summary": s, "restoration": dict(self.RESTORED), "total": sum(counts.values())}

    def test_a_surviving_control_is_a_pass_not_a_survivor(self):
        ok, why = _mm.evaluate_campaign(self._ev(KILLED=7, CONTROL_SURVIVED=1))
        self.assertTrue(ok, why)

    def test_a_killed_control_fails_the_campaign_for_the_right_reason(self):
        ok, why = _mm.evaluate_campaign(self._ev(KILLED=7, CONTROL_KILLED=1))
        self.assertFalse(ok); self.assertIn("does not discriminate", why)

    def test_a_surviving_defect_still_fails(self):
        ok, why = _mm.evaluate_campaign(self._ev(KILLED=6, SURVIVED=1, CONTROL_SURVIVED=1))
        self.assertFalse(ok); self.assertIn("non-control", why)

    def test_an_unrestored_tree_fails(self):
        ev = self._ev(KILLED=1); ev["restoration"]["head_unchanged"] = False
        self.assertFalse(_mm.evaluate_campaign(ev)[0])

    def test_controls_are_recognised_by_family_not_by_name(self):
        self.assertTrue(_mm.is_control({"family": "CONTROL_MUST_SURVIVE[]"}))
        self.assertFalse(_mm.is_control({"family": "MISSING_VERSION_ASSUMED_COMPATIBLE[test_x]"}))
        self.assertFalse(_mm.is_control({"name": "fc1_CONTROL_comment_only", "family": "DEFECT[test_x]"}))

    def test_the_registered_control_is_a_real_no_op(self):
        ctl = [m for m in _mm.FINAL_CLOSURE_01_MUTATIONS if _mm.is_control(m)]
        self.assertEqual(len(ctl), 1)
        old, new = ctl[0][2], ctl[0][3]
        self.assertTrue(old.lstrip().startswith("#") and new.lstrip().startswith("#"), "the control must edit a comment only")
        self.assertNotEqual(old, new)

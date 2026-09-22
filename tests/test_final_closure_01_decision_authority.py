"""FINAL CLOSURE census row 22 / PRE-EXTERNAL §009, §013 (default law) and row 18 (unplug) — what counts as a decision.

Canon: deciding is a founder act, verified through the read-only Authority adapter. REPRODUCED on the candidate: the
authority model lets the founder ACTOR file CAPABILITY_RESULT, SYSTEM_POLICY and CAPTAIN_RECOMMENDATION statements, and
decide() checked the actor alone — so model, system or captain output filed under the founder's name decided. Now a
decision needs the founder actor AND one of canon's founder statement types. All five founder types still decide (no
redefinition); PREFERENCE-as-decision stays an open Founder question. Design adopted from the preserved proposal of the
unobserved execution after reproduction under observation."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from captain_mind.authority import Actor, AuthorityModel, FOUNDER_ONLY, StatementType
from captain_mind.persistence import Store
from mind_universe import adapters_readonly as ro, epistemic as ep
from mind_universe.platform import MindPlatform
from mind_universe.production_mind import ProductionMind, ProductionMindError


class DecisionAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fc1-cb-")
        self.P = MindPlatform(os.path.join(self.tmp, "rt"), "u1")
        cap = os.path.join(self.tmp, "captain")
        self.auth = AuthorityModel(Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl")))
        self.reader = ro.AuthorityReadAdapter(self.auth, self.P.universe.universe_id)
        self.P.register_source("n:", "NOTES", "v1", "read", family_prefix=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def prov(self):
        return ep.make_provenance("n:v1", "NOTES", self.P.universe.universe_id, "v1", "read", source_family="n:")

    def open_decision(self, title="lock the harbour"):
        return self.P.production.decision(title, provenance=self.prov())["decision_id"]

    def state(self, did):
        return {d["decision_id"]: d for d in self.P.production.decisions_report()["decisions"]}[did]["state"]

    def test_non_founder_statement_types_never_decide_even_filed_by_the_founder(self):
        for st in (StatementType.CAPABILITY_RESULT, StatementType.SYSTEM_POLICY, StatementType.CAPTAIN_RECOMMENDATION):
            sid = self.auth.record(Actor.EBRAHIM, st, "x", "y")["id"]
            did = self.open_decision("via " + st.value)
            with self.assertRaises(ProductionMindError) as cm:
                self.P.production.decide(did, sid, self.reader)
            self.assertIn("a %s is not a decision" % st.value, str(cm.exception))
            self.assertEqual(self.state(did), "OPEN")

    def test_every_founder_type_decides_as_canon_did_and_the_type_is_recorded(self):
        for st in sorted(FOUNDER_ONLY, key=lambda t: t.value):
            sid = self.auth.record(Actor.EBRAHIM, st, "x", "y")["id"]
            r = self.P.production.decide(self.open_decision("via " + st.value), sid, self.reader)
            self.assertEqual((r["state"], r["decided_by"], r.get("decided_by_type")), ("DECIDED", sid, st.value))

    def test_the_decision_types_are_canons_founder_types(self):
        self.assertEqual(set(ProductionMind.FOUNDER_DECISION_STATEMENT_TYPES), {t.value for t in FOUNDER_ONLY})

    def test_a_captain_statement_does_not_decide(self):
        sid = self.auth.record(Actor.CAPTAIN, StatementType.CAPTAIN_RECOMMENDATION, "x", "y")["id"]
        did = self.open_decision()
        with self.assertRaises(ProductionMindError):
            self.P.production.decide(did, sid, self.reader)
        self.assertEqual(self.state(did), "OPEN")

    def test_a_forged_statement_id_does_not_decide(self):
        did = self.open_decision()
        with self.assertRaises(ProductionMindError):
            self.P.production.decide(did, "0123456789abcdef0123456789abcdef", self.reader)
        self.assertEqual(self.state(did), "OPEN")

    def test_unplugged_authority_adapter_decides_nothing(self):          # row 18: absence fails closed
        sid = self.auth.record(Actor.EBRAHIM, StatementType.EBRAHIM_APPROVAL, "x", "y")["id"]
        did = self.open_decision()
        with self.assertRaises(ProductionMindError):
            self.P.production.decide(did, sid, None)
        self.assertEqual(self.state(did), "OPEN")


class UnpluggedTruthTests(unittest.TestCase):
    """Row 18: with every optional external seam absent, MIND still works and says exactly what is absent."""

    def test_doctor_reports_every_absent_system_truthfully(self):
        tmp = tempfile.mkdtemp(prefix="fc1-unplug-")
        try:
            P = MindPlatform(os.path.join(tmp, "rt"), "u1")
            d = P.doctor()
            self.assertEqual(d["captain"]["write"], "FORBIDDEN")
            self.assertEqual(d["captain"]["bridge"], "NONE")
            self.assertEqual(d["hollywood_zero"]["status"], "NOT CONNECTED")
            self.assertEqual(d["model_provider"]["state"], "NOT_CONFIGURED")
            self.assertTrue(all(v == "OFF" for v in d["layer_iii"]["states"].values()))
            rep = P.ingest("INT. ROOM - DAY\n\nNIA, 11, watches.\n\nNIA\nWe should go.\n", fmt="fountain", name="t.fountain")
            self.assertTrue(rep["scenes"] if "scenes" in rep else rep)
            self.assertEqual(len(P.report("scenes")["scenes"]), 1)    # the core works with nothing connected
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()

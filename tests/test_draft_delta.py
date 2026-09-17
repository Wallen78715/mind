"""MU-DRAFT-01 Step 3 — the draft delta report: "I rewrote a scene, what did that touch?"

The property that matters most here is the FRAMING: MIND reports IMPACT, never a verdict. It cannot know
whether a rewrite invalidated a conclusion — only that the conclusion rests on text that changed. Findings
must read "this rests on a scene you rewrote", never "this is now wrong".
"""
import tempfile
import unittest

from mind_universe.platform import MindPlatform
from mind_universe.epistemic import make_provenance
from mind_universe import draft_carry as DC, draft_delta as DD

D1 = ("Title: T\n\nINT. STUDY - NIGHT\n\nALEX\nThe boathouse.\n\nINT. KITCHEN - DAY\n\nSAM\nNothing.\n\n"
      "INT. GARAGE - NIGHT\n\nALEX\nHere.\n")
D2 = ("Title: T\n\nINT. STUDY - NIGHT\n\nALEX\nThe boathouse. Always.\n\nINT. KITCHEN - DAY\n\nSAM\nNothing.\n\n"
      "INT. DOCK - DAWN\n\nSAM\nRight.\n")


def _built(uid):
    P = MindPlatform(tempfile.mkdtemp(), uid)
    P.ingest(D1, name="t.fountain")
    P.register_source("n:", "NOTES", "1", "a", family_prefix=True)
    pv = make_provenance("n:notes", "NOTES", uid, "1", "x", source_family="n:")
    alex = P.universe.resolve_name("ALEX")["candidates"][0]
    for r, t in (("S1", 1.0), ("S2", 2.0), ("S3", 3.0)):
        P.anchor(r, t, "n:notes")
    P.film.mark("S1", "the letter", "SETUP", "n:notes#m1", pv)    # CHANGED scene
    P.film.mark("S2", "the key", "SETUP", "n:notes#m2", pv)       # UNCHANGED scene
    P.film.mark("S3", "the crowbar", "SETUP", "n:notes#m3", pv)   # REMOVED scene (ref reused by DOCK)
    obj = P.universe.create_entity("OBJECT", "Suitcase", pv)["entity_id"]
    P.production.observe_attribute(obj, "S1", "LOCATION", "STUDY", "n:notes#o1", pv)
    prop = P.knowledge.proposition(alex, "MONEY", "BOATHOUSE")
    P.universe.assert_fact(alex, "MONEY", "BOATHOUSE", pv, valid_from=1.0)
    P.knowledge.acquire(alex, prop, "KNOWS", "OBSERVATION", 1.0, "n:notes#S1", pv)
    P.film.audience_learns(prop, "S1", pv)
    before = DC.snapshot(P)
    P.ingest(D2, name="t.fountain")
    plan = DC.plan_carry_forward(P, before)
    DC.apply_carry_forward(P, plan, "n:notes")
    return P, plan, DD.delta_report(P, plan)


class DraftDeltaTests(unittest.TestCase):
    def setUp(self):
        self.P, self.plan, self.report = _built("delta-%d" % id(self))

    def _labels(self, status):
        return [f["label"] for f in self.report["findings"] if f["status"] == status]

    def test_analysis_in_an_unchanged_scene_is_not_reported(self):
        """The key must NOT appear: its scene is unchanged, so the rewrite did not touch it. Reporting it
        would bury the real findings in noise."""
        all_labels = [f["label"] for f in self.report["findings"]]
        self.assertFalse(any("the key" in l for l in all_labels),
                         "analysis in an UNCHANGED scene was reported as touched")

    def test_analysis_drawn_from_a_rewritten_scene_is_reported(self):
        rests = self._labels(DD.RESTS_ON_CHANGED)
        self.assertTrue(any("the letter" in l for l in rests), "a setup in the rewritten scene was not flagged")
        self.assertTrue(any("money" in l for l in rests), "an audience reveal from the rewritten scene was not flagged")

    def test_mis_attached_analysis_is_reported(self):
        mis = self._labels(DD.MIS_ATTACHED)
        self.assertTrue(any("the crowbar" in l for l in mis),
                        "analysis now keyed to a different scene was not flagged as mis-attached")

    def test_continuity_uses_names_not_raw_ids(self):
        cont = [f["label"] for f in self.report["findings"] if f["kind"] == "continuity"]
        self.assertTrue(cont, "no continuity finding produced")
        self.assertTrue(any("Suitcase" in l for l in cont), "continuity finding did not resolve the entity name")
        self.assertFalse(any(l.startswith("ent_") for l in cont), "a raw internal id leaked into a filmmaker-facing label")

    def test_acquisitions_are_flagged_only_via_named_evidence_not_timing(self):
        """Acquisitions are not scene-keyed. One may be flagged ONLY because its evidence id names a changed
        scene — never inferred from story time, which would be guessing."""
        acq = [f for f in self.report["findings"] if f["kind"] == "character knowledge"]
        self.assertTrue(acq)
        for f in acq:
            self.assertIn("evidence", f)
            self.assertIn("not inferred from timing", f["note"])

    def test_report_states_impact_never_a_verdict(self):
        text = DD.render(self.report)
        self.assertIn("what your changes TOUCHED", text)
        self.assertIn("not claiming any of it is now wrong", text)
        self.assertIn("will not guess", text)
        for forbidden in ("is now wrong", "invalid", "broken", "must be fixed"):
            body = "\n".join(l for l in text.splitlines() if not l.startswith("MIND is telling you"))
            self.assertNotIn(forbidden, body.lower(), "the delta report stated a verdict: %r" % forbidden)

    def test_no_findings_when_nothing_was_touched(self):
        """An identical re-ingest touches nothing; the report must say so plainly rather than invent findings."""
        P = MindPlatform(tempfile.mkdtemp(), "untouched")
        P.ingest(D1, name="t.fountain")
        P.register_source("n:", "NOTES", "1", "a", family_prefix=True)
        pv = make_provenance("n:notes", "NOTES", "untouched", "1", "x", source_family="n:")
        P.film.mark("S2", "the key", "SETUP", "n:notes#m", pv)
        before = DC.snapshot(P)
        P.ingest(D1, name="t.fountain")
        plan = DC.plan_carry_forward(P, before)
        rep = DD.delta_report(P, plan)
        self.assertEqual(rep["findings"], [])
        self.assertIn("touched no recorded analysis", DD.render(rep))


if __name__ == "__main__":
    unittest.main()

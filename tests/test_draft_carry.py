"""MU-DRAFT-01 Step 1+2 — draft carry-forward with honest degradation.

Motivated by a measured defect: because scene refs are REUSED POSITIONALLY across drafts, analysis keyed to a
ref could silently end up attached to a DIFFERENT scene. Demonstrated before this module existed — a setup
marked in `INT. GARAGE - NIGHT` (S3, draft 1) pointed at `INT. DOCK - DAWN` (S3, draft 2). That is corrupted
analysis presented as current, which is worse than losing it.

The rule under test: analysis is carried ONLY where the scene is provably the same and unchanged; everything
else is reported as NEEDS_REVIEW / MIS_ATTACHED / ORPHANED, never silently kept and never guessed.
"""
import tempfile
import unittest

from mind_universe.platform import MindPlatform
from mind_universe.epistemic import make_provenance
from mind_universe import draft_carry as DC

DRAFT_1 = ("Title: T\n\nINT. STUDY - NIGHT\n\nALEX\nThe boathouse.\n\n"
           "INT. KITCHEN - DAY\n\nSAM\nNothing.\n\nINT. GARAGE - NIGHT\n\nALEX\nHere.\n")
# STUDY changed · KITCHEN identical · GARAGE removed · DOCK added (and it reuses ref S3)
DRAFT_2 = ("Title: T\n\nINT. STUDY - NIGHT\n\nALEX\nThe boathouse. Always.\n\n"
           "INT. KITCHEN - DAY\n\nSAM\nNothing.\n\nINT. DOCK - DAWN\n\nSAM\nRight.\n")


def _project_with_analysis(uid):
    P = MindPlatform(tempfile.mkdtemp(), uid)
    P.ingest(DRAFT_1, name="t.fountain")
    P.register_source("n:", "NOTES", "1", "analyst", family_prefix=True)
    pv = make_provenance("n:notes", "NOTES", uid, "1", "analysis", source_family="n:")
    for ref, t in (("S1", 1.0), ("S2", 2.0), ("S3", 3.0)):
        P.anchor(ref, t, "n:notes")
    P.film.mark("S3", "the crowbar", "SETUP", "n:notes#m", pv)   # setup in the scene that gets REMOVED
    return P


def _by_status(plan, status):
    return [d for d in plan["decisions"] if d["status"] == status]


class DraftCarryForwardTests(unittest.TestCase):
    def setUp(self):
        self.P = _project_with_analysis("carry-%d" % id(self))
        self.before = DC.snapshot(self.P)
        self.P.ingest(DRAFT_2, name="t.fountain")
        self.plan = DC.plan_carry_forward(self.P, self.before)

    def test_a_new_draft_destroys_anchors_without_carry_forward(self):
        """The problem this module exists to solve — asserted so it cannot silently stop being true."""
        live = self.P.report("scenes")["scenes"]
        self.assertTrue(all(s["story_time"] is None for s in live),
                        "supersession no longer clears anchors — re-examine whether carry-forward is still needed")

    def test_unchanged_scene_is_carried(self):
        carried = _by_status(self.plan, DC.CARRIED)
        self.assertEqual([d["heading"] for d in carried], ["INT. KITCHEN - DAY"])
        result = DC.apply_carry_forward(self.P, self.plan, "n:notes")
        self.assertEqual(result["carried"], 1)
        kitchen = [s for s in self.P.report("scenes")["scenes"] if s["heading"] == "INT. KITCHEN - DAY"][0]
        self.assertEqual(kitchen["story_time"], 2.0, "the unchanged scene's anchor was not restored")

    def test_changed_scene_is_not_carried_but_flagged(self):
        review = _by_status(self.plan, DC.NEEDS_REVIEW)
        self.assertIn("INT. STUDY - NIGHT", [d["heading"] for d in review])
        DC.apply_carry_forward(self.P, self.plan, "n:notes")
        study = [s for s in self.P.report("scenes")["scenes"] if s["heading"] == "INT. STUDY - NIGHT"][0]
        self.assertIsNone(study["story_time"],
                          "a CHANGED scene was carried — conclusions from replaced text must not be restored")

    def test_mis_attachment_is_detected(self):
        """The corruption case: S3 was GARAGE, is now DOCK. Analysis still keyed to S3 must be called out."""
        mis = _by_status(self.plan, DC.MIS_ATTACHED)
        self.assertEqual(len(mis), 1)
        self.assertEqual(mis[0]["heading"], "INT. DOCK - DAWN")
        self.assertEqual(mis[0]["previous_heading"], "INT. GARAGE - NIGHT")

    def test_removed_scene_is_orphaned_and_its_lost_analysis_is_surfaced(self):
        orph = _by_status(self.plan, DC.ORPHANED)
        self.assertEqual([d["heading"] for d in orph], ["INT. GARAGE - NIGHT"])
        self.assertEqual([m["element"] for m in orph[0]["marks"]], ["the crowbar"],
                         "the analysis lost with the removed scene was not surfaced to the filmmaker")

    def test_a_changed_scene_is_not_also_reported_as_orphaned(self):
        """Reporting a changed scene as both NEEDS_REVIEW and ORPHANED would overstate what was lost."""
        orph_headings = [d["heading"] for d in _by_status(self.plan, DC.ORPHANED)]
        self.assertNotIn("INT. STUDY - NIGHT", orph_headings)

    def test_render_never_overstates_what_was_carried(self):
        result = DC.apply_carry_forward(self.P, self.plan, "n:notes")
        text = DC.render(self.plan, result)
        self.assertIn("CARRIED", text)
        self.assertIn("NEEDS REVIEW", text)
        self.assertIn("MIS-ATTACHED", text)
        self.assertIn("ORPHANED", text)
        self.assertIn("Applied: 1 carried", text)
        self.assertIn("does not guess", text)

    def test_signature_is_scoped_to_the_current_draft(self):
        """Superseded dialogue persists in the store; if the signature included it, an UNCHANGED scene would
        look changed. Guards the fix for exactly that bug."""
        version = DC.current_source_version(self.P)
        self.assertIsNotNone(version)
        scoped = DC._dialogue_by_scene(self.P, version)
        unscoped = DC._dialogue_by_scene(self.P, None)
        self.assertNotEqual(scoped, unscoped, "old-draft dialogue is no longer distinguishable from the current "
                                              "draft — the carry-forward signature would silently break")


class DraftCarryIdenticalDraftTests(unittest.TestCase):
    def test_identical_reingest_is_a_safe_no_op(self):
        """A byte-identical re-ingest does NOT supersede (same content hash = same version), so no analysis is
        ever lost and there is nothing to carry. Carry-forward must therefore be a safe no-op: it classifies
        every scene as CARRIED, the engine correctly refuses redundant re-anchoring via its overwrite
        protection, and the existing anchors survive untouched. The property under test is that carry-forward
        cannot DAMAGE an already-correct state."""
        P = _project_with_analysis("identical")
        before = DC.snapshot(P)
        P.ingest(DRAFT_1, name="t.fountain")     # byte-identical re-ingest
        plan = DC.plan_carry_forward(P, before)
        self.assertEqual(sorted({d["status"] for d in plan["decisions"]}), [DC.CARRIED],
                         "an identical draft produced a non-CARRIED classification")
        anchors_before = {s["scene_ref"]: s["story_time"] for s in P.report("scenes")["scenes"]}
        self.assertTrue(all(v is not None for v in anchors_before.values()),
                        "an identical re-ingest unexpectedly cleared anchors")
        DC.apply_carry_forward(P, plan, "n:notes")
        anchors_after = {s["scene_ref"]: s["story_time"] for s in P.report("scenes")["scenes"]}
        self.assertEqual(anchors_after, anchors_before,
                         "carry-forward altered an already-correct state")


if __name__ == "__main__":
    unittest.main()


class DraftCarryFinalDraftParityTests(unittest.TestCase):
    """MU-DRAFT-01 Step 4: carry-forward and the delta report must work for Final Draft users too. Before
    Step 4, FDX supersession was refused outright, so FDX users could reach NONE of steps 1-3."""

    @staticmethod
    def _fdx(study_line, third_scene):
        return ('<FinalDraft><Content>'
                '<Paragraph Type="Scene Heading"><Text>INT. STUDY - NIGHT</Text></Paragraph>'
                '<Paragraph Type="Character"><Text>ALEX</Text></Paragraph>'
                '<Paragraph Type="Dialogue"><Text>%s</Text></Paragraph>'
                '<Paragraph Type="Scene Heading"><Text>INT. KITCHEN - DAY</Text></Paragraph>'
                '<Paragraph Type="Character"><Text>SAM</Text></Paragraph>'
                '<Paragraph Type="Dialogue"><Text>Nothing.</Text></Paragraph>'
                '%s</Content></FinalDraft>' % (study_line, third_scene))

    GARAGE = ('<Paragraph Type="Scene Heading"><Text>INT. GARAGE - NIGHT</Text></Paragraph>'
              '<Paragraph Type="Character"><Text>ALEX</Text></Paragraph>'
              '<Paragraph Type="Dialogue"><Text>Here.</Text></Paragraph>')
    DOCK = ('<Paragraph Type="Scene Heading"><Text>INT. DOCK - DAWN</Text></Paragraph>'
            '<Paragraph Type="Character"><Text>SAM</Text></Paragraph>'
            '<Paragraph Type="Dialogue"><Text>Right.</Text></Paragraph>')

    def test_fdx_draft_change_carries_and_degrades_exactly_like_fountain(self):
        P = MindPlatform(tempfile.mkdtemp(), "fdx-parity")
        P.ingest(self._fdx("The boathouse.", self.GARAGE), fmt="finaldraft", name="l.fdx")
        P.register_source("n:", "NOTES", "1", "a", family_prefix=True)
        pv = make_provenance("n:notes", "NOTES", "fdx-parity", "1", "x", source_family="n:")
        for ref, t in (("S1", 1.0), ("S2", 2.0), ("S3", 3.0)):
            P.anchor(ref, t, "n:notes")
        P.film.mark("S3", "the crowbar", "SETUP", "n:notes#m", pv)
        before = DC.snapshot(P)
        P.ingest(self._fdx("The boathouse. Always.", self.DOCK), fmt="finaldraft", name="l.fdx")
        plan = DC.plan_carry_forward(P, before)
        statuses = {d["heading"]: d["status"] for d in plan["decisions"]}
        self.assertEqual(statuses.get("INT. KITCHEN - DAY"), DC.CARRIED)
        self.assertEqual(statuses.get("INT. STUDY - NIGHT"), DC.NEEDS_REVIEW)
        self.assertEqual(statuses.get("INT. DOCK - DAWN"), DC.MIS_ATTACHED)
        self.assertEqual(statuses.get("INT. GARAGE - NIGHT"), DC.ORPHANED)
        result = DC.apply_carry_forward(P, plan, "n:notes")
        self.assertEqual(result["carried"], 1)
        kitchen = [s for s in P.report("scenes")["scenes"] if s["heading"] == "INT. KITCHEN - DAY"][0]
        self.assertEqual(kitchen["story_time"], 2.0, "FDX carry-forward did not restore the unchanged anchor")

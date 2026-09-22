"""FINAL CLOSURE census row 17 (PRE-EXTERNAL §012) — invalidation mechanisms reconciled.

Two mechanisms answered 'which screenplay version is current?': MetaMind's source register (advanced with evidence on
every ingest; drives every staleness audit) and draft_carry's inference from the most recently recorded dialogue line.
REPRODUCED: a new draft that removes every line of dialogue left the inference on the OLD draft, and the carry-forward
plan called both changed scenes 'CARRIED — scene content is unchanged between drafts'. The map of every mechanism and
its scope is mega/MIND_FINAL_CLOSURE_01_INVALIDATION_MAP.md."""
import os
import shutil
import tempfile
import unittest

from mind_universe import draft_carry as dc
from mind_universe.platform import MindPlatform

DRAFT1 = "INT. ROOM - DAY\n\nNIA\nThe key is in the harbour.\n\nINT. HALL - NIGHT\n\nBEN\nStay here.\n"


class CarryForwardCurrencyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fc1-inv-")
        self.P = MindPlatform(os.path.join(self.tmp, "rt"), "f")
        self.P.ingest(DRAFT1, fmt="fountain", name="draft.fountain")
        self.before = dc.snapshot(self.P)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def plan(self, draft2):
        self.P.ingest(draft2, fmt="fountain", name="draft.fountain")
        return {d["new_scene_ref"]: d for d in dc.plan_carry_forward(self.P, self.before)["decisions"]}

    def test_a_draft_that_removes_all_dialogue_is_not_called_unchanged(self):
        plan = self.plan("INT. ROOM - DAY\n\nNia looks at the door. Nobody speaks.\n\nINT. HALL - NIGHT\n\nBen waits in silence.\n")
        self.assertEqual({ref: d["status"] for ref, d in plan.items()}, {"S1": "NEEDS_REVIEW", "S2": "NEEDS_REVIEW"})

    def test_the_unchanged_scene_still_carries_and_the_changed_one_needs_review(self):
        plan = self.plan("INT. ROOM - DAY\n\nNia looks at the door. Nobody speaks.\n\nINT. HALL - NIGHT\n\nBEN\nStay here.\n")
        self.assertEqual((plan["S1"]["status"], plan["S2"]["status"]), ("NEEDS_REVIEW", "CARRIED"))

    def test_carry_forward_currency_agrees_with_the_source_register_and_the_live_scenes(self):
        for draft in (None, "INT. ROOM - DAY\n\nNobody speaks.\n"):
            if draft:
                self.P.ingest(draft, fmt="fountain", name="draft.fountain")
            register = self.P.meta1._load("sources")
            live = {s["provenance"]["source_version"] for s in self.P.report("scenes")["scenes"]}
            self.assertEqual(len(live), 1)
            if draft is None:      # before any supersession the register holds no move; the live draft is the only version
                self.assertNotIn("screenplay:draft", register)
            else:
                self.assertEqual(dc.current_source_version(self.P), register["screenplay:draft"])
            self.assertEqual(dc.current_source_version(self.P), live.pop())


if __name__ == "__main__":
    unittest.main()

"""MU-REHEARSE-NARRATIVE — the guarantees that fire when a human models a real story.

Written after rehearsing MIND against an ORIGINAL screenplay with genuine narrative structure (a lie that
persists, asymmetric knowledge, an object that moves, a revision). The rehearsal found no product defect —
but the engine caught FOUR modelling errors I made while entering the story, and each refusal is a real
narrative-logic guarantee worth pinning permanently:

  1. FALSE BELIEF IS DERIVED, NOT ASSERTED. `acquire()` takes KNOWS/BELIEVES/SUSPECTS only; a false belief is
     what you get when a character believes something the world contradicts. You cannot simply declare one.
  2. NO TELEPATHY. Knowledge acquired by CONVERSATION requires a NAMED source character — you cannot record
     that someone came to believe something without saying who told them.
  3. TEMPORAL CAUSALITY IN RELAY. A character cannot relay knowledge they acquired at the same instant:
     "source character acquired it at the same instant; cannot have relayed it yet."
  4. YOU CANNOT RELAY WHAT YOU DO NOT HOLD. The named source must actually hold the proposition at that
     story time: "source character does not hold the proposition at that time."

These are the properties that make MIND's knowledge model worth having, and they are exactly the ones a
filmmaker's data-entry mistakes will hit first.
"""
import tempfile
import unittest

from mind_universe.platform import MindPlatform
from mind_universe.epistemic import make_provenance
from mind_universe import knowledge as K

SCREENPLAY = ("Title: THE HARBOUR LEDGER\n\n"
              "INT. HARBOUR OFFICE - NIGHT\n\nMARA\nThe ledger goes in the safe.\n\n"
              "DECLAN\nAnd if the auditors come?\n\n"
              "EXT. QUAY - DAWN\n\nDECLAN\nShe keeps it in the boathouse.\n\n"
              "PRIYA\nYou're certain?\n")


class _Story(unittest.TestCase):
    def setUp(self):
        self.P = MindPlatform(tempfile.mkdtemp(), "narrative-%d" % id(self))
        self.P.ingest(SCREENPLAY, name="harbour.fountain")
        self.P.register_source("n:", "NOTES", "1", "analyst", family_prefix=True)
        self.pv = make_provenance("n:s", "NOTES", "narrative", "1", "x", source_family="n:")
        self.scenes = sorted(self.P.report("scenes")["scenes"], key=lambda s: s["screen_order"])
        for s in self.scenes:
            self.P.anchor(s["scene_ref"], float(s["screen_order"]), "n:s")
        nm = {self.P.universe.entity(x)["display_name"]: x for s in self.scenes for x in s["characters"]}
        self.MARA, self.DECLAN, self.PRIYA = nm["MARA"], nm["DECLAN"], nm["PRIYA"]
        self.P.universe.assert_fact(self.MARA, "LEDGER_LOCATION", "SAFE", self.pv, valid_from=1.0)
        self.truth = self.P.knowledge.proposition(self.MARA, "LEDGER_LOCATION", "SAFE")
        self.lie = self.P.knowledge.proposition(self.MARA, "LEDGER_LOCATION", "BOATHOUSE")


class NarrativeLogicGuaranteesTests(_Story):
    def test_a_false_belief_cannot_be_asserted_only_derived(self):
        with self.assertRaises(K.KnowledgeError):
            self.P.knowledge.acquire(self.DECLAN, self.lie, "FALSE_BELIEF", "OBSERVATION",
                                     2.0, "n:s#2", self.pv)

    def test_a_false_belief_IS_derived_from_the_world_truth(self):
        self.P.knowledge.acquire(self.DECLAN, self.lie, "BELIEVES", "OBSERVATION", 1.5, "n:s#2", self.pv)
        self.assertEqual(self.P.knowledge.state_of(self.DECLAN, self.lie, 3.0)["state"], "FALSE_BELIEF",
                         "believing something the world contradicts did not derive a false belief")

    def test_conversation_requires_a_named_source_character(self):
        """No telepathy: you cannot record that someone came to believe something without saying who told them."""
        with self.assertRaises(K.TelepathyRefused):
            self.P.knowledge.acquire(self.PRIYA, self.lie, "BELIEVES", "CONVERSATION",
                                     2.0, "n:s#2", self.pv)

    def test_a_character_cannot_relay_what_they_learned_in_the_same_instant(self):
        """Temporal causality: the source must have known it BEFORE passing it on."""
        self.P.knowledge.acquire(self.DECLAN, self.lie, "BELIEVES", "OBSERVATION", 2.0, "n:s#2", self.pv)
        with self.assertRaises(K.TelepathyRefused):
            self.P.knowledge.acquire(self.PRIYA, self.lie, "BELIEVES", "CONVERSATION", 2.0,
                                     "n:s#2", self.pv, from_character=self.DECLAN)

    def test_a_properly_timed_relay_is_accepted(self):
        """The positive control: with the source knowing it first, the relay is recorded."""
        self.P.knowledge.acquire(self.DECLAN, self.lie, "BELIEVES", "OBSERVATION", 1.5, "n:s#2", self.pv)
        self.P.knowledge.acquire(self.PRIYA, self.lie, "BELIEVES", "CONVERSATION", 2.0,
                                 "n:s#2", self.pv, from_character=self.DECLAN)
        self.assertEqual(self.P.knowledge.state_of(self.PRIYA, self.lie, 3.0)["state"], "FALSE_BELIEF")

    def test_learning_the_truth_does_not_silently_retract_the_false_belief(self):
        """A documented CHARACTERISTIC, not a defect: MIND never infers what a character did with new
        information. A character can hold both on record, and the filmmaker is shown both plainly rather than
        MIND guessing that the lie was abandoned."""
        self.P.knowledge.acquire(self.MARA, self.truth, "KNOWS", "OBSERVATION", 1.0, "n:s#1", self.pv)
        self.P.knowledge.acquire(self.DECLAN, self.lie, "BELIEVES", "OBSERVATION", 1.5, "n:s#2", self.pv)
        self.P.knowledge.acquire(self.DECLAN, self.truth, "KNOWS", "CONVERSATION", 5.0, "n:s#5",
                                 self.pv, from_character=self.MARA)
        self.assertEqual(self.P.knowledge.state_of(self.DECLAN, self.lie, 6.0)["state"], "FALSE_BELIEF")
        self.assertEqual(self.P.knowledge.state_of(self.DECLAN, self.truth, 6.0)["state"], "KNOWS")


    def test_a_character_cannot_relay_what_they_do_not_hold(self):
        """A FOURTH guarantee, found the same way: Mara cannot tell Declan the truth unless she holds it at
        that time — "source character does not hold the proposition at that time"."""
        with self.assertRaises(K.TelepathyRefused):
            self.P.knowledge.acquire(self.DECLAN, self.truth, "KNOWS", "CONVERSATION", 5.0, "n:s#5",
                                     self.pv, from_character=self.MARA)


class IronyPositiveControlTests(_Story):
    def test_irony_appears_only_when_the_audience_is_genuinely_ahead(self):
        """During the rehearsal the irony count was 0 — because the audience learned at the same moment the
        characters did. That was the FIXTURE, not a defect. This pins both directions."""
        from mind_workstation import queries as q
        self.P.knowledge.acquire(self.MARA, self.truth, "KNOWS", "OBSERVATION", 1.0, "n:s#1", self.pv)
        self.assertEqual(len(q.audience_view(self.P)["irony"]), 0,
                         "irony was reported before the audience was told anything")
        self.P.knowledge.audience_learns(self.truth, 1.0, self.scenes[0]["scene_ref"], self.pv)
        self.P.film.audience_learns(self.truth, self.scenes[0]["scene_ref"], self.pv)
        irony = q.audience_view(self.P)["irony"]
        self.assertGreater(len(irony), 0,
                           "the audience knows something the characters do not, but no irony was reported")
        for row in irony:
            self.assertIn(row["character_state"], ("DOES_NOT_KNOW", "FALSE_BELIEF", "SUSPECTS"))


if __name__ == "__main__":
    unittest.main()


class DormantDialogueIntegrityTests(_Story):
    """A capability-gating finding: MIND can already distinguish a character who is SINCERELY WRONG from one
    who may be LYING — and it is completely dormant, because nothing links a dialogue line to the proposition
    it claims. Ingestion cannot know what a line asserts; a Fountain parser reads words, not claims.

    These tests pin the capability so it cannot rot while dormant, and document exactly what unlocks it."""

    def _setup_knowledge(self):
        self.P.knowledge.acquire(self.MARA, self.truth, "KNOWS", "OBSERVATION", 1.0, "n:s#1", self.pv)
        self.P.knowledge.acquire(self.DECLAN, self.lie, "BELIEVES", "OBSERVATION", 1.5, "n:s#2", self.pv)

    def test_without_claim_linkage_the_audit_finds_nothing(self):
        """Ingested dialogue alone produces no audit: the lines are there, but nothing says what they claim."""
        self._setup_knowledge()
        audit = self.P.cross.scene_knowledge_audit(self.scenes[0]["scene_ref"])
        self.assertEqual(audit["checked"], [],
                         "the audit checked something without claim linkage — re-examine this finding")

    def test_a_truthful_speaker_reads_consistent(self):
        self._setup_knowledge()
        self.P.character.record_line(self.MARA, self.scenes[0]["scene_ref"],
                                     "The ledger goes in the safe.", "n:s#l", self.pv, claims=[self.truth])
        rows = self.P.cross.scene_knowledge_audit(self.scenes[0]["scene_ref"])["checked"]
        self.assertEqual([r["verdict"] for r in rows], ["CONSISTENT"])

    def test_a_sincerely_wrong_speaker_is_not_called_a_liar(self):
        """Declan believes the lie. He is WRONG, not dishonest — and MIND says exactly that."""
        self._setup_knowledge()
        self.P.character.record_line(self.DECLAN, self.scenes[1]["scene_ref"],
                                     "She keeps it in the boathouse.", "n:s#l", self.pv, claims=[self.lie])
        rows = self.P.cross.scene_knowledge_audit(self.scenes[1]["scene_ref"])["checked"]
        self.assertEqual([r["verdict"] for r in rows], ["SINCERE_BUT_FALSE"])
        self.assertEqual(rows[0]["speaker_state"], "FALSE_BELIEF")

    def test_a_speaker_asserting_what_they_do_not_hold_is_FLAGGED_not_accused(self):
        """The flag is analysis, never an accusation: 'a lie may be intentional; an unsupported claim may be
        a missing path'. MIND surfaces the possibility and leaves the judgement to the filmmaker."""
        self._setup_knowledge()
        self.P.character.record_line(self.MARA, self.scenes[1]["scene_ref"],
                                     "It's in the boathouse.", "n:s#l", self.pv, claims=[self.lie])
        audit = self.P.cross.scene_knowledge_audit(self.scenes[1]["scene_ref"])
        self.assertEqual([r["verdict"] for r in audit["checked"]], ["POSSIBLE_LIE_OR_ERROR"])
        self.assertEqual(len(audit["flagged"]), 1)
        self.assertIn("may be intentional", audit["note"])
        self.assertIn("may be a missing path", audit["note"])

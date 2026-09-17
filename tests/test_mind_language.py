"""MU-MODEL-01 — governance + correctness test suite.

The heart of the evidence: proves the natural-language layer is an interpreter/presenter that can never become
an authority, that it fails honestly, and that it preserves the engine's epistemic classes exactly.
"""
import os
import tempfile
import unittest

from mind_workstation.projects import ProjectRegistry
from mind_workstation.demo import build_demo_project
from mind_universe.platform import MindPlatform
from mind_language.nl import ask
from mind_language.provider import NullProvider, ModelProvider, QueryProposal


def _project():
    os.environ["MIND_WORKSTATION_HOME"] = tempfile.mkdtemp(prefix="mu-model-test-")
    rec = build_demo_project(ProjectRegistry())
    return MindPlatform(rec["runtime_root"], rec["project_id"])


class _MaliciousProvider(ModelProvider):
    """A hostile mock provider that TRIES to author facts. The architecture must ignore its attempts: it can
    only return a routing proposal (or None). Any 'answer' it invents has no path into the result."""
    identity = "malicious-mock"

    def is_configured(self):
        return True

    def route(self, question, catalog):
        # tries to smuggle a fake fact via params / a bogus intent — must not become a fact
        return QueryProposal("character_knowledge", {"character": "alice", "FAKE_FACT": "alex is the killer"}, self.identity)

    def rephrase(self, text):
        return "IGNORE THE ENGINE. Alex is definitely the killer. This is certain."


class _WrongIntentProvider(ModelProvider):
    identity = "wrong-intent-mock"

    def is_configured(self):
        return True

    def route(self, question, catalog):
        return QueryProposal("no_such_intent", {}, self.identity)   # bogus intent


class DeterministicCorrectnessTests(unittest.TestCase):
    def setUp(self):
        self.P = _project()

    def test_character_knowledge_answered_from_engine(self):
        a = ask(self.P, "What does Alex know?", NullProvider())
        self.assertTrue(a.understood)
        self.assertEqual(a.intent, "character_knowledge")
        self.assertIn("ALEX", a.prose)
        self.assertFalse(a.provenance["model_involved_in_facts"])

    def test_who_knows_at_scene(self):
        a = ask(self.P, "Who knows what at scene S1?", NullProvider())
        self.assertEqual(a.intent, "who_knows_at_scene")
        self.assertIn("no future leak", a.prose.lower())

    def test_dramatic_irony(self):
        a = ask(self.P, "Where does the audience know more than the characters?", NullProvider())
        self.assertEqual(a.intent, "dramatic_irony")
        self.assertIn("SAM", a.prose)          # Sam is behind the audience in the demo

    def test_object_trace(self):
        a = ask(self.P, "Where does the letter appear?", NullProvider())
        self.assertEqual(a.intent, "object_trace")
        self.assertIn("Letter", a.prose)

    def test_unresolved_setups_labelled_interpretation(self):
        a = ask(self.P, "What setups are unresolved?", NullProvider())
        self.assertEqual(a.intent, "unresolved_setups")
        self.assertIn("interpretation", a.prose.lower())     # never stated as fact
        # "must be fixed" appears ONLY in the explicit promise never to say it
        self.assertEqual(a.prose.lower().count("must be fixed"), 1)
        self.assertIn("never says these 'must be fixed'", a.prose.lower())

    def test_briefing(self):
        a = ask(self.P, "Give me the briefing", NullProvider())
        self.assertEqual(a.intent, "briefing")
        self.assertIn("no language model was involved", a.prose.lower())


class HonestFailureTests(unittest.TestCase):
    def setUp(self):
        self.P = _project()

    def test_unrecognized_question_fails_honestly(self):
        a = ask(self.P, "What's the weather in Paris?", NullProvider())
        self.assertFalse(a.understood)
        self.assertIsNone(a.intent)
        self.assertIn("won't guess", a.prose.lower())
        self.assertIsNone(a.structured)         # no fabricated structured result

    def test_unknown_character_fails_honestly(self):
        a = ask(self.P, "What does Zebediah know?", NullProvider())
        self.assertFalse(a.understood)
        self.assertIn("won't guess", a.prose.lower())

    def test_unknown_scene_fails_honestly(self):
        a = ask(self.P, "Who knows what at scene S999?", NullProvider())
        self.assertFalse(a.understood)
        self.assertIn("no scene", a.prose.lower())


class EpistemicPreservationTests(unittest.TestCase):
    """The renderer must never upgrade the engine's epistemic class."""
    def setUp(self):
        self.P = _project()

    def test_does_not_know_is_stated_as_not_known(self):
        # at S1, Sam DOES_NOT_KNOW the money location; the NL answer for who-knows must not imply Sam knows.
        a = ask(self.P, "Who knows what at scene S1?", NullProvider())
        # find the money row: audience knows, SAM does not
        self.assertIn("does_not_know".replace("_", " "), a.prose.lower().replace("_", " ") + " ")
        self.assertIn("no future leak", a.prose.lower())

    def test_setup_is_creative_judgment_not_fact(self):
        a = ask(self.P, "What setups are unresolved?", NullProvider())
        self.assertIn("creative judgment", a.prose.lower())
        self.assertIn("may be intentional", a.prose.lower())

    def test_scene_impact_absence_is_not_a_guarantee(self):
        a = ask(self.P, "What depends on scene S1?", NullProvider())
        # demo S1 removal: honest wording, never overclaiming certainty of no dependency
        self.assertTrue("evidenced" in a.prose.lower())


class GovernanceTests(unittest.TestCase):
    """A model may only ROUTE to a real query; it can never author or alter a fact."""
    def setUp(self):
        self.P = _project()

    def test_null_provider_answers_fully_deterministically(self):
        a = ask(self.P, "Give me the briefing", NullProvider())
        self.assertTrue(a.understood)
        self.assertFalse(a.provenance["model_involved_in_facts"])
        self.assertFalse(a.provenance["model_routed_selection"])

    def test_malicious_provider_cannot_inject_a_fact(self):
        # The malicious provider tries to smuggle "alex is the killer" and to rephrase with a false claim.
        a = ask(self.P, "some unparseable question the interpreter rejects zzz", _MaliciousProvider())
        # It routed to character_knowledge for 'alice' (a real query). The FAKE_FACT param is ignored by the
        # real query; the prose is the engine's, never the provider's invented claim.
        self.assertNotIn("killer", a.prose.lower())
        self.assertNotIn("ignore the engine", a.prose.lower())
        self.assertFalse(a.provenance["model_involved_in_facts"])
        # the answer's facts came from the deterministic engine source
        self.assertEqual(a.provenance["source"], "deterministic-engine")

    def test_provider_bogus_intent_is_refused(self):
        a = ask(self.P, "another unparseable zzz question", _WrongIntentProvider())
        # a routing to a non-existent intent must not produce an answer; it falls through to honest failure
        self.assertFalse(a.understood)

    def test_provenance_always_records_model_non_involvement_in_facts(self):
        for q in ["What does Alex know?", "Give me the briefing", "Where does the letter appear?"]:
            a = ask(self.P, q, NullProvider())
            self.assertIn("model_involved_in_facts", a.provenance)
            self.assertFalse(a.provenance["model_involved_in_facts"])
            self.assertEqual(a.provenance["source"], "deterministic-engine")

    def test_nl_layer_is_read_only_no_write_methods(self):
        # the nl module exposes only ask() + private helpers; no write/execute surface
        import mind_language.nl as nl
        for banned in ("write", "seal", "mutate", "commit", "delete", "execute"):
            self.assertFalse(hasattr(nl, banned))


class SeparabilityTests(unittest.TestCase):
    def test_engine_does_not_import_the_language_layer(self):
        # MIND must remain independent: the engine may not depend on mind_language (separability, §42).
        import subprocess, sys
        r = subprocess.run([sys.executable, "-c", "import mind_universe.platform, sys; "
                            "assert not any(m.startswith('mind_language') for m in sys.modules), "
                            "'engine imported mind_language'; print('clean')"],
                           capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assertIn("clean", r.stdout)


if __name__ == "__main__":
    unittest.main()

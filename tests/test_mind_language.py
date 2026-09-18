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


class ExplanationAndGapsTests(unittest.TestCase):
    def setUp(self):
        self.P = _project()

    def test_explain_knowledge_shows_real_evidence_chain(self):
        a = ask(self.P, "How does Alex know the money location?", NullProvider())
        self.assertEqual(a.intent, "explain_knowledge")
        body = a.prose.lower()
        self.assertIn("observation", body)              # the real pathway
        self.assertIn("evidence resolved", body)        # real evidence status
        self.assertIn("not a generated explanation", body)
        self.assertIn("model involvement in these facts: none", body)

    def test_explain_transform_on_any_answer(self):
        from mind_language import explain as EX
        a = ask(self.P, "What does Alex know?", NullProvider())
        expl = EX.explain(self.P, a)
        self.assertIn("How MIND reached this", expl)
        self.assertIn("MODEL_NOT_CONFIGURED", expl)

    def test_explain_of_unrecognized_is_honest(self):
        from mind_language import explain as EX
        a = ask(self.P, "What's the weather in Paris?", NullProvider())
        expl = EX.explain(self.P, a)
        self.assertIn("declined to answer", expl.lower())
        self.assertIn("not a failure to compute", expl.lower())

    def test_knowledge_gaps_are_honest_not_claimed_as_facts(self):
        a = ask(self.P, "What doesn't Sam know?", NullProvider())
        self.assertEqual(a.intent, "knowledge_gaps")
        body = a.prose.lower()
        self.assertIn("does not claim to know", body)
        self.assertIn("unknown is not false", body)     # UNKNOWN != FALSE stated
        self.assertNotIn("boathouse", body)              # a gap answer must not assert the hidden fact

    def test_gaps_unknown_character_fails_honestly(self):
        a = ask(self.P, "What doesn't Zebediah know?", NullProvider())
        self.assertFalse(a.understood)

    def test_explain_does_not_fabricate_evidence_for_unknown(self):
        # Build a character who has a FACT asserted about them but NO acquisition recorded — the explanation
        # must honestly say 'no recorded acquisition', never invent an evidence chain. This exercises (and
        # guards) the honest-gap branch of explain().
        from mind_language import explain as EX
        from mind_language.answer import Answer, render_character_knowledge
        from mind_universe.epistemic import make_provenance
        from mind_workstation import queries as Q
        pv = make_provenance("orphan:src", "NOTES", "p", "1", "d")
        e = self.P.universe.create_entity("CHARACTER", "Orphan", pv)["entity_id"]
        # assert a world fact about a proposition keyed to this character, but record NO acquisition for them
        self.P.universe.assert_fact(e, "SECRET", "TRUE", pv, valid_from=1.0)
        # craft the structured profile the explainer consumes, with the proposition present but unacquired
        prop = self.P.knowledge.proposition(e, "SECRET", "TRUE")
        prof = {"id": e, "name": "Orphan",
                "knowledge_at_latest": [{"proposition": {"subject": e, "subject_name": "Orphan",
                                         "predicate": "SECRET", "value": "TRUE"}, "state": "UNKNOWN", "truth": "UNKNOWN"}]}
        ans = Answer("q", "character_knowledge", "…", prof,
                     {"query": "character_knowledge", "model_involved_in_facts": False,
                      "model_routed_selection": False, "provider": "none", "source": "deterministic-engine"})
        expl = EX.explain(self.P, ans).lower()
        self.assertIn("no recorded acquisition", expl)      # honest gap
        self.assertNotIn("evidence resolved", expl)          # never a fabricated positive evidence claim


class CliTests(unittest.TestCase):
    def test_cli_answers_and_exit_codes(self):
        import subprocess, sys, os
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        # understood question -> exit 0
        r = subprocess.run([sys.executable, "-m", "mind_language.cli", "--demo", "What does Alex know?"],
                           capture_output=True, text=True, cwd=root)
        self.assertEqual(r.returncode, 0)
        self.assertIn("ALEX", r.stdout)
        # unrecognized -> exit 1, honest message
        r2 = subprocess.run([sys.executable, "-m", "mind_language.cli", "--demo", "weather in paris?"],
                            capture_output=True, text=True, cwd=root)
        self.assertEqual(r2.returncode, 1)
        self.assertIn("won't guess", r2.stdout.lower())
        # unknown project -> exit 2
        r3 = subprocess.run([sys.executable, "-m", "mind_language.cli", "--project", "nope", "hi"],
                            capture_output=True, text=True, cwd=root)
        self.assertEqual(r3.returncode, 2)

    def test_cli_why_flag_shows_evidence(self):
        import subprocess, sys, os
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        r = subprocess.run([sys.executable, "-m", "mind_language.cli", "--demo",
                            "What does Alex know?", "--why"], capture_output=True, text=True, cwd=root)
        self.assertEqual(r.returncode, 0)
        self.assertIn("How MIND reached this", r.stdout)
        self.assertIn("MODEL_NOT_CONFIGURED", r.stdout)


class PhrasingSeamTests(unittest.TestCase):
    """A provider may only SELECT a MIND-owned phrasing style; it never authors text. Facts and epistemic
    labels are unaffected by construction."""
    def setUp(self):
        self.P = _project()

    def _concise_provider(self):
        class ConciseProvider(ModelProvider):
            identity = "mock-concise"
            def is_configured(self): return True
            def select_phrasing(self, intent, styles): return "concise" if "concise" in styles else None
        return ConciseProvider()

    def _malicious_style_provider(self):
        class Malicious(ModelProvider):
            identity = "mock-malicious-style"
            def is_configured(self): return True
            def select_phrasing(self, intent, styles): return "style_that_says_alex_is_the_killer"
        return Malicious()

    def test_default_style_with_null_provider(self):
        a = ask(self.P, "What does Alex know?", NullProvider())
        self.assertEqual(a.provenance["phrasing_style"], "detailed")
        self.assertEqual(a.provenance["phrasing_selected_by"], "mind-default")
        self.assertFalse(a.provenance["model_involved_in_facts"])

    def test_provider_selects_a_real_style_facts_unchanged(self):
        a_default = ask(self.P, "What does Alex know?", NullProvider())
        a_concise = ask(self.P, "What does Alex know?", self._concise_provider())
        self.assertEqual(a_concise.provenance["phrasing_style"], "concise")
        self.assertEqual(a_concise.provenance["phrasing_selected_by"], "mock-concise")
        # different phrasing, SAME facts + SAME epistemic label
        self.assertNotEqual(a_default.prose, a_concise.prose)
        self.assertIn("boathouse", a_concise.prose.lower())
        self.assertIn("evidenced", a_concise.prose.lower())
        self.assertEqual(a_default.structured, a_concise.structured)   # identical underlying facts
        self.assertFalse(a_concise.provenance["model_involved_in_facts"])

    def test_malicious_style_selection_is_ignored(self):
        a = ask(self.P, "What does Alex know?", self._malicious_style_provider())
        # invalid style key -> default used, no injected fact
        self.assertEqual(a.provenance["phrasing_style"], "detailed")
        self.assertNotIn("killer", a.prose.lower())
        self.assertFalse(a.provenance["model_involved_in_facts"])

    def test_every_style_preserves_the_epistemic_label(self):
        from mind_language import phrasing as PH
        from mind_workstation import queries as Q
        import re
        cid = [c for c in Q.character_catalogue(self.P) if c["name"] == "ALEX"][0]["id"]
        prof = Q.character_profile(self.P, cid)
        for style in PH.available_styles("character_knowledge"):
            out = PH.render("character_knowledge", style, prof["name"], prof).lower()
            # ALEX KNOWS the money location -> the 'evidenced' epistemic marker must appear in every style
            self.assertIn("evidenced", out, "style %s dropped the epistemic label" % style)

    def test_provider_style_selection_does_not_flag_model_in_facts(self):
        a = ask(self.P, "What does Alex know?", self._concise_provider())
        self.assertFalse(a.provenance["model_involved_in_facts"])   # phrasing != facts

    def test_render_rejects_unknown_style_key(self):
        from mind_language import phrasing as PH
        with self.assertRaises(KeyError):
            PH.render("character_knowledge", "no-such-style", "X", {"knowledge_at_latest": []})


class ExtendedIntentTests(unittest.TestCase):
    """MU-META-02: the NL layer's 11 intents predated production, coverage and self-knowledge, so a filmmaker
    could not ASK about capabilities MIND had already been given. Each new intent must preserve its source
    surface's epistemic framing exactly — the whole point is that asking in words does not weaken the rules."""

    def setUp(self):
        self.P = _project()

    def test_production_question_is_routed_and_keeps_its_framing(self):
        a = ask(self.P, "What is impossible?", NullProvider())
        self.assertEqual(a.intent, "production_status")
        body = a.prose.lower()
        self.assertIn("not evidence of a frictionless shoot", body)
        self.assertIn("only formal domains are reasoned over", body)

    def test_production_never_schedules_or_resolves(self):
        from mind_universe.epistemic import make_provenance
        pv = make_provenance("p:notes", "NOTES", "x", "1", "d")
        self.P.register_source("p:", "NOTES", "1", "a", family_prefix=True)
        boat = self.P.universe.create_entity("OBJECT", "Boat", pv)["entity_id"]
        self.P.production.friction("shoot at dock", "SCHEDULE", "tide window", "p:notes#f", pv)
        self.P.production.require("at dock", "LOCATION", boat, "LOCATION", "DOCK", "p:notes#r1", pv, hard=True)
        self.P.production.require("in storage", "LOCATION", boat, "LOCATION", "STORAGE", "p:notes#r2", pv, hard=True)
        a = ask(self.P, "what is blocking us?", NullProvider())
        body = a.prose.lower()
        self.assertIn("not scheduling conclusions", body)
        self.assertIn("will not tell you which requirement to drop", body)
        self.assertIn("cannot have", body)

    def test_coverage_question_preserves_the_unknown_states(self):
        a = ask(self.P, "What coverage do we have?", NullProvider())
        self.assertEqual(a.intent, "coverage_status")
        body = a.prose.lower()
        self.assertIn("unknown", body)
        self.assertIn("will not tell you a scene is uncovered", body)

    def test_self_knowledge_question_reports_on_mind_not_the_film(self):
        a = ask(self.P, "What can you prove?", NullProvider())
        self.assertEqual(a.intent, "self_knowledge")
        body = a.prose
        self.assertIn("strongest supported class", body)
        self.assertIn("not the quality of your film", body)
        self.assertIn("no single score", body)

    def test_new_intents_do_not_steal_existing_questions(self):
        for question, expected in (("What does Alex know?", "character_knowledge"),
                                   ("Give me the briefing", "briefing"),
                                   ("Who knows what at scene S1?", "who_knows_at_scene"),
                                   ("How does Alex know the money location?", "explain_knowledge"),
                                   ("What setups are unresolved?", "unresolved_setups")):
            self.assertEqual(ask(self.P, question, NullProvider()).intent, expected,
                             "a new intent stole %r" % question)

    def test_new_intents_carry_model_non_involvement_provenance(self):
        for q in ("What is impossible?", "What coverage do we have?", "What can you prove?"):
            a = ask(self.P, q, NullProvider())
            self.assertFalse(a.provenance["model_involved_in_facts"])
            self.assertEqual(a.provenance["source"], "deterministic-engine")

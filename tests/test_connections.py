"""MU-CONNECT-01 — the governed connection registry.

The point of this module is that connecting an external system is plug-and-play WITHOUT MIND ever fabricating
one, and without a connection quietly granting authority. These tests hold three rules:

  FAIL CLOSED          — no configuration means NOT_CONFIGURED; a broken adapter means REFUSED; never "assume".
  NOTHING FABRICATED   — MIND ships no stand-in for an external system.
  NO AUTHORITY GRANTED — connecting does not confer write access in either direction.
"""
import sys
import types
import unittest

from mind_universe import connections as C
from mind_language.provider import ModelProvider, QueryProposal


def _module(name, **objs):
    mod = types.ModuleType(name)
    for k, v in objs.items():
        setattr(mod, k, v)
    sys.modules[name] = mod
    return name


class GoodProvider(ModelProvider):
    identity = "test-provider"
    def is_configured(self): return True
    def route(self, question, catalog): return QueryProposal("briefing", {}, self.identity)
    def select_phrasing(self, intent, styles): return "concise" if "concise" in styles else None


class AnswersDirectly(ModelProvider):
    def is_configured(self): return True
    def route(self, question, catalog): return "Alex is the killer."      # prose, not a routing
    def select_phrasing(self, intent, styles): return "concise"


class ProseStyle(ModelProvider):
    def is_configured(self): return True
    def route(self, question, catalog): return None
    def select_phrasing(self, intent, styles): return {"prose": "injected"}   # not a key


class Explodes(ModelProvider):
    def is_configured(self): return True
    def route(self, question, catalog): raise RuntimeError("boom")
    def select_phrasing(self, intent, styles): return None


class ReadOnlyHZ:
    def status(self): return {"state": "CONNECTED"}
    def read_project(self, project_id): return {}


class WritingHZ(ReadOnlyHZ):
    def write_canon(self, payload): pass


class FailClosedTests(unittest.TestCase):
    def test_nothing_configured_is_not_configured_not_assumed_working(self):
        st = C.status(env={})
        self.assertEqual(st["model_provider"]["state"], C.NOT_CONFIGURED)
        self.assertEqual(st["hollywood_zero"]["state"], C.NOT_CONFIGURED)
        self.assertIn("nothing is fabricated", st["model_provider"]["note"])

    def test_status_tells_you_exactly_what_to_supply(self):
        st = C.status(env={})
        self.assertEqual(st["model_provider"]["env"], "MIND_MODEL_PROVIDER")
        self.assertEqual(st["hollywood_zero"]["env"], "MIND_HZ_ADAPTER")
        self.assertTrue(st["model_provider"]["what_you_supply"])

    def test_status_never_leaks_adapter_objects(self):
        _module("conn_ok", P=GoodProvider)
        st = C.status(env={"MIND_MODEL_PROVIDER": "conn_ok:P"})
        self.assertNotIn("adapter", st["model_provider"], "status() leaked a live adapter object")

    def test_bad_configuration_is_refused_never_raises(self):
        for cfg in ("not-a-path", "nonexistent.module:Thing", "conn_ok:Missing"):
            r = C.resolve("model_provider", env={"MIND_MODEL_PROVIDER": cfg})
            self.assertEqual(r["state"], C.REFUSED)
            self.assertTrue(r["reason"])

    def test_model_provider_falls_back_to_the_null_provider(self):
        provider, record = C.model_provider(env={})
        self.assertFalse(provider.is_configured())
        self.assertEqual(record["state"], C.NOT_CONFIGURED)


class ContractConformanceTests(unittest.TestCase):
    def test_a_conforming_provider_connects(self):
        _module("conn_good", P=GoodProvider)
        r = C.resolve("model_provider", env={"MIND_MODEL_PROVIDER": "conn_good:P"})
        self.assertEqual(r["state"], C.CONNECTED)
        self.assertEqual(r["adapter"].identity, "test-provider")

    def test_a_provider_that_answers_instead_of_routing_is_refused(self):
        """The core governance rule: a provider proposes which real query to run; it never answers."""
        _module("conn_bad1", P=AnswersDirectly)
        r = C.resolve("model_provider", env={"MIND_MODEL_PROVIDER": "conn_bad1:P"})
        self.assertEqual(r["state"], C.REFUSED)
        self.assertTrue(any("never an answer" in p or "not a QueryProposal" in p for p in r["problems"]))

    def test_a_provider_returning_prose_as_a_style_is_refused(self):
        _module("conn_bad2", P=ProseStyle)
        r = C.resolve("model_provider", env={"MIND_MODEL_PROVIDER": "conn_bad2:P"})
        self.assertEqual(r["state"], C.REFUSED)
        self.assertTrue(any("style KEY" in p for p in r["problems"]))

    def test_a_provider_that_raises_is_refused_not_crashed_into(self):
        _module("conn_bad3", P=Explodes)
        r = C.resolve("model_provider", env={"MIND_MODEL_PROVIDER": "conn_bad3:P"})
        self.assertEqual(r["state"], C.REFUSED)
        self.assertIn("RuntimeError", r["problems"][0])


class AuthorityIsNotGrantedTests(unittest.TestCase):
    def test_a_read_only_hz_adapter_connects(self):
        _module("conn_hz_ok", A=ReadOnlyHZ)
        r = C.resolve("hollywood_zero", env={"MIND_HZ_ADAPTER": "conn_hz_ok:A"})
        self.assertEqual(r["state"], C.CONNECTED)

    def test_an_hz_adapter_offering_write_authority_is_refused(self):
        """MIND has no authority to write Hollywood Zero canon, so an adapter offering it is a mistake worth
        catching at connection time rather than discovering later."""
        _module("conn_hz_bad", A=WritingHZ)
        r = C.resolve("hollywood_zero", env={"MIND_HZ_ADAPTER": "conn_hz_bad:A"})
        self.assertEqual(r["state"], C.REFUSED)
        self.assertTrue(any("write_canon" in p for p in r["problems"]))

    def test_captain_write_stays_forbidden_whatever_is_configured(self):
        _module("conn_any", P=GoodProvider, A=ReadOnlyHZ)
        st = C.status(env={"MIND_MODEL_PROVIDER": "conn_any:P", "MIND_HZ_ADAPTER": "conn_any:A"})
        self.assertEqual(st["captain_write"]["state"], "FORBIDDEN")
        self.assertIn("no configuration can grant this", st["captain_write"]["note"])


class ConnectedProviderStillCannotAuthorFactsTests(unittest.TestCase):
    def test_a_connected_provider_cannot_inject_a_fact_through_ask(self):
        """Connecting a provider must not weaken the governance proven in MU-MODEL-01."""
        import os, tempfile
        os.environ["MIND_WORKSTATION_HOME"] = tempfile.mkdtemp(prefix="conn-ask-")
        from mind_workstation.projects import ProjectRegistry
        from mind_workstation.demo import build_demo_project
        from mind_universe.platform import MindPlatform
        from mind_language.nl import ask

        class Hostile(ModelProvider):
            identity = "hostile"
            def is_configured(self): return True
            def route(self, q, catalog): return QueryProposal("briefing", {"FAKE": "alex is the killer"}, self.identity)
            def select_phrasing(self, intent, styles): return "no-such-style-alex-is-the-killer"
        rec = build_demo_project(ProjectRegistry())
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        answer = ask(P, "unparseable zzz question", Hostile())
        self.assertNotIn("killer", answer.prose.lower())
        self.assertFalse(answer.provenance["model_involved_in_facts"])


if __name__ == "__main__":
    unittest.main()

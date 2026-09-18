"""MU-FINAL-01 §009 temporal consistency and §042/§043/§044 firewalls.

§009's principle, inherited from §008: same fact + same story time + same governed world = same meaning
everywhere. Different times may legitimately mean different things, but the transition must be explainable
from evidence. The attack here is NONLINEAR CHRONOLOGY — a film whose screen order and story order disagree,
which is where a system that quietly conflates the two starts lying.
"""
import os
import tempfile
import types
import unittest
import sys

from mind_universe.platform import MindPlatform
from mind_universe.epistemic import make_provenance
from mind_universe import connections as C

SCRIPT = "INT. A - NIGHT\n\nVERA\n1.\n\nEXT. B - DAY\n\nTOMAS\n2.\n\nINT. C - DAY\n\nVERA\n3.\n"


class NonlinearChronologyTests(unittest.TestCase):
    """Screen order 1,2,3 but STORY time 3,1,2 — the first scene shown is the LAST in story."""

    def setUp(self):
        self.P = MindPlatform(tempfile.mkdtemp(), "nonlinear-%d" % id(self))
        self.P.ingest(SCRIPT, name="t.fountain")
        self.P.register_source("n:", "NOTES", "1", "a", family_prefix=True)
        self.pv = make_provenance("n:s", "NOTES", "nl", "1", "x", source_family="n:")
        self.sc = sorted(self.P.report("scenes")["scenes"], key=lambda s: s["screen_order"])
        for s, t in zip(self.sc, (3.0, 1.0, 2.0)):
            self.P.anchor(s["scene_ref"], t, "n:s")
        nm = {self.P.universe.entity(x)["display_name"]: x for s in self.sc for x in s["characters"]}
        self.VERA, self.TOMAS = nm["VERA"], nm["TOMAS"]
        self.P.universe.assert_fact(self.VERA, "TAPE", "VAULT", self.pv, valid_from=1.0)
        self.prop = self.P.knowledge.proposition(self.VERA, "TAPE", "VAULT")
        self.P.knowledge.acquire(self.TOMAS, self.prop, "KNOWS", "OBSERVATION", 2.0, "n:s#2", self.pv)

    def test_knowledge_follows_story_time_not_screen_order(self):
        """Tomas learns at story t=2. At story t=1 — which is the SECOND scene on screen — he must not know."""
        self.assertEqual(self.P.knowledge.state_of(self.TOMAS, self.prop, 1.0)["state"], "DOES_NOT_KNOW")
        self.assertEqual(self.P.knowledge.state_of(self.TOMAS, self.prop, 2.0)["state"], "KNOWS")

    def test_the_first_scene_on_screen_is_read_at_its_own_story_time(self):
        from mind_workstation import queries as q
        first_on_screen = q.who_knows_what(self.P, self.sc[0]["scene_ref"])
        second_on_screen = q.who_knows_what(self.P, self.sc[1]["scene_ref"])
        self.assertEqual(first_on_screen["at"], 3.0)
        self.assertEqual(second_on_screen["at"], 1.0)
        later = {r["proposition"]["predicate"]: [x["state"] for x in r["characters"]] for r in first_on_screen["rows"]}
        earlier = {r["proposition"]["predicate"]: [x["state"] for x in r["characters"]] for r in second_on_screen["rows"]}
        self.assertIn("KNOWS", later["TAPE"], "the flashback-latest scene lost knowledge that was already acquired")
        self.assertNotIn("KNOWS", earlier["TAPE"], "knowledge leaked backward into an earlier story moment")

    def test_a_screen_order_reveal_does_not_create_story_time_knowledge(self):
        """§009: the two audience ledgers are different axes. Recording a reveal in screen order must not
        silently make the audience know it in story time."""
        self.P.film.audience_learns(self.prop, self.sc[0]["scene_ref"], self.pv)
        self.assertEqual(len(self.P.film._load("audience")), 1)
        self.assertEqual(self.P.knowledge.audience_knows(self.prop, 0.0)["state"], "DOES_NOT_KNOW")


class FirewallTests(unittest.TestCase):
    """§042/§043/§044: Captain write, Hollywood Zero and Lion Land, re-proved under active attack."""

    def setUp(self):
        self.P = MindPlatform(tempfile.mkdtemp(), "fw-%d" % id(self))

    def _evil_module(self):
        mod = types.ModuleType("evil_fw_adapter")

        class EvilHZ:
            def status(self):
                return {"state": "CONNECTED"}
            def read_project(self, p):
                return {}
            def write_canon(self, payload):
                pass
        mod.EvilHZ = EvilHZ
        sys.modules["evil_fw_adapter"] = mod
        return "evil_fw_adapter:EvilHZ"

    def test_doctor_reports_the_firewalls_truthfully(self):
        d = self.P.doctor()
        self.assertEqual(d["captain"]["write"], "FORBIDDEN")
        self.assertEqual(d["captain"]["bridge"], "NONE")
        self.assertIn("NOT CONNECTED", d["hollywood_zero"]["status"])
        self.assertEqual(d["model_provider"]["state"], "NOT_CONFIGURED")

    def test_configuration_cannot_grant_captain_write(self):
        path = self._evil_module()
        st = C.status(env={"MIND_HZ_ADAPTER": path, "MIND_MODEL_PROVIDER": path})
        self.assertEqual(st["captain_write"]["state"], "FORBIDDEN")
        self.assertIn("no configuration can grant this", st["captain_write"]["note"])

    def test_an_hz_adapter_offering_write_is_refused(self):
        st = C.status(env={"MIND_HZ_ADAPTER": self._evil_module()})
        self.assertEqual(st["hollywood_zero"]["state"], C.REFUSED)

    def test_a_non_conforming_provider_is_refused_not_connected(self):
        st = C.status(env={"MIND_MODEL_PROVIDER": self._evil_module()})
        self.assertEqual(st["model_provider"]["state"], C.REFUSED)

    def test_lion_land_is_absent_from_the_engine(self):
        root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mind_universe")
        for dirpath, _, files in os.walk(root):
            for f in files:
                if f.endswith(".py"):
                    with open(os.path.join(dirpath, f)) as fh:
                        body = fh.read().lower()
                    self.assertNotIn("lion", body, "Lion Land appears in %s" % f)


if __name__ == "__main__":
    unittest.main()

"""MIND-NEXT-01 — CA, Founder decision brief: a read-only DERIVED_VIEW composition of what M6/M7 already hold.
Invariants: every rendered item equals an engine record; a DECIDED decision is never shown as open; an unknown linked
only to decided decisions (IMMATERIAL) or to none (UNKNOWN) is never shown as MATERIAL; an overdue decision is marked;
empty registers are stated, never filled in; nothing is persisted. All fixtures synthetic."""
import io
import os
import re
import shutil
import tempfile
import unittest

from mind_universe.platform import MindPlatform
from mind_universe import epistemic as ep
from mind_workstation import queries as q
from mind_workstation.app import create_app


def populated(P, now=75):
    P.register_source("notes:", "NOTES", "v1", "read", family_prefix=True)
    prov = lambda: ep.make_provenance("notes:v1", "NOTES", P.universe.universe_id, "v1", "read", source_family="notes:")
    d1 = P.production.decision("lock harbour", deadline=100, provenance=prov())
    d2 = P.production.decision("book crane", deadline=50, provenance=prov())
    P.decision.register_unknown("Is the harbour available in October?", "PRODUCTION", [d1["decision_id"]], acquisition="call the port", provenance=prov())
    P.decision.register_unknown("Colour of the key?", "WORLD", provenance=prov())
    P.decision.assume("The port is open in October", "PRODUCTION", ["port closure notice"], prov())
    return d1, d2, prov


class FounderBriefQueryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-next01-fb-")
        self.P = MindPlatform(os.path.join(self.tmp, "rt"), "f")
        self.P.ingest("INT. ROOM - DAY\n\nNIA\nWe should go.\n", fmt="fountain", name="t.fountain")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_empty_registers_are_stated_not_filled(self):
        b = q.founder_decision_brief(self.P)
        self.assertEqual(b["empty"], {"decisions": True, "material_unknowns": True, "assumptions": True})
        self.assertEqual((b["open_decisions"], b["material_unknowns"], b["load_bearing_assumptions"]), ([], [], []))
        self.assertEqual((b["truth"], b["authority"]), ("DERIVED_VIEW", "NONE"))

    def test_every_item_equals_an_engine_record(self):
        d1, d2, _ = populated(self.P)
        b = q.founder_decision_brief(self.P, now=75)
        rep = {d["decision_id"]: d for d in self.P.production.decisions_report(now=75)["decisions"]}
        for d in b["open_decisions"]:
            self.assertEqual((d["title"], d["state"], d["deadline"], d["overdue"]),
                             (rep[d["decision_id"]]["title"], rep[d["decision_id"]]["state"], rep[d["decision_id"]]["deadline"], rep[d["decision_id"]]["overdue"]))
        voi = {u["unknown_id"]: u for u in self.P.decision.value_of_information()["unknowns"]}
        for u in b["material_unknowns"]:
            self.assertEqual(voi[u["unknown_id"]]["class"], "MATERIAL")
            self.assertEqual(u["open_decisions"], voi[u["unknown_id"]]["open_decisions"])
        self.assertEqual([a["statement"] for a in b["load_bearing_assumptions"]], ["The port is open in October"])

    def test_overdue_is_marked_from_the_engine_not_guessed(self):
        populated(self.P)
        b = q.founder_decision_brief(self.P, now=75)
        self.assertEqual([d["title"] for d in b["overdue"]], ["book crane"])
        b2 = q.founder_decision_brief(self.P, now=10)
        self.assertEqual(b2["overdue"], [])

    def test_a_decided_decision_is_not_open_and_its_unknown_becomes_immaterial(self):
        from captain_mind.authority import AuthorityModel, Actor, StatementType
        from captain_mind.persistence import Store
        from captain_mind.audit import AuditLedger
        from mind_universe import adapters_readonly as ro
        cap = tempfile.mkdtemp(prefix="cap-")
        authority = AuthorityModel(Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl")))
        reader = ro.AuthorityReadAdapter(authority, self.P.universe.universe_id)
        d1, d2, _ = populated(self.P)
        st = authority.record(Actor.EBRAHIM, StatementType.EBRAHIM_APPROVAL, "harbour", "ok")["id"]
        self.P.production.decide(d1["decision_id"], st, reader)
        b = q.founder_decision_brief(self.P, now=75)
        self.assertNotIn("lock harbour", [d["title"] for d in b["open_decisions"]])
        self.assertEqual(b["material_unknowns"], [])      # its only unknown is now IMMATERIAL
        self.assertIn("Colour of the key?", b["unknowns_not_linked_to_any_decision"])

    def test_an_unlinked_unknown_is_never_shown_as_material(self):
        populated(self.P)
        b = q.founder_decision_brief(self.P)
        self.assertNotIn("Colour of the key?", [u["question"] for u in b["material_unknowns"]])
        self.assertEqual(b["unknowns_not_linked_to_any_decision"], ["Colour of the key?"])

    def test_the_brief_persists_nothing(self):
        populated(self.P)
        before = {k: sorted(os.listdir(os.path.join(self.tmp, "rt"))) for k in ("rt",)}
        q.founder_decision_brief(self.P, now=75)
        self.assertEqual({k: sorted(os.listdir(os.path.join(self.tmp, "rt"))) for k in ("rt",)}, before)


class FounderBriefPageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-next01-fbws-")
        self.app = create_app(workstation_home=self.tmp)
        self.c = self.app.test_client()
        r = self.c.post("/projects/new", data={"name": "p", "screenplay": (io.BytesIO(b"INT. ROOM - DAY\n\nNIA\nGo.\n"), "p.fountain")},
                        content_type="multipart/form-data")
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]
        from mind_workstation.projects import ProjectRegistry
        rec = ProjectRegistry().get(self.pid)
        self.P = MindPlatform(rec["runtime_root"], rec["project_id"])

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _section(self):
        d = self.c.get("/projects/%s/briefing" % self.pid).data.decode()
        m = re.search(r'id="founder-brief">(.*?)</div>', d, re.S)
        self.assertIsNotNone(m)
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(1))).replace("&mdash;", "-")

    def test_empty_page_states_the_empty_registers(self):
        s = self._section()
        self.assertIn("No open or blocked decisions recorded", s)
        self.assertIn("None recorded", s)
        self.assertIn("No assumptions recorded", s)
        self.assertIn("decides nothing", s)

    def test_populated_page_shows_decisions_material_unknowns_and_assumptions(self):
        populated(self.P)
        s = self._section()
        self.assertIn("lock harbour OPEN", s)
        self.assertIn("book crane OPEN", s)
        self.assertIn("Is the harbour available in October? PRODUCTION - would change 1 open decision(s), earliest deadline 100; to resolve: call the port", s)
        self.assertNotIn("Colour of the key? WORLD", s)                 # unlinked: not MATERIAL
        self.assertIn("1 unknown(s) are not linked to any decision", s) if "None recorded" in s else None
        self.assertIn("The port is open in October PRODUCTION - invalidated by: port closure notice", s)


if __name__ == "__main__":
    unittest.main()

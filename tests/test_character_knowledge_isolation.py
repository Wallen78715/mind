"""MU-FINAL-01 closure repair — a DIRECT test of a property that was only ever covered by accident.

`queries._character_propositions` must return the propositions THIS character has a recorded stance on, and
no one else's. That is the workstation-side half of the engine's NO-TELEPATHY guarantee: one character's page
must never present another character's knowledge, not even as DOES_NOT_KNOW rows.

WHY THIS FILE EXISTS. The mutant `ws_character_propositions_leak_across_characters` removes the per-character
filter. It was KILLED in fourteen prior campaigns — but only INCIDENTALLY, by an assertion that no raw `ent_`
id appeared in a page's RAW html. When a legitimate subject dropdown (`<option value="ent_...">`) was added in
§007, that assertion was correctly narrowed to VISIBLE text, and the accidental killer vanished with it. The
final closure campaign caught the survivor, and reproduction confirmed real cross-character contamination with
the whole 1339-test battery still green.

The product was never defective; the PROOF was. The lesson is kept here with the test: a property covered by a
side effect is not a property that is tested.
"""
import os
import re
import tempfile
import unittest

from mind_universe.platform import MindPlatform
from mind_universe.epistemic import make_provenance

SCRIPT = b"INT. A - DAY\n\nVERA\n1.\n\nEXT. B - DAY\n\nTOMAS\n2.\n"


def _visible(html):
    html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    return " ".join(re.sub(r"<[^>]+>", " ", html).split()).lower()


class CharacterKnowledgeIsolationTests(unittest.TestCase):

    def _two_characters(self):
        P = MindPlatform(tempfile.mkdtemp(prefix="isolation-"), "iso%d" % (id(self) % 100000))
        P.ingest(SCRIPT.decode(), name="t.fountain")
        sc = sorted(P.report("scenes")["scenes"], key=lambda s: s["screen_order"])
        P.register_source("n:", "NOTES", "1", "a", family_prefix=True)
        pv = make_provenance("n:s", "NOTES", "iso", "1", "x", source_family="n:")
        for s in sc:
            P.anchor(s["scene_ref"], float(s["screen_order"]), "n:s")
        nm = {P.universe.entity(x)["display_name"]: x for s in sc for x in s["characters"]}
        V, T = nm["VERA"], nm["TOMAS"]
        P.universe.assert_fact(V, "TAPE", "VAULT", pv, valid_from=1.0)
        P.universe.assert_fact(T, "KEY", "POCKET", pv, valid_from=1.0)
        P.knowledge.acquire(V, P.knowledge.proposition(V, "TAPE", "VAULT"), "KNOWS", "OBSERVATION",
                            1.0, "n:s#1", pv)
        P.knowledge.acquire(T, P.knowledge.proposition(T, "KEY", "POCKET"), "KNOWS", "OBSERVATION",
                            2.0, "n:s#2", pv)
        return P, V, T

    def test_the_helper_does_not_cross_characters(self):
        from mind_workstation import queries as q
        P, V, T = self._two_characters()
        for cid, expected in ((V, "TAPE"), (T, "KEY")):
            preds = {p["predicate"] for p in q._character_propositions(P, cid)}
            self.assertEqual(preds, {expected},
                             "_character_propositions returned another character's propositions")

    def test_a_profile_lists_only_that_characters_own_propositions(self):
        from mind_workstation import queries as q
        P, V, T = self._two_characters()
        vera = {k["proposition"]["predicate"] for k in q.character_profile(P, V)["knowledge_at_latest"]}
        tomas = {k["proposition"]["predicate"] for k in q.character_profile(P, T)["knowledge_at_latest"]}
        self.assertEqual(vera, {"TAPE"}, "VERA's profile contains a proposition she has no stance on")
        self.assertEqual(tomas, {"KEY"}, "TOMAS's profile contains a proposition he has no stance on")

    def test_a_timeline_does_not_cross_characters(self):
        """The same helper feeds the knowledge timeline, so a leak would appear there too."""
        from mind_workstation import queries as q
        P, V, T = self._two_characters()
        preds = {t["proposition"]["predicate"] for t in q.knowledge_timeline(P, V)["transitions"]}
        self.assertTrue(preds <= {"TAPE"}, "VERA's timeline contains another character's proposition")

    def test_the_rendered_page_does_not_show_another_characters_knowledge(self):
        """End to end through the product: the leak must not reach a filmmaker."""
        import io
        from mind_workstation.app import create_app
        from mind_workstation.projects import ProjectRegistry
        os.environ["MIND_WORKSTATION_HOME"] = tempfile.mkdtemp(prefix="iso-page-")
        c = create_app().test_client()
        r = c.post("/projects/new", data={"name": "iso", "screenplay": (io.BytesIO(SCRIPT), "t.fountain")},
                   content_type="multipart/form-data")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        sc = sorted(P.report("scenes")["scenes"], key=lambda s: s["screen_order"])
        P.register_source("n:", "NOTES", "1", "a", family_prefix=True)
        pv = make_provenance("n:s", "NOTES", rec["project_id"], "1", "x", source_family="n:")
        for s in sc:
            P.anchor(s["scene_ref"], float(s["screen_order"]), "n:s")
        nm = {P.universe.entity(x)["display_name"]: x for s in sc for x in s["characters"]}
        P.universe.assert_fact(nm["TOMAS"], "KEY", "POCKET", pv, valid_from=1.0)
        P.knowledge.acquire(nm["TOMAS"], P.knowledge.proposition(nm["TOMAS"], "KEY", "POCKET"),
                            "KNOWS", "OBSERVATION", 2.0, "n:s#2", pv)
        body = _visible(c.get("/projects/%s/characters/%s" % (pid, nm["VERA"])).data.decode())
        self.assertNotIn("key = pocket", body, "VERA's page shows TOMAS's knowledge")


if __name__ == "__main__":
    unittest.main()

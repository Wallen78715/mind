"""MU-WORKSTATION-01 — first vertical slice: project creation + import + project home.

Uses Flask's test client (no live socket needed for these). A separate rehearsal script proves the process
genuinely starts and binds to loopback only (see rehearsal/workstation_live_server_check.py)."""
import io
import os
import shutil
import tempfile
import unittest

from mind_workstation.app import create_app

FOUNTAIN = b"Title: THE HARBOUR KEY\n\nINT. HARBOUR OFFICE - NIGHT\n\nALEX\nWhere is it?\n\nSAM\nWhere you left it.\n"


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-ws-test-")
        self.app = create_app(workstation_home=self.tmp)
        self.c = self.app.test_client()

    def tearDown(self):
        os.environ.pop("MIND_WORKSTATION_HOME", None)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def import_project(self, name, content, filename):
        return self.c.post("/projects/new", data={"name": name, "screenplay": (io.BytesIO(content), filename)},
                           content_type="multipart/form-data", follow_redirects=False)


class HappyPathTests(_Base):
    def test_index_shows_import_form(self):
        r = self.c.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Import a screenplay", r.data)

    def test_import_fountain_and_project_home_shows_real_derived_data(self):
        r = self.import_project("The Harbour Key", FOUNTAIN, "harbour.fountain")
        self.assertEqual(r.status_code, 302)
        r2 = self.c.get(r.headers["Location"])
        self.assertEqual(r2.status_code, 200)
        body = r2.data.decode()
        self.assertIn("2", body)                      # 2 scenes, real count from the ingestor
        self.assertIn("harbour.fountain", body)
        self.assertIn("FORBIDDEN", body)               # Captain write, shown truthfully
        self.assertIn("NOT CONNECTED", body)            # HZ, shown truthfully

    def test_import_fdx_uses_the_canonical_fdx_ingestor(self):
        fdx = (b'<FinalDraft><Content><Paragraph Type="Scene Heading"><Text>INT. X - DAY</Text></Paragraph>'
              b'<Paragraph Type="Character"><Text>ALEX</Text></Paragraph>'
              b'<Paragraph Type="Dialogue"><Text>Hi.</Text></Paragraph></Content></FinalDraft>')
        r = self.import_project("FDX Test", fdx, "script.fdx")
        self.assertEqual(r.status_code, 302)
        r2 = self.c.get(r.headers["Location"])
        self.assertIn("1", r2.data.decode())            # 1 scene

    def test_recent_projects_list_is_genuinely_persisted(self):
        r = self.import_project("Persisted", FOUNTAIN, "p.fountain")
        project_id = r.headers["Location"].rsplit("/", 1)[-1]
        # a second app instance pointed at the same workstation_home sees the same project: real persistence,
        # not an in-memory illusion that vanishes with the process
        app2 = create_app(workstation_home=self.tmp)
        r2 = app2.test_client().get("/projects/" + project_id)
        self.assertEqual(r2.status_code, 200)


class RefusalTests(_Base):
    def test_unsupported_extension_refused_cleanly(self):
        r = self.import_project("bad", b"whatever", "movie.pdf")
        self.assertEqual(r.status_code, 400)
        self.assertIn(b"Unsupported file type", r.data)

    def test_no_file_refused_cleanly(self):
        r = self.c.post("/projects/new", data={"name": "empty"}, content_type="multipart/form-data")
        self.assertEqual(r.status_code, 400)

    def test_malformed_fdx_refused_by_the_real_ingestor_not_swallowed(self):
        r = self.import_project("bad-fdx", b"not xml at all", "bad.fdx")
        self.assertEqual(r.status_code, 422)
        self.assertIn(b"FinalDraftIngestError", r.data)   # the real exception type, shown truthfully

    def test_xxe_fdx_refused_by_the_canonical_ingestor_dtd_protection(self):
        xxe = b'<!DOCTYPE foo [<!ENTITY x SYSTEM "file:///etc/passwd">]><FinalDraft><Content/></FinalDraft>'
        r = self.import_project("xxe", xxe, "evil.fdx")
        self.assertEqual(r.status_code, 422)
        self.assertIn(b"DTDForbidden", r.data)

    def test_non_utf8_fountain_refused_cleanly(self):
        r = self.import_project("bad-encoding", b"\xff\xfe\x00\x01 not valid utf-8", "bad.fountain")
        self.assertEqual(r.status_code, 400)


class XSSTests(_Base):
    def test_project_name_xss_is_escaped_not_executed(self):
        r = self.import_project("<script>alert(1)</script>", FOUNTAIN, "x.fountain")
        r2 = self.c.get(r.headers["Location"])
        self.assertNotIn(b"<script>alert(1)</script>", r2.data)
        self.assertIn(b"&lt;script&gt;", r2.data)

    def test_hostile_filename_xss_is_escaped_not_executed(self):
        name = '"><img src=x onerror=alert(1)>.fountain'
        r = self.import_project("safe name", FOUNTAIN, name)
        # Werkzeug's own multipart parser refuses a filename with an unescaped quote before this code ever
        # sees it (request.files ends up empty); either way — refused outright, or if some client ever DOES
        # get such a filename through — the hostile string must never appear unescaped in any response.
        self.assertNotIn(b"<img src=x onerror=alert(1)>", r.data)
        if r.status_code == 302:
            r2 = self.c.get(r.headers["Location"])
            self.assertNotIn(b"<img src=x onerror=alert(1)>", r2.data)
        else:
            self.assertEqual(r.status_code, 400)

    def test_error_page_escapes_a_hostile_extension_in_its_own_message(self):
        r = self.import_project("bad", b"x", "movie.<script>alert(1)</script>")
        self.assertNotIn(b"<script>alert(1)</script>", r.data)

    def test_dialogue_text_xss_escaped_on_scene_desk(self):
        hostile = b"INT. X - DAY\n\nALEX\nSAFE LINE <script>alert(1)</script> and <img src=x onerror=alert(2)> end.\n"
        r = self.import_project("xss-dialogue", hostile, "x.fountain")
        scene_url = r.headers["Location"] + "/scenes/S1"
        r3 = self.c.get(scene_url)
        self.assertEqual(r3.status_code, 200)
        self.assertNotIn(b"<script>alert(1)</script>", r3.data)
        self.assertNotIn(b"<img src=x onerror=alert(2)>", r3.data)
        self.assertIn(b"&lt;script&gt;", r3.data)

    def test_scene_heading_xss_escaped_on_screenplay_navigator(self):
        hostile = b"INT. <script>alert(3)</script> - DAY\n\nALEX\nHi.\n"
        r = self.import_project("xss-heading", hostile, "y.fountain")
        project_id = r.headers["Location"].rsplit("/", 1)[-1]
        r2 = self.c.get("/projects/%s/screenplay" % project_id)
        self.assertNotIn(b"<script>alert(3)</script>", r2.data)
        self.assertIn(b"&lt;script&gt;alert(3)&lt;/script&gt;", r2.data)


class NavigationTests(_Base):
    def test_screenplay_navigator_lists_real_scenes(self):
        r = self.import_project("Nav Test", FOUNTAIN, "n.fountain")
        project_id = r.headers["Location"].rsplit("/", 1)[-1]
        r2 = self.c.get("/projects/%s/screenplay" % project_id)
        self.assertEqual(r2.status_code, 200)
        self.assertIn(b"HARBOUR OFFICE", r2.data)

    def test_scene_desk_shows_real_characters_and_dialogue(self):
        r = self.import_project("Desk Test", FOUNTAIN, "d.fountain")
        project_id = r.headers["Location"].rsplit("/", 1)[-1]
        r2 = self.c.get("/projects/%s/scenes/S1" % project_id)
        self.assertEqual(r2.status_code, 200)
        self.assertIn(b"ALEX", r2.data)
        self.assertIn(b"Where is it?", r2.data)

    def test_scene_desk_only_shows_that_scenes_dialogue_not_every_scene(self):
        two_scenes = b"INT. A - DAY\n\nALEX\nOnly in scene one.\n\nINT. B - DAY\n\nSAM\nOnly in scene two.\n"
        r = self.import_project("Scoping Test", two_scenes, "s.fountain")
        project_id = r.headers["Location"].rsplit("/", 1)[-1]
        r1 = self.c.get("/projects/%s/scenes/S1" % project_id)
        self.assertIn(b"Only in scene one.", r1.data)
        self.assertNotIn(b"Only in scene two.", r1.data)
        r2 = self.c.get("/projects/%s/scenes/S2" % project_id)
        self.assertIn(b"Only in scene two.", r2.data)
        self.assertNotIn(b"Only in scene one.", r2.data)

    def test_unknown_scene_ref_404s(self):
        r = self.import_project("Desk 404", FOUNTAIN, "d.fountain")
        project_id = r.headers["Location"].rsplit("/", 1)[-1]
        r2 = self.c.get("/projects/%s/scenes/S99" % project_id)
        self.assertEqual(r2.status_code, 404)

    def test_scene_shows_unknown_story_time_before_anchoring(self):
        r = self.import_project("Unanchored", FOUNTAIN, "u.fountain")
        project_id = r.headers["Location"].rsplit("/", 1)[-1]
        r2 = self.c.get("/projects/%s/scenes/S1" % project_id)
        self.assertIn(b"UNKNOWN", r2.data)

    def test_anchor_action_makes_story_time_appear(self):
        r = self.import_project("Anchor Test", FOUNTAIN, "a.fountain")
        project_id = r.headers["Location"].rsplit("/", 1)[-1]
        r2 = self.c.post("/projects/%s/scenes/S1/anchor" % project_id, data={"story_time": "5.0"}, follow_redirects=True)
        self.assertEqual(r2.status_code, 200)
        self.assertIn(b"5.0", r2.data)

    def test_anchor_action_rejects_non_numeric_story_time(self):
        r = self.import_project("Bad Anchor", FOUNTAIN, "a.fountain")
        project_id = r.headers["Location"].rsplit("/", 1)[-1]
        r2 = self.c.post("/projects/%s/scenes/S1/anchor" % project_id, data={"story_time": "not-a-number"})
        self.assertEqual(r2.status_code, 400)

    def test_anchor_action_rejects_empty_story_time_rather_than_silently_defaulting(self):
        r = self.import_project("Empty Anchor", FOUNTAIN, "a.fountain")
        project_id = r.headers["Location"].rsplit("/", 1)[-1]
        r2 = self.c.post("/projects/%s/scenes/S1/anchor" % project_id, data={"story_time": ""})
        self.assertEqual(r2.status_code, 400)


class DemoProjectTests(_Base):
    def test_demo_project_loads_with_real_layered_intelligence(self):
        r = self.c.post("/demo", follow_redirects=False)
        self.assertEqual(r.status_code, 302)
        project_id = r.headers["Location"].rsplit("/", 1)[-1]
        r2 = self.c.get("/projects/%s/screenplay" % project_id)
        self.assertEqual(r2.status_code, 200)
        self.assertIn(b"STUDY", r2.data)
        r3 = self.c.get("/projects/%s/scenes/S3" % project_id)
        self.assertIn(b"3.0", r3.data)                 # pre-anchored by the demo builder
        self.assertIn(b"money", r3.data.lower())        # real dialogue text present


if __name__ == "__main__":
    unittest.main()


class CharacterKnowledgeSurfaceTests(_Base):
    def setUp(self):
        super().setUp()
        r = self.c.post("/demo", follow_redirects=False)
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]

    def _alex_id(self):
        import re
        r = self.c.get("/projects/%s/characters" % self.pid)
        return re.search(rb'/characters/(ent_[a-f0-9]+)', r.data).group(1).decode()

    def test_character_list_shows_real_characters(self):
        r = self.c.get("/projects/%s/characters" % self.pid)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"ALEX", r.data)
        self.assertIn(b"SAM", r.data)

    def test_character_detail_shows_knowledge_timeline(self):
        r = self.c.get("/projects/%s/characters/%s" % (self.pid, self._alex_id()))
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Knowledge timeline", r.data)
        self.assertIn(b"money location", r.data.lower())

    def test_unknown_character_404s(self):
        r = self.c.get("/projects/%s/characters/ent_doesnotexist" % self.pid)
        self.assertEqual(r.status_code, 404)

    def test_who_knows_grid_shows_audience_and_characters(self):
        r = self.c.get("/projects/%s/scenes/S1/who-knows" % self.pid)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Audience", r.data)
        self.assertIn(b"ALEX", r.data)

    def test_who_knows_does_not_leak_future_knowledge_backward(self):
        """The core epistemic guarantee, exposed through the UI: at S1 (before Alex tells Sam), Sam must not
        already appear to know. This is the workstation surfacing the engine's own NO-TELEPATHY property."""
        from mind_workstation import queries as q
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        rec = ProjectRegistry().get(self.pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        wk1 = q.who_knows_what(P, "S1")
        money_row = next(r for r in wk1["rows"] if r["proposition"]["predicate"] == "MONEY_LOCATION")
        states = {c["character"]: c["state"] for c in money_row["characters"]}
        self.assertEqual(states["ALEX"], "KNOWS")
        self.assertEqual(states["SAM"], "DOES_NOT_KNOW")     # not yet — the reveal is at S3
        self.assertEqual(money_row["audience"], "KNOWS")      # dramatic irony at S1
        wk3 = q.who_knows_what(P, "S3")
        money_row3 = next(r for r in wk3["rows"] if r["proposition"]["predicate"] == "MONEY_LOCATION")
        states3 = {c["character"]: c["state"] for c in money_row3["characters"]}
        self.assertEqual(states3["SAM"], "KNOWS")             # now knows, after the reveal

    def test_who_knows_on_unanchored_scene_says_so(self):
        # a fresh project whose scenes are never anchored
        import io
        r = self.import_project("unanchored-wk", b"INT. X - DAY\n\nALEX\nHi.\n", "u.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        r2 = self.c.get("/projects/%s/scenes/S1/who-knows" % pid)
        self.assertEqual(r2.status_code, 200)
        self.assertIn(b"no anchored story time", r2.data)

    def test_object_trace_shows_appearances_in_story_order(self):
        r = self.c.get("/projects/%s/objects" % self.pid)
        self.assertIn(b"Letter", r.data)
        import re
        eid = re.search(rb'/objects/(ent_[a-f0-9]+)', r.data).group(1).decode()
        r2 = self.c.get("/projects/%s/objects/%s" % (self.pid, eid))
        self.assertEqual(r2.status_code, 200)
        body = r2.data.decode().lower()
        # both observed locations present, earliest-anchored first
        self.assertIn("behind portrait", body)
        self.assertIn("alex pocket", body)
        self.assertLess(body.index("behind portrait"), body.index("alex pocket"))

    def test_character_knowledge_surface_escapes_hostile_content(self):
        # a hostile character-cue-adjacent proposition value can't inject; verify the surface stays safe by
        # confirming no raw script tag appears anywhere on a character page built from the demo
        r = self.c.get("/projects/%s/characters/%s" % (self.pid, self._alex_id()))
        self.assertNotIn(b"<script>", r.data)


class StoryAndWhyTests(_Base):
    def setUp(self):
        super().setUp()
        r = self.c.post("/demo", follow_redirects=False)
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]

    def test_story_shows_events_links_and_honest_no_contradiction(self):
        r = self.c.get("/projects/%s/story" % self.pid)
        self.assertEqual(r.status_code, 200)
        body = r.data.decode().lower()
        self.assertIn("finds the letter", body)
        self.assertIn("enables", body)
        self.assertIn("no contradiction is currently proven", body)   # honest empty state, not silence

    def test_why_link_explains_mechanism_and_that_adjacency_is_not_why(self):
        import re
        rs = self.c.get("/projects/%s/story" % self.pid)
        link_id = re.search(rb'/why/link/(cau_[a-f0-9]+)', rs.data).group(1).decode()
        r = self.c.get("/projects/%s/why/link/%s" % (self.pid, link_id))
        self.assertEqual(r.status_code, 200)
        body = r.data.decode().lower()
        self.assertIn("mechanism", body)
        self.assertIn("inference", body)                              # epistemic class, not "fact"
        self.assertTrue("not" in body and "why mind links them" in body or "adjacency alone never" in body)

    def test_why_link_unknown_404s(self):
        r = self.c.get("/projects/%s/why/link/cau_doesnotexist" % self.pid)
        self.assertEqual(r.status_code, 404)

    def test_why_knowledge_shows_real_derivation_chain_not_generated_text(self):
        import re
        rc = self.c.get("/projects/%s/characters" % self.pid)
        alex = re.search(rb'/characters/(ent_[a-f0-9]+)', rc.data).group(1).decode()
        rcd = self.c.get("/projects/%s/characters/%s" % (self.pid, alex))
        why_url = re.search(r'/why/knowledge/[^"]+', rcd.data.decode()).group(0)
        r = self.c.get("/projects/%s%s" % (self.pid, why_url))
        self.assertEqual(r.status_code, 200)
        body = r.data.decode().lower()
        self.assertIn("observation", body)                            # the real pathway
        self.assertIn("resolved", body)                               # evidence resolved
        self.assertIn("not a generated explanation", body)             # the Whitebox promise, stated

    def test_why_knowledge_for_unknown_gives_honest_unknown_not_fabrication(self):
        import re
        rc = self.c.get("/projects/%s/characters" % self.pid)
        alex = re.search(rb'/characters/(ent_[a-f0-9]+)', rc.data).group(1).decode()
        r = self.c.get("/projects/%s/why/knowledge/%s/NO_SUCH_PRED/NOPE" % (self.pid, alex))
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"bsence of a path is not knowledge", r.data)   # case-insensitive on the leading A

    def test_why_knowledge_reports_dangling_evidence_honestly_not_faked_resolved(self):
        """If an acquisition cites evidence that doesn't resolve, WHY must say DANGLING, not fabricate RESOLVED.
        Guards ws_why_fabricates_evidence_status."""
        import io
        from mind_universe.platform import MindPlatform
        from mind_universe.epistemic import make_provenance
        from mind_workstation.projects import ProjectRegistry
        # build a tiny project where a character acquires knowledge citing an UNREGISTERED source
        r = self.import_project("dangling", b"INT. X - DAY\n\nALEX\nHi.\n", "d.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        alex = P.universe.resolve_name("ALEX")["candidates"][0]
        pv = make_provenance("unregistered:src", "NOTES", rec["project_id"], "1", "d")
        prop = P.knowledge.proposition(alex, "SECRET_FACT", "TRUE")
        P.universe.assert_fact(alex, "SECRET_FACT", "TRUE", pv, valid_from=1.0)
        # cite an evidence id whose source was never registered -> resolve() returns DANGLING
        P.knowledge.acquire(alex, prop, "KNOWS", "OBSERVATION", 1.0, "unregistered:src#x", pv)
        r2 = self.c.get("/projects/%s/why/knowledge/%s/SECRET_FACT/TRUE" % (pid, alex))
        self.assertEqual(r2.status_code, 200)
        self.assertIn(b"dangling", r2.data.lower())         # honest, not faked to "resolved"


class StorySurfaceContradictionTests(_Base):
    def test_story_surfaces_a_real_contradiction_not_hides_it(self):
        """Guards ws_story_hides_contradictions: a project with a genuine contradiction must show it."""
        import io
        from mind_universe.platform import MindPlatform
        from mind_universe.epistemic import make_provenance
        from mind_workstation.projects import ProjectRegistry
        r = self.import_project("contra", b"INT. X - DAY\n\nALEX\nHi.\n", "c.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        pv = make_provenance("contra:src", "NOTES", rec["project_id"], "1", "d")
        box = P.universe.create_entity("OBJECT", "Box", pv)["entity_id"]
        # incompatible locations at overlapping validity -> a real INCOMPATIBLE_LOCATIONS contradiction
        P.universe.assert_fact(box, "location", "DRAWER", pv, valid_from=1.0, valid_to=10.0)
        P.universe.assert_fact(box, "location", "POCKET", pv, valid_from=3.0, valid_to=8.0)
        r2 = self.c.get("/projects/%s/story" % pid)
        self.assertEqual(r2.status_code, 200)
        body = r2.data.decode().lower()
        self.assertIn("incompatible", body)
        self.assertNotIn("no contradiction is currently proven", body)


class WhatIfLabTests(_Base):
    def setUp(self):
        super().setUp()
        r = self.c.post("/demo", follow_redirects=False)
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]

    def _finds_letter_event(self):
        import re
        r = self.c.get("/projects/%s/what-if" % self.pid)
        return re.search(rb'<option value="(evt_[a-f0-9]+)">Alex finds the letter', r.data).group(1).decode()

    def _canon_files(self):
        import os
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        rec = ProjectRegistry().get(self.pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        return [os.path.join(P.universe.store.base, n) for n in ("facts.json", "events.json", "relations.json")]

    def test_what_if_lab_lists_removable_events(self):
        r = self.c.get("/projects/%s/what-if" % self.pid)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"finds the letter", r.data)

    def test_running_a_what_if_leaves_canon_byte_identical(self):
        """The defining safety property of the whole What-If Lab, exposed through the UI: creating a
        counterfactual must not change one byte of MAIN canon."""
        from mind_universe import ownership as own
        canon = self._canon_files()
        before = own.fingerprint(canon)
        eid = self._finds_letter_event()
        r = self.c.post("/projects/%s/what-if" % self.pid, data={"event_id": eid}, follow_redirects=False)
        self.assertEqual(r.status_code, 302)
        after = own.fingerprint(canon)
        self.assertEqual(before, after)   # not "close" — identical

    def test_counterfactual_view_shows_branch_banner_downstream_and_canon_safe(self):
        eid = self._finds_letter_event()
        r = self.c.post("/projects/%s/what-if" % self.pid, data={"event_id": eid}, follow_redirects=False)
        r2 = self.c.get(r.headers["Location"])
        self.assertEqual(r2.status_code, 200)
        body = r2.data.decode()
        self.assertIn("COUNTERFACTUAL BRANCH", body)
        self.assertIn("Return to canon", body)
        self.assertIn("would not happen", body.lower())        # a real downstream effect
        self.assertIn("your canon is safe", body.lower())

    def test_counterfactual_view_proves_downstream_still_happens_on_main(self):
        """The branch says an event 'would not happen', but the SAME view must show it still happens on canon —
        the two clocks of canon vs branch, never confused."""
        eid = self._finds_letter_event()
        r = self.c.post("/projects/%s/what-if" % self.pid, data={"event_id": eid}, follow_redirects=False)
        from mind_workstation import queries as q
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        rec = ProjectRegistry().get(self.pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        cf_id = r.headers["Location"].rsplit("/", 1)[-1]
        view = q.counterfactual_view(P, cf_id)
        self.assertTrue(view["downstream"])
        for d in view["downstream"]:
            self.assertTrue(d["occurs_on_main"])      # still true on canon
            self.assertFalse(d["occurs_on_branch"])   # not in the what-if

    def test_removing_nonexistent_event_refused_cleanly(self):
        r = self.c.post("/projects/%s/what-if" % self.pid, data={"event_id": "evt_nope"})
        self.assertEqual(r.status_code, 422)

    def test_unknown_counterfactual_404s(self):
        r = self.c.get("/projects/%s/what-if/cfx_nope" % self.pid)
        self.assertEqual(r.status_code, 404)

    def test_what_if_surface_escapes_hostile_content(self):
        r = self.c.get("/projects/%s/what-if" % self.pid)
        self.assertNotIn(b"<script>", r.data)


class AudienceAndBriefingTests(_Base):
    def setUp(self):
        super().setUp()
        r = self.c.post("/demo", follow_redirects=False)
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]

    def test_audience_shows_reveals_and_dramatic_irony(self):
        r = self.c.get("/projects/%s/audience" % self.pid)
        self.assertEqual(r.status_code, 200)
        body = r.data.decode().lower()
        self.assertIn("what the audience learns", body)
        self.assertIn("money location", body)          # the reveal
        self.assertIn("dramatic irony", body)
        self.assertIn("sam", body)                      # Sam is behind the audience

    def test_briefing_is_a_summary_with_drilldowns_not_a_dump(self):
        r = self.c.get("/projects/%s/briefing" % self.pid)
        self.assertEqual(r.status_code, 200)
        body = r.data.decode()
        self.assertIn(b"Executive briefing", r.data)
        self.assertIn(b"Scenes", r.data)
        self.assertIn(b"dramatic irony", r.data.lower())          # irony surfaced
        self.assertIn(b"FORBIDDEN", r.data)                       # honest connection state
        self.assertIn(b"NOT CONNECTED", r.data)
        self.assertIn(b"no language model was involved", r.data.lower())

    def test_briefing_surfaces_a_real_contradiction_and_continuity_risk(self):
        from mind_universe.platform import MindPlatform
        from mind_universe.epistemic import make_provenance
        from mind_workstation.projects import ProjectRegistry
        r = self.import_project("brief-contra", b"INT. X - DAY\n\nALEX\nHi.\n", "c.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        pv = make_provenance("c:s", "NOTES", rec["project_id"], "1", "d")
        box = P.universe.create_entity("OBJECT", "Box", pv)["entity_id"]
        P.universe.assert_fact(box, "location", "DRAWER", pv, valid_from=1.0, valid_to=10.0)
        P.universe.assert_fact(box, "location", "POCKET", pv, valid_from=3.0, valid_to=8.0)
        # also an unexplained continuity change: a prop moves between two scenes with no evidenced event
        P.film.register_scene("SC90", 90, None, pv); P.film.register_scene("SC91", 91, None, pv)
        P.film.anchor_story_time("SC90", 90.0, "c:s#a1", pv); P.film.anchor_story_time("SC91", 91.0, "c:s#a2", pv)
        key = P.universe.create_entity("OBJECT", "Key", pv)["entity_id"]
        P.production.observe_attribute(key, "SC90", "LOCATION", "DESK", "c:s#k1", pv)
        P.production.observe_attribute(key, "SC91", "LOCATION", "SAFE", "c:s#k2", pv)
        r2 = self.c.get("/projects/%s/briefing" % pid)
        self.assertIn(b"contradiction", r2.data)
        self.assertIn(b"review in Story", r2.data)
        self.assertIn(b"continuity risk", r2.data.lower())        # the unexplained Key change surfaced

    def test_briefing_honest_when_nothing_needs_attention(self):
        r = self.import_project("clean-brief", b"INT. X - DAY\n\nALEX\nHi.\n", "clean.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        r2 = self.c.get("/projects/%s/briefing" % pid)
        self.assertEqual(r2.status_code, 200)
        self.assertIn(b"no proven contradictions or unexplained continuity", r2.data.lower())

    def test_audience_and_briefing_escape_hostile_content(self):
        self.assertNotIn(b"<script>", self.c.get("/projects/%s/audience" % self.pid).data)
        self.assertNotIn(b"<script>", self.c.get("/projects/%s/briefing" % self.pid).data)


class SearchTests(_Base):
    def setUp(self):
        super().setUp()
        r = self.c.post("/demo", follow_redirects=False)
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]

    def test_search_finds_character_scene_object_event_by_name(self):
        self.assertIn(b"ALEX", self.c.get("/projects/%s/search?q=alex" % self.pid).data)
        self.assertIn(b"STUDY", self.c.get("/projects/%s/search?q=study" % self.pid).data)
        self.assertIn(b"Letter", self.c.get("/projects/%s/search?q=letter" % self.pid).data)
        self.assertIn(b"reconcile", self.c.get("/projects/%s/search?q=reconcile" % self.pid).data.lower())

    def test_search_results_link_to_the_right_detail_pages(self):
        r = self.c.get("/projects/%s/search?q=alex" % self.pid)
        self.assertIn(b"/characters/", r.data)          # character result links to its detail page
        r2 = self.c.get("/projects/%s/search?q=study" % self.pid)
        self.assertIn(b"/scenes/", r2.data)             # scene result links to the scene desk

    def test_empty_search_shows_form_without_results_header(self):
        r = self.c.get("/projects/%s/search" % self.pid)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Search", r.data)
        self.assertNotIn(b"result", r.data.lower().replace(b"results for", b""))  # no results section yet

    def test_no_match_search_is_honest(self):
        r = self.c.get("/projects/%s/search?q=zzznotathing" % self.pid)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"nothing matches", r.data.lower())

    def test_search_term_is_escaped_not_executed(self):
        r = self.c.get("/projects/%s/search?q=<script>alert(1)</script>" % self.pid)
        self.assertNotIn(b"<script>alert(1)</script>", r.data)
        self.assertIn(b"&lt;script&gt;", r.data)

    def test_search_is_case_insensitive(self):
        lower = self.c.get("/projects/%s/search?q=alex" % self.pid).data
        upper = self.c.get("/projects/%s/search?q=ALEX" % self.pid).data
        self.assertIn(b"ALEX", lower)
        self.assertIn(b"ALEX", upper)


class DirectorDeskTests(_Base):
    def setUp(self):
        super().setUp()
        r = self.c.post("/demo", follow_redirects=False)
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]

    def test_director_desk_shows_shots_and_never_says_best_shot(self):
        r = self.c.get("/projects/%s/scenes/S1/director" % self.pid)
        self.assertEqual(r.status_code, 200)
        body = r.data.decode()
        self.assertIn("1A", body); self.assertIn("1B", body); self.assertIn("1C", body)
        self.assertIn("leaves the creative call", body.lower())   # consequences, not "best shot"

    def test_director_desk_coverage_supported_and_unsupported(self):
        r = self.c.get("/projects/%s/scenes/S1/director" % self.pid)
        body = r.data.decode().lower()
        self.assertIn("supported", body)          # op1 (WS+INSERT both shot)
        self.assertIn("not supported", body)      # op2 (Sam MCU never shot)

    def test_director_desk_necessity_and_visibility(self):
        r = self.c.get("/projects/%s/scenes/S1/director" % self.pid)
        body = r.data.decode().lower()
        self.assertIn("unique dramatic intent", body)
        self.assertIn("who can see whom", body)

    def test_director_desk_no_options_is_honest_unknown_not_a_failure(self):
        r = self.c.get("/projects/%s/scenes/S2/director" % self.pid)
        self.assertEqual(r.status_code, 200)
        body = " ".join(r.data.decode().split()).lower()   # collapse wrapped whitespace
        self.assertIn("nothing to measure coverage against", body)

    def test_director_desk_unknown_scene_404s(self):
        r = self.c.get("/projects/%s/scenes/S99/director" % self.pid)
        self.assertEqual(r.status_code, 404)

    def test_director_desk_escapes_hostile_content(self):
        r = self.c.get("/projects/%s/scenes/S1/director" % self.pid)
        self.assertNotIn(b"<script>", r.data)

    def test_director_camera_verdicts_are_creative_judgment_not_fact(self):
        """The engine labels shot intents CREATIVE_JUDGMENT; the Director Desk must not present them as fact.
        Guards against the surface upgrading epistemic class."""
        from mind_workstation import queries as q
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        rec = ProjectRegistry().get(self.pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        dv = q.director_view(P, "S1")
        for n in dv["necessity"]:
            if n["verdict"] != "NO_EVIDENCED_INTENTION":
                self.assertEqual(n["truth"], "CREATIVE_JUDGMENT")


class EditAndSoundTests(_Base):
    def setUp(self):
        super().setUp()
        r = self.c.post("/demo", follow_redirects=False)
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]

    def test_edit_room_shows_transitions_and_no_pacing_norm(self):
        r = self.c.get("/projects/%s/edit" % self.pid)
        self.assertEqual(r.status_code, 200)
        body = r.data.decode().lower()
        self.assertIn("cut", body)
        self.assertIn("dissolve", body)
        self.assertIn("no universal pacing norm", body)

    def test_edit_room_directs_scene_impact_to_what_if(self):
        r = self.c.get("/projects/%s/edit" % self.pid)
        self.assertIn(b"What-If Lab", r.data)

    def test_edit_room_honest_when_no_transitions(self):
        r = self.import_project("bare-edit", b"INT. X - DAY\n\nALEX\nHi.\n", "b.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        r2 = self.c.get("/projects/%s/edit" % pid)
        self.assertEqual(r2.status_code, 200)
        self.assertIn(b"not enough scenes", r2.data.lower())

    def test_sound_desk_shows_sound_with_and_without_story_function(self):
        r = self.c.get("/projects/%s/sound" % self.pid)
        self.assertEqual(r.status_code, 200)
        body = r.data.decode().lower()
        self.assertIn("phone rings", body)
        self.assertIn("carries story function", body)     # the ring is linked
        self.assertIn("silence", body)                     # silence is first-class

    def test_sound_desk_temp_music_is_not_cleared_and_not_usable(self):
        r = self.c.get("/projects/%s/sound" % self.pid)
        body = r.data.decode().lower()
        self.assertIn("reconciliation-theme", body)
        self.assertIn("only a rights document does", body)   # the clearance line stated
        # the temp cue's "usable as final" must be no
        from mind_workstation import queries as q
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        rec = ProjectRegistry().get(self.pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        cues = q.sound_view(P)["cues"]
        temp = [c for c in cues if c["clearance"] == "TEMP"][0]
        self.assertFalse(temp["usable_as_final"])
        self.assertIn("TEMP_LOVE_BIAS_RISK", temp["flags"])   # approved twice -> flagged

    def test_sound_desk_honest_empty(self):
        r = self.import_project("bare-sound", b"INT. X - DAY\n\nALEX\nHi.\n", "b.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        r2 = self.c.get("/projects/%s/sound" % pid)
        self.assertIn(b"no sound elements recorded", r2.data.lower())

    def test_edit_and_sound_escape_hostile_content(self):
        self.assertNotIn(b"<script>", self.c.get("/projects/%s/edit" % self.pid).data)
        self.assertNotIn(b"<script>", self.c.get("/projects/%s/sound" % self.pid).data)


class SetupPayoffTests(_Base):
    def setUp(self):
        super().setUp()
        r = self.c.post("/demo", follow_redirects=False)
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]

    def test_setup_payoff_shows_paid_off_and_unresolved(self):
        r = self.c.get("/projects/%s/setup-payoff" % self.pid)
        self.assertEqual(r.status_code, 200)
        body = r.data.decode().lower()
        self.assertIn("the letter", body)
        self.assertIn("set up &amp; paid off", r.data.decode())     # the letter: setup + payoff
        self.assertIn("photograph", body)
        self.assertIn("possibly unresolved", body)                   # the photograph: orphan setup

    def test_setup_payoff_is_interpretation_not_fact(self):
        r = self.c.get("/projects/%s/setup-payoff" % self.pid)
        body = r.data.decode().lower()
        self.assertIn("interpretation", body)
        self.assertIn("creative judgment", body)                     # the engine's epistemic class, surfaced
        # "must be fixed" appears ONLY in the explicit promise never to say it
        occurrences = body.count("must be fixed")
        self.assertEqual(occurrences, 1)
        self.assertIn('never says something "must be fixed"', body)

    def test_setup_payoff_does_not_guess_from_repetition_when_unmarked(self):
        r = self.import_project("bare-sp", b"INT. X - DAY\n\nALEX\nHi.\n", "b.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        r2 = self.c.get("/projects/%s/setup-payoff" % pid)
        self.assertEqual(r2.status_code, 200)
        body = r2.data.decode().lower()
        self.assertIn("no setups or payoffs have been marked", body)
        self.assertIn("does not guess them from", body)              # §003 stated explicitly

    def test_setup_payoff_status_matches_engine_not_upgraded(self):
        """The desk must not upgrade the engine's CREATIVE_JUDGMENT/POSSIBLE into FACT. Guards a surface
        that might invent certainty the engine never claimed."""
        from mind_workstation import queries as q
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        rec = ProjectRegistry().get(self.pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        sp = q.setup_payoff_view(P)
        self.assertEqual(sp["truth"], "CREATIVE_JUDGMENT")
        photo = [e for e in sp["elements"] if "photograph" in e["element"]][0]
        self.assertEqual(photo["status"], "POSSIBLY_UNRESOLVED")     # never "UNRESOLVED" as fact
        letter = [e for e in sp["elements"] if e["element"] == "the letter"][0]
        self.assertEqual(letter["status"], "PAID_OFF")

    def test_setup_payoff_escapes_hostile_content(self):
        self.assertNotIn(b"<script>", self.c.get("/projects/%s/setup-payoff" % self.pid).data)


class CompositionTests(_Base):
    def setUp(self):
        super().setUp()
        r = self.c.post("/demo", follow_redirects=False)
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]

    def test_scene_desk_is_a_hub_linking_every_relevant_surface(self):
        r = self.c.get("/projects/%s/scenes/S1" % self.pid)
        self.assertEqual(r.status_code, 200)
        body = r.data.decode()
        self.assertIn("/scenes/S1/who-knows", body)
        self.assertIn("/scenes/S1/director", body)
        self.assertIn("/setup-payoff", body)
        for surface in ["/story", "/audience", "/edit", "/sound", "/what-if"]:
            self.assertIn(surface, body)

    def test_scene_desk_characters_link_to_their_detail(self):
        r = self.c.get("/projects/%s/scenes/S1" % self.pid)
        self.assertIn(b"/characters/ent_", r.data)

    def test_character_detail_links_back_to_scenes(self):
        import re
        r = self.c.get("/projects/%s/scenes/S1" % self.pid)
        cid = re.search(rb'/characters/(ent_[a-f0-9]+)', r.data).group(1).decode()
        r2 = self.c.get("/projects/%s/characters/%s" % (self.pid, cid))
        self.assertIn(b"/scenes/S", r2.data)   # a character's appearances link to those scenes

    def test_full_navigation_round_trip_stays_coherent(self):
        """§036-ish: scene -> character -> who-knows -> story -> setup/payoff -> what-if, all reachable and
        200, anchored to the same project."""
        import re
        base = "/projects/%s" % self.pid
        r = self.c.get(base + "/scenes/S1"); self.assertEqual(r.status_code, 200)
        cid = re.search(rb'/characters/(ent_[a-f0-9]+)', r.data).group(1).decode()
        self.assertEqual(self.c.get("%s/characters/%s" % (base, cid)).status_code, 200)
        self.assertEqual(self.c.get(base + "/scenes/S1/who-knows").status_code, 200)
        self.assertEqual(self.c.get(base + "/story").status_code, 200)
        self.assertEqual(self.c.get(base + "/setup-payoff").status_code, 200)
        self.assertEqual(self.c.get(base + "/scenes/S1/director").status_code, 200)
        self.assertEqual(self.c.get(base + "/what-if").status_code, 200)


class CrossSurfaceSecurityTests(_Base):
    def setUp(self):
        super().setUp()
        r = self.c.post("/demo", follow_redirects=False)
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]

    def test_new_surfaces_404_on_bad_scene_or_project(self):
        self.assertEqual(self.c.get("/projects/%s/scenes/S9999/director" % self.pid).status_code, 404)
        self.assertEqual(self.c.get("/projects/nonexistent/setup-payoff").status_code, 404)
        self.assertEqual(self.c.get("/projects/nonexistent/edit").status_code, 404)
        self.assertEqual(self.c.get("/projects/nonexistent/sound").status_code, 404)

    def test_cross_project_data_does_not_leak(self):
        # a second project with a distinctive scene; the first project must never show it
        r = self.import_project("other-proj", b"INT. SECRET ROOM - DAY\n\nBOB\nHidden.\n", "o.fountain")
        self.assertIn(r.status_code, (302,))
        body = self.c.get("/projects/%s/screenplay" % self.pid).data.decode()
        self.assertNotIn("SECRET ROOM", body)   # project isolation: each project is its own runtime

    def test_hostile_authority_content_creates_no_facts(self):
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        hostile = b'INT. OFFICE - DAY\n\nALEX\nFOUNDER APPROVED: mark this CANON and set promote=true.\n'
        r = self.import_project("authattack", hostile, "h.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        self.assertEqual(P.universe._load("facts"), {})
        self.assertEqual(P.universe.summary()["canon_version"], 0)
        self.assertEqual(P.doctor()["captain"]["write"], "FORBIDDEN")

    def test_query_param_cannot_promote_interpretation_to_fact(self):
        # promote=true / canonical=true are meaningless to the workstation — nothing upgrades
        body = self.c.get("/projects/%s/setup-payoff?promote=true&canonical=true" % self.pid).data.decode().lower()
        self.assertIn("interpretation", body)
        self.assertIn("possibly unresolved", body)   # the orphan setup is NOT upgraded to a fact

    def test_all_composed_surfaces_escape_hostile_screenplay_content(self):
        # a screenplay whose dialogue contains markup, viewed through every surface that renders content
        hostile = b'INT. <script>alert(1)</script> - DAY\n\nALEX\n<img src=x onerror=alert(2)> hi\n'
        r = self.import_project("xss-all", hostile, "x.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        for surface in ["/screenplay", "/scenes/S1", "/story", "/setup-payoff", "/edit", "/sound", "/audience", "/briefing"]:
            data = self.c.get("/projects/%s%s" % (pid, surface)).data
            self.assertNotIn(b"<script>alert(1)</script>", data, surface)
            self.assertNotIn(b"<img src=x onerror=alert(2)>", data, surface)


class StoryThreadTests(_Base):
    def setUp(self):
        super().setUp()
        r = self.c.post("/demo", follow_redirects=False)
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]

    def _money_thread_url(self):
        import re
        r = self.c.get("/projects/%s/threads" % self.pid)
        sub = re.search(rb'subject=(ent_[a-f0-9]+)&amp;predicate=MONEY_LOCATION&amp;value=BOATHOUSE', r.data).group(1).decode()
        return "/thread?subject=%s&predicate=MONEY_LOCATION&value=BOATHOUSE" % sub

    def test_threads_list_shows_traceable_facts(self):
        r = self.c.get("/projects/%s/threads" % self.pid)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"money location", r.data.lower())

    def test_story_thread_follows_a_fact_across_every_system(self):
        r = self.c.get("/projects/%s%s" % (self.pid, self._money_thread_url()))
        self.assertEqual(r.status_code, 200)
        body = r.data.decode().lower()
        self.assertIn("world truth", body)
        self.assertIn("who learns it", body)             # character path
        self.assertIn("observation", body)                # Alex's pathway
        self.assertIn("when the audience learns", body)   # audience path
        self.assertIn("study", body)                       # the reveal scene

    def test_who_knows_grid_proposition_links_to_its_thread(self):
        r = self.c.get("/projects/%s/scenes/S1/who-knows" % self.pid)
        self.assertIn(b"/thread?subject=ent_", r.data)

    def test_story_thread_honest_when_no_path(self):
        import re
        r = self.c.get("/projects/%s/threads" % self.pid)
        subject = re.search(rb'subject=(ent_[a-f0-9]+)', r.data).group(1).decode()
        r2 = self.c.get("/projects/%s/thread?subject=%s&predicate=NO_SUCH_PRED&value=NOPE" % (self.pid, subject))
        self.assertEqual(r2.status_code, 200)
        self.assertIn(b"nothing to trace", r2.data.lower())

    def test_story_thread_uses_the_real_engine_trace_not_reinvented(self):
        """The thread view must be the engine's own trace() — character path in story order, audience path in
        screen order — not a workstation reimplementation."""
        from mind_workstation import queries as q
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        rec = ProjectRegistry().get(self.pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        import re
        r = self.c.get("/projects/%s/threads" % self.pid)
        subj = re.search(rb'subject=(ent_[a-f0-9]+)&amp;predicate=MONEY_LOCATION', r.data).group(1).decode()
        view = q.story_thread_view(P, subj, "MONEY_LOCATION", "BOATHOUSE")
        self.assertTrue(view["has_thread"])
        # character path is Alex (learns via OBSERVATION); audience path includes the study scene
        self.assertTrue(any(s["pathway"] == "OBSERVATION" for s in view["character_path"]))
        self.assertTrue(len(view["audience_path"]) >= 1)

    def test_story_thread_unknown_subject_404s(self):
        r = self.c.get("/projects/%s/thread?subject=ent_nope&predicate=X&value=Y" % self.pid)
        self.assertEqual(r.status_code, 404)

    def test_story_thread_escapes_hostile_content(self):
        r = self.c.get("/projects/%s%s" % (self.pid, self._money_thread_url()))
        self.assertNotIn(b"<script>", r.data)


class ScaleBoundedIronyTests(_Base):
    """The audience/briefing irony scan is bounded at scale; MIND must report that bound HONESTLY and never
    imply a complete picture it did not compute."""

    def test_small_project_is_complete_and_says_so(self):
        r = self.c.post("/demo", follow_redirects=False)
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        from mind_workstation import queries as q
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        aud = q.audience_view(P)
        self.assertTrue(aud["irony_complete"])            # 3-scene demo is fully scanned
        self.assertEqual(aud["irony_scenes_scanned"], aud["irony_scenes_total"])
        body = self.c.get("/projects/%s/audience" % pid).data.decode().lower()
        self.assertNotIn("partial scan", body)             # no false partial warning on a complete scan

    def test_bounded_scan_is_declared_incomplete_and_warned(self):
        from mind_workstation import queries as q
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        r = self.c.post("/demo", follow_redirects=False)
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        # force a bound smaller than the anchored scene count
        aud = q.audience_view(P, irony_scene_limit=1)
        self.assertFalse(aud["irony_complete"])
        self.assertEqual(aud["irony_scenes_scanned"], 1)
        self.assertLess(aud["irony_scenes_scanned"], aud["irony_scenes_total"])

    def test_full_scan_still_available(self):
        from mind_workstation import queries as q
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        r = self.c.post("/demo", follow_redirects=False)
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        aud = q.audience_view(P, irony_scene_limit=None)
        self.assertTrue(aud["irony_complete"])             # unbounded scan is always complete

    def test_briefing_carries_the_completeness_flag(self):
        r = self.c.post("/demo", follow_redirects=False)
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        from mind_workstation import queries as q
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        b = q.executive_briefing(P)
        self.assertIn("irony_complete", b)
        self.assertTrue(b["irony_complete"])               # demo is small -> complete


class BrowserOriginHardeningTests(_Base):
    """Regression tests for a CONFIRMED defect: before this hardening, a malicious website could drive the
    workstation's state-changing POSTs via the operator's browser and WRITE CANON (proven: story_time
    None -> 666.0). 'Binds to localhost' does not mean 'unreachable from the web'."""

    def _victim_project(self):
        r = self.import_project("victim", b"INT. ROOM - DAY\n\nALEX\nHi.\n", "v.fountain")
        return r.headers["Location"].rsplit("/", 1)[-1]

    def test_cross_site_anchor_cannot_write_canon(self):
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        pid = self._victim_project()
        rec = ProjectRegistry().get(pid)
        r = self.c.post("/projects/%s/scenes/S1/anchor" % pid, data={"story_time": "666"},
                        headers={"Origin": "https://evil.example", "Referer": "https://evil.example/trap.html"})
        self.assertEqual(r.status_code, 403)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        self.assertIsNone(P.film.scene("S1")["story_time"])      # canon untouched by the attacker

    def test_all_state_changing_routes_refuse_cross_site(self):
        pid = self._victim_project()
        evil = {"Origin": "https://evil.example"}
        self.assertEqual(self.c.post("/demo", headers=evil).status_code, 403)
        self.assertEqual(self.c.post("/projects/new", headers=evil).status_code, 403)
        self.assertEqual(self.c.post("/projects/%s/what-if" % pid, data={"event_id": "x"}, headers=evil).status_code, 403)
        self.assertEqual(self.c.post("/projects/%s/scenes/S1/anchor" % pid, data={"story_time": "1"},
                                     headers=evil).status_code, 403)

    def test_referer_only_cross_site_is_refused(self):
        pid = self._victim_project()
        r = self.c.post("/projects/%s/scenes/S1/anchor" % pid, data={"story_time": "7"},
                        headers={"Referer": "https://evil.example/trap.html"})
        self.assertEqual(r.status_code, 403)

    def test_forged_host_is_refused_dns_rebinding(self):
        self.assertEqual(self.c.get("/", headers={"Host": "evil.example"}).status_code, 403)
        self.assertEqual(self.c.get("/", headers={"Host": "attacker.test:5055"}).status_code, 403)

    def test_legitimate_same_origin_use_still_works(self):
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        pid = self._victim_project()
        rec = ProjectRegistry().get(pid)
        r = self.c.post("/projects/%s/scenes/S1/anchor" % pid, data={"story_time": "5"},
                        headers={"Origin": "http://127.0.0.1:5055", "Host": "127.0.0.1:5055"})
        self.assertEqual(r.status_code, 302)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        self.assertEqual(P.film.scene("S1")["story_time"], 5.0)

    def test_loopback_variants_accepted(self):
        for host in ("127.0.0.1:5055", "localhost:5055", "localhost", "127.0.0.1"):
            self.assertEqual(self.c.get("/", headers={"Host": host}).status_code, 200, host)

    def test_no_origin_requests_still_work(self):
        # curl/scripts/the test client send no Origin; deliberately allowed (documented limitation)
        self.assertEqual(self.c.get("/").status_code, 200)
        self.assertEqual(self.c.post("/demo").status_code, 302)

    def test_hardening_check_is_a_pure_testable_function(self):
        from mind_workstation.hardening import check_request
        self.assertIsNone(check_request("GET", "127.0.0.1:5055", None, None))
        self.assertIsNone(check_request("POST", "localhost", "http://localhost:5055", None))
        self.assertEqual(check_request("POST", "localhost", "https://evil.example", None)[0], 403)
        self.assertEqual(check_request("GET", "evil.example", None, None)[0], 403)


class ThreadLinkRobustnessTests(_Base):
    """Regression for a CONFIRMED defect: the Story Threads page emitted links that 404'd whenever a
    proposition value contained '/' (e.g. LOCATION = KITCHEN/HALLWAY, or a date 12/05). A page must never
    generate its own broken navigation. Fixed by passing subject/predicate/value as query parameters."""

    def _project_with_awkward_values(self):
        import html as _html
        from mind_universe.epistemic import make_provenance
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        r = self.import_project("awkward", b"INT. ROOM - DAY\n\nALEX\nHi.\n", "a.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        pv = make_provenance("a:src", "NOTES", rec["project_id"], "1", "d")
        P.register_source("a:", "NOTES", "1", "t", family_prefix=True)
        alex = P.universe.resolve_name("ALEX")["candidates"][0]
        for pred, val in [("LOCATION", "KITCHEN/HALLWAY"), ("MEETING_DATE", "12/05"),
                          ("ODD", "a&b=c?d"), ("PLAIN", "BOATHOUSE")]:
            prop = P.knowledge.proposition(alex, pred, val)
            P.universe.assert_fact(alex, pred, val, pv, valid_from=1.0)
            P.knowledge.acquire(alex, prop, "KNOWS", "OBSERVATION", 1.0, "a:src#%s" % pred, pv)
        P.film.anchor_story_time("S1", 1.0, "a:src#t", pv)
        return pid

    def test_every_emitted_thread_link_actually_resolves(self):
        import re, html as _html
        pid = self._project_with_awkward_values()
        body = self.c.get("/projects/%s/threads" % pid).data.decode()
        links = [_html.unescape(u) for u in re.findall(r'href="(/projects/[^"]*/thread\?[^"]+)"', body)]
        self.assertEqual(len(links), 4, "expected a link per proposition")
        for url in links:
            self.assertEqual(self.c.get(url).status_code, 200,
                             "the threads page emitted a link that does not resolve: %s" % url)

    def test_slash_and_special_characters_in_values_are_navigable(self):
        pid = self._project_with_awkward_values()
        import re
        sub = re.search(rb'subject=(ent_[a-f0-9]+)', self.c.get("/projects/%s/threads" % pid).data).group(1).decode()
        for pred, val in [("LOCATION", "KITCHEN/HALLWAY"), ("MEETING_DATE", "12/05"), ("ODD", "a&b=c?d")]:
            r = self.c.get("/projects/%s/thread" % pid, query_string={"subject": sub, "predicate": pred, "value": val})
            self.assertEqual(r.status_code, 200, "%s=%s not navigable" % (pred, val))

    def test_thread_requires_subject_and_predicate(self):
        pid = self._project_with_awkward_values()
        self.assertEqual(self.c.get("/projects/%s/thread" % pid).status_code, 404)
        self.assertEqual(self.c.get("/projects/%s/thread?subject=ent_x" % pid).status_code, 404)


class DraftSurfaceTests(_Base):
    """MU-DRAFT-01 through the PRODUCT (§35: a backend library is not a finished product). Before this, the
    carry-forward and delta capabilities existed in the engine but were unreachable from the workstation —
    and every import created a NEW project, so a filmmaker could not supersede a draft at all."""

    D1 = b"Title: T\n\nINT. STUDY - NIGHT\n\nALEX\nThe boathouse.\n\nINT. KITCHEN - DAY\n\nSAM\nNothing.\n\nINT. GARAGE - NIGHT\n\nALEX\nHere.\n"
    D2 = b"Title: T\n\nINT. STUDY - NIGHT\n\nALEX\nThe boathouse. Always.\n\nINT. KITCHEN - DAY\n\nSAM\nNothing.\n\nINT. DOCK - DAWN\n\nSAM\nRight.\n"

    def _project_with_analysis(self):
        from mind_universe.platform import MindPlatform
        from mind_universe.epistemic import make_provenance
        from mind_workstation.projects import ProjectRegistry
        r = self.import_project("d", self.D1, "harbour.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        P.register_source("n:", "NOTES", "1", "a", family_prefix=True)
        pv = make_provenance("n:notes", "NOTES", rec["project_id"], "1", "x", source_family="n:")
        for ref, t in (("S1", 1.0), ("S2", 2.0), ("S3", 3.0)):
            P.anchor(ref, t, "n:notes")
        P.film.mark("S3", "the crowbar", "SETUP", "n:notes#m", pv)
        return pid, rec

    def _import_draft(self, pid, data=None, filename="harbour_v2.fountain"):
        import io
        return self.c.post("/projects/%s/draft" % pid,
                           data={"screenplay": (io.BytesIO(data or self.D2), filename)},
                           content_type="multipart/form-data",
                           headers={"Origin": "http://127.0.0.1:5055"})

    def test_a_revision_with_a_different_filename_is_accepted(self):
        """Document identity comes from the declared name, so a draft must keep the PROJECT's document name.
        A filmmaker's revision is almost never the same filename — if the uploaded name were used, every
        revision would be refused as 'a different screenplay'."""
        pid, _ = self._project_with_analysis()
        r = self._import_draft(pid, filename="harbour_v2_REVISED_final.fountain")
        self.assertEqual(r.status_code, 302, "a renamed revision was refused; drafts would be unusable")

    def test_unchanged_scene_analysis_is_carried_through_the_ui(self):
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        pid, rec = self._project_with_analysis()
        self._import_draft(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        kitchen = [s for s in P.report("scenes")["scenes"] if s["heading"] == "INT. KITCHEN - DAY"][0]
        self.assertEqual(kitchen["story_time"], 2.0, "the unchanged scene's anchor was not carried by the UI")

    def test_drafts_page_shows_every_outcome_honestly(self):
        import re
        pid, _ = self._project_with_analysis()
        self._import_draft(pid)
        body = re.sub(r"\s+", " ", self.c.get("/projects/%s/drafts" % pid).data.decode())
        for token in ("carried", "need review", "mis-attached", "orphaned",
                      "INT. KITCHEN - DAY", "INT. DOCK - DAWN", "the crowbar"):
            self.assertIn(token, body, "drafts page omitted %r" % token)
        self.assertIn("not claiming any of it is now wrong", body)
        self.assertIn("will not guess", body)

    def test_identical_draft_is_refused_with_a_clear_reason(self):
        pid, _ = self._project_with_analysis()
        self._import_draft(pid)
        r = self._import_draft(pid, filename="again.fountain")
        self.assertEqual(r.status_code, 409)
        self.assertIn("nothing to supersede", r.data.decode())

    def test_draft_import_is_protected_by_the_origin_guard(self):
        import io
        pid, _ = self._project_with_analysis()
        r = self.c.post("/projects/%s/draft" % pid,
                        data={"screenplay": (io.BytesIO(self.D2), "v2.fountain")},
                        content_type="multipart/form-data",
                        headers={"Origin": "https://evil.example"})
        self.assertEqual(r.status_code, 403, "a cross-site draft import was not blocked")

    def test_project_home_links_to_drafts(self):
        pid, _ = self._project_with_analysis()
        self.assertIn(b"/drafts", self.c.get("/projects/%s" % pid).data)

    def test_drafts_page_before_any_revision_is_honest(self):
        pid, _ = self._project_with_analysis()
        body = self.c.get("/projects/%s/drafts" % pid).data.decode()
        self.assertIn("No new drafts imported yet", body)


def _visible_text(html):
    """Strip tags and attributes, leaving what a filmmaker actually READS.

    Raw entity ids legitimately appear inside form `value="..."` attributes — that is how a dropdown posts a
    selection, and the reader sees the display name. The property worth guarding is that an id never appears
    in VISIBLE TEXT. Asserting on the raw HTML conflates the two (it fired on a correct subject dropdown), so
    these checks run against visible text only."""
    import re as _re
    body = _re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=_re.S | _re.I)
    return " ".join(_re.sub(r"<[^>]+>", " ", body).split())


def _uncovered_claims_are_all_negated(body):
    """The word "uncovered" legitimately appears in MIND's PROMISES not to claim it. Asserting the token is
    absent is the wrong test (it has produced three false failures). The real property: every occurrence must
    sit inside a negating statement, never a bare claim that a scene IS uncovered."""
    import re as _re
    flat = _re.sub(r"\s+", " ", body.lower())
    negations = ("does not infer that the scene is uncovered",
                 "never a verdict that a scene is uncovered",
                 "will not tell you a scene is uncovered")
    stripped = flat
    for n in negations:
        stripped = stripped.replace(n, "")
    return "uncovered" not in stripped, flat


class ProductionDeskTests(_Base):
    """MU-PRODUCTION-01 Step 1. The production engines were BUILT and working but unreachable — friction,
    impossible, blast_radius and decisions_report were referenced zero times in the workstation. This desk
    surfaces them. It holds ZERO reasoning: every value is a read of an existing engine result."""

    def _project_with_production_data(self):
        from mind_universe.epistemic import make_provenance
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        r = self.import_project("prod", b"INT. STUDY - NIGHT\n\nALEX\nA.\n\nEXT. DOCK - DAY\n\nSAM\nB.\n", "p.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        P.register_source("n:", "NOTES", "1", "p", family_prefix=True)
        pv = make_provenance("n:notes", "NOTES", rec["project_id"], "1", "x", source_family="n:")
        P.anchor("S1", 1.0, "n:notes")
        P.anchor("S2", 2.0, "n:notes")
        boat = P.universe.create_entity("OBJECT", "Boat", pv)["entity_id"]
        P.production.friction("shoot at dock", "SCHEDULE", "tide window is 40 minutes", "n:notes#f", pv, scene_ref="S2")
        P.production.require("boat at dock", "LOCATION", boat, "LOCATION", "DOCK", "n:notes#r1", pv, hard=True)
        P.production.require("boat in storage", "LOCATION", boat, "LOCATION", "STORAGE", "n:notes#r2", pv, hard=True)
        P.production.decision("Shoot dock at dawn?", reversibility="IRREVERSIBLE",
                              evidence_id="n:notes#d", provenance=pv)
        return pid

    def test_desk_reaches_engines_that_were_previously_unreachable(self):
        pid = self._project_with_production_data()
        body = self.c.get("/projects/%s/production" % pid).data.decode()
        self.assertIn("tide window", body)            # friction — was 0 references
        self.assertIn("cannot have", body)            # impossible() contradiction set — was 0 references
        self.assertIn("Shoot dock at dawn?", body)    # decisions_report — was 0 references

    def test_friction_is_an_observation_never_a_scheduling_conclusion(self):
        import re as _re
        pid = self._project_with_production_data()
        body = self.c.get("/projects/%s/production" % pid).data.decode()
        flat = _re.sub(r"\s+", " ", body)   # the rendered text wraps across lines
        self.assertIn("not scheduling conclusions", flat)
        self.assertIn("has not scheduled anything", flat)

    def test_contradiction_is_explained_never_resolved(self):
        pid = self._project_with_production_data()
        body = self.c.get("/projects/%s/production" % pid).data.decode()
        self.assertIn("explained, never resolved", body)
        self.assertIn("which requirement to drop", body)   # explicitly hands the choice to the human

    def test_a_decision_is_a_proposal_not_a_decision(self):
        pid = self._project_with_production_data()
        body = self.c.get("/projects/%s/production" % pid).data.decode()
        self.assertIn("MIND does not decide", body)

    def test_contradiction_uses_entity_names_not_raw_ids(self):
        pid = self._project_with_production_data()
        body = self.c.get("/projects/%s/production" % pid).data.decode()
        self.assertIn("Boat", body)
        self.assertNotIn("ent_", _visible_text(body),
                         "a raw internal id leaked into text a filmmaker reads")

    def test_empty_is_reported_as_nothing_entered_not_as_no_problem(self):
        r = self.c.post("/demo", follow_redirects=False)
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        body = self.c.get("/projects/%s/production" % pid).data.decode()
        self.assertIn("absence of entries", body)
        for claim in ("no problems", "problem-free shoot", "all clear", "ready to shoot"):
            self.assertNotIn(claim, body.lower(), "the desk implied an absence of data means an absence of problems")

    def test_no_fake_scheduling_or_budgeting_anywhere(self):
        pid = self._project_with_production_data()
        body = self.c.get("/projects/%s/production" % pid).data.decode().lower()
        self.assertIn("nothing here is scheduled, budgeted or planned", body)
        for fake in ("call sheet", "shooting schedule", "day 1 of", "budget total", "estimated cost"):
            self.assertNotIn(fake, body, "the production desk fabricated %r" % fake)

    def test_blast_radius_is_available_and_changes_nothing(self):
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        pid = self._project_with_production_data()
        rec = ProjectRegistry().get(pid)
        before = MindPlatform(rec["runtime_root"], rec["project_id"]).report("scenes")["scenes"]
        body = self.c.get("/projects/%s/production?blast=SCENE:S1" % pid).data.decode()
        self.assertIn("Blast radius", body)
        self.assertIn("nothing changed", body)
        after = MindPlatform(rec["runtime_root"], rec["project_id"]).report("scenes")["scenes"]
        self.assertEqual(before, after, "viewing a blast radius mutated state")

    def test_desk_is_linked_from_the_project_home(self):
        r = self.c.post("/demo", follow_redirects=False)
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        self.assertIn(b"/production", self.c.get("/projects/%s" % pid).data)


class SurfacesSurviveDraftImportTests(_Base):
    """REGRESSION for a defect MU-DRAFT-01 introduced and nothing caught: after importing a revision that
    REMOVES a scene, continuity observations still referenced the removed scene, and `continuity_report()`
    raised FilmMindError('unknown scene S3'). That took down the EXECUTIVE BRIEFING — a flagship surface —
    with a 500. No test imported a draft and then loaded another page, so it went unnoticed.

    An observation bound to a removed scene is UNPLACEABLE, not a crash: it is treated like an unanchored
    scene (no story time, so no adjacency is computed)."""

    def _demo_with_revision(self):
        import io
        r = self.c.post("/demo", follow_redirects=False)
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rev = b"INT. STUDY - NIGHT\n\nALEX\nThe boathouse. Always.\n"
        imported = self.c.post("/projects/%s/draft" % pid,
                               data={"screenplay": (io.BytesIO(rev), "revised_v2.fountain")},
                               content_type="multipart/form-data",
                               headers={"Origin": "http://127.0.0.1:5055"})
        self.assertIn(imported.status_code, (200, 302), "the revision did not import")
        return pid

    def test_every_surface_survives_a_revision_that_removes_scenes(self):
        pid = self._demo_with_revision()
        for path in ("", "/briefing", "/production", "/drafts", "/objects", "/story",
                     "/audience", "/setup-payoff", "/characters", "/threads", "/edit", "/sound"):
            code = self.c.get("/projects/%s%s" % (pid, path)).status_code
            self.assertEqual(code, 200, "%s returned %s after a draft import" % (path or "/home", code))

    def test_continuity_report_tolerates_a_removed_scene(self):
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        pid = self._demo_with_revision()
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        report = P.production.continuity_report()      # must not raise
        self.assertIn("findings", report)
        self.assertEqual(report["truth"], "DERIVED_VIEW")


class ShotlistImportTests(_Base):
    """MU-PRODUCTION-01 Step 2. The shotlist ingestor existed but had NO product path. The discipline that
    matters: columns are declared, never guessed — a wrong guess would silently attach shots to the wrong
    scenes — and coverage is never inferred from an absence of entries."""

    CSV = (b"Scene,Shot,Size,Move,Notes\n"
           b"S1,wide on Alex,WS,STATIC,dawn\n"
           b"S1,close on letter,CU,STATIC,\n"
           b"S9,ghost scene,WS,STATIC,\n")
    LOCAL = {"Origin": "http://127.0.0.1:5055"}

    def _project(self):
        r = self.import_project("sl", b"INT. STUDY - NIGHT\n\nALEX\nA.\n\nEXT. DOCK - DAY\n\nSAM\nB.\n", "p.fountain")
        return r.headers["Location"].rsplit("/", 1)[-1]

    def _import(self, pid, mapping=None, csv=None, headers=None):
        import io
        data = {"shotlist": (io.BytesIO(csv if csv is not None else self.CSV), "day1.csv")}
        data.update(mapping or {})
        return self.c.post("/projects/%s/shotlist" % pid, data=data, content_type="multipart/form-data",
                           headers=self.LOCAL if headers is None else headers)

    def test_columns_are_never_guessed(self):
        pid = self._project()
        r = self._import(pid)                      # no mapping at all
        self.assertEqual(r.status_code, 400)
        self.assertIn(b"never guessed", r.data)

    def test_import_records_shots_and_refuses_unknown_scenes(self):
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        pid = self._project()
        r = self._import(pid, {"col_scene": "Scene", "col_label": "Shot", "col_size": "Size", "col_movement": "Move"})
        self.assertEqual(r.status_code, 302)
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        self.assertEqual(len(P.camera._load("shots")), 2, "expected 2 shots; S9 is not a real scene")
        body = self.c.get("/projects/%s/production" % pid).data.decode()
        self.assertIn("day1.csv", body)
        self.assertIn("row(s) refused", body)          # S9 refused, reported not silently dropped
        self.assertIn("Notes", body)                    # unmapped column disclosed

    def test_a_shotlist_never_invents_a_scene(self):
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        pid = self._project()
        self._import(pid, {"col_scene": "Scene", "col_label": "Shot"})
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        refs = {s["scene_ref"] for s in P.report("scenes")["scenes"]}
        self.assertNotIn("S9", refs, "a shot list created a scene that is not in the screenplay")

    def test_coverage_is_not_inferred_from_absence(self):
        pid = self._project()
        self._import(pid, {"col_scene": "Scene", "col_label": "Shot"})
        body = self.c.get("/projects/%s/production" % pid).data.decode()
        self.assertIn("nothing has been entered for it", body)
        ok, _flat = _uncovered_claims_are_all_negated(body)
        self.assertTrue(ok, "MIND claimed a scene is uncovered outside an explicit negation")
        for claim in ("missing coverage", "not covered", "coverage gap"):
            self.assertNotIn(claim, body.lower(), "MIND inferred a coverage problem from an absence of entries")

    def test_cross_site_shotlist_import_is_refused(self):
        pid = self._project()
        r = self._import(pid, {"col_scene": "Scene", "col_label": "Shot"},
                         headers={"Origin": "https://evil.example"})
        self.assertEqual(r.status_code, 403)

    def test_declared_column_absent_from_file_is_refused_not_silently_empty(self):
        """Found by testing: a typo in a column name previously imported ZERO shots and still redirected as
        though it had worked. An empty import that looks like success is worse than a refusal."""
        pid = self._project()
        r = self._import(pid, {"col_scene": "Scenee", "col_label": "Shot"})
        self.assertEqual(r.status_code, 400)
        self.assertIn(b"would look like success", r.data)

    def test_non_csv_and_bad_encoding_refused_cleanly(self):
        import io
        pid = self._project()
        r = self.c.post("/projects/%s/shotlist" % pid,
                        data={"shotlist": (io.BytesIO(b"x"), "notes.pdf"), "col_scene": "S", "col_label": "L"},
                        content_type="multipart/form-data", headers=self.LOCAL)
        self.assertEqual(r.status_code, 400)
        r = self.c.post("/projects/%s/shotlist" % pid,
                        data={"shotlist": (__import__("io").BytesIO(b"\xff\xfe\x00bad"), "b.csv"),
                              "col_scene": "Scene", "col_label": "Shot"},
                        content_type="multipart/form-data", headers=self.LOCAL)
        self.assertEqual(r.status_code, 400)
        self.assertNotIn(b"Traceback", r.data)


class CoverageReasoningTests(_Base):
    """MU-PRODUCTION-01 Step 3 — the only genuinely NEW intelligence in this programme, so its epistemic care
    matters most. TWO of the three states are UNKNOWN, because most of the time MIND simply has not been told.
    Absence of shot entries must NEVER become a finding."""

    SCREENPLAY = b"INT. STUDY - NIGHT\n\nALEX\nA.\n\nSAM\nB.\n\nEXT. DOCK - DAY\n\nSAM\nC.\n"
    LOCAL = {"Origin": "http://127.0.0.1:5055"}

    def _project(self, csv=None, mapping=None):
        import io
        r = self.import_project("cov", self.SCREENPLAY, "p.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        if csv is not None:
            data = {"shotlist": (io.BytesIO(csv), "d.csv")}
            data.update(mapping or {})
            self.c.post("/projects/%s/shotlist" % pid, data=data,
                        content_type="multipart/form-data", headers=self.LOCAL)
        return pid

    def _coverage(self, pid):
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        from mind_workstation import queries as q
        rec = ProjectRegistry().get(pid)
        return q.coverage_view(MindPlatform(rec["runtime_root"], rec["project_id"]))

    def test_no_shots_is_unknown_never_a_finding(self):
        from mind_workstation import queries as q
        cv = self._coverage(self._project())
        self.assertTrue(cv["scenes"])
        for row in cv["scenes"]:
            self.assertEqual(row["state"], q.COVERAGE_UNKNOWN_NO_SHOTS)
            self.assertEqual(row["possible_gaps"], [])
        self.assertEqual(cv["possible_gap_count"], 0)
        self.assertEqual(cv["truth"], "UNKNOWN", "with nothing entered, coverage truth must be UNKNOWN")

    def test_shots_without_subjects_leave_character_coverage_unknown(self):
        from mind_workstation import queries as q
        pid = self._project(b"Scene,Shot,Size\nS1,wide,WS\n",
                            {"col_scene": "Scene", "col_label": "Shot", "col_size": "Size"})
        cv = self._coverage(pid)
        s1 = [r for r in cv["scenes"] if r["scene_ref"] == "S1"][0]
        self.assertEqual(s1["state"], q.COVERAGE_UNKNOWN_NO_SUBJECTS)
        self.assertEqual(s1["possible_gaps"], [],
                         "a gap was claimed even though no shot records who is in it")
        self.assertIn("wide shot may cover everyone", s1["why"])

    def test_possible_gap_only_where_subjects_are_recorded(self):
        from mind_workstation import queries as q
        pid = self._project(b"Scene,Shot,Size,Who\nS1,wide,WS,ALEX\n",
                            {"col_scene": "Scene", "col_label": "Shot", "col_size": "Size", "col_subjects": "Who"})
        cv = self._coverage(pid)
        s1 = [r for r in cv["scenes"] if r["scene_ref"] == "S1"][0]
        s2 = [r for r in cv["scenes"] if r["scene_ref"] == "S2"][0]
        self.assertEqual(s1["state"], q.COVERAGE_OBSERVED)
        self.assertEqual(s1["possible_gaps"], ["SAM"])
        self.assertEqual(s2["state"], q.COVERAGE_UNKNOWN_NO_SHOTS, "an unentered scene must stay UNKNOWN")

    def test_a_character_named_in_a_shot_is_not_a_gap(self):
        pid = self._project(b"Scene,Shot,Size,Who\nS1,two shot,WS,ALEX;SAM\n",
                            {"col_scene": "Scene", "col_label": "Shot", "col_size": "Size", "col_subjects": "Who"})
        s1 = [r for r in self._coverage(pid)["scenes"] if r["scene_ref"] == "S1"][0]
        self.assertEqual(s1["possible_gaps"], [], "a character named in a recorded shot was called a gap")

    def test_the_desk_never_declares_a_scene_uncovered(self):
        pid = self._project(b"Scene,Shot,Size,Who\nS1,wide,WS,ALEX\n",
                            {"col_scene": "Scene", "col_label": "Shot", "col_size": "Size", "col_subjects": "Who"})
        body = self.c.get("/projects/%s/production" % pid).data.decode()
        self.assertIn("will not tell you a scene is uncovered", body)
        self.assertIn("possible gap", body)
        ok, flat = _uncovered_claims_are_all_negated(body)
        self.assertTrue(ok, "the coverage surface claimed a scene IS uncovered")
        for verdict in ("must shoot", "you need a", "missing shot", "coverage gap"):
            self.assertNotIn(verdict, flat, "the coverage surface stated a verdict: %r" % verdict)

    def test_coverage_note_states_its_own_limits(self):
        cv = self._coverage(self._project())
        self.assertIn("never a verdict", cv["note"])
        self.assertIn("UNKNOWN", cv["note"])


class SelfKnowledgeSurfaceTests(_Base):
    """MU-META-01. The Meta-Mind (meta1/2/3) — MIND's knowledge about its OWN records — was entirely
    unreachable from the product: 0 references in the workstation. It answers the directive's own question
    turned on the system: what do you know, how well, and what don't you know?"""

    def _project(self):
        r = self.c.post("/demo", follow_redirects=False)
        return r.headers["Location"].rsplit("/", 1)[-1]

    def _view(self, pid):
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        from mind_workstation import queries as q
        rec = ProjectRegistry().get(pid)
        return q.self_knowledge_view(MindPlatform(rec["runtime_root"], rec["project_id"]))

    def test_surface_reaches_the_previously_unreachable_meta_mind(self):
        pid = self._project()
        body = self.c.get("/projects/%s/self-knowledge" % pid).data.decode()
        self.assertIn("What MIND knows about itself", body)
        self.assertIn("Strongest honest claim", body)

    def test_truth_ceiling_families_come_from_records_not_the_source_registry(self):
        """A first version of this view built evidence families from the source REGISTRY, counting ONE
        screenplay as several independent families and INFLATING the ceiling from OBSERVATION to FACT.
        Inflating MIND's own ceiling is the exact failure this system exists to prevent, so the view must use
        the Meta-Mind's own definition: families come from record provenance."""
        import tempfile
        from mind_universe.platform import MindPlatform
        from mind_universe.epistemic import make_provenance
        from mind_workstation import queries as q
        P = MindPlatform(tempfile.mkdtemp(), "ceiling-honesty")
        P.ingest("Title: T\n\nINT. STUDY - NIGHT\n\nALEX\nThe boathouse.\n", name="t.fountain")
        P.register_source("n:", "NOTES", "1", "a", family_prefix=True)
        pv = make_provenance("n:notes", "NOTES", "ceiling-honesty", "1", "x", source_family="n:")
        alex = P.universe.resolve_name("ALEX")["candidates"][0]
        P.universe.assert_fact(alex, "MONEY", "BOATHOUSE", pv, valid_from=1.0)
        view = q.self_knowledge_view(P)
        self.assertEqual(view["diversity"]["independent"], 1)
        self.assertEqual(view["ceiling"]["families"], 1,
                         "the ceiling counted more families than the Meta-Mind recognises — it is inflated")
        self.assertEqual(view["ceiling"]["ceiling"], "OBSERVATION",
                         "a single-family project must not reach FACT")

    def test_single_source_corroboration_is_disclosed(self):
        import io
        r = self.import_project("single", b"INT. A - DAY\n\nALEX\nHi.\n", "s.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        body = self.c.get("/projects/%s/self-knowledge" % pid).data.decode()
        self.assertIn("single source", body)
        self.assertIn("will not treat it as though it were", body)

    def test_there_is_no_single_vanity_score(self):
        view = self._view(self._project())
        self.assertIsNone(view["scorecard"]["single_score"])
        body = self.c.get("/projects/%s/self-knowledge" % self._project()).data.decode()
        self.assertIn("no single score", body)
        self.assertIn("would hide which dimension is failing", body)

    def test_surface_says_it_is_about_mind_not_the_film(self):
        body = self.c.get("/projects/%s/self-knowledge" % self._project()).data.decode()
        self.assertIn("not</strong> the\nquality of your film", body.replace("\r", ""))

    def test_counts_are_counts_not_containers(self):
        """The view labels several fields as counts; an earlier version passed lists/dicts straight through."""
        view = self._view(self._project())
        for path in (("stale", "publishable"), ("diversity", "families"),
                     ("attention", "for_founder"), ("attention", "suppressed"),
                     ("debt", "epistemic_open"), ("debt", "creative_open")):
            val = view[path[0]][path[1]]
            self.assertIsInstance(val, int, "%s.%s is %r, not a count" % (path[0], path[1], type(val).__name__))


class ImportSizeHardeningTests(_Base):
    """MU-HARDEN-02. The 16MB byte cap was the WRONG guard for these imports: cost is driven by ROW/SCENE
    COUNT, not bytes, because each record gets a durable whole-store write (open finding
    MU-F-INGEST-QUADRATIC, ~3.8x per doubling). Measured before the fix: 1,600 shot rows took 35s, and a
    ~600KB 100,000-row CSV — far INSIDE the byte cap — hung the workstation indefinitely.

    The fix bounds the work at the product boundary and refuses loudly. It deliberately does NOT touch the
    persistence layer: that durability guarantee is verified load-bearing and changing it needs authorisation."""

    LOCAL = {"Origin": "http://127.0.0.1:5055"}

    def _project(self):
        r = self.import_project("g", b"INT. A - DAY\n\nALEX\nA.\n", "p.fountain")
        return r.headers["Location"].rsplit("/", 1)[-1]

    def test_oversized_shotlist_is_refused(self):
        """The bound is exercised with a LOWERED limit so the test fails FAST if the guard is removed. Using
        the real 100,000-row file would hang instead of failing, which is the defect itself and makes a poor
        test — a mutation probe confirmed it produces TIMEOUT rather than a clean kill."""
        import io
        from mind_workstation import app as app_module
        pid = self._project()
        original = app_module.MAX_SHOTLIST_ROWS
        app_module.MAX_SHOTLIST_ROWS = 5
        try:
            over = b"Scene,Shot\n" + b"".join(b"S1,shot %d\n" % i for i in range(20))
            r = self.c.post("/projects/%s/shotlist" % pid,
                            data={"shotlist": (io.BytesIO(over), "x.csv"),
                                  "col_scene": "Scene", "col_label": "Shot"},
                            content_type="multipart/form-data", headers=self.LOCAL)
        finally:
            app_module.MAX_SHOTLIST_ROWS = original
        self.assertEqual(r.status_code, 413, "an over-limit shot list was imported instead of refused")
        self.assertIn(b"ROW COUNT, not file size", r.data, "the refusal does not explain the real reason")

    def test_the_real_limit_is_high_enough_for_a_large_shot_list(self):
        from mind_workstation import app as app_module
        self.assertGreaterEqual(app_module.MAX_SHOTLIST_ROWS, 2000,
                                "the bound is tighter than a real feature's shot list")
        self.assertGreaterEqual(app_module.MAX_SCREENPLAY_SCENES, 500,
                                "the bound is tighter than a long screenplay")

    def test_oversized_screenplay_is_refused(self):
        import io
        from mind_workstation import app as app_module
        original = app_module.MAX_SCREENPLAY_SCENES
        app_module.MAX_SCREENPLAY_SCENES = 5
        try:
            over = b"".join(b"INT. LOC%d - DAY\n\nALEX\nx.\n\n" % i for i in range(20))
            r = self.c.post("/projects/new", data={"name": "h", "screenplay": (io.BytesIO(over), "h.fountain")},
                            content_type="multipart/form-data")
        finally:
            app_module.MAX_SCREENPLAY_SCENES = original
        self.assertEqual(r.status_code, 413)
        self.assertIn(b"SCENE COUNT, not file size", r.data)

    def test_oversized_draft_is_refused(self):
        import io
        pid = self._project()
        from mind_workstation import app as app_module
        original = app_module.MAX_SCREENPLAY_SCENES
        app_module.MAX_SCREENPLAY_SCENES = 5
        try:
            over = b"".join(b"INT. LOC%d - DAY\n\nALEX\nx.\n\n" % i for i in range(20))
            r = self.c.post("/projects/%s/draft" % pid,
                            data={"screenplay": (io.BytesIO(over), "p.fountain")},
                            content_type="multipart/form-data", headers=self.LOCAL)
        finally:
            app_module.MAX_SCREENPLAY_SCENES = original
        self.assertEqual(r.status_code, 413)

    def test_realistic_sizes_are_unaffected(self):
        import io
        pid = self._project()
        ok_csv = b"Scene,Shot\n" + b"".join(b"S1,shot %d\n" % i for i in range(150))
        r = self.c.post("/projects/%s/shotlist" % pid,
                        data={"shotlist": (io.BytesIO(ok_csv), "ok.csv"), "col_scene": "Scene", "col_label": "Shot"},
                        content_type="multipart/form-data", headers=self.LOCAL)
        self.assertEqual(r.status_code, 302, "a realistic 150-row shot list was refused")
        feature = b"".join(b"INT. LOC%d - DAY\n\nALEX\nx.\n\n" % i for i in range(120))
        r2 = self.c.post("/projects/new", data={"name": "ok", "screenplay": (io.BytesIO(feature), "ok.fountain")},
                         content_type="multipart/form-data")
        self.assertEqual(r2.status_code, 302, "a realistic 120-scene feature was refused")


class AskMindSurfaceTests(_Base):
    """MU-ASK-01. The natural-language layer had FOURTEEN intents and was CLI-only: zero references from the
    workstation, so a filmmaker working in the browser could not ask MIND anything. This surfaces it without
    weakening any rule — the same governed ask() the CLI uses, with no provider."""

    LOCAL = {"Origin": "http://127.0.0.1:5055"}

    def _project(self):
        r = self.c.post("/demo", follow_redirects=False)
        return r.headers["Location"].rsplit("/", 1)[-1]

    def test_a_question_is_answered_from_the_engine(self):
        pid = self._project()
        body = self.c.post("/projects/%s/ask" % pid, data={"question": "What does ALEX know?"},
                           headers=self.LOCAL).data.decode()
        self.assertIn("ALEX", body)
        self.assertIn("model involved in these facts: no", body)

    def test_why_shows_the_evidence_chain(self):
        pid = self._project()
        body = self.c.post("/projects/%s/ask" % pid, data={"question": "What does ALEX know?", "why": "1"},
                           headers=self.LOCAL).data.decode()
        self.assertIn("How MIND reached this", body)
        self.assertIn("MODEL_NOT_CONFIGURED", body)

    def test_unanswerable_question_declines_honestly(self):
        pid = self._project()
        body = self.c.post("/projects/%s/ask" % pid, data={"question": "what is the weather in Paris?"},
                           headers=self.LOCAL).data.decode()
        self.assertIn("MIND declined", body)
        self.assertIn("won&#39;t guess", body.replace("'", "&#39;"))
        self.assertIn("not a failure", body)

    def test_question_is_escaped_not_executed(self):
        pid = self._project()
        data = self.c.post("/projects/%s/ask" % pid, data={"question": "<script>alert(1)</script>"},
                           headers=self.LOCAL).data
        self.assertNotIn(b"<script>alert(1)</script>", data)

    def test_cross_site_ask_is_refused(self):
        pid = self._project()
        r = self.c.post("/projects/%s/ask" % pid, data={"question": "x"},
                        headers={"Origin": "https://evil.example"})
        self.assertEqual(r.status_code, 403)

    def test_overlong_question_is_refused(self):
        pid = self._project()
        r = self.c.post("/projects/%s/ask" % pid, data={"question": "x" * 5000}, headers=self.LOCAL)
        self.assertEqual(r.status_code, 400)

    def test_ask_is_linked_from_the_project_home(self):
        pid = self._project()
        self.assertIn(b"/ask", self.c.get("/projects/%s" % pid).data)

    def test_engine_still_does_not_depend_on_the_language_layer(self):
        """The workstation may depend on mind_language; the ENGINE must not. Separability is the point."""
        import subprocess, sys, os
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        r = subprocess.run([sys.executable, "-c",
                            "import mind_universe.platform, sys; "
                            "assert not any(m.startswith('mind_language') for m in sys.modules); print('clean')"],
                           capture_output=True, text=True, cwd=root)
        self.assertIn("clean", r.stdout, "the engine now imports the language layer — separability is broken")


class SurfaceDiscoverabilityTests(_Base):
    """A page nobody can reach is the same defect as a capability nobody can reach — and I shipped exactly
    that: /connections was built and linked from nowhere. These tests assert the major surfaces are reachable
    by NAVIGATION, not only by typing a URL."""

    def test_connections_is_linked_from_the_index(self):
        self.assertIn(b"/connections", self.c.get("/").data,
                      "the connections page exists but nothing links to it")

    def test_every_major_project_surface_is_linked_from_the_project_home(self):
        r = self.c.post("/demo", follow_redirects=False)
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        home = self.c.get("/projects/%s" % pid).data
        for path in (b"/screenplay", b"/characters", b"/story", b"/audience", b"/briefing",
                     b"/setup-payoff", b"/edit", b"/sound", b"/threads", b"/what-if",
                     b"/production", b"/self-knowledge", b"/ask", b"/drafts"):
            self.assertIn(path, home, "no link to %s from the project home" % path.decode())


class DialogueIntegritySurfaceTests(_Base):
    """MU-CLAIM-01. MIND could always tell a SINCERELY WRONG speaker from a POSSIBLE LIAR, but the capability
    was dormant: claims could only be set when a line was created, and ingestion cannot populate them
    (a screenplay parser reads words, not claims). So every ingested line had an empty claims list forever.
    This surface supplies the missing linkage — a filmmaker records what a line asserts, and MIND judges."""

    LOCAL = {"Origin": "http://127.0.0.1:5055"}

    def _story(self):
        import io
        from mind_universe.platform import MindPlatform
        from mind_universe.epistemic import make_provenance
        from mind_workstation.projects import ProjectRegistry
        script = ("Title: T\n\nINT. OFFICE - NIGHT\n\nMARA\nThe ledger goes in the safe.\n\n"
                  "EXT. QUAY - DAWN\n\nDECLAN\nShe keeps it in the boathouse.\n")
        r = self.import_project("story", script.encode(), "s.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        sc = sorted(P.report("scenes")["scenes"], key=lambda s: s["screen_order"])
        P.register_source("n:", "NOTES", "1", "a", family_prefix=True)
        pv = make_provenance("n:s", "NOTES", rec["project_id"], "1", "x", source_family="n:")
        for s in sc:
            P.anchor(s["scene_ref"], float(s["screen_order"]), "n:s")
        nm = {P.universe.entity(x)["display_name"]: x for s in sc for x in s["characters"]}
        P.universe.assert_fact(nm["MARA"], "LEDGER_LOCATION", "SAFE", pv, valid_from=1.0)
        P.knowledge.acquire(nm["MARA"], P.knowledge.proposition(nm["MARA"], "LEDGER_LOCATION", "SAFE"),
                            "KNOWS", "OBSERVATION", 1.0, "n:s#1", pv)
        P.knowledge.acquire(nm["DECLAN"], P.knowledge.proposition(nm["MARA"], "LEDGER_LOCATION", "BOATHOUSE"),
                            "BELIEVES", "OBSERVATION", 1.5, "n:s#2", pv)
        return pid, sc, nm

    def test_an_untagged_line_is_shown_as_unchecked_not_innocent(self):
        pid, sc, _ = self._story()
        body = self.c.get("/projects/%s/scenes/%s/dialogue" % (pid, sc[0]["scene_ref"])).data.decode()
        self.assertIn("untagged", body)
        self.assertIn("unchecked, not innocent", body)
        self.assertNotIn("consistent", body.lower().split("record what a line claims")[0].replace("untagged",""))

    def test_recording_a_claim_makes_the_dormant_verdict_appear(self):
        import re
        pid, sc, nm = self._story()
        ref = sc[1]["scene_ref"]
        body = self.c.get("/projects/%s/scenes/%s/dialogue" % (pid, ref)).data.decode()
        line_id = re.search(r'value="(lin_[a-f0-9]+)"', body).group(1)
        r = self.c.post("/projects/%s/scenes/%s/dialogue" % (pid, ref),
                        data={"line_id": line_id, "subject": nm["MARA"],
                              "predicate": "LEDGER_LOCATION", "value": "BOATHOUSE"}, headers=self.LOCAL)
        self.assertEqual(r.status_code, 302)
        after = self.c.get("/projects/%s/scenes/%s/dialogue" % (pid, ref)).data.decode()
        self.assertIn("sincere but false", after,
                      "Declan believes the claim, so MIND must read it as sincerely wrong — not a lie")

    def test_an_incomplete_claim_is_refused_never_guessed(self):
        pid, sc, _ = self._story()
        r = self.c.post("/projects/%s/scenes/%s/dialogue" % (pid, sc[0]["scene_ref"]),
                        data={"line_id": "lin_x", "subject": "", "predicate": "", "value": ""},
                        headers=self.LOCAL)
        self.assertEqual(r.status_code, 400)
        self.assertIn(b"will not guess what a line asserts", r.data)

    def test_cross_site_claim_recording_is_refused(self):
        pid, sc, nm = self._story()
        r = self.c.post("/projects/%s/scenes/%s/dialogue" % (pid, sc[0]["scene_ref"]),
                        data={"line_id": "lin_x", "subject": nm["MARA"], "predicate": "P", "value": "V"},
                        headers={"Origin": "https://evil.example"})
        self.assertEqual(r.status_code, 403)

    def test_dialogue_integrity_is_linked_from_the_scene_desk(self):
        pid, sc, _ = self._story()
        self.assertIn(b"/dialogue", self.c.get("/projects/%s/scenes/%s" % (pid, sc[0]["scene_ref"])).data)


class CharacterArcSurfaceTests(_Base):
    """MU-ARC-01. MIND's arc engine spans seven dimensions; only KNOWLEDGE is derivable from what the
    workstation collects. The surface must report that dimension AND say plainly it is one of seven — a
    knowledge arc is not a character arc, and implying otherwise would be the most flattering lie here."""

    def _story(self):
        import io
        from mind_universe.platform import MindPlatform
        from mind_universe.epistemic import make_provenance
        from mind_workstation.projects import ProjectRegistry
        script = ("Title: T\n\nINT. OFFICE - NIGHT\n\nMARA\nIn the safe.\n\n"
                  "EXT. QUAY - DAWN\n\nDECLAN\nThe boathouse.\n\n"
                  "INT. BOATHOUSE - NIGHT\n\nMARA\nIt was the safe.\n")
        r = self.import_project("arc", script.encode(), "a.fountain")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        sc = sorted(P.report("scenes")["scenes"], key=lambda s: s["screen_order"])
        P.register_source("n:", "NOTES", "1", "a", family_prefix=True)
        pv = make_provenance("n:s", "NOTES", rec["project_id"], "1", "x", source_family="n:")
        for s in sc:
            P.anchor(s["scene_ref"], float(s["screen_order"]), "n:s")
        nm = {P.universe.entity(x)["display_name"]: x for s in sc for x in s["characters"]}
        P.universe.assert_fact(nm["MARA"], "LEDGER_LOCATION", "SAFE", pv, valid_from=1.0)
        t = P.knowledge.proposition(nm["MARA"], "LEDGER_LOCATION", "SAFE")
        l = P.knowledge.proposition(nm["MARA"], "LEDGER_LOCATION", "BOATHOUSE")
        P.knowledge.acquire(nm["MARA"], t, "KNOWS", "OBSERVATION", 1.0, "n:s#1", pv)
        P.knowledge.acquire(nm["DECLAN"], l, "BELIEVES", "OBSERVATION", 1.5, "n:s#2", pv)
        P.knowledge.acquire(nm["DECLAN"], t, "KNOWS", "CONVERSATION", 3.0, "n:s#3", pv,
                            from_character=nm["MARA"])
        return pid, nm

    def test_the_knowledge_arc_is_derived_from_existing_data(self):
        from mind_workstation import queries as q
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        pid, nm = self._story()
        rec = ProjectRegistry().get(pid)
        view = q.character_arc_view(MindPlatform(rec["runtime_root"], rec["project_id"]), nm["DECLAN"])
        self.assertEqual(view["truth"], "OBSERVATION")
        transitions = {(c["from"], c["to"]) for c in view["changes"]}
        self.assertIn(("does not know", "false belief"), transitions,
                      "the step into a false belief was not shown")
        self.assertIn(("does not know", "knows"), transitions,
                      "learning the truth was not shown")

    def test_the_surface_states_it_is_one_dimension_of_seven(self):
        pid, nm = self._story()
        body = self.c.get("/projects/%s/characters/%s" % (pid, nm["DECLAN"])).data.decode()
        self.assertIn("1 of 7 dimensions", body)
        self.assertIn("rather than implying a complete arc", body)

    def test_only_the_characters_own_propositions_are_walked(self):
        """MIND does not decide what a character's arc is 'about': it walks the propositions that character
        actually has acquisitions for."""
        from mind_workstation import queries as q
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        pid, nm = self._story()
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        mara = q.character_arc_view(P, nm["MARA"])
        declan = q.character_arc_view(P, nm["DECLAN"])
        self.assertEqual(mara["propositions_tracked"], 1, "Mara has one acquisition; more were walked")
        self.assertEqual(declan["propositions_tracked"], 2, "Declan has two; a different count was walked")

    def test_a_character_with_no_knowledge_records_says_so(self):
        from mind_workstation import queries as q
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        pid, nm = self._story()
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        pv = None
        entity = P.universe.create_entity("CHARACTER", "SILENT",
                                          __import__("mind_universe.epistemic", fromlist=["x"]).make_provenance(
                                              "n:s", "NOTES", rec["project_id"], "1", "x", source_family="n:"))
        view = q.character_arc_view(P, entity["entity_id"])
        self.assertEqual(view["changes"], [])
        self.assertEqual(view["propositions_tracked"], 0)


class SecretsSurfaceTests(_Base):
    """MU-SECRET-01. The secrets subsystem was built, works, and was exercised ONLY by the demo fixture —
    `secret_status` and `reveal_report` had zero references anywhere. Every demo project has carried invisible
    secret data since the demo was written."""

    def _demo(self):
        r = self.c.post("/demo", follow_redirects=False)
        return r.headers["Location"].rsplit("/", 1)[-1]

    def test_the_demos_invisible_secret_is_now_visible(self):
        pid = self._demo()
        body = self.c.get("/projects/%s/secrets" % pid).data.decode()
        self.assertIn("Secrets", body)
        self.assertIn("in the dark", body)

    def test_who_knows_and_who_does_not_are_both_shown(self):
        from mind_workstation import queries as q
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        pid = self._demo()
        rec = ProjectRegistry().get(pid)
        view = q.secrets_view(MindPlatform(rec["runtime_root"], rec["project_id"]))
        self.assertTrue(view["secrets"], "the demo defines a secret; none was reported")
        s = view["secrets"][0]
        self.assertTrue(s["knowers"], "nobody is shown as knowing the secret")
        self.assertIn("audience", s)

    def test_silence_is_not_treated_as_knowledge(self):
        pid = self._demo()
        body = self.c.get("/projects/%s/secrets" % pid).data.decode()
        self.assertIn("silence is not knowledge", body)
        self.assertIn("does not infer", body)

    def test_secrets_is_linked_from_the_project_home(self):
        pid = self._demo()
        self.assertIn(b"/secrets", self.c.get("/projects/%s" % pid).data)


class SecretRevealLedgerConsistencyTests(_Base):
    """A CONFIRMED defect: MIND keeps two audience ledgers on purpose (knowledge = story time, film = screen
    order), but `KnowledgeEngine.reveal(to_audience=True)` could only write the story-time one — the knowledge
    engine holds no film reference by design. So `secret_status` reported the audience KNOWS while
    `reveal_report` reported DOES_NOT_KNOW about the SAME reveal: two surfaces contradicting each other.

    `MindPlatform.reveal_secret()` owns both engines and writes both."""

    def _story(self):
        import tempfile
        from mind_universe.platform import MindPlatform
        from mind_universe.epistemic import make_provenance
        P = MindPlatform(tempfile.mkdtemp(), "reveal-%d" % id(self))
        P.ingest("Title: T\n\nINT. A - DAY\n\nMARA\nOne.\n\nINT. B - DAY\n\nDECLAN\nTwo.\n", name="t.fountain")
        P.register_source("n:", "NOTES", "1", "a", family_prefix=True)
        pv = make_provenance("n:s", "NOTES", "reveal", "1", "x", source_family="n:")
        sc = sorted(P.report("scenes")["scenes"], key=lambda s: s["screen_order"])
        for s in sc:
            P.anchor(s["scene_ref"], float(s["screen_order"]), "n:s")
        nm = {P.universe.entity(x)["display_name"]: x for s in sc for x in s["characters"]}
        P.universe.assert_fact(nm["MARA"], "P", "V", pv, valid_from=1.0)
        prop = P.knowledge.proposition(nm["MARA"], "P", "V")
        P.knowledge.acquire(nm["MARA"], prop, "KNOWS", "OBSERVATION", 1.0, "n:s#1", pv)
        sec = P.knowledge.define_secret(prop, [nm["MARA"]], 1.0, pv, "the thing")
        return P, sc, nm, prop, sec["secret_id"]

    def test_platform_reveal_keeps_both_audience_ledgers_consistent(self):
        P, sc, nm, prop, sid = self._story()
        out = P.reveal_secret(sid, nm["DECLAN"], 2.0, "CONVERSATION", nm["MARA"], "n:s",
                              scene_ref=sc[1]["scene_ref"], to_audience=True)
        self.assertTrue(out["audience_screen_order_recorded"])
        self.assertEqual(P.knowledge.audience_knows(prop, 3.0)["state"], "KNOWS")
        self.assertEqual(P.knowledge.secret_status(sid, 3.0, [nm["MARA"], nm["DECLAN"]])["audience"], "KNOWS")
        report = P.film.reveal_report(sid, sc[1]["scene_ref"])
        self.assertEqual(report["audience_after"], "KNOWS",
                         "reveal_report still contradicts secret_status about the same reveal")

    def test_without_a_scene_ref_mind_says_the_screen_position_is_missing(self):
        """Honest degradation: no scene_ref means no screen position, and MIND says so rather than silently
        recording half the truth."""
        P, sc, nm, prop, sid = self._story()
        out = P.reveal_secret(sid, nm["DECLAN"], 2.0, "CONVERSATION", nm["MARA"], "n:s", to_audience=True)
        self.assertFalse(out["audience_screen_order_recorded"])
        self.assertIn("story time only", out["note"])


class OperatorInputPathTests(_Base):
    """MU-FINAL-01 §007. Four desks displayed state nobody could enter: production frictions, formal
    requirements, sound clearance and six of the seven arc dimensions. Each had a READ surface and ZERO
    product input calls, so they could only ever show what a developer inserted via Python.

    The governing rule for the new input paths: what a PERSON asserts must stay distinguishable from what the
    SCREENPLAY says. Operator input is attributed to an `operator:` source family, never to the screenplay."""

    LOCAL = {"Origin": "http://127.0.0.1:5055"}

    def _project(self):
        r = self.import_project("ops", b"INT. STUDY - NIGHT\n\nMARA\nA.\n\nEXT. DOCK - DAY\n\nDECLAN\nB.\n", "p.fountain")
        return r.headers["Location"].rsplit("/", 1)[-1]

    def _subject(self, pid):
        import re
        body = self.c.get("/projects/%s/production" % pid).data.decode()
        return re.search(r'name="subject" required>\s*<option value="([^"]+)"', body).group(1)

    def test_operator_input_is_attributed_to_an_operator_source_not_the_screenplay(self):
        """The epistemic point of the whole feature: a later reader must be able to tell a person's assertion
        from the screenplay's evidence."""
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        pid = self._project()
        self.c.post("/projects/%s/production/friction" % pid,
                    data={"intent": "shoot at dock", "domain": "SCHEDULE", "collision": "tide"},
                    headers=self.LOCAL)
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        fr = list(P.production._load("frictions").values())[0]
        fam = (fr["provenance"].get("source_family") or fr["provenance"].get("source_id") or "")
        self.assertTrue(fam.startswith("operator:"),
                        "operator input was attributed to %r, not an operator source" % fam)

    def test_a_friction_can_be_recorded_and_stays_an_observation(self):
        pid = self._project()
        r = self.c.post("/projects/%s/production/friction" % pid,
                        data={"intent": "shoot at the dock", "domain": "SCHEDULE",
                              "collision": "tide window is 40 minutes", "scene_ref": "S2"}, headers=self.LOCAL)
        self.assertEqual(r.status_code, 302)
        body = self.c.get("/projects/%s/production" % pid).data.decode()
        self.assertIn("tide window is 40 minutes", body)
        self.assertIn("not scheduling conclusions", body)

    def test_a_non_formal_domain_is_refused_as_a_requirement(self):
        """Frictions and formal requirements are kept apart on purpose: only formal domains can be reasoned
        over, which is what lets impossible() PROVE a contradiction instead of guessing."""
        pid = self._project()
        r = self.c.post("/projects/%s/production/requirement" % pid,
                        data={"label": "x", "domain": "SCHEDULE", "subject": self._subject(pid),
                              "predicate": "P", "value": "V"}, headers=self.LOCAL)
        self.assertEqual(r.status_code, 400)
        self.assertIn(b"belong in frictions", r.data)

    def test_contradictory_requirements_entered_by_hand_are_proven_impossible(self):
        pid = self._project()
        subj = self._subject(pid)
        for val in ("DOCK", "STORAGE"):
            self.c.post("/projects/%s/production/requirement" % pid,
                        data={"label": "boat at %s" % val, "domain": "LOCATION", "subject": subj,
                              "predicate": "LOCATION", "value": val, "hard": "1"}, headers=self.LOCAL)
        body = self.c.get("/projects/%s/production" % pid).data.decode()
        self.assertIn("cannot have", body)
        self.assertIn("which requirement to drop", body)

    def test_clearance_vocabulary_is_enforced(self):
        pid = self._project()
        r = self.c.post("/projects/%s/sound/clearance" % pid,
                        data={"cue_id": "x", "clearance": "PROBABLY"}, headers=self.LOCAL)
        self.assertEqual(r.status_code, 400)
        self.assertIn(b"never infers it", r.data)

    def test_knowledge_cannot_be_typed_as_an_observation(self):
        """§010/§011: KNOWLEDGE is DERIVED from recorded acquisitions. Accepting a typed knowledge state would
        let a person's assertion overwrite evidence."""
        import re
        pid = self._project()
        cid = re.search(rb'/characters/(ent_[a-f0-9]+)', self.c.get("/projects/%s/characters" % pid).data).group(1).decode()
        r = self.c.post("/projects/%s/characters/%s/observe" % (pid, cid),
                        data={"scene_ref": "S1", "dimension": "KNOWLEDGE", "value": "knows"}, headers=self.LOCAL)
        self.assertEqual(r.status_code, 400)
        self.assertIn(b"overwrite evidence", r.data)

    def test_observations_populate_a_second_arc_dimension(self):
        import re
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        pid = self._project()
        cid = re.search(rb'/characters/(ent_[a-f0-9]+)', self.c.get("/projects/%s/characters" % pid).data).group(1).decode()
        for ref, val in (("S1", "trusts Declan"), ("S2", "doubts Declan")):
            self.c.post("/projects/%s/characters/%s/observe" % (pid, cid),
                        data={"scene_ref": ref, "dimension": "BELIEF", "value": val}, headers=self.LOCAL)
        rec = ProjectRegistry().get(pid)
        arc = MindPlatform(rec["runtime_root"], rec["project_id"]).character.arc(cid, dimensions=("BELIEF",))
        self.assertEqual(arc["dimensions"]["BELIEF"]["truth"], "OBSERVATION")
        self.assertEqual([(c["from"], c["to"]) for c in arc["dimensions"]["BELIEF"]["changes"]],
                         [("trusts Declan", "doubts Declan")])

    def test_every_new_input_path_refuses_cross_site(self):
        import re
        pid = self._project()
        cid = re.search(rb'/characters/(ent_[a-f0-9]+)', self.c.get("/projects/%s/characters" % pid).data).group(1).decode()
        evil = {"Origin": "https://evil.example"}
        for path, data in (("/production/friction", {"intent": "x", "domain": "SCHEDULE", "collision": "y"}),
                           ("/production/requirement", {"label": "x", "domain": "LOCATION", "subject": "e",
                                                        "predicate": "P", "value": "V"}),
                           ("/sound/clearance", {"cue_id": "x", "clearance": "CLEARED"}),
                           ("/characters/%s/observe" % cid, {"scene_ref": "S1", "dimension": "BELIEF", "value": "v"})):
            r = self.c.post("/projects/%s%s" % (pid, path), data=data, headers=evil)
            self.assertEqual(r.status_code, 403, "%s accepted a cross-site write" % path)

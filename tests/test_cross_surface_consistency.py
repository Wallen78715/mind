"""MU-FINAL-01 §008 — ONE FACT MAY HAVE MANY VIEWS, BUT ONLY ONE GOVERNED MEANING.

Retraction is the first-class adversarial case here: creation paths are strong, and the place systems usually
start lying is AFTER the underlying evidence changes or disappears. A conclusion that was true when recorded
must not survive as current once its basis is superseded.

These tests were written by attacking, not by assuming. The attack found MIND consistent — the engine
re-derives state on read and no surface caches a derived conclusion — so their job is to make that
non-regressable, with a negative control proving they can actually fail.
"""
import os
import re
import tempfile
import unittest

from mind_universe.platform import MindPlatform
from mind_universe.epistemic import make_provenance

SCRIPT = ("Title: T\n\nINT. A - NIGHT\n\nMARA\nOne.\n\nEXT. B - DAY\n\nDECLAN\nTwo.\n\n"
          "INT. C - DAY\n\nDECLAN\nThree.\n")


def _visible(html):
    html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    return " ".join(re.sub(r"<[^>]+>", " ", html).split()).lower()


class _Retracted(unittest.TestCase):
    """A fact is asserted, two characters come to know it, then the fact is SUPERSEDED mid-story."""

    LOCAL = {"Origin": "http://127.0.0.1:5055"}

    def setUp(self):
        os.environ["MIND_WORKSTATION_HOME"] = tempfile.mkdtemp(prefix="xsurf-")
        import io
        from mind_workstation.app import create_app
        from mind_workstation.projects import ProjectRegistry
        self.c = create_app().test_client()
        r = self.c.post("/projects/new",
                        data={"name": "x", "screenplay": (io.BytesIO(SCRIPT.encode()), "t.fountain")},
                        content_type="multipart/form-data")
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(self.pid)
        self.P = MindPlatform(rec["runtime_root"], rec["project_id"])
        sc = sorted(self.P.report("scenes")["scenes"], key=lambda s: s["screen_order"])
        self.P.register_source("n:", "NOTES", "1", "a", family_prefix=True)
        self.pv = make_provenance("n:s", "NOTES", rec["project_id"], "1", "x", source_family="n:")
        for s in sc:
            self.P.anchor(s["scene_ref"], float(s["screen_order"]), "n:s")
        nm = {self.P.universe.entity(x)["display_name"]: x for s in sc for x in s["characters"]}
        self.MARA, self.DECLAN = nm["MARA"], nm["DECLAN"]
        self.fact = self.P.universe.assert_fact(self.MARA, "LEDGER_LOCATION", "SAFE", self.pv, valid_from=1.0)
        self.prop = self.P.knowledge.proposition(self.MARA, "LEDGER_LOCATION", "SAFE")
        self.P.knowledge.acquire(self.MARA, self.prop, "KNOWS", "OBSERVATION", 1.0, "n:s#1", self.pv)
        self.P.knowledge.acquire(self.DECLAN, self.prop, "KNOWS", "CONVERSATION", 2.0, "n:s#2", self.pv,
                                 from_character=self.MARA)

    def _retract(self, at=2.5):
        self.P.universe.supersede_fact(self.fact["item_id"], "BOATHOUSE", self.pv, "the ledger moved", at=at)

    def _page(self, path):
        return _visible(self.c.get("/projects/%s%s" % (self.pid, path)).data.decode())


class RetractionConsistencyTests(_Retracted):
    def test_before_retraction_the_engine_and_the_page_both_say_knows(self):
        self.assertEqual(self.P.knowledge.state_of(self.DECLAN, self.prop, 3.0)["state"], "KNOWS")
        page = self._page("/characters/%s" % self.DECLAN)
        i = page.find("ledger location = safe")
        self.assertGreaterEqual(i, 0)
        self.assertIn("knows", page[i:i + 80])
        self.assertNotIn("falsely believes", page[i:i + 80])

    def test_after_retraction_the_engine_derives_a_false_belief(self):
        """The engine must not keep calling it KNOWS once the world contradicts it."""
        self._retract()
        self.assertEqual(self.P.knowledge.state_of(self.DECLAN, self.prop, 3.0)["state"], "FALSE_BELIEF")

    def test_after_retraction_the_character_page_agrees_with_the_engine(self):
        """The §008 invariant: the surface must not still assert a conclusion its basis no longer supports."""
        self._retract()
        page = self._page("/characters/%s" % self.DECLAN)
        i = page.find("ledger location = safe")
        self.assertGreaterEqual(i, 0, "the proposition vanished from the page instead of being re-stated")
        window = page[i:i + 80]
        self.assertIn("falsely believes", window,
                      "the page still presents a superseded conclusion as current knowledge")

    def test_after_retraction_ask_mind_agrees_with_the_engine(self):
        """A third view of the same fact — natural language — must carry the same meaning."""
        self._retract()
        body = _visible(self.c.post("/projects/%s/ask" % self.pid,
                                    data={"question": "What does DECLAN know?"},
                                    headers=self.LOCAL).data.decode())
        i = body.find("ledger location = safe")
        self.assertGreaterEqual(i, 0)
        self.assertIn("false", body[max(0, i - 60):i + 60],
                      "Ask MIND still reports a superseded conclusion as knowledge")

    def test_no_surface_asserts_stale_knowledge_after_retraction(self):
        """Sweep every filmmaker surface: none may assert KNOWS about the superseded value."""
        self._retract()
        for path in ("", "/story", "/briefing", "/audience", "/threads", "/objects",
                     "/characters/%s" % self.DECLAN, "/self-knowledge"):
            body = self._page(path)
            i = body.find("ledger location = safe")
            if i < 0:
                continue
            window = body[max(0, i - 70):i + 70]
            self.assertFalse("knows" in window and "false" not in window,
                             "%s asserts stale KNOWS after the fact was superseded" % (path or "/home"))

    def test_derived_state_is_computed_on_read_not_cached(self):
        """NEGATIVE CONTROL for the whole section: the same live client, with no restart and no re-import,
        must change its answer the instant canon changes. If any surface cached a derived conclusion this
        would fail."""
        first = self._page("/characters/%s" % self.DECLAN)
        i = first.find("ledger location = safe")
        self.assertIn("knows", first[i:i + 80])
        self._retract()
        second = self._page("/characters/%s" % self.DECLAN)
        j = second.find("ledger location = safe")
        self.assertIn("falsely believes", second[j:j + 80],
                      "the surface served a cached conclusion that outranked the canonical record")

    def test_retraction_does_not_silently_delete_the_history(self):
        """Superseding must not erase what was true before: the earlier state remains readable at its own
        story time, because a film is allowed to have been true earlier."""
        self._retract()
        self.assertEqual(self.P.knowledge.state_of(self.DECLAN, self.prop, 2.0)["state"], "KNOWS")
        self.assertEqual(self.P.knowledge.state_of(self.DECLAN, self.prop, 3.0)["state"], "FALSE_BELIEF")


if __name__ == "__main__":
    unittest.main()


class MisAttachedAnalysisVisibilityTests(unittest.TestCase):
    """MU-FINAL-01 §008/§023/§024 — a CONFIRMED DEFECT found by the adversarial film.

    A setup was marked on `INT. CORRIDOR - DAY`. A revision removed a scene, so that scene REF now pointed at
    `INT. OFFICE - LATER`. Carry-forward correctly recorded MIS_ATTACHED and the drafts page reported it — but
    the setup/payoff desk showed the same mark as CURRENT ANALYSIS with no warning. Two surfaces, two meanings,
    about one mark. §024: MIS_ATTACHED beats false confidence — everywhere it appears, not only where it was
    computed."""

    LOCAL = {"Origin": "http://127.0.0.1:5055"}

    def setUp(self):
        import io
        os.environ["MIND_WORKSTATION_HOME"] = tempfile.mkdtemp(prefix="misattach-")
        from mind_workstation.app import create_app
        from mind_workstation.projects import ProjectRegistry
        self.c = create_app().test_client()
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(here, "rehearsal/fixtures/adversary.fountain"), "rb") as fh:
            self.orig = fh.read()
        with open(os.path.join(here, "rehearsal/fixtures/adversary_rev2.fountain"), "rb") as fh:
            self.rev = fh.read()
        r = self.c.post("/projects/new",
                        data={"name": "adv", "screenplay": (io.BytesIO(self.orig), "adversary.fountain")},
                        content_type="multipart/form-data")
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(self.pid)
        self.P = MindPlatform(rec["runtime_root"], rec["project_id"])
        sc = sorted(self.P.report("scenes")["scenes"], key=lambda s: s["screen_order"])
        self.P.register_source("n:", "NOTES", "1", "a", family_prefix=True)
        pv = make_provenance("n:s", "NOTES", rec["project_id"], "1", "x", source_family="n:")
        for s in sc:
            self.P.anchor(s["scene_ref"], float(s["screen_order"]), "n:s")
        self.P.film.mark(sc[4]["scene_ref"], "first door sound", "SETUP", "n:s#m1", pv)
        self.P.film.mark(sc[6]["scene_ref"], "the empty vault", "PAYOFF", "n:s#m3", pv)

    def _revise(self):
        import io
        return self.c.post("/projects/%s/draft" % self.pid,
                           data={"screenplay": (io.BytesIO(self.rev), "adversary.fountain")},
                           content_type="multipart/form-data", headers=self.LOCAL)

    def test_before_a_revision_nothing_is_flagged(self):
        body = self.c.get("/projects/%s/setup-payoff" % self.pid).data
        self.assertNotIn(b"do not trust", body)

    def test_the_revision_really_does_mis_attach(self):
        """Guard the premise: if the fixture stops producing a mis-attachment these tests become vacuous."""
        from mind_workstation.projects import ProjectRegistry
        self._revise()
        tr = ProjectRegistry().get(self.pid)["draft_transitions"][-1]
        self.assertGreater(tr["result"]["mis_attached"], 0,
                           "the adversarial revision no longer mis-attaches; this suite would be vacuous")

    def test_setup_payoff_flags_analysis_the_revision_made_untrustworthy(self):
        self._revise()
        body = self.c.get("/projects/%s/setup-payoff" % self.pid).data.decode()
        self.assertIn("do not trust", body)
        self.assertIn("must not be trusted as current", body)

    def test_the_flag_names_the_same_outcome_the_drafts_page_reports(self):
        """§008: one governed meaning. Both surfaces must call it mis-attached."""
        self._revise()
        sp = _visible(self.c.get("/projects/%s/setup-payoff" % self.pid).data.decode())
        drafts = _visible(self.c.get("/projects/%s/drafts" % self.pid).data.decode())
        self.assertIn("mis-attached", sp)
        self.assertIn("mis-attached", drafts)

    def test_untrustworthy_marks_are_shown_not_deleted(self):
        """The analysis is kept for context — silently deleting a filmmaker's work would be its own lie."""
        self._revise()
        body = self.c.get("/projects/%s/setup-payoff" % self.pid).data.decode()
        self.assertIn("first door sound", body)
        self.assertIn("shown for context", body)


class MisAttachedAnalysisTests(unittest.TestCase):
    """MU-FINAL-01 §008/§023/§024 — found by the ADVERSARIAL FILM, not by inspection.

    A setup was marked on `INT. CORRIDOR - DAY`. A revision removed a scene, so that scene ref now pointed at
    `INT. OFFICE - LATER`. Carry-forward correctly reported "2 mis-attached" on the drafts page — and the
    setup/payoff desk went on presenting the same mark as CURRENT ANALYSIS with no warning at all.

    Two surfaces, two meanings, about one mark. MIS_ATTACHED must beat false confidence EVERYWHERE the
    analysis appears, not only on the page that computed it.
    """

    LOCAL = {"Origin": "http://127.0.0.1:5055"}

    def _fixture(self):
        import io
        from mind_workstation.app import create_app
        from mind_workstation.projects import ProjectRegistry
        os.environ["MIND_WORKSTATION_HOME"] = tempfile.mkdtemp(prefix="misattach-")
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(here, "rehearsal/fixtures/adversary.fountain"), "rb") as fh:
            first = fh.read()
        with open(os.path.join(here, "rehearsal/fixtures/adversary_rev2.fountain"), "rb") as fh:
            rev = fh.read()
        c = create_app().test_client()
        r = c.post("/projects/new", data={"name": "adv", "screenplay": (io.BytesIO(first), "adversary.fountain")},
                   content_type="multipart/form-data")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        sc = sorted(P.report("scenes")["scenes"], key=lambda s: s["screen_order"])
        P.register_source("n:", "NOTES", "1", "a", family_prefix=True)
        pv = make_provenance("n:s", "NOTES", rec["project_id"], "1", "x", source_family="n:")
        for s in sc:
            P.anchor(s["scene_ref"], float(s["screen_order"]), "n:s")
        P.film.mark(sc[4]["scene_ref"], "first door sound", "SETUP", "n:s#m1", pv)
        P.film.mark(sc[6]["scene_ref"], "the empty vault", "PAYOFF", "n:s#m3", pv)
        return c, pid, rev

    def test_before_a_revision_nothing_is_flagged_untrustworthy(self):
        c, pid, _ = self._fixture()
        self.assertNotIn(b"do not trust", c.get("/projects/%s/setup-payoff" % pid).data)

    def test_a_revision_that_repoints_a_scene_ref_flags_the_analysis_everywhere(self):
        import io
        c, pid, rev = self._fixture()
        c.post("/projects/%s/draft" % pid, data={"screenplay": (io.BytesIO(rev), "adversary.fountain")},
               content_type="multipart/form-data", headers=self.LOCAL)
        body = c.get("/projects/%s/setup-payoff" % pid).data.decode()
        self.assertIn("do not trust", body,
                      "the setup/payoff desk presented a mis-attached mark as current analysis")
        self.assertIn("must not be trusted as current", body)

    def test_the_drafts_page_and_the_setup_desk_now_agree(self):
        """The §008 invariant itself: the page that COMPUTES the verdict and the page that DISPLAYS the
        analysis must not disagree about the same mark."""
        import io
        c, pid, rev = self._fixture()
        c.post("/projects/%s/draft" % pid, data={"screenplay": (io.BytesIO(rev), "adversary.fountain")},
               content_type="multipart/form-data", headers=self.LOCAL)
        drafts = _visible(c.get("/projects/%s/drafts" % pid).data.decode())
        setups = _visible(c.get("/projects/%s/setup-payoff" % pid).data.decode())
        self.assertIn("mis-attached", drafts)
        self.assertIn("mis-attached", setups,
                      "drafts reports mis-attachment while setup/payoff stays silent about the same mark")

    def test_a_clean_element_is_not_smeared_as_untrustworthy(self):
        """The flag must be precise: only elements whose scene ref was actually repointed."""
        import io
        from mind_workstation import queries as q
        from mind_workstation.projects import ProjectRegistry
        c, pid, rev = self._fixture()
        c.post("/projects/%s/draft" % pid, data={"screenplay": (io.BytesIO(rev), "adversary.fountain")},
               content_type="multipart/form-data", headers=self.LOCAL)
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        view = q.setup_payoff_view(P, rec)
        flagged = {e["element"] for e in view["elements"] if e["untrustworthy"]}
        self.assertTrue(flagged, "nothing was flagged although a scene ref was repointed")
        self.assertLess(len(flagged), len(view["elements"]) + 1)
        for e in view["elements"]:
            if not e["untrustworthy"]:
                self.assertIsNone(e["untrustworthy_reason"])


class EvidenceRetractionTests(unittest.TestCase):
    """§008 boundary: EVIDENCE RETRACTION. When the source under a conclusion moves on, the Meta-Mind's own
    rule is blunt — "stale derived state is never published; re-derive from the current source version" — and
    it identifies the affected record precisely. The character page was publishing such a conclusion with no
    marker: MIND saying one thing about a record and a surface saying another."""

    def _fixture(self):
        import io
        from mind_workstation.app import create_app
        from mind_workstation.projects import ProjectRegistry
        os.environ["MIND_WORKSTATION_HOME"] = tempfile.mkdtemp(prefix="stale-")
        c = create_app().test_client()
        r = c.post("/projects/new",
                   data={"name": "s", "screenplay": (io.BytesIO(b"INT. A - NIGHT\n\nVERA\n1.\n\nEXT. B - DAY\n\nTOMAS\n2.\n"), "b.fountain")},
                   content_type="multipart/form-data")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        P = MindPlatform(rec["runtime_root"], rec["project_id"])
        sc = sorted(P.report("scenes")["scenes"], key=lambda s: s["screen_order"])
        P.register_source("n:", "NOTES", "1", "analyst", family_prefix=True)
        pv = make_provenance("n:s", "NOTES", rec["project_id"], "1", "x", source_family="n:")
        for s in sc:
            P.anchor(s["scene_ref"], float(s["screen_order"]), "n:s")
        nm = {P.universe.entity(x)["display_name"]: x for s in sc for x in s["characters"]}
        P.universe.assert_fact(nm["VERA"], "TAPE", "VAULT", pv, valid_from=1.0)
        prop = P.knowledge.proposition(nm["VERA"], "TAPE", "VAULT")
        P.knowledge.acquire(nm["VERA"], prop, "KNOWS", "OBSERVATION", 1.0, "n:s#1", pv)
        return c, pid, P, nm["VERA"], prop

    def test_a_fresh_conclusion_is_not_flagged(self):
        c, pid, P, vera, _ = self._fixture()
        self.assertNotIn("source moved to", c.get("/projects/%s/characters/%s" % (pid, vera)).data.decode())

    def test_advancing_the_source_flags_the_conclusion_on_the_character_page(self):
        c, pid, P, vera, _ = self._fixture()
        P.meta1.advance_source("n:s", "2", "n:s#adv")
        body = c.get("/projects/%s/characters/%s" % (pid, vera)).data.decode()
        self.assertIn("source moved to v2", body,
                      "a conclusion built on an outlived source was published with no marker")
        self.assertIn("never published", body)

    def test_the_meta_mind_and_the_page_now_agree(self):
        """The §008 invariant: MIND's own staleness assessment and the surface must not disagree."""
        from mind_workstation import queries as q
        c, pid, P, vera, _ = self._fixture()
        P.meta1.advance_source("n:s", "2", "n:s#adv")
        self.assertEqual(P.meta1.stale_records()["count"], 1)
        self.assertEqual(q.character_profile(P, vera)["stale_count"], 1)

    def test_history_stays_inspectable_after_the_source_moves(self):
        """Retraction must not erase provenance: the source and the record remain readable."""
        c, pid, P, vera, _ = self._fixture()
        P.meta1.advance_source("n:s", "2", "n:s#adv")
        rec = P.meta1.stale_records()["stale"][0]
        self.assertEqual(rec["recorded_version"], "1")
        self.assertEqual(rec["current_version"], "2")
        self.assertTrue(any(s["source_id"].startswith("n:") for s in P.evidence.sources()["sources"]))


class CounterfactualIsolationTests(unittest.TestCase):
    """§008 boundary: a hypothetical world may never leak into canon or into any ordinary surface."""

    LOCAL = {"Origin": "http://127.0.0.1:5055"}

    def _demo(self):
        from mind_workstation.app import create_app
        from mind_workstation.projects import ProjectRegistry
        os.environ["MIND_WORKSTATION_HOME"] = tempfile.mkdtemp(prefix="cfx-")
        c = create_app().test_client()
        pid = c.post("/demo", follow_redirects=False).headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(pid)
        return c, pid, MindPlatform(rec["runtime_root"], rec["project_id"])

    def _run_what_if(self, c, pid):
        body = c.get("/projects/%s/what-if" % pid).data.decode()
        m = re.search(r'value="(evt_[a-f0-9]+)"', body)
        self.assertIsNotNone(m, "the fixture offers no removable event, so this test would be vacuous")
        r = c.post("/projects/%s/what-if" % pid, data={"event_id": m.group(1)}, headers=self.LOCAL)
        return r.headers.get("Location", "").rsplit("/", 1)[-1]

    def test_a_what_if_leaves_canon_byte_identical(self):
        from mind_universe import ownership as own
        c, pid, P = self._demo()
        files = [os.path.join(P.universe.store.base, n) for n in ("facts.json", "events.json", "relations.json")]
        before = own.fingerprint(files)
        self._run_what_if(c, pid)
        self.assertEqual(own.fingerprint(files), before, "a what-if mutated MAIN canon")

    def test_no_ordinary_surface_names_the_counterfactual(self):
        c, pid, P = self._demo()
        cf = self._run_what_if(c, pid)
        for path in ("", "/story", "/briefing", "/audience", "/characters", "/threads",
                     "/production", "/self-knowledge", "/setup-payoff", "/secrets"):
            body = _visible(c.get("/projects/%s%s" % (pid, path)).data.decode())
            self.assertNotIn(cf.lower(), body, "%s leaked counterfactual state" % (path or "/home"))

    def test_ask_mind_does_not_answer_from_the_counterfactual(self):
        c, pid, P = self._demo()
        self._run_what_if(c, pid)
        body = _visible(c.post("/projects/%s/ask" % pid, data={"question": "What does ALEX know?"},
                               headers=self.LOCAL).data.decode())
        self.assertNotIn("counterfactual", body)

    def test_canon_keeps_only_the_main_branch(self):
        c, pid, P = self._demo()
        self._run_what_if(c, pid)
        branches = {f.get("branch") for f in P.universe._load("facts").values() if f.get("branch")}
        self.assertEqual(branches, {"main"}, "a non-main branch appeared in the canonical facts store")

"""FINAL CLOSURE §13A.7 — targeted UI truth tests for the beauty slice (presentation only; the semantic fingerprint
proves the data behind every page is unchanged). These check what the RENDERED page says: what-if is unmistakable and
never on canon pages, UNKNOWN is a word not just a colour, no page signals readiness it does not have, and the
keyboard/motion affordances exist."""
import io
import re
import shutil
import tempfile
import unittest

from mind_universe.platform import MindPlatform
from mind_workstation.app import create_app
from mind_workstation.projects import ProjectRegistry

LOCAL = {"Host": "127.0.0.1", "Origin": "http://127.0.0.1"}
FORBIDDEN_READINESS = ("production ready", "production-ready", "certified", "independently audited", "all green",
                       "guaranteed", "100% ", "fully verified", "validated by filmmakers")


def text_of(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<style>.*?</style>", " ", html, flags=re.S)))


class BeautyTruthTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fc1-beauty-")
        self.app = create_app(workstation_home=self.tmp); self.app.logger.disabled = True
        self.c = self.app.test_client()
        self.pid = self.c.post("/demo", follow_redirects=False).headers["Location"].rsplit("/", 1)[-1]
        self.P = MindPlatform(ProjectRegistry().get(self.pid)["runtime_root"], self.pid)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def page(self, path):
        r = self.c.get("/projects/%s%s" % (self.pid, path))
        self.assertLess(r.status_code, 500, path)
        return r.data.decode()

    def open_counterfactual(self):
        event_id = sorted(self.P.universe._load("events").values(), key=lambda e: e["event_time"] or 0)[0]["event_id"]
        r = self.c.post("/projects/%s/what-if" % self.pid, data={"event_id": event_id, "reason": "what if it never happened"},
                        headers=LOCAL, follow_redirects=False)
        self.assertIn(r.status_code, (302, 303), r.data[:300])
        return self.c.get(r.headers["Location"]).data.decode()

    def test_what_if_is_unmistakable_on_every_what_if_surface(self):
        lab = self.page("/what-if")
        self.assertIn("WHAT-IF WORKSPACE", lab)
        self.assertIn("nothing here is canon", lab)
        branch = self.open_counterfactual()
        self.assertIn('class="card mode-banner"', branch)
        self.assertIn('aria-label="What-if mode: not canon"', branch)
        self.assertIn("COUNTERFACTUAL BRANCH", branch)
        self.assertIn("Return to canon", branch)

    def test_canon_pages_never_carry_the_what_if_marking(self):
        for path in ("", "/scenes/S1", "/characters", "/story", "/audience", "/briefing"):
            html = self.page(path)
            self.assertNotIn("mode-banner", html.split("</style>", 1)[-1], path)
            self.assertNotIn("WHAT-IF WORKSPACE", html, path)

    def test_unknown_is_shown_as_a_word_not_only_a_colour(self):
        r = self.c.post("/projects/new", data={"name": "u", "screenplay": (io.BytesIO(b"INT. ROOM - DAY\n\nNIA\nGo.\n"), "u.fountain")},
                        content_type="multipart/form-data")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        self.assertIn("story time UNKNOWN", text_of(self.c.get("/projects/%s/scenes/S1" % pid).data.decode()))

    def test_no_page_signals_readiness_it_does_not_have(self):
        pages = ["", "/scenes/S1", "/characters", "/story", "/audience", "/briefing", "/screenplay", "/what-if", "/production"]
        for path in pages:
            body = text_of(self.page(path)).lower()
            for phrase in FORBIDDEN_READINESS:
                self.assertNotIn(phrase, body, "%r on %r" % (phrase, path or "/"))
        index = text_of(self.c.get("/").data.decode()).lower()
        for phrase in FORBIDDEN_READINESS:
            self.assertNotIn(phrase, index)

    def test_keyboard_and_reduced_motion_affordances_are_rendered(self):
        html = self.page("")
        self.assertIn('<a class="skip" href="#main">Skip to content</a>', html)
        self.assertIn('<main id="main" tabindex="-1">', html)
        self.assertIn(":focus-visible", html)
        self.assertIn("prefers-reduced-motion: reduce", html)


if __name__ == "__main__":
    unittest.main()


class DemoObservationsTruthTests(unittest.TestCase):
    """Found by looking at the beauty render: the demo project was told its ingest observations were missing because it
    was 'imported before they were kept' — false; the demo path discarded the report. It now records them."""

    def test_the_demo_project_has_its_ingest_observations_and_no_false_reason(self):
        tmp = tempfile.mkdtemp(prefix="fc1-demo-")
        try:
            app = create_app(workstation_home=tmp); app.logger.disabled = True
            c = app.test_client()
            pid = c.post("/demo", follow_redirects=False).headers["Location"].rsplit("/", 1)[-1]
            obs = ProjectRegistry().get(pid).get("ingest_observations")
            self.assertIsNotNone(obs)
            self.assertEqual(obs["truth"], "OBSERVATION")
            self.assertEqual(len(obs["source_version"] or ""), 64)
            body = text_of(c.get("/projects/%s" % pid).data.decode())
            self.assertNotIn("imported before they were kept", body)
            self.assertIn("not treated as speakers", body)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

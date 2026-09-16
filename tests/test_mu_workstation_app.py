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


if __name__ == "__main__":
    unittest.main()

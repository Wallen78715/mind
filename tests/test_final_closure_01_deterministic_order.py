"""FINAL CLOSURE §13A.7 prerequisite — found while binding the semantic fingerprint: the screenplay page's per-scene
cast and the story page's event participants were listed in the order of their RANDOM entity ids, so the same
project rendered differently from run to run. They are now alphabetical, which is deterministic and meaningful."""
import io
import os
import re
import shutil
import tempfile
import unittest

from mind_universe import epistemic as ep
from mind_universe.platform import MindPlatform
from mind_workstation import queries as q
from mind_workstation.app import create_app
from mind_workstation.projects import ProjectRegistry


class DeterministicNameOrderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fc1-order-")
        self.app = create_app(workstation_home=self.tmp); self.app.logger.disabled = True
        self.c = self.app.test_client()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_screenplay_page_lists_each_scenes_cast_alphabetically(self):
        for _ in range(3):   # three projects -> three independent sets of random ids
            r = self.c.post("/projects/new", data={"name": "p", "screenplay": (io.BytesIO(
                b"INT. ROOM - DAY\n\nZED\nFirst.\n\nMIRA\nSecond.\n\nANNA\nThird.\n"), "p.fountain")}, content_type="multipart/form-data")
            pid = r.headers["Location"].rsplit("/", 1)[-1]
            text = re.sub(r"<[^>]+>", " ", self.c.get("/projects/%s/screenplay" % pid).data.decode())
            self.assertLess(text.index("ANNA"), text.index("MIRA"))
            self.assertLess(text.index("MIRA"), text.index("ZED"))

    def test_story_event_participants_are_alphabetical(self):
        P = MindPlatform(os.path.join(self.tmp, "rt"), "u1")
        pv = ep.make_provenance("script:v1", "SCRIPT", P.universe.universe_id, "v1", "read")
        ids = [P.universe.create_entity("CHARACTER", n, pv)["entity_id"] for n in ("ZED", "MIRA", "ANNA")]
        P.universe.record_event("they meet", 1, pv, participants=ids)
        rows = q.story_overview(P)["events"]
        self.assertEqual(rows[0]["participants"], ["ANNA", "MIRA", "ZED"])


if __name__ == "__main__":
    unittest.main()

"""MU-PARITY-DETERMINISM — two named directive requirements that were not previously covered.

§42 FORMAT PARITY. "A filmmaker should not lose major workstation functionality merely because the screenplay
came from FDX instead of Fountain." Engine-level parity was already covered by MU-REHEARSAL-02's parity
rehearsal (semantically equivalent hostile Fountain/FDX fixtures). What was NOT covered is parity through the
PRODUCT SURFACE — which is what §42 actually talks about. These tests ingest semantically identical
screenplays in both formats and require every workstation surface, and the derived content, to match.

§47 DETERMINISM. Same input must yield the same derived state. Tested across independent ingests, with a
NEGATIVE CONTROL (different text must produce a different source fingerprint) so a stable-looking result
cannot pass vacuously.

HONEST SCOPE: internal entity IDs are NOT stable across runs — they are opaque identifiers, and the meaningful
determinism claim is about derived CONTENT (scenes, headings, characters, dialogue, source fingerprint). That
distinction is asserted explicitly below rather than glossed over.
"""
import io
import json
import tempfile
import unittest

from mind_universe.platform import MindPlatform
from mind_workstation.app import create_app
from mind_workstation.projects import ProjectRegistry
from mind_workstation import queries as Q

FOUNTAIN = (b"Title: PARITY\n\nINT. STUDY - NIGHT\n\nALEX\nWhere is it?\n\nSAM\nWhere you left it.\n\n"
            b"INT. KITCHEN - DAY\n\nSAM\nStill nothing.\n")
FDX = (b'<?xml version="1.0" encoding="UTF-8"?><FinalDraft><Content>'
       b'<Paragraph Type="Scene Heading"><Text>INT. STUDY - NIGHT</Text></Paragraph>'
       b'<Paragraph Type="Character"><Text>ALEX</Text></Paragraph>'
       b'<Paragraph Type="Dialogue"><Text>Where is it?</Text></Paragraph>'
       b'<Paragraph Type="Character"><Text>SAM</Text></Paragraph>'
       b'<Paragraph Type="Dialogue"><Text>Where you left it.</Text></Paragraph>'
       b'<Paragraph Type="Scene Heading"><Text>INT. KITCHEN - DAY</Text></Paragraph>'
       b'<Paragraph Type="Character"><Text>SAM</Text></Paragraph>'
       b'<Paragraph Type="Dialogue"><Text>Still nothing.</Text></Paragraph>'
       b'</Content></FinalDraft>')

SURFACES = ["", "/screenplay", "/scenes/S1", "/scenes/S1/who-knows", "/scenes/S1/director",
            "/characters", "/objects", "/story", "/setup-payoff", "/audience", "/edit",
            "/sound", "/threads", "/briefing", "/what-if", "/search?q=ALEX"]

DETERMINISM_TEXT = ("Title: DETERMINISM\n\nINT. STUDY - NIGHT\n\nALEX\nWhere is it?\n\nSAM\nWhere you left it.\n\n"
                    "INT. KITCHEN - CONTINUOUS\n\nSAM\nStill nothing.\n\nINT. STUDY - LATER\n\nALEX\nI found it.\n")


class FormatParityThroughProductSurfaceTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(workstation_home=tempfile.mkdtemp(prefix="mu-parity-"))
        self.c = self.app.test_client()
        self.pids = {}
        for label, data, fn in (("fountain", FOUNTAIN, "p.fountain"), ("fdx", FDX, "p.fdx")):
            r = self.c.post("/projects/new", data={"name": label, "screenplay": (io.BytesIO(data), fn)},
                            content_type="multipart/form-data")
            self.assertEqual(r.status_code, 302, "%s import failed" % label)
            self.pids[label] = r.headers["Location"].rsplit("/", 1)[-1]

    def test_every_workstation_surface_behaves_the_same_for_both_formats(self):
        for s in SURFACES:
            f = self.c.get("/projects/%s%s" % (self.pids["fountain"], s)).status_code
            x = self.c.get("/projects/%s%s" % (self.pids["fdx"], s)).status_code
            self.assertEqual(f, x, "surface %r differs by source format (fountain=%s fdx=%s)" % (s, f, x))
            self.assertEqual(f, 200, "surface %r not available at all" % s)

    def test_derived_content_is_equivalent_across_formats(self):
        derived = {}
        for label in ("fountain", "fdx"):
            rec = ProjectRegistry().get(self.pids[label])
            P = MindPlatform(rec["runtime_root"], rec["project_id"])
            scenes = P.report("scenes")["scenes"]
            derived[label] = {
                "scenes": len(scenes),
                "headings": sorted(s["heading"] for s in scenes),
                "characters": sorted(c["name"] for c in Q.character_catalogue(P)),
                "dialogue": sorted(l["text"] for l in P.character._load("dialogue").values())}
        for key in ("scenes", "headings", "characters", "dialogue"):
            self.assertEqual(derived["fountain"][key], derived["fdx"][key],
                             "%s differs between Fountain and FDX for identical screenplays" % key)


class IngestDeterminismTests(unittest.TestCase):
    def _derive(self, universe_id, text=DETERMINISM_TEXT):
        P = MindPlatform(tempfile.mkdtemp(), universe_id)
        P.ingest(text, name="d.fountain")
        scenes = P.report("scenes")["scenes"]
        return {
            "scenes": [(s["screen_order"], s["heading"],
                        sorted(P.universe.entity(c)["display_name"] for c in s["characters"]))
                       for s in sorted(scenes, key=lambda s: s["screen_order"])],
            "dialogue": sorted((l["scene_ref"], P.universe.entity(l["character"])["display_name"], l["text"])
                               for l in P.character._load("dialogue").values()),
            "characters": sorted(e["display_name"] for e in P.universe._load("entities").values()
                                 if e["kind"] == "CHARACTER"),
            "source_sha": [s["sha256"] for s in P.evidence.sources()["sources"] if s["kind"] == "SCREENPLAY"]}

    def test_same_input_yields_same_derived_content(self):
        runs = [self._derive("determinism-%d" % i) for i in range(3)]
        for key in ("scenes", "dialogue", "characters", "source_sha"):
            first = json.dumps(runs[0][key], sort_keys=True)
            for i, r in enumerate(runs[1:], start=2):
                self.assertEqual(json.dumps(r[key], sort_keys=True), first,
                                 "%s differed on independent ingest #%d — ingestion is not deterministic" % (key, i))

    def test_negative_control_different_text_changes_the_fingerprint(self):
        """Without this, a stable fingerprint could mean 'always the same' rather than 'faithful to the bytes'."""
        a = self._derive("det-a")["source_sha"][0]
        b = self._derive("det-b", DETERMINISM_TEXT.replace("I found it.", "I lost it."))["source_sha"][0]
        self.assertNotEqual(a, b, "different screenplays produced the SAME source fingerprint")

    def test_internal_ids_are_opaque_not_stable_documented_scope(self):
        """Honest scoping: entity IDs are NOT stable across runs. The determinism claim is about derived
        CONTENT, not opaque identifiers. Asserted so the scope cannot be quietly overstated later."""
        P1 = MindPlatform(tempfile.mkdtemp(), "ids-1"); P1.ingest(DETERMINISM_TEXT, name="d.fountain")
        P2 = MindPlatform(tempfile.mkdtemp(), "ids-2"); P2.ingest(DETERMINISM_TEXT, name="d.fountain")
        self.assertNotEqual(sorted(P1.universe._load("entities")), sorted(P2.universe._load("entities")),
                            "entity IDs are stable across runs — if this changed deliberately, update the "
                            "documented determinism scope, which currently claims content-only determinism")


if __name__ == "__main__":
    unittest.main()

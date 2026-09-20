"""PRODUCTION DOCUMENT INGESTION — CSV shot lists with a declared column mapping.

A shot list is DATA. The caller declares which column means what; nothing is
guessed from headers. Every row becomes a PLANNED shot in CameraMind with the
evidence id  shotlist:<doc>@<hash12>#R<n>  and the versioned document is
registered in the evidence registry. Unknown sizes/movements become UNKNOWN;
unmapped columns and unparseable rows are reported, never dropped silently.
"""
from mind_universe.film_mind import FilmMindError
import csv
import hashlib
import io
import re
import time

from .camera_mind import MATERIAL, MOVEMENTS, SHOT_SIZES
from .epistemic import make_provenance

REQUIRED_FIELDS = ("scene", "label")
OPTIONAL_FIELDS = ("size", "movement", "lens_mm", "framing", "subjects")


def _slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "document"


class ShotlistIngestError(Exception):
    pass


class ShotlistIngestor:
    def __init__(self, universe, film, camera, audit, evidence_registry=None):
        self.universe = universe
        self.film = film
        self.camera = camera
        self.audit = audit
        self.evidence_registry = evidence_registry

    def ingest(self, text, name="shotlist.csv", mapping=None, scene_prefix="S"):
        if not mapping or any(k not in mapping for k in REQUIRED_FIELDS):
            self.audit.append({"event": "SHOTLIST_MAPPING_REQUIRED", "universe_id": self.universe.universe_id, "name": name})
            raise ShotlistIngestError("a column mapping with at least %s is required; columns are never guessed" % (REQUIRED_FIELDS,))
        h = hashlib.sha256(text.encode("utf-8")).hexdigest()
        src = {"source_id": "shotlist:" + _slug(name), "source_version": h, "version12": h[:12], "kind": "CSV", "name": name}
        if self.evidence_registry is not None:
            self.evidence_registry.register_source("%s@%s" % (src["source_id"], src["version12"]), "SHOTLIST", h, "ingest:%s" % name,
                                                   description="shot list %s" % name, sha256=h)
        rows = list(csv.DictReader(io.StringIO(text)))
        headers = rows[0].keys() if rows else []
        unmapped = sorted(set(headers) - set(mapping.values()))
        report = {"source": src, "rows": len(rows), "shots": 0, "unparsed": [], "unmapped_columns": unmapped,
                  "unknown_enums": 0, "unknown_subjects": [], "truth": "OBSERVATION", "promoted": []}
        for n, row in enumerate(rows, start=1):
            scene = (row.get(mapping["scene"]) or "").strip()
            label = (row.get(mapping["label"]) or "").strip()
            if not scene or not label:
                report["unparsed"].append({"row": n, "reason": "missing scene or label"}); continue
            ref = scene if scene.startswith(scene_prefix) else scene_prefix + scene
            try:
                self.film.scene(ref)
            except FilmMindError:   # MIND-NEXT-02: only a missing/retired scene gets this reason; a corrupt store propagates
                report["unparsed"].append({"row": n, "reason": "scene %s is not registered; not created from a shot list" % ref}); continue
            size = (row.get(mapping.get("size", ""), "") or "").strip().upper() or "UNKNOWN"
            mov = (row.get(mapping.get("movement", ""), "") or "").strip().upper() or "UNKNOWN"
            if size not in SHOT_SIZES:
                size, report["unknown_enums"] = "UNKNOWN", report["unknown_enums"] + 1
            if mov not in MOVEMENTS:
                mov, report["unknown_enums"] = "UNKNOWN", report["unknown_enums"] + 1
            lens = None
            if mapping.get("lens_mm"):
                raw = (row.get(mapping["lens_mm"]) or "").strip().lower().replace("mm", "")
                try:
                    lens = float(raw) if raw else None
                    if lens is not None and lens <= 0:
                        lens = None
                except ValueError:
                    lens = None
            subjects = []
            if mapping.get("subjects"):
                for nm in [x.strip() for x in (row.get(mapping["subjects"]) or "").split("/") if x.strip()]:
                    r = self.universe.resolve_name(nm)
                    if r["resolution"] == "UNIQUE":
                        subjects.append(r["candidates"][0])
                    else:
                        report["unknown_subjects"].append({"row": n, "name": nm, "resolution": r["resolution"]})
            ev = "%s@%s#R%d" % (src["source_id"], src["version12"], n)
            pv = make_provenance(src["source_id"], "SHOTLIST", self.universe.universe_id, h, "shot list row %d" % n, source_family=src["source_id"])
            self.camera.shot(ref, label, size, mov, subjects, ev, pv, lens_mm=lens, framing=(row.get(mapping.get("framing", ""), "") or "").strip(),
                             material="PLANNED")
            report["shots"] += 1
        self.audit.append({"event": "SHOTLIST_INGESTED", "universe_id": self.universe.universe_id, "source": src["source_id"], "version": h,
                           "shots": report["shots"], "unparsed": len(report["unparsed"])})
        return report


# The Governed Knowledge Bridge + HZ future-output contract validators moved to
# mind_universe/contracts/__init__.py (they validate messages, not shot lists;
# co-located with every other contract so the platform can expose them from one place).

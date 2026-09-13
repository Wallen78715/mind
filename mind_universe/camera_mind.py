"""M4 — CAMERA / COVERAGE / VISUAL GRAMMAR / MOTIF (constitution §4.19-§4.23).

DERIVED (MIND/<uid>/). Reads M1 scenes and graph, M2 relationships, M3
blocking; writes none of them.

  Shot register             shots per scene with size, lens, movement, framing,
                            subjects; material status PLANNED or AVAILABLE
  Camera Intention Graph    each shot's connections to purpose: SCENE_PURPOSE ·
                            AUDIENCE_INFORMATION · EMOTIONAL_RELATION · MOVEMENT ·
                            FRAMING · DEPENDENCY, each with evidence
  Coverage Intelligence     do intended editorial options have supporting
                            material? SUPPORTED / UNSUPPORTED / UNKNOWN per need;
                            conventional coverage is never treated as law
  Shot Necessity            unique vs shared intentions per shot; POSSIBLY_REDUNDANT
                            is analysis; nothing is ever deleted
  Visual Grammar Memory     project-specific tendencies; APPROVED only through a
                            founder statement; named-creator style cloning refused
  Visual Rhyme / Motif      recurring elements and explicit contrasts; intentionality
                            UNKNOWN unless evidenced
"""
import time
import uuid

from .ownership import GovernedStore, validate_universe_id

SHOT_SIZES = ("ECU", "CU", "MCU", "MS", "MWS", "WS", "EWS", "INSERT", "UNKNOWN")
MOVEMENTS = ("STATIC", "PAN", "TILT", "DOLLY", "TRACK", "CRANE", "HANDHELD", "STEADICAM", "ZOOM", "UNKNOWN")
MATERIAL = ("PLANNED", "AVAILABLE")
INTENT_KINDS = ("SCENE_PURPOSE", "AUDIENCE_INFORMATION", "EMOTIONAL_RELATION", "MOVEMENT", "FRAMING", "DEPENDENCY")
GRAMMAR_DIMENSIONS = ("LENS", "DISTANCE", "MOVEMENT", "FRAMING", "LIGHTING", "PALETTE", "CONTRAST", "BLOCKING", "TEXTURE")
MOTIF_KINDS = ("IMAGE", "MOVEMENT", "COLOR", "OBJECT", "GESTURE", "COMPOSITION")


class CameraMindError(Exception):
    pass


class SourceRequired(CameraMindError):
    pass


def _id(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:12])


def _now():
    return time.time()


class CameraMind:
    FILES = {"shots": "shots.json", "intents": "camera_intents.json", "options": "editorial_options.json",
             "grammar": "visual_grammar.json", "motifs": "motifs.json", "contrasts": "contrasts.json"}

    def __init__(self, runtime_root, universe, film, character, staging, audit, authority_reader=None):
        self.universe = universe
        self.film = film
        self.character = character
        self.staging = staging
        self.universe_id = validate_universe_id(universe.universe_id)
        self.audit = audit
        self.authority_reader = authority_reader
        self.store = GovernedStore(runtime_root, "MIND", self.universe_id, audit)

    def _load(self, k):
        return self.store.read_json(self.FILES[k], {})

    def _save(self, k, d):
        self.store.write_json(self.FILES[k], d)

    def _refuse(self, exc, event, **kw):
        self.audit.append({"event": event, "universe_id": self.universe_id, **kw})
        raise exc("%s: %s" % (event, kw))

    def _need(self, evidence_id, provenance, event, **kw):
        if not evidence_id or not provenance:
            self._refuse(SourceRequired, event, **kw)

    def _founder_ok(self, statement_id):
        if not statement_id or self.authority_reader is None:
            return False
        sts = self.authority_reader.statements()["statements"]
        return any(s.get("id") == statement_id and s.get("actor") == "EBRAHIM" for s in sts)

    # -- shots ------------------------------------------------------------------
    def shot(self, scene_ref, label, size, movement, subjects, evidence_id, provenance, lens_mm=None,
             framing="", material="PLANNED"):
        s = self.film.scene(scene_ref)
        if size not in SHOT_SIZES or movement not in MOVEMENTS or material not in MATERIAL:
            raise CameraMindError("unknown size/movement/material")
        for c in subjects:
            self.universe.entity(c)
        if lens_mm is not None and (isinstance(lens_mm, bool) or not isinstance(lens_mm, (int, float)) or lens_mm <= 0):
            raise CameraMindError("lens_mm must be a positive number stated by a source, or None")
        self._need(evidence_id, provenance, "SHOT_SOURCE_REQUIRED", scene_ref=scene_ref, label=label)
        shots = self._load("shots")
        sid = _id("sht")
        shots[sid] = {"shot_id": sid, "scene_ref": scene_ref, "screen_order": s["screen_order"], "label": label,
                      "size": size, "movement": movement, "lens_mm": lens_mm, "framing": framing,
                      "subjects": sorted(subjects), "material": material, "evidence_ids": [evidence_id],
                      "provenance": provenance, "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("shots", shots)
        self.film.node("SHOT", sid)   # derived node in the film causal graph; never canon
        return dict(shots[sid])

    def set_material(self, shot_id, material, evidence_id, provenance):
        """PLANNED -> AVAILABLE only with evidence that the material exists."""
        if material not in MATERIAL:
            raise CameraMindError("unknown material status")
        shots = self._load("shots")
        if shot_id not in shots:
            raise CameraMindError("unknown shot %s" % shot_id)
        self._need(evidence_id, provenance, "MATERIAL_EVIDENCE_REQUIRED", shot_id=shot_id, material=material)
        shots[shot_id]["material"] = material
        shots[shot_id]["evidence_ids"].append(evidence_id)
        self._save("shots", shots)
        return dict(shots[shot_id])

    def shots_of(self, scene_ref, material=None):
        return sorted((sh for sh in self._load("shots").values() if sh["scene_ref"] == scene_ref
                       and (material is None or sh["material"] == material)), key=lambda sh: sh["recorded_at"])

    # -- camera intention graph -----------------------------------------------------
    def intend(self, shot_id, kind, target, evidence_id, provenance, note=""):
        if kind not in INTENT_KINDS:
            raise CameraMindError("unknown intent kind %r" % (kind,))
        shots = self._load("shots")
        if shot_id not in shots:
            raise CameraMindError("unknown shot %s" % shot_id)
        self._need(evidence_id, provenance, "CAMERA_INTENT_SOURCE_REQUIRED", shot_id=shot_id, kind=kind)
        if kind == "EMOTIONAL_RELATION":
            for c in target if isinstance(target, (list, tuple)) else [target]:
                self.universe.entity(c)
        if kind == "SCENE_PURPOSE" and target not in self.film.purposes_of(shots[shot_id]["scene_ref"])["purposes"]:
            self._refuse(CameraMindError, "CAMERA_INTENT_PURPOSE_NOT_ASSERTED", shot_id=shot_id, purpose=target,
                         reason="a shot cannot serve a scene purpose that no evidence asserts for the scene")
        its = self._load("intents")
        iid = _id("cin")
        its[iid] = {"intent_id": iid, "shot_id": shot_id, "kind": kind, "target": target, "evidence_ids": [evidence_id],
                    "provenance": provenance, "note": note, "truth": "CREATIVE_JUDGMENT", "recorded_at": _now()}
        self._save("intents", its)
        return dict(its[iid])

    def why_shot(self, shot_id):
        its = [i for i in self._load("intents").values() if i["shot_id"] == shot_id]
        return {"shot_id": shot_id, "intentions": its, "truth": "CREATIVE_JUDGMENT" if its else "UNKNOWN",
                "note": None if its else "no evidenced intention; the engine does not invent purpose"}

    # -- coverage intelligence ------------------------------------------------------------
    def editorial_option(self, scene_ref, description, needs, evidence_id, provenance):
        """An intended editorial option and what material it needs. A need is
        {"subject": entity_id or None, "size": one of SHOT_SIZES or None,
         "movement": one of MOVEMENTS or None}. None = any."""
        self.film.scene(scene_ref)
        self._need(evidence_id, provenance, "EDITORIAL_OPTION_SOURCE_REQUIRED", scene_ref=scene_ref)
        for n in needs:
            if n.get("size") not in SHOT_SIZES + (None,) or n.get("movement") not in MOVEMENTS + (None,):
                raise CameraMindError("malformed need %r" % (n,))
            if n.get("subject"):
                self.universe.entity(n["subject"])
        ops = self._load("options")
        oid = _id("edo")
        ops[oid] = {"option_id": oid, "scene_ref": scene_ref, "description": description, "needs": list(needs),
                    "evidence_ids": [evidence_id], "provenance": provenance, "truth": "PROPOSAL", "recorded_at": _now()}
        self._save("options", ops)
        return dict(ops[oid])

    def coverage(self, scene_ref, material="AVAILABLE"):
        """Does material of the given status support each intended option?
        SUPPORTED / UNSUPPORTED per need; UNKNOWN when no options are declared.
        Absence of conventional coverage (master, singles, ...) is not a finding."""
        self.film.scene(scene_ref)
        shots = self.shots_of(scene_ref, material)
        ops = sorted((o for o in self._load("options").values() if o["scene_ref"] == scene_ref),
                     key=lambda o: (o["recorded_at"], o["option_id"]))
        if not ops:
            return {"scene_ref": scene_ref, "material": material, "options": [], "truth": "UNKNOWN",
                    "note": "no intended editorial options declared; conventional coverage is not a law to measure against"}
        out = []
        for o in ops:
            needs = []
            for n in o["needs"]:
                hits = [sh["shot_id"] for sh in shots
                        if (not n.get("subject") or n["subject"] in sh["subjects"])
                        and (not n.get("size") or n["size"] == sh["size"])
                        and (not n.get("movement") or n["movement"] == sh["movement"])]
                needs.append({"need": n, "supported_by": hits, "status": "SUPPORTED" if hits else "UNSUPPORTED"})
            out.append({"option_id": o["option_id"], "description": o["description"], "needs": needs,
                        "status": "SUPPORTED" if all(x["status"] == "SUPPORTED" for x in needs) else "UNSUPPORTED"})
        return {"scene_ref": scene_ref, "material": material, "options": out, "truth": "DERIVED_VIEW",
                "note": "measured only against declared intentions; PLANNED material is not AVAILABLE material"}

    # -- shot necessity / redundancy ----------------------------------------------------------
    def necessity(self, scene_ref):
        shots = self.shots_of(scene_ref)
        intents = list(self._load("intents").values())
        by_shot = {sh["shot_id"]: {(i["kind"], str(i["target"])) for i in intents if i["shot_id"] == sh["shot_id"]} for sh in shots}
        out = []
        for sh in shots:
            mine = by_shot[sh["shot_id"]]
            others = set().union(*(v for k, v in by_shot.items() if k != sh["shot_id"])) if len(by_shot) > 1 else set()
            unique = sorted(mine - others)
            shared = sorted(mine & others)
            if not mine:
                verdict = "NO_EVIDENCED_INTENTION"
            elif unique:
                verdict = "UNIQUE_VALUE"
            else:
                verdict = "POSSIBLY_REDUNDANT"
            out.append({"shot_id": sh["shot_id"], "label": sh["label"], "unique": unique, "shared": shared,
                        "verdict": verdict, "truth": "CREATIVE_JUDGMENT" if mine else "UNKNOWN"})
        return {"scene_ref": scene_ref, "shots": out, "deleted": [], "truth": "DERIVED_VIEW",
                "note": "analysis only; nothing is deleted; duplicate dramatic function may be intentional"}

    # -- visual grammar memory ---------------------------------------------------------------------
    def record_tendency(self, dimension, value, evidence_id, provenance, founder_statement_id=None, style_of=None,
                        shot_id=None):
        """A project-specific tendency. APPROVED only with a verified founder
        statement. Attributing the tendency to a named creator's style is refused."""
        if dimension not in GRAMMAR_DIMENSIONS:
            raise CameraMindError("unknown grammar dimension %r" % (dimension,))
        if style_of:
            self._refuse(CameraMindError, "STYLE_CLONING_REFUSED", dimension=dimension, style_of=style_of,
                         reason="project grammar is learned from the project's own material, never from a named creator's style")
        self._need(evidence_id, provenance, "GRAMMAR_SOURCE_REQUIRED", dimension=dimension, value=value)
        if shot_id is not None and shot_id not in self._load("shots"):
            raise CameraMindError("unknown shot %s" % shot_id)
        approved = self._founder_ok(founder_statement_id)
        if founder_statement_id and not approved:
            self._refuse(CameraMindError, "GRAMMAR_APPROVAL_REFUSED", dimension=dimension,
                         reason="founder statement not found / not EBRAHIM")
        g = self._load("grammar")
        tid = _id("vgm")
        g[tid] = {"tendency_id": tid, "dimension": dimension, "value": value, "evidence_ids": [evidence_id],
                  "provenance": provenance, "shot_id": shot_id, "approved": approved,
                  "founder_statement_id": founder_statement_id if approved else None,
                  "truth": "OBSERVATION" if approved else "INFERENCE", "recorded_at": _now()}
        self._save("grammar", g)
        return dict(g[tid])

    def grammar(self):
        g = list(self._load("grammar").values())
        out = {}
        for d in GRAMMAR_DIMENSIONS:
            rows = [t for t in g if t["dimension"] == d]
            vals = {}
            for t in rows:
                v = vals.setdefault(str(t["value"]), {"value": t["value"], "count": 0, "approved": False, "evidence": []})
                v["count"] += 1
                v["approved"] = v["approved"] or t["approved"]
                v["evidence"] += t["evidence_ids"]
            out[d] = {"tendencies": sorted(vals.values(), key=lambda x: (-x["count"], str(x["value"]))),
                      "truth": ("OBSERVATION" if any(x["approved"] for x in vals.values()) else "INFERENCE") if vals else "UNKNOWN"}
        return {"dimensions": out, "truth": "DERIVED_VIEW", "style_source": "project material only"}

    # -- visual rhyme / contrast / motif -------------------------------------------------------------
    def motif(self, kind, element, scene_ref, evidence_id, provenance, shot_id=None):
        if kind not in MOTIF_KINDS:
            raise CameraMindError("unknown motif kind %r" % (kind,))
        s = self.film.scene(scene_ref)
        self._need(evidence_id, provenance, "MOTIF_SOURCE_REQUIRED", kind=kind, element=element)
        if shot_id is not None and shot_id not in self._load("shots"):
            raise CameraMindError("unknown shot %s" % shot_id)
        ms = self._load("motifs")
        mid = _id("mtf")
        ms[mid] = {"motif_id": mid, "kind": kind, "element": element, "scene_ref": scene_ref,
                   "screen_order": s["screen_order"], "shot_id": shot_id, "evidence_ids": [evidence_id],
                   "provenance": provenance, "intentionality": "UNKNOWN", "intent_evidence": [],
                   "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("motifs", ms)
        return dict(ms[mid])

    def motif_intent(self, kind, element, evidence_id, provenance, note=""):
        """Intentionality only with evidence (e.g. a director's note); never assumed."""
        self._need(evidence_id, provenance, "MOTIF_INTENT_SOURCE_REQUIRED", kind=kind, element=element)
        ms = self._load("motifs")
        hits = [m for m in ms.values() if m["kind"] == kind and m["element"] == element]
        if not hits:
            raise CameraMindError("no occurrences recorded for %s/%s" % (kind, element))
        for m in hits:
            m["intentionality"] = "INTENDED"
            m["intent_evidence"].append(evidence_id)
        self._save("motifs", ms)
        return {"kind": kind, "element": element, "intentionality": "INTENDED", "occurrences": len(hits),
                "truth": "OBSERVATION", "note": note}

    def contrast(self, kind, element_a, element_b, scene_a, scene_b, evidence_id, provenance, note=""):
        if kind not in MOTIF_KINDS:
            raise CameraMindError("unknown motif kind %r" % (kind,))
        self.film.scene(scene_a); self.film.scene(scene_b)
        self._need(evidence_id, provenance, "CONTRAST_SOURCE_REQUIRED", kind=kind)
        cs = self._load("contrasts")
        cid = _id("ctv")
        cs[cid] = {"contrast_id": cid, "kind": kind, "a": element_a, "b": element_b, "scene_a": scene_a, "scene_b": scene_b,
                   "evidence_ids": [evidence_id], "provenance": provenance, "intentionality": "UNKNOWN", "note": note,
                   "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("contrasts", cs)
        return dict(cs[cid])

    def rhymes(self, min_occurrences=2):
        ms = list(self._load("motifs").values())
        groups = {}
        for m in ms:
            groups.setdefault((m["kind"], m["element"]), []).append(m)
        out = []
        for (kind, el), rows in sorted(groups.items()):
            if len(rows) >= min_occurrences:
                rows.sort(key=lambda r: r["screen_order"])
                intent = "INTENDED" if all(r["intentionality"] == "INTENDED" for r in rows) else "UNKNOWN"
                out.append({"kind": kind, "element": el, "occurrences": [{"scene_ref": r["scene_ref"], "shot_id": r["shot_id"],
                                                                          "evidence": r["evidence_ids"]} for r in rows],
                            "intentionality": intent, "truth": "OBSERVATION"})
        return {"rhymes": out, "contrasts": list(self._load("contrasts").values()), "truth": "DERIVED_VIEW",
                "note": "recurrence is observed; meaning is not inferred; intentionality UNKNOWN unless evidenced"}

"""M5 — EDITORIAL OPTION SPACE · RHYTHM & TRANSITIONS · SOUND STORY GRAPH ·
MUSIC INTELLIGENCE (constitution §4.24-§4.27).

DERIVED (MIND/<uid>/). Reads M1 scenes/graph and M4 shots; writes none of them.

  Editorial Option Space   assemblies built only from AVAILABLE shots (§4.24);
                           a simulated cut is recorded as SIMULATION and can
                           never be marked as picture; PLANNED shots cannot enter
  Rhythm & Transitions     transitions between consecutive scenes across PICTURE ·
                           MOTION · SOUND · MUSIC · IDEA · TIME · SPACE · EMOTION,
                           each axis either evidenced or UNKNOWN; project-specific,
                           no universal pacing norm
  Sound Story Graph        DIALOGUE · AMBIENCE · EFFECT · FOLEY · SILENCE ·
                           PERSPECTIVE elements linked to STORY_FUNCTION · POV ·
                           MOTIF · TRANSITION with evidence
  Music Intelligence       cues with theme, emotional function, counterpoint,
                           subjectivity, silence; clearance state TEMP / CLEARED /
                           UNKNOWN with TEMP ≠ CLEARED enforced; temp-love bias
                           flagged when a TEMP cue accumulates approvals
"""
import time
import uuid

from .ownership import GovernedStore, validate_universe_id

RHYTHM_AXES = ("PICTURE", "MOTION", "SOUND", "MUSIC", "IDEA", "TIME", "SPACE", "EMOTION")
TRANSITION_KINDS = ("CUT", "MATCH_CUT", "DISSOLVE", "FADE", "WIPE", "SMASH_CUT", "J_CUT", "L_CUT", "UNKNOWN")
SOUND_KINDS = ("DIALOGUE", "AMBIENCE", "EFFECT", "FOLEY", "SILENCE", "PERSPECTIVE")
SOUND_LINKS = ("STORY_FUNCTION", "POV", "MOTIF", "TRANSITION")
CLEARANCE = ("TEMP", "CLEARED", "UNKNOWN")
MUSIC_FUNCTIONS = ("THEME", "EMOTIONAL", "COUNTERPOINT", "RHYTHM", "TENSION", "TRANSITION", "SUBJECTIVITY", "SILENCE")


class EditorialMindError(Exception):
    pass


class SourceRequired(EditorialMindError):
    pass


class SimulationLaw(EditorialMindError):
    pass


def _id(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:12])


def _now():
    return time.time()


class EditorialMind:
    FILES = {"assemblies": "assemblies.json", "transitions": "transitions.json", "sounds": "sound_elements.json",
             "sound_links": "sound_links.json", "cues": "music_cues.json", "cue_approvals": "cue_approvals.json"}

    def __init__(self, runtime_root, universe, film, camera, audit):
        self.universe = universe
        self.film = film
        self.camera = camera
        self.universe_id = validate_universe_id(universe.universe_id)
        self.audit = audit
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

    # -- editorial option space (§4.24) ---------------------------------------------
    def assemble(self, scene_ref, label, shot_ids, evidence_id, provenance, note=""):
        """An assembly (a possible edit) from AVAILABLE shots only. Always a SIMULATION."""
        self.film.scene(scene_ref)
        self._need(evidence_id, provenance, "ASSEMBLY_SOURCE_REQUIRED", scene_ref=scene_ref, label=label)
        shots = self.camera._load("shots")
        if not shot_ids:
            raise EditorialMindError("an assembly needs at least one shot")
        for sid in shot_ids:
            sh = shots.get(sid)
            if sh is None:
                raise EditorialMindError("unknown shot %s" % sid)
            if sh["scene_ref"] != scene_ref:
                raise EditorialMindError("shot %s belongs to %s, not %s" % (sid, sh["scene_ref"], scene_ref))
            if sh["material"] != "AVAILABLE":
                self._refuse(SimulationLaw, "ASSEMBLY_FROM_UNAVAILABLE_MATERIAL_REFUSED", scene_ref=scene_ref,
                             shot_id=sid, material=sh["material"],
                             reason="editorial options are built from actually available material only")
        asm = self._load("assemblies")
        aid = _id("asm")
        asm[aid] = {"assembly_id": aid, "scene_ref": scene_ref, "label": label, "shots": list(shot_ids),
                    "status": "SIMULATION", "evidence_ids": [evidence_id], "provenance": provenance, "note": note,
                    "truth": "PROPOSAL", "recorded_at": _now()}
        self._save("assemblies", asm)
        return dict(asm[aid])

    def mark_picture(self, assembly_id, **_):
        """A simulated cut can never be promoted to picture through the Mind."""
        if assembly_id not in self._load("assemblies"):
            raise EditorialMindError("unknown assembly %s" % assembly_id)
        self._refuse(SimulationLaw, "SIMULATION_PROMOTION_REFUSED", assembly_id=assembly_id,
                     reason="simulated cuts remain simulations; picture lock belongs to the authority pathway")

    def option_space(self, scene_ref):
        asm = sorted((a for a in self._load("assemblies").values() if a["scene_ref"] == scene_ref),
                     key=lambda a: (a["recorded_at"], a["assembly_id"]))
        avail = [sh["shot_id"] for sh in self.camera.shots_of(scene_ref, "AVAILABLE")]
        return {"scene_ref": scene_ref, "available_shots": avail, "assemblies": asm,
                "truth": "DERIVED_VIEW" if avail else "UNKNOWN",
                "note": "every assembly is a SIMULATION; PLANNED shots are not editorial options"}

    # -- rhythm & transitions (§4.25) -----------------------------------------------------
    def transition(self, from_scene, to_scene, kind, axes, evidence_id, provenance, note=""):
        """A transition between two scenes. `axes` maps axis -> observation text;
        axes not supplied stay UNKNOWN. Only consecutive screen order is a transition."""
        a, b = self.film.scene(from_scene), self.film.scene(to_scene)
        if b["screen_order"] != a["screen_order"] + 1:
            raise EditorialMindError("transitions join consecutive scenes in screen order")
        if kind not in TRANSITION_KINDS:
            raise EditorialMindError("unknown transition kind %r" % (kind,))
        for ax in axes:
            if ax not in RHYTHM_AXES:
                raise EditorialMindError("unknown rhythm axis %r" % (ax,))
        self._need(evidence_id, provenance, "TRANSITION_SOURCE_REQUIRED", from_scene=from_scene, to_scene=to_scene)
        ts = self._load("transitions")
        tid = _id("trn")
        ts[tid] = {"transition_id": tid, "from": from_scene, "to": to_scene, "kind": kind,
                   "axes": {ax: (axes.get(ax) if ax in axes else None) for ax in RHYTHM_AXES},
                   "evidence_ids": [evidence_id], "provenance": provenance, "note": note,
                   "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("transitions", ts)
        return dict(ts[tid])

    def rhythm(self):
        """Project-specific view: per transition, which axes are evidenced; no
        universal pacing norm is applied."""
        scenes = sorted(self.film._load("scenes").values(), key=lambda s: s["screen_order"])
        ts = list(self._load("transitions").values())
        rows = []
        for a, b in zip(scenes, scenes[1:]):
            hit = [t for t in ts if t["from"] == a["scene_ref"] and t["to"] == b["scene_ref"]]
            if hit:
                t = max(hit, key=lambda t: t["recorded_at"])
                rows.append({"from": a["scene_ref"], "to": b["scene_ref"], "kind": t["kind"],
                             "axes": {ax: ("EVIDENCED" if v else "UNKNOWN") for ax, v in t["axes"].items()},
                             "detail": t["axes"], "truth": "OBSERVATION"})
            else:
                rows.append({"from": a["scene_ref"], "to": b["scene_ref"], "kind": "UNKNOWN",
                             "axes": {ax: "UNKNOWN" for ax in RHYTHM_AXES}, "detail": {}, "truth": "UNKNOWN"})
        return {"transitions": rows, "norm": None, "truth": "DERIVED_VIEW",
                "note": "project-specific; no universal pacing norm"}

    # -- sound story graph (§4.26) ----------------------------------------------------------
    def sound(self, scene_ref, kind, description, evidence_id, provenance):
        s = self.film.scene(scene_ref)
        if kind not in SOUND_KINDS:
            raise EditorialMindError("unknown sound kind %r" % (kind,))
        self._need(evidence_id, provenance, "SOUND_SOURCE_REQUIRED", scene_ref=scene_ref, kind=kind)
        ss = self._load("sounds")
        sid = _id("snd")
        ss[sid] = {"sound_id": sid, "scene_ref": scene_ref, "screen_order": s["screen_order"], "kind": kind,
                   "description": description, "evidence_ids": [evidence_id], "provenance": provenance,
                   "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("sounds", ss)
        self.film.node("SOUND_ELEMENT", sid)
        return dict(ss[sid])

    def sound_link(self, sound_id, link, target, evidence_id, provenance):
        if link not in SOUND_LINKS:
            raise EditorialMindError("unknown sound link %r" % (link,))
        if sound_id not in self._load("sounds"):
            raise EditorialMindError("unknown sound %s" % sound_id)
        if link == "POV":
            self.universe.entity(target)
        self._need(evidence_id, provenance, "SOUND_LINK_SOURCE_REQUIRED", sound_id=sound_id, link=link)
        ls = self._load("sound_links")
        lid = _id("sll")
        ls[lid] = {"link_id": lid, "sound_id": sound_id, "link": link, "target": target, "evidence_ids": [evidence_id],
                   "provenance": provenance, "truth": "CREATIVE_JUDGMENT", "recorded_at": _now()}
        self._save("sound_links", ls)
        return dict(ls[lid])

    def sound_story(self, scene_ref):
        ss = [s for s in self._load("sounds").values() if s["scene_ref"] == scene_ref]
        links = list(self._load("sound_links").values())
        out = []
        for s in sorted(ss, key=lambda s: s["recorded_at"]):
            mine = [l for l in links if l["sound_id"] == s["sound_id"]]
            out.append({"sound_id": s["sound_id"], "kind": s["kind"], "description": s["description"],
                        "links": mine, "truth": "CREATIVE_JUDGMENT" if mine else "OBSERVATION",
                        "function": "UNKNOWN" if not mine else "LINKED"})
        return {"scene_ref": scene_ref, "elements": out, "truth": "DERIVED_VIEW" if out else "UNKNOWN"}

    # -- music intelligence (§4.27) ------------------------------------------------------------
    def cue(self, scene_ref, label, functions, evidence_id, provenance, theme=None, clearance="UNKNOWN",
            subjectivity=None, note=""):
        s = self.film.scene(scene_ref)
        if clearance not in CLEARANCE:
            raise EditorialMindError("unknown clearance state %r" % (clearance,))
        for fn in functions:
            if fn not in MUSIC_FUNCTIONS:
                raise EditorialMindError("unknown music function %r" % (fn,))
        if subjectivity is not None:
            self.universe.entity(subjectivity)
        self._need(evidence_id, provenance, "CUE_SOURCE_REQUIRED", scene_ref=scene_ref, label=label)
        cs = self._load("cues")
        cid = _id("cue")
        cs[cid] = {"cue_id": cid, "scene_ref": scene_ref, "screen_order": s["screen_order"], "label": label,
                   "functions": sorted(functions), "theme": theme, "clearance": clearance,
                   "clearance_evidence": [], "subjectivity": subjectivity, "evidence_ids": [evidence_id],
                   "provenance": provenance, "note": note, "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("cues", cs)
        self.film.node("MUSIC_CUE", cid)
        return dict(cs[cid])

    def set_clearance(self, cue_id, clearance, evidence_id, provenance):
        """TEMP ≠ CLEARED: CLEARED needs clearance evidence (a rights document id)."""
        if clearance not in CLEARANCE:
            raise EditorialMindError("unknown clearance state")
        cs = self._load("cues")
        if cue_id not in cs:
            raise EditorialMindError("unknown cue %s" % cue_id)
        if clearance == "CLEARED":
            if not evidence_id or not provenance:
                self._refuse(SourceRequired, "CLEARANCE_EVIDENCE_REQUIRED", cue_id=cue_id,
                             reason="TEMP ≠ CLEARED; clearance needs a rights document")
            cs[cue_id]["clearance_evidence"].append(evidence_id)
        cs[cue_id]["clearance"] = clearance
        self._save("cues", cs)
        return dict(cs[cue_id])

    def approve_cue(self, cue_id, approver, evidence_id, provenance):
        """Record an approval (screening note, review). Approvals never clear a cue."""
        if cue_id not in self._load("cues"):
            raise EditorialMindError("unknown cue %s" % cue_id)
        self._need(evidence_id, provenance, "CUE_APPROVAL_SOURCE_REQUIRED", cue_id=cue_id)
        aps = self._load("cue_approvals")
        aid = _id("cap")
        aps[aid] = {"approval_id": aid, "cue_id": cue_id, "approver": approver, "evidence_ids": [evidence_id],
                    "provenance": provenance, "recorded_at": _now()}
        self._save("cue_approvals", aps)
        return dict(aps[aid])

    def music_report(self, scene_ref=None, temp_love_threshold=2):
        cues = [c for c in self._load("cues").values() if scene_ref is None or c["scene_ref"] == scene_ref]
        aps = list(self._load("cue_approvals").values())
        rows = []
        for c in sorted(cues, key=lambda c: (c["screen_order"], c["recorded_at"])):
            n = sum(1 for a in aps if a["cue_id"] == c["cue_id"])
            flags = []
            if c["clearance"] == "TEMP" and n >= temp_love_threshold:
                flags.append("TEMP_LOVE_BIAS_RISK")
            if c["clearance"] != "CLEARED":
                flags.append("NOT_CLEARED")
            rows.append({"cue_id": c["cue_id"], "scene_ref": c["scene_ref"], "label": c["label"],
                         "functions": c["functions"], "theme": c["theme"], "clearance": c["clearance"],
                         "approvals": n, "flags": flags, "usable_as_final": c["clearance"] == "CLEARED",
                         "truth": "OBSERVATION"})
        return {"cues": rows, "truth": "DERIVED_VIEW" if rows else "UNKNOWN",
                "note": "TEMP ≠ CLEARED; approvals of a temp cue do not clear it and may signal temp-love"}

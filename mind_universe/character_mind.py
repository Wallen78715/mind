"""M2 — CHARACTER INTELLIGENCE (Founder §038-§044).

Everything here is DERIVED (MIND/<uid>/). It reads the Universe, the Knowledge
engine and the Film Mind; it writes none of them.

  Character Arc Engine        evidence-backed change across BELIEF · GOAL · BEHAVIOR ·
                              RELATIONSHIP · KNOWLEDGE · EMOTION · AGENCY; no
                              universal three-act template
  Motivation Engine           EXPLICIT · SUPPORTED_INFERENCE · POSSIBLE_INTERPRETATION ·
                              UNKNOWN (default)
  Agency Analyzer             CHOICE · REACTION · COERCION · EXTERNAL_FORCE · ACCIDENT ·
                              UNKNOWN; no universal agency score
  Relationship / Power        typed, evidence-backed observations between two
                              characters at a scene; never objective measurements
  Emotional Continuity Twin   structured emotional state per character per scene
                              {state, intensity_band, cause, evidence}; no single
                              scalar; transitions ask what changed / what caused it /
                              does previous support current
  Subtext Engine              divergence between spoken words and supported
                              goal/belief/behavior/relationship — interpretation
  Behavior-vs-Dialogue        contradictions between what is said and done —
                              may be intentional; surfaced, never judged

Laws: emotion is never invented without a source · interpretation never becomes
canon · motivation is never invented (UNKNOWN is the default) · relationship
inference never becomes fact · character knowledge is read from U2 only
(no contamination) · derived state is STALE once its source version changes.
"""
import time
import uuid

from .ownership import GovernedStore, validate_universe_id

ARC_DIMENSIONS = ("BELIEF", "GOAL", "BEHAVIOR", "RELATIONSHIP", "KNOWLEDGE", "EMOTION", "AGENCY")
MOTIVATION_CLASSES = ("EXPLICIT", "SUPPORTED_INFERENCE", "POSSIBLE_INTERPRETATION", "UNKNOWN")
AGENCY_CLASSES = ("CHOICE", "REACTION", "COERCION", "EXTERNAL_FORCE", "ACCIDENT", "UNKNOWN")
RELATION_DIMENSIONS = ("TRUST", "CONFLICT", "DEPENDENCE", "POWER", "KNOWLEDGE", "AFFECTION", "DISTANCE", "ALLIANCE")
RELATION_DIRECTIONS = ("UP", "DOWN", "STABLE", "UNKNOWN")
INTENSITY_BANDS = ("LOW", "MEDIUM", "HIGH", "UNKNOWN")
TRUTH_BY_MOTIVATION = {"EXPLICIT": "OBSERVATION", "SUPPORTED_INFERENCE": "INFERENCE",
                       "POSSIBLE_INTERPRETATION": "CREATIVE_JUDGMENT", "UNKNOWN": "UNKNOWN"}


class CharacterMindError(Exception):
    pass


class SourceRequired(CharacterMindError):
    pass


def _id(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:12])


def _now():
    return time.time()


class CharacterMind:
    FILES = {"arc": "arc_observations.json", "motivation": "motivations.json", "agency": "agency.json",
             "relations": "relationship_dynamics.json", "emotion": "emotional_states.json",
             "dialogue": "dialogue_lines.json", "subtext": "subtext.json"}

    def __init__(self, runtime_root, universe, knowledge, film, audit):
        self.universe = universe
        self.knowledge = knowledge
        self.film = film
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

    def _character(self, cid):
        e = self.universe.entity(cid)
        if e["kind"] != "CHARACTER":
            raise CharacterMindError("%s is not a CHARACTER" % cid)
        return e

    def _scene(self, ref):
        return self.film.scene(ref)

    def _need(self, evidence_id, provenance, event, **kw):
        if not evidence_id or not provenance:
            self._refuse(SourceRequired, event, **kw)
        return provenance.get("source_version") if isinstance(provenance, dict) else None

    # -- character arc ---------------------------------------------------------
    def observe(self, character_id, scene_ref, dimension, value, evidence_id, provenance, note=""):
        """An evidence-backed observation of a character on one arc dimension at a scene."""
        self._character(character_id)
        s = self._scene(scene_ref)
        if dimension not in ARC_DIMENSIONS:
            raise CharacterMindError("unknown arc dimension %r" % (dimension,))
        ver = self._need(evidence_id, provenance, "ARC_OBSERVATION_SOURCE_REQUIRED", character=character_id,
                         dimension=dimension)
        if dimension == "KNOWLEDGE":
            self._refuse(CharacterMindError, "KNOWLEDGE_DIMENSION_IS_READ_FROM_U2", character=character_id,
                         reason="character knowledge comes from the knowledge engine, never asserted here")
        arc = self._load("arc")
        oid = _id("arc")
        arc[oid] = {"obs_id": oid, "character": character_id, "scene_ref": scene_ref,
                    "screen_order": s["screen_order"], "story_time": s["story_time"], "dimension": dimension,
                    "value": value, "evidence_ids": [evidence_id], "provenance": provenance, "source_version": ver,
                    "note": note, "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("arc", arc)
        return dict(arc[oid])

    def arc(self, character_id, dimensions=ARC_DIMENSIONS, propositions=()):
        """Evidence-backed change per dimension in screen order. KNOWLEDGE is
        derived from U2 for the given propositions. No template is imposed."""
        self._character(character_id)
        obs = sorted((o for o in self._load("arc").values() if o["character"] == character_id),
                     key=lambda o: o["screen_order"])
        out = {"character": character_id, "dimensions": {}, "truth": "DERIVED_VIEW", "template": None,
               "note": "changes are listed where consecutive evidence differs; no universal arc shape is assumed"}
        for d in dimensions:
            if d == "KNOWLEDGE":
                continue
            seq = [o for o in obs if o["dimension"] == d]
            changes = []
            for a, b in zip(seq, seq[1:]):
                if a["value"] != b["value"]:
                    changes.append({"from": a["value"], "to": b["value"], "from_scene": a["scene_ref"],
                                    "to_scene": b["scene_ref"], "evidence": a["evidence_ids"] + b["evidence_ids"]})
            out["dimensions"][d] = {"observations": len(seq), "changes": changes,
                                    "truth": "OBSERVATION" if seq else "UNKNOWN"}
        if "KNOWLEDGE" in dimensions:
            kchanges = []
            scenes = sorted(self.film._load("scenes").values(), key=lambda s: s["screen_order"])
            for p in propositions:
                prev = None
                for sc in scenes:
                    if sc["story_time"] is None:
                        continue
                    st = self.knowledge.state_of(character_id, p, sc["story_time"], sc["branch"])["state"]
                    if prev is not None and st != prev:
                        kchanges.append({"proposition": p, "from": prev, "to": st, "at_scene": sc["scene_ref"]})
                    prev = st
            out["dimensions"]["KNOWLEDGE"] = {"changes": kchanges, "truth": "OBSERVATION" if propositions else "UNKNOWN",
                                              "source": "U2 knowledge engine"}
        return out

    # -- motivation -------------------------------------------------------------
    def assert_motivation(self, character_id, scene_ref, action, motive, klass, evidence_id, provenance, note=""):
        self._character(character_id)
        s = self._scene(scene_ref)
        if klass not in MOTIVATION_CLASSES:
            raise CharacterMindError("unknown motivation class %r" % (klass,))
        if klass != "UNKNOWN":
            self._need(evidence_id, provenance, "MOTIVATION_INVENTION_REFUSED", character=character_id, action=action)
        if klass == "EXPLICIT" and not note:
            self._refuse(SourceRequired, "EXPLICIT_MOTIVE_NEEDS_QUOTE", character=character_id, action=action,
                         reason="EXPLICIT requires the stated line/action reference in note")
        ms = self._load("motivation")
        mid = _id("mot")
        ms[mid] = {"motivation_id": mid, "character": character_id, "scene_ref": scene_ref,
                   "screen_order": s["screen_order"], "action": action, "motive": motive if klass != "UNKNOWN" else None,
                   "class": klass, "evidence_ids": [evidence_id] if evidence_id else [], "provenance": provenance,
                   "note": note, "truth": TRUTH_BY_MOTIVATION[klass], "recorded_at": _now()}
        self._save("motivation", ms)
        return dict(ms[mid])

    def why(self, character_id, scene_ref, action):
        """Why does the character do this? Strongest supported answer; UNKNOWN by default."""
        hits = [m for m in self._load("motivation").values()
                if m["character"] == character_id and m["scene_ref"] == scene_ref and m["action"] == action]
        if not hits:
            return {"character": character_id, "scene_ref": scene_ref, "action": action, "class": "UNKNOWN",
                    "motive": None, "truth": "UNKNOWN", "candidates": [],
                    "note": "no supported motive; the engine does not invent one"}
        order = {k: i for i, k in enumerate(MOTIVATION_CLASSES)}
        hits.sort(key=lambda m: order[m["class"]])
        best = hits[0]
        return {"character": character_id, "scene_ref": scene_ref, "action": action, "class": best["class"],
                "motive": best["motive"], "truth": best["truth"], "evidence": best["evidence_ids"],
                "candidates": [{"motive": m["motive"], "class": m["class"], "truth": m["truth"]} for m in hits]}

    # -- agency ---------------------------------------------------------------------
    def analyze_agency(self, character_id, scene_ref, outcome, klass, evidence_id, provenance, actor=None, note=""):
        self._character(character_id)
        s = self._scene(scene_ref)
        if klass not in AGENCY_CLASSES:
            raise CharacterMindError("unknown agency class %r" % (klass,))
        if klass != "UNKNOWN":
            self._need(evidence_id, provenance, "AGENCY_SOURCE_REQUIRED", character=character_id, outcome=outcome)
        if actor is not None:
            self._character(actor)
        ag = self._load("agency")
        aid = _id("agy")
        ag[aid] = {"agency_id": aid, "character": character_id, "scene_ref": scene_ref, "screen_order": s["screen_order"],
                   "outcome": outcome, "class": klass, "by": actor, "evidence_ids": [evidence_id] if evidence_id else [],
                   "provenance": provenance, "note": note, "truth": "INFERENCE" if klass != "UNKNOWN" else "UNKNOWN",
                   "recorded_at": _now()}
        self._save("agency", ag)
        return dict(ag[aid])

    def agency_profile(self, character_id):
        rows = sorted((a for a in self._load("agency").values() if a["character"] == character_id),
                      key=lambda a: a["screen_order"])
        counts = {k: sum(1 for r in rows if r["class"] == k) for k in AGENCY_CLASSES}
        return {"character": character_id, "outcomes": rows, "counts": counts, "score": None,
                "truth": "DERIVED_VIEW" if rows else "UNKNOWN",
                "note": "counts of classified outcomes; no universal agency score"}

    # -- relationship / power dynamics ------------------------------------------------
    def observe_relationship(self, a, b, scene_ref, dimension, direction, evidence_id, provenance, note=""):
        self._character(a); self._character(b)
        if a == b:
            raise CharacterMindError("a relationship needs two characters")
        s = self._scene(scene_ref)
        if dimension not in RELATION_DIMENSIONS or direction not in RELATION_DIRECTIONS:
            raise CharacterMindError("unknown relationship dimension/direction")
        ver = self._need(evidence_id, provenance, "RELATIONSHIP_SOURCE_REQUIRED", a=a, b=b, dimension=dimension)
        rs = self._load("relations")
        rid = _id("rdy")
        rs[rid] = {"rel_id": rid, "a": a, "b": b, "scene_ref": scene_ref, "screen_order": s["screen_order"],
                   "dimension": dimension, "direction": direction, "evidence_ids": [evidence_id],
                   "provenance": provenance, "source_version": ver, "note": note, "truth": "OBSERVATION",
                   "recorded_at": _now()}
        self._save("relations", rs)
        return dict(rs[rid])

    def relationship(self, a, b):
        rows = sorted((r for r in self._load("relations").values() if {r["a"], r["b"]} == {a, b}),
                      key=lambda r: r["screen_order"])
        by_dim = {}
        for r in rows:
            by_dim.setdefault(r["dimension"], []).append({"scene_ref": r["scene_ref"], "direction": r["direction"],
                                                           "evidence": r["evidence_ids"], "note": r["note"]})
        return {"a": a, "b": b, "dimensions": by_dim, "measurement": None, "truth": "DERIVED_VIEW" if rows else "UNKNOWN",
                "note": "evidence-backed directional observations; subjective states are not measurements"}

    def power(self, a, b, scene_ref):
        """Who has situational leverage at a scene and why — evidence visible."""
        s = self._scene(scene_ref)
        rows = [r for r in self._load("relations").values() if {r["a"], r["b"]} == {a, b}
                and r["dimension"] == "POWER" and r["screen_order"] <= s["screen_order"]]
        if not rows:
            return {"a": a, "b": b, "scene_ref": scene_ref, "leverage": "UNKNOWN", "truth": "UNKNOWN", "evidence": []}
        last = max(rows, key=lambda r: r["screen_order"])
        holder = last["a"] if last["direction"] == "UP" else (last["b"] if last["direction"] == "DOWN" else "BALANCED")
        return {"a": a, "b": b, "scene_ref": scene_ref, "leverage": holder, "basis_scene": last["scene_ref"],
                "evidence": last["evidence_ids"], "note": last["note"], "truth": "INFERENCE"}

    # -- emotional continuity twin --------------------------------------------------------
    def emotional_state(self, character_id, scene_ref, state, intensity_band, cause, evidence_id, provenance, note="",
                        cause_proposition=None):
        self._character(character_id)
        s = self._scene(scene_ref)
        if intensity_band not in INTENSITY_BANDS:
            raise CharacterMindError("intensity must be a band (LOW/MEDIUM/HIGH/UNKNOWN), never a scalar")
        if isinstance(state, (int, float)) and not isinstance(state, bool):
            self._refuse(CharacterMindError, "EMOTION_SCALAR_REFUSED", character=character_id,
                         reason="emotion is a structured state, not a number")
        ver = self._need(evidence_id, provenance, "EMOTION_INVENTED_WITHOUT_SOURCE", character=character_id,
                         scene_ref=scene_ref)
        es = self._load("emotion")
        eid = _id("emo")
        es[eid] = {"emotion_id": eid, "character": character_id, "scene_ref": scene_ref, "screen_order": s["screen_order"],
                   "story_time": s["story_time"], "state": state, "intensity_band": intensity_band, "cause": cause,
                   "cause_proposition": cause_proposition,
                   "evidence_ids": [evidence_id], "provenance": provenance, "source_version": ver, "note": note,
                   "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("emotion", es)
        return dict(es[eid])

    def emotional_continuity(self, character_id, current_source_versions=None):
        """Transitions in STORY order: what changed, what caused it, evidence,
        whether the previous state supports the current one (structured, no
        scalar), and staleness against current source versions."""
        rows = [e for e in self._load("emotion").values() if e["character"] == character_id]
        # MU-REHEARSAL-02 finding: same staleness class as says_vs_knows — emotional_state() snapshots story_time
        # at record time, which is always None on the ONLY supported ingest-then-anchor path. Resolve live.
        live_time = {e["emotion_id"]: self.film.scene(e["scene_ref"])["story_time"] for e in rows}
        placed = sorted((e for e in rows if live_time[e["emotion_id"]] is not None), key=lambda e: (live_time[e["emotion_id"]], e["screen_order"]))
        unplaced = [e["scene_ref"] for e in rows if live_time[e["emotion_id"]] is None]
        out = {"character": character_id, "transitions": [], "unplaced_scenes": unplaced, "stale": [],
               "truth": "DERIVED_VIEW" if rows else "UNKNOWN", "scalar": None}
        for a, b in zip(placed, placed[1:]):
            supported = a["state"] == b["state"] or bool(b["cause"])
            out["transitions"].append({"from_scene": a["scene_ref"], "to_scene": b["scene_ref"],
                                       "what_changed": None if a["state"] == b["state"] and a["intensity_band"] == b["intensity_band"]
                                       else {"state": [a["state"], b["state"]], "intensity": [a["intensity_band"], b["intensity_band"]]},
                                       "what_caused_it": b["cause"] or "UNKNOWN", "evidence": b["evidence_ids"],
                                       "previous_supports_current": supported,
                                       "truth": "INFERENCE" if supported else "HYPOTHESIS"})
        if current_source_versions:
            for e in rows:
                src = e["provenance"].get("source_id") if isinstance(e["provenance"], dict) else None
                cur = current_source_versions.get(src)
                if cur is not None and cur != e["source_version"]:
                    out["stale"].append({"emotion_id": e["emotion_id"], "scene_ref": e["scene_ref"],
                                         "recorded_version": e["source_version"], "current_version": cur,
                                         "truth": "STALE"})
        return out

    # -- dialogue, subtext, behavior-vs-dialogue -------------------------------------------
    def record_line(self, character_id, scene_ref, text, evidence_id, provenance, addressed_to=None, claims=()):
        self._character(character_id)
        s = self._scene(scene_ref)
        self._need(evidence_id, provenance, "LINE_SOURCE_REQUIRED", character=character_id)
        if addressed_to is not None:
            self._character(addressed_to)
        lid = _id("lin")
        rec = {"line_id": lid, "character": character_id, "scene_ref": scene_ref, "screen_order": s["screen_order"],
               "story_time": s["story_time"], "text": text, "addressed_to": addressed_to, "claims": list(claims),
               "evidence_ids": [evidence_id], "provenance": provenance, "truth": "OBSERVATION", "recorded_at": _now()}
        if self.store.bulk_active():
            self.store.put_record(self.FILES["dialogue"], lid, rec)    # MIND-ULTRA-01: one durable append, no whole-document rewrite
            return dict(rec)
        ls = self._load("dialogue")
        ls[lid] = rec
        self._save("dialogue", ls)
        return dict(ls[lid])

    def record_claim(self, line_id, proposition, evidence_id, provenance):
        """Record that an EXISTING line asserts `proposition` (MU-CLAIM-01).

        Why this exists: `record_line(claims=...)` can only tag a line as it is created, and ingestion cannot
        populate claims — a Fountain parser reads words, not claims. So every ingested line had an empty
        `claims` list forever, and MIND's dialogue-integrity analysis (CONSISTENT / SINCERE_BUT_FALSE /
        POSSIBLE_LIE_OR_ERROR) could never fire on a real screenplay. This is the missing link.

        What a line CLAIMS is a reading of the text, so it carries evidence and provenance like any other
        recorded observation, and duplicates are refused rather than silently stacked. MIND does not infer the
        claim itself — a human records it here, or a future provider proposes it; either way the engine judges
        the result, never the claim."""
        lines = self._load("dialogue")
        if line_id not in lines:
            raise CharacterMindError("unknown line %s" % line_id)
        self._need(evidence_id, provenance, "CLAIM_SOURCE_REQUIRED", line_id=line_id)
        line = lines[line_id]
        key = self.knowledge._pkey(proposition) if hasattr(self, "knowledge") else None
        for existing in line.get("claims") or []:
            if existing == proposition:
                raise CharacterMindError("that claim is already recorded for line %s" % line_id)
        line.setdefault("claims", []).append(dict(proposition))
        line.setdefault("claim_evidence", []).append({"evidence_id": evidence_id, "provenance": provenance})
        self._save("dialogue", lines)
        return dict(line)

    def assert_subtext(self, line_id, intended_meaning, basis, evidence_id, provenance, canonical=False):
        """Subtext usually remains interpretation. `canonical=True` is refused here:
        canon subtext would need the authority pathway, not this engine."""
        if canonical:
            self._refuse(CharacterMindError, "SUBTEXT_CANON_REFUSED", line_id=line_id,
                         reason="interpretation never becomes canon through the Mind")
        if line_id not in self._load("dialogue"):
            raise CharacterMindError("unknown line %s" % line_id)
        if basis not in ("GOAL", "BELIEF", "BEHAVIOR", "RELATIONSHIP", "CONTEXT"):
            raise CharacterMindError("subtext basis must be GOAL/BELIEF/BEHAVIOR/RELATIONSHIP/CONTEXT")
        self._need(evidence_id, provenance, "SUBTEXT_SOURCE_REQUIRED", line_id=line_id)
        st = self._load("subtext")
        sid = _id("sub")
        st[sid] = {"subtext_id": sid, "line_id": line_id, "intended_meaning": intended_meaning, "basis": basis,
                   "evidence_ids": [evidence_id], "provenance": provenance, "truth": "CREATIVE_JUDGMENT",
                   "recorded_at": _now()}
        self._save("subtext", st)
        return dict(st[sid])

    def says_vs_knows(self, line_id, proposition_claimed):
        """Does the speaker hold what they assert? Reads U2 only — surfaces a
        possible lie / false belief / consistent statement. Contradiction may be
        intentional; nothing is judged."""
        line = self._load("dialogue").get(line_id)
        if line is None:
            raise CharacterMindError("unknown line %s" % line_id)
        # MU-REHEARSAL-02 finding: a dialogue line's story_time was snapshotted at record_line() time and
        # never refreshed — the ONLY supported ingestion path (ingest, THEN anchor) always records lines
        # while their scene is still unanchored, so this read used to see a permanently stale None even
        # after the scene was correctly anchored. Resolve it LIVE from the scene instead.
        scene_story_time = self.film.scene(line["scene_ref"])["story_time"]
        if scene_story_time is None:
            return {"line_id": line_id, "verdict": "UNKNOWN", "truth": "UNKNOWN", "note": "scene story time unknown"}
        st = self.knowledge.state_of(line["character"], proposition_claimed, scene_story_time)["state"]
        world = self.knowledge.world_truth(proposition_claimed, scene_story_time)
        if st in ("KNOWS", "BELIEVES"):
            verdict = "CONSISTENT"
        elif st == "FALSE_BELIEF":
            verdict = "SINCERE_BUT_FALSE"
        elif world["status"] == "KNOWN" and not world["agrees"]:
            verdict = "POSSIBLE_LIE_OR_ERROR"
        else:
            verdict = "UNSUPPORTED_CLAIM"
        return {"line_id": line_id, "character": line["character"], "claimed": proposition_claimed,
                "speaker_state": st, "world": world["status"], "verdict": verdict, "truth": "INFERENCE",
                "note": "contradiction may be intentional; this is analysis, not judgment"}

    def behavior_vs_dialogue(self, character_id):
        """Lines vs BEHAVIOR observations in the same scene: surfaces divergences."""
        lines = [l for l in self._load("dialogue").values() if l["character"] == character_id]
        beh = [o for o in self._load("arc").values() if o["character"] == character_id and o["dimension"] == "BEHAVIOR"]
        out = []
        for l in lines:
            same = [o for o in beh if o["scene_ref"] == l["scene_ref"]]
            for o in same:
                out.append({"scene_ref": l["scene_ref"], "says": l["text"], "does": o["value"],
                            "evidence": l["evidence_ids"] + o["evidence_ids"], "truth": "OBSERVATION",
                            "divergence": "POSSIBLE" if o.get("note") == "contradicts_dialogue" else "UNCLASSIFIED",
                            "note": "may be intentional"})
        return {"character": character_id, "pairs": out, "truth": "DERIVED_VIEW" if out else "UNKNOWN"}

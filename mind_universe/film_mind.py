"""M1 — CINEMATIC MIND, LAYER I: FILM CAUSAL GRAPH · SCENE PURPOSE · AUDIENCE
QUESTIONS · INFORMATION FLOW · SETUP/PAYOFF · REVEALS · DRAMATIC IRONY
(Founder §030-§037).

Ownership: everything here is DERIVED (MIND/<uid>/). Scenes are mirrored from a
source (screenplay provenance) and marked as such — scene canon belongs to
Hollywood Zero, which is NOT CONNECTED; nothing here claims to own it. The
Mind reads the Universe and the Knowledge engine and never writes either.

Two clocks, never collapsed:
  STORY time   — when things happen in the world; characters know by story time
  SCREEN order — when the audience sees scenes; the audience knows by screen order

Laws: audience ≠ character · setup/payoff intentionality is never manufactured
(marks need evidence; orphan analysis is CREATIVE_JUDGMENT) · no future reveal
leakage (audience state at scene N counts only scenes ≤ N) · dependencies need
evidence (false causality refused) · analysis is INFERENCE/CREATIVE_JUDGMENT,
never FACT/CANON.
"""
import time
import uuid

from .ownership import GovernedStore, validate_universe_id
from .universe import UnknownEntity

SCENE_PURPOSES = ("PLOT", "CHARACTER", "RELATIONSHIP", "REVEAL", "WORLD", "SETUP", "PAYOFF",
                  "TENSION", "THEME", "SPECTACLE", "TRANSITION")
QUESTION_STATES = ("OPEN", "PARTIALLY_ANSWERED", "ANSWERED", "INTENTIONALLY_UNRESOLVED", "ABANDONED", "UNKNOWN")
SETUP_ROLES = ("SETUP", "DEVELOPMENT", "REMINDER", "PAYOFF")
DEP_KINDS = ("DEPENDS_ON", "ESTABLISHES", "PAYS_OFF", "REVEALS", "MOTIVATES", "REQUIRES_ASSET",
             "CONTINUITY", "EDIT_DEPENDENCY", "MUSIC_DEPENDENCY", "PRODUCTION_IMPLICATION")
NODE_KINDS = ("SCENE", "WORLD_FACT", "STORY_EVENT", "CHARACTER_STATE", "AUDIENCE_KNOWLEDGE",
              "CREATIVE_DECISION", "SHOT", "ASSET", "SOUND_ELEMENT", "MUSIC_CUE")


class FilmMindError(Exception):
    pass


class EvidenceRequired(FilmMindError):
    pass


def _id(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:12])


def _live_order_key(sc):
    """MIND-ULTRA-01: what register_scene's uniqueness rule compares -- (branch, screen order) of a LIVE scene."""
    if sc.get("retired") or not isinstance(sc.get("branch"), str) or not isinstance(sc.get("screen_order"), (int, float)):
        return None
    return (sc["branch"], sc["screen_order"])


def _now():
    return time.time()


class FilmMind:
    FILES = {"scenes": "scenes.json", "nodes": "graph_nodes.json", "deps": "graph_deps.json",
             "purposes": "scene_purposes.json", "questions": "audience_questions.json",
             "marks": "setup_payoff.json", "audience": "audience_by_screen.json"}
    CANONICAL_OWNER_NOTE = "scene canon is owned by HOLLYWOOD ZERO (NOT CONNECTED); mirrored from source, not owned here"

    def __init__(self, runtime_root, universe, knowledge, audit):
        self.universe = universe
        self.knowledge = knowledge
        self.universe_id = validate_universe_id(universe.universe_id)
        self.audit = audit
        self.store = GovernedStore(runtime_root, "MIND", self.universe_id, audit)

    def _load(self, k):
        data = self.store.read_json(self.FILES[k], {})
        if k == "scenes":
            # every engine reads scenes through here: retired (superseded-draft) scenes are never mixed in
            return {ref: sc for ref, sc in data.items() if not sc.get("retired")}
        return data

    def _load_all_scenes(self):
        return self.store.read_json(self.FILES["scenes"], {})

    def _save(self, k, d):
        self.store.write_json(self.FILES[k], d)

    def _refuse(self, exc, event, **kw):
        self.audit.append({"event": event, "universe_id": self.universe_id, **kw})
        raise exc("%s: %s" % (event, kw))

    # -- scenes (mirrored, not owned) ------------------------------------------
    def register_scene(self, scene_ref, screen_order, story_time, provenance, characters=(), events=(),
                       branch="main", heading=None):
        if not provenance:
            self._refuse(EvidenceRequired, "SCENE_PROVENANCE_REQUIRED", scene_ref=scene_ref)
        for c in characters:
            self.universe.entity(c)
        for e in events:
            if e not in self.universe._load("events"):
                raise FilmMindError("unknown event %s" % e)
        rec = {"scene_ref": scene_ref, "screen_order": int(screen_order),
               "story_time": None if story_time is None else float(story_time),
               "characters": sorted(characters), "events": sorted(events), "provenance": provenance,
               "heading": heading, "branch": branch, "truth": "OBSERVATION", "ownership": self.CANONICAL_OWNER_NOTE,
               "recorded_at": _now()}

        if self.store.bulk_active() and isinstance(branch, str) and isinstance(screen_order, (int, float)):
            # MIND-ULTRA-01: the same two checks, in the same order, with the same messages, under the same lock --
            # answered from a derived index and written as two durable appends instead of two whole-document rewrites
            with self.store.locked():
                if (branch, screen_order) in self.store.derived_index(self.FILES["scenes"], "live-order", _live_order_key):
                    raise FilmMindError("screen_order %s already used on branch %s" % (screen_order, branch))
                if self.store.has_record(self.FILES["scenes"], scene_ref):
                    raise FilmMindError("scene ref %s already exists" % scene_ref)
                self.store.put_record(self.FILES["scenes"], scene_ref, rec)
                self.store.put_record(self.FILES["nodes"], "SCENE:" + scene_ref,
                                      {"node_id": "SCENE:" + scene_ref, "kind": "SCENE", "ref": scene_ref, "truth": "OBSERVATION"})
            return dict(rec)

        def _register(scenes):
            live = {ref: sc for ref, sc in scenes.items() if not sc.get("retired")}
            if any(s["screen_order"] == screen_order and s["branch"] == branch for s in live.values()):
                raise FilmMindError("screen_order %s already used on branch %s" % (screen_order, branch))
            if scene_ref in scenes:
                raise FilmMindError("scene ref %s already exists" % scene_ref)
            scenes[scene_ref] = rec
            return dict(rec)
        # uniqueness (screen order per branch, scene ref) is checked and written under the namespace lock
        out = self.store.mutate(self.FILES["scenes"], _register)

        def _node(nodes):
            nodes["SCENE:" + scene_ref] = {"node_id": "SCENE:" + scene_ref, "kind": "SCENE", "ref": scene_ref, "truth": "OBSERVATION"}
        self.store.mutate(self.FILES["nodes"], _node)
        return out

    def scene(self, scene_ref):
        if self.store.bulk_active():                        # MIND-ULTRA-01: one record, not the whole document
            s = self.store.get_record(self.FILES["scenes"], scene_ref)
            if s is None:
                raise FilmMindError("unknown scene %s" % scene_ref)
            if s.get("retired"):
                raise FilmMindError("scene %s is RETIRED (superseded draft); derived records that cite it are stale" % scene_ref)
            return s
        s = self._load("scenes").get(scene_ref)
        if s is None:
            if scene_ref in self._load_all_scenes():
                raise FilmMindError("scene %s is RETIRED (superseded draft); derived records that cite it are stale" % scene_ref)
            raise FilmMindError("unknown scene %s" % scene_ref)
        return dict(s)

    def retire_scenes(self, source_id, source_version, new_version, evidence_id):
        """Retire every live scene mirrored from (source_id, source_version): the record
        is kept under `<ref>@<version12>` with retired=True. Nothing else is touched;
        records citing the old refs become STALE through their own provenance."""
        if not evidence_id:
            self._refuse(EvidenceRequired, "SCENE_RETIREMENT_EVIDENCE_REQUIRED", source_id=source_id)
        data = self._load_all_scenes()
        retired = []
        for ref, sc in list(data.items()):
            pv = sc.get("provenance") or {}
            if sc.get("retired") or pv.get("source_id") != source_id or pv.get("source_version") != source_version:
                continue
            new_key = "%s@%s" % (ref, source_version[:12])
            sc = dict(sc, retired=True, retired_at=_now(), superseded_by_version=new_version, original_ref=ref,
                      retirement_evidence=evidence_id, truth="STALE")
            del data[ref]
            data[new_key] = sc
            retired.append(ref)
        self._save("scenes", data)
        nodes = self._load("nodes")
        for ref in retired:
            nodes.pop("SCENE:" + ref, None)
        self._save("nodes", nodes)
        self.audit.append({"event": "SCENES_RETIRED", "universe_id": self.universe_id, "source_id": source_id,
                           "from_version": source_version, "to_version": new_version, "count": len(retired)})
        return {"retired": sorted(retired), "count": len(retired), "truth": "OBSERVATION"}

    def anchor_story_time(self, scene_ref, story_time, evidence_id, provenance, reason="", supersede=False):
        """Place a scene on the STORY clock from evidence (a source or a founder
        statement id as evidence). An ingested scene starts UNKNOWN; anchoring
        never happens without evidence and never silently overwrites an anchor."""
        s = self._load("scenes")
        if scene_ref not in s:
            raise FilmMindError("unknown scene %s" % scene_ref)
        if story_time is None or isinstance(story_time, bool) or not isinstance(story_time, (int, float)):
            raise FilmMindError("story_time must be numeric story time")
        if not evidence_id or not provenance:
            self._refuse(EvidenceRequired, "STORY_TIME_ANCHOR_EVIDENCE_REQUIRED", scene_ref=scene_ref)
        prev = s[scene_ref]["story_time"]
        if prev is not None and not supersede:
            self._refuse(FilmMindError, "STORY_TIME_ANCHOR_OVERWRITE_REFUSED", scene_ref=scene_ref,
                         previous=prev, proposed=story_time, reason="anchors are superseded explicitly, never overwritten")
        hist = s[scene_ref].setdefault("story_time_history", [])
        hist.append({"from": prev, "to": float(story_time), "evidence_id": evidence_id, "provenance": provenance,
                     "reason": reason, "at": _now()})
        s[scene_ref]["story_time"] = float(story_time)
        self._save("scenes", s)
        self.audit.append({"event": "STORY_TIME_ANCHORED", "universe_id": self.universe_id, "scene_ref": scene_ref,
                           "from": prev, "to": float(story_time), "evidence_id": evidence_id})
        return dict(s[scene_ref])

    # -- audience by SCREEN order ---------------------------------------------------
    def audience_learns(self, proposition, scene_ref, provenance):
        s = self.scene(scene_ref)
        aud = self._load("audience")
        rec = {"aud_id": _id("aud"), "proposition": proposition, "scene_ref": scene_ref,
               "screen_order": s["screen_order"], "provenance": provenance, "truth": "OBSERVATION",
               "ledger": "AUDIENCE_BELIEF", "recorded_at": _now()}
        aud[rec["aud_id"]] = rec
        self._save("audience", aud)
        return dict(rec)

    def audience_knows_at_scene(self, proposition, scene_ref):
        """Audience state when scene_ref plays: only scenes with screen_order <=
        this scene count. A later reveal never leaks backwards."""
        s = self.scene(scene_ref)
        key = self.knowledge._pkey(proposition)
        basis = [a["aud_id"] for a in self._load("audience").values()
                 if self.knowledge._pkey(a["proposition"]) == key and a["screen_order"] <= s["screen_order"]]
        return {"proposition": proposition, "scene_ref": scene_ref, "screen_order": s["screen_order"],
                "state": "KNOWS" if basis else "DOES_NOT_KNOW", "basis": basis, "ledger": "AUDIENCE_BELIEF"}

    # -- film causal graph ----------------------------------------------------------
    def node(self, kind, ref, truth="OBSERVATION"):
        if kind not in NODE_KINDS:
            raise FilmMindError("unknown node kind %r" % (kind,))
        if truth in ("FACT", "CANON"):
            self._refuse(FilmMindError, "DERIVED_NODE_CANNOT_BE_CANON", kind=kind, ref=ref)
        nodes = self._load("nodes")
        nid = "%s:%s" % (kind, ref)
        if nid not in nodes:
            if kind == "WORLD_FACT":
                self.universe.fact(ref)
            elif kind == "STORY_EVENT" and ref not in self.universe._load("events"):
                raise FilmMindError("unknown event %s" % ref)
            elif kind == "SCENE":
                self.scene(ref)
            nodes[nid] = {"node_id": nid, "kind": kind, "ref": ref, "truth": truth}
            self._save("nodes", nodes)
        return dict(nodes[nid])

    def depend(self, src_node, dst_node, kind, evidence_id, provenance, truth="INFERENCE", note=""):
        """dst depends on src (src → dst). Evidence required: adjacency is not dependency."""
        if kind not in DEP_KINDS:
            raise FilmMindError("unknown dependency kind %r" % (kind,))
        if truth not in ("INFERENCE", "HYPOTHESIS", "OBSERVATION", "CREATIVE_JUDGMENT"):
            self._refuse(FilmMindError, "DEPENDENCY_CANNOT_BE_CANON", kind=kind)
        if not evidence_id or not provenance:
            self._refuse(EvidenceRequired, "FALSE_DEPENDENCY_REFUSED", src=src_node, dst=dst_node, kind=kind)
        nodes = self._load("nodes")
        for n in (src_node, dst_node):
            if n not in nodes:
                raise FilmMindError("unknown node %s (create it with node())" % n)
        if src_node == dst_node:
            raise FilmMindError("a node cannot depend on itself")
        deps = self._load("deps")
        did = _id("dep")
        deps[did] = {"dep_id": did, "src": src_node, "dst": dst_node, "kind": kind, "evidence_ids": [evidence_id],
                     "provenance": provenance, "truth": truth, "note": note, "recorded_at": _now()}
        self._save("deps", deps)
        return dict(deps[did])

    def what_breaks_if_removed(self, node_id, max_hops=6):
        """Downstream dependents of a node: 'What breaks if I remove Scene 12?'"""
        deps = self._load("deps")
        seen, frontier, out = {node_id}, [(node_id, 0)], []
        while frontier:
            cur, d = frontier.pop(0)
            if d >= max_hops:
                continue
            for dep in deps.values():
                if dep["src"] == cur and dep["dst"] not in seen:
                    seen.add(dep["dst"])
                    out.append({"node": dep["dst"], "via": dep["dep_id"], "kind": dep["kind"], "hops": d + 1,
                                "truth": dep["truth"], "evidence": dep["evidence_ids"]})
                    frontier.append((dep["dst"], d + 1))
        return {"removed": node_id, "breaks": out, "count": len(out), "truth": "DERIVED_VIEW",
                "note": "dependents reachable through evidence-backed edges only; nothing is deleted"}

    def why_required(self, node_id, max_hops=6):
        """Upstream: 'Why is this required?' — what establishes/motivates it."""
        deps = self._load("deps")
        seen, frontier, out = {node_id}, [(node_id, 0)], []
        while frontier:
            cur, d = frontier.pop(0)
            if d >= max_hops:
                continue
            for dep in deps.values():
                if dep["dst"] == cur and dep["src"] not in seen:
                    seen.add(dep["src"])
                    out.append({"node": dep["src"], "via": dep["dep_id"], "kind": dep["kind"], "hops": d + 1,
                                "truth": dep["truth"], "evidence": dep["evidence_ids"]})
                    frontier.append((dep["src"], d + 1))
        return {"node": node_id, "required_by": out, "truth": "DERIVED_VIEW"}

    # -- scene purpose --------------------------------------------------------------
    def assert_purpose(self, scene_ref, purpose, evidence_id, provenance, note=""):
        self.scene(scene_ref)
        if purpose not in SCENE_PURPOSES:
            raise FilmMindError("unknown purpose %r" % (purpose,))
        if not evidence_id or not provenance:
            self._refuse(EvidenceRequired, "PURPOSE_EVIDENCE_REQUIRED", scene_ref=scene_ref, purpose=purpose)
        ps = self._load("purposes")
        pid = _id("pur")
        ps[pid] = {"purpose_id": pid, "scene_ref": scene_ref, "purpose": purpose, "evidence_ids": [evidence_id],
                   "provenance": provenance, "note": note, "truth": "CREATIVE_JUDGMENT", "recorded_at": _now()}
        self._save("purposes", ps)
        return dict(ps[pid])

    def purposes_of(self, scene_ref):
        ps = [p for p in self._load("purposes").values() if p["scene_ref"] == scene_ref]
        return {"scene_ref": scene_ref, "purposes": sorted({p["purpose"] for p in ps}), "items": ps,
                "truth": "CREATIVE_JUDGMENT" if ps else "UNKNOWN", "score": None,
                "note": "multiple purposes allowed; no formulaic scoring"}

    # -- audience questions (by screen order) ----------------------------------------
    def open_question(self, text, scene_ref, provenance):
        s = self.scene(scene_ref)
        qs = self._load("questions")
        qid = _id("aq")
        qs[qid] = {"question_id": qid, "text": text, "opened_scene": scene_ref, "opened_order": s["screen_order"],
                   "provenance": provenance, "events": [], "truth": "INFERENCE", "recorded_at": _now()}
        self._save("questions", qs)
        return dict(qs[qid])

    def question_event(self, question_id, scene_ref, state, evidence_id, provenance):
        if state not in ("PARTIALLY_ANSWERED", "ANSWERED", "INTENTIONALLY_UNRESOLVED", "ABANDONED"):
            raise FilmMindError("question events are PARTIALLY_ANSWERED/ANSWERED/INTENTIONALLY_UNRESOLVED/ABANDONED")
        s = self.scene(scene_ref)
        if not evidence_id or not provenance:
            self._refuse(EvidenceRequired, "QUESTION_EVIDENCE_REQUIRED", question_id=question_id, state=state)
        qs = self._load("questions")
        q = qs.get(question_id)
        if q is None:
            raise FilmMindError("unknown question %s" % question_id)
        if s["screen_order"] < q["opened_order"]:
            self._refuse(FilmMindError, "QUESTION_ANSWERED_BEFORE_OPENED", question_id=question_id, scene_ref=scene_ref)
        q["events"].append({"scene_ref": scene_ref, "screen_order": s["screen_order"], "state": state,
                            "evidence_ids": [evidence_id], "provenance": provenance})
        self._save("questions", qs)
        return dict(q)

    def question_state(self, question_id, at_scene_ref):
        """State of a question when at_scene_ref plays (screen order; no future leak)."""
        s = self.scene(at_scene_ref)
        q = self._load("questions").get(question_id)
        if q is None:
            raise FilmMindError("unknown question %s" % question_id)
        if s["screen_order"] < q["opened_order"]:
            return {"question_id": question_id, "at": at_scene_ref, "state": "UNKNOWN",
                    "note": "question not yet raised at this scene", "truth": "INFERENCE"}
        evs = sorted((e for e in q["events"] if e["screen_order"] <= s["screen_order"]), key=lambda e: e["screen_order"])
        state = evs[-1]["state"] if evs else "OPEN"
        return {"question_id": question_id, "at": at_scene_ref, "state": state, "basis": evs, "truth": "INFERENCE"}

    # -- information flow ---------------------------------------------------------------
    def trace(self, proposition):
        """source → information → character → audience → scene → consequence."""
        key = self.knowledge._pkey(proposition)
        chars = sorted((a for a in self.knowledge._load("acquisitions").values()
                        if self.knowledge._pkey(a["proposition"]) == key), key=lambda a: a["at"])
        aud = sorted((a for a in self._load("audience").values() if self.knowledge._pkey(a["proposition"]) == key),
                     key=lambda a: a["screen_order"])
        world = self.knowledge.world_truth(proposition, chars[-1]["at"] if chars else 0)
        consequences = []
        for a in aud:
            consequences += self.what_breaks_if_removed("SCENE:" + a["scene_ref"], max_hops=2)["breaks"]
        return {"proposition": proposition, "world": world,
                "character_path": [{"character": a["character"], "at": a["at"], "pathway": a["pathway"],
                                    "from": a["from_character"], "source": a["source_id"], "acq": a["acq_id"]} for a in chars],
                "audience_path": [{"scene_ref": a["scene_ref"], "screen_order": a["screen_order"], "aud": a["aud_id"]} for a in aud],
                "consequences": consequences, "truth": "DERIVED_VIEW"}

    # -- setup / payoff -----------------------------------------------------------------
    def mark(self, scene_ref, element, role, evidence_id, provenance, note=""):
        s = self.scene(scene_ref)
        if role not in SETUP_ROLES:
            raise FilmMindError("unknown role %r" % (role,))
        if not evidence_id or not provenance:
            self._refuse(EvidenceRequired, "SETUP_PAYOFF_EVIDENCE_REQUIRED", scene_ref=scene_ref, element=element, role=role)
        marks = self._load("marks")
        mid = _id("spm")
        marks[mid] = {"mark_id": mid, "scene_ref": scene_ref, "screen_order": s["screen_order"], "element": element,
                      "role": role, "evidence_ids": [evidence_id], "provenance": provenance, "note": note,
                      "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("marks", marks)
        return dict(marks[mid])

    def setup_payoff_analysis(self):
        """Possible orphan setups / unsupported payoffs / over-repetition. Analysis
        only (CREATIVE_JUDGMENT): a setup without payoff may be intentional."""
        by_el = {}
        for m in self._load("marks").values():
            by_el.setdefault(m["element"], []).append(m)
        out = {"elements": {}, "possible_orphan_setups": [], "possible_unsupported_payoffs": [],
               "possible_over_repetition": [], "truth": "CREATIVE_JUDGMENT",
               "note": "analysis, not defect; intentionality is never manufactured"}
        for el, ms in by_el.items():
            ms.sort(key=lambda m: m["screen_order"])
            roles = [m["role"] for m in ms]
            out["elements"][el] = [{"scene_ref": m["scene_ref"], "role": m["role"], "screen_order": m["screen_order"]} for m in ms]
            if "SETUP" in roles and "PAYOFF" not in roles:
                out["possible_orphan_setups"].append(el)
            if "PAYOFF" in roles:
                first_pay = next(m["screen_order"] for m in ms if m["role"] == "PAYOFF")
                if not any(m["role"] in ("SETUP", "DEVELOPMENT") and m["screen_order"] < first_pay for m in ms):
                    out["possible_unsupported_payoffs"].append(el)
            if roles.count("REMINDER") >= 3:
                out["possible_over_repetition"].append(el)
        return out

    # -- reveals & dramatic irony -----------------------------------------------------------
    def dramatic_irony_at_scene(self, scene_ref, character_id, proposition):
        """WORLD truth at the scene's story time + AUDIENCE knowledge by screen order
        + CHARACTER knowledge by story time. No irony unless all are established."""
        s = self.scene(scene_ref)
        self.universe.entity(character_id)
        if s["story_time"] is None:
            return {"scene_ref": scene_ref, "dramatic_irony": False, "truth": "UNKNOWN",
                    "note": "scene story time unknown; character knowledge cannot be placed"}
        world = self.knowledge.world_truth(proposition, s["story_time"], s["branch"])
        aud = self.audience_knows_at_scene(proposition, scene_ref)["state"]
        ch = self.knowledge.state_of(character_id, proposition, s["story_time"], s["branch"])["state"]
        established, why_not = self.knowledge.irony_basis(world, aud)   # FINAL CLOSURE: one predicate for every irony path
        irony = established and ch in ("DOES_NOT_KNOW", "FALSE_BELIEF", "SUSPECTS")
        return {"scene_ref": scene_ref, "character": character_id, "proposition": proposition,
                "world": world["status"], "audience": aud, "character_state": ch, "dramatic_irony": irony,
                "truth": "INFERENCE" if established else "UNKNOWN",
                "note": why_not}

    def reveal_report(self, secret_id, scene_ref):
        """What a reveal in scene_ref changes: who learns, what the audience learns,
        which prior beliefs change, which later scenes depend on it."""
        s = self.scene(scene_ref)
        sec = self.knowledge._load("secrets").get(secret_id)
        if sec is None:
            raise FilmMindError("unknown secret %s" % secret_id)
        p = sec["proposition"]
        chars = s["characters"]
        before_t = s["story_time"] - 1e-9 if s["story_time"] is not None else None
        rep = {"secret_id": secret_id, "scene_ref": scene_ref, "learners": [], "belief_changes": [],
               "audience_before": None, "audience_after": None, "later_dependents": [], "truth": "DERIVED_VIEW"}
        reveals_here = [r for r in sec["reveals"] if r.get("scene_ref") == scene_ref]
        rep["learners"] = sorted({r["to"] for r in reveals_here})
        if before_t is not None:
            for c in chars:
                b = self.knowledge.state_of(c, p, before_t, sec["branch"])["state"]
                a = self.knowledge.state_of(c, p, s["story_time"], sec["branch"])["state"]
                if b != a:
                    rep["belief_changes"].append({"character": c, "before": b, "after": a})
        prev = [x for x in self._load("scenes").values() if x["screen_order"] < s["screen_order"]]
        rep["audience_before"] = "KNOWS" if prev and self.audience_knows_at_scene(p, max(prev, key=lambda x: x["screen_order"])["scene_ref"])["state"] == "KNOWS" else "DOES_NOT_KNOW"
        rep["audience_after"] = self.audience_knows_at_scene(p, scene_ref)["state"]
        rep["later_dependents"] = [d for d in self.what_breaks_if_removed("SCENE:" + scene_ref)["breaks"] if d["kind"] in ("REVEALS", "DEPENDS_ON", "PAYS_OFF")]
        return rep

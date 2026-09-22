import re
from mind_universe.universe import UnknownEntity
"""MU-WORKSTATION-01 query layer.

Composes existing MindPlatform engine calls into the filmmaker-facing questions the directive lists (§038:
"who knows what when", "where does an object appear", etc.). It contains NO reasoning of its own (§004): every
value returned here is obtained by calling a real engine method. If a fact is wrong, it is wrong in the engine,
not here — this layer only orchestrates and shapes for display.

Read-only: nothing in this module writes to any store.
"""


def evidence_kind(entity):
    """MIND-NEXT-02 census item 3 (§006): the kind of evidence that made this entity a character, read from the
    persisted derivation MIND-NEXT-01 wrote — never inferred here. One of:
      INTRODUCED         introduced in action text, never speaks (the silent-protagonist case)
      CUE                speaks, never introduced in action text (bit parts; also ambiguity-orphan bare cues)
      INTRODUCED+CUE     both
      +ALIAS             appended when the entity also answers to a recorded alias
      UNRECORDED         persisted before derivations were truthful; nothing is guessed for it"""
    d = (entity.get("provenance") or {}).get("derivation") or ""
    if not d or re.match(r"^character cue in S\d+$", d):
        return "UNRECORDED"     # absent, or the pre-MIND-NEXT-01 constant that was written for every entity: nothing is guessed
    has_cue, has_intro = "character cue" in d, "introduced in" in d
    kind = "INTRODUCED+CUE" if has_cue and has_intro else "INTRODUCED" if has_intro else "CUE" if has_cue else "UNRECORDED"
    return kind + ("+ALIAS" if entity.get("aliases") else "")


def character_catalogue(P):
    """Every CHARACTER entity, by display name, with the kind of evidence that made it one (§006: the list must not
    collapse a silent introduced character, a cue-only speaker and an alias-resolved identity into identical rows)."""
    ents = P.universe._load("entities")
    chars = [{"id": eid, "name": e["display_name"], "evidence_kind": evidence_kind(e), "aliases": list(e.get("aliases", []))}
             for eid, e in ents.items() if e["kind"] == "CHARACTER" and not e["retired"]]
    return sorted(chars, key=lambda c: c["name"])


def _resolve_prop(P, prop):
    """Attach a human-readable subject name to a proposition for display, without mutating the stored form."""
    out = dict(prop)
    try:
        out["subject_name"] = P.universe.entity(prop["subject"])["display_name"]
    except UnknownEntity:   # MIND-NEXT-02
        out["subject_name"] = prop["subject"]
    return out


def _character_propositions(P, character_id):
    """Every distinct proposition this character has ANY recorded acquisition about (KNOWS/BELIEVES/SUSPECTS/
    forgotten). Derived purely from that character's own acquisitions — never from anyone else's, never from
    the audience/system ledgers (that separation is the engine's own NO-TELEPATHY guarantee)."""
    seen = {}
    for a in P.knowledge._load("acquisitions").values():
        if a["character"] != character_id:
            continue
        key = P.knowledge._pkey(a["proposition"])
        seen[key] = a["proposition"]
    return list(seen.values())


def stale_proposition_keys(P):
    """MU-FINAL-01 §008 — propositions whose supporting ACQUISITION has outlived its source version.

    The Meta-Mind's own rule is blunt: "stale derived state is never published; re-derive from the current
    source version." It reports such records precisely (store, record id, recorded vs current version). But a
    conclusion built on one was still being presented on the character page with no marker — MIND saying one
    thing about a record and a surface saying another, the same class as the mis-attached defect the
    adversarial film exposed.

    Returns {proposition_key: {"source":..., "recorded_version":..., "current_version":...}}."""
    stale = P.meta1.stale_records()
    acq_ids = {r["record"] for r in (stale.get("stale") or []) if r.get("store") == "acquisitions.json"}
    if not acq_ids:
        return {}
    out = {}
    for aid, a in P.knowledge._load("acquisitions").items():
        if aid in acq_ids:
            rec = next(r for r in stale["stale"] if r["record"] == aid)
            out[P.knowledge._pkey(a["proposition"])] = {
                "source": rec.get("source"), "recorded_version": rec.get("recorded_version"),
                "current_version": rec.get("current_version")}
    return out


def character_profile(P, character_id):
    """§017: appearances, and — for every proposition this character has a stance on — their CURRENT (latest
    story-time) state, computed by the knowledge engine, never inferred here."""
    ent = P.universe.entity(character_id)
    scenes = P.report("scenes")["scenes"]
    appears_in = [{"scene_ref": s["scene_ref"], "heading": s["heading"], "screen_order": s["screen_order"]}
                  for s in scenes if character_id in s["characters"]]
    # a large story time to read each proposition's final state (None-anchored scenes are simply not placed)
    anchored_times = [s["story_time"] for s in scenes if s["story_time"] is not None]
    latest = max(anchored_times) if anchored_times else 0.0
    stale = stale_proposition_keys(P)
    knowledge = []
    for prop in _character_propositions(P, character_id):
        st = P.knowledge.state_of(character_id, prop, latest)
        knowledge.append({"proposition": _resolve_prop(P, prop), "state": st["state"], "truth": st["truth"],
                          "stale": stale.get(P.knowledge._pkey(prop))})
    knowledge.sort(key=lambda k: (k["proposition"]["predicate"], k["proposition"]["value"]))
    return {"id": character_id, "name": ent["display_name"], "appears_in": appears_in,
            "knowledge_at_latest": knowledge,
            "stale_count": sum(1 for k in knowledge if k["stale"])}


def why_character(P, character_id):
    """MIND-NEXT-01 slice 2 (§019 WHY MIND THINKS THIS, for the cast itself): the persisted evidence that made this
    entity a character — read from the Universe, never from a transient ingest report, never inferred here.
    Returns OBSERVATION: the derivation exactly as persisted at creation, each alias with its kind and the evidence
    it resolved through, and the source the evidence came from."""
    ent = P.universe.entity(character_id)
    prov = ent.get("provenance") or {}
    aliases = [{"alias": a, "kind": (ent.get("alias_kinds") or {}).get(a, "UNRECORDED"),
                "evidence": (ent.get("alias_evidence") or {}).get(a)} for a in ent.get("aliases", [])]
    return {"id": character_id, "name": ent["display_name"],
            "derivation": prov.get("derivation") or "UNRECORDED",
            "source": {"source_id": prov.get("source_id"), "source_type": prov.get("source_type"),
                       "source_version": (prov.get("source_version") or "")[:12] or None},
            "aliases": aliases, "truth": "OBSERVATION"}


def knowledge_timeline(P, character_id):
    """§018: for each anchored scene in STORY order, this character's state on each proposition they ever have a
    stance on, listing only the moments where that state CHANGES (a real transition), so the timeline reads as
    'learns X here', not a wall of unchanged rows. Every state comes from the engine's state_of()."""
    scenes = sorted((s for s in P.report("scenes")["scenes"] if s["story_time"] is not None),
                    key=lambda s: (s["story_time"], s["screen_order"]))
    props = _character_propositions(P, character_id)
    timeline = []
    for prop in props:
        prev = None
        for s in scenes:
            st = P.knowledge.state_of(character_id, prop, s["story_time"])["state"]
            if st != prev:
                timeline.append({"scene_ref": s["scene_ref"], "heading": s["heading"], "story_time": s["story_time"],
                                 "proposition": _resolve_prop(P, prop), "from_state": prev, "to_state": st})
                prev = st
    timeline.sort(key=lambda t: (t["story_time"], t["proposition"]["predicate"]))
    return {"character_id": character_id, "transitions": timeline}


def who_knows_what(P, scene_ref):
    """§019: at a selected scene's story time, every character's state on every tracked proposition, plus the
    audience and world. Never leaks future-scene knowledge backward — each state is state_of() AT this scene's
    story time, which the engine computes only from acquisitions at or before that time."""
    scene = P.film.scene(scene_ref)
    at = scene["story_time"]
    if at is None:
        return {"scene_ref": scene_ref, "at": None, "unanchored": True, "rows": []}
    chars = character_catalogue(P)
    # the union of every proposition any character has a stance on
    all_props = {}
    for c in chars:
        for prop in _character_propositions(P, c["id"]):
            all_props[P.knowledge._pkey(prop)] = prop
    rows = []
    for key, prop in sorted(all_props.items()):
        per_char = []
        for c in chars:
            st = P.knowledge.state_of(c["id"], prop, at)["state"]
            per_char.append({"character": c["name"], "state": st})
        rows.append({"proposition": _resolve_prop(P, prop), "world": P.knowledge.world_truth(prop, at)["status"],
                     "audience": P.knowledge.audience_knows(prop, at)["state"], "characters": per_char})
    return {"scene_ref": scene_ref, "at": at, "unanchored": False, "rows": rows}


def object_appearances(P, entity_id):
    """§026/§037: every continuity observation of an object, in story order where anchored — the 'red suitcase
    trace'. Uses the same continuity records the Continuity surface will, read live."""
    ent = P.universe.entity(entity_id)
    scenes = {s["scene_ref"]: s for s in P.report("scenes")["scenes"]}
    obs = [o for o in P.production._load("continuity").values() if o["subject"] == entity_id]
    rows = []
    for o in obs:
        sc = scenes.get(o["scene_ref"])
        rows.append({"scene_ref": o["scene_ref"], "heading": sc["heading"] if sc else o["scene_ref"],
                     "story_time": sc["story_time"] if sc else None, "attribute": o["attribute"], "value": o["value"]})
    rows.sort(key=lambda r: (r["story_time"] is None, r["story_time"] or 0))
    return {"entity_id": entity_id, "name": ent["display_name"], "appearances": rows}


def object_catalogue(P):
    """Every non-character entity with at least one continuity observation — the objects worth tracing."""
    ents = P.universe._load("entities")
    tracked = {o["subject"] for o in P.production._load("continuity").values()}
    out = [{"id": eid, "name": e["display_name"], "kind": e["kind"]}
           for eid, e in ents.items() if eid in tracked and not e["retired"]]
    return sorted(out, key=lambda o: o["name"])


def _entity_name(P, eid):
    try:
        return P.universe.entity(eid)["display_name"]
    except UnknownEntity:   # MIND-NEXT-02: only an unknown id falls back; a corrupt store must propagate
        return eid


def story_overview(P):
    """§22/§24: events in story chronology, the causal links between them (with kind/mechanism/evidence/truth),
    and any contradictions the engine finds. No scoring (§022). Every value from a real engine call."""
    events = sorted(P.universe._load("events").values(), key=lambda e: (e["event_time"] is None, e["event_time"] or 0))
    ev_rows = [{"event_id": e["event_id"], "description": e["description"], "event_time": e["event_time"],
                "participants": sorted(_entity_name(P, p) for p in e["participants"])} for e in events]
    links = []
    etime = {e["event_id"]: e["event_time"] for e in events}
    _t = lambda eid: (etime.get(eid) is None, etime.get(eid) or 0)
    # FINAL CLOSURE: stores are keyed by random ids, so store order is arbitrary run to run; links are listed in story
    # chronology (cause, then effect), ties broken by text — deterministic and meaningful.
    for l in sorted(P.causality._load("links").values(), key=lambda l: (_t(l["cause"]), _t(l["effect"]), l["kind"], l["mechanism"])):
        links.append({"link_id": l["link_id"], "kind": l["kind"],
                      "cause": next((e["description"] for e in events if e["event_id"] == l["cause"]), l["cause"]),
                      "effect": next((e["description"] for e in events if e["event_id"] == l["effect"]), l["effect"]),
                      "mechanism": l["mechanism"], "truth": l["truth"], "evidence_ids": l["evidence_ids"]})
    contradictions = P.causality.detect_contradictions()["findings"]
    return {"events": ev_rows, "links": links, "contradictions": contradictions}


def why_knowledge(P, character_id, predicate, value):
    """§15/§40: explain why MIND holds that a character reaches a state about a proposition. Traces the actual
    acquisition record: pathway, story time, source, provenance, and the evidence it resolves to. This is the
    Whitebox feature — the explanation is the real derivation, not a generated justification."""
    prop = None
    for a in P.knowledge._load("acquisitions").values():
        if a["character"] == character_id and a["proposition"]["predicate"] == predicate and a["proposition"]["value"] == value:
            prop = a["proposition"]
            break
    if prop is None:
        return {"found": False, "character": _entity_name(P, character_id), "predicate": predicate, "value": value}
    # the latest anchored moment, to report the resolved state
    scenes = P.report("scenes")["scenes"]
    anchored = [s["story_time"] for s in scenes if s["story_time"] is not None]
    at = max(anchored) if anchored else 0.0
    st = P.knowledge.state_of(character_id, prop, at)
    # gather this character's acquisition steps for this proposition, in story order
    steps = []
    for a in sorted((a for a in P.knowledge._load("acquisitions").values()
                     if a["character"] == character_id and P.knowledge._pkey(a["proposition"]) == P.knowledge._pkey(prop)),
                    key=lambda a: a["at"]):
        ev = P.evidence.resolve(a["source_id"])
        steps.append({"state": a["state"], "pathway": a["pathway"], "at": a["at"],
                      "from_character": _entity_name(P, a["from_character"]) if a["from_character"] else None,
                      "source_id": a["source_id"], "evidence_status": ev["status"],
                      "derivation": a["provenance"].get("derivation"), "authority": a["provenance"].get("authority_level")})
    return {"found": True, "character": _entity_name(P, character_id), "proposition": _resolve_prop(P, prop),
            "current_state": st["state"], "current_truth": st["truth"], "steps": steps,
            "world": P.knowledge.world_truth(prop, at)}


def event_catalogue(P):
    return [{"event_id": e["event_id"], "description": e["description"]} for e in
            sorted(P.universe._load("events").values(), key=lambda e: (e["event_time"] is None, e["event_time"] or 0))]


def why_causal_link(P, link_id):
    """§15/§24: explain a causal link — its kind, mechanism, the evidence backing it, and its epistemic class
    (INFERENCE, not FACT). Also states plainly that the two events being adjacent is NOT why they're linked."""
    l = P.causality._load("links").get(link_id)
    if l is None:
        return {"found": False}
    events = P.universe._load("events")
    cause, effect = events.get(l["cause"]), events.get(l["effect"])
    adj = P.causality.adjacency_is_not_causality(l["cause"], l["effect"]) if cause and effect else None
    return {"found": True, "kind": l["kind"], "mechanism": l["mechanism"], "truth": l["truth"],
            "evidence_ids": l["evidence_ids"],
            "cause": cause["description"] if cause else l["cause"], "effect": effect["description"] if effect else l["effect"],
            "adjacent": adj["adjacent"] if adj else None}


def removable_events(P):
    """Events on MAIN that a what-if can remove (counterfactuals branch from MAIN events)."""
    return [{"event_id": e["event_id"], "description": e["description"], "event_time": e["event_time"]}
            for e in sorted((e for e in P.universe._load("events").values() if e.get("branch", "main") == "main"),
                            key=lambda e: (e["event_time"] is None, e["event_time"] or 0))]


def counterfactual_view(P, cf_id):
    """§34: read a recorded counterfactual and show original vs branch: the removed event, what would-not-occur
    downstream, and — critically — PROOF that MAIN is untouched (each affected event still 'occurred' on MAIN).
    Every value from event_occurred(), the engine's own branch-aware read."""
    cf = P.causality._load("counterfactuals").get(cf_id)
    if cf is None:
        return {"found": False}
    events = P.universe._load("events")
    def desc(eid):
        return events[eid]["description"] if eid in events else eid
    removed = {"event_id": cf["removed_event"], "description": desc(cf["removed_event"])}
    downstream = []
    for eid in cf["would_not_occur"]:
        main = P.causality.event_occurred(eid, branch="main")
        branch = P.causality.event_occurred(eid, branch=cf["branch_id"])
        downstream.append({"description": desc(eid), "occurs_on_main": main["occurred"],
                           "occurs_on_branch": branch["occurred"]})
    removed_main = P.causality.event_occurred(cf["removed_event"], branch="main")
    removed_branch = P.causality.event_occurred(cf["removed_event"], branch=cf["branch_id"])
    return {"found": True, "cf_id": cf_id, "reason": cf["reason"], "branch_id": cf["branch_id"], "removed": removed,
            "removed_occurs_on_main": removed_main["occurred"], "removed_occurs_on_branch": removed_branch["occurred"],
            "downstream": downstream}


def list_counterfactuals(P):
    events = P.universe._load("events")
    out = []
    for cf in P.causality._load("counterfactuals").values():
        rid = cf["removed_event"]
        out.append({"cf_id": cf["cf_id"], "reason": cf["reason"],
                    "removed": events[rid]["description"] if rid in events else rid})
    return out


def audience_view(P, irony_scene_limit=25):
    """§20/§21: what the audience learns across the film (information_load) and, at each scene, where the
    audience is AHEAD of the characters present (dramatic irony). Every value from a real engine call.

    SCALE (measured): computing irony calls the engine's audience_lead once per (scene x character-present)
    pair, and each call is O(audience-known propositions). Across a 100-scene film that measured ~3.6s and
    produced an unreadable page. We therefore BOUND how many anchored scenes are scanned and report that
    bound honestly (`irony_complete`) — we never claim a complete irony picture we did not compute, and we
    never duplicate the engine's reasoning to go faster (§004). Pass irony_scene_limit=None for the full scan.
    """
    load = P.cross.information_load()
    anchored = sorted((s for s in P.report("scenes")["scenes"] if s["story_time"] is not None),
                      key=lambda s: s["screen_order"])
    scenes = anchored if irony_scene_limit is None else anchored[:irony_scene_limit]
    irony, withheld = [], []
    for s in scenes:
        for cid in s["characters"]:
            lead = P.cross.audience_lead(cid, s["scene_ref"])
            for row in lead.get("lead", []):
                entry = {"scene_ref": s["scene_ref"], "heading": s["heading"], "character": _entity_name(P, cid),
                         "proposition": _resolve_prop(P, row["proposition"]), "character_state": row["character_state"]}
                if row.get("irony_established"):
                    irony.append(entry)
                else:   # FINAL CLOSURE: an information lead the world does not establish is not irony — shown, with why (§006)
                    withheld.append(dict(entry, reason=row.get("irony_reason") or "no irony verdict recorded; not claimed"))
    all_scenes = P.report("scenes")["scenes"]
    by_ref = {s["scene_ref"]: s for s in all_scenes}
    exposures = []
    for row in load["scenes"]:
        if row["new_propositions"]:
            sc = by_ref.get(row["scene_ref"])
            exposures.append({"scene_ref": row["scene_ref"], "heading": sc["heading"] if sc else row["scene_ref"],
                              "new": [_resolve_prop(P, p) for p in row["new_propositions"]]})
    return {"exposures": exposures, "total_revealed": load["total"], "irony": irony, "irony_withheld": withheld,
            "irony_scenes_scanned": len(scenes), "irony_scenes_total": len(anchored),
            "irony_complete": len(scenes) == len(anchored)}


def executive_briefing(P):
    """§35: the handful of things that actually matter, composed from surfaces already built — never a data
    dump. Story state (event/link/contradiction counts), knowledge asymmetries (dramatic irony), continuity
    risks (unexplained attribute changes), and honest connection boundaries. Composition only; no new
    reasoning — each figure is a count/read of an existing engine result."""
    events = P.universe._load("events")
    links = P.causality._load("links")
    contradictions = P.causality.detect_contradictions()["findings"]
    # continuity risks: unexplained attribute changes from the (already-fixed) continuity report
    cont = P.production.continuity_report()
    unexplained = [f for f in cont["findings"] if f.get("kind", "").endswith("UNEXPLAINED")]
    # knowledge asymmetries: distinct (character, proposition) pairs where the audience currently leads
    aud = audience_view(P)
    d = P.doctor()
    return {
        "story": {"events": len(events), "causal_links": len(links), "contradictions": len(contradictions),
                  "contradiction_detail": contradictions},
        "irony_count": len(aud["irony"]), "irony": aud["irony"][:8],
        "irony_complete": aud["irony_complete"],
        "irony_scenes_scanned": aud["irony_scenes_scanned"], "irony_scenes_total": aud["irony_scenes_total"],
        "continuity_risks": len(unexplained),
        "continuity_detail": [{"subject": _entity_name(P, f["subject"]), "attribute": f["attribute"],
                               "from": f["from"], "to": f["to"]} for f in unexplained][:8],
        "connections": {"captain_write": d["captain"]["write"], "hollywood_zero": d["hollywood_zero"]["status"],
                        "model": d["model_provider"]["state"]},
        "scene_count": len(P.report("scenes")["scenes"]),
    }


def founder_decision_brief(P, now=None):
    """MIND-NEXT-01 (CA, per the §007 answer sheet): what is waiting on the person who has to decide. A read-only
    DERIVED_VIEW composition of what M6/M7 already compute — nothing asserted here, nothing persisted, no ordering
    beyond the engines' own. Empty registers are stated, never filled in."""
    rep = P.production.decisions_report(now=now)
    open_ = [{"decision_id": d["decision_id"], "title": d["title"], "state": d["state"], "deadline": d.get("deadline"),
              "overdue": bool(d.get("overdue")), "depends_on": list(d.get("depends_on", []))}
             for d in rep["decisions"] if d["state"] in ("OPEN", "BLOCKED")]
    voi = P.decision.value_of_information()
    material = [{"unknown_id": u["unknown_id"], "question": u["question"], "area": u["area"],
                 "open_decisions": list(u["open_decisions"]), "earliest_deadline": u.get("earliest_deadline"),
                 "acquisition": u.get("acquisition"), "truth": u["truth"]}
                for u in voi["unknowns"] if u["class"] == "MATERIAL"]
    unclassified = [u["question"] for u in voi["unknowns"] if u["class"] == "UNKNOWN"]
    assumptions = [{"assumption_id": a.get("assumption_id"), "statement": a["statement"], "area": a["area"],
                    "invalidation_triggers": list(a.get("invalidation_triggers", [])), "invalidated": bool(a.get("invalidated"))}
                   for a in P.decision._load("assumptions").values() if not a.get("invalidated")]
    return {"open_decisions": open_, "overdue": [d for d in open_ if d["overdue"]],
            "material_unknowns": material, "unknowns_not_linked_to_any_decision": unclassified,
            "load_bearing_assumptions": assumptions, "heatmap": P.decision.uncertainty_heatmap()["areas"],
            "empty": {"decisions": not open_, "material_unknowns": not material, "assumptions": not assumptions},
            "truth": "DERIVED_VIEW", "authority": "NONE",
            "note": "lists what the engines already hold; decides nothing, prioritises nothing beyond their own order"}


def search(P, term):
    """§37: find a character, scene, location, object, or event by name/heading/description — no internal IDs
    required. Case-insensitive substring match over the human-readable fields. Returns typed, linkable hits.
    Read-only; matches only what the engines already hold."""
    term_l = (term or "").strip().lower()
    if not term_l:
        return {"term": term, "results": []}
    results = []
    ents = P.universe._load("entities")
    for eid, e in ents.items():
        if e["retired"]:
            continue
        hay = " ".join([e["display_name"]] + list(e.get("aliases", []))).lower()
        if term_l in hay:
            kind = "character" if e["kind"] == "CHARACTER" else "entity"
            results.append({"type": kind, "entity_kind": e["kind"], "id": eid, "label": e["display_name"]})
    for s in P.report("scenes")["scenes"]:
        if term_l in s["heading"].lower():
            results.append({"type": "scene", "id": s["scene_ref"], "label": s["heading"]})
    for ev in P.universe._load("events").values():
        if term_l in ev["description"].lower():
            results.append({"type": "event", "id": ev["event_id"], "label": ev["description"]})
    # stable order: characters, entities, scenes, events, then alphabetical
    order = {"character": 0, "entity": 1, "scene": 2, "event": 3}
    results.sort(key=lambda r: (order.get(r["type"], 9), r["label"].lower()))
    return {"term": term, "results": results}


def director_view(P, scene_ref):
    """§29/§30: staging/camera consequences for a scene — NEVER 'best shot'. Shows what visual coverage the
    scene's declared editorial options need and whether shot material supports them; which shots carry unique
    dramatic intent vs are possibly redundant; and information-visibility (who can see whom). Every verdict
    from a real engine call and correctly labelled CREATIVE_JUDGMENT/UNKNOWN where the engine says so."""
    scene = P.film.scene(scene_ref)
    chars = [{"id": c, "name": _entity_name(P, c)} for c in scene["characters"]]
    shots = [{"label": sh["label"], "size": sh["size"], "movement": sh["movement"],
              "subjects": [_entity_name(P, s) for s in sh["subjects"]], "material": sh["material"]}
             for sh in P.camera.shots_of(scene_ref)]
    coverage = P.camera.coverage(scene_ref, material="AVAILABLE")
    necessity = P.camera.necessity(scene_ref)
    nec_rows = [{"label": n["label"], "verdict": n["verdict"], "truth": n["truth"]} for n in necessity["shots"]]
    # information visibility: can each ordered pair of present characters see each other?
    visibility = []
    for a in chars:
        for b in chars:
            if a["id"] >= b["id"]:
                continue
            v = P.staging.can_see(a["id"], b["id"], scene_ref)
            visibility.append({"a": a["name"], "b": b["name"], "visible": v["visible"], "note": v["note"]})
    return {"scene_ref": scene_ref, "heading": scene["heading"], "characters": chars, "shots": shots,
            "coverage": coverage, "necessity": nec_rows, "visibility": visibility,
            "coverage_unknown": coverage["truth"] == "UNKNOWN"}


def edit_view(P):
    """§31: editorial rhythm across the film — per transition, which axes are evidenced — with NO universal
    pacing norm imposed. Scene-removal impact is offered through the What-If Lab (event-level). Every value
    from editorial.rhythm(); norm is always None."""
    rhythm = P.editorial.rhythm()
    scenes = {s["scene_ref"]: s for s in P.report("scenes")["scenes"]}
    rows = []
    for t in rhythm["transitions"]:
        fr, to = scenes.get(t["from"]), scenes.get(t["to"])
        evidenced_axes = [ax for ax, v in t["axes"].items() if v == "EVIDENCED"]
        rows.append({"from_heading": fr["heading"] if fr else t["from"], "to_heading": to["heading"] if to else t["to"],
                     "from": t["from"], "to": t["to"], "kind": t["kind"], "evidenced_axes": evidenced_axes,
                     "known": t["kind"] != "UNKNOWN"})
    return {"transitions": rows, "norm_imposed": rhythm["norm"] is not None}


def sound_view(P):
    """§32: sound as information across the film — per scene, its sound elements and whether each carries a
    linked story function (or stays OBSERVATION/UNKNOWN until evidence links it) — plus the music report
    (cues, clearance, temp-love flags). Every value from editorial.sound_story / music_report."""
    scenes = sorted((s for s in P.report("scenes")["scenes"]), key=lambda s: s["screen_order"])
    per_scene = []
    for s in scenes:
        story = P.editorial.sound_story(s["scene_ref"])
        if story["elements"]:
            per_scene.append({"scene_ref": s["scene_ref"], "heading": s["heading"],
                              "elements": [{"kind": e["kind"], "description": e["description"],
                                            "function": e["function"]} for e in story["elements"]]})
    music = P.editorial.music_report()
    cues = [{"label": c["label"], "functions": c["functions"], "clearance": c["clearance"],
             "flags": c["flags"], "usable_as_final": c["usable_as_final"]} for c in music["cues"]]
    return {"scenes": per_scene, "cues": cues}


def untrustworthy_scene_refs(project_rec):
    """MU-FINAL-01 §008/§023/§024: scene refs whose analysis the LAST revision made untrustworthy.

    Found by the adversarial film: a setup marked on `INT. CORRIDOR - DAY` survived a revision that removed a
    scene, so the same scene ref now pointed at `INT. OFFICE - LATER`. The drafts page correctly reported
    "2 mis-attached" — but the setup/payoff desk presented that mark as CURRENT ANALYSIS with no warning.
    Two surfaces, two meanings, about the same mark. MIS_ATTACHED must beat false confidence EVERYWHERE the
    analysis appears, not only on the page that computed it.

    Returns {scene_ref: reason}. Empty when no revision has been imported."""
    transitions = project_rec.get("draft_transitions") or []
    if not transitions:
        return {}
    out = {}
    for d in transitions[-1].get("decisions") or []:
        if d.get("status") in ("MIS_ATTACHED", "ORPHANED", "NEEDS_REVIEW"):
            ref = d.get("new_scene_ref") or d.get("old_scene_ref") or d.get("scene_ref")
            if ref:
                out[ref] = {"status": d["status"], "reason": d.get("reason", "")}
    return out


def setup_payoff_view(P, project_rec=None):
    """§002/§003: the Setup & Payoff desk over FilmMind.setup_payoff_analysis(). Every verdict is the engine's
    own CREATIVE_JUDGMENT — a setup without a payoff MAY be intentional; repetition is NOT automatically a
    setup. The workstation never upgrades POSSIBLE/AMBIGUOUS/DERIVED into ESTABLISHED FACT. Read-only."""
    scenes = {s["scene_ref"]: s for s in P.report("scenes")["scenes"]}
    analysis = P.film.setup_payoff_analysis()
    # §023/§024: a revision can leave a mark keyed to a scene ref that now means a DIFFERENT scene. Such a
    # mark must not be presented as current analysis anywhere — MIS_ATTACHED beats false confidence.
    suspect = untrustworthy_scene_refs(project_rec or {})
    elements = []
    for el, marks in sorted(analysis["elements"].items()):
        rows = [{"scene_ref": m["scene_ref"], "heading": scenes.get(m["scene_ref"], {}).get("heading", m["scene_ref"]),
                 "role": m["role"], "screen_order": m["screen_order"],
                 "untrustworthy": suspect.get(m["scene_ref"])} for m in marks]
        roles = [m["role"] for m in marks]
        status = "PAID_OFF" if ("SETUP" in roles and "PAYOFF" in roles) else \
                 "POSSIBLY_UNRESOLVED" if el in analysis["possible_orphan_setups"] else \
                 "PAYOFF_WITHOUT_EVIDENCED_SETUP" if el in analysis["possible_unsupported_payoffs"] else \
                 "POSSIBLY_OVER_REPEATED" if el in analysis["possible_over_repetition"] else "TRACKED"
        flagged = [r for r in rows if r["untrustworthy"]]
        elements.append({"element": el, "marks": rows, "status": status,
                         "untrustworthy": bool(flagged),
                         "untrustworthy_reason": flagged[0]["untrustworthy"]["reason"] if flagged else None})
    return {"elements": elements, "truth": analysis["truth"],
            "untrustworthy_count": sum(1 for e in elements if e["untrustworthy"]),
            "orphan_count": len(analysis["possible_orphan_setups"]),
            "unsupported_count": len(analysis["possible_unsupported_payoffs"])}


def traceable_threads(P):
    """The propositions that have BOTH a character path and/or an audience path — the story threads worth
    following (secrets, reveals, key facts). Derived from the acquisition + audience ledgers."""
    threads = {}
    for a in P.knowledge._load("acquisitions").values():
        key = P.knowledge._pkey(a["proposition"])
        threads.setdefault(key, a["proposition"])
    for a in P.film._load("audience").values():
        key = P.knowledge._pkey(a["proposition"])
        threads.setdefault(key, a["proposition"])
    out = []
    for key, prop in threads.items():
        out.append({"key": key, "proposition": _resolve_prop(P, prop),
                    "predicate": prop["predicate"], "value": prop["value"], "subject": prop["subject"]})
    out.sort(key=lambda t: (t["proposition"].get("subject_name", ""), t["predicate"]))
    return out


def story_thread_view(P, subject, predicate, value):
    """§017/§018: THE STORY-THREAD / REVEAL-TRACE view — one page following a single fact across every system,
    via the engine's own FilmMind.trace(): who learns it (character path, with pathway/source), when the
    audience learns it (audience path by screen order), the world's truth, and what depends on it
    (consequences). Composition of one engine call; no new reasoning. This is the unified thread the
    composition report flagged as the top gap."""
    prop = P.knowledge.proposition(subject, predicate, value)
    trace = P.film.trace(prop)
    scenes = {s["scene_ref"]: s for s in P.report("scenes")["scenes"]}
    char_path = []
    for step in trace["character_path"]:
        char_path.append({"character": _entity_name(P, step["character"]), "at": step["at"],
                          "pathway": step["pathway"],
                          "from": _entity_name(P, step["from"]) if step["from"] else None,
                          "source": step["source"]})
    aud_path = []
    for step in trace["audience_path"]:
        sc = scenes.get(step["scene_ref"])
        aud_path.append({"scene_ref": step["scene_ref"], "heading": sc["heading"] if sc else step["scene_ref"],
                         "screen_order": step["screen_order"]})
    return {"proposition": _resolve_prop(P, prop), "world": trace["world"]["status"],
            "character_path": char_path, "audience_path": aud_path,
            "has_thread": bool(char_path or aud_path),
            "consequence_count": len(trace.get("consequences", []))}










def production_view(P):
    """MU-PRODUCTION-01 Step 1: the production desk. Surfaces intelligence the engines ALREADY produce —
    continuity findings, recorded frictions, formally-proven contradiction sets, open decisions, and the
    blast radius of a change. Composition only; this function holds ZERO reasoning (§004): every value is a
    read of an existing engine result, at that engine's own epistemic class.

    Three honesty rules, all mutation-guarded:
      * A recorded FRICTION is an observation, never a scheduling conclusion. MIND has scheduled nothing.
      * A contradiction set is EXPLAINED, never resolved — which requirement to drop is a human's decision.
      * Empty is stated as UNKNOWN/not-recorded, never as "no problem". Nobody having entered shot data does
        not mean a scene is uncovered, and no recorded friction does not mean a shoot is frictionless.
    """
    cont = P.production.continuity_report()
    unexplained = [f for f in cont["findings"] if f.get("kind", "").endswith("UNEXPLAINED")]
    frictions = P.production.frictions()["frictions"]
    imp = P.production.impossible()
    decisions = P.production.decisions_report()

    def _name(eid):
        try:
            return P.universe.entity(eid)["display_name"]
        except UnknownEntity:   # MIND-NEXT-02: only an unknown id falls back; a corrupt store must propagate
            return eid

    sets = []
    for cs in imp.get("contradiction_sets", []):
        # NOTE: the key is deliberately NOT "values" — in Jinja, `cs.values` resolves to dict.values (a
        # method), not this key, which silently breaks the template. Named to remove the footgun at source.
        sets.append({"subject": _name(cs.get("subject")), "predicate": str(cs.get("predicate", "")).lower().replace("_", " "),
                     "conflicting_values": [str(v).lower().replace("_", " ") for v in cs.get("values", [])],
                     "labels": cs.get("labels", []), "hard": cs.get("hard")})
    return {
        "continuity": {"findings": cont["findings"], "unexplained_count": len(unexplained), "truth": cont.get("truth")},
        "frictions": [{"intent": f.get("intent"), "domain": f.get("domain"), "collision": f.get("collision"),
                       "scene_ref": f.get("scene_ref")} for f in frictions],
        "friction_count": len(frictions),
        "contradiction_sets": sets, "impossible": bool(sets), "impossible_truth": imp.get("truth"),
        "impossible_note": imp.get("note"),
        "decisions": decisions.get("decisions", []), "decisions_blocked": decisions.get("blocked", []),
        "decisions_overdue": decisions.get("overdue", []), "decisions_truth": decisions.get("truth"),
        "nothing_recorded": not (cont["findings"] or frictions or sets or decisions.get("decisions")),
        "truth": "DERIVED_VIEW",
    }


def shotlist_view(P, project_rec):
    """What shot lists have been imported, and what MIND refused. Bookkeeping read; no reasoning.

    Coverage is deliberately NOT inferred here: a scene with no recorded shots almost always means nobody
    entered them, not that the scene is uncovered. Saying otherwise would invent a production problem."""
    imports = list(project_rec.get("shotlists") or [])
    shots = P.camera._load("shots")
    by_scene = {}
    for sh in shots.values():
        by_scene.setdefault(sh["scene_ref"], []).append(sh)
    scenes = [{"scene_ref": sc["scene_ref"], "heading": sc["heading"],
               "shots": len(by_scene.get(sc["scene_ref"], []))}
              for sc in sorted(P.report("scenes")["scenes"], key=lambda s: s["screen_order"])]
    return {"imports": imports, "import_count": len(imports), "shot_count": len(shots), "scenes": scenes,
            "scenes_without_recorded_shots": [s for s in scenes if s["shots"] == 0],
            "coverage_claim": "NONE — MIND does not infer coverage from an absence of entries",
            "truth": "OBSERVATION" if shots else "UNKNOWN"}


def blast_radius_view(P, node_id, max_hops=3):
    """What an evidence-backed change would touch. Propagation is the engine's; nothing is changed."""
    br = P.production.blast_radius(node_id, max_hops=max_hops)
    affected = {k: v for k, v in br.get("affected", {}).items() if v}
    return {"change": br.get("change"), "affected": affected, "count": br.get("count", 0),
            "rights_requirements": br.get("rights_requirements", 0),
            "review_decisions": br.get("review_decisions", 0),
            "truth": br.get("truth"), "note": br.get("note")}


# -- MU-PRODUCTION-01 Step 3: coverage reasoning -------------------------------------------------
COVERAGE_UNKNOWN_NO_SHOTS = "UNKNOWN_NOTHING_ENTERED"
COVERAGE_UNKNOWN_NO_SUBJECTS = "UNKNOWN_SUBJECTS_NOT_RECORDED"
COVERAGE_OBSERVED = "OBSERVED"


def coverage_view(P):
    """Compare recorded shots against the scenes and characters in the screenplay.

    This is the only genuinely NEW intelligence in MU-PRODUCTION-01, so its epistemic care matters most.
    Three states, and TWO of them are UNKNOWN — because most of the time MIND simply has not been told:

      UNKNOWN_NOTHING_ENTERED      no shots recorded for the scene. This is the common case and it means
                                   nobody entered data. It does NOT mean the scene is uncovered, and MIND
                                   must never say it is.
      UNKNOWN_SUBJECTS_NOT_RECORDED shots exist for the scene but none names who is in them. Character
                                   coverage is then unknowable — a wide shot may well cover everyone.
      OBSERVED                     shots exist AND name their subjects. Only here can MIND say anything,
                                   and even then a character with no shot naming them is a POSSIBLE gap
                                   (an observation about what was recorded), never a verdict: a wide shot
                                   may already cover them, and a character can be present without needing
                                   their own setup.

    Nothing here is a schedule, a budget or an instruction. MIND reports what is on record.
    """
    shots_by_scene = {}
    for sh in P.camera._load("shots").values():
        shots_by_scene.setdefault(sh["scene_ref"], []).append(sh)

    def _name(eid):
        try:
            return P.universe.entity(eid)["display_name"]
        except UnknownEntity:   # MIND-NEXT-02: only an unknown id falls back; a corrupt store must propagate
            return eid

    rows, observed, unknown = [], 0, 0
    for sc in sorted(P.report("scenes")["scenes"], key=lambda s: s["screen_order"]):
        shots = shots_by_scene.get(sc["scene_ref"], [])
        present = list(sc["characters"])
        if not shots:
            rows.append({"scene_ref": sc["scene_ref"], "heading": sc["heading"], "state": COVERAGE_UNKNOWN_NO_SHOTS,
                         "shots": 0, "characters_present": len(present), "possible_gaps": [],
                         "why": "no shots recorded for this scene — nothing has been entered"})
            unknown += 1
            continue
        subjects = set()
        for sh in shots:
            subjects.update(sh.get("subjects") or [])
        if not subjects:
            rows.append({"scene_ref": sc["scene_ref"], "heading": sc["heading"], "state": COVERAGE_UNKNOWN_NO_SUBJECTS,
                         "shots": len(shots), "characters_present": len(present), "possible_gaps": [],
                         "why": "shots are recorded but none names who is in them — a wide shot may cover everyone"})
            unknown += 1
            continue
        gaps = [_name(c) for c in present if c not in subjects]
        rows.append({"scene_ref": sc["scene_ref"], "heading": sc["heading"], "state": COVERAGE_OBSERVED,
                     "shots": len(shots), "characters_present": len(present), "possible_gaps": gaps,
                     "sizes": sorted({sh.get("size") or "UNKNOWN" for sh in shots}),
                     "why": "shots are recorded and name their subjects"})
        observed += 1
    return {"scenes": rows, "observed_scenes": observed, "unknown_scenes": unknown,
            "possible_gap_count": sum(len(r["possible_gaps"]) for r in rows),
            "truth": "OBSERVATION" if observed else "UNKNOWN",
            "note": ("coverage is reported only where shots were recorded AND name their subjects; everywhere "
                     "else it is UNKNOWN. A possible gap is an observation about what is on record, never a "
                     "verdict that a scene is uncovered.")}


def self_knowledge_view(P):
    """MU-META-01: what MIND knows about its OWN records — the Meta-Mind, which was entirely unreachable.

    This is the directive's own question turned on the system: what do you know, how well do you know it,
    and what don't you know? Composition only; every value is a read of an existing Meta-Mind result.

    The honest framing: this reports the QUALITY and LIMITS of what is on record. It is not a score of how
    good the film is, and `scorecard` deliberately has no single number — a vanity score would hide which
    dimension is failing.
    """
    audit = P.meta1.epistemic_audit()
    stale = P.meta1.stale_records()
    diversity = P.meta1.evidence_diversity()
    scorecard = P.meta2.scorecard()
    attention = P.meta2.attention()
    debt = P.meta3.debt_report()

    # The strongest honest claim the CURRENT evidence supports. The evidence items MUST use the same notion of
    # "family" the Meta-Mind itself uses (provenance.source_family or source_id, taken from real RECORDS) —
    # an earlier version of this view built families from the source REGISTRY, which counted one screenplay as
    # several independent families and would have inflated the ceiling. Inflating a ceiling is precisely the
    # failure this system exists to prevent, so families come from records only.
    items = []
    for f in P.universe._load("facts").values():
        if f.get("superseded_at") is None and f.get("branch") == "main":
            pv = f.get("provenance") or {}
            items.append({"truth": f.get("truth"),
                          "source_family": pv.get("source_family") or pv.get("source_id")})
    ceiling = P.meta3.truth_ceiling(items)

    return {
        "audit": {"findings": audit["findings"][:12], "count": audit["count"], "truth": audit.get("truth"),
                  "note": audit.get("note")},
        "stale": {"count": stale.get("count", 0), "publishable": len(stale.get("publishable") or []),
                  "note": stale.get("note")},
        "diversity": {"families": len(diversity.get("families") or {}), "independent": diversity.get("independent_families"),
                      "records": diversity.get("records"), "dominant": diversity.get("dominant_family"),
                      "single_source": diversity.get("single_source_corroboration")},
        "scorecard": {"single_score": scorecard.get("single_score"), "dimensions": scorecard.get("dimensions"),
                      "note": scorecard.get("note")},
        "attention": {"total": attention.get("total_signals", 0),
                      "for_founder": len(attention.get("for_founder") or []),
                      "suppressed": len(attention.get("suppressed") or []), "note": attention.get("note")},
        "ceiling": {"ceiling": ceiling.get("ceiling"), "why": ceiling.get("why"), "families": ceiling.get("families")},
        "debt": {"epistemic_open": len((debt.get("epistemic") or {}).get("open") or []),
                 "creative_open": len((debt.get("creative") or {}).get("open") or [])},
        "truth": "DERIVED_VIEW",
        "note": ("this describes the quality and limits of MIND's own records — not the quality of the film. "
                 "There is deliberately no single score: one number would hide which dimension is failing."),
    }


def dialogue_integrity_view(P, scene_ref):
    """MU-CLAIM-01: the dialogue of one scene, what each line has been recorded as CLAIMING, and MIND's
    verdict on each — CONSISTENT / SINCERE_BUT_FALSE / POSSIBLE_LIE_OR_ERROR.

    Composition only. The verdicts are the engine's; this adds no reasoning. Untagged lines are shown as
    UNTAGGED, never as CONSISTENT — an unchecked line is not an innocent one, and saying otherwise would be
    the same 'absence means fine' error the coverage surface refuses to make.
    """
    audit = P.cross.scene_knowledge_audit(scene_ref)
    by_line = {}
    for row in audit["checked"]:
        by_line.setdefault(row["line_id"], []).append(row)
    rows = []
    for line in sorted((l for l in P.character._load("dialogue").values() if l["scene_ref"] == scene_ref),
                       key=lambda l: l["recorded_at"]):
        try:
            speaker = P.universe.entity(line["character"])["display_name"]
        except UnknownEntity:   # MIND-NEXT-02
            speaker = line["character"]
        checks = by_line.get(line["line_id"], [])
        rows.append({"line_id": line["line_id"], "speaker": speaker, "text": line["text"],
                     "claims": [{"predicate": str(c.get("predicate", "")).lower().replace("_", " "),
                                 "value": str(c.get("value", "")).lower().replace("_", " ")}
                                for c in (line.get("claims") or [])],
                     "verdicts": [{"verdict": r["verdict"], "speaker_state": r["speaker_state"]} for r in checks],
                     "state": "UNTAGGED" if not checks else "CHECKED"})
    return {"scene_ref": scene_ref, "lines": rows, "flagged": len(audit["flagged"]),
            "checked": len(audit["checked"]), "untagged": sum(1 for r in rows if r["state"] == "UNTAGGED"),
            "truth": audit["truth"], "note": audit["note"]}


def character_arc_view(P, character_id):
    """MU-ARC-01: how a character's KNOWLEDGE changes across the film.

    MIND's arc engine spans seven dimensions (BELIEF, GOAL, BEHAVIOR, RELATIONSHIP, KNOWLEDGE, EMOTION,
    AGENCY) but only KNOWLEDGE can be derived from what the workstation collects. The other six need
    observations a human must record, and nobody has. So this surface reports the knowledge dimension and
    says plainly that it is ONE dimension of seven — a knowledge arc is not a character arc, and implying
    otherwise would be the most flattering lie this surface could tell.

    The propositions walked are the ones this character actually has acquisitions for: evidenced, not guessed.
    MIND does not decide what a character's arc is 'about'."""
    props, seen = [], set()
    for a in P.knowledge._load("acquisitions").values():
        if a["character"] != character_id:
            continue
        key = P.knowledge._pkey(a["proposition"])
        if key not in seen:
            seen.add(key)
            props.append(a["proposition"])
    arc = P.character.arc(character_id, dimensions=("KNOWLEDGE",), propositions=props)
    dim = arc["dimensions"]["KNOWLEDGE"]

    def _name(eid):
        try:
            return P.universe.entity(eid)["display_name"]
        except UnknownEntity:   # MIND-NEXT-02: only an unknown id falls back; a corrupt store must propagate
            return eid

    headings = {s["scene_ref"]: s["heading"] for s in P.report("scenes")["scenes"]}
    changes = []
    for ch in dim.get("changes") or []:
        p = ch["proposition"]
        changes.append({"subject": _name(p.get("subject")),
                        "fact": "%s = %s" % (str(p.get("predicate", "")).lower().replace("_", " "),
                                             str(p.get("value", "")).lower().replace("_", " ")),
                        "from": str(ch["from"]).lower().replace("_", " "),
                        "to": str(ch["to"]).lower().replace("_", " "),
                        "scene_ref": ch["at_scene"], "heading": headings.get(ch["at_scene"], ch["at_scene"])})
    return {"character": _name(character_id), "propositions_tracked": len(props), "changes": changes,
            "truth": dim.get("truth"), "note": arc.get("note"),
            "dimensions_available": 7, "dimensions_derivable": 1,
            "undrivable": ["BELIEF", "GOAL", "BEHAVIOR", "RELATIONSHIP", "EMOTION", "AGENCY"],
            "scope_note": ("this is the KNOWLEDGE dimension only — one of seven. The other six need character "
                           "observations that nobody has recorded, so MIND says nothing about them rather "
                           "than implying a complete arc.")}


def secrets_view(P):
    """MU-SECRET-01: every secret on record — who holds it, who is in the dark, whether the audience knows,
    and where it breaks. The secrets subsystem was built and exercised only by the demo fixture; no surface
    ever showed it, so every demo project carried invisible secret data.

    Reports at the LATEST anchored moment. Composition only; states are the engine's."""
    scenes = sorted((s for s in P.report("scenes")["scenes"] if s["story_time"] is not None),
                    key=lambda s: s["story_time"])
    at = scenes[-1]["story_time"] if scenes else None
    headings = {s["scene_ref"]: s["heading"] for s in P.report("scenes")["scenes"]}
    everyone = [c["id"] for c in character_catalogue(P)]

    def _name(eid):
        try:
            return P.universe.entity(eid)["display_name"]
        except UnknownEntity:   # MIND-NEXT-02: only an unknown id falls back; a corrupt store must propagate
            return eid

    out = []
    for sid, sec in sorted(P.knowledge._load("secrets").items()):
        if at is None:
            out.append({"secret_id": sid, "label": sec.get("label"), "unanchored": True,
                        "why": "no scene is anchored, so MIND cannot place who knows this when"})
            continue
        st = P.knowledge.secret_status(sid, at, everyone)
        reveals = []
        for r in sec.get("reveals") or []:
            reveals.append({"to": _name(r.get("to")), "from": _name(r.get("from")),
                            "scene_ref": r.get("scene_ref"),
                            "heading": headings.get(r.get("scene_ref"), r.get("scene_ref") or "—"),
                            "pathway": str(r.get("pathway", "")).lower()})
        prop = sec.get("proposition") or {}
        out.append({
            "secret_id": sid, "label": sec.get("label"), "unanchored": False,
            "fact": "%s = %s" % (str(prop.get("predicate", "")).lower().replace("_", " "),
                                 str(prop.get("value", "")).lower().replace("_", " ")),
            "knowers": [_name(c) for c in st.get("knowers") or []],
            "suspecters": [_name(c) for c in st.get("suspecters") or []],
            "false_believers": [_name(c) for c in st.get("false_believers") or []],
            "in_the_dark": [_name(c) for c in st.get("non_knowers") or []],
            "audience": str(st.get("audience", "UNKNOWN")).lower().replace("_", " "),
            "reveals": reveals, "still_secret": not reveals})
    return {"secrets": out, "at": at, "count": len(out), "truth": "DERIVED_VIEW" if at is not None else "UNKNOWN",
            "note": ("who knows a secret is computed from recorded acquisitions at the latest anchored moment. "
                     "MIND does not infer that a character 'must have guessed' — silence is not knowledge.")}

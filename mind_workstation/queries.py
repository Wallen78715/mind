"""MU-WORKSTATION-01 query layer.

Composes existing MindPlatform engine calls into the filmmaker-facing questions the directive lists (§038:
"who knows what when", "where does an object appear", etc.). It contains NO reasoning of its own (§004): every
value returned here is obtained by calling a real engine method. If a fact is wrong, it is wrong in the engine,
not here — this layer only orchestrates and shapes for display.

Read-only: nothing in this module writes to any store.
"""


def character_catalogue(P):
    """Every CHARACTER entity, by display name."""
    ents = P.universe._load("entities")
    chars = [{"id": eid, "name": e["display_name"]} for eid, e in ents.items()
             if e["kind"] == "CHARACTER" and not e["retired"]]
    return sorted(chars, key=lambda c: c["name"])


def _resolve_prop(P, prop):
    """Attach a human-readable subject name to a proposition for display, without mutating the stored form."""
    out = dict(prop)
    try:
        out["subject_name"] = P.universe.entity(prop["subject"])["display_name"]
    except Exception:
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
    knowledge = []
    for prop in _character_propositions(P, character_id):
        st = P.knowledge.state_of(character_id, prop, latest)
        knowledge.append({"proposition": _resolve_prop(P, prop), "state": st["state"], "truth": st["truth"]})
    knowledge.sort(key=lambda k: (k["proposition"]["predicate"], k["proposition"]["value"]))
    return {"id": character_id, "name": ent["display_name"], "appears_in": appears_in, "knowledge_at_latest": knowledge}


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

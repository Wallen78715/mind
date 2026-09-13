"""M3 — PERFORMANCE / BLOCKING / SPACE (Founder §045-§047).

DERIVED (MIND/<uid>/). Integrates character and world truth without owning
it: world/spatial truth comes from U1/U3, knowledge from U2, character state
from M2, scenes from M1.

  Space Graph          zones inside LOCATION entities; CONTAINS / ADJACENT_TO /
                       CONNECTED_TO / VISIBLE_FROM / REACHABLE_FROM read from U3
                       typed relations; distance only where a source states it
  Blocking             positions and moves per scene with evidence; entrances and
                       exits are moves from/to OFF; visibility between characters
                       only via explicit VISIBLE_FROM relations, else UNKNOWN
  Screen Geography     continuity of exits/entries across consecutive scenes in the
                       same location; findings with evidence, never repaired
  Micro-Beats          optional fine-grained beats where a source supports them;
                       scenes are never forced into beat segmentation
  Performance Brief    objective + knowledge + emotion + relationship + physical
                       condition + subtext + blocking (+ camera: UNKNOWN until M4);
                       output is PROPOSAL/INFERENCE — analysis, never direction canon

Unknown geometry stays unknown.
"""
import time
import uuid

from .ownership import GovernedStore, validate_universe_id

OFF = "OFF"
SCREEN_DIRECTIONS = ("LEFT", "RIGHT", "TOWARD", "AWAY", "UP", "DOWN", "UNKNOWN")


class StagingError(Exception):
    pass


class SourceRequired(StagingError):
    pass


def _id(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:12])


def _now():
    return time.time()


class StagingMind:
    FILES = {"zones": "zones.json", "positions": "blocking_positions.json", "moves": "blocking_moves.json",
             "beats": "micro_beats.json", "distances": "distances.json", "geo_findings": "geography_findings.json"}

    def __init__(self, runtime_root, universe, knowledge, film, character, causality, audit):
        self.universe = universe
        self.knowledge = knowledge
        self.film = film
        self.character = character
        self.causality = causality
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

    def _location(self, loc):
        e = self.universe.entity(loc)
        if e["kind"] not in ("LOCATION", "BUILDING", "VEHICLE"):
            raise StagingError("%s is not a location-like entity" % loc)
        return e

    def _character(self, cid):
        e = self.universe.entity(cid)
        if e["kind"] != "CHARACTER":
            raise StagingError("%s is not a CHARACTER" % cid)
        return e

    # -- space graph ------------------------------------------------------------
    def define_zone(self, location_id, zone, evidence_id, provenance):
        self._location(location_id)
        self._need(evidence_id, provenance, "ZONE_SOURCE_REQUIRED", location=location_id, zone=zone)
        zones = self._load("zones")
        key = "%s/%s" % (location_id, zone)
        zones[key] = {"zone_key": key, "location": location_id, "zone": zone, "evidence_ids": [evidence_id],
                      "provenance": provenance, "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("zones", zones)
        return dict(zones[key])

    def set_distance(self, zone_a, zone_b, distance, unit, evidence_id, provenance):
        """Distance only where a source states it; never derived from geometry guesses."""
        zones = self._load("zones")
        for z in (zone_a, zone_b):
            if z not in zones:
                raise StagingError("unknown zone %s" % z)
        self._need(evidence_id, provenance, "DISTANCE_SOURCE_REQUIRED", a=zone_a, b=zone_b)
        if isinstance(distance, bool) or not isinstance(distance, (int, float)) or distance < 0:
            raise StagingError("distance must be a non-negative number stated by a source")
        ds = self._load("distances")
        key = "|".join(sorted([zone_a, zone_b]))
        ds[key] = {"a": zone_a, "b": zone_b, "distance": float(distance), "unit": unit, "evidence_ids": [evidence_id],
                   "provenance": provenance, "truth": "OBSERVATION"}
        self._save("distances", ds)
        return dict(ds[key])

    def distance(self, zone_a, zone_b):
        d = self._load("distances").get("|".join(sorted([zone_a, zone_b])))
        if d is None:
            return {"a": zone_a, "b": zone_b, "distance": None, "truth": "UNKNOWN", "note": "unknown geometry stays unknown"}
        return dict(d)

    def space(self, location_id, at=None):
        """Space graph for a location: zones + U3 spatial relations (typed, evidence-backed)."""
        self._location(location_id)
        rels = {}
        for kind in ("CONTAINS", "ADJACENT_TO", "CONNECTED_TO", "VISIBLE_FROM", "REACHABLE_FROM"):
            rels[kind] = self.causality.spatial(location_id, kind, at=at)["relations"]
        zones = [z for z in self._load("zones").values() if z["location"] == location_id]
        return {"location": location_id, "zones": [z["zone"] for z in zones], "relations": rels,
                "truth": "OBSERVATION" if (zones or any(rels.values())) else "UNKNOWN"}

    # -- blocking ------------------------------------------------------------------
    def place(self, character_id, scene_ref, location_id, zone, evidence_id, provenance, beat=0):
        self._character(character_id)
        s = self.film.scene(scene_ref)
        if zone != OFF and "%s/%s" % (location_id, zone) not in self._load("zones"):
            raise StagingError("unknown zone %s/%s (define it from a source first)" % (location_id, zone))
        self._need(evidence_id, provenance, "POSITION_SOURCE_REQUIRED", character=character_id, scene_ref=scene_ref)
        ps = self._load("positions")
        pid = _id("pos")
        ps[pid] = {"pos_id": pid, "character": character_id, "scene_ref": scene_ref, "screen_order": s["screen_order"],
                   "location": location_id, "zone": zone, "beat": int(beat), "evidence_ids": [evidence_id],
                   "provenance": provenance, "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("positions", ps)
        return dict(ps[pid])

    def move(self, character_id, scene_ref, location_id, from_zone, to_zone, evidence_id, provenance, beat=0,
             screen_direction="UNKNOWN", objective=None):
        self._character(character_id)
        s = self.film.scene(scene_ref)
        zones = self._load("zones")
        for z in (from_zone, to_zone):
            if z != OFF and "%s/%s" % (location_id, z) not in zones:
                raise StagingError("unknown zone %s/%s" % (location_id, z))
        if screen_direction not in SCREEN_DIRECTIONS:
            raise StagingError("unknown screen direction %r" % (screen_direction,))
        self._need(evidence_id, provenance, "MOVE_SOURCE_REQUIRED", character=character_id, scene_ref=scene_ref)
        ms = self._load("moves")
        mid = _id("mov")
        ms[mid] = {"move_id": mid, "character": character_id, "scene_ref": scene_ref, "screen_order": s["screen_order"],
                   "location": location_id, "from": from_zone, "to": to_zone, "beat": int(beat),
                   "kind": "ENTRANCE" if from_zone == OFF else ("EXIT" if to_zone == OFF else "MOVE"),
                   "screen_direction": screen_direction, "objective": objective, "evidence_ids": [evidence_id],
                   "provenance": provenance, "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("moves", ms)
        return dict(ms[mid])

    def blocking(self, scene_ref):
        s = self.film.scene(scene_ref)
        pos = sorted((p for p in self._load("positions").values() if p["scene_ref"] == scene_ref), key=lambda p: (p["beat"], p["character"]))
        mov = sorted((m for m in self._load("moves").values() if m["scene_ref"] == scene_ref), key=lambda m: (m["beat"], m["character"]))
        return {"scene_ref": scene_ref, "positions": pos, "moves": mov,
                "entrances": [m for m in mov if m["kind"] == "ENTRANCE"], "exits": [m for m in mov if m["kind"] == "EXIT"],
                "truth": "OBSERVATION" if (pos or mov) else "UNKNOWN"}

    def can_see(self, a, b, scene_ref, beat=None):
        """Visibility between two characters at a scene: only through explicit
        VISIBLE_FROM / CONTAINS-same-zone evidence; otherwise UNKNOWN."""
        pa, pb = self._position_at(a, scene_ref, beat), self._position_at(b, scene_ref, beat)
        if pa is None or pb is None:
            return {"a": a, "b": b, "scene_ref": scene_ref, "visible": None, "truth": "UNKNOWN", "note": "position unknown"}
        if pa["zone"] == OFF or pb["zone"] == OFF:
            return {"a": a, "b": b, "scene_ref": scene_ref, "visible": False, "truth": "OBSERVATION", "note": "off"}
        if pa["location"] == pb["location"] and pa["zone"] == pb["zone"]:
            return {"a": a, "b": b, "scene_ref": scene_ref, "visible": True, "truth": "INFERENCE", "note": "same zone"}
        return {"a": a, "b": b, "scene_ref": scene_ref, "visible": None, "truth": "UNKNOWN",
                "note": "different zones; no VISIBLE_FROM evidence between zones is modelled"}

    def _position_at(self, character_id, scene_ref, beat=None):
        pos = [p for p in self._load("positions").values() if p["character"] == character_id and p["scene_ref"] == scene_ref
               and (beat is None or p["beat"] <= beat)]
        return max(pos, key=lambda p: p["beat"]) if pos else None

    # -- screen geography continuity ---------------------------------------------------
    def geography_continuity(self):
        """Exit zone at scene N vs entry zone at scene N+1 (same location, consecutive
        screen order): if both known and the zones are not CONNECTED_TO / equal, a
        finding is recorded with evidence. Never repaired."""
        scenes = sorted(self.film._load("scenes").values(), key=lambda s: s["screen_order"])
        moves = list(self._load("moves").values())
        findings = []
        for a, b in zip(scenes, scenes[1:]):
            exits = [m for m in moves if m["scene_ref"] == a["scene_ref"] and m["kind"] == "EXIT"]
            for ex in exits:
                ent = [m for m in moves if m["scene_ref"] == b["scene_ref"] and m["kind"] == "ENTRANCE"
                       and m["character"] == ex["character"] and m["location"] == ex["location"]]
                for en in ent:
                    if ex["from"] == en["to"]:
                        continue
                    conn = self._zones_connected(ex["location"], ex["from"], en["to"])
                    if conn is False:
                        findings.append({"finding_id": _id("geo"), "kind": "SCREEN_GEOGRAPHY_BREAK",
                                         "character": ex["character"], "from_scene": a["scene_ref"], "to_scene": b["scene_ref"],
                                         "exit_zone": ex["from"], "entry_zone": en["to"],
                                         "evidence": ex["evidence_ids"] + en["evidence_ids"], "truth": "INFERENCE",
                                         "repaired": False})
                    elif conn is None:
                        findings.append({"finding_id": _id("geo"), "kind": "SCREEN_GEOGRAPHY_UNKNOWN",
                                         "character": ex["character"], "from_scene": a["scene_ref"], "to_scene": b["scene_ref"],
                                         "exit_zone": ex["from"], "entry_zone": en["to"],
                                         "evidence": ex["evidence_ids"] + en["evidence_ids"], "truth": "UNKNOWN",
                                         "repaired": False})
        stored = self._load("geo_findings")
        for f in findings:
            stored[f["finding_id"]] = f
        self._save("geo_findings", stored)
        return {"findings": findings, "count": len(findings), "truth": "DERIVED_VIEW"}

    def _zones_connected(self, location_id, za, zb):
        """True/False only from explicit zone-connection evidence in distances or
        CONNECTED_TO relations on zone entities; None when unknown."""
        if za == zb:
            return True
        key = "|".join(sorted(["%s/%s" % (location_id, za), "%s/%s" % (location_id, zb)]))
        d = self._load("distances").get(key)
        if d is not None:
            return True
        z = self._load("zones")
        a, b = z.get("%s/%s" % (location_id, za)), z.get("%s/%s" % (location_id, zb))
        if a and b and a.get("connected_to") is not None:
            return zb in a["connected_to"]
        return None

    def connect_zones(self, location_id, za, zb, connected, evidence_id, provenance):
        zones = self._load("zones")
        for z in (za, zb):
            if "%s/%s" % (location_id, z) not in zones:
                raise StagingError("unknown zone %s/%s" % (location_id, z))
        self._need(evidence_id, provenance, "CONNECTION_SOURCE_REQUIRED", a=za, b=zb)
        for x, y in ((za, zb), (zb, za)):
            k = "%s/%s" % (location_id, x)
            lst = set(zones[k].get("connected_to") or [])
            if connected:
                lst.add(y)
            else:
                lst.discard(y)
            zones[k]["connected_to"] = sorted(lst)
            zones[k].setdefault("connection_evidence", []).append(evidence_id)
        self._save("zones", zones)
        return {"location": location_id, "a": za, "b": zb, "connected": bool(connected), "truth": "OBSERVATION"}

    # -- micro-beats -----------------------------------------------------------------------
    def beat(self, scene_ref, index, description, characters, evidence_id, provenance):
        self.film.scene(scene_ref)
        for c in characters:
            self._character(c)
        self._need(evidence_id, provenance, "BEAT_SOURCE_REQUIRED", scene_ref=scene_ref, index=index)
        bs = self._load("beats")
        bid = _id("bt")
        bs[bid] = {"beat_id": bid, "scene_ref": scene_ref, "index": int(index), "description": description,
                   "characters": sorted(characters), "evidence_ids": [evidence_id], "provenance": provenance,
                   "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("beats", bs)
        return dict(bs[bid])

    def beats(self, scene_ref):
        self.film.scene(scene_ref)
        bs = sorted((b for b in self._load("beats").values() if b["scene_ref"] == scene_ref), key=lambda b: b["index"])
        return {"scene_ref": scene_ref, "beats": bs, "segmented": bool(bs), "truth": "OBSERVATION" if bs else "UNKNOWN",
                "note": None if bs else "no beat segmentation imposed; none supported by a source"}

    # -- performance brief ----------------------------------------------------------------------
    def performance_brief(self, character_id, scene_ref, propositions=(), actions=()):
        """Everything the Mind can support about a character in a scene, each
        element carrying its own truth class. Output is a PROPOSAL: analysis for
        a director, never direction canon."""
        self._character(character_id)
        s = self.film.scene(scene_ref)
        brief = {"character": character_id, "scene_ref": scene_ref, "truth": "PROPOSAL",
                 "note": "analysis/proposal only; approval belongs to the authority pathway"}
        goals = [o for o in self.character._load("arc").values() if o["character"] == character_id
                 and o["dimension"] == "GOAL" and o["screen_order"] <= s["screen_order"]]
        brief["objective"] = ({"value": max(goals, key=lambda o: o["screen_order"])["value"], "truth": "OBSERVATION"}
                              if goals else {"value": None, "truth": "UNKNOWN"})
        brief["motives"] = {a: self.character.why(character_id, scene_ref, a) for a in actions}
        if s["story_time"] is None:
            brief["knowledge"] = {"truth": "UNKNOWN", "note": "scene story time unknown; knowledge cannot be placed"}
            brief["physical"] = {"truth": "UNKNOWN"}
        else:
            brief["knowledge"] = {self.knowledge._pkey(p): self.knowledge.state_of(character_id, p, s["story_time"], s["branch"])["state"]
                                  for p in propositions}
            ws = self.universe.world_state(s["story_time"], branch=s["branch"])
            phys = [f for f in ws["facts"] if f["subject"] == character_id and f["predicate"] in ("condition", "injury", "status")]
            brief["physical"] = ({"facts": phys, "truth": "OBSERVATION"} if phys else {"facts": [], "truth": "UNKNOWN"})
        emo = [e for e in self.character._load("emotion").values() if e["character"] == character_id and e["scene_ref"] == scene_ref]
        brief["emotion"] = ({k: emo[-1][k] for k in ("state", "intensity_band", "cause", "evidence_ids")} | {"truth": "OBSERVATION"}
                            if emo else {"truth": "UNKNOWN"})
        others = [c for c in s["characters"] if c != character_id]
        brief["relationships"] = {o: self.character.relationship(character_id, o)["dimensions"] for o in others}
        lines = [l for l in self.character._load("dialogue").values() if l["character"] == character_id and l["scene_ref"] == scene_ref]
        subs = [st for st in self.character._load("subtext").values() if st["line_id"] in {l["line_id"] for l in lines}]
        brief["subtext"] = [{"line_id": st["line_id"], "meaning": st["intended_meaning"], "basis": st["basis"], "truth": "CREATIVE_JUDGMENT"} for st in subs]
        bl = self.blocking(scene_ref)
        brief["blocking"] = {"positions": [p for p in bl["positions"] if p["character"] == character_id],
                             "moves": [m for m in bl["moves"] if m["character"] == character_id], "truth": bl["truth"]}
        brief["camera"] = {"truth": "UNKNOWN", "note": "camera intelligence arrives in M4"}
        return brief

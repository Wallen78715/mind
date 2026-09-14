"""SOURCE INGESTION — Fountain screenplays into the Universe and the Mind.

The first real source path. Everything it produces is OBSERVATION with a
provenance envelope whose source_id and source_version are the content hash
of the text (§3.2): change one byte and every derived record becomes STALE.

Conservative by design (DO NOT GUESS):
  * scene headings only when a line starts with INT./EXT./INT./EXT./EST./I/E.
    (or is forced with a leading '.'); location and time-of-day are split on
    ' - ' only when present, otherwise time-of-day is UNKNOWN
  * a character cue is an all-caps line between a blank line and a non-blank
    line; extensions such as (V.O.) / (O.S.) / (CONT'D) are stripped and kept
  * dialogue follows a cue until a blank line; lines in (...) are parentheticals
  * transitions are all-caps lines ending in 'TO:'
  * a title page is 'Key: value' lines before the first blank line
  * anything else is ACTION; anything the parser is unsure about is UNPARSED
    and reported, never silently dropped

Ingestion registers scenes in SCREEN order with story time UNKNOWN (a script
gives the order the audience sees, not when things happen), creates LOCATION
and CHARACTER entities once, refuses to resolve ambiguous names silently, and
records every dialogue line with an evidence id of the form
fountain:<hash12>#S<scene>:L<line>. Nothing is promoted, nothing is canon.
"""
import hashlib
import re
import time

from .epistemic import make_provenance
from .universe import UnknownEntity

HEADING_RE = re.compile(r"^(?P<prefix>INT\./EXT\.|INT/EXT\.|INT\.|EXT\.|EST\.|I/E\.)\s*(?P<rest>.+)$", re.I)
TRANSITION_RE = re.compile(r"^[A-Z0-9 .,'\-]+TO:$")
EXTENSION_RE = re.compile(r"\s*\((V\.O\.|O\.S\.|O\.C\.|CONT'D|CONT’D|OFF|ON PHONE|INTO PHONE)\)\s*$", re.I)
CUE_RE = re.compile(r"^[A-Z0-9][A-Z0-9 .'\-]*$")
TITLE_KEYS = ("title", "credit", "author", "authors", "source", "draft date", "date", "contact", "notes", "copyright")


def source_of(text, name="screenplay.fountain"):
    h = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return {"source_id": "fountain:" + h[:12], "source_version": h, "kind": "FOUNTAIN", "name": name,
            "bytes": len(text.encode("utf-8")), "sha256": h}


def parse_fountain(text):
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out = {"title_page": {}, "scenes": [], "transitions": [], "unparsed": [], "characters": {}, "line_count": len(lines)}
    i = 0
    # title page: Key: value lines until the first blank line
    if lines and ":" in lines[0] and lines[0].split(":", 1)[0].strip().lower() in TITLE_KEYS:
        while i < len(lines) and lines[i].strip():
            if ":" in lines[i]:
                k, v = lines[i].split(":", 1)
                out["title_page"][k.strip().lower()] = v.strip()
            else:
                out["unparsed"].append({"line": i + 1, "text": lines[i], "reason": "title page line without key"})
            i += 1
    scene = None
    line_no = 0
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()
        prev_blank = i == 0 or not lines[i - 1].strip()
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if not s:
            i += 1
            continue
        forced = s.startswith(".") and not s.startswith("..")
        m = HEADING_RE.match(s[1:].strip() if forced else s)
        if m or forced:
            rest = (m.group("rest") if m else s[1:]).strip()
            prefix = (m.group("prefix").upper() if m else "FORCED")
            loc, tod = rest, None
            if " - " in rest:
                loc, tod = rest.rsplit(" - ", 1)
                loc, tod = loc.strip(), tod.strip()
            scene = {"index": len(out["scenes"]) + 1, "heading": s, "int_ext": prefix.rstrip("."), "location": loc,
                     "time_of_day": tod, "elements": [], "characters": [], "source_line": i + 1}
            out["scenes"].append(scene)
            line_no = 0
            i += 1
            continue
        if scene is None:
            out["unparsed"].append({"line": i + 1, "text": raw, "reason": "text before the first scene heading"})
            i += 1
            continue
        if TRANSITION_RE.match(s):
            out["transitions"].append({"after_scene": scene["index"], "text": s, "line": i + 1})
            i += 1
            continue
        ext = None
        cue = s
        em = EXTENSION_RE.search(cue)
        if em:
            ext = em.group(1).upper()
            cue = cue[:em.start()].strip()
        if prev_blank and nxt and CUE_RE.match(cue) and not cue.endswith(":") and len(cue) <= 40 and any(ch.isalpha() for ch in cue):
            # character cue + dialogue block
            name = cue.rstrip("^").strip()
            j = i + 1
            block = []
            while j < len(lines) and lines[j].strip():
                t = lines[j].strip()
                line_no += 1
                if t.startswith("(") and t.endswith(")"):
                    block.append({"kind": "PARENTHETICAL", "text": t, "line": j + 1, "n": line_no})
                else:
                    block.append({"kind": "DIALOGUE", "text": t, "line": j + 1, "n": line_no})
                j += 1
            scene["elements"].append({"kind": "CUE", "character": name, "extension": ext, "line": i + 1, "block": block})
            if name not in scene["characters"]:
                scene["characters"].append(name)
            out["characters"].setdefault(name, []).append(scene["index"])
            i = j
            continue
        if CUE_RE.match(cue) and len(cue) <= 40 and any(ch.isalpha() for ch in cue) and not nxt:
            out["unparsed"].append({"line": i + 1, "text": raw, "reason": "all-caps line with no dialogue after it: cue or shouted action? not guessed"})
            i += 1
            continue
        line_no += 1
        scene["elements"].append({"kind": "ACTION", "text": s, "line": i + 1, "n": line_no})
        i += 1
    return out


class IngestError(Exception):
    pass


class FountainIngestor:
    """Populates Universe/Film/Character stores from a parsed screenplay."""

    def __init__(self, universe, film, character, audit):
        self.universe = universe
        self.film = film
        self.character = character
        self.audit = audit

    def _prov(self, src, derivation):
        return make_provenance(src["source_id"], "SCREENPLAY", self.universe.universe_id, src["source_version"],
                               derivation, source_family=src["source_id"])

    def ingested_sources(self):
        """Which screenplay versions already have scenes in this universe."""
        seen = {}
        for sc in self.film._load("scenes").values():
            pv = sc.get("provenance") or {}
            if pv.get("source_type") == "SCREENPLAY":
                seen.setdefault((pv.get("source_id"), pv.get("source_version")), []).append(sc["scene_ref"])
        return seen

    def ingest(self, text, name="screenplay.fountain", scene_prefix="S"):
        src = source_of(text, name)
        seen = self.ingested_sources()
        if (src["source_id"], src["source_version"]) in seen:
            return {"source": src, "already_ingested": True, "scenes": 0, "lines": 0, "truth": "OBSERVATION",
                    "existing_scenes": sorted(seen[(src["source_id"], src["source_version"])]), "promoted": []}
        if seen:
            self.audit.append({"event": "INGEST_REFUSED", "universe_id": self.universe.universe_id, "source": src["source_id"],
                               "reason": "another screenplay version is already ingested; draft supersession is not built"})
            raise IngestError("a different screenplay version is already ingested (%s); re-deriving a new draft over "
                              "existing scenes is NOT BUILT — recorded as debt, not guessed" % sorted({k[0] for k in seen}))
        parsed = parse_fountain(text)
        report = {"source": src, "scenes": 0, "characters_created": [], "characters_resolved": [],
                  "ambiguous_names": [], "locations_created": [], "lines": 0, "unparsed": parsed["unparsed"],
                  "transitions": len(parsed["transitions"]), "title_page": parsed["title_page"],
                  "story_time": "UNKNOWN for every scene (a script gives screen order, not story time)",
                  "truth": "OBSERVATION", "promoted": []}
        ent_by_name = {}
        loc_by_name = {}
        for sc in parsed["scenes"]:
            ref = "%s%d" % (scene_prefix, sc["index"])
            # locations
            loc_id = None
            if sc["location"]:
                key = sc["location"].upper()
                if key in loc_by_name:
                    loc_id = loc_by_name[key]
                else:
                    r = self.universe.resolve_name(sc["location"])
                    if r["resolution"] == "UNIQUE":
                        loc_id = r["candidates"][0]
                    elif r["resolution"] == "AMBIGUOUS":
                        report["ambiguous_names"].append({"name": sc["location"], "candidates": r["candidates"], "scene": ref})
                    else:
                        loc_id = self.universe.create_entity("LOCATION", sc["location"], self._prov(src, "scene heading %s" % ref))["entity_id"]
                        report["locations_created"].append(sc["location"])
                    loc_by_name[key] = loc_id
            # characters
            char_ids = []
            for name in sc["characters"]:
                if name in ent_by_name:
                    cid = ent_by_name[name]
                else:
                    r = self.universe.resolve_name(name)
                    if r["resolution"] == "UNIQUE" and self.universe.entity(r["candidates"][0])["kind"] == "CHARACTER":
                        cid = r["candidates"][0]
                        report["characters_resolved"].append(name)
                    elif r["resolution"] == "AMBIGUOUS":
                        report["ambiguous_names"].append({"name": name, "candidates": r["candidates"], "scene": ref})
                        cid = None
                    else:
                        cid = self.universe.create_entity("CHARACTER", name, self._prov(src, "character cue in %s" % ref))["entity_id"]
                        report["characters_created"].append(name)
                    ent_by_name[name] = cid
                if cid:
                    char_ids.append(cid)
            scene_rec = self.film.register_scene(ref, sc["index"], None, self._prov(src, "scene %d heading line %d" % (sc["index"], sc["source_line"])),
                                                 characters=char_ids, heading=sc["heading"])
            report["scenes"] += 1
            report.setdefault("scene_locations", {})[ref] = loc_id   # the film graph has no LOCATION node kind; recorded, not invented
            # dialogue lines
            for el in sc["elements"]:
                if el["kind"] != "CUE" or not ent_by_name.get(el["character"]):
                    continue
                for b in el["block"]:
                    if b["kind"] != "DIALOGUE":
                        continue
                    ev = "%s#%s:L%d" % (src["source_id"], ref, b["n"])
                    self.character.record_line(ent_by_name[el["character"]], ref, b["text"], ev,
                                               self._prov(src, "dialogue line %d" % b["line"]))
                    report["lines"] += 1
        self.audit.append({"event": "SOURCE_INGESTED", "universe_id": self.universe.universe_id, "source": src["source_id"],
                           "version": src["source_version"], "scenes": report["scenes"], "lines": report["lines"],
                           "unparsed": len(report["unparsed"]), "ambiguous": len(report["ambiguous_names"])})
        return report

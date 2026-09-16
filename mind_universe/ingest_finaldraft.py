"""FINAL DRAFT (FDX) SCREENPLAY INGESTION — a second real screenplay source format.

A Final Draft document is DATA, exactly like a Fountain one. The XML is parsed defensively: DTDs, external
entities and external references are all forbidden (defusedxml), so a hostile file cannot expand, read local
files, or reach the network through parsing alone. Only recognised paragraph types become structure (Scene
Heading, Character, Dialogue, Parenthetical); everything else is content, never guessed into structure.
Screen order comes from document order; story time is UNKNOWN until anchored by evidence, exactly as for
Fountain. A universe holds at most one live screenplay of EITHER format at a time — ingesting Final Draft
after Fountain (or the reverse) is refused, not merged, using the same source_type=="SCREENPLAY" check
Fountain ingestion already relies on.

KNOWN LIMITATION (disclosed, not silent): draft-to-draft supersession — re-ingesting a CHANGED version of the
SAME Final Draft document — is not built. It is refused like any other second document, not diffed. Fountain's
supersession machinery (mind_universe.ingest.FountainIngestor) is closely tied to its own parsed-scene shape;
extending it to Final Draft is future work, not attempted here.
"""
import hashlib
import re
import time
import unicodedata

import defusedxml.common as _dxc
from defusedxml.ElementTree import ParseError, fromstring

from .epistemic import make_provenance

SCENE_HEADING, CHARACTER, DIALOGUE, PARENTHETICAL = "Scene Heading", "Character", "Dialogue", "Parenthetical"
DIALOGUE_TYPES = (DIALOGUE, PARENTHETICAL)
_TIME_OF_DAY_RE = re.compile(r"-\s*([A-Z][A-Z .]*?)\s*$")
_NAME_RE = re.compile(r"^[A-Z0-9 .'\-]+$")
MAX_SOURCE_BYTES = 16 * 1024 * 1024


class FinalDraftParseError(Exception):
    pass


class FinalDraftIngestError(Exception):
    pass


def _slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "document"


def _clean(s):
    """Control/format Unicode characters (RTL overrides, zero-width, BOM...) never contribute to structure
    or content — the same discipline the Fountain parser applies to a whole line."""
    return "" if any(unicodedata.category(ch) in ("Cc", "Cf") for ch in s) else s


def _para_text(para):
    parts = [_clean("".join(t.itertext())) for t in para.findall("Text")]
    return "".join(parts).strip()


def source_of(xml_bytes, name="screenplay.fdx"):
    h = hashlib.sha256(xml_bytes).hexdigest()
    return {"source_id": "finaldraft:" + _slug(name), "source_version": h, "kind": "FINALDRAFT", "name": name,
            "bytes": len(xml_bytes), "sha256": h, "version12": h[:12]}


def ingested_screenplay_sources(film):
    """Every (source_id, source_version) already live in this universe as a SCREENPLAY, regardless of which
    ingestor produced it — the invariant is format-agnostic, so Fountain and Final Draft share one seat."""
    seen = {}
    for sc in film._load("scenes").values():
        pv = sc.get("provenance") or {}
        if pv.get("source_type") == "SCREENPLAY":
            seen.setdefault((pv.get("source_id"), pv.get("source_version")), []).append(sc["scene_ref"])
    return seen


def parse_finaldraft(xml_bytes):
    """Returns {"scenes": [...], "unparsed": [...]}. Never raises for well-formed-but-empty input.
    A scene: {"heading", "time_of_day", "characters": [...], "lines": [{"character","text","n"}], "n"}."""
    try:
        root = fromstring(xml_bytes, forbid_dtd=True, forbid_entities=True, forbid_external=True)
    except (ParseError, _dxc.DTDForbidden, _dxc.EntitiesForbidden, _dxc.ExternalReferenceForbidden) as e:
        raise FinalDraftParseError("not safely parseable XML: %s" % type(e).__name__)
    if root.tag != "FinalDraft":
        raise FinalDraftParseError("root element is %r, not FinalDraft" % root.tag)
    content = root.find("Content")
    if content is None:
        return {"scenes": [], "unparsed": []}
    scenes, unparsed = [], []
    cur, cur_speaker = None, None
    for n, para in enumerate(content.findall("Paragraph")):
        ptype = para.get("Type") or ""
        text = _para_text(para)
        if not text:
            continue
        if ptype == SCENE_HEADING:
            heading = text.upper()
            m = _TIME_OF_DAY_RE.search(heading)
            cur = {"heading": heading, "time_of_day": m.group(1).strip() if m else None, "characters": [], "lines": [], "n": n}
            scenes.append(cur)
            cur_speaker = None
        elif ptype == CHARACTER:
            if cur is None:
                unparsed.append({"paragraph": n, "reason": "character cue before any scene heading"})
                continue
            nm = re.sub(r"\(.*?\)", "", text).strip().rstrip(":").strip()
            if not nm or not _NAME_RE.match(nm):
                unparsed.append({"paragraph": n, "reason": "character cue is not a plain uppercase name; not guessed"})
                cur_speaker = None
                continue
            cur_speaker = nm
            if nm not in cur["characters"]:
                cur["characters"].append(nm)
        elif ptype in DIALOGUE_TYPES:
            if cur is None or cur_speaker is None:
                unparsed.append({"paragraph": n, "reason": "dialogue/parenthetical with no open character cue"})
                continue
            if ptype == DIALOGUE:
                cur["lines"].append({"character": cur_speaker, "text": text, "n": n})
        else:
            cur_speaker = None   # Action, Transition, Shot, General...: content, never structure
    return {"scenes": scenes, "unparsed": unparsed}


class FinalDraftIngestor:
    def __init__(self, universe, film, character, audit, evidence_registry=None):
        self.universe, self.film, self.character, self.audit = universe, film, character, audit
        self.evidence_registry = evidence_registry

    def _prov(self, src, derivation):
        return make_provenance(src["source_id"], "SCREENPLAY", self.universe.universe_id, src["source_version"],
                               derivation, source_family=src["source_id"])

    def ingest(self, xml, name="screenplay.fdx", scene_prefix="S"):
        if isinstance(xml, str):
            xml = xml.encode("utf-8")
        if not isinstance(xml, (bytes, bytearray)):
            raise FinalDraftIngestError("Final Draft ingestion needs bytes or str (got %s); nothing ingested" % type(xml).__name__)
        xml = bytes(xml)
        if len(xml) > MAX_SOURCE_BYTES:
            self.audit.append({"event": "INGEST_REFUSED", "universe_id": self.universe.universe_id, "source": name,
                               "reason": "oversized input (> %d bytes); refused, not truncated" % MAX_SOURCE_BYTES})
            raise FinalDraftIngestError("oversized Final Draft document (> %d bytes): refused, not truncated" % MAX_SOURCE_BYTES)
        src = source_of(xml, name)
        seen = ingested_screenplay_sources(self.film)
        if (src["source_id"], src["source_version"]) in seen:
            return {"source": src, "already_ingested": True, "scenes": 0, "lines": 0, "unparsed": [], "truth": "OBSERVATION",
                    "existing_scenes": sorted(seen[(src["source_id"], src["source_version"])]), "promoted": []}
        other_docs = sorted({k[0] for k in seen if k[0] != src["source_id"]})
        if other_docs:
            self.audit.append({"event": "INGEST_REFUSED", "universe_id": self.universe.universe_id, "source": src["source_id"],
                               "reason": "a different screenplay document is already ingested; multi-document universes are not built"})
            raise FinalDraftIngestError("a different screenplay document is already ingested (%s); multi-document universes "
                                        "are NOT BUILT — recorded as debt, not guessed" % other_docs)
        if any(k[0] == src["source_id"] for k in seen):
            raise FinalDraftIngestError("a changed version of %s is already live; Final Draft draft supersession is "
                                        "NOT BUILT (known limitation) — re-ingest as a differently named document if this "
                                        "is intentionally a new draft, or use Fountain, which supports supersession" % src["source_id"])
        try:
            parsed = parse_finaldraft(xml)
        except FinalDraftParseError as e:
            raise FinalDraftIngestError(str(e))
        if self.evidence_registry is not None:
            self.evidence_registry.register_source("%s@%s" % (src["source_id"], src["version12"]), "SCREENPLAY",
                                                    src["source_version"], "ingest:%s" % name,
                                                    description="Final Draft document %s" % src["source_id"], sha256=src["sha256"])
            if not any(x["source_id"] == "ingest:" for x in self.evidence_registry.sources()["sources"]):
                self.evidence_registry.register_source("ingest:", "OTHER", "1", "mind_universe.ingest_finaldraft",
                                                        description="ingestion events", family_prefix=True)
        report = {"source": src, "scenes": 0, "lines": 0, "characters_created": [], "characters_resolved": [],
                  "ambiguous_names": [], "unparsed": list(parsed["unparsed"]), "truth": "OBSERVATION", "promoted": [],
                  "known_limitation": "Final Draft draft supersession is not built (see module docstring)"}
        ent_by_name = {}
        for sc_index, sc in enumerate(parsed["scenes"], start=1):
            ref = "%s%d" % (scene_prefix, sc_index)
            char_ids = []
            for nm in sc["characters"]:
                if nm in ent_by_name:
                    cid = ent_by_name[nm]
                else:
                    r = self.universe.resolve_name(nm)
                    if r["resolution"] == "UNIQUE" and self.universe.entity(r["candidates"][0])["kind"] == "CHARACTER":
                        cid = r["candidates"][0]
                        report["characters_resolved"].append(nm)
                    elif r["resolution"] == "AMBIGUOUS":
                        report["ambiguous_names"].append({"name": nm, "candidates": r["candidates"], "scene": ref})
                        cid = None
                    else:
                        cid = self.universe.create_entity("CHARACTER", nm, self._prov(src, "character cue in %s" % ref))["entity_id"]
                        report["characters_created"].append(nm)
                    ent_by_name[nm] = cid
                if cid:
                    char_ids.append(cid)
            self.film.register_scene(ref, sc_index, None, self._prov(src, "scene heading, paragraph %d" % sc["n"]),
                                     characters=char_ids, heading=sc["heading"])
            report["scenes"] += 1
            for ln in sc["lines"]:
                cid = ent_by_name.get(ln["character"])
                if not cid:
                    continue
                ev = "%s@%s#%s:P%d" % (src["source_id"], src["version12"], ref, ln["n"])
                self.character.record_line(cid, ref, ln["text"], ev, self._prov(src, "dialogue, paragraph %d" % ln["n"]))
                report["lines"] += 1
        self.audit.append({"event": "SOURCE_INGESTED", "kind": "FINALDRAFT", "universe_id": self.universe.universe_id,
                           "source": src["source_id"], "version": src["version12"], "scenes": report["scenes"], "lines": report["lines"],
                           "unparsed": len(report["unparsed"]), "ambiguous": len(report["ambiguous_names"])})
        return report

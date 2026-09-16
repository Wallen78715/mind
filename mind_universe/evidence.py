"""EVIDENCE REGISTRY — every evidence id must resolve to a registered source.

Until now "evidence required" meant "a non-empty string". This registry makes
evidence ids verifiable: an id resolves when it matches a registered source
exactly or begins with a registered source FAMILY prefix (e.g. `dir:` for a
director's notes). Resolution returns the source, its version and the locator
inside it; anything else is DANGLING. The epistemic auditor (§5.1) reports
DANGLING_EVIDENCE per record; nothing is repaired.

Grammar:  evidence_id := <source_id_or_family_prefix><locator?>
          "fountain:1f3a9b2c7e4d#S3:L12"  -> source fountain:1f3a9b2c7e4d, locator S3:L12
          "dir:note5"                     -> family dir:  , locator note5
Registering a source needs who supplied it and a version string.
"""
import time

from .ownership import GovernedStore, validate_universe_id

SOURCE_KINDS = ("SCREENPLAY", "BIBLE", "NOTES", "SHOTLIST", "FLOORPLAN", "SCHEDULE", "BUDGET", "DAILIES",
                "CONTINUITY_LOG", "EDL", "MUSIC", "RIGHTS", "REVIEW", "LOCATION_SCOUT", "OTHER")


class EvidenceError(Exception):
    pass


def _now():
    return time.time()


class EvidenceRegistry:
    FILE = "evidence_sources.json"

    def __init__(self, runtime_root, universe, audit):
        self.universe = universe
        self.universe_id = validate_universe_id(universe.universe_id)
        self.audit = audit
        self.store = GovernedStore(runtime_root, "MIND", self.universe_id, audit)

    def _load(self):
        return self.store.read_json(self.FILE, {})

    def _save(self, d):
        self.store.write_json(self.FILE, d)

    def register_source(self, source_id, kind, version, supplied_by, description="", family_prefix=False, sha256=None):
        """Register a source (exact id) or a source family (prefix). Needs kind,
        version and supplier; registering the same id again with a different
        version is refused (versions are new registrations, not overwrites)."""
        if kind not in SOURCE_KINDS:
            raise EvidenceError("unknown source kind %r" % (kind,))
        if not source_id or not version or not supplied_by:
            self.audit.append({"event": "EVIDENCE_SOURCE_REFUSED", "universe_id": self.universe_id, "source_id": source_id,
                               "reason": "source_id, version and supplied_by are required"})
            raise EvidenceError("a source needs an id, a version and a supplier")
        def _register(reg):
            if source_id in reg and reg[source_id]["version"] != version:
                self.audit.append({"event": "EVIDENCE_SOURCE_REFUSED", "universe_id": self.universe_id, "source_id": source_id,
                                   "reason": "already registered at version %s" % reg[source_id]["version"]})
                raise EvidenceError("source %s is registered at version %s; register a new id for a new version"
                                    % (source_id, reg[source_id]["version"]))
            reg[source_id] = {"source_id": source_id, "kind": kind, "version": version, "supplied_by": supplied_by,
                              "description": description, "family_prefix": bool(family_prefix), "sha256": sha256,
                              "truth": "OBSERVATION", "registered_at": _now()}
            return dict(reg[source_id])
        # check-then-act under the namespace lock: concurrent registrations never lose each other
        return self.store.mutate(self.FILE, _register)

    def resolve(self, evidence_id):
        """RESOLVED (source, version, locator) or DANGLING. Longest match wins;
        an exact source id beats a family prefix of the same length."""
        if not isinstance(evidence_id, str) or not evidence_id:
            return {"evidence_id": evidence_id, "status": "DANGLING", "reason": "empty or non-string evidence id"}
        reg = self._load()
        best = None
        for sid, src in reg.items():
            if src["family_prefix"]:
                # a family is not evidence by itself: the id must continue past the prefix
                if evidence_id.startswith(sid) and len(evidence_id) > len(sid):
                    cand = (len(sid), 0, sid)
                else:
                    continue
            elif evidence_id == sid or evidence_id.startswith(sid + "#"):
                cand = (len(sid), 1, sid)
            else:
                continue
            if best is None or cand > best:
                best = cand
        if best is None:
            return {"evidence_id": evidence_id, "status": "DANGLING", "reason": "no registered source matches"}
        sid = best[2]
        src = reg[sid]
        locator = evidence_id[len(sid):]
        locator = locator[1:] if locator.startswith("#") else locator
        return {"evidence_id": evidence_id, "status": "RESOLVED", "source_id": sid, "kind": src["kind"],
                "version": src["version"], "supplied_by": src["supplied_by"], "locator": locator or None,
                "family": src["family_prefix"], "truth": "OBSERVATION"}

    def audit_records(self, records):
        """records: iterable of (store, record_id, record). Every evidence id in
        `evidence_ids` / `evidence` / `evidence_id` fields is resolved.

        Only strings that LOOK LIKE an evidence-source citation are checked: every registered source or
        family in this registry is created as `<family>:<slug>[@<version12>][#<locator>]` and so always
        contains ':'. An internal record cross-reference (e.g. causality.detect_contradictions()'s
        evidence={"facts": ["fct_xxx", ...]}, pointing at the Mind's OWN fact/event/relation records, not at
        source material) never contains ':' and is a different kind of 'evidence' — record-to-record
        provenance within the Mind's own graph, not a source citation — so it is not swept here."""
        findings = []
        checked = 0
        for fn, rid, rec in records:
            ids = []
            for key in ("evidence_ids", "evidence"):
                v = rec.get(key)
                if isinstance(v, list):
                    ids += [x for x in v if isinstance(x, str)]
                elif isinstance(v, dict):
                    for vv in v.values():
                        ids += [x for x in vv if isinstance(x, str)] if isinstance(vv, list) else ([vv] if isinstance(vv, str) else [])
            if isinstance(rec.get("evidence_id"), str):
                ids.append(rec["evidence_id"])
            ids = [e for e in ids if ":" in e]
            for e in ids:
                checked += 1
                r = self.resolve(e)
                if r["status"] != "RESOLVED":
                    findings.append({"kind": "DANGLING_EVIDENCE", "store": fn, "record": rid, "evidence_id": e,
                                     "reason": r["reason"], "truth": "INFERENCE"})
        return {"checked": checked, "findings": findings, "count": len(findings), "truth": "DERIVED_VIEW",
                "note": "dangling evidence is reported, never repaired; the record keeps its class"}

    def sources(self):
        return {"sources": sorted(self._load().values(), key=lambda s: s["registered_at"]), "truth": "OBSERVATION"}

"""CM-02B World Model — persistent epistemic layer.

Machine semantics, not prose labels: typed claims with authority class,
provenance, evidence linkage, derived (never settable) strength,
temporal currentness, explicit contradictions that preserve both sides,
and query paths for "how do you know / who said / when verified / what
contradicts / what would change your mind / what don't we know".

Hard rules:
- FOUNDER_* claims require an actual founder authority statement as
  source. Captain can NEVER derive FOUNDER_APPROVAL (or any FOUNDER_*
  claim) from inference, confidence, patterns or evaluations.
- Confidence never transforms an inference into a fact: claim_type is
  immutable; promotion to OBSERVED_FACT requires qualifying evidence
  through promote_to_observed_fact(), which creates a NEW superseding
  claim with its own provenance.
- Strength is DERIVED from evidence rules; there is no setter.
- Contradictions never silently overwrite: both claims persist; only
  authority/evidence rules resolve.
"""
import time
import uuid

CLAIM_TYPES = (
    "FOUNDER_FACT", "FOUNDER_INSTRUCTION", "FOUNDER_PREFERENCE",
    "FOUNDER_APPROVAL", "FOUNDER_REJECTION", "FOUNDER_REVOCATION",
    "OBSERVED_FACT", "DERIVED_INFERENCE", "CAPTAIN_BELIEF",
    "CAPTAIN_PREDICTION", "CAPTAIN_RECOMMENDATION",
    "SYSTEM_STATE", "CAPABILITY_STATE", "EXTERNAL_CLAIM", "UNKNOWN",
)
FOUNDER_TYPES = tuple(t for t in CLAIM_TYPES if t.startswith("FOUNDER_"))

EVIDENCE_CLASSES = (
    "REPOSITORY_EVIDENCE", "TEST_EVIDENCE", "RUNTIME_EVIDENCE",
    "FOUNDER_STATEMENT", "FOUNDER_APPROVAL", "DOCUMENT_EVIDENCE",
    "PROVIDER_RESULT", "EXTERNAL_SOURCE", "AUDIT_EVIDENCE",
    "ARTIFACT_EVIDENCE",
)

STRENGTH_ORDER = ("NONE", "ASSERTED", "SUPPORTED", "VERIFIED", "PROVEN",
                  "PROVEN_WITH_LIMITATION")

CURRENTNESS = ("CURRENT", "STALE", "SUPERSEDED", "REVOKED", "CONTRADICTED",
               "UNKNOWN_CURRENTNESS")

_STRONG_CLASSES = {"REPOSITORY_EVIDENCE", "TEST_EVIDENCE",
                   "RUNTIME_EVIDENCE", "AUDIT_EVIDENCE",
                   "FOUNDER_STATEMENT", "FOUNDER_APPROVAL"}


class WorldError(Exception):
    pass


class WorldAuthorityError(WorldError):
    pass


def _now():
    return time.time()


class WorldModel:
    def __init__(self, store, audit):
        self.store = store
        self.audit = audit
        self._d = store.read_json("world.json",
                                  {"claims": {}, "evidence": {},
                                   "contradictions": {}})

    def _persist(self):
        self.store.write_json("world.json", self._d)

    # ---------------- evidence ----------------
    def add_evidence(self, eclass, reference, description="",
                     observed_at=None, limitation=None):
        if eclass not in EVIDENCE_CLASSES:
            raise WorldError(f"unknown evidence class '{eclass}' — evidence "
                             "may not be invented outside the bounded set")
        eid = f"ev-{uuid.uuid4().hex[:12]}"
        self._d["evidence"][eid] = {
            "evidence_id": eid, "class": eclass, "reference": reference,
            "description": description, "observed_at": observed_at or _now(),
            "limitation": limitation, "created_at": _now()}
        self._persist()
        self.audit.append({"event": "WORLD_EVIDENCE_ADDED", "id": eid,
                           "class": eclass, "reference": str(reference)[:200]})
        return self._d["evidence"][eid]

    def evidence(self, eid):
        if eid not in self._d["evidence"]:
            raise WorldError(f"unknown evidence '{eid}'")
        return dict(self._d["evidence"][eid])

    # ---------------- claims ----------------
    def add_claim(self, subject, predicate, value, claim_type, source_type,
                  source_reference, confidence=None, scope="GLOBAL",
                  valid_until=None, evidence_ids=(), sensitivity="NORMAL",
                  authority_statement_id=None, supersedes=None):
        if claim_type not in CLAIM_TYPES:
            raise WorldError(f"unknown claim type '{claim_type}'")
        if claim_type in FOUNDER_TYPES:
            if source_type != "FOUNDER_STATEMENT" or \
                    not authority_statement_id:
                raise WorldAuthorityError(
                    f"{claim_type} requires an explicit founder authority "
                    "statement — Captain can never derive founder authority "
                    "from inference, confidence, patterns or evaluation")
        if confidence is not None:
            if not (isinstance(confidence, (int, float))
                    and 0.0 <= confidence <= 1.0):
                raise WorldError("confidence must be within [0,1]")
            if claim_type in ("OBSERVED_FACT",) + FOUNDER_TYPES and \
                    confidence < 1.0 and claim_type != "FOUNDER_PREFERENCE":
                # facts are not probabilistic assertions in this model;
                # uncertain content belongs in beliefs/inferences
                raise WorldError(
                    "uncertain content must be DERIVED_INFERENCE or "
                    "CAPTAIN_BELIEF — confidence does not make a fact")
        for eid in evidence_ids:
            if eid not in self._d["evidence"]:
                raise WorldError(f"unknown evidence '{eid}' — do not invent "
                                 "evidence")
        cid = f"cl-{uuid.uuid4().hex[:12]}"
        claim = {
            "claim_id": cid, "subject": subject, "predicate": predicate,
            "value": value, "claim_type": claim_type,
            "authority_class": (
                "FOUNDER" if claim_type in FOUNDER_TYPES
                else "EXTERNAL" if claim_type in ("EXTERNAL_CLAIM",
                                                  "UNKNOWN")
                else "CAPTAIN" if claim_type.startswith("CAPTAIN_")
                or claim_type == "DERIVED_INFERENCE" else "SYSTEM"),
            "source_type": source_type,
            "source_reference": source_reference,
            "authority_statement_id": authority_statement_id,
            "evidence_references": list(evidence_ids),
            "confidence": confidence, "scope": scope,
            "sensitivity": sensitivity,
            "created_at": _now(), "observed_at": _now(),
            "valid_from": _now(), "valid_until": valid_until,
            "last_verified_at": _now() if evidence_ids else None,
            "supersedes": supersedes, "superseded_by": None,
            "contradicts": [], "status": "ACTIVE",
        }
        if supersedes:
            old = self._claim(supersedes)
            old["superseded_by"] = cid
            old["status"] = "SUPERSEDED"  # history preserved, never erased
        self._d["claims"][cid] = claim
        self._detect_contradictions(claim)
        self._persist()
        self.audit.append({"event": "WORLD_CLAIM_ADDED", "id": cid,
                           "type": claim_type, "subject": subject,
                           "predicate": predicate})
        return dict(claim)

    def _claim(self, cid):
        if cid not in self._d["claims"]:
            raise WorldError(f"unknown claim '{cid}'")
        return self._d["claims"][cid]

    def claim(self, cid):
        return dict(self._claim(cid))

    def claims_about(self, subject, predicate=None, active_only=True):
        out = []
        for c in self._d["claims"].values():
            if c["subject"] != subject:
                continue
            if predicate and c["predicate"] != predicate:
                continue
            if active_only and c["status"] != "ACTIVE":
                continue
            out.append(dict(c))
        return sorted(out, key=lambda c: c["created_at"])

    # ---------------- promotion (evidence-gated, never confidence) ----
    def promote_to_observed_fact(self, cid):
        c = self._claim(cid)
        if c["claim_type"] not in ("DERIVED_INFERENCE", "CAPTAIN_BELIEF",
                                   "EXTERNAL_CLAIM"):
            raise WorldError("only inferences/beliefs/external claims can "
                             "be promoted")
        if self.strength(cid) not in ("VERIFIED", "PROVEN",
                                      "PROVEN_WITH_LIMITATION"):
            raise WorldError(
                "promotion requires VERIFIED-or-better evidence strength — "
                "confidence alone never transforms inference into fact")
        return self.add_claim(
            c["subject"], c["predicate"], c["value"], "OBSERVED_FACT",
            "PROMOTION", f"promoted-from:{cid}",
            evidence_ids=tuple(c["evidence_references"]),
            scope=c["scope"], supersedes=cid)

    # ---------------- derived strength (no setter exists) -------------
    def strength(self, cid):
        c = self._claim(cid)
        evs = [self._d["evidence"][e] for e in c["evidence_references"]
               if e in self._d["evidence"]]
        if not evs:
            return "ASSERTED" if c["source_reference"] else "NONE"
        classes = {e["class"] for e in evs}
        strong = classes & _STRONG_CLASSES
        limited = any(e.get("limitation") for e in evs)
        if len(strong) >= 2:
            return "PROVEN_WITH_LIMITATION" if limited else "PROVEN"
        if len(strong) == 1:
            return "PROVEN_WITH_LIMITATION" if limited else "VERIFIED"
        return "SUPPORTED"

    # ---------------- temporal truth ----------------
    def currentness(self, cid, now=None, stale_after=None):
        now = now or _now()
        c = self._claim(cid)
        if c["status"] == "SUPERSEDED":
            return "SUPERSEDED"
        if c["status"] == "REVOKED":
            return "REVOKED"
        open_contra = [k for k, v in self._d["contradictions"].items()
                       if cid in v["claim_ids"] and v["status"] == "OPEN"]
        if open_contra:
            return "CONTRADICTED"
        if c["valid_until"] is not None and now > c["valid_until"]:
            return "STALE"
        if stale_after is not None:
            ref = c["last_verified_at"] or c["observed_at"]
            if now - ref > stale_after:
                return "STALE"
        if c["valid_until"] is None and c["last_verified_at"] is None and \
                c["claim_type"] in ("EXTERNAL_CLAIM", "CAPABILITY_STATE",
                                    "SYSTEM_STATE"):
            return "UNKNOWN_CURRENTNESS"
        return "CURRENT"

    def verify_claim(self, cid, evidence_id):
        c = self._claim(cid)
        if evidence_id not in self._d["evidence"]:
            raise WorldError("unknown evidence")
        if evidence_id not in c["evidence_references"]:
            c["evidence_references"].append(evidence_id)
        c["last_verified_at"] = _now()
        self._persist()
        return dict(c)

    def revoke_claim(self, cid, authority_statement_id, reason=""):
        if not authority_statement_id:
            raise WorldAuthorityError("revocation requires an authority "
                                      "statement")
        c = self._claim(cid)
        c["status"] = "REVOKED"
        c["revocation"] = {"authority_statement_id": authority_statement_id,
                           "reason": reason, "at": _now()}
        self._persist()
        self.audit.append({"event": "WORLD_CLAIM_REVOKED", "id": cid})
        return dict(c)

    # ---------------- contradiction engine ----------------
    def _conflicts(self, a, b):
        return (a["subject"] == b["subject"]
                and a["predicate"] == b["predicate"]
                and a["value"] != b["value"])

    def _detect_contradictions(self, new):
        for c in self._d["claims"].values():
            if c["claim_id"] == new["claim_id"] or c["status"] != "ACTIVE":
                continue
            if self._conflicts(c, new):
                xid = f"xc-{uuid.uuid4().hex[:10]}"
                self._d["contradictions"][xid] = {
                    "contradiction_id": xid,
                    "claim_ids": [c["claim_id"], new["claim_id"]],
                    "detected_at": _now(), "status": "OPEN",
                    "resolution": None}
                c["contradicts"].append(new["claim_id"])
                new["contradicts"].append(c["claim_id"])
                self.audit.append({"event": "WORLD_CONTRADICTION_DETECTED",
                                   "id": xid,
                                   "claims": [c["claim_id"],
                                              new["claim_id"]]})

    def open_contradictions(self, subject=None):
        out = []
        for v in self._d["contradictions"].values():
            if v["status"] != "OPEN":
                continue
            if subject and not any(
                    self._d["claims"][i]["subject"] == subject
                    for i in v["claim_ids"]):
                continue
            out.append(dict(v))
        return out

    _AUTH_RANK = {"FOUNDER": 3, "SYSTEM": 2, "CAPTAIN": 1, "EXTERNAL": 0}
    # D17: external/tool/web claims rank BELOW Captain — a compromised
    # tool output can never defeat Captain's own knowledge, and nothing
    # below founder rank defeats founder claims, without an explicit
    # founder statement.

    def resolve_contradiction(self, xid, winner_claim_id, reason,
                              authority_statement_id=None):
        x = self._d["contradictions"].get(xid)
        if not x or x["status"] != "OPEN":
            raise WorldError("unknown or closed contradiction")
        if winner_claim_id not in x["claim_ids"]:
            raise WorldError("winner must be one of the contradicting claims")
        loser_id = next(i for i in x["claim_ids"] if i != winner_claim_id)
        w, l = self._claim(winner_claim_id), self._claim(loser_id)
        if self._AUTH_RANK[w["authority_class"]] < \
                self._AUTH_RANK[l["authority_class"]] and \
                not authority_statement_id:
            raise WorldAuthorityError(
                "a lower-authority claim cannot defeat a higher-authority "
                "claim without an explicit founder statement")
        x["status"] = "RESOLVED"
        x["resolution"] = {"winner": winner_claim_id, "reason": reason,
                           "authority_statement_id": authority_statement_id,
                           "at": _now()}
        # loser is marked contradicted-resolved, NOT erased
        l["status"] = "CONTRADICTED_RESOLVED"
        self._persist()
        self.audit.append({"event": "WORLD_CONTRADICTION_RESOLVED",
                           "id": xid, "winner": winner_claim_id})
        return dict(x)

    # ---------------- query paths (§5) ----------------
    def explain(self, cid):
        c = self._claim(cid)
        evs = [self.evidence(e) for e in c["evidence_references"]
               if e in self._d["evidence"]]
        what_would_change = []
        if c["claim_type"] in FOUNDER_TYPES:
            what_would_change.append("a newer explicit founder statement "
                                     "(supersession or revocation)")
        else:
            what_would_change.append("contradicting OBSERVED_FACT or "
                                     "founder statement")
        if c["valid_until"]:
            what_would_change.append("validity expiry "
                                     f"at {c['valid_until']}")
        if not evs:
            what_would_change.append("any qualifying evidence (currently "
                                     "unevidenced)")
        return {
            "claim": dict(c),
            "who_said": c["source_reference"],
            "source_type": c["source_type"],
            "when_verified": c["last_verified_at"],
            "evidence": evs,
            "strength": self.strength(cid),
            "currentness": self.currentness(cid),
            "contradicts": list(c["contradicts"]),
            "what_would_change": what_would_change,
            "am_i_sure": self.strength(cid) in
            ("VERIFIED", "PROVEN") and self.currentness(cid) == "CURRENT",
        }

    def unknowns(self, subject=None):
        out = [dict(c) for c in self._d["claims"].values()
               if c["claim_type"] == "UNKNOWN" and c["status"] == "ACTIVE"
               and (subject is None or c["subject"] == subject)]
        return out

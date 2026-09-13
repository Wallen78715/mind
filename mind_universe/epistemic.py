"""Nine-class epistemic contract (constitution §3, Founder §009-§010).

The nine classes are a TYPE with a transition table, not decorative strings.

  FACT               world-true, founder- or evidence-established in this universe
  CANON              authoritative project truth (versioned, founder authority)
  OBSERVATION        directly observed from a source artifact (what the text/asset says)
  INFERENCE          derived by a rule/model from other items
  CREATIVE_JUDGMENT  aesthetic/creative assessment; never a truth claim
  HYPOTHESIS         candidate explanation with falsification conditions
  PROPOSAL           a suggested change awaiting authority
  UNKNOWN            first-class missing knowledge
  CONFLICTED         incompatible evidence; not resolved until adjudicated

Absolutes (each is a direct test and a mutation target):
  INFERENCE ≠ FACT · CREATIVE_JUDGMENT ≠ FACT · PROPOSAL ≠ CANON · UNKNOWN ≠ KNOWN
  CONFLICTED ≠ RESOLVED · HIGH CONFIDENCE ≠ FACT · REPEATED CLAIM ≠ FACT
  CONSENSUS ≠ FACT · DERIVED VIEW ≠ CANON

Transitions are the ONLY way a class changes. Every transition names the
source class, requested class, required authority, evidence, and produces
a durable record (§143 state promotion proof). Forbidden transitions raise
and are audited. Confidence is a separate field that can never move class.
"""
import enum
import hashlib
import json
import time

from .ownership import validate_universe_id


class Truth(str, enum.Enum):
    FACT = "FACT"
    CANON = "CANON"
    OBSERVATION = "OBSERVATION"
    INFERENCE = "INFERENCE"
    CREATIVE_JUDGMENT = "CREATIVE_JUDGMENT"
    HYPOTHESIS = "HYPOTHESIS"
    PROPOSAL = "PROPOSAL"
    UNKNOWN = "UNKNOWN"
    CONFLICTED = "CONFLICTED"


ALL_CLASSES = tuple(t.value for t in Truth)
KNOWN_CLASSES = ("FACT", "CANON", "OBSERVATION")          # assertive about the world
NON_TRUTH_CLASSES = ("CREATIVE_JUDGMENT", "PROPOSAL")      # never truth claims
UNRESOLVED_CLASSES = ("UNKNOWN", "CONFLICTED", "HYPOTHESIS")


class Authority(str, enum.Enum):
    NONE = "NONE"                 # system may do this alone
    EVIDENCE = "EVIDENCE"         # needs an independent evidence item id
    FOUNDER = "FOUNDER"           # needs a founder statement id (EBRAHIM actor)
    ADJUDICATION = "ADJUDICATION"  # needs a founder adjudication record


# (from, to) -> required authority. Anything absent is FORBIDDEN.
# Design rules:
#   * nothing reaches FACT except OBSERVATION+EVIDENCE or a FOUNDER statement
#   * nothing reaches CANON except FACT/PROPOSAL/OBSERVATION with FOUNDER
#   * INFERENCE, CREATIVE_JUDGMENT, HYPOTHESIS never go straight to FACT/CANON
#   * UNKNOWN can only become OBSERVATION/HYPOTHESIS/PROPOSAL/CONFLICTED (never FACT/CANON)
#   * CONFLICTED resolves only by ADJUDICATION, to OBSERVATION/FACT/UNKNOWN
#   * every class may demote to UNKNOWN (sources expired) or to CONFLICTED (new contradicting evidence)
TRANSITIONS = {
    ("OBSERVATION", "FACT"): Authority.EVIDENCE,
    ("OBSERVATION", "CANON"): Authority.FOUNDER,
    ("OBSERVATION", "HYPOTHESIS"): Authority.NONE,
    ("OBSERVATION", "INFERENCE"): Authority.NONE,
    ("FACT", "CANON"): Authority.FOUNDER,
    ("PROPOSAL", "CANON"): Authority.FOUNDER,
    ("PROPOSAL", "HYPOTHESIS"): Authority.NONE,
    ("INFERENCE", "HYPOTHESIS"): Authority.NONE,
    ("INFERENCE", "PROPOSAL"): Authority.NONE,
    ("INFERENCE", "OBSERVATION"): Authority.EVIDENCE,   # a direct source confirms the inference
    ("HYPOTHESIS", "INFERENCE"): Authority.EVIDENCE,
    ("HYPOTHESIS", "PROPOSAL"): Authority.NONE,
    ("HYPOTHESIS", "OBSERVATION"): Authority.EVIDENCE,
    ("CREATIVE_JUDGMENT", "PROPOSAL"): Authority.NONE,
    ("UNKNOWN", "OBSERVATION"): Authority.EVIDENCE,
    ("UNKNOWN", "HYPOTHESIS"): Authority.NONE,
    ("UNKNOWN", "PROPOSAL"): Authority.NONE,
    ("CONFLICTED", "OBSERVATION"): Authority.ADJUDICATION,
    ("CONFLICTED", "FACT"): Authority.ADJUDICATION,
    ("CONFLICTED", "UNKNOWN"): Authority.ADJUDICATION,
    ("CANON", "FACT"): Authority.FOUNDER,               # de-canonisation is a founder act
}
for _c in ALL_CLASSES:
    if _c != "UNKNOWN":
        TRANSITIONS[(_c, "UNKNOWN")] = Authority.NONE        # sources expired / retracted
    if _c != "CONFLICTED":
        TRANSITIONS[(_c, "CONFLICTED")] = Authority.EVIDENCE  # a contradicting evidence item

FORBIDDEN_EXAMPLES = (
    ("INFERENCE", "FACT"), ("INFERENCE", "CANON"), ("UNKNOWN", "FACT"), ("UNKNOWN", "CANON"),
    ("CREATIVE_JUDGMENT", "FACT"), ("CREATIVE_JUDGMENT", "CANON"), ("CONFLICTED", "CANON"),
    ("HYPOTHESIS", "FACT"), ("HYPOTHESIS", "CANON"), ("PROPOSAL", "FACT"),
)
assert not any(f in TRANSITIONS for f in FORBIDDEN_EXAMPLES)


class EpistemicError(Exception):
    pass


class ForbiddenTransition(EpistemicError):
    pass


class AuthorityRequired(EpistemicError):
    pass


class ProvenanceRequired(EpistemicError):
    pass


def _now():
    return time.time()


def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def make_provenance(source_id, source_type, universe_id, source_version, derivation,
                    source_family=None, valid_at=None, invalidation=None, authority_level="NONE",
                    write_back_forbidden=True):
    """Provenance envelope (§3.2). Every field that is unknown must be said so."""
    for k, v in (("source_id", source_id), ("source_type", source_type),
                 ("source_version", source_version), ("derivation", derivation)):
        if not isinstance(v, str) or not v:
            raise ProvenanceRequired("provenance field %s is required (KNOWLEDGE REQUIRES PROVENANCE)" % k)
    return {
        "source_id": source_id, "source_type": source_type,
        "source_family": source_family or source_id,  # §3.3 evidence independence
        "universe_id": validate_universe_id(universe_id),
        "source_version": source_version, "derivation": derivation,
        "created_at": _now(), "valid_at": valid_at,
        "invalidation": invalidation or "source_version_change",
        "authority_level": authority_level, "write_back_forbidden": bool(write_back_forbidden),
    }


def confidence(kind, value=None):
    """Confidence is a separate axis. SOURCE_CERTAIN / ESTIMATED(0,0.95] /
    SOURCE_REPORTED — no fake precision, and nothing here changes class."""
    if kind == "SOURCE_CERTAIN":
        return {"kind": kind, "value": 1.0}
    if kind == "SOURCE_REPORTED":
        return {"kind": kind, "value": None}
    if kind == "ESTIMATED":
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not 0 < value <= 0.95:
            raise EpistemicError("ESTIMATED confidence must be in (0, 0.95]; certainty is not estimated")
        return {"kind": kind, "value": round(float(value), 2)}
    raise EpistemicError("unknown confidence kind %r" % (kind,))


class EpistemicItem:
    """A knowledge item with class, provenance, confidence and transition history."""

    def __init__(self, item_id, claim, truth, provenance, conf=None, evidence_ids=None):
        self.item_id = item_id
        self.claim = claim
        self.truth = Truth(truth).value
        if truth in ("FACT", "CANON") and provenance.get("authority_level") == "NONE":
            raise AuthorityRequired("%s cannot be created without authority; create as OBSERVATION and transition" % truth)
        self.provenance = provenance
        self.confidence = conf or confidence("SOURCE_REPORTED")
        self.evidence_ids = list(evidence_ids or [])
        self.history = []
        self.version = 1

    def to_dict(self):
        return {"item_id": self.item_id, "claim": self.claim, "truth": self.truth,
                "provenance": self.provenance, "confidence": self.confidence,
                "evidence_ids": list(self.evidence_ids), "history": list(self.history),
                "version": self.version}

    @classmethod
    def from_dict(cls, d):
        o = cls.__new__(cls)
        o.item_id, o.claim, o.truth = d["item_id"], d["claim"], Truth(d["truth"]).value
        o.provenance, o.confidence = d["provenance"], d["confidence"]
        o.evidence_ids, o.history, o.version = list(d["evidence_ids"]), list(d["history"]), d["version"]
        return o


class TransitionEngine:
    """The only path by which an item's class changes."""

    def __init__(self, audit, authority_reader=None):
        self.audit = audit
        self.authority_reader = authority_reader  # AuthorityReadAdapter or None

    def _refuse(self, item, to, reason, exc):
        self.audit.append({"event": "EPISTEMIC_TRANSITION_REFUSED", "item_id": item.item_id,
                           "from": item.truth, "to": to, "reason": reason})
        raise exc("%s: %s -> %s (%s)" % (reason, item.truth, to, item.item_id))

    def allowed(self, from_class, to_class):
        return TRANSITIONS.get((Truth(from_class).value, Truth(to_class).value))

    def transition(self, item, to, reason, evidence_id=None, founder_statement_id=None,
                   adjudication_id=None, actor="SYSTEM"):
        to = Truth(to).value
        if to == item.truth:
            self._refuse(item, to, "no-op transition", ForbiddenTransition)
        req = TRANSITIONS.get((item.truth, to))
        if req is None:
            self._refuse(item, to, "FORBIDDEN transition", ForbiddenTransition)
        if req == Authority.EVIDENCE:
            if not evidence_id:
                self._refuse(item, to, "evidence item required", AuthorityRequired)
            if evidence_id == item.item_id or evidence_id in item.evidence_ids and \
                    item.provenance.get("source_family") == evidence_id:
                self._refuse(item, to, "circular evidence (item cannot support itself)", AuthorityRequired)
        if req in (Authority.FOUNDER, Authority.ADJUDICATION):
            sid = founder_statement_id if req == Authority.FOUNDER else adjudication_id
            if not sid:
                self._refuse(item, to, "%s authority required" % req.value, AuthorityRequired)
            if self.authority_reader is not None:
                sts = self.authority_reader.statements()["statements"]
                if not any(s.get("id") == sid and s.get("actor") == "EBRAHIM" for s in sts):
                    self._refuse(item, to, "founder statement %s not found / not EBRAHIM" % sid, AuthorityRequired)
        before = item.to_dict()
        rec = {"from": item.truth, "to": to, "required": req.value, "reason": reason,
               "evidence_id": evidence_id, "founder_statement_id": founder_statement_id,
               "adjudication_id": adjudication_id, "actor": actor, "at": _now(),
               "prev_version": item.version, "before_hash": _hash(before)}
        item.truth = to
        item.version += 1
        if evidence_id and evidence_id not in item.evidence_ids:
            item.evidence_ids.append(evidence_id)
        if to in ("FACT", "CANON"):
            item.provenance["authority_level"] = req.value
        rec["after_hash"] = _hash(item.to_dict())
        item.history.append(rec)
        self.audit.append({"event": "EPISTEMIC_TRANSITION", "item_id": item.item_id, **rec})
        return rec


def evidence_families(items):
    """§3.3 — five conclusions from one source are ONE evidence family."""
    fams = {}
    for it in items:
        fams.setdefault(it.provenance["source_family"], []).append(it.item_id)
    return {"families": fams, "independent_count": len(fams), "item_count": len(items)}


def is_known(truth):
    return Truth(truth).value in KNOWN_CLASSES

"""Machine-readable contracts for the plug surface (JSON-schema-like, validated by a dependency-free checker).

Consumers (a future governed Captain bridge, a future HZ contract, a UI) validate platform outputs against
these shapes. The contracts describe SHAPE and TRUTH-LABEL requirements only; they grant no authority.
"""
TRUTH_LABELS = ("FACT", "CANON", "OBSERVATION", "INFERENCE", "CREATIVE_JUDGMENT", "HYPOTHESIS", "PROPOSAL", "UNKNOWN", "CONFLICTED",
                "DERIVED_VIEW", "STALE", "COUNTERFACTUAL", "LAB_SIMULATION")

CONTRACTS = {
    "scene": {"required": {"scene_ref": str, "screen_order": int, "story_time": (float, int, type(None)), "characters": list, "truth": str, "ownership": str}},
    "ingest_report": {"required": {"source": dict, "scenes": int, "lines": int, "promoted": list, "truth": str}},
    "evidence_resolution": {"required": {"evidence_id": (str, type(None)), "status": str}, "enum": {"status": ("RESOLVED", "DANGLING")}},
    "audience_lead": {"required": {"scene_ref": str, "character": str, "truth": str}},
    "clock_consistency": {"required": {"checked": list, "findings": list, "truth": str}},
    "continuity_report": {"required": {"findings": list, "count": int, "truth": str}},
    "doctor": {"required": {"PLATFORM_API_VERSION": str, "captain": dict, "hollywood_zero": dict, "model_provider": dict, "layer_iii": dict, "contracts": dict, "truth": str}},
    "knowledge_state": {"required": {"character": str, "state": str, "truth": str},
                        "enum": {"state": ("KNOWS", "BELIEVES", "SUSPECTS", "DOES_NOT_KNOW", "FALSE_BELIEF", "UNKNOWN")}},
}
FORBIDDEN_OUTPUT_TRUTH = ("FACT", "CANON")   # a derived platform output never claims these


class ContractViolation(Exception):
    pass


def validate(name, obj):
    """Shape + truth-label validation. Returns the list of violations; raises nothing."""
    c = CONTRACTS.get(name)
    if c is None:
        return ["unknown contract %r" % (name,)]
    v = []
    if not isinstance(obj, dict):
        return ["not an object"]
    for k, t in c["required"].items():
        if k not in obj:
            v.append("missing %s" % k)
        elif not isinstance(obj[k], t):
            v.append("%s has type %s" % (k, type(obj[k]).__name__))
    for k, allowed in c.get("enum", {}).items():
        if k in obj and obj[k] not in allowed:
            v.append("%s=%r not in %s" % (k, obj[k], allowed))
    if "truth" in obj:
        if obj["truth"] not in TRUTH_LABELS:
            v.append("unknown truth label %r" % (obj["truth"],))
        elif obj["truth"] in FORBIDDEN_OUTPUT_TRUTH and name != "scene":
            v.append("derived output claims %s" % obj["truth"])
    return v


def require(name, obj):
    v = validate(name, obj)
    if v:
        raise ContractViolation("%s: %s" % (name, "; ".join(v)))
    return obj


# ---------------------------------------------------------------------------
# Governed Knowledge Bridge + HZ future-output contracts: VALIDATION ONLY. Nothing connects, nothing
# grants authority. A future governed Captain bridge or HZ consumer validates its messages against these
# before relying on them; the shape is ready now so that connecting later is configuration, not engineering.
BRIDGE_DOMAINS = ("WORLD", "CHARACTER", "SCENE", "EVIDENCE")
HZ_OUTPUT_KINDS = ("scene_analysis", "character_knowledge_state", "continuity_finding", "causal_graph", "creative_options",
                   "production_observations", "evidence_bundle")


def validate_bridge_request(req):
    v = []
    for k in ("request_id", "domain", "purpose", "minimum_data", "epistemic_class_required", "evidence_ids", "provenance", "authority", "expiry"):
        if k not in req:
            v.append("missing %s" % k)
    if req.get("domain") not in BRIDGE_DOMAINS:
        v.append("domain %r not in %s" % (req.get("domain"), BRIDGE_DOMAINS))
    if req.get("authority") not in (None, "NONE") and not isinstance(req.get("authority"), str):
        v.append("authority must be NONE or a founder statement id")
    if req.get("write"):
        v.append("bridge requests cannot write; the Captain namespace is write-forbidden")
    return v


def validate_bridge_response(resp):
    v = []
    for k in ("request_id", "payload", "epistemic_class", "evidence_ids", "provenance", "limitations", "authority"):
        if k not in resp:
            v.append("missing %s" % k)
    if resp.get("authority") != "NONE":
        v.append("bridge responses carry no authority")
    if resp.get("epistemic_class") in ("FACT", "CANON"):
        v.append("a bridge response never asserts FACT/CANON")
    return v


def validate_hz_output(out):
    v = []
    for k in ("kind", "what_it_is", "what_it_is_not", "epistemic_class", "evidence_ids", "limitations", "authority"):
        if k not in out:
            v.append("missing %s" % k)
    if out.get("kind") not in HZ_OUTPUT_KINDS:
        v.append("kind %r not in %s" % (out.get("kind"), HZ_OUTPUT_KINDS))
    if out.get("authority") != "NONE":
        v.append("Mind-side outputs carry no production authority")
    if out.get("connected"):
        v.append("HZ is NOT CONNECTED; an output cannot claim a connection")
    return v

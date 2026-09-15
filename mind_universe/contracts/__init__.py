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
    "doctor": {"required": {"PLATFORM_API_VERSION": str, "captain": dict, "hollywood_zero": dict, "model_provider": dict, "layer_iii": dict, "truth": str}},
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

"""MU-MODEL-01 Step 3 — the safe phrasing seam.

Step 1 deferred the provider's phrasing path ("a provider's rephrase is not trusted for facts"). This closes it
soundly: a provider may only SELECT among deterministic, pre-validated phrasing styles that MIND owns. No
provider-authored text ever reaches the user, so:

  * a provider CANNOT inject a fact (it emits a style key, never prose), and
  * a provider CANNOT drop an epistemic label (every style is pre-validated to include it).

Both guarantees hold by construction, not by trusting the provider. `model_involved_in_facts` therefore stays
False even when a provider selected the style — style selection is presentation, never facts.

Styles are registered per intent. Step 3 provides two reference styles for the character-knowledge answer
(detailed / concise); the same pattern applies to any intent's structured result.
"""

# epistemic markers every style MUST surface, so uncertainty is never silently dropped.
_EPISTEMIC_WORDS = {"KNOWS": "evidenced", "FALSE_BELIEF": "falsely believes", "BELIEVES": "not established as true",
                    "SUSPECTS": "not established as true", "DOES_NOT_KNOW": "does not know"}


def _fact_label(prop):
    return "%s = %s" % (prop["predicate"].lower().replace("_", " "),
                        str(prop["value"]).lower().replace("_", " "))


def _ck_detailed(name, prof):
    rows = prof["knowledge_at_latest"]
    if not rows:
        return "MIND has no recorded knowledge for %s yet." % name
    lines = ["%s, at the latest anchored point:" % name]
    for k in rows:
        subj = k["proposition"].get("subject_name", k["proposition"]["subject"])
        lines.append("  - %s (%s: %s) — %s" % (k["state"].lower().replace("_", " "), subj,
                     _fact_label(k["proposition"]), _EPISTEMIC_WORDS.get(k["state"], k["state"].lower())))
    lines.append("Read from the knowledge engine, never inferred; nothing another party knows leaks in.")
    return "\n".join(lines)


def _ck_concise(name, prof):
    rows = prof["knowledge_at_latest"]
    if not rows:
        return "%s: nothing recorded." % name
    parts = []
    for k in rows:
        parts.append("%s %s [%s]" % (k["state"].lower().replace("_", " "), _fact_label(k["proposition"]),
                     _EPISTEMIC_WORDS.get(k["state"], k["state"].lower())))
    return "%s — %s. (engine-derived; no leak.)" % (name, "; ".join(parts))


# registry: intent -> {style_key: renderer(name, structured)}
_STYLES = {
    "character_knowledge": {"detailed": _ck_detailed, "concise": _ck_concise},
}

DEFAULT_STYLE = "detailed"


def available_styles(intent):
    """The style keys MIND offers for an intent (empty if the intent has no registered styles)."""
    return sorted(_STYLES.get(intent, {}))


def render(intent, style_key, name, structured):
    """Render with a MIND-owned style. Raises if the style is not registered for the intent — callers must
    validate the key against available_styles() first (a provider's key is untrusted input)."""
    styles = _STYLES.get(intent, {})
    if style_key not in styles:
        raise KeyError("no such phrasing style %r for intent %r" % (style_key, intent))
    return styles[style_key](name, structured)


def choose_style(intent, provider):
    """Ask a provider to SELECT a style key (never author text). Returns a VALIDATED key: the provider's choice
    only if it is one MIND actually offers, else the default. A provider can never widen this set."""
    offered = available_styles(intent)
    if not offered:
        return None
    if provider is not None and provider.is_configured():
        choice = provider.select_phrasing(intent, list(offered))
        if choice in offered:           # validate against MIND's own set; anything else is ignored
            return choice
    return DEFAULT_STYLE if DEFAULT_STYLE in offered else offered[0]

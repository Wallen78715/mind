"""MU-MODEL-01 Step 2 — the explanation layer.

MIND's product identity (§25, §58): the user should be able to see WHY. This turns any natural-language answer
into an inspectable explanation of how MIND reached it — grounded in the engine's own evidence, never
fabricated.

Two hard rules, both mutation-guarded:
  * An explanation NEVER fabricates an evidence chain. If the engine has no evidence for a step, the
    explanation says so ("no recorded evidence"), it does not invent one.
  * An explanation ALWAYS states model involvement in the facts (in Step 1/2: none — facts are the engine's).

`knowledge_gaps` reports honestly what a character does NOT know / what MIND cannot place — never dressing a
gap as a known fact (UNKNOWN != FALSE, UNKNOWN != known).
"""
from mind_workstation import queries as Q


def explain(P, answer):
    """Return a human-readable explanation of how MIND reached `answer`. Deterministic; grounded in the engine."""
    if answer is None or not getattr(answer, "understood", False):
        return ("MIND declined to answer because it could not map the question to something it can support "
                "with evidence. Declining to guess is the honest result — it is not a failure to compute.")

    intent = answer.intent
    if intent == "explain_knowledge":
        # this answer is already an explanation; return its prose rather than re-wrapping it
        return answer.prose
    lines = ["How MIND reached this:"]

    if intent == "character_knowledge":
        prof = answer.structured
        cid = prof["id"]
        rows = prof["knowledge_at_latest"]
        if not rows:
            lines.append("  MIND has no recorded knowledge for this character, so there is nothing to justify.")
        for k in rows:
            prop = k["proposition"]
            why = Q.why_knowledge(P, cid, prop["predicate"], prop["value"])
            label = "%s = %s" % (prop["predicate"].lower().replace("_", " "),
                                 str(prop["value"]).lower().replace("_", " "))
            if not why.get("found"):
                lines.append("  - %s: no recorded acquisition; MIND does not claim to know how (honest gap)." % label)
                continue
            steps = why.get("steps", [])
            if not steps:
                lines.append("  - %s: state %s, but no acquisition steps recorded (no fabricated chain)."
                             % (label, str(k["state"]).lower()))
                continue
            step_desc = "; ".join(
                "%s at t=%s (evidence %s)" % (s["pathway"].lower(), s["at"], str(s["evidence_status"]).lower())
                for s in steps)
            lines.append("  - %s: reached via %s. Epistemic class: %s."
                         % (label, step_desc, str(why.get("current_truth", "")).lower()))
        lines.append("Each justification is the engine's recorded acquisition chain — not a generated explanation.")

    elif intent == "who_knows_at_scene":
        res = answer.structured
        lines.append("  Each party's state is computed by the knowledge engine at this scene's story time (%s),"
                     % res.get("at"))
        lines.append("  using only acquisitions at or before that moment — so a later reveal cannot leak backward.")
        lines.append("  The world/audience/character columns come from separate ledgers; none overrides another.")

    elif intent == "unresolved_setups":
        sp = answer.structured
        lines.append("  This is the engine's setup/payoff analysis over explicitly MARKED setup/payoff roles.")
        lines.append("  Its epistemic class is %s — a setup with no payoff MAY be intentional; MIND does not"
                     % str(sp.get("truth", "")).lower().replace("_", " "))
        lines.append("  guess setups from repetition, and never says any of these 'must be fixed'.")

    elif intent == "object_trace":
        lines.append("  Each appearance is an evidenced continuity observation recorded against this object.")
        lines.append("  Where a value changes with no evidenced reason, the continuity surface flags it; MIND")
        lines.append("  never invents a transfer to explain a gap.")

    elif intent == "dramatic_irony":
        lines.append("  Reported only where WORLD truth is established, the AUDIENCE knows, and a character present")
        lines.append("  does not — computed from explicit knowledge states, not labelled heuristically.")

    elif intent == "scene_impact":
        n = answer.structured.get("consequence_count", 0)
        lines.append("  Derived from the engine's explicit causal dependency graph (%d evidenced downstream" % n)
        lines.append("  dependenc%s). Absence of a found dependency is not a guarantee of none." % ("y" if n == 1 else "ies"))

    elif intent == "briefing":
        lines.append("  Composed from existing engine surfaces (story counts, contradictions, continuity, irony,")
        lines.append("  connection state). It computes nothing new and no language model was involved.")

    elif intent == "story_threads":
        lines.append("  These are propositions with a recorded character or audience path — the facts the engine")
        lines.append("  can actually trace across the film.")

    else:
        lines.append("  (No detailed explanation template for this intent; the structured result is the basis.)")

    lines.append("Model involvement in these facts: NONE (MODEL_NOT_CONFIGURED). Facts are the deterministic engine's.")
    return "\n".join(lines)


def knowledge_gaps(P, character_id):
    """Honest gap report: what this character does NOT know, and what MIND cannot place. Never a known fact."""
    name = P.universe.entity(character_id)["display_name"]
    prof = Q.character_profile(P, character_id)
    not_known = []
    for k in prof["knowledge_at_latest"]:
        if k["state"] in ("DOES_NOT_KNOW", "UNKNOWN"):
            prop = k["proposition"]
            not_known.append("%s = %s (%s)" % (prop["predicate"].lower().replace("_", " "),
                             str(prop["value"]).lower().replace("_", " "), k["state"].lower()))
    scenes = Q  # placeholder to keep import; real scene data via report below
    unanchored = [s for s in P.report("scenes")["scenes"] if s["story_time"] is None]
    return {"name": name, "not_known": not_known, "unanchored_scene_count": len(unanchored)}


def render_gaps(gaps):
    lines = ["What MIND does NOT claim to know about %s:" % gaps["name"]]
    if gaps["not_known"]:
        for g in gaps["not_known"]:
            lines.append("  - does not know: %s" % g)
    else:
        lines.append("  - no evidenced 'does-not-know' facts on record for this character.")
    if gaps["unanchored_scene_count"]:
        lines.append("  - %d scene(s) have no anchored story time, so knowledge there cannot be placed."
                     % gaps["unanchored_scene_count"])
    lines.append("These are honest gaps. UNKNOWN is not FALSE, and a gap is never reported as a known fact.")
    return "\n".join(lines)

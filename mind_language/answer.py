"""MU-MODEL-01 — the answer renderer.

Turns a structured engine result into faithful, product-level prose that a human can trust. Two hard rules,
both mutation-guarded:

  1. EPISTEMIC CLASS IS PRESERVED, NEVER UPGRADED. A KNOWS is stated as known (source-backed); an inference is
     hedged; a CREATIVE_JUDGMENT is labelled as interpretation; an UNKNOWN is stated as unknown. The renderer
     never turns UNKNOWN into a fact or CREATIVE_JUDGMENT into a fact (truth ceiling, §26).

  2. PROVENANCE IS ALWAYS ATTACHED. Every answer records the real query that produced it and whether a model
     was involved in the FACTS (in Step 1: never — facts are the engine's). §48 explicit provenance; §58 the
     user can see why.

The renderer is deterministic and authoritative for the answer's factual text. A provider's optional rephrase
is not used for facts in Step 1.
"""


class Answer:
    """A governed answer: prose + the structured result it faithfully reflects + provenance."""

    def __init__(self, question, intent, prose, structured, provenance, understood=True):
        self.question = question
        self.intent = intent
        self.prose = prose
        self.structured = structured        # the raw engine result (the authority)
        self.provenance = provenance        # {"query": ..., "model_involved_in_facts": bool, "provider": str, "source": "deterministic-engine"}
        self.understood = understood

    def __str__(self):
        return self.prose


def not_understood(question, provider_identity):
    return Answer(
        question=question, intent=None,
        prose=("I can't map that to a question MIND can answer with evidence. I won't guess. Try asking about "
               "what a character knows, who knows what at a scene, dramatic irony, an object's appearances, "
               "unresolved setups, what depends on a scene, story threads, or the briefing."),
        structured=None,
        provenance={"query": None, "model_involved_in_facts": False, "provider": provider_identity,
                    "source": "deterministic-engine", "note": "unrecognized question; failed honestly, no fabrication"},
        understood=False)


# -- per-intent renderers. Each states results at exactly the engine's epistemic class. --

def render_character_knowledge(name, profile):
    rows = profile["knowledge_at_latest"]
    if not rows:
        return "MIND has no recorded knowledge for %s yet." % name
    lines = ["%s, at the latest anchored point:" % name]
    for k in rows:
        prop = k["proposition"]
        subj = prop.get("subject_name", prop["subject"])
        what = "%s = %s" % (prop["predicate"].lower().replace("_", " "), str(prop["value"]).lower().replace("_", " "))
        state = k["state"]
        # epistemic class preserved exactly
        if state == "KNOWS":
            phrase = "knows (%s: %s) — evidenced" % (subj, what)
        elif state == "FALSE_BELIEF":
            phrase = "falsely believes (%s: %s)" % (subj, what)
        elif state in ("BELIEVES", "SUSPECTS"):
            phrase = "%s (%s: %s) — not established as true" % (state.lower(), subj, what)
        elif state == "DOES_NOT_KNOW":
            phrase = "does NOT know (%s: %s)" % (subj, what)
        else:
            phrase = "%s (%s: %s)" % (state.lower(), subj, what)
        lines.append("  - " + phrase)
    lines.append("This is read from the knowledge engine, never inferred; nothing another party knows leaks in.")
    return "\n".join(lines)


def render_knowledge_timeline(name, timeline):
    ts = timeline["transitions"]
    if not ts:
        return "No knowledge changes are evidenced for %s across the anchored scenes." % name
    lines = ["%s's knowledge changes, in story order:" % name]
    for t in ts:
        prop = t["proposition"]
        what = "%s = %s" % (prop["predicate"].lower().replace("_", " "), str(prop["value"]).lower().replace("_", " "))
        lines.append("  - %s (t=%s): %s -> %s" % (t["heading"], t["story_time"],
                     str(t["from_state"]).lower(), str(t["to_state"]).lower()))
    lines.append("Only moments where the state actually changes are shown; unanchored scenes can't be placed.")
    return "\n".join(lines)


def render_who_knows(scene_ref, result):
    if result.get("unanchored"):
        return ("Scene %s has no anchored story time, so MIND can't place anyone's knowledge there. "
                "Anchor it first." % scene_ref)
    if not result["rows"]:
        return "No tracked knowledge in this project yet."
    lines = ["At scene %s (story time %s):" % (scene_ref, result["at"])]
    for row in result["rows"]:
        prop = row["proposition"]
        what = "%s = %s" % (prop["predicate"].lower().replace("_", " "), str(prop["value"]).lower().replace("_", " "))
        aud = row["audience"]
        chars = ", ".join("%s:%s" % (c["character"], str(c["state"]).lower()) for c in row["characters"])
        lines.append("  - %s | world:%s audience:%s | %s" % (what, str(row["world"]).lower(), str(aud).lower(), chars))
    lines.append("Each state is computed only from what was learned at or before this moment — no future leak.")
    return "\n".join(lines)


def render_dramatic_irony(audience):
    irony = audience["irony"]
    if not irony:
        return ("MIND finds no evidenced dramatic irony — the audience and the characters present know the "
                "same things at each anchored scene.")
    lines = ["Where the audience is ahead of a character present (dramatic irony):"]
    for i in irony[:20]:
        prop = i["proposition"]
        what = "%s = %s" % (prop["predicate"].lower().replace("_", " "), str(prop["value"]).lower().replace("_", " "))
        lines.append("  - %s: audience knows %s, but %s does not (%s)" %
                     (i["heading"], what, i["character"], str(i["character_state"]).lower()))
    if len(irony) > 20:
        lines.append("  … and %d more computed rows (showing the first 20)." % (len(irony) - 20))
    if not audience.get("irony_complete", True):
        lines.append("Computed across the first %s of %s anchored scenes — there may be more later in the film."
                     % (audience.get("irony_scenes_scanned"), audience.get("irony_scenes_total")))
    lines.append("Reported only where the underlying knowledge states support it.")
    return "\n".join(lines)


def render_object_trace(name, trace):
    apps = trace["appearances"]
    if not apps:
        return "No continuity observations recorded for %s." % name
    lines = ["%s appears at:" % name]
    for a in apps:
        t = "t=%s" % a["story_time"] if a["story_time"] is not None else "unanchored"
        lines.append("  - %s (%s): %s = %s" % (a["heading"], t, a["attribute"].lower(),
                     str(a["value"]).lower().replace("_", " ")))
    lines.append("Each row is an evidenced observation. Where a value changes with no evidenced reason, the "
                 "continuity surface flags it — MIND never invents a transfer to explain a gap.")
    return "\n".join(lines)


def render_unresolved_setups(sp):
    orphans = [e for e in sp["elements"] if e["status"] == "POSSIBLY_UNRESOLVED"]
    if not orphans:
        return ("MIND finds no possibly-unresolved setups. (Note: this is interpretation — %s — not a verdict; "
                "MIND never guesses setups from repetition.)" % sp["truth"].lower().replace("_", " "))
    lines = ["Possibly-unresolved setups (interpretation, %s — a setup with no payoff MAY be intentional):"
             % sp["truth"].lower().replace("_", " ")]
    for e in orphans:
        where = ", ".join(m["heading"] for m in e["marks"])
        lines.append("  - '%s' set up at: %s (no evidenced payoff found)" % (e["element"], where))
    lines.append("MIND never says these 'must be fixed'.")
    return "\n".join(lines)


def render_scene_impact(scene_ref, thread_like):
    n = thread_like["consequence_count"]
    if n == 0:
        return ("MIND finds no evidenced downstream events that causally depend on scene %s. (Absence of a "
                "found dependency is not a guarantee of none — only that none is evidenced.)" % scene_ref)
    return ("Scene %s has %d evidenced downstream dependenc%s. Explore removal impact in an isolated what-if "
            "branch — MIND never changes canon to answer this." % (scene_ref, n, "y" if n == 1 else "ies"))


def render_briefing(brief):
    parts = ["Executive briefing:",
             "  scenes: %s | events: %s | causal links: %s | contradictions: %s"
             % (brief["scene_count"], brief["story"]["events"], brief["story"]["causal_links"], brief["story"]["contradictions"])]
    if brief["continuity_risks"]:
        parts.append("  continuity risks (unexplained changes): %s" % brief["continuity_risks"])
    if brief["irony_count"]:
        parts.append("  dramatic-irony moments: %s" % brief["irony_count"])
    parts.append("  connections — Captain write: %s, Hollywood Zero: %s, model: %s"
                 % (brief["connections"]["captain_write"], brief["connections"]["hollywood_zero"], brief["connections"]["model"]))
    parts.append("Everything here is deterministic and evidence-backed; no language model was involved.")
    return "\n".join(parts)


def render_story_threads(threads):
    if not threads:
        return "No traceable facts or reveals recorded in this project yet."
    lines = ["Facts/reveals you can follow across the film:"]
    for t in threads[:12]:
        prop = t["proposition"]
        subj = prop.get("subject_name", prop["subject"])
        lines.append("  - %s: %s = %s" % (subj, prop["predicate"].lower().replace("_", " "),
                     str(prop["value"]).lower().replace("_", " ")))
    return "\n".join(lines)


def render_production_status(prod):
    """Preserves the production desk's framing exactly: friction is an observation, a contradiction is
    explained never resolved, and empty means nothing entered."""
    lines = []
    if prod["frictions"]:
        lines.append("Recorded frictions:")
        for f in prod["frictions"]:
            where = " (%s)" % f["scene_ref"] if f.get("scene_ref") else ""
            lines.append("  - %s — %s: %s%s" % (f["intent"], str(f["domain"]).lower(), f["collision"], where))
        lines.append("These are recorded observations, not scheduling conclusions. MIND has scheduled nothing.")
    else:
        lines.append("No frictions recorded — an absence of entries, not evidence of a frictionless shoot.")
    if prod["impossible"]:
        lines.append("Formally impossible:")
        for cs in prod["contradiction_sets"]:
            lines.append("  - %s cannot have %s = %s at once."
                         % (cs["subject"], cs["predicate"], " and ".join(cs["conflicting_values"])))
        lines.append("MIND explains the contradiction; it will not tell you which requirement to drop.")
    else:
        lines.append("No formal contradictions among recorded requirements (only formal domains are reasoned over).")
    if prod["decisions"]:
        lines.append("Open decisions (proposals awaiting you — MIND does not decide):")
        for d in prod["decisions"][:8]:
            lines.append("  - %s [%s]" % (d.get("title"), str(d.get("reversibility") or "unknown").lower().replace("_", " ")))
    return "\n".join(lines)


def render_coverage_status(cov):
    """Preserves the coverage rule: two of the three states are UNKNOWN, and a gap is never a verdict."""
    if not cov["observed_scenes"]:
        return ("MIND cannot say anything about coverage yet: no scene has shots recorded that name who is in "
                "them. That means nothing has been entered — not that anything is uncovered.")
    lines = ["Coverage, where MIND can actually speak to it:"]
    for r in cov["scenes"]:
        if r["state"] != "OBSERVED":
            continue
        if r["possible_gaps"]:
            lines.append("  - %s: no recorded shot names %s (possible gap)" % (r["heading"], ", ".join(r["possible_gaps"])))
        else:
            lines.append("  - %s: every character present is named in a recorded shot" % r["heading"])
    unknown = cov["unknown_scenes"]
    if unknown:
        lines.append("%d scene(s) are UNKNOWN — either no shots are recorded, or the shots do not name who is "
                     "in them. A wide shot may already cover everyone." % unknown)
    lines.append("A possible gap is an observation about what is on record. MIND will not tell you a scene is "
                 "uncovered — that is your call.")
    return "\n".join(lines)


def render_self_knowledge(me):
    """MIND reporting on its OWN records. Never a score of the film; never a single vanity number."""
    lines = ["What MIND can honestly claim right now:",
             "  strongest supported class: %s (%s)" % (str(me["ceiling"]["ceiling"]).lower().replace("_", " "),
                                                       me["ceiling"]["why"]),
             "  evidence: %d record(s) across %d independent source famil%s"
             % (me["diversity"]["records"], me["diversity"]["independent"],
                "y" if me["diversity"]["independent"] == 1 else "ies")]
    if me["diversity"]["single_source"]:
        lines.append("  NOTE: everything traces back to one source, so corroboration here is not independent — "
                     "MIND will not treat it as though it were.")
    lines.append("  audit findings: %d" % me["audit"]["count"])
    if me["stale"]["count"]:
        lines.append("  stale records: %d — derived from a source version that has since moved on "
                     "(typically a new draft)." % me["stale"]["count"])
    else:
        lines.append("  stale records: none.")
    lines.append("  health: %d dimensions, deliberately no single score — one number would hide which "
                 "dimension is failing." % len(me["scorecard"]["dimensions"] or {}))
    lines.append("This describes MIND's own records, not the quality of your film.")
    return "\n".join(lines)

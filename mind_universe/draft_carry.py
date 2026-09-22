"""MU-DRAFT-01 Step 1+2 — draft carry-forward with honest degradation.

THE PROBLEM (measured, not assumed). When a new screenplay draft supersedes an old one:
  * scene refs are REUSED POSITIONALLY (S1, S2, S3 …), so a ref means a different scene in each draft;
  * story-time anchors bound to superseded scenes are LOST (analyst work destroyed);
  * setup/payoff marks and other scene-keyed analysis SURVIVE by ref — and can therefore become
    **MIS-ATTACHED**. Demonstrated: a setup marked in `INT. GARAGE - NIGHT` (S3, draft 1) silently pointed at
    `INT. DOCK - DAWN` (S3, draft 2) — a completely different scene. That is corrupted analysis presented as
    current, which is worse than losing it.

THE RULE THIS MODULE ENFORCES:
    Analysis may be carried across a draft ONLY when the scene it was drawn from is provably the same scene
    with unchanged content. Everything else is reported as NEEDS_REVIEW or MIS_ATTACHED — never silently kept,
    never silently guessed.

Matching is CONTENT-based (heading + dialogue signature), never by scene_ref, because refs are positional.
That is the same conservative basis `FountainIngestor.draft_diff` already uses; nothing here invents a
semantic guess about *why* a scene changed.

This module is ADDITIVE: it uses only public engine APIs and modifies no existing engine file, so the frozen
engine behaviour is untouched and the capability is separable.
"""

CARRIED = "CARRIED"                # scene provably unchanged -> analysis carried, provenance recorded
NEEDS_REVIEW = "NEEDS_REVIEW"      # scene changed -> analysis NOT carried; a human must re-check it
ORPHANED = "ORPHANED"              # scene removed in the new draft -> nothing to carry it to
MIS_ATTACHED = "MIS_ATTACHED"      # analysis still keyed to a ref that now means a DIFFERENT scene


def scene_signature(scene_dict, dialogue_lines):
    """Content identity of a scene: its heading plus its ordered (speaker, line) dialogue.

    Deliberately conservative. Two scenes are 'the same unchanged scene' only if this matches exactly. A
    renamed heading counts as a different scene — safer to ask a human than to guess a rename."""
    return (scene_dict["heading"], tuple(dialogue_lines))


def current_source_version(P):
    """The source_version of the screenplay draft currently live in this universe.

    Needed because dialogue lines from SUPERSEDED drafts persist in the store alongside the new ones. A scene's
    content signature must be computed from the CURRENT draft only, or an unchanged scene looks changed simply
    because the old draft's identical line is still on record.

    FINAL CLOSURE row 17 (§012 — two mechanisms answered the same question and disagreed): this used to be inferred
    from the most recently recorded DIALOGUE line. A new draft with no dialogue left that inference on the OLD draft,
    so every scene's signature was built from the old lines and the carry-forward plan called scenes whose dialogue had
    been removed 'unchanged' (reproduced). Currency now comes from the ONE authority for it — MetaMind's source
    register, advanced with evidence on every draft supersession — for the source the live scenes cite."""
    scenes = P.report("scenes")["scenes"]
    sources = {(s.get("provenance") or {}).get("source_id") for s in scenes} - {None}
    if len(sources) != 1:
        return None            # no live screenplay, or not exactly one: nothing is guessed
    registered = P.meta1._load("sources").get(sources.pop())
    if registered is not None:
        return registered
    # the register records MOVES (advance_source runs on supersession); before the first move the only version is the
    # one the live scenes were ingested from
    live = {(s.get("provenance") or {}).get("source_version") for s in scenes} - {None}
    return live.pop() if len(live) == 1 else None


def _dialogue_by_scene(P, source_version=None):
    """Ordered (speaker, text) dialogue per scene, restricted to one draft's source_version when given."""
    out = {}
    for line in P.character._load("dialogue").values():
        pv = line.get("provenance") or {}
        if source_version is not None and pv.get("source_version") != source_version:
            continue
        out.setdefault(line["scene_ref"], []).append((line["recorded_at"], line["character"], line["text"]))
    return {ref: tuple((c, t) for _, c, t in sorted(v)) for ref, v in out.items()}


def snapshot(P):
    """Capture the analysis bound to each LIVE scene, keyed by CONTENT signature rather than scene_ref.

    Taken BEFORE a new draft is ingested. Returns {signature: {...analysis...}} plus a ref->signature map so
    mis-attachment can be detected afterwards."""
    dialogue = _dialogue_by_scene(P, current_source_version(P))
    by_sig, ref_to_sig = {}, {}
    for s in P.report("scenes")["scenes"]:
        ref = s["scene_ref"]
        sig = scene_signature(s, dialogue.get(ref, ()))
        ref_to_sig[ref] = sig
        by_sig[sig] = {"scene_ref": ref, "heading": s["heading"], "story_time": s["story_time"],
                       "marks": [dict(m) for m in P.film._load("marks").values() if m["scene_ref"] == ref]}
    return {"by_signature": by_sig, "ref_to_signature": ref_to_sig}


def plan_carry_forward(P, before):
    """After a new draft is ingested, decide — per scene — what may be carried and what may not.

    Returns a plan of explicit decisions. It does NOT apply anything; applying is a separate, evidenced step,
    so the decision can be inspected before it changes state."""
    dialogue = _dialogue_by_scene(P, current_source_version(P))
    decisions = []
    live_sigs = {}
    for s in P.report("scenes")["scenes"]:
        ref = s["scene_ref"]
        sig = scene_signature(s, dialogue.get(ref, ()))
        live_sigs[sig] = ref
        prior = before["by_signature"].get(sig)
        if prior is not None:
            # same heading AND same dialogue -> provably the same unchanged scene
            decisions.append({"status": CARRIED, "new_scene_ref": ref, "old_scene_ref": prior["scene_ref"],
                              "heading": s["heading"], "story_time": prior["story_time"],
                              "reason": "scene content is unchanged between drafts"})
        else:
            old_at_ref = before["ref_to_signature"].get(ref)
            if old_at_ref is not None and old_at_ref[0] != s["heading"]:
                decisions.append({"status": MIS_ATTACHED, "new_scene_ref": ref, "old_scene_ref": ref,
                                  "heading": s["heading"], "previous_heading": old_at_ref[0],
                                  "reason": "this scene ref now refers to a DIFFERENT scene; analysis still "
                                            "keyed to it is mis-attached and must not be trusted"})
            else:
                decisions.append({"status": NEEDS_REVIEW, "new_scene_ref": ref, "heading": s["heading"],
                                  "reason": "scene content changed between drafts; conclusions drawn from the "
                                            "previous text are not carried"})
    live_headings = {s["heading"] for s in P.report("scenes")["scenes"]}
    for sig, prior in before["by_signature"].items():
        # A prior scene is ORPHANED only if its heading is absent from the new draft entirely. A scene whose
        # heading survives but whose content changed is NEEDS_REVIEW (reported above), not orphaned — reporting
        # it as both would overstate what was lost.
        if sig[0] not in live_headings:
            decisions.append({"status": ORPHANED, "old_scene_ref": prior["scene_ref"], "heading": prior["heading"],
                              "marks": prior.get("marks", []),
                              "reason": "scene is not present in the new draft; its analysis has nowhere to go"})
    return {"decisions": decisions, "truth": "OBSERVATION",
            "note": "carried only where content is provably unchanged; nothing inferred about why a scene changed"}


def apply_carry_forward(P, plan, evidence_id, reason="carried forward from the previous draft"):
    """Apply ONLY the CARRIED decisions, with evidence. Everything else is deliberately left for a human.

    Returns what was applied and what was refused, so the caller can report honestly."""
    applied, skipped = [], []
    for d in plan["decisions"]:
        if d["status"] != CARRIED:
            skipped.append(d)
            continue
        if d.get("story_time") is None:
            skipped.append(dict(d, reason="nothing to carry (scene had no anchored story time)"))
            continue
        try:
            P.anchor(d["new_scene_ref"], d["story_time"], evidence_id, reason=reason)
            applied.append(d)
        except Exception as e:
            skipped.append(dict(d, reason="refused by the engine: %s" % type(e).__name__))
    return {"applied": applied, "skipped": skipped,
            "carried": len(applied), "needs_review": sum(1 for d in plan["decisions"] if d["status"] == NEEDS_REVIEW),
            "mis_attached": sum(1 for d in plan["decisions"] if d["status"] == MIS_ATTACHED),
            "orphaned": sum(1 for d in plan["decisions"] if d["status"] == ORPHANED),
            "truth": "OBSERVATION"}


def render(plan, result=None):
    """Human-readable, honest summary. Never implies more was carried than actually was."""
    lines = ["Draft change — what MIND carried forward and what it did not:"]
    order = {CARRIED: 0, NEEDS_REVIEW: 1, MIS_ATTACHED: 2, ORPHANED: 3}
    for d in sorted(plan["decisions"], key=lambda d: order.get(d["status"], 9)):
        if d["status"] == CARRIED:
            lines.append("  CARRIED       %s — unchanged between drafts" % d["heading"])
        elif d["status"] == NEEDS_REVIEW:
            lines.append("  NEEDS REVIEW  %s — content changed; earlier conclusions are NOT carried" % d["heading"])
        elif d["status"] == MIS_ATTACHED:
            lines.append("  MIS-ATTACHED  %s — this slot was '%s' in the previous draft; analysis still keyed "
                         "to it refers to a different scene" % (d["heading"], d.get("previous_heading")))
        else:
            lines.append("  ORPHANED      %s — removed in the new draft" % d["heading"])
    if result is not None:
        lines.append("Applied: %d carried. Left for you: %d need review, %d mis-attached, %d orphaned."
                     % (result["carried"], result["needs_review"], result["mis_attached"], result["orphaned"]))
    lines.append("MIND carries analysis only where the scene is provably unchanged. It does not guess why a "
                 "scene changed, and it never presents analysis drawn from replaced text as current.")
    return "\n".join(lines)

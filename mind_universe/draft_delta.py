"""MU-DRAFT-01 Step 3 — the draft delta report.

Answers the question a rewriting filmmaker actually has: **"I changed these scenes — what did that touch?"**

THE HONEST FRAMING, which is the whole point: MIND reports **impact, not a verdict**. It cannot know whether
a rewrite invalidated a conclusion — only that the conclusion rests on text that changed. So findings read
"this rests on a scene you rewrote" and never "this is now wrong". Turning impact into a verdict would be
exactly the kind of guessing the rest of the system refuses to do.

WHAT IS SCENE-KEYED (derived from the stores, not assumed):
  * setup/payoff marks      — scene_ref  -> affected by draft changes
  * continuity observations — scene_ref  -> affected
  * audience reveals        — scene_ref, in BOTH ledgers (film screen-order, knowledge story-time) -> affected
  * knowledge acquisitions  — NOT scene-keyed; they reference an evidence source_id. They are reported
    separately and conservatively: an acquisition is flagged only when its evidence id names a scene that
    changed, never inferred from timing.

Built additively on `draft_carry`'s plan: every finding is anchored to a CARRIED / NEEDS_REVIEW /
MIS_ATTACHED / ORPHANED decision that has already been justified, so nothing here re-derives scene matching.
"""
from mind_universe import draft_carry as DC
from mind_universe.universe import UnknownEntity

UNAFFECTED = "UNAFFECTED"          # its scene was carried unchanged
RESTS_ON_CHANGED = "RESTS_ON_CHANGED_SCENE"    # the scene it was drawn from was rewritten
LOST_WITH_SCENE = "LOST_WITH_SCENE"            # the scene it was drawn from is gone
MIS_ATTACHED = "MIS_ATTACHED"                  # now keyed to a ref that means a different scene


def _scene_status(plan):
    """scene_ref -> (status, heading) from the already-justified carry-forward plan."""
    live, orphaned = {}, {}
    for d in plan["decisions"]:
        if d["status"] == DC.ORPHANED:
            orphaned[d["old_scene_ref"]] = d
        else:
            live[d["new_scene_ref"]] = d
    return live, orphaned


def _classify(ref, live, orphaned):
    d = live.get(ref)
    if d is not None:
        if d["status"] == DC.CARRIED:
            return UNAFFECTED, d["heading"]
        if d["status"] == DC.MIS_ATTACHED:
            return MIS_ATTACHED, d["heading"]
        return RESTS_ON_CHANGED, d["heading"]
    o = orphaned.get(ref)
    if o is not None:
        return LOST_WITH_SCENE, o["heading"]
    return RESTS_ON_CHANGED, ref      # unknown ref: conservative, never "unaffected"


def delta_report(P, plan):
    """Classify every piece of scene-keyed analysis against the carry-forward plan."""
    live, orphaned = _scene_status(plan)
    findings = []

    def add(kind, ref, label, extra=None):
        status, heading = _classify(ref, live, orphaned)
        if status == UNAFFECTED:
            return
        row = {"kind": kind, "status": status, "scene_ref": ref, "heading": heading, "label": label}
        if extra:
            row.update(extra)
        findings.append(row)

    def _name(eid):
        """Never leak a raw internal id to a filmmaker (§45); fall back to the id only if unresolvable."""
        try:
            return P.universe.entity(eid)["display_name"]
        except UnknownEntity:   # MIND-NEXT-02: only an unknown id falls back; a corrupt store must propagate
            return eid

    for m in P.film._load("marks").values():
        add("setup/payoff", m["scene_ref"], "%s (%s)" % (m["element"], m["role"].lower()))
    for o in P.production._load("continuity").values():
        add("continuity", o["scene_ref"], "%s: %s = %s" % (_name(o["subject"]), o["attribute"].lower(),
                                                           str(o["value"]).lower().replace("_", " ")))
    for a in P.film._load("audience").values():
        prop = a["proposition"]
        add("audience reveal (screen order)", a["scene_ref"],
            "%s = %s" % (prop["predicate"].lower(), str(prop["value"]).lower()))
    for a in P.knowledge._load("audience").values():
        if a.get("scene_ref"):
            prop = a["proposition"]
            add("audience reveal (story time)", a["scene_ref"],
                "%s = %s" % (prop["predicate"].lower(), str(prop["value"]).lower()))

    # acquisitions are NOT scene-keyed. Flag one ONLY when its evidence id explicitly names a changed scene.
    changed_refs = {ref for ref, d in live.items() if d["status"] in (DC.NEEDS_REVIEW, DC.MIS_ATTACHED)}
    changed_refs |= set(orphaned)
    for acq in P.knowledge._load("acquisitions").values():
        src = acq.get("source_id") or ""
        named = [r for r in changed_refs if ("#%s" % r) in src or src.endswith(r)]
        if named:
            prop = acq["proposition"]
            status, heading = _classify(named[0], live, orphaned)
            findings.append({"kind": "character knowledge", "status": status, "scene_ref": named[0],
                             "heading": heading, "label": "%s = %s" % (prop["predicate"].lower(), str(prop["value"]).lower()),
                             "evidence": src, "note": "flagged because its evidence id names this scene; not inferred from timing"})

    counts = {}
    for f in findings:
        counts[f["status"]] = counts.get(f["status"], 0) + 1
    return {"findings": findings, "counts": counts, "truth": "OBSERVATION",
            "note": "impact, not a verdict: MIND reports what rests on changed text, never that it is now wrong"}


def render(report):
    if not report["findings"]:
        return ("Your rewrite touched no recorded analysis — every piece of analysis on record belongs to a "
                "scene that is unchanged between drafts.")
    lines = ["What your rewrite touched:"]
    order = {MIS_ATTACHED: 0, LOST_WITH_SCENE: 1, RESTS_ON_CHANGED: 2}
    for f in sorted(report["findings"], key=lambda f: (order.get(f["status"], 9), f["kind"])):
        if f["status"] == MIS_ATTACHED:
            lines.append("  MIS-ATTACHED   %-28s %s — now keyed to a different scene (%s)"
                         % (f["kind"], f["label"], f["heading"]))
        elif f["status"] == LOST_WITH_SCENE:
            lines.append("  LOST           %-28s %s — its scene (%s) is gone from this draft"
                         % (f["kind"], f["label"], f["heading"]))
        else:
            lines.append("  RESTS ON A REWRITE  %-21s %s — drawn from %s, which changed"
                         % (f["kind"], f["label"], f["heading"]))
    lines.append("MIND is telling you what your changes TOUCHED. It is not claiming any of it is now wrong — "
                 "it cannot know that, and it will not guess.")
    return "\n".join(lines)

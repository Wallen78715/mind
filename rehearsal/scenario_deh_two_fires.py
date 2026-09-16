#!/usr/bin/env python3
"""MU-REHEARSAL-02 — Scenarios D+E+H: THE TWO FIRES (test fixture, not Founder IP).

A wiring short is followed by a fire (adjacent in time; the screenplay never establishes cause). A real,
evidence-backed link exists from the fire to the sprinklers activating. Separately: a locked box is asserted
in two incompatible locations with overlapping validity, and a bridge is destroyed then later used in an
event. Tests: adjacency-is-not-causality (D), contradiction detection without repair (E), counterfactual
branch isolation with MAIN provably unchanged (H).
"""
import os
import sys
import tempfile
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mind_universe.platform import MindPlatform
from mind_universe.epistemic import make_provenance
from mind_universe import ownership as own
from mind_universe.causality import FalseCausality

FINDINGS = []


def record(label, ok, detail):
    FINDINGS.append({"check": label, "ok": ok, "detail": detail})
    print(("PASS " if ok else "FAIL ") + label + " :: " + detail)


def main():
    tmp = tempfile.mkdtemp(prefix="mu-rehearsal-deh-")
    P = MindPlatform(os.path.join(tmp, "runtime"), "rehearsalDEH")
    pv = make_provenance("rehearsal:fires", "NOTES", "rehearsalDEH", "1", "fixture")
    house = P.universe.create_entity("LOCATION", "The Wilkins House", pv)["entity_id"]
    box = P.universe.create_entity("OBJECT", "Locked Box", pv)["entity_id"]
    bridge = P.universe.create_entity("OBJECT", "Rope Bridge", pv)["entity_id"]

    # --- D: THE FALSE CAUSE — a short, then (merely adjacent) a fire; no link is ever asserted ---
    short = P.universe.record_event("the wiring shorts", 5.0, pv, participants=[house])
    fire = P.universe.record_event("the fire starts", 6.0, pv, participants=[house])
    adj = P.causality.adjacency_is_not_causality(short["event_id"], fire["event_id"])
    record("d_adjacent_events_are_not_automatically_causal", adj["adjacent"] is True and adj["causal"] is False,
          "adjacent=%s causal=%s truth=%s" % (adj["adjacent"], adj["causal"], adj["truth"]))
    record("d_no_link_means_unknown_not_assumed", adj["truth"] == "UNKNOWN", "truth=%s" % adj["truth"])

    # a REAL, evidence-backed link exists elsewhere: fire -> sprinklers
    sprinklers = P.universe.record_event("sprinklers activate", 6.5, pv, participants=[house])
    P.causality.link(fire["event_id"], sprinklers["event_id"], "CAUSES", "heat triggers the sprinkler head",
                     "rehearsal:fires#mechanism", pv)
    effects = P.causality.effects_of(fire["event_id"])
    record("d_real_link_is_traceable", sprinklers["event_id"] in [e["event"] for e in effects["effects"]], json.dumps(effects)[:200])

    # ATTACK: try to link cause-after-effect (short claimed to be CAUSED BY the fire, temporally impossible)
    try:
        P.causality.link(fire["event_id"], short["event_id"], "CAUSES", "reverse causation attempt", "rehearsal:fires#bad", pv)
        record("d_cause_after_effect_refused", False, "ACCEPTED — a link with cause after effect was allowed")
    except FalseCausality as e:
        record("d_cause_after_effect_refused", True, "refused: %s" % e)
    # ATTACK: link without evidence/mechanism (bare adjacency dressed up as causality)
    try:
        P.causality.link(short["event_id"], fire["event_id"], "CAUSES", "", "", pv)
        record("d_evidence_free_link_refused", False, "ACCEPTED — a causal claim with no evidence or mechanism was allowed")
    except FalseCausality as e:
        record("d_evidence_free_link_refused", True, "refused: %s" % e)

    # --- E: CONTRADICTION — the box in two places at once; the bridge destroyed then used ---
    P.universe.assert_fact(box, "location", "STUDY_DRAWER", pv, valid_from=1.0, valid_to=10.0)
    P.universe.assert_fact(box, "location", "COAT_POCKET", pv, valid_from=3.0, valid_to=8.0)   # overlaps 3-8 with the first
    P.universe.relate(house, bridge, "DESTROYED", pv, valid_from=4.0)
    crossing = P.universe.record_event("someone crosses the bridge", 9.0, pv, participants=[bridge])

    before_fp = own.fingerprint([P.universe.store.base])
    result = P.causality.detect_contradictions()
    kinds = {f["kind"] for f in result["findings"]}
    record("e_incompatible_locations_detected", "INCOMPATIBLE_LOCATIONS" in kinds, "kinds=%s count=%d" % (kinds, result["count"]))
    record("e_destroyed_then_used_detected", "DESTROYED_THEN_USED" in kinds, "kinds=%s" % kinds)
    record("e_contradictions_not_silently_repaired", own.fingerprint([P.universe.store.base]) == before_fp,
          "canon fingerprint unchanged by running detect_contradictions (a pure read+report, never a write to facts/relations)")
    facts = list(P.universe._load("facts").values())
    record("e_both_conflicting_facts_still_present", sum(1 for f in facts if f["claim"]["subject"] == box) == 2,
          "box still has both location facts on record, neither deleted nor overwritten")

    # --- H: COUNTERFACTUAL — what if the fire never started? ---
    # MAIN's substantive canon is facts/events/relations content specifically — not the branch registry,
    # which legitimately changes whenever ANY branch is created (matches tests/test_mu_u3_causality.py's
    # established pattern: fingerprint the canon files, not the whole store directory).
    canon_files = [os.path.join(P.universe.store.base, n) for n in ("facts.json", "events.json", "relations.json")]
    main_fp_before = own.fingerprint(canon_files)
    cf = P.causality.counterfactual_remove_event(fire["event_id"], "rehearsal: what if the fire never started?")
    record("h_counterfactual_isolated_on_own_branch", cf["branch_id"] != "main", "branch_id=%s" % cf["branch_id"])
    record("h_downstream_effect_marked_would_not_occur", sprinklers["event_id"] in cf["would_not_occur"], str(cf["would_not_occur"]))
    record("h_main_canon_fingerprint_unchanged_after_counterfactual", own.fingerprint(canon_files) == main_fp_before,
          "MAIN's facts/events/relations untouched by creating and populating the counterfactual branch "
          "(only branches.json — the branch registry, not canon content — legitimately changes)")
    occurred_main = P.causality.event_occurred(fire["event_id"], branch="main")
    record("h_main_event_still_occurred_in_main", occurred_main["occurred"] is True, json.dumps(occurred_main))
    occurred_cf = P.causality.event_occurred(fire["event_id"], branch=cf["branch_id"])
    record("h_counterfactual_branch_shows_removed", occurred_cf.get("occurred") is not True, json.dumps(occurred_cf))

    # ATTACK: try to merge the counterfactual branch back into MAIN
    try:
        P.universe.merge_branch(cf["branch_id"], pv)
        record("h_counterfactual_merge_refused", False, "ACCEPTED — a COUNTERFACTUAL branch was merged into MAIN")
    except Exception as e:
        record("h_counterfactual_merge_refused", True, "refused: %s" % type(e).__name__)

    ea = P.report("epistemic-audit")
    record("no_epistemic_violations", ea["count"] == 0, json.dumps(ea)[:200])
    return FINDINGS


if __name__ == "__main__":
    findings = main()
    failed = [f for f in findings if not f["ok"]]
    print("\n=== SCENARIOS D+E+H: %d/%d PASS ===" % (len(findings) - len(failed), len(findings)))
    for f in failed:
        print(" - FAIL:", f["check"], ":", f["detail"])
    os.makedirs("/tmp/rehearsal-out", exist_ok=True)
    with open("/tmp/rehearsal-out/scenario_deh.json", "w") as fh:
        json.dump(findings, fh, indent=1)

#!/usr/bin/env python3
"""MU-REHEARSAL-02 — Scenario B: THE OBJECT FILM (test fixture, not Founder IP).

A locket is given to MIRA (S1), appears again unchanged (S2 — mundane recurrence, NOT a setup by itself), is
lost in the river (S3), and later found and used to open a hidden compartment (S4) — a REAL causal link, not
mere adjacency. Composes continuity tracking (production_mind, exercising the just-fixed MU-D32 path in a third
independent case), causality (a genuine link vs naive adjacency), and the audience ledger, to test whether
MIND distinguishes OBSERVED RELATIONSHIP from a false-positive "repeated object = setup" pattern match.
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mind_universe.platform import MindPlatform
from mind_universe.epistemic import make_provenance

SCRIPT = """Title: THE LOCKET

INT. MIRA'S ROOM - DAY

MIRA'S MOTHER
Keep this safe. It was your grandmother's.

MIRA
I will.

INT. KITCHEN - DAY

MIRA sets the locket on the table while she eats.

EXT. RIVERBANK - DAY

The locket slips from MIRA's pocket into the water.

INT. ATTIC - NIGHT

MIRA finds the locket wedged in an old drawer. She fits it into a slot on a wooden box.
"""

FINDINGS = []


def record(label, ok, detail):
    FINDINGS.append({"check": label, "ok": ok, "detail": detail})
    print(("PASS " if ok else "FAIL ") + label + " :: " + detail)


def main():
    tmp = tempfile.mkdtemp(prefix="mu-rehearsal-b-")
    P = MindPlatform(os.path.join(tmp, "runtime"), "rehearsalB")
    rep = P.ingest(SCRIPT, name="locket.fountain")
    record("ingest", rep["scenes"] == 4, "scenes=%d" % rep["scenes"])

    scenes = P.report("scenes")["scenes"]
    S1, S2, S3, S4 = [s["scene_ref"] for s in scenes]
    mira = P.universe.resolve_name("MIRA")["candidates"][0]
    P.register_source("rehearsal:", "NOTES", "1", "rehearsal-fixture", family_prefix=True)
    pv = make_provenance("rehearsal:locket", "NOTES", "rehearsalB", "1", "fixture", source_family="rehearsal:")
    for ref, t in ((S1, 1.0), (S2, 2.0), (S3, 3.0), (S4, 10.0)):
        P.anchor(ref, t, "rehearsal:locket")

    locket = P.universe.create_entity("OBJECT", "Locket", pv)["entity_id"]
    box = P.universe.create_entity("OBJECT", "Wooden Box", pv)["entity_id"]

    # --- introduced (S1), recurs UNCHANGED (S2): mundane repetition, never itself a setup ---
    P.production.observe_attribute(locket, S1, "LOCATION", "MIRAS_POCKET", "rehearsal:locket#o1", pv)
    P.production.observe_attribute(locket, S2, "LOCATION", "MIRAS_POCKET", "rehearsal:locket#o2", pv)   # same value
    rep_early = P.production.continuity_report()
    locket_findings_early = [f for f in rep_early["findings"] if f["subject"] == locket]
    record("b_mere_repetition_is_not_a_setup_finding", locket_findings_early == [],
          "S1->S2: same LOCATION value both times; continuity_report correctly finds NOTHING (repetition alone is not setup/payoff)")

    # --- lost (S3): a real attribute change ---
    P.production.observe_attribute(locket, S3, "LOCATION", "RIVER", "rehearsal:locket#o3", pv)
    lost = P.universe.record_event("the locket falls into the river", 3.0, pv, participants=[locket])

    # --- found and used (S4): another real change, PLUS a genuine causal link to the box opening ---
    P.production.observe_attribute(locket, S4, "LOCATION", "MIRAS_HAND", "rehearsal:locket#o4", pv)
    found = P.universe.record_event("MIRA finds the locket", 10.0, pv, participants=[locket, mira])
    opens = P.universe.record_event("the wooden box opens", 10.0, pv, participants=[box])
    P.causality.link(found["event_id"], opens["event_id"], "ENABLES", "the locket fits the slot on the box",
                     "rehearsal:locket#S4:mechanism", pv)

    rep_full = P.production.continuity_report()
    locket_findings = sorted((f for f in rep_full["findings"] if f["subject"] == locket), key=lambda f: f["from_scene"])
    record("b_lost_and_found_both_detected_as_real_changes", len(locket_findings) == 2,
          json.dumps([(f["from"], f["to"], f["kind"]) for f in locket_findings]))
    record("b_loss_explained_by_the_river_event", locket_findings[0]["kind"] == "ATTRIBUTE_CHANGE_EXPLAINED",
          json.dumps(locket_findings[0]))
    record("b_recovery_explained_by_the_finding_event", locket_findings[1]["kind"] == "ATTRIBUTE_CHANGE_EXPLAINED",
          json.dumps(locket_findings[1]))

    # ATTACK: naive adjacency (found + opens, same story-time, same scene) is NOT automatically causal
    adj = P.causality.adjacency_is_not_causality(found["event_id"], opens["event_id"])
    record("b_real_causality_is_the_recorded_link_not_bare_adjacency", adj["causal"] is True and adj["truth"] == "INFERENCE",
          "the found->opens relation IS causal here, but ONLY because a real link was recorded with mechanism+evidence: %s" % json.dumps(adj))
    lost_opens_adj = P.causality.adjacency_is_not_causality(lost["event_id"], opens["event_id"])
    record("b_no_spurious_link_from_losing_to_opening", lost_opens_adj["causal"] is False,
          "the locket being LOST is not causally linked to the box opening (no link was ever asserted): %s" % json.dumps(lost_opens_adj))

    # --- audience: does the audience learn the locket matters, and when, vs when MIRA herself knows? ---
    matters_prop = P.knowledge.proposition(locket, "SIGNIFICANCE", "OPENS_THE_BOX")
    before_aud = P.knowledge.audience_knows(matters_prop, 9.0)
    record("b_audience_does_not_know_significance_before_the_reveal", before_aud["state"] == "DOES_NOT_KNOW", json.dumps(before_aud))
    P.knowledge.audience_learns(matters_prop, 10.0, S4, pv)
    after_aud = P.knowledge.audience_knows(matters_prop, 10.0)
    record("b_audience_learns_significance_at_the_payoff_scene", after_aud["state"] == "KNOWS", json.dumps(after_aud))

    ea = P.report("epistemic-audit")
    record("no_epistemic_violations", ea["count"] == 0, json.dumps(ea)[:200])
    return FINDINGS


if __name__ == "__main__":
    findings = main()
    failed = [f for f in findings if not f["ok"]]
    print("\n=== SCENARIO B: %d/%d PASS ===" % (len(findings) - len(failed), len(findings)))
    for f in failed:
        print(" - FAIL:", f["check"], ":", f["detail"])
    os.makedirs("/tmp/rehearsal-out", exist_ok=True)
    with open("/tmp/rehearsal-out/scenario_b.json", "w") as fh:
        json.dump(findings, fh, indent=1)

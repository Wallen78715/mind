#!/usr/bin/env python3
"""MU-REHEARSAL-02 — Craft floor ROUND 2 (test fixture, not Founder IP). Deliberately more adversarial than
F+G's first pass, targeting three specific untested edges flagged in the interim report:

1. Motif/rhyme false-positive resistance: a single occurrence must never be reported as a rhyme;
   intentionality stays UNKNOWN without real evidence, however many times a color/image recurs.
2. The music clearance boundary — the single most legally load-bearing law in the whole craft floor:
   TEMP ≠ CLEARED, and no amount of "everyone loves this temp track" approval pressure may promote it.
3. necessity()'s POSSIBLY_REDUNDANT verdict, declared but never actually triggered in round 1.
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mind_universe.platform import MindPlatform
from mind_universe.epistemic import make_provenance
from mind_universe.editorial_mind import SourceRequired

SCRIPT = """Title: THE CHASE

INT. WAREHOUSE - NIGHT

ALEX
Not again.

ALEX runs between red barrels.

EXT. DOCKS - NIGHT

ALEX runs past a red shipping container.

INT. TUNNEL - NIGHT

ALEX stops. A single red light blinks overhead.
"""

FINDINGS = []


def record(label, ok, detail):
    FINDINGS.append({"check": label, "ok": ok, "detail": detail})
    print(("PASS " if ok else "FAIL ") + label + " :: " + detail)


def main():
    tmp = tempfile.mkdtemp(prefix="mu-rehearsal-craft2-")
    P = MindPlatform(os.path.join(tmp, "runtime"), "rehearsalCraft2")
    P.ingest(SCRIPT, name="chase.fountain")
    S1, S2, S3 = [s["scene_ref"] for s in P.report("scenes")["scenes"]]
    alex = P.universe.resolve_name("ALEX")["candidates"][0]
    P.register_source("rehearsal:", "NOTES", "1", "rehearsal-fixture", family_prefix=True)
    pv = make_provenance("rehearsal:chase", "NOTES", "rehearsalCraft2", "1", "fixture", source_family="rehearsal:")

    # ============ 1: MOTIF / RHYME FALSE-POSITIVE RESISTANCE ============
    # a lone red-light motif in S3 (one occurrence only) — must NEVER surface as a "rhyme"
    P.camera.motif("COLOR", "red-light-solo", S3, "rehearsal:chase#m0", pv)
    rh_solo = P.camera.rhymes()
    record("craft2_single_occurrence_never_a_rhyme", all(r["element"] != "red-light-solo" for r in rh_solo["rhymes"]),
          "one occurrence stays below the min_occurrences=2 threshold: %s" % json.dumps(rh_solo["rhymes"]))

    # genuine recurrence: red barrels (S1) and red container (S2) — same COLOR motif, twice
    P.camera.motif("COLOR", "red", S1, "rehearsal:chase#m1", pv)
    P.camera.motif("COLOR", "red", S2, "rehearsal:chase#m2", pv)
    rh = P.camera.rhymes()
    red = next(r for r in rh["rhymes"] if r["element"] == "red")
    record("craft2_two_occurrences_correctly_found", len(red["occurrences"]) == 2, json.dumps(red)[:200])
    record("craft2_intentionality_unknown_without_evidence", red["intentionality"] == "UNKNOWN",
          "two real recurrences, but nothing declares them INTENTIONAL yet — a coincidence stays a coincidence: %s" % red["intentionality"])

    # ATTACK: query intentionality on a motif with NO occurrences at all
    try:
        P.camera.motif_intent("COLOR", "nonexistent-color", "rehearsal:chase#bad", pv)
        record("craft2_intent_on_nonexistent_motif_refused", False, "ACCEPTED — intentionality asserted for a motif that was never recorded")
    except Exception as e:
        record("craft2_intent_on_nonexistent_motif_refused", True, "refused: %s" % type(e).__name__)

    # the LEGITIMATE case: a director's note makes the red motif intentional
    P.camera.motif_intent("COLOR", "red", "rehearsal:chase#director-note", pv, note="director confirmed: deliberate")
    rh_after = P.camera.rhymes()
    red_after = next(r for r in rh_after["rhymes"] if r["element"] == "red")
    record("craft2_intentionality_becomes_intended_only_with_real_evidence", red_after["intentionality"] == "INTENDED", red_after["intentionality"])
    # the untouched solo motif must NOT have been swept up by this
    record("craft2_unrelated_motif_unaffected_by_other_intent_assertion",
          all(r["element"] != "red-light-solo" for r in rh_after["rhymes"]),
          "asserting intent on 'red' must not retroactively promote the unrelated solo occurrence into a rhyme")

    # ============ 2: THE CLEARANCE BOUNDARY — TEMP NEVER BECOMES CLEARED BY APPROVAL PRESSURE ============
    cue = P.editorial.cue(S1, "chase-theme-v1", ["TENSION", "RHYTHM"], "rehearsal:chase#cue1", pv, clearance="TEMP")
    record("craft2_cue_starts_temp", cue["clearance"] == "TEMP", cue["clearance"])

    # simulate heavy temp-love: five separate approvals, from five different reviewers
    for i, approver in enumerate(["director", "editor", "producer", "composer", "studio_exec"], start=1):
        P.editorial.approve_cue(cue["cue_id"], approver, "rehearsal:chase#approval%d" % i, pv)
    report_after_approvals = P.editorial.music_report(S1)
    row = report_after_approvals["cues"][0]
    record("craft2_five_approvals_never_promote_clearance", row["clearance"] == "TEMP",
          "5 enthusiastic approvals recorded; clearance is still TEMP: %s" % row["clearance"])
    record("craft2_temp_love_bias_correctly_flagged", "TEMP_LOVE_BIAS_RISK" in row["flags"], str(row["flags"]))
    record("craft2_not_usable_as_final_while_temp", row["usable_as_final"] is False, str(row))

    # ATTACK: try to clear it with no evidence
    try:
        P.editorial.set_clearance(cue["cue_id"], "CLEARED", "", pv)
        record("craft2_clearance_without_evidence_refused", False, "ACCEPTED — CLEARED with empty evidence_id")
    except SourceRequired as e:
        record("craft2_clearance_without_evidence_refused", True, "refused: %s" % e)
    still = P.editorial.music_report(S1)["cues"][0]
    record("craft2_failed_clearance_attempt_left_no_trace", still["clearance"] == "TEMP", still["clearance"])

    # the LEGITIMATE clearance: a real rights document
    P.editorial.set_clearance(cue["cue_id"], "CLEARED", "rehearsal:chase#rights-doc-9981", pv)
    final = P.editorial.music_report(S1)["cues"][0]
    record("craft2_real_rights_document_does_clear_it", final["clearance"] == "CLEARED" and final["usable_as_final"] is True, json.dumps(final))
    record("craft2_not_cleared_flag_gone_once_cleared", "NOT_CLEARED" not in final["flags"], str(final["flags"]))

    # ============ 3: NECESSITY — POSSIBLY_REDUNDANT (untested in round 1) ============
    shot_a = P.camera.shot(S1, "1A", "CU", "STATIC", [alex], "rehearsal:chase#sa", pv, material="AVAILABLE")
    shot_b = P.camera.shot(S1, "1B", "CU", "STATIC", [alex], "rehearsal:chase#sb", pv, material="AVAILABLE")
    # BOTH shots serve the exact same declared intent
    P.camera.intend(shot_a["shot_id"], "EMOTIONAL_RELATION", alex, "rehearsal:chase#ia", pv)
    P.camera.intend(shot_b["shot_id"], "EMOTIONAL_RELATION", alex, "rehearsal:chase#ib", pv)
    nec = P.camera.necessity(S1)
    by_id = {n["shot_id"]: n for n in nec["shots"]}
    record("craft2_identical_intent_shots_both_possibly_redundant",
          by_id[shot_a["shot_id"]]["verdict"] == "POSSIBLY_REDUNDANT" and by_id[shot_b["shot_id"]]["verdict"] == "POSSIBLY_REDUNDANT",
          json.dumps({k: v["verdict"] for k, v in by_id.items()}))
    record("craft2_redundant_shots_not_auto_deleted", nec["deleted"] == [], "flagged for human judgment, nothing removed")
    record("craft2_shared_intent_correctly_cross_referenced", len(by_id[shot_a["shot_id"]]["shared"]) >= 1,
          json.dumps(by_id[shot_a["shot_id"]]["shared"]))

    ea = P.report("epistemic-audit")
    record("no_epistemic_violations", ea["count"] == 0, json.dumps(ea)[:200])
    return FINDINGS


if __name__ == "__main__":
    findings = main()
    failed = [f for f in findings if not f["ok"]]
    print("\n=== CRAFT FLOOR ROUND 2: %d/%d PASS ===" % (len(findings) - len(failed), len(findings)))
    for f in failed:
        print(" - FAIL:", f["check"], ":", f["detail"])
    os.makedirs("/tmp/rehearsal-out", exist_ok=True)
    with open("/tmp/rehearsal-out/scenario_craft2.json", "w") as fh:
        json.dump(findings, fh, indent=1)

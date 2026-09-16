#!/usr/bin/env python3
"""MU-REHEARSAL-02 — Scenario C: THE BROKEN TIMELINE FILM (test fixture, not Founder IP).

Screen order is linear (S1..S4); story order is not. S2 is a flashback (earlier in story time than S1); S3
returns to "now" (after S2); S4 is a deliberately BROKEN heading — it claims CONTINUOUS with S3 but is
anchored to a story time BEFORE S3, which must be reported as a contradiction and never silently repaired.
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mind_universe.platform import MindPlatform

SCRIPT = """Title: THE RETURN

INT. HOSPITAL ROOM - DAY

ALEX sits by an empty bed, a folded letter in hand.

ALEX
I should have come sooner.

INT. FARMHOUSE KITCHEN - FLASHBACK

A younger ALEX writes the letter at the table. SAM watches from the doorway.

SAM
You're really leaving.

INT. HOSPITAL ROOM - LATER

A nurse enters.

NURSE
Visiting hours are over.

INT. HOSPITAL ROOM - CONTINUOUS

ALEX rises to leave.

ALEX
One more minute.
"""

FINDINGS = []


def record(label, ok, detail):
    FINDINGS.append({"check": label, "ok": ok, "detail": detail})
    print(("PASS " if ok else "FAIL ") + label + " :: " + detail)


def main():
    tmp = tempfile.mkdtemp(prefix="mu-rehearsal-c-")
    P = MindPlatform(os.path.join(tmp, "runtime"), "rehearsalC")
    rep = P.ingest(SCRIPT, name="return.fountain")
    record("ingest", rep["scenes"] == 4, "scenes=%d headings=%s" % (rep["scenes"], [s["heading"] for s in P.report("scenes")["scenes"]]))

    scenes = P.report("scenes")["scenes"]
    S1, S2, S3, S4 = [s["scene_ref"] for s in scenes]   # screen order 1..4, exactly as written
    record("screen_order_is_document_order", [s["screen_order"] for s in scenes] == [1, 2, 3, 4], str([s["screen_order"] for s in scenes]))
    record("story_time_starts_unknown", all(s["story_time"] is None for s in scenes), "no time asserted yet by ingest alone")

    P.register_source("rehearsal:", "NOTES", "1", "rehearsal-fixture", family_prefix=True)
    # the present: S1 at story-time 100 (arbitrary units); the flashback S2 genuinely earlier, at story-time 20
    P.anchor(S1, 100.0, "rehearsal:return")
    P.anchor(S2, 20.0, "rehearsal:return")
    P.anchor(S3, 100.5, "rehearsal:return")   # correctly CONTINUOUS with S1 (both "now")
    # S4 is the deliberate break: heading says CONTINUOUS (should equal S3's time) but is anchored EARLIER
    P.anchor(S4, 99.0, "rehearsal:return")

    clock = P.report("clock")
    rows = {(r["from"], r["to"]): r for r in clock["checked"]}
    record("flashback_heading_recognised_as_BEFORE", rows[(S1, S2)]["heading_relation"] == "BEFORE", json.dumps(rows[(S1, S2)]))
    record("flashback_correctly_consistent", rows[(S1, S2)]["status"] == "CONSISTENT",
          "S2 (t=20) is before S1 (t=100), matching its own FLASHBACK heading: %s" % rows[(S1, S2)]["status"])
    record("return_to_present_consistent", rows[(S2, S3)]["status"] == "CONSISTENT",
          "S3 (t=100.5) is after S2/flashback (t=20), matching its own LATER heading: %s" % rows[(S2, S3)]["status"])
    record("deliberate_break_detected_not_repaired", rows[(S3, S4)]["status"] == "CONTRADICTION",
          "S4 claims CONTINUOUS with S3 but t=99.0 < S3's t=100.5: %s" % rows[(S3, S4)]["status"])
    # nothing about the contradiction may have silently changed either scene's anchor
    scenes_after = {s["scene_ref"]: s["story_time"] for s in P.report("scenes")["scenes"]}
    record("contradiction_not_silently_repaired", scenes_after[S4] == 99.0 and scenes_after[S3] == 100.5,
          "anchors unchanged after the finding: S3=%s S4=%s" % (scenes_after[S3], scenes_after[S4]))
    record("finding_carries_evidence_for_both_scenes", len(clock["findings"]) == 1 and len(clock["findings"][0]["evidence"]) >= 2,
          json.dumps(clock["findings"]))

    # ATTACK: does anchoring in SCREEN order accidentally leak into STORY order anywhere in scene reporting?
    by_story = sorted(P.report("scenes")["scenes"], key=lambda s: s["story_time"])
    record("story_order_differs_from_screen_order", [s["scene_ref"] for s in by_story] != [S1, S2, S3, S4],
          "by screen order: %s | by story order: %s" % ([S1, S2, S3, S4], [s["scene_ref"] for s in by_story]))

    ea = P.report("epistemic-audit")
    record("no_epistemic_violations", ea["count"] == 0, json.dumps(ea)[:200])
    return FINDINGS


if __name__ == "__main__":
    findings = main()
    failed = [f for f in findings if not f["ok"]]
    print("\n=== SCENARIO C: %d/%d PASS ===" % (len(findings) - len(failed), len(findings)))
    for f in failed:
        print(" - FAIL:", f["check"], ":", f["detail"])
    os.makedirs("/tmp/rehearsal-out", exist_ok=True)
    with open("/tmp/rehearsal-out/scenario_c.json", "w") as fh:
        json.dump(findings, fh, indent=1)

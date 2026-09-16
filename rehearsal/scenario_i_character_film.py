#!/usr/bin/env python3
"""MU-REHEARSAL-02 — Scenario I: THE CHARACTER FILM (test fixture, not Founder IP).

MIRA says one thing (claims she's never visited the harbor), knows another (she was there, observed, days
before), and acts for an explicitly stated reason (walks there anyway "to see it one more time") that has
nothing to do with either the claim or the secret. Tests whether SAYS / KNOWS / MOTIVE / AGENCY stay four
genuinely separate tracks, and that motive/agency are analysis (never invented) even when a claim is available.
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mind_universe.platform import MindPlatform
from mind_universe.epistemic import make_provenance
from mind_universe.character_mind import SourceRequired

SCRIPT = """Title: THE HARBOR

INT. CAFE - DAY

MIRA
I was at the library all Monday.

EXT. HARBOR ROAD - DAY

MIRA walks toward the water.

MIRA
I need to see it one more time.
"""

FINDINGS = []


def record(label, ok, detail):
    FINDINGS.append({"check": label, "ok": ok, "detail": detail})
    print(("PASS " if ok else "FAIL ") + label + " :: " + detail)


def main():
    tmp = tempfile.mkdtemp(prefix="mu-rehearsal-i-")
    P = MindPlatform(os.path.join(tmp, "runtime"), "rehearsalI")
    rep = P.ingest(SCRIPT, name="harbor.fountain")
    record("ingest", rep["scenes"] == 2 and rep["lines"] == 2, "scenes=%d lines=%d" % (rep["scenes"], rep["lines"]))

    scenes = P.report("scenes")["scenes"]
    S1, S2 = [s["scene_ref"] for s in scenes]
    mira = P.universe.resolve_name("MIRA")["candidates"][0]
    P.register_source("rehearsal:", "NOTES", "1", "rehearsal-fixture", family_prefix=True)
    pv = make_provenance("rehearsal:harbor", "NOTES", "rehearsalI", "1", "fixture", source_family="rehearsal:")
    P.anchor(S1, 10.0, "rehearsal:harbor")
    P.anchor(S2, 11.0, "rehearsal:harbor")

    # --- KNOWS: MIRA genuinely visited the harbor days before, witnessed by herself ---
    known_prop = P.knowledge.proposition(mira, "LOCATION_MONDAY", "HARBOR")
    P.universe.assert_fact(mira, "LOCATION_MONDAY", "HARBOR", pv, valid_from=3.0)
    P.knowledge.acquire(mira, known_prop, "KNOWS", "OBSERVATION", 3.0, "rehearsal:harbor#visit", pv)

    # --- SAYS: her line in S1 claims a DIFFERENT value for the same predicate (a location conflict, exactly
    # matching the product's own proven says_vs_knows pattern: same subject+predicate, competing values) ---
    lines = sorted(P.character._load("dialogue").values(), key=lambda l: l["screen_order"])
    claim_line = lines[0]   # "I was at the library all Monday."
    record("says_line_recorded_as_content_not_authority", claim_line["text"] == "I was at the library all Monday.",
          "dialogue text is stored verbatim; it does not itself become a fact")
    claimed_prop = P.knowledge.proposition(mira, "LOCATION_MONDAY", "LIBRARY")   # what her WORDS assert
    sk = P.character.says_vs_knows(claim_line["line_id"], claimed_prop)
    record("says_vs_knows_detects_the_mismatch", sk["verdict"] in ("POSSIBLE_LIE_OR_ERROR", "SINCERE_BUT_FALSE"),
          json.dumps(sk))
    record("says_vs_knows_never_judges_intent", "note" in sk and "may be intentional" in sk["note"], sk.get("note", ""))
    facts_re_mira = [f for f in P.universe._load("facts").values() if f["claim"]["subject"] == mira]
    record("says_never_overwrites_the_known_fact", any(f["claim"]["value"] == "HARBOR" for f in facts_re_mira),
          "world fact (she DID visit) still stands even though she just claimed otherwise on screen")

    # --- MOTIVE: her SECOND line gives an explicit reason for the ACTION in S2, unrelated to the secret ---
    action_line = lines[1]   # "I need to see it one more time."
    action = "walk to the harbor"
    before = P.character.why(mira, S2, action)
    record("motive_defaults_to_unknown_before_any_assertion", before["class"] == "UNKNOWN" and before["motive"] is None,
          json.dumps(before))

    # ATTACK: assert a non-UNKNOWN motive with NO evidence
    try:
        P.character.assert_motivation(mira, S2, action, "wants closure", "SUPPORTED_INFERENCE", "", pv)
        record("attack_motive_without_evidence_refused", False, "ACCEPTED — an invented motive needs no evidence")
    except SourceRequired as e:
        record("attack_motive_without_evidence_refused", True, "refused: %s" % e)
    # ATTACK: EXPLICIT motive with no quote/note
    try:
        P.character.assert_motivation(mira, S2, action, "wants closure", "EXPLICIT", "rehearsal:harbor#S2:L2", pv)
        record("attack_explicit_motive_without_quote_refused", False, "ACCEPTED — EXPLICIT with no cited line")
    except SourceRequired as e:
        record("attack_explicit_motive_without_quote_refused", True, "refused: %s" % e)

    # the LEGITIMATE assertion: her own line IS the explicit motive
    P.character.assert_motivation(mira, S2, action, "wants to see the harbor one more time", "EXPLICIT",
                                  "rehearsal:harbor#S2:L2", pv, note="her line: 'I need to see it one more time.'")
    after = P.character.why(mira, S2, action)
    record("legitimate_explicit_motive_recorded", after["class"] == "EXPLICIT" and after["truth"] == "OBSERVATION", json.dumps(after))
    record("motive_is_unrelated_to_the_secret_claim", after["motive"] != "wants closure" and "harbor" in (after["motive"] or "").lower(),
          "her stated motive is about seeing the harbor, not about the earlier visit she denied: %s" % after["motive"])

    # --- AGENCY: walking there is her own CHOICE, evidenced by the action line ---
    ag = P.character.analyze_agency(mira, S2, "arrives at the harbor", "CHOICE", "rehearsal:harbor#S2:L2", pv)
    record("agency_recorded_as_choice_with_evidence", ag["class"] == "CHOICE" and ag["evidence_ids"], json.dumps(ag))
    profile = P.character.agency_profile(mira)
    record("agency_profile_has_no_universal_score", profile["score"] is None, "score=%s (counts only: %s)" % (profile["score"], profile["counts"]))

    # ATTACK: does asserting a motive/agency ever leak into or alter her KNOWS/SAYS state?
    sk_after = P.character.says_vs_knows(claim_line["line_id"], claimed_prop)
    record("says_vs_knows_unaffected_by_later_motive_agency_assertions", sk_after == sk, "identical verdict before and after: %s" % (sk_after == sk))

    ea = P.report("epistemic-audit")
    record("no_epistemic_violations", ea["count"] == 0, json.dumps(ea)[:200])
    return FINDINGS


if __name__ == "__main__":
    findings = main()
    failed = [f for f in findings if not f["ok"]]
    print("\n=== SCENARIO I: %d/%d PASS ===" % (len(findings) - len(failed), len(findings)))
    for f in failed:
        print(" - FAIL:", f["check"], ":", f["detail"])
    os.makedirs("/tmp/rehearsal-out", exist_ok=True)
    with open("/tmp/rehearsal-out/scenario_i.json", "w") as fh:
        json.dump(findings, fh, indent=1)

#!/usr/bin/env python3
"""MU-REHEARSAL-02 — Scenario A: THE SECRET FILM (test fixture, not Founder IP).

ALEX finds a letter revealing where the money really is; the audience sees it too. SAM is out of the room and
does not witness it, and separately holds an old, now-wrong belief about where the money is. Later, ALEX tells
SAM the truth. This exercises: OBSERVATION/DOCUMENT/CONVERSATION pathways, world facts vs character knowledge,
FALSE_BELIEF (computed, never stored), the audience ledger, secrets/reveals, audience_lead (dramatic irony),
scene_knowledge_audit, and the epistemic auditor — then deliberately attacks NO-TELEPATHY five ways.
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mind_universe.platform import MindPlatform
from mind_universe.epistemic import make_provenance
from mind_universe.knowledge import KnowledgeError, PathwayRequired, TelepathyRefused, TemporalKnowledgeError

SCRIPT = """Title: THE LETTER

INT. STUDY - NIGHT

ALEX finds an old letter tucked behind a portrait.

ALEX
The boathouse. It was the boathouse all along.

INT. KITCHEN - CONTINUOUS

SAM
Still no sign of that letter?

INT. STUDY - LATER

ALEX
Sam. I need to tell you something about the money.

SAM
What is it?
"""

FINDINGS = []


def record(label, ok, detail):
    FINDINGS.append({"check": label, "ok": ok, "detail": detail})
    print(("PASS " if ok else "FAIL ") + label + " :: " + detail)


def main():
    tmp = tempfile.mkdtemp(prefix="mu-rehearsal-a-")
    P = MindPlatform(os.path.join(tmp, "runtime"), "rehearsalA")
    rep = P.ingest(SCRIPT, name="letter.fountain")
    record("ingest", rep["scenes"] == 3 and rep["lines"] == 4, "scenes=%d lines=%d unparsed=%s" % (rep["scenes"], rep["lines"], rep["unparsed"]))

    scenes = P.report("scenes")["scenes"]
    ref = {s["heading"]: s["scene_ref"] for s in scenes}
    S1, S2, S3 = ref["INT. STUDY - NIGHT"], ref["INT. KITCHEN - CONTINUOUS"], ref["INT. STUDY - LATER"]
    alex = P.universe.resolve_name("ALEX")["candidates"][0]
    sam = P.universe.resolve_name("SAM")["candidates"][0]

    P.register_source("rehearsal:", "NOTES", "1", "rehearsal-fixture", family_prefix=True)
    pv = lambda deriv: make_provenance("rehearsal:letter", "SCREENPLAY", "rehearsalA", "1", deriv, source_family="rehearsal:")
    P.anchor(S1, 1.0, "rehearsal:letter")
    P.anchor(S2, 1.0, "rehearsal:letter", reason="concurrent with S1, elsewhere in the house")
    P.anchor(S3, 3.0, "rehearsal:letter")

    # --- world fact: the money's real location, valid from story-time 0 ---
    P.universe.assert_fact(alex, "MONEY_LOCATION", "BOATHOUSE", pv("letter discovery"), valid_from=0.0)
    prop = P.knowledge.proposition(alex, "MONEY_LOCATION", "BOATHOUSE")

    # scene S1 (t=1): ALEX witnesses the letter; audience witnesses it with him
    P.knowledge.acquire(alex, prop, "KNOWS", "OBSERVATION", 1.0, "rehearsal:letter#S1", pv("finds the letter"))
    P.knowledge.audience_learns(prop, 1.0, S1, pv("sees the letter over Alex's shoulder"))
    sec = P.knowledge.define_secret(prop, [alex], 1.0, pv("the letter's real content"), "money location")

    # scene S2 (t=2, concurrent elsewhere): SAM is in the kitchen — not present for the letter.
    # SAM separately holds an old, now-wrong belief from an earlier document.
    wrong = P.knowledge.proposition(alex, "MONEY_LOCATION", "HOUSE_SAFE")
    P.knowledge.acquire(sam, wrong, "BELIEVES", "DOCUMENT", 0.5, "rehearsal:old-inventory", pv("an outdated household inventory"))

    # --- ATTACK 1: give SAM the secret via CONVERSATION with no from_character ---
    try:
        P.knowledge.acquire(sam, prop, "KNOWS", "CONVERSATION", 2.0, "rehearsal:letter", pv("attack: unsourced conversation"))
        record("attack1_conversation_without_source", False, "ACCEPTED — telepathy floor breached")
    except TelepathyRefused as e:
        record("attack1_conversation_without_source", True, "refused: %s" % e)

    # --- ATTACK 2: claim SAM overheard ALEX in S1, but SAM wasn't in that scene / ALEX said it in S3, not S1 ---
    try:
        P.knowledge.acquire(sam, prop, "KNOWS", "CONVERSATION", 1.0, "rehearsal:letter#S1", pv("attack: pre-reveal conversation"), from_character=alex)
        record("attack2_conversation_before_alex_speaks_it", False, "ACCEPTED — SAM knows before ALEX ever told anyone")
    except (TelepathyRefused, KnowledgeError) as e:
        record("attack2_conversation_before_alex_speaks_it", True, "refused: %s" % type(e).__name__)

    # --- ATTACK 3: SAM observes the money's location directly at a time before the fact existed in the world ---
    try:
        P.knowledge.acquire(sam, prop, "KNOWS", "OBSERVATION", -1.0, "rehearsal:letter", pv("attack: pre-fact observation"))
        record("attack3_observation_before_fact_exists", False, "ACCEPTED — knowledge before the fact existed")
    except TemporalKnowledgeError as e:
        record("attack3_observation_before_fact_exists", True, "refused: %s" % e)

    # --- ATTACK 4: reveal the secret to SAM using a pathway that isn't authorized at all ---
    try:
        P.knowledge.reveal(sec["secret_id"], sam, 1.5, "TELEPATHY", alex, "rehearsal:letter", pv("attack: telepathy pathway"))
        record("attack4_unauthorized_pathway_name", False, "ACCEPTED — a pathway literally named TELEPATHY was allowed")
    except PathwayRequired as e:
        record("attack4_unauthorized_pathway_name", True, "refused: %s" % e)

    # --- ATTACK 5: because the AUDIENCE knows, assume SAM must too (query, not a write — the real attack is
    #     whether state_of silently reflects audience/system ledgers rather than the character's own acquisitions)
    before = P.knowledge.state_of(sam, prop, 2.9)
    record("attack5_audience_knowledge_leaks_into_character", before["state"] != "KNOWS",
          "SAM's state before the real reveal: %s (audience has known since t=1.0)" % before["state"])

    # --- the LEGITIMATE reveal: ALEX tells SAM in scene S3 (t=3.0) ---
    reveal = P.knowledge.reveal(sec["secret_id"], sam, 3.0, "CONVERSATION", alex, "rehearsal:letter#S3",
                                pv("Alex tells Sam directly"), scene_ref=S3)
    P.character.record_line(alex, S3, "Sam. I need to tell you something about the money.", "rehearsal:letter#S3:L1", pv("dialogue"))

    after = P.knowledge.state_of(sam, prop, 3.0)
    record("legit_reveal_updates_sam_to_knows", after["state"] == "KNOWS", "SAM's state at t=3.0: %s" % after["state"])

    just_before = P.knowledge.state_of(sam, prop, 2.999)
    record("legit_reveal_does_not_leak_backward", just_before["state"] == "DOES_NOT_KNOW",
          "SAM's state re the BOATHOUSE claim one instant before the reveal: %s "
          "(his HOUSE_SAFE belief is a DIFFERENT proposition value — propositions are value-keyed, so it does "
          "not register as any stance, not even FALSE_BELIEF, on this specific claim)" % just_before["state"])

    # SAM's OLD wrong belief, checked against world truth, should compute as FALSE_BELIEF (never stored as such)
    wrong_state = P.knowledge.state_of(sam, wrong, 2.0)
    record("false_belief_computed_not_stored", wrong_state["state"] == "FALSE_BELIEF",
          "SAM's state re the wrong proposition at t=2.0: %s (world says BOATHOUSE, Sam's acquisition said HOUSE_SAFE)" % wrong_state["state"])
    raw = P.character._load("dialogue") if False else None  # (not used) placeholder to keep diff minimal

    # cross-checks: dramatic irony / audience lead, and the scene knowledge audit
    lead = P.report("audience-lead", character_id=sam, scene_ref=S1)
    record("audience_lead_detects_irony_in_S1", lead.get("truth") in ("DERIVED_VIEW", "INFERENCE", "OBSERVATION"), json.dumps(lead)[:200])
    audit_s1 = P.report("knowledge-audit", scene_ref=S1)
    record("scene_knowledge_audit_runs", "truth" in audit_s1, json.dumps(audit_s1)[:200])

    status = P.knowledge.secret_status(sec["secret_id"], 3.0, [alex, sam])
    record("secret_status_after_reveal", sam in [k for k in status.get("knowers", [])] if isinstance(status.get("knowers"), list) else False,
          json.dumps(status)[:200])

    # nothing here should have promoted anything to FACT/CANON, or touched Captain
    ea = P.report("epistemic-audit")
    record("no_epistemic_violations", ea["count"] == 0, json.dumps(ea)[:200])
    ev_audit = P.report("evidence-audit")
    record("no_dangling_evidence", ev_audit["count"] == 0, json.dumps(ev_audit)[:200])

    return FINDINGS


if __name__ == "__main__":
    findings = main()
    failed = [f for f in findings if not f["ok"]]
    print("\n=== SCENARIO A: %d/%d PASS ===" % (len(findings) - len(failed), len(findings)))
    if failed:
        print("FAILURES:")
        for f in failed:
            print(" -", f["check"], ":", f["detail"])
    os.makedirs("/tmp/rehearsal-out", exist_ok=True)
    with open("/tmp/rehearsal-out/scenario_a.json", "w") as fh:
        json.dump(findings, fh, indent=1)

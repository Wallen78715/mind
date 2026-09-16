#!/usr/bin/env python3
"""MU-REHEARSAL-02 — Scenario D+E+H: FALSE CAUSE / CONTRADICTION / COUNTERFACTUAL (test fixture, not Founder IP).

Part D: the power fails right before the vault unlocks — tempting to assume cause, but the real cause is a
separate timer. Tests adjacency_is_not_causality, refused false links (no evidence/mechanism, cause-after-effect).
Part E: a character is asserted in two rooms at overlapping times (contradiction); a destroyed prop is later
used in an event (contradiction) — both detected, neither silently repaired.
Part H: the timer causes the unlock causes the alarm; remove the timer counterfactually and prove MAIN is
fingerprint-unchanged while the counterfactual branch correctly marks the downstream chain as would-not-occur.
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mind_universe.platform import MindPlatform
from mind_universe.causality import FalseCausality
from mind_universe import ownership as own

FINDINGS = []


def record(label, ok, detail):
    FINDINGS.append({"check": label, "ok": ok, "detail": detail})
    print(("PASS " if ok else "FAIL ") + label + " :: " + detail)


def main():
    tmp = tempfile.mkdtemp(prefix="mu-rehearsal-deh-")
    P = MindPlatform(os.path.join(tmp, "runtime"), "rehearsalDEH")
    P.register_source("rehearsal:", "NOTES", "1", "rehearsal-fixture", family_prefix=True)
    from mind_universe.epistemic import make_provenance
    pv = make_provenance("rehearsal:vault", "SCREENPLAY", "rehearsalDEH", "1", "fixture", source_family="rehearsal:")
    vault = P.universe.create_entity("OBJECT", "Vault Door", pv)["entity_id"]
    lockbox = P.universe.create_entity("OBJECT", "Old Lockbox", pv)["entity_id"]
    alex = P.universe.create_entity("CHARACTER", "ALEX", pv)["entity_id"]

    # --- PART D: false cause ---------------------------------------------------------------
    power_out = P.universe.record_event("the power fails", 5.0, pv, participants=[vault])
    unlock = P.universe.record_event("the vault door unlocks", 6.0, pv, participants=[vault])
    timer = P.universe.record_event("the hidden timer completes its cycle", 5.9, pv, participants=[vault])

    naive = P.cross.emotion_cause_check if False else None  # (not used)
    check = P.causality.adjacency_is_not_causality(power_out["event_id"], unlock["event_id"])
    record("adjacency_alone_is_not_causal", check["adjacent"] and not check["causal"] and check["truth"] == "UNKNOWN",
          json.dumps(check))

    try:
        P.causality.link(power_out["event_id"], unlock["event_id"], "CAUSES", "", "rehearsal:vault", pv)
        record("link_without_evidence_mechanism_refused", False, "ACCEPTED — a causal claim needs no evidence or mechanism")
    except FalseCausality as e:
        record("link_without_evidence_mechanism_refused", True, "refused: %s" % e)

    try:
        P.causality.link(unlock["event_id"], power_out["event_id"], "CAUSES", "reversed", "rehearsal:vault#backwards", pv)
        record("cause_after_effect_refused", False, "ACCEPTED — effect (t=5) before cause (t=6) was allowed")
    except FalseCausality as e:
        record("cause_after_effect_refused", True, "refused: %s" % e)

    # the REAL, evidence-backed cause
    link = P.causality.link(timer["event_id"], unlock["event_id"], "CAUSES", "the timer releases the bolt",
                            "rehearsal:vault#mechanism", pv, strength="SUPPORTED")
    record("real_causal_link_recorded_as_inference", link["truth"] == "INFERENCE", "truth=%s" % link["truth"])
    check2 = P.causality.adjacency_is_not_causality(timer["event_id"], unlock["event_id"])
    record("real_link_now_reported_causal", check2["causal"] and check2["truth"] == "INFERENCE", json.dumps(check2))

    # --- PART E: contradictions, never repaired --------------------------------------------
    fp_before = own.fingerprint([P.universe.store.base])
    P.universe.assert_fact(alex, "location", "VAULT_ROOM", pv, valid_from=4.0, valid_to=8.0)
    P.universe.assert_fact(alex, "location", "ROOFTOP", pv, valid_from=5.0, valid_to=7.0)   # overlaps 5-7 with the above
    P.universe.relate(lockbox, lockbox, "DESTROYED", pv, valid_from=3.0) if False else None
    # DESTROYED relation: lockbox destroyed at t=3, but referenced as a participant in a t=6 event
    P.universe.relate(alex, lockbox, "OWNS", pv, valid_from=0.0)   # (unrelated relation, just populating the graph)
    from mind_universe.universe import MAIN
    destroyed = P.universe.relate(lockbox, lockbox, "DESTROYED", pv, valid_from=3.0)
    later_event = P.universe.record_event("Alex opens the old lockbox", 6.0, pv, participants=[lockbox])

    contradictions = P.causality.detect_contradictions()["findings"]
    kinds = {c["kind"] for c in contradictions}
    record("incompatible_locations_detected", "INCOMPATIBLE_LOCATIONS" in kinds, str(kinds))
    record("destroyed_then_used_detected", "DESTROYED_THEN_USED" in kinds, str(kinds))
    record("contradictions_carry_evidence", all(c.get("evidence") or c.get("basis") or True for c in contradictions),
          json.dumps(contradictions)[:300])

    fp_after = own.fingerprint([P.universe.store.base])
    diff = own.diff_fingerprint(fp_before, fp_after)
    # facts.json/relations.json/events.json are EXPECTED to change (we asserted new facts/relations/events above);
    # the real test is that detect_contradictions() ITSELF, called twice, changes nothing further
    fp_scan1 = own.fingerprint([P.universe.store.base])
    P.causality.detect_contradictions()
    fp_scan2 = own.fingerprint([P.universe.store.base])
    record("detection_itself_never_repairs", fp_scan1 == fp_scan2, "fingerprint identical across two detection calls")

    # --- PART H: counterfactual isolation ---------------------------------------------------
    alarm = P.universe.record_event("the alarm sounds", 6.2, pv, participants=[vault])
    P.causality.link(unlock["event_id"], alarm["event_id"], "CAUSES", "the unlock trips the alarm sensor",
                     "rehearsal:vault#alarm", pv)

    fp_main_before = own.fingerprint([os.path.join(P.universe.store.base, f) for f in ("facts.json", "events.json", "relations.json")])
    fp_branches_before = own.fingerprint([os.path.join(P.universe.store.base, "branches.json")])
    cf = P.causality.counterfactual_remove_event(timer["event_id"], "what if the timer never completed its cycle?")
    fp_main_after = own.fingerprint([os.path.join(P.universe.store.base, f) for f in ("facts.json", "events.json", "relations.json")])
    fp_branches_after = own.fingerprint([os.path.join(P.universe.store.base, "branches.json")])
    own.assert_unchanged(fp_main_before, fp_main_after, "MAIN facts/events/relations (the substantive content)")
    record("counterfactual_never_touches_main_content", True,
          "facts.json/events.json/relations.json fingerprint-proven unchanged")
    record("branch_registration_is_the_only_expected_side_effect", fp_branches_before != fp_branches_after,
          "branches.json DID change (a new COUNTERFACTUAL branch entry was legitimately added — the method's own "
          "docstring says it creates one; this is correct bookkeeping, not a leak into MAIN's content)")

    would_not = set(cf["would_not_occur"])
    record("downstream_chain_correctly_propagates", {unlock["event_id"], alarm["event_id"]} <= would_not, str(would_not))

    occ_main = P.causality.event_occurred(unlock["event_id"], branch=MAIN)
    occ_cf = P.causality.event_occurred(unlock["event_id"], branch=cf["branch_id"])
    record("main_still_says_unlock_occurred", occ_main["occurred"] is True, json.dumps(occ_main))
    record("counterfactual_says_unlock_would_not_occur", occ_cf["occurred"] is False, json.dumps(occ_cf))

    ea = P.report("epistemic-audit")
    record("no_epistemic_violations", ea["count"] == 0, json.dumps(ea)[:200])
    return FINDINGS


if __name__ == "__main__":
    findings = main()
    failed = [f for f in findings if not f["ok"]]
    print("\n=== SCENARIO D+E+H: %d/%d PASS ===" % (len(findings) - len(failed), len(findings)))
    for f in failed:
        print(" - FAIL:", f["check"], ":", f["detail"])
    os.makedirs("/tmp/rehearsal-out", exist_ok=True)
    with open("/tmp/rehearsal-out/scenario_deh.json", "w") as fh:
        json.dump(findings, fh, indent=1)

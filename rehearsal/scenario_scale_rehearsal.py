#!/usr/bin/env python3
"""MU-REHEARSAL-02 — §027 REALISTIC SCALE (test fixture, not Founder IP, NOT a production benchmark).

Programmatically constructs a deterministic ~100-scene screenplay (no hand-written prose), ingests it through
the real platform, layers on interleaved knowledge states, several secrets/reveals, recurring-prop continuity,
and a couple of causal links, then measures ingest time, per-query response time, and store growth. This is
rehearsal evidence about whether the machinery still behaves correctly at scale, not a certified benchmark.
"""
import json
import os
import random
import sys
import time
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mind_universe.platform import MindPlatform
from mind_universe.epistemic import make_provenance

random.seed(20260916)   # deterministic

CHARACTERS = ["ALEX", "SAM", "MIRA", "NOAH", "PRIYA", "DEV", "ELLA", "OMAR"]
LOCATIONS = ["OFFICE", "WAREHOUSE", "APARTMENT", "STREET", "DINER", "ROOFTOP", "STATION", "PARK", "GARAGE", "LOBBY"]
TIMES = ["DAY", "NIGHT"]
RELATIONS = [None, None, None, None, None, "CONTINUOUS", "LATER", "MOMENTS LATER", "THE NEXT DAY", "FLASHBACK"]
LINES = ["We need to move.", "That's not what I heard.", "Give me a minute.", "It's not that simple.",
         "You said this would work.", "Look at this.", "We're out of time.", "I don't believe you.",
         "Someone's coming.", "This changes everything.", "Not here.", "Just tell me the truth."]

N_SCENES = 100


def build_screenplay():
    lines = ["Title: THE LEDGER (SCALE REHEARSAL FIXTURE)\n\n"]
    scene_specs = []
    for i in range(1, N_SCENES + 1):
        loc = LOCATIONS[i % len(LOCATIONS)]
        tod = TIMES[i % len(TIMES)]
        rel = RELATIONS[i % len(RELATIONS)]
        heading = "%s. %s - %s" % (("INT" if i % 3 else "EXT"), loc, (rel if rel else tod))
        speakers = random.sample(CHARACTERS, k=2)
        lines.append("%s\n\n" % heading)
        for sp in speakers:
            lines.append("%s\n%s\n\n" % (sp, random.choice(LINES)))
        scene_specs.append({"index": i, "heading": heading, "location": loc, "speakers": speakers, "relation": rel})
    return "".join(lines), scene_specs


def main():
    tmp = tempfile.mkdtemp(prefix="mu-rehearsal-scale-")
    P = MindPlatform(os.path.join(tmp, "runtime"), "rehearsalScale")
    script, specs = build_screenplay()
    script_bytes = len(script.encode("utf-8"))

    t0 = time.perf_counter()
    rep = P.ingest(script, name="ledger.fountain")
    ingest_s = time.perf_counter() - t0

    timings = {"script_bytes": script_bytes, "ingest_seconds": round(ingest_s, 4),
              "scenes": rep["scenes"], "lines": rep["lines"], "unparsed": len(rep["unparsed"])}

    scenes = P.report("scenes")["scenes"]
    ref_by_index = {s["screen_order"]: s["scene_ref"] for s in scenes}
    P.register_source("rehearsal:", "NOTES", "1", "rehearsal-fixture", family_prefix=True)
    pv = make_provenance("rehearsal:ledger", "NOTES", "rehearsalScale", "1", "fixture", source_family="rehearsal:")

    # anchor every scene on a monotonic story clock matching screen order (deterministic, simple)
    t0 = time.perf_counter()
    for i in range(1, N_SCENES + 1):
        P.anchor(ref_by_index[i], float(i), "rehearsal:ledger")
    anchor_s = time.perf_counter() - t0
    timings["anchor_all_scenes_seconds"] = round(anchor_s, 4)

    # interleaved knowledge states across 3 characters / 2 propositions
    ledger_entity = P.universe.create_entity("OBJECT", "The Ledger", pv)["entity_id"]
    prop_a = P.knowledge.proposition(ledger_entity, "LOCATION", "SAFE")
    P.universe.assert_fact(ledger_entity, "LOCATION", "SAFE", pv, valid_from=1.0)
    alex = P.universe.resolve_name("ALEX")["candidates"][0]
    sam = P.universe.resolve_name("SAM")["candidates"][0]
    mira = P.universe.resolve_name("MIRA")["candidates"][0]
    P.knowledge.acquire(alex, prop_a, "KNOWS", "OBSERVATION", 1.0, "rehearsal:ledger#k1", pv)
    P.knowledge.acquire(sam, prop_a, "BELIEVES", "DOCUMENT", 5.0, "rehearsal:ledger#k2", pv)
    # SAM learns the truth from ALEX, strictly later than ALEX's own acquisition (respects MU-D29's fix)
    P.knowledge.acquire(sam, prop_a, "KNOWS", "CONVERSATION", 30.0, "rehearsal:ledger#k3", pv, from_character=alex)
    P.knowledge.audience_learns(prop_a, 1.0, ref_by_index[1], pv)

    # 3 secrets with reveals at increasing story time (spread across the fixture)
    for n, (holder, reveal_to, at) in enumerate([(alex, mira, 20.0), (sam, mira, 45.0), (mira, alex, 80.0)], start=1):
        sec_prop = P.knowledge.proposition(ledger_entity, "SECRET_%d" % n, "TRUE")
        sec = P.knowledge.define_secret(sec_prop, [holder], float(n), pv, "secret-%d" % n)
        P.knowledge.acquire(holder, sec_prop, "KNOWS", "OBSERVATION", float(n), "rehearsal:ledger#s%d" % n, pv)
        P.knowledge.reveal(sec["secret_id"], reveal_to, at, "CONVERSATION", holder, "rehearsal:ledger#r%d" % n, pv,
                           scene_ref=ref_by_index[int(at)])

    # recurring-prop continuity: the ledger moves through several hands across the fixture
    for i, loc in [(10, "OFFICE_DRAWER"), (35, "MIRA_BAG"), (60, "WAREHOUSE_CRATE"), (90, "SAM_HAND")]:
        P.production.observe_attribute(ledger_entity, ref_by_index[i], "LOCATION", loc, "rehearsal:ledger#c%d" % i, pv)

    # 2 causal links
    e1 = P.universe.record_event("the ledger is taken from the office", 10.0, pv, participants=[ledger_entity])
    e2 = P.universe.record_event("Mira confronts Sam at the warehouse", 60.0, pv, participants=[mira, sam])
    P.causality.link(e1["event_id"], e2["event_id"], "ENABLES", "the missing ledger is what draws Mira to the warehouse",
                     "rehearsal:ledger#mechanism", pv)

    # === measure query responsiveness on the now-populated universe ===
    queries = {}
    for label, fn in [
        ("report_scenes", lambda: P.report("scenes")),
        ("report_clock", lambda: P.report("clock")),
        ("report_continuity", lambda: P.production.continuity_report()),
        ("report_evidence_audit", lambda: P.report("evidence-audit")),
        ("report_epistemic_audit", lambda: P.report("epistemic-audit")),
        ("report_scorecard", lambda: P.report("scorecard")),
        ("doctor", lambda: P.doctor()),
    ]:
        t0 = time.perf_counter()
        result = fn()
        queries[label] = {"seconds": round(time.perf_counter() - t0, 5)}
    timings["queries"] = queries

    counts = {
        "entities": len(P.universe._load("entities")),
        "facts": len(P.universe._load("facts")),
        "events": len(P.universe._load("events")),
        "scenes": len(P.film._load("scenes")),
        "dialogue_lines": len(P.character._load("dialogue")),
        "knowledge_acquisitions": len(P.knowledge._load("acquisitions")),
        "secrets": len(P.knowledge._load("secrets")),
        "continuity_observations": len(P.production._load("continuity")),
        "causal_links": len(P.causality._load("links")),
        "evidence_sources": len(P.evidence.sources()["sources"]),
        "audit_log_entries": len(P.audit.entries()),
    }

    # correctness checks at scale, not just speed
    checks = []
    cont = P.production.continuity_report()
    ledger_findings = [f for f in cont["findings"] if f["subject"] == ledger_entity]
    checks.append({"check": "recurring_prop_continuity_tracked_at_scale", "ok": len(ledger_findings) == 3,
                   "detail": "4 location observations across 100 scenes -> 3 consecutive changes found: %s"
                             % [(f["from"], f["to"]) for f in ledger_findings]})
    sam_state = P.knowledge.state_of(sam, prop_a, 29.9)
    checks.append({"check": "sam_does_not_know_truth_before_the_reveal_at_scale", "ok": sam_state["state"] != "KNOWS",
                   "detail": "Sam's state one instant before Alex tells him, in a 100-scene universe: %s" % sam_state["state"]})
    sam_state_after = P.knowledge.state_of(sam, prop_a, 30.0)
    checks.append({"check": "sam_knows_truth_at_and_after_the_reveal", "ok": sam_state_after["state"] == "KNOWS",
                   "detail": "Sam's state at t=30.0 (the reveal): %s" % sam_state_after["state"]})
    ea = P.report("evidence-audit")
    checks.append({"check": "no_dangling_evidence_at_scale", "ok": ea["count"] == 0, "detail": json.dumps(ea)[:200]})
    epa = P.report("epistemic-audit")
    checks.append({"check": "no_epistemic_violations_at_scale", "ok": epa["count"] == 0, "detail": json.dumps(epa)[:200]})
    fp1 = json.dumps(P.report("scenes"), sort_keys=True)
    fp2 = json.dumps(P.report("scenes"), sort_keys=True)
    checks.append({"check": "repeated_report_call_is_deterministic", "ok": fp1 == fp2, "detail": "same report called twice produces byte-identical JSON"})

    return timings, counts, checks


if __name__ == "__main__":
    timings, counts, checks = main()
    print("=== TIMINGS (sandbox only, not a production benchmark) ===")
    print(json.dumps(timings, indent=1))
    print("=== COUNTS ===")
    print(json.dumps(counts, indent=1))
    print("=== CORRECTNESS AT SCALE ===")
    failed = [c for c in checks if not c.get("ok", True)]
    for c in checks:
        print(("PASS " if c.get("ok") else "FAIL ") + c["check"])
    print("\n%d/%d correctness checks pass" % (len(checks) - len(failed), len(checks)))
    os.makedirs("/tmp/rehearsal-out", exist_ok=True)
    with open("/tmp/rehearsal-out/scale_rehearsal.json", "w") as fh:
        json.dump({"timings": timings, "counts": counts, "checks": checks}, fh, indent=1)

#!/usr/bin/env python3
"""MU-MEGA Waves B + CY — capability registry and completion matrix.

Semantics are declared here; completeness is checked against the INDEPENDENT
population produced by scripts/mu_census.py (git + AST), never against this
file itself. Refuses (exit 3) if: an engine class in the census has no
capability; a capability names a module, test module or mutation list that
does not exist; a status is outside the seven allowed; a wave is unclassified.
"""
import argparse
import json
import os
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATUSES = ("IMPLEMENTED_AND_BUILDER_VERIFIED", "IMPLEMENTED_WITH_LIMITATION", "EXPERIMENTAL_QUARANTINED",
            "BLOCKED_EXTERNAL", "DEFERRED_BY_ARCHITECTURE", "REJECTED", "NOT_APPLICABLE")

# capability_id, owner_module, engine classes, layer, status, tests, mutation lists, limitations
CAPS = [
    ("firewall.target_identity", "mind_universe/target_identity.py", [], "M0", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_m0_firewall.py"], ["MU_MUTATIONS"], []),
    ("firewall.runtime_root", "mind_universe/runtime_root.py", ["IsolatedRuntimeRoot", "WriterLock"], "M0", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_m0_firewall.py"], ["MU_MUTATIONS"], []),
    ("firewall.ownership", "mind_universe/ownership.py", ["GovernedStore"], "M0", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_m0_firewall.py"], ["MU_MUTATIONS"], ["CAPTAIN namespace write forbidden is proven locally (fingerprint); no external bridge exists"]),
    ("firewall.readonly_adapters", "mind_universe/adapters_readonly.py", ["AuthorityReadAdapter", "CapabilityReadAdapter", "HZReadAdapter"], "M0", "IMPLEMENTED_WITH_LIMITATION", ["tests/test_mu_m0_firewall.py"], ["MU_MUTATIONS"], ["HZ adapter answers NOT CONNECTED only; HZ is absent machine-wide"]),
    ("firewall.process_forensics", "mind_universe/process_forensics.py", [], "M0", "IMPLEMENTED_WITH_LIMITATION", ["tests/test_mu_m0_firewall.py"], ["MU_MUTATIONS"], ["/proc-based; session-aware; Linux only"]),
    ("universe.epistemic", "mind_universe/epistemic.py", ["EpistemicItem", "TransitionEngine"], "U1", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_u1_universe.py"], ["U1_MUTATIONS"], ["nine classes; programme §007 names 12 candidate classes — SOURCE_FACT/PREDICTION/SIMULATION/DERIVED_MEMORY/EXPERIMENTAL_OUTPUT map to FACT/HYPOTHESIS/PROPOSAL/non-class labels (DERIVED_VIEW, LAB_SIMULATION, STALE); see completion matrix note"]),
    ("universe.world", "mind_universe/universe.py", ["Universe"], "U1", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_u1_universe.py"], ["U1_MUTATIONS"], ["story time is numeric or None; no calendar dates/timezones"]),
    ("universe.knowledge", "mind_universe/knowledge.py", ["KnowledgeEngine"], "U2", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_u2_knowledge.py"], ["U2_MUTATIONS"], []),
    ("universe.causality", "mind_universe/causality.py", ["WorldCausality"], "U3", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_u3_causality.py"], ["U3_MUTATIONS"], ["contradiction kinds fixed at six; rules limited to four kinds"]),
    ("mind.film", "mind_universe/film_mind.py", ["FilmMind"], "M1", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_m1_film_mind.py", "tests/test_mu_ingest.py"], ["M1_MUTATIONS", "ANCHOR_MUTATIONS"], ["scenes are mirrored, not owned (HZ owns scene canon)"]),
    ("mind.character", "mind_universe/character_mind.py", ["CharacterMind"], "M2", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_m2_character_mind.py"], ["M2_MUTATIONS"], []),
    ("mind.staging", "mind_universe/staging_mind.py", ["StagingMind"], "M3", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_m3_staging.py"], ["M3_MUTATIONS"], ["visibility only within one zone; no line-of-sight model"]),
    ("mind.camera", "mind_universe/camera_mind.py", ["CameraMind"], "M4", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_m4_camera.py"], ["M4_MUTATIONS"], ["proposals only; no production authority"]),
    ("mind.editorial", "mind_universe/editorial_mind.py", ["EditorialMind"], "M5", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_m5_editorial.py"], ["M5_MUTATIONS"], ["TEMP≠CLEARED enforced; no rights verification exists (rights are evidence ids, never clearance)"]),
    ("mind.production", "mind_universe/production_mind.py", ["ProductionMind"], "M6", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_m6_production.py"], ["M6_MUTATIONS", "SYS_MUTATIONS"], ["formal domains only for impossibility"]),
    ("mind.decision", "mind_universe/decision_mind.py", ["DecisionMind"], "M7", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_m7_decision.py"], ["M7_MUTATIONS", "SYS_MUTATIONS"], ["founder decisions verified through the Authority read adapter only"]),
    ("mind.cross_checks", "mind_universe/cross_checks.py", ["CrossChecks"], "X1/X2", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_x1_cross_checks.py", "tests/test_mu_ingest.py"], ["X1_MUTATIONS", "X2_MUTATIONS"], []),
    ("meta.mind1", "mind_universe/meta_mind.py", ["MetaMind"], "MM1", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_mm1_meta.py", "tests/test_mu_evidence.py"], ["MM1_MUTATIONS"], ["auditor population is a declared store list (CIRCULAR_POPULATION class) — see Wave BC/BD"]),
    ("meta.mind2", "mind_universe/meta_mind2.py", ["MetaMind2"], "MM2", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_mm2_meta.py"], ["MM2_MUTATIONS"], []),
    ("meta.mind3", "mind_universe/meta_mind3.py", ["MetaMind3"], "MM3", "IMPLEMENTED_WITH_LIMITATION", ["tests/test_mu_mm3_meta.py"], ["MM3_MUTATIONS"], ["proof-coverage graph is a token-level map, not a semantic proof (BRITTLE_STRING_MATCH class)"]),
    ("lab.firewall", "mind_universe/frontier_lab.py", ["FrontierFirewall"], "LAB", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_lab_frontier.py"], ["LAB_MUTATIONS"], []),
    ("lab.narrative_dynamics", "mind_universe/frontier_lab.py", ["NarrativeDynamics"], "LAB", "EXPERIMENTAL_QUARANTINED", ["tests/test_mu_lab_frontier.py"], ["LAB_MUTATIONS"], ["OFF by default; SANDBOX only; outputs LAB_SIMULATION; promotion refused"]),
    ("lab.audience_belief_sim", "mind_universe/frontier_lab.py", ["AudienceBeliefSim"], "LAB", "EXPERIMENTAL_QUARANTINED", ["tests/test_mu_lab_frontier.py"], ["LAB_MUTATIONS"], ["synthetic; never real audience evidence"]),
    ("source.ingest", "mind_universe/ingest.py", ["FountainIngestor"], "ING", "IMPLEMENTED_WITH_LIMITATION", ["tests/test_mu_ingest.py"], ["ING_MUTATIONS", "ING2_MUTATIONS", "DRAFT_MUTATIONS"], ["Fountain only; one document per universe; REAL_SCREENPLAY = BLOCKED_INPUT (no authorized screenplay supplied)"]),
    ("source.evidence_registry", "mind_universe/evidence.py", ["EvidenceRegistry"], "EVR", "IMPLEMENTED_WITH_LIMITATION", ["tests/test_mu_evidence.py"], ["EVR_MUTATIONS"], ["registry proves existence/resolution, not content integrity (Wave BA decision recorded)"]),
    ("operator.cli", "scripts/mu_cli.py", [], "CLI", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_cli.py"], ["CLI_MUTATIONS"], []),
    ("assurance.mutation_harness", "scripts/mu_mutation.py", [], "M0", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_m0_firewall.py"], [], ["self-test with seven controls; baseline-green guard"]),
    ("assurance.gates", "scripts/mu_gate.py", [], "M0", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_m0_firewall.py", "tests/test_mu_checkpoint_gate.py"], [], []),
    ("assurance.self_audit", "scripts/mu_self_audit.py", [], "MM", "IMPLEMENTED_AND_BUILDER_VERIFIED", ["tests/test_mu_system_scenario.py"], [], ["audits the scenario fixture, not a real film"]),
]

# Programme waves → classification (status, evidence pointer, note)
WAVES = {
    "A": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "mega/MU-MEGA-SYSTEM-CENSUS.json", "machine census (git+AST)"),
    "B": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "mega/MU-MEGA-CAPABILITY-REGISTRY.json", "validated against the census population"),
    "C": ("IMPLEMENTED_WITH_LIMITATION", "mind_universe/universe.py", "16 entity kinds incl. works/documents via OBJECT/ARTIFACT; no dedicated 'work' entity"),
    "D": ("IMPLEMENTED_WITH_LIMITATION", "mind_universe/universe.py", "seven time fields; numeric story time only, no calendar/timezone"),
    "E": ("IMPLEMENTED_WITH_LIMITATION", "mind_universe/epistemic.py, meta_mind.py, evidence.py", "claims carry evidence ids and source families; invalidation propagates via staleness; no explicit claim→derived-claim edge store"),
    "F": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "causality.py, meta_mind.py contradiction_core", "found, classified, never resolved"),
    "G": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "epistemic.py UNKNOWN/CONFLICTED; confidence bands", "no manufactured numeric confidence"),
    "H": ("IMPLEMENTED_WITH_LIMITATION", "ingest.py parse_fountain", "no page model; spans are line numbers"),
    "I": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "ingest.py drafts", "older drafts retired STALE, never erased"),
    "J": ("IMPLEMENTED_WITH_LIMITATION", "ingest.py scene diff", "textual diff only; creative significance is not inferred"),
    "K": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "film_mind.py purposes/questions", ""),
    "L": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "character_mind.py", ""),
    "M": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "knowledge.py NO TELEPATHY", ""),
    "N": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "character_mind.py relationships", ""),
    "O": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "character_mind.py arc (template None)", ""),
    "P": ("IMPLEMENTED_WITH_LIMITATION", "character_mind.py lines/subtext/says_vs_knows", "no recipient/promise/threat/question typing"),
    "Q": ("IMPLEMENTED_WITH_LIMITATION", "causality.py rules", "four rule kinds; no genre-expectation class"),
    "R": ("IMPLEMENTED_WITH_LIMITATION", "universe.py LOCATION + staging zones", "no location-level narrative object beyond entity+zones"),
    "S": ("IMPLEMENTED_WITH_LIMITATION", "universe.py facts/relations (location, ownership, DESTROYED)", "custody/transfer are facts, not a dedicated prop engine"),
    "T": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "causality.py links (adjacency≠causality)", ""),
    "U": ("IMPLEMENTED_WITH_LIMITATION", "production_mind.py continuity_report", "returns findings; no CONSISTENT_WITH_OBSERVED_EVIDENCE verdict vocabulary"),
    "V": ("IMPLEMENTED_WITH_LIMITATION", "film_mind.py two clocks + anchors", "no partial-order/simultaneity vocabulary"),
    "W": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "causality.py why/effects_of", ""),
    "X": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "causality.py counterfactual branches", ""),
    "Y": ("IMPLEMENTED_WITH_LIMITATION", "film_mind.py setup/payoff, purposes, questions", "no act/sequence lens"),
    "Z": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "film_mind.py marks + analysis", ""),
    "AA": ("DEFERRED_BY_ARCHITECTURE", "", "theme interpretation not built; would be CREATIVE_JUDGMENT over evidence"),
    "AB": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "camera_mind.py motifs (intentionality UNKNOWN)", ""),
    "AC": ("DEFERRED_BY_ARCHITECTURE", "", "tone lens not built"),
    "AD": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "character_mind.py emotional continuity", ""),
    "AE": ("IMPLEMENTED_WITH_LIMITATION", "editorial_mind.py rhythm; cross_checks information_load", "no scene-length/ratio observations"),
    "AF": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "knowledge.py + film_mind.py two clocks + cross_checks audience_lead", ""),
    "AG": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "film_mind.py questions/reveals; knowledge.py secrets", ""),
    "AH": ("DEFERRED_BY_ARCHITECTURE", "", "genre lenses not built; would be optional interpretive modules"),
    "AI": ("IMPLEMENTED_WITH_LIMITATION", "camera_mind.py + staging_mind.py", "proposals only"),
    "AJ": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "camera_mind.py (shot proposals never authority)", ""),
    "AK": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "editorial_mind.py (SIMULATION, never picture)", ""),
    "AL": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "editorial_mind.py sound/music (TEMP≠CLEARED)", ""),
    "AM": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "staging_mind.py performance_brief (PROPOSAL)", ""),
    "AN": ("IMPLEMENTED_WITH_LIMITATION", "production_mind.py attributes/frictions", "no automatic extraction from prose"),
    "AO": ("IMPLEMENTED_WITH_LIMITATION", "editorial_mind.py clearance states; production_mind RIGHTS domain", "rights_known/unknown/claimed only; no external verification"),
    "AP": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "decision_mind.py dream room", ""),
    "AQ": ("IMPLEMENTED_WITH_LIMITATION", "production_mind.py impossible(); decision_mind resurrection_check", "option-vs-canon collision check not a single API"),
    "AR": ("IMPLEMENTED_WITH_LIMITATION", "production_mind.py decisions (founder-only decide)", "no supersession state on decisions"),
    "AS": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "ownership namespaces + truth labels + lab quarantine", ""),
    "AT": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "meta_mind.py staleness; scenario source advance", ""),
    "AU": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "meta_mind*.py", ""),
    "AV": ("IMPLEMENTED_WITH_LIMITATION", "meta_mind.py lineage/critics; meta_mind2 assumptions", "no single self-critique API"),
    "AW": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "decision_mind.py explain (one-line/detailed/forensic)", ""),
    "AX": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "evidence.py audit_records over meta sweep (MU-D19)", ""),
    "AY": ("IMPLEMENTED_WITH_LIMITATION", "evidence.py families", "prefix collisions resolved by longest match; supplier revocation not modelled"),
    "AZ": ("IMPLEMENTED_WITH_LIMITATION", "meta_mind.py staleness (CURRENT/STALE)", "SUPERSEDED/REVOKED not modelled as evidence states"),
    "BA": ("DEFERRED_BY_ARCHITECTURE", "mega/MU-MEGA-COMPLETION-MATRIX.json (this note)", "DECISION: integrity verification (existence/resolution/hash) is separated from content access in EvidenceRegistry; a kernel-independent, lockdown-proof verification path needs external anchoring that does not exist here — not claimed"),
    "BB": ("IMPLEMENTED_WITH_LIMITATION", "meta_mind.py DERIVED_STORE_FILES", "declared store list (see BC/BD)"),
    "BC": ("IMPLEMENTED_WITH_LIMITATION", "scripts/mu_census.py state_stores vs auditor list (Wave BC check)", "independent AST discovery of stores compared with the auditor's list at completion-gate time"),
    "BD": ("DEFERRED_BY_ARCHITECTURE", "", "CIRCULAR_POPULATION remains OPEN as a class; mitigated by the census cross-check, not closed"),
    "BE": ("DEFERRED_BY_ARCHITECTURE", "", "BRITTLE_STRING_MATCH remains OPEN (proof-coverage token map)"),
    "BF": ("NOT_APPLICABLE", "census route_grep", "no routes exist; none created"),
    "BG": ("BLOCKED_EXTERNAL", "", "REAL_SCREENPLAY = BLOCKED_INPUT; only original fixtures ingested"),
    "BH": ("IMPLEMENTED_WITH_LIMITATION", "evidence.py SOURCE_KINDS", "registration supported; no documents supplied"),
    "BI": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "tests/test_mu_hostile_screenplay.py", "hostile fixtures stay content"),
    "BJ": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "tests/test_mu_hostile_screenplay.py", "no content plane reaches authority"),
    "BK": ("IMPLEMENTED_WITH_LIMITATION", "tests/test_mu_hostile_screenplay.py", "eight attack classes covered; not exhaustive"),
    "BL": ("DEFERRED_BY_ARCHITECTURE", "", "no large-work measurement performed (1 CPU sandbox)"),
    "BM": ("IMPLEMENTED_WITH_LIMITATION", "tests/test_mu_ingest.py drafts", "two-draft stress only"),
    "BN": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "cross-universe tests in every battery; contamination probe", ""),
    "BO": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "ownership.py fingerprint proofs", ""),
    "BP": ("DEFERRED_BY_ARCHITECTURE", "", "bridge contract not specified beyond read adapters"),
    "BQ": ("DEFERRED_BY_ARCHITECTURE", "", "HZ future output contract not specified; HZ absent"),
    "BR": ("IMPLEMENTED_WITH_LIMITATION", "adapters_readonly.py + lab tests", "synthetic HZ contract fixture only"),
    "BS": ("IMPLEMENTED_WITH_LIMITATION", "frontier_lab.py ENGINES (13 named slots)", "programme says 28 slots; 13 are named here, 2 built; the remaining are unnamed and OFF"),
    "BT": ("IMPLEMENTED_WITH_LIMITATION", "frontier_lab.py activation ladder", "admission criteria enforced by the firewall, not per-slot dossiers"),
    "BU": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "frontier_lab.py one-step activation", ""),
    "BV": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "lab tests: OFF keeps the core working", ""),
    "BW": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "frontier_lab.py boundary", ""),
    "BX": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "no optimisation targets exist; score: None everywhere", ""),
    "BY": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "decision_mind.py synthetic lenses", ""),
    "BZ": ("NOT_APPLICABLE", "", "no similarity engine exists"),
    "CA": ("DEFERRED_BY_ARCHITECTURE", "", "Founder briefing engine not built"),
    "CB": ("DEFERRED_BY_ARCHITECTURE", "", "not-a-decision filter not built"),
    "CC": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "production_mind.py decisions vs founder statements", ""),
    "CD": ("DEFERRED_BY_ARCHITECTURE", "", "creative brief generation not built"),
    "CE": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "score: None across engines; scorecard has no single score", ""),
    "CF": ("IMPLEMENTED_WITH_LIMITATION", "self-audit checks (evidence_ids_checked)", "coverage exposed for evidence only"),
    "CG": ("IMPLEMENTED_WITH_LIMITATION", "tests/test_mu_system_scenario.py", "one composed chain"),
    "CH": ("IMPLEMENTED_WITH_LIMITATION", "meta_mind.py contradiction_core + CONFLICTED class", "propagation to dependents via staleness only"),
    "CI": ("IMPLEMENTED_WITH_LIMITATION", "meta_mind.py stale_records", "blast radius by source version only"),
    "CJ": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "restart tests in every battery", ""),
    "CK": ("IMPLEMENTED_WITH_LIMITATION", "universe.py canon lock; runtime_root writer lock", "concurrency proven for canon and root only"),
    "CL": ("IMPLEMENTED_WITH_LIMITATION", "temporal refusals in universe/knowledge", "no timezone/timestamp attacks (numeric story time)"),
    "CM": ("IMPLEMENTED_WITH_LIMITATION", "refusal tests across batteries", "not exhaustive"),
    "CN": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "epistemic.py transition table + pairwise test", ""),
    "CO": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "mutation families per law; proof coverage 15/15", ""),
    "CP": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "harness MU_REACHED probe; target-identity tests", ""),
    "CQ": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "harness NOT_APPLIED verdict", ""),
    "CR": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "harness per-mutant meta-evidence", ""),
    "CS": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "seven verdicts", ""),
    "CT": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "evidence/MU-FINAL-MUTATION-CAMPAIGN-4b9fe8f.json + deltas", "full 274 on base; deltas chained"),
    "CU": ("IMPLEMENTED_WITH_LIMITATION", "harness self-test (7 controls) + checkpoint-gate tests", "post-commit-gate and fake-pass-count are process rules, not meta-mutants"),
    "CV": ("IMPLEMENTED_WITH_LIMITATION", "gate x3 identical digests at every checkpoint", "three runs, not a long flake campaign"),
    "CW": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "scripts/mu_completion_gate.py", ""),
    "CX": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "scripts/mu_self_audit.py + completion gate", ""),
    "CY": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "mega/MU-MEGA-COMPLETION-MATRIX.json", ""),
    "CZ": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "census orphan_candidates = []", "no dead product modules; nothing deleted"),
    "DA": ("IMPLEMENTED_WITH_LIMITATION", "specs/*.md vs census", "docs describe built engines; completion matrix is the machine truth"),
    "DB": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "mega/MU-MEGA-CLAIM-CENSUS.json", ""),
    "DC": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "clean-room restore + checkpoint gate re-run", ""),
    "DD": ("IMPLEMENTED_WITH_LIMITATION", "tarball restore", "archive = git repository export; no reconstruction from evidence alone"),
    "DE": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "mega/MU-MEGA-LINEAGE.json hz block", "HZ absent; MU_CAUSED_HZ_CHANGE = NO"),
    "DF": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "ownership fingerprint proofs", ""),
    "DG": ("IMPLEMENTED_WITH_LIMITATION", "frontier_lab.py", "13 named slots OFF/quarantined; 28-slot list not defined by this programme"),
    "DH": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "status report truth ceiling", ""),
    "DI": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "candidate tag at completion", ""),
    "DJ": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "mega/ evidence package + manifest", ""),
    "DK": ("IMPLEMENTED_AND_BUILDER_VERIFIED", "mega/MU-MEGA-RED-TEAM-HANDOFF.md (prepared, not executed)", ""),
}


def build(census):
    engines = {rel: cls for rel, cls in census["engines"].items() if rel.startswith("mind_universe/")}
    findings = []
    covered = {}
    for cid, mod, classes, layer, status, tests, mlists, lims in CAPS:
        if status not in STATUSES:
            findings.append("%s: status %s not allowed" % (cid, status))
        if not os.path.exists(os.path.join(REPO, mod)):
            findings.append("%s: owner module %s missing" % (cid, mod))
        for t in tests:
            if not os.path.exists(os.path.join(REPO, t)):
                findings.append("%s: test module %s missing" % (cid, t))
        for ml in mlists:
            if ml not in census["mutation"]["lists"]:
                findings.append("%s: mutation list %s not declared" % (cid, ml))
        for c in classes:
            if c not in engines.get(mod, []):
                findings.append("%s: class %s not found in census for %s" % (cid, c, mod))
            covered[(mod, c)] = cid
    for mod, classes in engines.items():
        for c in classes:
            if (mod, c) not in covered:
                findings.append("engine %s.%s has no capability" % (mod, c))
    for w, (status, ev, note) in WAVES.items():
        if status not in STATUSES:
            findings.append("wave %s: status %s not allowed" % (w, status))
    registry = {"capabilities": [{"capability_id": cid, "owner_module": mod, "engine_classes": classes, "layer": layer, "status": status,
                                  "test_floor": {t: census["tests"]["per_module"].get(t) for t in tests},
                                  "mutation_floor": {ml: census["mutation"]["lists"][ml]["count"] for ml in mlists if ml in census["mutation"]["lists"]},
                                  "limitations": lims, "authority": "NONE (analysis only; founder statements verified via read adapter)",
                                  "state": "MIND namespace (derived)" if mod.startswith("mind_universe") and "universe.py" not in mod and "epistemic" not in mod else "UNIVERSE namespace / harness"}
                                 for cid, mod, classes, layer, status, tests, mlists, lims in CAPS],
                "population_check": {"engines_in_census": sum(len(v) for v in engines.values()), "engines_covered": len(covered), "findings": findings},
                "truth": "OBSERVATION"}
    matrix = {"waves": {w: {"status": s, "evidence": e, "note": n} for w, (s, e, n) in WAVES.items()},
              "capabilities": {c["capability_id"]: c["status"] for c in registry["capabilities"]},
              "status_counts": {s: sum(1 for _, (st, _, _) in WAVES.items() if st == s) + sum(1 for c in registry["capabilities"] if c["status"] == s) for s in STATUSES},
              "hidden_eighth_state": [], "truth": "OBSERVATION"}
    return registry, matrix, findings


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--census", default=os.path.join(REPO, "mega", "MU-MEGA-SYSTEM-CENSUS.json"))
    ap.add_argument("--out-dir", default=os.path.join(REPO, "mega"))
    a = ap.parse_args(argv)
    census = json.load(open(a.census))
    registry, matrix, findings = build(census)
    head = subprocess.check_output(["git", "-C", REPO, "rev-parse", "HEAD"], text=True).strip()
    for name, obj in (("MU-MEGA-CAPABILITY-REGISTRY.json", registry), ("MU-MEGA-COMPLETION-MATRIX.json", matrix)):
        obj["head"] = head; obj["generated_at"] = time.time()
        with open(os.path.join(a.out_dir, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=1, sort_keys=True)
    print("REGISTRY %s: %d capabilities, engines %d/%d covered; MATRIX: %s" % ("PASS" if not findings else "REFUSED", len(CAPS),
          registry["population_check"]["engines_covered"], registry["population_check"]["engines_in_census"], matrix["status_counts"]))
    for f in findings:
        print("  - " + f)
    return 0 if not findings else 3


if __name__ == "__main__":
    sys.exit(main())

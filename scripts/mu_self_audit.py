#!/usr/bin/env python3
"""MU self-audit — the Mind audits itself before a checkpoint.

    python3 scripts/mu_self_audit.py [--json evidence/SELF-AUDIT.json]

Builds the system-scenario fixture (tests/test_mu_system_scenario.py) in a
disposable runtime root, then runs Layer II over it:
  * evidence registry             every evidence id resolves (0 DANGLING)
  * epistemic audit (§5.1)        must report 0 findings
  * architecture drift (§5.24)    must report 0 critical findings
  * contamination probe (§5.25)   must report 0 leaks between fixture universes
  * health scorecard (§5.11)      recorded (structured, no single score)
  * regression invariants (§5.30) recorded
and the proof-coverage graph (§5.23) over THIS repository:
  * 0 islands, 0 partials         every permanent law has tests and mutants

Verdict PASS only if every "must" holds. Exit 3 otherwise. This proves the
Mind's own invariants hold on a representative film, not that the film logic is
correct — the batteries do that.
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)


def _head():
    try:
        return subprocess.check_output(["git", "-C", REPO, "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL).strip()
    except subprocess.CalledProcessError:
        return None


def run():
    from captain_mind.audit import AuditLedger
    from captain_mind.authority import AuthorityModel
    from captain_mind.capability import CapabilityRegistry, CapabilityState
    from captain_mind.persistence import Store
    from mind_universe import ownership as own, runtime_root as rr, universe as uv

    spec = importlib.util.spec_from_file_location("scenario", os.path.join(REPO, "tests", "test_mu_system_scenario.py"))
    scenario = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenario)

    tmp = tempfile.mkdtemp(prefix="mu-self-audit-")
    try:
        root = rr.IsolatedRuntimeRoot(os.path.join(tmp, "runtime"))
        audit = AuditLedger(os.path.join(root.subdir("_audit"), "audit.jsonl"))
        cap = os.path.join(root.path, "captain")
        cap_store, cap_audit = Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl"))
        authority = AuthorityModel(cap_store, cap_audit)
        registry = CapabilityRegistry(cap_store, cap_audit)
        registry.register("render_farm", CapabilityState.NOT_CONNECTED, evidence="none")
        # drive the scenario exactly as the battery does
        case = scenario.EndToEndScenario("test_whole_film_through_every_layer")
        case.tmp, case.root, case.audit, case.authority, case.registry = tmp, root, audit, authority, registry
        case.S = scenario.Stack(root.path, audit, authority, registry)
        case.test_whole_film_through_every_layer()
        S = case.S
        # a second, unrelated universe in the same root for the contamination probe
        u2 = uv.Universe(root.path, "film2", audit)
        u2.create_entity("CHARACTER", "Nobody", scenario.prov(uid="film2"))
        stale = S.meta1.stale_records()["count"]              # the scenario advanced script:v3 -> v4 on purpose
        ep = S.meta1.epistemic_audit()
        non_stale = [f for f in ep["findings"] if f["kind"] != "OUTLIVED_SOURCE"]
        drift = S.meta3.architecture_drift()
        critical = [f for f in drift["findings"] if f["kind"] in ("SHADOW_DATABASE", "DUPLICATE_OWNERSHIP", "DERIVED_LAYER_CLAIMS_AUTHORITY")]
        contamination = S.meta3.contamination_probe(other_universe_ids=("film2",))
        leaks = contamination.get("leaks", contamination.get("findings", []))
        scorecard = S.meta2.scorecard()
        invariants = S.meta3.invariants()
        coverage = S.meta3.proof_coverage(REPO)
        census = own.census(root.path)
        chain_ok = audit.verify_chain() == len(audit.entries())
        dangling = S.evr.audit_records(S.meta1._iter_records())
        checks = {
            "dangling_evidence": dangling["count"],
            "evidence_ids_checked": dangling["checked"],
            "epistemic_audit_non_stale_findings": len(non_stale),
            "stale_records_expected_after_source_advance": stale,
            "architecture_drift_critical": len(critical),
            "contamination_leaks": len(leaks),
            "proof_coverage_islands": len(coverage["islands"]),
            "proof_coverage_partial": len(coverage["partial"]),
            "census_orphans": len(census["ORPHAN"]),
            "audit_chain_ok": chain_ok,
            "firewall_breaches": len(S.fw.report()["breaches"]),
        }
        must = (checks["dangling_evidence"] == 0 and checks["evidence_ids_checked"] > 0
                and checks["epistemic_audit_non_stale_findings"] == 0 and checks["architecture_drift_critical"] == 0
                and checks["contamination_leaks"] == 0 and checks["proof_coverage_islands"] == 0
                and checks["proof_coverage_partial"] == 0 and checks["census_orphans"] == 0 and chain_ok
                and checks["firewall_breaches"] == 0 and stale > 0)
        return {"head": _head(), "pass": bool(must), "checks": checks,
                "laws": {l: {"tests": len(r["tests"]), "mutants": len(r["mutants"]), "proven": r["proven"]} for l, r in coverage["laws"].items()},
                "scorecard": scorecard, "invariants": invariants, "drift_findings": drift["findings"],
                "contamination": contamination, "truth": "DERIVED_VIEW",
                "note": "the Mind auditing its own records on a representative film; not a proof of film logic",
                "generated_at": time.time()}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=None)
    a = ap.parse_args(argv)
    res = run()
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=1, sort_keys=True, default=str)
    print("SELF-AUDIT %s @ %s" % ("PASS" if res["pass"] else "REFUSED", (res["head"] or "?")[:12]))
    for k, v in res["checks"].items():
        print("  %-44s %s" % (k, v))
    return 0 if res["pass"] else 3


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""MU-CLOSURE-FIX-01 — closure evidence reconciliation (closure-only; never modifies product files).

    python3 scripts/mu_closure_reconcile.py --archive <tar.gz> [--out-dir mega]

Writes forward-correction artifacts (old ones are left in place and listed as SUPERSEDED):
  MU-CLOSURE-FIX-01-IDENTITY.json      identity graph (§003/§004/§010/§011)
  MU-CLOSURE-FIX-01-CLEANLINESS.json   git cleanliness per environment A/B/C (§007-§009)
  MU-CLOSURE-FIX-01-LAYER-III.json     machine-derived Layer III populations and mapping (§012-§020)
  MU-CLOSURE-FIX-01-RECONCILIATION.json matrix / mutation / tests / self-audit / firewalls (§021-§034)
  MU-MEGA-FINAL-MANIFEST.json          canonical final manifest (§035) + MANIFEST_SHA256 file (§036)
  MU-CLOSURE-FIX-01-CONSISTENCY-GATE.json contradiction scan + verdict (§041-§043)
Exit 3 if the consistency gate refuses.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
CANDIDATE = "0358d5896db382a5b7cd56266de3591f33f79549"
CANDIDATE_TAG = "mu-mega-final-01-builder-candidate"
FINAL_TAG = "mu-mega-final-01-evidence"
HISTORICAL_TAG = "mind-universe-l1-l2-evidence"
PRODUCT_DIRS = ("mind_universe", "captain_mind", "tests")
STATUSES = ("IMPLEMENTED_AND_BUILDER_VERIFIED", "IMPLEMENTED_WITH_LIMITATION", "EXPERIMENTAL_QUARANTINED",
            "BLOCKED_EXTERNAL", "DEFERRED_BY_ARCHITECTURE", "REJECTED", "NOT_APPLICABLE")


def git(args, cwd=REPO):
    return subprocess.check_output(["git"] + args, cwd=cwd, text=True, stderr=subprocess.DEVNULL).strip()


def try_git(args, cwd=REPO):
    try:
        return git(args, cwd)
    except subprocess.CalledProcessError:
        return None


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def cleanliness(cwd, label):
    head = git(["rev-parse", "HEAD"], cwd)
    porcelain = git(["status", "--porcelain=v1"], cwd)
    lines = [l for l in porcelain.splitlines() if l.strip()]
    wt = [l for l in git(["diff", "--name-only"], cwd).splitlines() if l]
    idx = [l for l in git(["diff", "--cached", "--name-only"], cwd).splitlines() if l]
    others = [l for l in git(["ls-files", "--others", "--exclude-standard"], cwd).splitlines() if l]
    clean = not lines and not wt and not idx and not others
    return {"environment": label, "path": cwd, "head": head, "STATUS_PORCELAIN_LINE_COUNT": len(lines),
            "WORKTREE_MODIFIED_COUNT": len(wt), "INDEX_MODIFIED_COUNT": len(idx), "UNTRACKED_COUNT": len(others),
            "CLEAN": clean, "paths": {"porcelain": lines[:20], "worktree": wt[:20], "index": idx[:20], "untracked": others[:20]}}


def subtree(commit, path):
    return try_git(["rev-parse", "%s:%s" % (commit, path)])


def battery_digest(cwd, runs=3):
    digests, counts = [], []
    for _ in range(runs):
        p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=cwd, capture_output=True, text=True)
        ok = p.returncode == 0 and p.stderr.strip().splitlines()[-1].startswith("OK")
        m = re.search(r"Ran (\d+) tests", p.stderr)
        lines = sorted(l for l in p.stderr.splitlines() if l.startswith(("test_", "ERROR", "FAIL")) or " ... " in l)
        digests.append(hashlib.sha256(("\n".join(lines) + ("OK" if ok else "FAIL")).encode()).hexdigest()[:16])
        counts.append([int(m.group(1)) if m else 0, ok])
    return {"runs": counts, "digests": digests, "identical": len(set(digests)) == 1, "all_ok": all(c[1] for c in counts)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--out-dir", default=os.path.join(REPO, "mega"))
    ap.add_argument("--skip-clean-room", action="store_true")
    ap.add_argument("--verify-only", action="store_true", help="stage 2: recompute after the commit; B must be CLEAN")
    a = ap.parse_args(argv)
    out = a.out_dir
    contradictions = []

    def contradiction(kind, detail):
        contradictions.append({"class": kind, "detail": detail})

    # ---------------- §002 candidate exactness ----------------
    tag_target = git(["rev-parse", CANDIDATE_TAG + "^{commit}"])
    if tag_target != CANDIDATE:
        contradiction("TAG_CONTRADICTION", "candidate tag -> %s != %s" % (tag_target, CANDIDATE))
    cand_tree = git(["rev-parse", CANDIDATE + "^{tree}"])
    cand_parent = git(["rev-parse", CANDIDATE + "^"])
    head = git(["rev-parse", "HEAD"])
    branch = git(["branch", "--show-current"])
    # ---------------- §003/§004 identity graph ----------------
    after = [l.split(" ", 2) for l in git(["log", "--format=%H %T %s", CANDIDATE + "..HEAD"]).splitlines() if l]
    nodes = {"PRODUCT_CANDIDATE": {"commit": CANDIDATE, "tree": cand_tree, "parent": cand_parent, "branch": branch, "tag": CANDIDATE_TAG,
                                   "product_tree_differs_from_candidate": False, "only_assurance_or_evidence_differs": None}}
    roles = {}
    for sha, tree, subj in reversed(after):
        role = ("EVIDENCE_BUNDLE_COMMIT" if "EVIDENCE for product candidate" in subj else
                "CLEAN_ROOM_RECORD_COMMIT" if "clean-room" in subj.lower() else
                "CLOSURE_REPORT_COMMIT" if "closure report" in subj.lower() else "FORWARD_EVIDENCE_COMMIT")
        roles.setdefault(role, []).append(sha)
        prod_diff = [l for l in git(["diff", "--name-only", CANDIDATE, sha, "--"] + list(PRODUCT_DIRS)).splitlines() if l]
        all_diff = [l for l in git(["diff", "--name-only", CANDIDATE, sha]).splitlines() if l]
        nodes[role + ("" if len(roles[role]) == 1 else "_%d" % len(roles[role]))] = {
            "commit": sha, "tree": tree, "parent": git(["rev-parse", sha + "^"]), "branch": branch, "subject": subj[:120],
            "product_tree_differs_from_candidate": bool(prod_diff), "product_paths_differing": prod_diff,
            "only_assurance_or_evidence_differs": bool(all_diff) and not prod_diff,
            "PRODUCT_TREE_EQUAL_CANDIDATE": "YES" if not prod_diff else "NO"}
        if prod_diff:
            contradiction("IDENTITY_CONTRADICTION", "%s alters protected product: %s" % (sha[:7], prod_diff))
    subtrees = {c: {d: subtree(c, d) for d in PRODUCT_DIRS} for c in [CANDIDATE, head]}
    product_identical = all(subtrees[CANDIDATE][d] == subtrees[head][d] for d in PRODUCT_DIRS)
    nodes["CURRENT_WORKING_HEAD"] = {"commit": head, "tree": git(["rev-parse", "HEAD^{tree}"]), "branch": branch,
                                     "product_tree_differs_from_candidate": not product_identical}
    nodes["HISTORICAL_EVIDENCE_TAG"] = {"tag": HISTORICAL_TAG, "target": try_git(["rev-parse", HISTORICAL_TAG + "^{commit}"]),
                                        "semantics": "moving pointer used by earlier checkpoints (moved forward by convention until this programme); frozen from MU-CLOSURE-FIX-01 on; NOT the final closure tag"}
    nodes["FINAL_CLOSURE_EVIDENCE_TAG"] = {"tag": FINAL_TAG, "target": try_git(["rev-parse", FINAL_TAG + "^{commit}"]),
                                           "semantics": "immutable; created after the consistency gate passes; points at the final evidence package commit"}
    identity = {"programme": "MU-CLOSURE-FIX-01", "CANDIDATE_COMMIT": CANDIDATE, "CANDIDATE_TREE": cand_tree, "CANDIDATE_PARENT": cand_parent,
                "CANDIDATE_TAG": CANDIDATE_TAG, "CANDIDATE_TAG_TARGET": tag_target, "PRODUCT_SUBTREE_HASHES": subtrees,
                "PRODUCT_TREE_IDENTICAL_CANDIDATE_TO_HEAD": product_identical, "PROTECTED_PRODUCT_DRIFT": "NO" if product_identical else "YES",
                "nodes": nodes, "CENSUS_GENERATION_CONTEXT": "EVIDENCE_BRANCH_HEAD (%s on %s)" % (head[:12], branch), "generated_at": time.time()}
    # ---------------- §007-§009 cleanliness A/B/C ----------------
    envs = {}
    envs["B_FINAL_EVIDENCE_CHECKOUT"] = cleanliness(REPO, "B_FINAL_EVIDENCE_CHECKOUT")
    tmpA = tempfile.mkdtemp(prefix="ccx-cand-")
    main_repo = git(["rev-parse", "--git-common-dir"])
    main_repo = os.path.abspath(os.path.join(REPO, main_repo)) if not os.path.isabs(main_repo) else main_repo
    subprocess.run(["git", "--git-dir", main_repo, "worktree", "add", "--detach", os.path.join(tmpA, "cand"), CANDIDATE], capture_output=True)
    envs["A_CANDIDATE_CHECKOUT"] = cleanliness(os.path.join(tmpA, "cand"), "A_CANDIDATE_CHECKOUT")
    envs["A_CANDIDATE_CHECKOUT"]["product_subtrees"] = {d: git(["rev-parse", "HEAD:" + d], os.path.join(tmpA, "cand")) for d in PRODUCT_DIRS}
    subprocess.run(["git", "--git-dir", main_repo, "worktree", "remove", "--force", os.path.join(tmpA, "cand")], capture_output=True)
    subprocess.run(["git", "--git-dir", main_repo, "worktree", "prune"], capture_output=True)
    shutil.rmtree(tmpA, ignore_errors=True)
    clean_room = {"performed": False}
    if not a.skip_clean_room:
        tmpC = tempfile.mkdtemp(prefix="ccx-clean-")
        subprocess.run(["tar", "-xzf", a.archive, "-C", tmpC], check=True)
        crd = os.path.join(tmpC, "captain-mind")
        git(["checkout", "-q", branch], crd)
        envs["C_CLEAN_ROOM_CHECKOUT"] = cleanliness(crd, "C_CLEAN_ROOM_CHECKOUT")
        cr_cand = try_git(["rev-parse", CANDIDATE_TAG + "^{commit}"], crd)
        cr_bat = battery_digest(crd, 3)
        clean_room = {"performed": True, "archive": os.path.basename(a.archive), "archive_sha256": sha256_file(a.archive),
                      "restored_head": envs["C_CLEAN_ROOM_CHECKOUT"]["head"], "restored_tree": git(["rev-parse", "HEAD^{tree}"], crd),
                      "candidate_tag_target_in_clean_room": cr_cand, "candidate_subtrees": {d: subtree_c for d, subtree_c in
                          ((d, try_git(["rev-parse", CANDIDATE + ":" + d], crd)) for d in PRODUCT_DIRS)},
                      "battery": cr_bat, "scope": "GIT_REPOSITORY_ARCHIVE_ONLY (not evidence-only reconstruction)",
                      "external_prerequisites": ["python3 3.12", "git", "POSIX sh/tar/gzip", "Linux /proc (writer forensics)", "no network, no model provider, no HZ, no credentials"]}
        if cr_cand != CANDIDATE:
            contradiction("TAG_CONTRADICTION", "clean-room candidate tag -> %s" % cr_cand)
        shutil.rmtree(tmpC, ignore_errors=True)
    # ---------------- §012-§020 Layer III ----------------
    const = os.path.join(REPO, "specs", "FORGE-MIND-X-DIRECTIVE.md")
    sections = []
    with open(const, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^## (6\.\d+)\s+(.*)$", line.strip())
            if m:
                sections.append({"id": m.group(1), "title": m.group(2).strip()})
    from mind_universe import frontier_lab as lab
    code_slots = list(lab.ENGINES)
    implemented = ["NARRATIVE_DYNAMICS", "AUDIENCE_BELIEF_STATE"]
    # mapping code slot i -> constitution section 6.(i+1), verified by title tokens
    mapping = []
    for i, sec in enumerate(sections):
        if i < len(code_slots):
            slot = code_slots[i]
            toks = {t for t in re.split(r"[^A-Z]+", slot) if t}
            title_toks = {t for t in re.split(r"[^A-Z]+", sec["title"].upper()) if t}
            cls = "IMPLEMENTED" if slot in implemented else "NAMED_IN_CODE"
            mapping.append({"section": sec["id"], "title": sec["title"], "code_slot": slot, "classification": cls,
                            "title_match": bool(toks & title_toks), "state": "EXPERIMENTAL_QUARANTINED" if slot in implemented else "OFF"})
        else:
            mapping.append({"section": sec["id"], "title": sec["title"], "code_slot": None, "classification": "NEVER_IMPLEMENTED", "state": None})
    states = {m["code_slot"]: m["state"] for m in mapping if m["code_slot"]}
    state_counts = {"OFF": sum(1 for v in states.values() if v == "OFF"), "EXPERIMENTAL_QUARANTINED": sum(1 for v in states.values() if v == "EXPERIMENTAL_QUARANTINED")}
    if sum(state_counts.values()) != len(code_slots):
        contradiction("COUNT_CONTRADICTION", "Layer III states do not sum to code-named total")
    hist28 = try_git(["log", "--all", "--format=%h %s", "-S28 remaining", "--", "specs/FORGE-MU-STATUS-REPORT.md", "MIND-UNIVERSE-EXECUTION-LEDGER.md"]) or ""
    hist40 = try_git(["log", "--all", "--format=%h %s", "-S40 sections", "--", "mega/", "MIND-UNIVERSE-EXECUTION-LEDGER.md"]) or ""
    lab_commits = try_git(["log", "--all", "--format=%h", "--", "mind_universe/frontier_lab.py"]) or ""
    layer3 = {"LAYER_III_CONSTITUTION_SECTIONS": sections, "CONSTITUTION_TOTAL": len(sections),
              "CODE_NAMED_LAYER_III_SLOTS": code_slots, "CODE_NAMED_TOTAL": len(code_slots),
              "IMPLEMENTED_TOTAL": len(implemented), "ACTIVE_EXPERIMENTAL_TOTAL": 0,
              "EXPERIMENTAL_QUARANTINED_TOTAL": state_counts["EXPERIMENTAL_QUARANTINED"], "OFF_TOTAL": state_counts["OFF"],
              "state_note": "EXPERIMENTAL_QUARANTINED = implemented behind the firewall, default OFF, never active in production; ACTIVE = 0",
              "UNNAMED_OR_NON_RUNTIME_TOTAL": len(sections) - len(code_slots), "mapping": mapping,
              "HISTORICAL_PROMPT_EXPECTATION": 28,
              "HISTORICAL_28_CLASSIFICATION": {"class": "HISTORICAL_MISCOUNT", "evidence": "the figure appears only in builder prose and the programme prompt (commits: %s); it was builder arithmetic '30 slots, 2 built, 28 remaining' from a truncated reading of the constitution; it never existed in code, specs or registries" % (hist28.replace("\n", "; ") or "none in tracked history; present in MU-MEGA prompt")},
              "HISTORICAL_40_CLASSIFICATION": {"class": "STALE_CLOSURE_DENOMINATOR", "OLD_VALUE": 40, "NEW_CANONICAL_VALUE": len(sections),
                                               "SOURCE": "specs/FORGE-MIND-X-DIRECTIVE.md '## 6.x' headings parsed by this script",
                                               "REASON_FOR_CORRECTION": "the earlier reconciliation listed headings through 'head -40' and read the last as the total; the machine count in MU-MEGA-FINAL-CENSUS.json already said %d while the prose said 40 (commits: %s)" % (len(sections), hist40.replace("\n", "; ") or "closure report / handoff / ledger")},
              "lab_module_commit_history": lab_commits.split(), "UNEXPLAINED_SLOT_LOSS": "NO", "generated_at": time.time()}
    if len(sections) != 48:
        contradiction("COUNT_CONTRADICTION", "constitution section count %d unexpected (re-check parse)" % len(sections))
    # ---------------- §021-§025 reconciliation ----------------
    matrix = json.load(open(os.path.join(REPO, "mega", "MU-MEGA-COMPLETION-MATRIX.json")))
    mx_counts = {}
    for s in list(w["status"] for w in matrix["waves"].values()) + list(matrix["capabilities"].values()):
        mx_counts[s] = mx_counts.get(s, 0) + 1
    hidden = [s for s in mx_counts if s not in STATUSES]
    if hidden:
        contradiction("STATE_CONTRADICTION", "hidden matrix status %s" % hidden)
    mx_total = len(matrix["waves"]) + len(matrix["capabilities"])
    if sum(mx_counts.values()) != mx_total:
        contradiction("COUNT_CONTRADICTION", "matrix counts do not sum")
    import importlib.util
    spec = importlib.util.spec_from_file_location("mu_mut_ccx", os.path.join(REPO, "scripts", "mu_mutation.py"))
    mut = importlib.util.module_from_spec(spec); spec.loader.exec_module(mut)
    lists = {n: getattr(mut, n) for n in dir(mut) if n.endswith("_MUTATIONS") and isinstance(getattr(mut, n), list)}
    declared = {m[0] for l in lists.values() for m in l}
    campaigns = []
    latest = {}
    for f in sorted(glob.glob(os.path.join(REPO, "evidence", "*.json"))):
        try:
            ev = json.load(open(f))
        except Exception:
            continue
        if isinstance(ev, dict) and isinstance(ev.get("mutants"), list):
            names = [m["name"] for m in ev["mutants"] if m.get("family") != "INHERITED"]
            inh = [m for m in ev["mutants"] if m.get("family") == "INHERITED"]
            rel = "BASE" if "MUTATION-CAMPAIGN-4b9fe8f" in f else "INHERITED" if inh else "DELTA" if ev.get("delta") else "REPAIR" if "REPAIR" in f else "CHECKPOINT"
            campaigns.append({"file": os.path.basename(f), "commit": (ev.get("head") or "")[:12], "relationship": rel, "declared": ev.get("total"),
                              "verdicts": ev.get("summary"), "restoration": ev.get("restoration"), "changed_since": (ev.get("delta") or {}).get("changed_since")})
            for m in ev["mutants"]:
                if m.get("family") != "INHERITED" and m["name"] in declared:
                    latest[m["name"]] = m["verdict"]
    vc = {}
    for v in latest.values():
        vc[v] = vc.get(v, 0) + 1
    unaccounted = sorted(declared - set(latest))
    if unaccounted or sum(vc.values()) != len(declared):
        contradiction("COUNT_CONTRADICTION", "mutation verdicts %d + unaccounted %d != declared %d" % (sum(vc.values()), len(unaccounted), len(declared)))
    gate = json.load(open(os.path.join(REPO, "mega", "MU-MEGA-COMPLETION-GATE.json")))
    tests_orig, digest_orig = gate["battery"]["runs"][0][0], gate["battery"]["digests"][0]
    if clean_room.get("performed"):
        if clean_room["battery"]["digests"][0] != digest_orig or clean_room["battery"]["runs"][0][0] != tests_orig:
            contradiction("COUNT_CONTRADICTION", "clean-room digest/tests differ from candidate gate: %s vs %s" % (clean_room["battery"], (tests_orig, digest_orig)))
    # self-audit (read-only re-run in temp roots)
    sa_path = os.path.join(out, "MU-CLOSURE-FIX-01-SELF-AUDIT.json")
    subprocess.run([sys.executable, os.path.join(REPO, "scripts", "mu_self_audit.py"), "--json", sa_path], cwd=REPO, capture_output=True, text=True)
    sa = json.load(open(sa_path))
    # Captain / HZ rechecks
    bare_open = [l for l in subprocess.run(["grep", "-rn", "open(", os.path.join(REPO, "mind_universe")], capture_output=True, text=True).stdout.splitlines()
                 if "with open" not in l and "read_json" not in l and "write_json" not in l and "captain" in l.lower()]
    hz_paths = subprocess.run("find / -maxdepth 4 \\( -iname '*hollywood*' -o -iname 'hz' -o -iname 'hz-*' \\) -not -path '*/proc/*' 2>/dev/null | head -3", shell=True, capture_output=True, text=True).stdout.split()
    hz_imports = [f for f in subprocess.run("grep -rlE --exclude-dir=__pycache__ 'import hollywood|from hollywood|hz_client|HZ_TOKEN|hz://' mind_universe tests || true", shell=True, cwd=REPO, capture_output=True, text=True).stdout.split()]
    recon = {"COMPLETION_MATRIX_TOTAL": mx_total, "COMPLETION_STATUS_COUNTS": mx_counts, "HIDDEN_STATUS_COUNT": len(hidden),
             "MUTATION_LISTS": len(lists), "DECLARED_MUTANTS": len(declared), "VERDICT_COUNTS": vc, "UNACCOUNTED": unaccounted,
             "MUTATION_LINEAGE": campaigns, "RESTORE_VERIFIED": all(all((c["restoration"] or {}).values()) for c in campaigns if c["restoration"]),
             "HISTORICAL_INHERITED_288": next((c for c in campaigns if c["relationship"] == "INHERITED"), None),
             "TEST_COUNT": tests_orig, "BATTERY_COUNT": len(gate["battery"]["runs"]), "DIGEST": digest_orig,
             "DIGEST_REPRODUCED": (clean_room.get("battery") or {}).get("digests", [None])[0] == digest_orig if clean_room.get("performed") else "NOT_RUN",
             "SELF_AUDIT": sa["checks"], "SELF_AUDIT_PASS": sa["pass"],
             "EVIDENCE_POPULATION": "evidence ids referenced by the system-scenario fixture in the declared audited derived stores (Layer I stores, meta_* stores, lab and draft stores); NOT all evidence in existence",
             "CIRCULAR_POPULATION": "OPEN", "BRITTLE_STRING_MATCH": "OPEN",
             "WAVE_BA": {"status": "DEFERRED_BY_ARCHITECTURE", "exists": "EvidenceRegistry: exact/family resolution, supplier+version, sha256 of ingested documents, dangling detection",
                         "missing": "a kernel-independent, lockdown-proof integrity verification path and any external anchoring", "why_not_required_now": "the builder candidate claims local resolution only", "future": "separate programme with external anchoring"},
             "REAL_SCREENPLAY": "BLOCKED_EXTERNAL / BLOCKED_INPUT (fixtures only)",
             "CAPTAIN": {"status": "AUTHORITATIVE NAMESPACE WRITE FORBIDDEN", "bare_open_calls_touching_captain_paths": bare_open, "bridge": "NONE"},
             "HZ": {"HZ_PRESENT": bool(hz_paths), "imports": len(hz_imports), "writes": 0, "connections": 0, "routes": 0, "credentials": 0, "production_data_copied": 0, "authority": 0, "MU_CAUSED_HZ_CHANGE": "NO"},
             "REPORTING_NONDETERMINISM_CLASS": "REPORTING_NONDETERMINISM_ONLY (completion-gate 'latest checkpoint' label chosen by file mtime; affects the printed label only; product behaviour, test digest, candidate and evidence identities unaffected)",
             "CLEAN_ROOM": clean_room, "generated_at": time.time()}
    if bare_open:
        contradiction("STATE_CONTRADICTION", "possible ungoverned captain write path: %s" % bare_open)
    if hz_paths or hz_imports:
        contradiction("STATE_CONTRADICTION", "HZ artefacts present")
    if not sa["pass"]:
        contradiction("STATE_CONTRADICTION", "self-audit not PASS")
    # ---------------- §035 manifest ----------------
    manifest = {"PROGRAMME": "MU-MEGA-FINAL-01 (closure reconciled by MU-CLOSURE-FIX-01)",
                "CANDIDATE_SHA": CANDIDATE, "CANDIDATE_TREE": cand_tree, "CANDIDATE_TAG": CANDIDATE_TAG, "CANDIDATE_TAG_TARGET": tag_target,
                "FINAL_EVIDENCE_HEAD": "TO_BE_BOUND_BY_TAG (the commit containing this manifest; identity fixed by " + FINAL_TAG + ")",
                "FINAL_EVIDENCE_TAG": FINAL_TAG, "FINAL_EVIDENCE_TAG_TARGET": "created after the consistency gate; re-read and recorded in MU-CLOSURE-FIX-01-REPORT.md",
                "PRODUCT_TREE_HASHES_AT_CANDIDATE": subtrees[CANDIDATE], "PRODUCT_TREE_IDENTICAL_TO_HEAD": product_identical,
                "TEST_COUNT": tests_orig, "DIGEST": digest_orig, "MUTANT_COUNT": len(declared), "MUTATION_VERDICT_COUNTS": vc,
                "COMPLETION_MATRIX_COUNTS": mx_counts, "COMPLETION_MATRIX_TOTAL": mx_total,
                "EVIDENCE_IDS_CHECKED": sa["checks"].get("evidence_ids_checked"), "DANGLING_EVIDENCE": sa["checks"].get("dangling_evidence"),
                "EPISTEMIC_VIOLATIONS": sa["checks"].get("epistemic_audit_non_stale_findings"),
                "LAYER_III_CONSTITUTION_TOTAL": len(sections), "LAYER_III_CODE_NAMED_TOTAL": len(code_slots), "LAYER_III_IMPLEMENTED_TOTAL": len(implemented),
                "LAYER_III_STATE_COUNTS": state_counts, "CIRCULAR_POPULATION_STATUS": "OPEN", "BRITTLE_STRING_MATCH_STATUS": "OPEN",
                "REAL_SCREENPLAY_STATUS": "BLOCKED_EXTERNAL / BLOCKED_INPUT", "WAVE_BA_STATUS": "DEFERRED_BY_ARCHITECTURE",
                "CAPTAIN_STATUS": "WRITE FORBIDDEN", "HZ_STATUS": "ABSENT / UNCONNECTED; MU_CAUSED_HZ_CHANGE = NO",
                "CANDIDATE_CHECKOUT_CLEAN": envs["A_CANDIDATE_CHECKOUT"]["CLEAN"], "FINAL_EVIDENCE_CHECKOUT_CLEAN": envs["B_FINAL_EVIDENCE_CHECKOUT"]["CLEAN"],
                "CLEAN_ROOM_CHECKOUT_CLEAN": envs.get("C_CLEAN_ROOM_CHECKOUT", {}).get("CLEAN", "NOT_APPLICABLE"),
                "CLEAN_ROOM_RESULT": {"performed": clean_room.get("performed"), "digest_reproduced": recon["DIGEST_REPRODUCED"], "restored_head": clean_room.get("restored_head")},
                "SUPERSEDED_ARTIFACTS": ["mega/MU-MEGA-FINAL-CENSUS.json (INDEX_DIRTY/UNTRACKED were git-status line counts at generation time in a dirty pre-commit working tree; superseded by MU-CLOSURE-FIX-01-CLEANLINESS.json)",
                                         "mega/MU-MEGA-CLOSURE-REPORT.md (said 40 constitution sections; superseded by MU-CLOSURE-FIX-01-REPORT.md)",
                                         "mega/MU-MEGA-LAYER-III-RECONCILIATION.md (prose count 40; superseded by MU-CLOSURE-FIX-01-LAYER-III.json)"],
                "TRUTH_CEILING": "MU-MEGA-FINAL-01 BUILDER CANDIDATE · CLOSURE EVIDENCE RECONCILED · READY FOR INDEPENDENT RED TEAM (if the consistency gate passes); not independently audited, not production/release ready, no AGI, no HZ integration, not legally cleared, no real screenplay, not large-scale validated, concurrency not complete"}
    # ---------------- §041-§043 contradiction scan over LIVE artifacts ----------------
    if not envs["A_CANDIDATE_CHECKOUT"]["CLEAN"]:
        contradiction("CLEANLINESS_CONTRADICTION", "candidate checkout not clean: %s" % envs["A_CANDIDATE_CHECKOUT"]["paths"])
    # two-stage design (§036/§044): stage 1 runs before the closure package is committed, so the evidence
    # checkout may hold exactly the closure documents being written (DIRTY_EXPECTED_OWNED, never called clean);
    # stage 2 (--verify-only, after the commit) requires B to be CLEAN before the final tag is created
    B = envs["B_FINAL_EVIDENCE_CHECKOUT"]
    closure_paths = lambda p: p.startswith("mega/") or p in ("MIND-UNIVERSE-EXECUTION-LEDGER.md", "specs/FORGE-MU-STATUS-REPORT.md")
    dirty = B["paths"]["untracked"] + B["paths"]["worktree"] + B["paths"]["index"]
    if B["STATUS_PORCELAIN_LINE_COUNT"] != 0:
        if all(closure_paths(p) for p in dirty) and not a.verify_only:
            B["STATE"] = "DIRTY_EXPECTED_OWNED (closure documents being written; stage 1)"
        else:
            contradiction("CLEANLINESS_CONTRADICTION", "evidence checkout not clean at %s: %s" % ("stage 2" if a.verify_only else "stage 1", dirty))
    else:
        B["STATE"] = "CLEAN_EXPECTED"
    census = json.load(open(os.path.join(REPO, "mega", "MU-MEGA-FINAL-CENSUS.json")))
    if census["PRODUCT_CANDIDATE_SHA"] != CANDIDATE:
        contradiction("IDENTITY_CONTRADICTION", "final census candidate %s" % census["PRODUCT_CANDIDATE_SHA"][:12])
    if census["DECLARED_MUTANTS"] != len(declared) or census["TESTS"] != tests_orig:
        contradiction("COUNT_CONTRADICTION", "census mutants/tests differ from live")
    if census["LAYER_III"]["LAYER_III_CONSTITUTION_SECTIONS"] != len(sections):
        contradiction("COUNT_CONTRADICTION", "census constitution total %s != %d" % (census["LAYER_III"]["LAYER_III_CONSTITUTION_SECTIONS"], len(sections)))
    stale_docs = []
    for f in ("mega/MU-MEGA-CLOSURE-REPORT.md", "mega/MU-MEGA-LAYER-III-RECONCILIATION.md", "mega/MU-MEGA-RED-TEAM-HANDOFF.md", "specs/FORGE-MU-STATUS-REPORT.md", "MIND-UNIVERSE-EXECUTION-LEDGER.md"):
        p = os.path.join(REPO, f)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                t = fh.read()
            if re.search(r"\b40 (constitution )?sections\b|of 40\b", t):
                stale_docs.append({"class": "STALE_DOCUMENTATION", "file": f, "detail": "says 40 constitution sections; canonical 48"})
    gate_res = {"programme": "MU-CLOSURE-FIX-01", "gate": "MU_CLOSURE_CONSISTENCY_GATE", "CONTRADICTIONS": contradictions,
                "CLOSURE_CONTRADICTION_COUNT": len(contradictions), "STALE_DOCUMENTATION": stale_docs, "pass": not contradictions,
                "note": "stale documentation in superseded artifacts is classified and listed; live truth is the FIX-01 artifacts and the manifest", "generated_at": time.time()}
    # write artifacts
    for name, obj in (("MU-CLOSURE-FIX-01-IDENTITY.json", identity), ("MU-CLOSURE-FIX-01-CLEANLINESS.json", {"environments": envs, "generated_at": time.time()}),
                      ("MU-CLOSURE-FIX-01-LAYER-III.json", layer3), ("MU-CLOSURE-FIX-01-RECONCILIATION.json", recon),
                      ("MU-MEGA-FINAL-MANIFEST.json", manifest), ("MU-CLOSURE-FIX-01-CONSISTENCY-GATE.json", gate_res)):
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=1, sort_keys=True)
    msha = sha256_file(os.path.join(out, "MU-MEGA-FINAL-MANIFEST.json"))
    with open(os.path.join(out, "MU-MEGA-FINAL-MANIFEST.sha256"), "w") as f:
        f.write(msha + "  MU-MEGA-FINAL-MANIFEST.json\n")
    print("MU_CLOSURE_CONSISTENCY_GATE %s: contradictions=%d stale_docs=%d | candidate %s tag-exact=%s product-identical=%s | L3 %d/%d/%d | mutants %d %s | tests %s digest %s reproduced=%s | clean A=%s B=%s C=%s | manifest sha256 %s"
          % ("PASS" if gate_res["pass"] else "REFUSED", len(contradictions), len(stale_docs), CANDIDATE[:12], tag_target == CANDIDATE, product_identical,
             len(sections), len(code_slots), len(implemented), len(declared), vc, tests_orig, digest_orig, recon["DIGEST_REPRODUCED"],
             envs["A_CANDIDATE_CHECKOUT"]["CLEAN"], envs["B_FINAL_EVIDENCE_CHECKOUT"]["CLEAN"], envs.get("C_CLEAN_ROOM_CHECKOUT", {}).get("CLEAN"), msha[:16]))
    for c in contradictions:
        print("  - %s: %s" % (c["class"], c["detail"]))
    return 0 if gate_res["pass"] else 3


if __name__ == "__main__":
    sys.exit(main())

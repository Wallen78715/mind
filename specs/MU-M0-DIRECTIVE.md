# MU-M0 — PROVENANCE / OWNERSHIP FIREWALL (HARD EVIDENCE FOUNDATION)

Programme: FORGE-MU · Branch: forge/mind-universe-01 · Base: captain-mind @ 3018537
Authoring: CLAUDE-AUTHORED under FOUNDER_DELEGATED_DIRECTIVE_COMPLETION, derived from the
Founder's M0 outcome list (message of 2026-09-13) and constitution §11, §15 M0. Nothing in
this file is claimed as founder-transmitted text.

## Laws enforced in code
- WRONG TARGET ≠ EVIDENCE — a battery must prove root/branch/HEAD; wrong-tree green is refused.
- CRASH ≠ KILL · UNREACHABLE ≠ KILL · SYNTAX FAILURE ≠ BEHAVIOURAL PROOF.
- SILENCE IS NOT SAFETY — every forbidden state has a direct test and a positive control.
- REFUSAL IS NEVER SILENT — every refusal is an audit event in MU's own hash-chained ledger.
- DERIVED ≠ CANON — MU owns no canonical data in M0 and cannot write captain namespace.
- ADAPTER EXISTENCE ≠ CONNECTION — HZ adapter answers NOT CONNECTED / UNKNOWN only.

## Package: `mind_universe/` (separate trust domain from `captain_mind/`)
| Module | Founder outcome(s) | What it proves |
|---|---|---|
| target_identity.py | 1, 2, 3 | root/branch/HEAD/tree/dirty record; expected candidate via MU_EXPECTED_HEAD/ROOT; mismatch → refused; claim-without-git → UNVERIFIABLE → refused; stray copy without marker → refused; git toplevel ≠ root → refused |
| runtime_root.py | 8, 9, 15, 16 | isolated roots (refuses source tree, bare /tmp, ~, /); O_EXCL writer lock; live second writer refused; dead holder reclaimed with audit; corrupt lock fails closed; contested 6-process race → exactly one winner |
| ownership.py | 10, 11, 13, 14 | explicit namespaces captain/ · universe/<uid>/ · mind/<uid>/; GovernedStore bound to owner+universe; traversal, absolute, symlink and cross-universe escapes refused; fingerprint (sha256 per file, ABSENT recorded) with positive controls; census reports orphans, never adopts |
| adapters_readonly.py | 12, 13 | Authority/Capability/HZ read adapters hold no model reference, return deep copies, zero write surface (introspected), stamp universe_id, HZ never fabricates |
| process_forensics.py | 9 | /proc scan for cwd and fd holders, excluding self and parent; positive controls with child processes |
| scripts/mu_mutation.py | 4, 5, 6, 17 | seven-verdict taxonomy; per-mutant meta-evidence (anchor_found, bytes_changed, syntax_valid, target_reachable, battery_executed, verdict, reason, failing tests); MU_EXPECTED_* scrubbed for copies; worktree/index/HEAD/tags restoration recorded; `--self-test` proves the harness emits every verdict for the right reason |
| scripts/mu_gate.py | 1, 3, 17, 18, 19, 20 | wrong-tree negative controls (wrong HEAD, wrong root, claim-without-git, missing marker, right-root-wrong-HEAD) must all REFUSE and the correct candidate must be ACCEPTED; battery ×3 with sorted-result digest; tags/source/forge/writer checks; JSON evidence |
| scripts/battery.sh | 1, 2 | identity preamble: the shell states HEAD/root, python must resolve the same tree or the battery exits 2 |

## Mutation verdict rules (classify order)
INFRA_ERROR → NOT_APPLIED (anchor missing / zero bytes changed) → MALFORMED_MUTANT (does not
compile) → TIMEOUT → MALFORMED_MUTANT (0 tests ran, or error storm ≥ 90% with zero failures,
or target crashed at import) → NOT_APPLIED (target never imported) → SURVIVED (green) →
KILLED (failures or errors) → HARNESS_ERROR (non-green but nothing parsed).

## Routes
None exist. `mind_universe.ROUTES == ()`. No route-guard credit is claimed (§11.6).

## Defects found in M0 by M0's own machinery
- MU-D1 — identity tests were not mutant-copy-safe: any copy without `.git` failed them, so a
  no-op mutant reported KILLED. Caught by the harness self-test (SURVIVED control). Fixed with
  git-independent logic tests (fake runner) + real-git tests that skip only where the tree
  under test has no git.
- MU-D2 — an import-time crash of the target module was classified NOT_APPLIED (never
  imported) instead of MALFORMED_MUTANT. Caught by the self-test crash control. Fixed by
  detecting a traceback through the mutated file.
- MU-D3 (process, not code) — a `pkill -f` pattern matched the probing shell itself and
  killed the campaign launcher. Self-match-safe forensics in `process_forensics.py` exclude
  self/parent by PID, never by pattern.

## Truth ceiling after M0
See `mind_universe.TRUTH`. HZ NOT CONNECTED. Universe canon NOT BUILT. Epistemic labels NOT
BUILT (M1/U1). No release, readiness or independent-audit claim.

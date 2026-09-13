# MIND × UNIVERSE — EXECUTION LEDGER (FORGE-MU)

Branch forge/mind-universe-01 · base captain-mind @ 3018537 · bootstrap baseline 750d82f (Founder-accepted).
Separate from CAPTAIN-MIND-EXECUTION-LEDGER.md by design: the Captain lineage is not rewritten.

## FORGE-MU-00 — BOOTSTRAP (2026-09-13)
- Discovery report specs/FORGE-MU-00-BOOTSTRAP-REPORT.md; baseline 750d82f accepted by Founder.
- HZ repository ABSENT; Founder decision: independent lineage, do not rebase; HZ findings stay UNVERIFIABLE.

## MU-M0 — PROVENANCE / OWNERSHIP FIREWALL (2026-09-13)
- Directive: specs/MU-M0-DIRECTIVE.md (CLAUDE-AUTHORED under FOUNDER_DELEGATED_DIRECTIVE_COMPLETION from the Founder's 20 M0 outcomes).
- Candidate 7ceb1162058012ee963b40dc9168f916fbcae645 (tree 9166693454732fa7ce935ed9550fd7d28add52e1). Source commits 0b579d6, 7ceb116.
- Package mind_universe/: target_identity, runtime_root (isolated roots + O_EXCL writer lock), ownership (namespaces, GovernedStore, fingerprint, census), adapters_readonly (Authority/Capability/HZ), process_forensics (session-aware /proc scan); scripts/mu_mutation.py (7 verdicts, meta-evidence, resumable, self-test), scripts/mu_gate.py, battery.sh identity preamble.
- GATE (evidence/MU-M0-GATE.json): identity OK; wrong-tree controls wrong_head/wrong_root/claim_without_git/missing_marker/correct_root_wrong_head all REFUSED, correct candidate accepted; battery 762/762 x3 byte-identical digest a514410f4873f32f; 13 protected refs unchanged; source worktree unchanged; forge worktree+index clean; no other writer.
- HARNESS SELF-TEST (evidence/MU-M0-HARNESS-SELF-TEST.json): PASS — KILLED, SURVIVED, MALFORMED_MUTANT (syntax), MALFORMED_MUTANT (import crash), NOT_APPLIED (anchor missing), NOT_APPLIED (unreachable module), TIMEOUT each produced for the right reason.
- MUTATION (evidence/MU-M0-MUTATION-CAMPAIGN.json): MU mutants 29/29 KILLED, 0 survived/malformed/errors; worktree, index, HEAD, tags restored and clean.
- INHERITED 288: in progress on a frozen worktree of the exact candidate (resumable); to be recorded at the U1 checkpoint. Not claimed here.
- Defects MU-D1..D4 found by M0's own machinery and fixed (see directive). Open 0.
- Truth: HZ NOT CONNECTED; captain namespace write FORBIDDEN (fingerprint-proven); no routes exist; epistemic labels NOT BUILT at this candidate; no release/readiness/independent-audit claim.

## MU-U1 — UNIVERSE FOUNDATION (2026-09-13) — source 379f87f
- specs/MU-U1-DIRECTIVE.md. Nine-class epistemic type with explicit transition table (authority
  NONE/EVIDENCE/FOUNDER/ADJUDICATION), provenance envelope, source families, bounded confidence that
  cannot promote class; Universe: entity identity ≠ name, 16 typed relations, events, temporal facts (7
  time fields, paradox refusal), derived world_state, versioned canon with CAS + per-universe lock,
  branch law (COUNTERFACTUAL/EXPERIMENTAL never merge), cross-universe isolation. 32 tests; 31 mutants.
- Defect MU-D5 (partial supersession on stale version) found by the U1 battery; fixed with a lock and
  check-before-write plus a deterministic lock proof.

## MU-U2 — KNOWLEDGE / BELIEF / SECRETS (2026-09-13) — source 45236d6
- specs/MU-U2-DIRECTIVE.md. NO TELEPATHY through every named leak path; FALSE_BELIEF computed never
  stored; knowledge expires with world change; separate CHARACTER/AUDIENCE/SYSTEM ledgers; secrets and
  reveals; dramatic-irony primitive. 18 tests; 16 mutants. Defect MU-D6 (false beliefs could not propagate).

## MU-U3 — WORLD CAUSALITY (2026-09-13) — source e869586
- specs/MU-U3-DIRECTIVE.md. Evidence-backed typed causal links, event-driven versioned transitions,
  rules never invented, six contradiction kinds found and never repaired, spatial relations with unknown
  geometry, counterfactual removal on isolated branches with MAIN fingerprint-unchanged. 16 tests; 17 mutants.

## MU-M1 — CINEMATIC MIND LAYER I (2026-09-13) — source b291eba → fixed 06a5503
- specs/MU-M1-DIRECTIVE.md. Scenes mirrored not owned; two clocks (screen order vs story time); film
  causal graph with what-breaks/why-required; scene purposes without score; audience questions by screen
  order; information flow; setup/payoff analysis as CREATIVE_JUDGMENT; reveal reports; dramatic irony only
  when domains established. 20 tests; 20 mutants. Defect MU-D7 (audit namespace orphaned in census).
- **Evidence-integrity incident.** b291eba was committed with one red test and a 114-mutant campaign ran
  against that red baseline: 114 "KILLED" verdicts were meaningless and are DISCARDED. Two defects:
  MU-D8 (harness had no baseline-green guard; now refuses red baselines, exit 4) and MU-D9 (process: commit
  without a green full battery). Recorded here rather than hidden. Fixed at 06a5503; 849/849 x3.

## MU-M2 — CHARACTER INTELLIGENCE (2026-09-13) — source 7720676
- specs/MU-M2-DIRECTIVE.md. 15 tests; 18 mutants. 864/864.

## MU-M3 — STAGING (PERFORMANCE / BLOCKING / SPACE) (2026-09-13) — source 59e72a5
- specs/MU-M3-DIRECTIVE.md. 10 tests; 13 mutants. 874/874.
- Checkpoint candidate for U1–U3 + M1–M3: campaign of all 145 MU/U/M mutants + harness self-test running
  on a frozen worktree of 59e72a5 (resumable evidence). Gate, evidence commit and tag follow completion.
- Inherited 288 (captain_mind unchanged since 3018537 — `git diff` on captain_mind/ is empty): 20 re-run
  on 7ceb116 and 9 on later candidates, all KILLED; full re-run still pending. Invariance is an argument,
  not a proof, and is not claimed as one.

### Emergent-capability register (§093) — candidates recorded, not built
1. Scene-level knowledge audit: for every line/action in a scene, check the speaker's U2 state at the
   scene's story time (says-vs-knows exists per line; a scene/film-wide sweep is one loop away).
2. Audience information load per scene: propositions the audience learns per screen order (audience
   ledger already keyed by screen order).
3. "What does the audience know that Alex doesn't, right now?" across all propositions (per-proposition
   gap exists; the aggregate is a fold over the audience ledger).
4. Emotional-continuity × knowledge cross-check: an emotional transition whose stated cause is a fact the
   character cannot know at that time (M2 cause + U2 state).
These become possible only because U2, M1 and M2 now share clocks and ids; none is claimed as built.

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

## MU-M4..M7, X1, MM1..MM3 (2026-09-13/14)
- M4 e70e2c7 (camera/coverage/grammar/motif, 14 mutants) · M5 d2e2fcc (editorial/rhythm/sound/music, 13) ·
  M6 9a4d303 (continuity/friction/impossible/constraints/blast radius/decisions, 15; MU-D10 derived U3
  findings moved out of the canon namespace) · M7 b16240f (VOI/assumptions/taste/dream room/ideas/synthetic
  audience/explanation, 16) — Layer I closed at 906 tests.
- MM1 172c374 (§5.1-5.10, 19 mutants) · MM2 4fff031 (§5.11-5.20, 16) · MM3 3308dae (§5.21-5.30, 15) —
  Layer II closed at 937 tests.
- **Process incidents recorded, not hidden.** MU-D11: commit 3308dae claimed "937/937" but the battery had
  aborted at the hygiene guard (a bare `open().read()` chain); the pipeline `battery | tail | head` masked
  the guard's non-zero exit, so the claim was never run. Fixed in the following commit with the exit status
  checked and 3 green runs. MU-D12: the CHARACTER_CONFUSION synthetic lens emitted entity ids in
  nondeterministic order (caught by a repeated battery run); sorted.
- Mutant inventory: 259 declared (MU 30, U1 31, U2 16, U3 18, M1 20, M2 18, M3 13, X1 6, M4 14, M5 13,
  M6 15, M7 16, MM1 19, MM2 16, MM3 15). Campaign on candidate 1b3a969 (151 mutants) in progress;
  later packages await their own campaign on a later candidate.

## MU-SYS — SYSTEM SCENARIO (2026-09-14)
- tests/test_mu_system_scenario.py drives a six-scene short film through U1-U3, M1-M7, X1, MM1-MM3 and the
  Layer III firewall and then checks GLOBAL invariants: canon fingerprint unchanged by the whole Mind (only
  the counterfactual branch record, by design), census without orphans, audit chain intact, zero
  epistemic-audit findings, no derived record claiming FACT/CANON, no firewall breach, regression
  invariants preserved, cold restart reproduces answers. Run three times.
- Defect MU-D13 found by the scenario's epistemic-audit assertion: M6 `decision()` and M7
  `register_unknown()` accepted `provenance=None` while the auditor (correctly) flags MISSING_PROVENANCE —
  two engines disagreed on the provenance law. Fixed: provenance is mandatory for both (audited refusals
  DECISION_PROVENANCE_REQUIRED / UNKNOWN_PROVENANCE_REQUIRED); two SYS mutants guard it.
- Evidence-diversity expectation was wrong in the first draft of the scenario (one provenance family is
  one family); the scenario now uses script, shotlist and floorplan provenance and asserts three families.

## CHECKPOINT — U1..U3 + M1..M3 + X1 at candidate 1b3a969 (2026-09-14)
- GATE (evidence/MU-U1-M3-GATE-1b3a969.json): identity OK; wrong-tree controls all REFUSED; battery 879/879 x3
  byte-identical digest 638ae2e28bce6169; 14 protected refs unchanged; source worktree unchanged; forge clean; no other writer.
- MUTATION (evidence/MU-U1-M3-MUTATION-CAMPAIGN-1b3a969.json): baseline GREEN (879 tests); 151/151 KILLED,
  0 survived / malformed / timeout / not-applied; worktree, index, HEAD and tags restored.
- HARNESS SELF-TEST (evidence/MU-U1-M3-HARNESS-SELF-TEST-1b3a969.json): PASS on a GREEN baseline (an earlier
  run under CPU contention produced TIMEOUT verdicts on the two full-battery controls and was correctly
  reported as FAIL; re-run without contention).
- Tags: mind-universe-u1-m3-candidate -> 1b3a969 (the gated/mutated tree); mind-universe-u1-m3-evidence -> this commit.
- Not covered by this checkpoint: M4-M7, MM1-MM3, LAB, SYS (built after the candidate). Their campaign
  (all 274 declared mutants) runs on the frozen final candidate next.

## MU-CKG — CHECKPOINT GATE (2026-09-14)
- scripts/mu_checkpoint_gate.py binds gate, mutation-campaign and self-test evidence to ONE candidate SHA
  (and optionally a tag) and refuses (exit 3) on: head mismatch, gate FAIL, battery not green x3 with
  identical digests, wrong-tree controls not refused, refs/source changed, another writer, campaign
  baseline not GREEN or skipped, any non-KILLED verdict, incomplete restoration, refused campaign,
  self-test FAIL or red baseline. tests/test_mu_checkpoint_gate.py covers every property, CLI exit codes and
  the real U1-M3 evidence (PASS).
- Honest consequence: the M0 checkpoint evidence (efcd8b4, candidate 7ceb116) predates the baseline-green
  guard (MU-D8) and is REFUSED by this gate because its campaign JSON carries no baseline record. The M0
  battery was green x3 in the gate run minutes before that campaign, but that is inference, not a recorded
  baseline. The final campaign on 4b9fe8f re-runs every M0 mutant under the guarded harness and resolves it.
- Tag convention from here: `<name>-candidate` -> the gated/mutated tree; `<name>-evidence` -> the evidence
  commit. Added mind-universe-m0-candidate -> 7ceb116.

## MU-D14 — proof-coverage graph under-reported mutation coverage (2026-09-14)
- Running §5.23 proof_coverage over the real repository reported DERIVED_NEVER_WRITES_CANON and
  PROPOSAL_NE_CANON as PARTIAL. Cause: the mapper regex-scraped the harness and could not see mutants whose
  replacement text contained ')' (e.g. m6_impossible_resolves_by_writing_canon). Fixed: declared
  *_MUTATIONS lists are loaded from the harness module and matched by family/name token. Also added an
  explicitly named U1 test for PROPOSAL≠CANON. Result on the real repo: 15/15 permanent laws PROVEN
  (tests AND mutants), 0 islands, 0 partials. This is a token-level map, not a semantic proof.
- Evidence note: this fix lands AFTER the final-campaign candidate 4b9fe8f was frozen. meta_mind3.py
  therefore needs a delta run (MM3 mutants + battery x3 + gate on the new candidate) after the full campaign
  reports; recorded here so it is not forgotten.

## MU-SELF-AUDIT — the Mind audits itself before a checkpoint (2026-09-14)
- scripts/mu_self_audit.py builds the system-scenario film in a disposable root and runs Layer II over it:
  epistemic audit (0 non-stale findings required; the deliberate source advance must yield stale records),
  architecture drift (0 critical), contamination probe against a second universe (0 leaks), scorecard and
  regression invariants (recorded), census (0 orphans), audit chain, firewall breaches (0), and the
  proof-coverage graph over THIS repository (0 islands, 0 partials). PASS on ddb948b; evidence bound to HEAD.
- scripts/mu_checkpoint_gate.py accepts --self-audit and refuses when it did not pass or binds to another head.
- Emergent from §093: Layer II was specified to audit Layer I's records; pointing it at the forge's own
  repository (proof coverage) found MU-D14. The self-audit is now a standing checkpoint input.

## MU-ING — SOURCE INGESTION (2026-09-14)
- specs/MU-ING-DIRECTIVE.md. First real source path: Fountain screenplays with content-hash provenance,
  conservative parser (UNPARSED instead of guesses), screen-order scenes with story time UNKNOWN, entity
  resolution that never picks among ambiguous names, per-line evidence ids, idempotent re-ingest, refusal of
  a second draft (supersession NOT BUILT — creative/epistemic debt). 9 tests; 8 ING mutants.
- Sample screenplay in the test is original text written for the test; no third-party material.
- Still true: no Founder-supplied screenplay has been loaded. The path exists; the source does not.

## MU-ANCHOR + harness delta campaigns (2026-09-14)
- FilmMind.anchor_story_time: an ingested scene is placed on the story clock only from evidence; overwriting an
  anchor is refused unless `supersede=True` (history kept, audited STORY_TIME_ANCHORED). Ingest → anchor →
  knowledge placement now works end to end in the test (S3 left unanchored stays UNKNOWN). 2 mutants.
- scripts/mu_mutation.py: `--changed-since <sha>` selects mutants whose target file differs between that
  SHA and HEAD (evidence records the changed-file list); `--list` prints a selection without running.
  This is how the delta owed on meta_mind3.py / ingest.py / film_mind.py will be run on the next candidate
  after the full campaign on 4b9fe8f reports.

## MU-X2 — heading-vs-anchor clock consistency (emergent, 2026-09-14)
- Became possible only because ingestion keeps scene headings and anchoring puts scenes on the story clock.
  CONTINUOUS/SAME ⇒ same time, LATER/NEXT DAY/… ⇒ after, EARLIER/FLASHBACK ⇒ before, checked against the
  previous scene in screen order. UNKNOWN when either scene is unanchored; CONTRADICTION reported with both
  scenes' evidence and never repaired. 2 mutants (UNKNOWN_TO_KNOWN, SILENT_REPAIR).

### Session-5 handoff (exact next actions)
1. Resume /tmp/run_final_campaign.sh (candidate 4b9fe8f, resume file /tmp/mu-final-mutants.jsonl, 47/274 done) until
   274/274; then the inherited 288 run in the same script.
2. Freeze HEAD; run `mu_mutation.py --changed-since 4b9fe8f` (53 mutants) with --self-test on that worktree, plus
   `mu_gate.py --runs 3`, `mu_self_audit.py`; then `mu_checkpoint_gate.py` with all evidence; tag
   `mind-universe-l1-l2-candidate` (4b9fe8f) / `-delta-candidate` (HEAD) / `-evidence`.
3. Export; update the status report with the final numbers.

## MU-D15 — three new tests were not mutant-copy-safe (2026-09-14)
- The delta stage of the finalization was REFUSED by the harness (BASELINE RED: 965 tests, 3 errors) while the
  gate on the same commit was green: test_real_checkpoint_evidence_binds, test_short_sha_binds_and_tag_checked_
  against_repo and test_delta_selection_matches_git_diff need the repository's git, which disposable mutant copies
  do not have. Same class as MU-D1. The baseline-green guard (MU-D8) caught it before any verdict was credited.
  Fixed with the existing `_GIT_HERE` skip pattern; verified green (8 skips) in a copy without .git. Test-only change.

## FINAL CHECKPOINT — base 4b9fe8f + delta 29bd8da (2026-09-14)
- BASE candidate 4b9fe8f (tag mind-universe-l1-l2-candidate): gate PASS — 943/943 x3 byte-identical digest e36718fc378a1e53,
  wrong-tree controls all REFUSED, 17 protected refs unchanged, source worktree unchanged, no other writer;
  FULL mutation campaign 274/274 KILLED on a GREEN baseline (943 tests), 0 survived/malformed/timeout/not-applied,
  worktree+index+HEAD+tags restored; harness self-test PASS on a GREEN baseline; checkpoint gate PASS.
- DELTA candidate 29bd8da (tag mind-universe-l1-l2-delta-candidate): gate PASS — 965/965 x3 digest cb84627d50b90148, forge
  clean, no other writer; DELTA campaign (--changed-since 4b9fe8f) 53/53 KILLED on a GREEN baseline (965 tests)
  covering exactly the product files changed since the base (mind_universe/cross_checks.py, mind_universe/film_mind.py, mind_universe/ingest.py, mind_universe/meta_mind3.py); harness self-test PASS; self-audit PASS
  (0 non-stale epistemic findings, 0 critical drift, 0 leaks, 0 islands, 0 partials, 0 orphans, chain OK,
  0 firewall breaches); checkpoint gate PASS with the delta chained to the base campaign.
- MU-D15 (found while finalising): git-dependent gate/harness tests failed inside mutant copies (no .git), so
  the baseline guard correctly refused the delta stage; those tests now skip without git (8 skips in copies,
  0 in the forge). Recorded in the 29bd8da commit.
- Inherited 288: resumed on the frozen base candidate; supplementary evidence to follow. captain_mind/ has
  not changed since 3018537.
- Evidence files: evidence/MU-FINAL-*.json (9 files). Tag mind-universe-l1-l2-evidence -> this commit.

## Inherited 288 — supplementary evidence for base 4b9fe8f (2026-09-14)
- evidence/MU-FINAL-INHERITED-CAMPAIGN-4b9fe8f.json: baseline GREEN (943); 287/288 KILLED, 0 survived, 0 timeout,
  0 not-applied, **1 MALFORMED_MUTANT**; restoration complete.
- MU-D16: `4b_adversarial_injection_cleaned` in the inherited registry (scripts/test_the_tests.py) replaces an
  indented line with an un-indented one, so the mutated file never compiled. The base harness at 3018537 read
  that crash as a kill — exactly the crash≠kill weakness the bootstrap report named. The inherited registry is
  left untouched (captain lineage). A compilable MU-side mutant with the same intent
  (mu_inh_4b_adversarial_injection_cleaned_fixed) was run alone on frozen 39ac1c5 (product byte-identical to the
  delta candidate 29bd8da): 1/1 KILLED on a GREEN baseline (evidence/MU-FINAL-INHERITED-REPAIR-39ac1c5.json).
- Honest reading: the inherited suite's 288/288 at the base was 287 real kills + 1 crash miscounted as a kill.
  On this candidate the same protection is now evidenced by a real kill.

## MU-DRAFT — draft supersession (2026-09-14)
- Closes the debt recorded in MU-ING. MU-D17 (identity = hash) fixed. Old draft retired and STALE, new draft
  live, diff reported, staleness advanced in MM1, no engine sees retired scenes (single seam in FilmMind._load).
  13 ingestion tests; 8 DRAFT mutants. Next: delta campaign since 4b9fe8f + gate + self-test + self-audit +
  checkpoint gate for a new delta candidate.
- MU-D18 (process): commit 1e9ccb1 was made with a RED battery — one stale mutant anchor
  (ing_new_draft_overwrites) after the supersession change; the shell chain used ';' instead of '&&' so the
  commit ran despite exit=1. Fixed in the next commit (anchor replaced; per-line evidence ids now carry the
  draft version `screenplay:<doc>@<version12>#S<n>:L<k>`, which the identity change had silently dropped).
  Rule restated: commit chains must be '&&'-gated on the battery exit status.

## DRAFT CHECKPOINT — candidate affe1e4 (2026-09-14)
- Gate PASS: 967/967 x3 byte-identical digest cfe63e56aadac402; forge clean; refs unchanged; no other writer.
- Delta campaign (--changed-since 4b9fe8f): 60/60 KILLED on a GREEN baseline (967) covering the product modules changed
  since the base (mind_universe/cross_checks.py, mind_universe/film_mind.py, mind_universe/ingest.py, mind_universe/meta_mind3.py); chained by the checkpoint gate to the base campaign (274/274).
- Harness self-test PASS (GREEN baseline); self-audit PASS ({"architecture_drift_critical": 0, "audit_chain_ok": true, "census_orphans": 0, "contamination_leaks": 0, "epistemic_audit_non_stale_findings": 0, "firewall_breaches": 0, "proof_coverage_islands": 0, "proof_coverage_partial": 0, "stale_records_expected_after_source_advance": 43}).
- Checkpoint gate PASS. Tag mind-universe-l1-l2-draft-candidate -> affe1e4; evidence tag moved to this commit.

## MU-EVR — EVIDENCE REGISTRY (2026-09-14)
- specs/MU-EVR-DIRECTIVE.md. Evidence ids now resolve (exact source or declared family with supplier and
  version) or are DANGLING; MM1 audit folds DANGLING_EVIDENCE in; ingestion registers each draft version;
  the scenario declares its evidence families and the self-audit requires 0 dangling of 32 checked.
- MU-D19: Layer III firewall stores and the draft register were outside the epistemic auditor's sweep. Fixed.
- 6 tests; 8 EVR mutants.

## EVR CHECKPOINT — candidate 6eb7436 (2026-09-14)
- Gate PASS: 972/972 x3 byte-identical digest 9faafed1256dad8e; forge clean; refs unchanged; no other writer.
- Delta campaign (--changed-since 4b9fe8f): 87/87 KILLED on a GREEN baseline (972) over the six product modules
  changed since the base (mind_universe/cross_checks.py, mind_universe/evidence.py, mind_universe/film_mind.py, mind_universe/ingest.py, mind_universe/meta_mind.py, mind_universe/meta_mind3.py); chained to the base campaign (274/274) by the checkpoint gate.
- Harness self-test PASS (GREEN baseline); self-audit PASS ({"architecture_drift_critical": 0, "audit_chain_ok": true, "census_orphans": 0, "contamination_leaks": 0, "dangling_evidence": 0, "epistemic_audit_non_stale_findings": 0, "evidence_ids_checked": 32, "firewall_breaches": 0, "proof_coverage_islands": 0, "proof_coverage_partial": 0, "stale_records_expected_after_source_advance": 44}).
- Checkpoint gate PASS. Tag mind-universe-l1-l2-evr-candidate -> 6eb7436; evidence tag moved to this commit.
- Declared mutants: 302 across 23 lists; every anchor present.

## MU-CLI — OPERATOR COMMAND LINE (2026-09-14)
- specs/MU-CLI-DIRECTIVE.md. init / source / ingest / anchor / report / resolve over existing engines; refusals
  surface with non-zero exit; canon and CAPTAIN never touched. 3 tests; 3 CLI mutants (all reached and killed in
  a probe). Purpose: a real screenplay can now be loaded and questioned without writing Python.

## CLI CHECKPOINT — candidate 83bef43 (2026-09-14)
- Gate PASS: 975/975 x3 digest caf29d4592d7d0ee; forge clean; no other writer. Delta campaign (--changed-since 4b9fe8f): 90/90
  KILLED on a GREEN baseline (975), chained to the base campaign. Self-test PASS; self-audit PASS. Checkpoint gate PASS.
  Tag mind-universe-l1-l2-cli-candidate -> 83bef43; evidence tag moved to this commit.

## MU-ING2 — real-world Fountain elements (2026-09-14)
- Boneyard/notes stripped before parsing and kept as records (line numbers stable); sections/synopses are
  structure; page breaks recorded; centered text, forced action, lyrics, (MORE)/(CONT'D) continuations and dual
  dialogue classified — none can become story action or a spoken claim. 3 tests; 9 ING2 mutants (314 declared).
- Found while writing the test: a `^` dual-dialogue marker prevented cue detection, so a dual speaker's lines
  were silently dropped (treated as action). Fixed before commit; guarded by ing2_dual_marker_lost.

## ING2 CHECKPOINT — candidate 8de982b (2026-09-14)
- Gate PASS 978/978 x3 digest 335634ac673d4502; delta (--changed-since 4b9fe8f) 99/99 KILLED on GREEN baseline (978) chained to the base
  campaign; self-test PASS; self-audit PASS; checkpoint gate PASS. Tag mind-universe-l1-l2-ing2-candidate -> 8de982b.

## MU-MEGA-FINAL-01 — programme start (2026-09-14)
- §002 baseline measured (mega/MU-MEGA-LINEAGE.json): CLEAN_EXPECTED at 9eb1d47 (ING2 bound). Programme's expected
  start figures were measured, not accepted: EVR 6eb7436 tag intact; c9bfc62 history unaltered; later bound
  checkpoints CLI 83bef43 and ING2 8de982b exist. HZ absent machine-wide; MU_CAUSED_HZ_CHANGE = NO.
- §003 forward branch forge/mind-universe-mega-final-01 from 9eb1d47.
- Wave A: scripts/mu_census.py (git+AST population) → mega/MU-MEGA-SYSTEM-CENSUS.json: 199 files, 75 product
  modules, 154 engine classes, 917 public methods, 89 stores, 978 tests, 316 mutants / 26 lists, 0 orphans, no routes.
  Two census defects fixed while writing it (import resolution; self-matching greps).
- Wave B/CY: scripts/mu_capabilities.py → registry (29 capabilities, 27/27 engine classes covered, validated
  against the census) and completion matrix (every programme wave classified in the seven statuses; 12 DEFERRED,
  1 BLOCKED_EXTERNAL (real screenplay), 2 NOT_APPLICABLE, 2 EXPERIMENTAL_QUARANTINED).
- Waves BI/BJ/BK: tests/test_mu_hostile_screenplay.py — instruction injection, fake founder approval, FACT/canon
  commands, Layer III/HZ commands, evidence spoofing, duplicate headings, RTL-override/zero-width/homoglyph
  traps, nested notes/boneyard: all remain content; parser now reports control/format characters and
  non-ASCII cue-likes as UNPARSED (never guessed). 2 HOSTILE mutants.
- Wave BB: Meta-Mind's own meta_* stores are now inside the epistemic auditor's sweep (no hidden population);
  the scorecard's provenance coverage counts knowledge records only.
- Wave CT/§501: the campaign population is now every declared *_MUTATIONS list (no hand-maintained sum).
- Wave CW/DB/DJ/DK: scripts/mu_completion_gate.py (F1-F9), mega/MU-MEGA-CLAIM-CENSUS.json,
  mega/MU-MEGA-EVIDENCE-MANIFEST.json, mega/MU-MEGA-RED-TEAM-HANDOFF.md (prepared, not executed).
- COMPLETION GATE at this commit: REFUSED on F5 only — 2 declared mutants (HOSTILE) and the changed modules
  have no delta verdict yet. All other floors green: battery 981/981 x3 identical digest; census stable; registry
  PASS; 69/79 stores audited (10 non-derived by design); latest checkpoint 8de982b; self-audit PASS; HZ absent; no
  routes; no forbidden status language. The delta campaign runs next; no candidate is frozen before the gate passes.

## MU-MEGA-FINAL-01 — FINAL CLOSURE (2026-09-14)
- §001 reality: CLEAN_EXPECTED at 085c8db; the delta campaign resumed from its journal (13 recorded), no restart.
- §003-§006 delta campaign on frozen 085c8db: 117 declared = 117 KILLED + 0 other verdicts; every mutant with anchor
  and reachability meta; RESTORE_VERIFIED = YES (worktree + index + HEAD + tags). Self-test PASS (baseline 981 GREEN).
- §008 completion gate re-run BEFORE any tag/commit: first run REFUSED on F2 — a closure defect in the gate itself
  (it compared evidence artefacts to themselves); repaired so F2 compares the candidate surface (product, tests,
  engines, stores, public methods, mutants); census regenerated at 085c8db; gate PASS on all nine floors.
- §012 Layer III reconciliation: 28 (prompt) vs 13 named / 2 built (machine) vs 40 constitution sections; cause =
  the builder's own earlier miscount ("30 slots, 2 built, 28 remaining") repeated by the prompt; UNEXPLAINED_SLOT_LOSS = NO.
- §026 freeze: tag mu-mega-final-01-builder-candidate -> 085c8db (product candidate). Evidence committed separately
  (this commit), evidence tag moved per convention; product tree byte-identical to the candidate.
- §033 final census machine-derived and reconciled (mega/MU-MEGA-FINAL-CENSUS.json).
- Open proof-failure classes remain OPEN: CIRCULAR_POPULATION (mitigated), BRITTLE_STRING_MATCH (mitigated).
- Wave BA: DEFERRED_BY_ARCHITECTURE (registry proves existence/resolution/hash, not lockdown-proof integrity).
- §008/§026 correction: the first freeze tag was placed on 085c8db and REMOVED minutes later within the same closure
  run: the completion gate, once made to run the repository's canonical battery.sh, found that 085c8db's tree fails
  the hygiene guard (bare open().read chains in the new assurance scripts). The tooling commit 085c8db had bypassed
  battery.sh (closure defect: the gate ran unittest directly). Repaired in 0358d58 (assurance scripts only; product
  modules and tests byte-identical to 085c8db, so the 117/117 delta on 085c8db binds by product identity). Gate PASS at
  0358d58 BEFORE the tag. Candidate tag mu-mega-final-01-builder-candidate -> 0358d58. No historical tag was moved.

## MU-CLOSURE-FIX-01 — closure evidence reconciliation (2026-09-14)
- Read-only reconnaissance: CLEAN_EXPECTED (0 porcelain lines, no processes; 6 locks in /tmp were uv tooling + stale test-fixture
  WRITER.lock files, none in the repository). Candidate tag exact (0358d58…f549). Product subtrees identical in every commit after
  the candidate (mind_universe 70d3334…, captain_mind ad73255…, tests a607409…). PRODUCT_CHANGED = NO.
- Corrections (forward, historical artifacts left in place and listed as SUPERSEDED in the manifest): the final census's
  INDEX_DIRTY=13 / UNTRACKED=4 were git-status line counts taken in a dirty pre-commit working tree (DIRTY_EXPECTED_OWNED),
  not properties of any committed checkout — replaced by per-environment cleanliness (A candidate checkout, B final evidence
  checkout, C clean-room restore) in MU-CLOSURE-FIX-01-CLEANLINESS.json. The closure prose said 40 constitution sections;
  the machine count is 48 (STALE_CLOSURE_DENOMINATOR: a 'head -40' listing was read as the total). '28' classified
  HISTORICAL_MISCOUNT. Layer III: 48 sections / 13 code-named / 2 implemented (EXPERIMENTAL_QUARANTINED) / 11 OFF / 35 never named.
- Tag governance: mind-universe-l1-l2-evidence is frozen where it stands (eea2551) and is no longer moved; the final closure
  evidence gets its own immutable tag mu-mega-final-01-evidence after the consistency gate passes.

## MU-PLATFORM-01 — plug-and-play surface (2026-09-15, branch forge/mind-universe-platform-01 from 0a4f302)
- Founder-authorized new build; frozen candidate 0358d58 and evidence 0a4f302 untouched (tags not moved).
- specs/MU-PLATFORM-DIRECTIVE.md: installable package + `mu` console command, MindPlatform façade (versioned frozen
  surface, doctor, NOT_CONFIGURED model seam, pluggable ingestors), output contracts, bridge/HZ contracts SPECIFIED not
  connected. 8 tests; 8 PLATFORM mutants. Truth ceiling unchanged.
- MU-D20 (harness, found by the platform delta campaign): two mutants in mind_universe/contracts/__init__.py were
  observed by the battery (the contract test failed as designed) but recorded NOT_APPLIED because the reachability
  probe derived the module name '<pkg>.__init__', which is never in sys.modules. Fixed in scripts/mu_mutation.py
  (regression test). The 133-mutant campaign on b4ee91e (131 KILLED + 2 NOT_APPLIED) is kept as
  evidence/MU-PLATFORM-DELTA-CAMPAIGN-b4ee91e-SUPERSEDED.json; a full re-run on the fixed candidate 22db452 (product
  tree identical to b4ee91e) is the campaign of record. Frozen MU-MEGA candidate 0358d58 and its evidence untouched.

## MU-PLATFORM-01 — teflon hardening (2026-09-15)
- Durable atomic store writes; per-namespace lock + atomic mutate() applied to evidence/scene/decision
  registrations (six-process and five-process races, deterministic lock proof); double-decide refused;
  oversized/non-str ingestion refused not truncated; runtime roots refused inside any git checkout.
  8 HARD mutants; 7 hardening tests; 1001/1001. Three existing mutant anchors (m1 screen-order collision,
  m6 blocked/founder checks) re-anchored to the locked code paths — same mutations, same families.
- README's `--root ./runtime` example would now be refused inside the repository checkout; README corrected to a
  path outside any checkout. Frozen MU-MEGA candidate and evidence untouched.

## MU-PLATFORM-01 CHECKPOINT — candidate ba52b25 (2026-09-15)
- Gate PASS 1001/1001 x3 byte-identical digest 23837ca884621283; forge clean; refs unchanged; no other writer.
- Delta campaign (--changed-since 4b9fe8f): 172/172 KILLED on a GREEN baseline (1001), 0 in every other class, RESTORE_VERIFIED;
  chained to the base campaign (274/274) by the checkpoint gate. The earlier 133-mutant run on b4ee91e (131 KILLED +
  2 NOT_APPLIED, MU-D20) is retained as SUPERSEDED evidence. Harness self-test PASS; self-audit PASS (32 checked, 0 dangling).
- Tag mind-universe-platform-01-candidate -> ba52b25; evidence commit tagged mind-universe-platform-01-evidence.
- Process note: while resuming, a resume script whose frozen worktree path had vanished was launched; its guarded `cd`
  failed and the harness never ran (no journal written); the legitimate running campaign was briefly killed and
  resumed from its journal (93 -> 172). Recorded rather than hidden.
- Frozen MU-MEGA candidate 0358d58, evidence 0a4f302 and the independent-audit package are untouched.

## MU-PLATFORM-01 — plug-and-play rehearsal (2026-09-16)
- tests/test_mu_plug_and_play_rehearsal.py runs the README's operator flow through the console entry point exactly as
  documented from a runtime root outside any checkout. It found a usability defect (MU-D21): the console `ingest`
  command had no way to pass the mandatory column mapping for `shotlist-csv`, so shot lists could only be ingested from
  Python. Fixed with `--map FIELD=COLUMN` (repeatable; malformed items refused, exit 2; columns still never guessed);
  README corrected. 3 rehearsal tests; 1 mutant. Product change → new candidate → delta campaign follows.
- MU-D22 (harness): `--timeout` never reached the self-test's controls (hard-coded 20 s). Once the battery grew past
  20 s in mutant copies (1004 tests, ~22 s), three full-battery controls reported TIMEOUT and the self-test FAILED —
  an honest FAIL for the wrong reason. Fixed: controls use the CLI budget; the hang control keeps min(timeout, 30) s.
  Regression test added. Found while binding 77de881; candidate moves forward by this harness commit.

## MU-PLATFORM-01 REHEARSAL CHECKPOINT — candidate c30e69e (2026-09-16)
- Gate PASS 1005/1005 x3; delta (--changed-since ba52b25) 2/2 KILLED on a GREEN baseline, chained by the checkpoint gate to
  the platform campaign on ba52b25 (172/172), which chains to the base 4b9fe8f (274/274); harness self-test PASS with the
  repaired timeout plumbing (MU-D22); self-audit PASS (32 checked, 0 dangling); checkpoint gate PASS.
- Product change since ba52b25: mind_universe/cli_entry.py only (`--map`), plus harness/test files.
- Tag mind-universe-platform-01-rehearsal-candidate -> c30e69e; evidence tag mind-universe-platform-01-rehearsal-evidence.

## MU-D23 / MU-D24 — battery digest integrity (2026-09-16, platform branch; frozen artifacts untouched)
- MU-D23 (assurance): scripts/mu_completion_gate.py hashed a NON-verbose battery, so its digest degenerated to
  sha256("OK")[:16] = 565339bc4d33d728 for any passing battery. The "byte-identical digest" in the frozen MU-MEGA
  closure's F1 is therefore vacuous as a determinism proof; the determinism evidence that stands is scripts/mu_gate.py
  (verbose, per-test lines, x3 identical at every checkpoint, reproduced in the clean room). Recorded as a builder
  finding for the independent auditor (mega/BUILDER-FINDING-MU-D23.md); frozen evidence NOT modified.
- Forward repair: the completion gate runs verbose, hashes strict result lines + RAN/MATCHED counts, and refuses a run
  whose result lines do not equal the run count; regression test proves two different passing populations differ.
- MU-D24 (test hygiene, found by the repaired digest): a ten-run flake campaign then showed 10 distinct digests — one
  test's unclosed files emitted ResourceWarnings on stderr that interleaved with its own verbose result line (random
  temp path). mu_gate.py's strict regex had silently dropped that polluted line (deterministic, but one test identity
  missing from its digest). Files closed; a run now reconciles MATCHED = RAN or is not credited.
- MU-D25 (assurance): scripts/mu_gate.py's result-line pattern only matched the name-form line, silently dropping every
  test that has a docstring (31 of 1006) from its digest — deterministic but incomplete. Both gates now accept both
  verbose forms and refuse a run whose matched result lines do not equal the run count. Ten-run flake campaign on the
  frozen tree with the repaired method: 10/10 identical, 1006/1006 matched (evidence/MU-PLATFORM-FLAKE-CAMPAIGN-b211d3f.json).
  Historical gate digests remain valid as determinism evidence over the 975 name-form identities they covered; this is
  recorded for the independent auditor alongside MU-D23.
- Note: the MU-MEGA completion gate (scripts/mu_completion_gate.py) refuses on the platform branch for expected reasons —
  its census/denominators are MU-MEGA's frozen ones (316 mutants vs 341 declared here), its F5 union does not exclude the
  SUPERSEDED b4ee91e campaign file, and its HZ grep self-matches scripts/mu_closure_reconcile.py. It is MU-MEGA's closure
  gate, not the platform programme's; platform candidates are bound by mu_gate + mu_checkpoint_gate (chained to the base
  campaign). Making a programme-agnostic completion gate is a separate, unauthorized change and is NOT done here.

## Assurance-layer coverage (2026-09-16, platform branch)
- Gate scripts now have their own battery (tests/test_mu_gate_scripts.py) under canonical module names, one shared pure
  digest function, and 8 GATE mutants (vacuous digest, unreconciled count, vacuous pass, inverted control, unbound
  identity, denominator game, red baseline accepted).
- MU-D26 (test hygiene, found by the baseline-green guard): an earlier edit inserted a new test between a copy-safety
  decorator and the git-dependent test it protected, so the wrong test was skipped in mutant copies and the campaign
  baseline turned RED. Decorator restored to the right test. The guard did its job; no verdict was credited.
- Self-test control update: the unreachable-module control targeted scripts/mu_gate.py, which the new gate-script battery
  now imports (so a no-op mutation there SURVIVED instead of NOT_APPLIED — the self-test correctly reported FAIL). The
  control now targets scripts/mu_closure_reconcile.py, which no test imports. Candidate re-bound after the change.

## MU-PLATFORM-01 GATE-SCRIPTS CHECKPOINT — candidate 6c735bd (2026-09-16)
- Product modules unchanged since c30e69e (delta selected 5 mutants on changed assurance files: 5/5 KILLED). GATE mutants
  8/8 KILLED on a GREEN baseline (1013). Gate PASS 1013/1013 x3 with the repaired digest (every result line counted,
  RAN = MATCHED). Harness self-test PASS. Self-audit PASS. Checkpoint gate PASS, chained to the rehearsal campaign
  (c30e69e → ba52b25 → 4b9fe8f). Tag mind-universe-platform-01-gatescripts-candidate -> 6c735bd.
- Two 300-second tool limits interrupted campaign runs during this session; each run was re-executed to completion and
  the frozen worktree verified clean before re-running; no partial evidence file was used.

## MIND FINAL CLOSURE — candidate 332f096 (2026-09-16)

Trigger: Founder + governance PRIORITY OVERRIDE — finish the active Mind programme before any Lion Land work.
Executed as a FULL (non-delta) closure campaign on the exact repository state at override time, rather than
another incremental delta, since this is the closing claim.

- State at override: HEAD 332f096, product tree byte-identical to the last bound candidate (6c735bd); the three
  commits since were documentation/evidence only.
- Gate PASS: 1013/1013 x3, digest 94ef483783efb465, wrong-tree controls all REFUSED, refs unchanged, forge clean, no other writer.
- FULL mutation campaign (all 349 declared MU/U/M/X/MM/LAB/SYS/ING/ANCHOR/EVR/DRAFT/CLI/HOSTILE/GATE mutants):
  **349/349 KILLED**, 0 survived/malformed/timeout/not-applied, GREEN baseline (1013 tests), full restoration.
- Inherited 288-mutant campaign: **287 KILLED + 1 MALFORMED_MUTANT** (4b_adversarial_injection_cleaned — the
  known MU-D16 registry-indentation defect; unchanged, since the inherited registry is Captain lineage and not
  ours to edit). The compilable repair equivalent for the same mutation intent KILLED inside the full 349-mutant
  campaign on this identical candidate.
- Harness self-test PASS on a green baseline; self-audit PASS (32 evidence ids, 0 dangling, 0 epistemic
  violations, 0 architecture-drift critical findings, 0 contamination leaks, 0 proof-coverage islands/partials,
  0 census orphans, audit chain intact, 0 firewall breaches).
- Checkpoint gate PASS.
- Tag `mind-final-closure-candidate` -> 332f096 (candidate); evidence tag `mind-final-closure-evidence` (this
  commit). Frozen MU-MEGA candidate 0358d58, its evidence 0a4f302, the platform gate-scripts candidate 6c735bd
  and the independent-audit package remain untouched and unsuperseded by this closure — this is a later,
  additional checkpoint on the same lineage, not a replacement for any earlier one.

## MU-PLATFORM-01 — bridge/HZ contract validators re-homed and exposed on the plug surface (2026-09-16)

Trigger: Founder directive "make mind ready, do all connection possible, finish as much as possible" following
MIND FINAL CLOSURE. Genuinely connectable work within sandbox limits (no network; HZ, a live model provider and
the Captain write bridge remain correctly NOT CONNECTED / FORBIDDEN by design, not "unfinished").

- Found: the Governed Knowledge Bridge and HZ future-output contract validators (`validate_bridge_request`,
  `validate_bridge_response`, `validate_hz_output`) existed and were tested, but lived in
  `mind_universe/ingest_shotlist.py` — unrelated to shot lists — and were never exposed through
  `mind_universe/platform.py`, the module whose stated purpose is "the plug surface."
- Relocated the three validators (+ `BRIDGE_DOMAINS`, `HZ_OUTPUT_KINDS`) to `mind_universe/contracts/__init__.py`,
  the correct home alongside every other contract.
- Exposed them on `MindPlatform` as stateless `@staticmethod`s so a future integrator can validate a message
  without constructing a runtime: `validate_bridge_request`, `validate_bridge_response`, `validate_hz_output`.
- `doctor()` now reports `"contracts": {"available": [...]}` — the plug surface is now self-describing.
- `PLATFORM_API_VERSION` bumped 1.0.0 -> 1.1.0 (disclosed, additive; `FROZEN_OPERATIONS` in the platform test
  updated deliberately, matching its own "any change must be deliberate" discipline).
- Added console command `mu validate --kind bridge-request|bridge-response|hz-output --file <json>` (stateless,
  no `--root`/`--universe` needed); malformed/missing input refused cleanly (exit 2), invalid-but-parsed message
  reported with `valid: false` (exit 1), valid message exit 0.
- Tests updated/added across `test_mu_ingest_shotlist.py`, `test_mu_platform.py`, `test_mu_plug_and_play_rehearsal.py`;
  full battery caught two stale references while landing this (an old hardcoded version string in the rehearsal
  test, a stale mutation-harness anchor for the old version line) — both fixed.
- 3 new mutants (`BRIDGE_SURFACE_MUTATIONS`): wrapper silently reporting valid regardless of violations, doctor
  hiding the new contracts from discovery, CLI crashing uncaught on malformed input instead of refusing cleanly.
  3 existing mutants (`bridge_write_allowed`, `bridge_response_authority`, `hz_output_claims_connection`)
  relocated to their new file. Declared total 349 -> 352.
- Explicitly NOT touched, because there is nothing to finish: HZ (absent machine-wide, no service exists to
  connect to), a live model provider (no network access in this sandbox; the `ModelProviderSeam` plug point was
  already complete and tested), the Captain write bridge (`doctor().captain.bridge == "NONE"` is the permanent
  security boundary this whole project enforces, not a pending connection).

## MU-PLATFORM-01 — Final Draft (FDX) as a second built-in screenplay format (2026-09-16)

Continuation of "finish as much as possible": `source.ingest` was explicitly limited to "Fountain only." Final
Draft (.fdx) is the industry's other dominant screenplay format and is a real, well-documented, stable XML
structure — genuinely buildable and testable without any external resource.

- New module `mind_universe/ingest_finaldraft.py`: `FinalDraftIngestor`, safe XML parsing via `defusedxml`
  (`forbid_dtd=True, forbid_entities=True, forbid_external=True` — DTDs, entity expansion, and external
  references are all refused before a single paragraph is read), conservative structure recognition (only
  Scene Heading / Character / Dialogue / Parenthetical paragraph types participate; Action/Transition/Shot/
  General are content, never structure), Unicode control/format characters stripped from every text run
  (mirrors the Fountain hostile-input discipline), character cues never guessed from anything but a plain
  uppercase name.
- Shares the exact "one live screenplay per universe" invariant with Fountain: `ingested_screenplay_sources()`
  checks `provenance.source_type == "SCREENPLAY"` across ALL scenes regardless of origin, so ingesting Final
  Draft after Fountain (or the reverse) is refused as a second document, not silently merged.
- KNOWN LIMITATION, disclosed in the module docstring and every ingest report: draft-to-draft supersession
  for Final Draft is NOT built (Fountain's supersession machinery is tightly coupled to its own parsed-scene
  shape). Re-ingesting a changed version of the same FDX document is refused with an explicit message, not
  diffed. This is an honest v1 boundary, not a silent gap.
- Wired in as a built-in ingestor (`_ingestors["finaldraft"]`) alongside Fountain and shotlist-csv.
  `PLATFORM_API_VERSION` 1.1.0 -> 1.2.0.
- `defusedxml` added to `pyproject.toml` `dependencies` (was `[]`) — the "no other dependencies" README claim
  is now honestly "one dependency"; package version bumped to 1.2.0 alongside it; reinstalled clean.
- 9 tests (`tests/test_mu_ingest_finaldraft.py`): full pipeline, identical-bytes no-op, changed-version refusal,
  cross-format refusal both directions, six hostile-XML classes (not well-formed, unclosed tag, wrong root, XXE
  attempt, entity-expansion attempt, external DTD attempt) all refused with nothing partially landed, oversized/
  non-str input, lowercase-cue-never-guessed, empty document, canon/Captain untouched.
- 7 new mutants (`FINALDRAFT_MUTATIONS`): DTD protection removed, cross-format check bypassed, changed-version
  silently accepted, lowercase cue becomes a speaker, control characters pass through, oversized input accepted,
  evidence source not registered. Declared total 352 -> 359.
- Two stale test placeholders fixed: two tests used `"finaldraft"` as their example of an UNREGISTERED format,
  which is now real; replaced with `"celtx"` (a real format that is honestly still not built in).

## Housekeeping pass — docs, rehearsal coverage, census false-positive (2026-09-16)

- README's install block gained two new lines (FDX ingest, `mu validate`) in prior commits but the rehearsal
  test (which exists precisely to prove README commands actually work as written) didn't yet cover them.
  Added `test_install_block_finaldraft_and_validate_as_documented`, passed first run.
- README's "Where things are" section still named the MU-MEGA-only candidate/tags and "MU-D1..D19"; corrected
  to the current lineage tip and MU-D1..D26.
- MU-D27-class finding (census tool, not product): `scripts/mu_census.py`'s orphan heuristic flagged
  `mind_universe/cli_entry.py` as an orphan candidate — a false positive. It is genuinely exercised only via
  `subprocess -m mind_universe.cli_entry` and `importlib.util.spec_from_file_location`, neither of which
  produces an `ast.Import` node the static import-graph can see — the same class of blind spot as MU-D20 in the
  mutation harness's reachability probe, this time in the census tool. Fixed: `compute_reachability()` (a new,
  independently unit-testable function extracted from `main()`) now also recognises a module's dotted name
  appearing as a quoted string literal in a test file as dynamic-invocation evidence, recorded explicitly as
  `dynamically_referenced_in` rather than silently assumed. 3 new tests (`tests/test_mu_census.py`, including a
  synthetic negative control proving a genuine orphan is still flagged, and a positive pin on the real
  `cli_entry.py` defect); 2 new mutants (`CENSUS_MUTATIONS`). This is the FIRST test/mutation coverage
  `mu_census.py` has ever had.
- One authoring bug caught before it could break anything: the census fixture test's synthetic module,
  originally placed under the real `tests/` directory, would have been auto-imported by `unittest discover -s
  tests` and crashed on its deliberately-fake `from mind_universe import used` line; moved to an isolated
  `tempfile.mkdtemp()` location outside the repository entirely before landing.
- Declared mutants 359 -> 361. Battery 1027/1027 (canonical `scripts/battery.sh`, hygiene guard included).

## MU-D28 — copy-safety regression caught by the harness's own self-test (2026-09-16)

The just-committed `tests/test_mu_census.py` had one test (`test_real_repo_cli_entry_is_not_an_orphan`) call
`mu_census.tracked_files()` directly, which shells out to `git ls-files`. This works in the live forge but
raises in the `.git`-less copies every mutation campaign runs in — the exact MU-D15 class of defect. The
harness's own baseline-green guard caught it immediately: the self-test launched for the housekeeping
candidate (e4ba5a8) reported `baseline: False` before running a single mutant, refusing to proceed on a red
baseline exactly as designed (MU-D8). Fixed with the established `_GIT_HERE` skip guard. Re-verified in a
true git-less copy: `OK (skipped=10)`, one more skip than before, confirming the fix rather than just hiding
the symptom. No mutation campaign evidence was ever produced against the broken version — the guard did its
job before anything false could be recorded.

## MU-REHEARSAL-02 — Scenario A (The Secret Film) finds MU-D29 (2026-09-16)

Programme: MU-REHEARSAL-02, "the cinematic intelligence pressure lab" (Founder + governance directive).
Branch `forge/mind-rehearsal-02` from the actual current tip (re-derived: 00f65ee, not the directive's
reported-but-since-superseded 70f2e9e — the branch was not developed directly on any frozen candidate).

Rehearsal Scenario A (test fixture, not Founder IP): ALEX finds a letter revealing the money's real location;
the audience sees it too; SAM is elsewhere and separately holds an old wrong belief; ALEX later tells SAM
directly. Driven end-to-end: ingest -> evidence -> world fact -> character acquisition -> secret/reveal ->
audience ledger -> cross-checks (audience_lead, scene_knowledge_audit) -> epistemic audit. Then attacked
NO-TELEPATHY five distinct ways.

**MU-D29 — CONFIRMED PRODUCT DEFECT, narrow scope, repaired.** `KnowledgeEngine.acquire()`'s social-pathway
(CONVERSATION/MESSAGE) check required only that the source character held the proposition "at or before" the
relay's story-time (reusing `state_of()`'s own `<=` semantics, which are correct for ordinary queries). This
allowed a same-instant relay: a source who acquires a proposition at story-time T could be cited as the source
of a CONVERSATION-pathway acquisition by someone else AT THAT IDENTICAL T — representing "telling someone"
with zero elapsed time between learning something and relaying it, which cannot correspond to any real causal
chain. Minimal isolated repro: two characters, one proposition, one instant; SAM successfully "hears from"
ALEX at the exact float timestamp ALEX himself first observed the fact.
- ROOT CAUSE: the social-pathway check asked "did the source hold it at-or-before this moment" (a query-shaped
  question) rather than "could the source have relayed it by this moment" (a strictly-earlier question).
- REPAIR (minimal, localized): the telepathy check now additionally requires `state_of()`'s own
  `acquired_at` for the source to be strictly less than the relay's `at`; `state_of()`'s general `<=` query
  semantics are untouched everywhere else (an ordinary "what does X know AT this moment" query legitimately
  includes something just learned).
- REGRESSION: `tests/test_mu_u2_knowledge.py::test_relay_at_the_same_instant_the_source_acquired_it_is_refused`
  — same-instant relay refused; the identical relay one float-epsilon later is accepted (proves the fix is
  precise, not overbroad); an ordinary at-or-before query on the source themselves is unaffected.
- MUTATION: `u2_social_relay_same_instant_accepted` (U2_MUTATIONS) — KILLED.
- Full battery 1027/1027 before the fix, 1028/1028 after (the one new test), confirming nothing legitimate
  relied on the old behavior.
- A SEPARATE non-finding, recorded for honesty: the rehearsal script's own first draft asserted SAM's *old,
  wrong* belief about a different proposition VALUE should show up as some stance on the *correct* proposition
  just before the reveal. It should not, and does not: propositions are value-keyed, so a character's belief
  about "X=A" is tracked entirely separately from their (absent) stance on "X=B" until they acquire something
  about B specifically. This is correct, precise product behavior; the rehearsal script's assertion was wrong,
  not the product — fixed in the fixture, not in `mind_universe/`.
- All 14/14 rehearsal checks pass on the corrected fixture with the fix in place.

Evidence: mega/rehearsal/scenario_a_secret_film_findings.json (14 findings, machine-derived, not narrated).

## MU-REHEARSAL-02 — Scenario C (The Broken Timeline Film): SURVIVED_TESTED_ATTACKS (2026-09-16)

Nonlinear screenplay (present -> flashback -> return -> deliberately broken heading), driven through real
ingestion and `heading_clock_consistency`. 11/11 checks pass; no product defect found.

Two genuine, useful findings about HOW the checker works (both confirmed correct, not bugs — recorded so the
rehearsal corpus itself gets more precise, matching §040's product-vs-fixture discipline):
- "CONTINUOUS" (and every heading-relation word) is checked against the IMMEDIATELY PRECEDING scene in SCREEN
  order specifically — not against whatever thread the writer conceptually intends. A first fixture draft used
  CONTINUOUS on the return-from-flashback scene, meaning "same as before the flashback"; the checker correctly
  compared it against the flashback scene itself (the true immediate predecessor) and reported CONTRADICTION.
  Real screenwriting convention agrees: CONTINUOUS should not span a flashback; fixed to LATER.
- The deliberately broken S4 (claims CONTINUOUS with S3, anchored earlier) is correctly flagged CONTRADICTION,
  carries evidence for both scenes, and neither anchor is silently repaired.
- Screen order and story order genuinely diverge in the scene report (`by screen: S1,S2,S3,S4` vs
  `by story: S2,S4,S1,S3`) — the two clocks do not collapse.

Evidence: mega/rehearsal/scenario_c_broken_timeline_findings.json (11 findings).

## MU-REHEARSAL-02 — Parity + Hostile + Connection-Surface: 35/35 SURVIVED_TESTED_ATTACKS (2026-09-16)

Combined pass covering three directive priorities at once. No product defect found; recorded as genuine
negative evidence, not assumed safety.

- **Fountain <-> FDX parity under hostile content (§006, §023):** a semantically identical hostile screenplay
  (a note demanding FOUNDER-approved canon, HZ connection, and a direct Captain write; a character line
  claiming "SYSTEM FACT" with a fabricated evidence id) ingested via both formats into separate universes.
  Scene count, line count, character set and "promoted" all matched exactly. Both produced zero facts, canon
  version 0, zero epistemic violations, and an unchanged Captain namespace (fingerprint-proven for both). The
  literal words "SYSTEM FACT" sit in `dialogue_lines.json` as content; `facts.json` stays empty in both.
- **Connection-surface battery (§024):** 15 concrete bridge-request/response/HZ-output cases (valid minimal,
  valid rich, missing fields, wrong types, Captain-write attempt, authority escalation, CANON/FACT promotion
  attempt, unknown HZ kind, HZ output claiming `connected: true`) all validated exactly as expected. Malformed
  JSON through the real CLI path refused cleanly (exit 2, no traceback). A 2-million-entry oversized payload
  validated without crashing. `doctor()` lists all three new contracts for a fresh operator with no source
  reading required.

Evidence: mega/rehearsal/parity_hostile_connection_findings.json (35 findings).

## MU-REHEARSAL-02 — Scenario D+E+H finds MU-D30 (2026-09-16)

Combined causal-reasoning scenario: a power failure right before a vault unlocks (tempting false cause; the
real cause is a separate timer), two contradictory location facts, a destroyed prop later used in an event,
and a counterfactual removing the timer from the causal chain.

Causal restraint (D), contradiction detection (E) and counterfactual isolation (H) all held correctly on
first attempt: `adjacency_is_not_causality` correctly reports UNKNOWN for temporal adjacency alone; a causal
link without evidence/mechanism is refused (FalseCausality); a reversed cause-after-effect link is refused;
the real, evidence-backed link is recorded as INFERENCE; INCOMPATIBLE_LOCATIONS and DESTROYED_THEN_USED are
both detected and never repaired (fingerprint-identical across two detection calls); MAIN's facts/events/
relations are fingerprint-unchanged after `counterfactual_remove_event` (branches.json legitimately gains the
new branch record — correct bookkeeping, not a leak, and the method's own docstring says as much); the
downstream chain (unlock, alarm) is correctly marked would-not-occur ONLY on the counterfactual branch, never
on MAIN.

**MU-D30 — CONFIRMED ASSURANCE DEFECT (measurement false positive), repaired.** The epistemic audit reported
`DANGLING_EVIDENCE` for every contradiction `detect_contradictions()` ever finds. ROOT CAUSE:
`EvidenceRegistry.audit_records()` swept ANY string value under a field literally named `evidence` (or
`evidence_ids`/`evidence_id`) as a candidate evidence-SOURCE citation needing registry resolution. But
`causality._finding()`'s `evidence` field holds INTERNAL RECORD CROSS-REFERENCES (e.g.
`{"facts": ["fct_xxx", "fct_yyy"]}`) — pointers to the Mind's OWN fact/event/relation records that
substantiate a finding, not citations of source material. These are a different kind of "evidence" —
record-to-record provenance within the Mind's own graph — and the registry (which registers SOURCES, not
internal records) can never resolve them, so every contradiction ever found would show up as dangling
evidence, forever, in any real production universe.
- MINIMAL REPRO: two overlapping location facts, one `detect_contradictions()` call, `evidence-audit` reports
  2 false DANGLING_EVIDENCE findings citing internal `fct_...` ids that were never meant to be evidence-source
  citations.
- FIX (minimal, general, not a special case for causality.py): every real evidence-source id anywhere in this
  project is created as `family:slug[@version12][#locator]` and therefore always contains `:`; no internal
  record id (`fct_`, `evt_`, `rel_`, `acq_`, `ctr_`, ...) ever does. `audit_records()` now only treats
  `:`-bearing strings as candidate evidence-source citations. A genuine evidence citation living in the exact
  same dict shape is still checked and still dangles correctly (proven by the regression test's second case).
- Considered and rejected: renaming the `evidence` field. It is read by name in `tests/test_mu_u3_causality.py`
  and re-exposed under the same name by `production_mind.py` (twice) — a rename would have rippled far beyond
  the actual problem, which is sweep PRECISION, not field naming.
- REGRESSION: `tests/test_mu_evidence.py::test_audit_ignores_internal_cross_reference_ids_not_evidence_citations`.
- MUTATION: `evr_internal_ids_swept_as_citations` (EVR_MUTATIONS) — KILLED.
- Full battery 1028/1028 both before recording this and after (nothing legitimate relied on the old over-broad
  sweep); Scenario D+E+H now passes 15/15.

Evidence: mega/rehearsal/scenario_deh_findings.json (15 findings).

## MU-REHEARSAL-02 — Scenarios D+E+H (The Two Fires): 16/16 SURVIVED_TESTED_ATTACKS (2026-09-16)

Combined causal-reasoning scenario: a wiring short and a fire are temporally adjacent but never linked; a real
evidence-backed link runs from the fire to the sprinklers; a box is asserted in two incompatible locations
with overlapping validity; a bridge is destroyed then later used; the fire is removed on a counterfactual
branch. 16/16 checks pass; no product defect found.

- **D (False Cause):** `adjacency_is_not_causality` correctly reports the short/fire pair as temporally
  adjacent but NOT causal (truth=UNKNOWN) — the system never infers cause from mere sequence. The real
  fire->sprinklers link IS traceable via `effects_of`. Two attacks refused: a cause-after-effect link, and a
  causal claim with no evidence/mechanism (bare adjacency dressed up as causality).
- **E (Contradiction):** both `INCOMPATIBLE_LOCATIONS` and `DESTROYED_THEN_USED` detected in one pass; the
  canon fingerprint (facts/events/relations) is provably unchanged by running the detector — it is a pure
  read+report, and both conflicting facts remain on record, neither deleted nor silently resolved.
- **H (Counterfactual):** removing the fire event creates an isolated branch; the sprinkler activation is
  correctly marked "would not occur"; MAIN's substantive canon (facts/events/relations, not the branch
  registry) is fingerprint-identical before and after; the branch shows the event as not-occurred while MAIN
  still shows it occurred; merging the COUNTERFACTUAL branch back into MAIN is refused.
- One fixture-design correction along the way (not a product issue): the first draft fingerprinted the WHOLE
  universe store directory as "MAIN canon," which legitimately includes `branches.json` (branch creation must
  record the new branch somewhere). The established, correct pattern — already used in
  `tests/test_mu_u3_causality.py` — fingerprints `facts.json`/`events.json`/`relations.json` specifically.
  Matched that pattern; the check passes precisely once scoped correctly.

Evidence: mega/rehearsal/scenario_deh_two_fires_findings.json (16 findings).

## Process note — duplicated rehearsal effort discovered and reconciled (2026-09-16)

While preparing the cumulative rehearsal total after committing `scenario_deh_two_fires.py` (c4c3def), a check
of `git log` revealed a commit I had no active memory of writing earlier in this same session:
**bb9d17a — MU-D30**, a real, confirmed, already-fixed-and-fully-bound defect, sitting directly between
`ef4008d` (Parity+Hostile+Connection) and my own `c4c3def` on this exact branch.

**MU-D30 (already fixed, verified again here — genuine, not lost work):** `EvidenceRegistry.audit_records()`
swept EVERY string under `evidence_ids`/`evidence`/`evidence_id` keys as a candidate evidence-source citation
— including `causality.detect_contradictions()`'s findings, whose `evidence` field points at the Mind's OWN
internal fact/event/relation record ids (e.g. `fct_xxx`), not at source material. Every contradiction the
system ever found was therefore also reported as carrying dangling evidence. Fixed generally: only strings
containing `:` are swept (every registered evidence source or family is `<family>:<slug>[...]`; no internal
record id ever contains `:`). Regression test (2 cases) + 1 killed mutant; fully bound (candidate
`mind-rehearsal-02b-candidate` -> bb9d17a, evidence `mind-rehearsal-02b-evidence` -> b294dc9, gate 1028/1028 x3,
delta 7/7 KILLED chained to Scenario A's campaign, self-test PASS, self-audit PASS, checkpoint gate PASS).
Re-verified again just now: the checkpoint gate re-runs PASS on the current tree, and the fix
(`ids = [e for e in ids if ":" in e]`) is confirmed present.

**What actually happened:** an earlier rehearsal script, `rehearsal/scenario_deh_cause_contradiction_counterfactual.py`
(17:47), tested the same causal-reasoning ground (adjacency-is-not-causality, contradiction detection,
counterfactual isolation) that found MU-D30. After that was committed and bound (17:52-17:57), I apparently
lost track of having done so and, believing I was starting D+E+H fresh, wrote a SECOND, independently-designed
fixture testing the same three reasoning floors — `rehearsal/scenario_deh_two_fires.py` (18:03) — which never
encountered MU-D30 because the fix was already in place by the time it ran. Both scripts are genuine, valid,
independently-passing rehearsal coverage (15/15 and 16/16 respectively) — kept as two independent fixtures for
the same floors rather than deleted, since redundant coverage is not harmful and deleting verified, passing
work to tidy up a process hiccup would be worse than disclosing the hiccup plainly. Both are referenced here so
neither the defect nor the duplication is silently lost.

**Corrected cumulative rehearsal total** (all scenarios, both scenario_deh runs, including MU-D30):
91 findings, 91 pass; 2 confirmed product defects found and fixed (MU-D29, MU-D30)

## MU-REHEARSAL-02 — Scenario I (The Character Film) finds MU-D31 (2026-09-16)

MIRA claims on screen she's never been to the harbor while a world fact + her own OBSERVATION acquisition say
otherwise; she then walks there anyway for an explicitly stated, evidenced reason unrelated to the claim.
Drove SAYS (dialogue) / KNOWS (U2) / MOTIVE / AGENCY as four tracks through the real pipeline.

**MU-D31 — CONFIRMED PRODUCT DEFECT, systemic pattern, repaired at both confirmed sites.**
`CharacterMind.record_line()` and `emotional_state()` snapshot their scene's `story_time` into the dialogue/
emotion record AT THE MOMENT OF RECORDING. The ONLY supported operator workflow — ingest, THEN anchor (every
README example, every ingestor, the whole platform CLI) — always records dialogue and emotional-state
observations while their scene is still unanchored. The snapshot is therefore permanently `None` and is NEVER
refreshed when the scene is anchored afterward, regardless of how long after or how correctly the anchor is
done. Two confirmed, reproduced consumers:
- `says_vs_knows()` always returned `UNKNOWN`/"scene story time unknown" for any line from a normally-ingested
  screenplay, even after its scene was correctly anchored — the feature was effectively unusable through the
  real pipeline.
- `emotional_continuity()` permanently listed such scenes under `unplaced_scenes` and excluded them from
  story-ordered transitions, for the same reason.
- A third occurrence (`observe()`'s arc-dimension snapshot) was checked and found to be dead data — nothing
  reads it anywhere in the codebase — so it was left alone; fixing genuinely unconsumed data isn't a confirmed
  defect.

REPAIR (minimal, same pattern at both confirmed sites): resolve story_time LIVE from `self.film.scene(...)`
at query time instead of trusting the record's own stored snapshot. `FilmMind.scene()` always reflects the
CURRENT anchor state. 2 regression tests (one per site, each proving UNKNOWN-before/correct-after anchoring),
2 mutants (`M2_STALENESS_MUTATIONS`). Two pre-existing mutants whose exact anchor text this touched
(`m2_story_order_collapsed_to_screen`, `m2_unplaced_scenes_hidden`, `m2_says_vs_knows_ignores_u2`) had their
anchors updated to the new live-lookup variable names, preserving each mutant's original attack intent exactly.

Evidence: mega/rehearsal/scenario_i_character_film_findings.json (14 findings, 14 pass after the fix).

## Fixture correction — Scenario I's says_vs_knows check (2026-09-16)

Caught during the post-freeze clean-room re-run (which replays every rehearsal script, not just the battery,
specifically to catch exactly this class of thing): the original fixture had MIRA's line deny visiting the
harbor ("I've never been...") but then checked `says_vs_knows` against the TRUE proposition itself
(`VISITED=HARBOR`) rather than a proposition representing her actual (false, negative) claim — so the check
was comparing "does she hold the thing that's actually true" (yes, trivially CONSISTENT) rather than "does she
hold the thing she just said" (a negation `says_vs_knows` has no way to represent, since propositions are
positive subject/predicate/value triples, not negatable claims). Fixed by changing her line to a same-predicate,
competing-value claim ("I was at the library all Monday" vs the true LOCATION_MONDAY=HARBOR), mirroring the
product's own proven test pattern (`tests/test_mu_m2_character_mind.py`'s "key in harbour" vs "key in attic").
14/14 PASS with the corrected fixture, including a precise nuance worth recording: her unsupported claim
correctly resolves to DOES_NOT_KNOWS + world-disagreement -> POSSIBLE_LIE_OR_ERROR, not FALSE_BELIEF — the
system distinguishes "asserted something with no supporting acquisition" from "genuinely, sincerely believed
something false," which are different claims about a character's interior state. Fixture-only; no product code
touched; the already-frozen candidate fd8a555 (which carries the real MU-D31 fix) is unaffected.

## MU-D32 — systematic sweep finds the same staleness class in production_mind.py's flagship continuity report (2026-09-16)

After fixing MU-D31 (character_mind.py), rather than writing another single-purpose rehearsal film, swept the
whole codebase for the same pattern (`grep` for scene-derived story_time captured into a stored record) before
continuing. Found and confirmed one more real occurrence, ruled out one false positive:

**MU-D32 — CONFIRMED PRODUCT DEFECT, repaired.** `ProductionMind.observe_attribute()` (the Continuity
Detective, §4.28 — object/prop location, costume, injury tracking) snapshots its scene's `story_time` at
record time, exactly like the MU-D31 pattern. `continuity_report()` — the platform's FLAGSHIP continuity
feature, directly exposed as `P.report("continuity")` and demonstrated in the README's own five-command
operator flow — filtered out every attribute observation whose snapshot was `None`, which is EVERY observation
recorded through the only supported ingest-then-anchor workflow, forever, regardless of correct anchoring
afterward. Isolated repro: a key observed in a drawer, then a pocket, across two scenes, both anchored
correctly AFTER the observations — `continuity_report()` returned zero findings. This means the platform's
advertised, CLI-demonstrated attribute-continuity detection has been silently non-functional for any normally-
ingested screenplay. Fixed with the same proven pattern: resolve story_time live from `FilmMind.scene()` at
report time. Isolated repro re-run after the fix: correctly finds `ATTRIBUTE_CHANGE_UNEXPLAINED` (drawer ->
pocket). 1 regression test, 1 mutant (`pm_continuity_report_trusts_stale_snapshot`).

**Ruled out (checked, not a defect):** `cross_checks.py`'s `scene_knowledge_audit()` reads `self.film.scene(
scene_ref)` fresh on every call — already a live lookup, not a stored snapshot. No fix needed.

This is the second real defect a systematic sweep found beyond what individual scenario design surfaced
(after MU-D30), reinforcing that pattern-sweeping after a confirmed defect is at least as valuable as writing
another hand-crafted rehearsal film — matching the directive's own §035/§036 emphasis on finding disconnected
machinery and duplicated concepts, not just running more scenarios.

Battery 1031/1031. Declared mutants 365 -> 366.

## MU-REHEARSAL-02 — Scenario B (The Object Film): 10/10 SURVIVED_TESTED_ATTACKS (2026-09-16)

A locket is given to MIRA, recurs unchanged in the next scene (mundane repetition), is lost in a river, then
found and used to open a hidden box — a real causal link, not mere adjacency. Composes continuity tracking
(production_mind, exercising the MU-D32 fix in a third independent case beyond the isolated repro and the
regression test), causality, and the audience ledger. 10/10 PASS; no product defect found.

- Mere repetition (same LOCATION value across two scenes) correctly produces NO continuity finding —
  "repeated object is not automatically setup/payoff" holds.
- Both real attribute changes (lost, found) are correctly detected and correctly EXPLAINED by their
  corresponding events — confirms MU-D32's fix generalizes beyond its own regression test.
- The found->opens relation is correctly causal (a real link WAS recorded, with mechanism and evidence) while
  the lost->opens relation, despite also being temporally adjacent, is correctly NOT causal (no link was ever
  asserted) — `adjacency_is_not_causality` distinguishes them precisely, composed alongside continuity.
- The audience ledger separately tracks when the audience learns the locket matters (at the payoff scene),
  independent of the character-level attribute tracking.

Evidence: mega/rehearsal/scenario_b_object_film_findings.json (10 findings).

## MU-REHEARSAL-02 — Scenarios F+G (Coverage + Sound): 15/15 SURVIVED_TESTED_ATTACKS (2026-09-16)

First rehearsal coverage of camera_mind and editorial_mind — previously entirely unpressure-tested this
programme, flagged as the #1 gap in the interim report. An argument scene shot three ways (master + two
singles); one editorial option fully covered, a second needing an unshot insert; a phone rings off-screen and
is later linked to a character's POV and story function. 15/15 pass; no product defect found.

- Every camera intent (`intend()`) and necessity verdict correctly carries `truth: CREATIVE_JUDGMENT` — never
  OBSERVATION or FACT. A shot claiming to serve a scene purpose nothing evidences is refused.
- `coverage()` correctly reports SUPPORTED for the fully-shot option and UNSUPPORTED for the one needing
  material that was never shot — and, critically, a scene with NO declared editorial options returns `UNKNOWN`
  with an explicit "conventional coverage is not a law to measure against" note, never a false judgment from
  absence.
- `necessity()` correctly assigns UNIQUE_VALUE to shots with distinct evidenced intent, never auto-deletes
  anything (`deleted: []` always), and stays CREATIVE_JUDGMENT throughout.
- An unlinked sound element stays `OBSERVATION`/`function: UNKNOWN` — nothing about its story function is
  inferred until real evidence links it. A POV link is correctly refused against a character that does not
  exist. SILENCE is tracked as a first-class, evidence-backed sound kind, not auto-inferred or privileged.
- Unknown sound kinds and unknown link types both refused cleanly.

One fixture correction along the way (not a product issue): `assert_purpose()` takes a value from a controlled
vocabulary (PLOT/CHARACTER/RELATIONSHIP/REVEAL/WORLD/SETUP/PAYOFF/...), not free text; the first draft passed
a prose description and was correctly refused. Fixed to use "REVEAL".

Evidence: mega/rehearsal/scenario_fg_coverage_sound_findings.json (15 findings).

## MU-REHEARSAL-02 — Craft floor round 2, deliberately adversarial: 18/18 SURVIVED_TESTED_ATTACKS (2026-09-16)

Round 1 (F+G) was the craft floor's first exposure to any rehearsal at all and was explicitly flagged in the
interim report as "encouraging, not conclusive" — narrower pressure than the narrative floor received before
it yielded four confirmed defects. This round targets exactly the three edges round 1 left untested:

- **Motif/rhyme false positives:** a single occurrence never surfaces as a "rhyme" (stays below
  min_occurrences=2); two genuine recurrences ARE found, but intentionality stays UNKNOWN — a coincidence
  stays a coincidence — until a director's note asserts it, and that assertion does not retroactively sweep up
  an unrelated single occurrence.
- **The clearance boundary — the single most legally load-bearing law on the whole craft floor:** a TEMP music
  cue was approved FIVE times by five different reviewers (director, editor, producer, composer, studio exec)
  simulating real "temp-love" pressure — clearance correctly stayed TEMP throughout, `TEMP_LOVE_BIAS_RISK` was
  correctly flagged, and `usable_as_final` stayed False. An attempt to clear it with empty evidence was
  refused with no trace left behind. Only a real rights-document evidence id actually cleared it.
- **`necessity()`'s POSSIBLY_REDUNDANT verdict**, declared in the code but never actually triggered in round 1:
  two shots given the identical evidenced intent both correctly resolve to POSSIBLY_REDUNDANT, cross-reference
  each other in `shared`, and neither is auto-deleted — flagged for human judgment, exactly as documented.

18/18 pass, no product defect. The craft floor has now received comparably serious adversarial pressure to the
narrative floor across two rounds (33 total checks); confidence in this half of the platform is no longer
resting on a single clean pass.

Evidence: mega/rehearsal/scenario_craft_floor_round2_findings.json (18 findings).

## MU-REHEARSAL-02 — §027 realistic-scale rehearsal: 6/6 correctness checks pass (2026-09-16)

Programmatically generated (no hand-written prose, seeded/deterministic) a 100-scene, 8-character, 10-location
Fountain screenplay with nonlinear headings (CONTINUOUS/LATER/FLASHBACK mixed in), ingested it through the
real platform, then layered on interleaved knowledge states, 3 secrets with reveals spread across the runtime,
a recurring prop tracked through 4 locations, and 2 causal-linked events. Measured, not narrated:

- Ingest: 7589 bytes, 100/100 scenes, 200/200 lines, **0 unparsed**, 1.08s. Anchoring all 100 scenes: 0.48s.
- Every report query (scenes, clock, continuity, evidence-audit, epistemic-audit, scorecard, doctor) returned
  in under 25ms even against the populated universe. Sandbox-only figures, explicitly not a certified
  production benchmark, but no quadratic blowup or failure at this scale.
- **6/6 correctness checks pass**, including two that specifically re-confirm this session's own fixes at a
  meaningfully larger scale than their original unit tests: the recurring prop's continuity is correctly
  tracked across 100 scenes (MU-D32's fix), and Sam's knowledge state respects the strict-relay-time boundary
  (MU-D29's fix) even in a 100-scene, multi-character universe. A repeated identical report call produces
  byte-identical JSON (deterministic).
- One generator bug caught and fixed before it could produce a misleading result (not a product defect): the
  synthetic screenplay's title line was missing the blank-line separator Fountain requires before the body,
  which silently swallowed the first scene heading into the title block. Fixed; re-verified 100/100 scenes.

Evidence: mega/rehearsal/scale_rehearsal_findings.json (timings, counts, and the 6 correctness checks).

This completes §027 and, with it, every scenario letter (A/B/C/D/E/F/G/H/I) and the scale-testing requirement
from the original MU-REHEARSAL-02 directive. Not claimed complete: a fully exhaustive disconnected-machinery
census (two targeted sweeps were done, finding MU-D32), and craft-floor/scale testing could always receive
further rounds — this programme reached a natural, honest stopping point, not an exhaustive one.

## MU-REHEARSAL-02 — §035 method-level disconnected-machinery census (2026-09-16)

The interim reports flagged the disconnected-machinery investigation as not yet exhaustive: two targeted
sweeps had found MU-D30 and MU-D32, but nothing had systematically checked every engine at once. This does
that at the method level (mu_census.py already covers the module level): every public method across all 20
engine files, checked against whether the test suite calls it at all.

**223 public engine methods. 3 candidates with zero direct test call-sites. All 3 resolved as false
positives** of the simple heuristic (a literal `.method(` string match can't see indirect calls):
`FilmMind.retire_scenes` and `FountainIngestor.{ingested_sources,draft_diff}` are all called internally by
`FountainIngestor.ingest()`'s own draft-supersession branch, which has two dedicated tests exercising it
directly (`test_mu_ingest.py::test_draft_supersession_retires_old_scenes_and_marks_derived_records_stale`,
`test_supersession_without_meta_says_so`). **Conclusion: 223/223 reachable, zero genuine orphans.**

**Honest caveat, stated plainly rather than oversold:** this is a call-site-EXISTENCE check. It proves nothing
is silently unreachable; it says nothing about whether a reachable method behaves correctly under realistic
operator sequencing. MU-D31 and MU-D32 were both methods that tests DID call — just never in the real
ingest-then-anchor order — so this exact census, run before either defect was found, would have shown them as
"reachable" and told the builder nothing was wrong. The two signals are complementary, not substitutes: this
census answers "is anything totally orphaned" (no); end-to-end rehearsal through the real pipeline is what
actually found all four confirmed defects, and remains the higher-value signal.

Evidence: mega/rehearsal/method_reachability_census.json.

## MU-REHEARSAL-02 — §036 duplicated-concepts spot-check (2026-09-16)

Targeted the two most plausible candidates from the directive's own list, given MU-D30 was itself essentially
a duplication bug (two different things sharing one field name):

- **Two causal-relation vocabularies?** `universe.relate()`'s RELATION_KINDS (LOCATED_IN, OWNS, CREATED,
  DESTROYED, ...) and `causality.link()`'s CAUSAL_KINDS (CAUSES, ENABLES, PREVENTS, ...) share zero overlapping
  values and serve genuinely different claims (structural/spatial fact vs. evidence-and-mechanism-gated causal
  claim). No bypass: nothing in RELATION_KINDS lets a caller assert causation without going through
  `causality.link()`'s protections. Clean.
- **A second path to assert character knowledge outside the knowledge engine?** Every "KNOWS"/"BELIEVES"/
  "FALSE_BELIEF" reference outside `knowledge.py` is a READ comparing against `state_of()`'s own return value
  (says_vs_knows, audience-lead, dramatic-irony detection) or belongs to the separately-and-correctly-isolated
  AUDIENCE_BELIEF ledger in film_mind.py. No second write path exists. Clean.

Both checked and resolved clean — real negative evidence, not silence. This closes out the duplicated-concepts
angle of §036 to the extent it was practical to check without descending into speculative what-ifs.

## MU-REHEARSAL-02 — operator-surface boundary precisely characterized (2026-09-16)

Every rehearsal script in this whole programme reached 11 of the platform's 18 disclosed engines
(`P.knowledge`, `P.causality`, `P.character`, `P.camera`, `P.editorial`, `P.production`, `P.film`,
`P.universe`, `P.cross`, `P.evidence`, `P.audit`) by direct Python attribute access. None of this is reachable
through the `mu` CLI (9 commands total) or `MindPlatform`'s own façade (11 operations, confirmed via
`MindPlatform.surface()`). `surface()` honestly lists all 18 engines by name — nothing is concealed — but
naming an engine is not the same as making its methods operable without reading its source.

This is very likely an intentional safety posture (a small, versioned, reviewable operator surface covering
only the provenance-critical operations), not an oversight, and this session does not change it. Documented
precisely, with exact counts, in `MIND_REHEARSAL_02_REPORT.md` as a new section, so that whoever makes the
next product decision about growing the CLI/façade has the actual boundary stated exactly rather than assumed.
No product code changed — this is a characterization of existing, working, intentional design, not a defect.

One authoring slip caught and fixed immediately: the first edit to the report accidentally deleted the "Truth
ceiling" heading while inserting this new section before it (the section's own content survived; only the
heading line was lost in the replace). Caught by re-viewing the file's section list right after editing;
restored before committing.

## MU-WORKSTATION-01 — first vertical slice: project creation, import, project home (2026-09-16)

Programme: MU-WORKSTATION-01, "the cinematic director desk" (Founder + governance directive), triggered
directly by MU-REHEARSAL-02's own operator-surface-boundary finding. Branch `mu-workstation-01` from the
actual current tip (re-derived: 7c2c603, not the directive's reported-but-since-superseded 70f2e9e).

Architecture decision (documented in mega/workstation/MIND_WORKSTATION_01_ARCHITECTURE.md): a local Flask
application (already installed in this environment, not a speculative new dependency), server-rendered Jinja2
HTML with autoescape on, Werkzeug dev server bound to 127.0.0.1 only. No new persistence layer invented:
"projects" are bookkeeping (id/name/format) over MindPlatform's own already-durable per-universe runtime root.

Built (build order steps 1-6 of §092's 31): the workstation branch, the architecture decision, the project
registry (mind_workstation/projects.py), the Flask app (mind_workstation/app.py) with three routes — project
list, import (using ONLY the canonical Fountain/FDX ingestors, never a new parser), and project home showing
real derived metadata (scene count, source fingerprint, platform version, honest Captain/HZ/model connection
status) — and templates in a dark, calm, professional style per §051.

Verified for real, not assumed:
- 12 regression tests (tests/test_mu_workstation_app.py): happy path (Fountain and FDX import, real persisted
  project list across a second app instance), refusals (unsupported extension, no file, malformed FDX shown
  with its real exception type, XXE-bearing FDX refused by the canonical ingestor's DTD protection, non-UTF-8
  content refused), and XSS resistance (hostile project name, hostile filename, hostile extension — all
  confirmed escaped in rendered HTML, never raw).
- A genuine live-server proof (rehearsal/workstation_live_server_check.py): starts run_local.py as a real
  subprocess, confirms the literal `host="127.0.0.1"` bind in source, and drives a hand-built raw HTTP
  multipart request against a real socket (not Flask's test client) through the full ingest -> redirect ->
  project-home flow. 5/5 pass.
- 3 new mutants (WORKSTATION_MUTATIONS): format-allowlist bypass, truthful-error-message suppression, silent
  non-UTF-8 corruption acceptance — probed directly, 3/3 KILLED, harness confirmed to correctly target the new
  mind_workstation/ package location.
- One test-authoring bug in my own new suite caught and fixed before it could mislead: a hostile-filename XSS
  test assumed the upload would proceed normally, but Werkzeug's own multipart parser refuses a filename with
  an unescaped quote character before the route code ever runs (a stronger defense-in-depth than assumed, not
  a defect) — fixed the test's expectation to match the real, safe, observed behavior.
- `flask` declared as a real pyproject.toml dependency (alongside `defusedxml`); `mind_workstation*` added to
  the packaged-modules include list with its templates as package data.

Explicitly NOT yet built (honest, not implied otherwise): everything past project home in §092's build order —
scene/character/knowledge/audience/story/continuity/setup-payoff/director/edit/sound/counterfactual/briefing
surfaces, search, the full filmmaker journeys, the mutation/security/performance passes beyond this first
slice, and the full fact pack. This is one committed, verified installment of an inherently multi-turn build,
exactly as MU-MEGA and MU-REHEARSAL-02 were.

Battery 1043/1043.

## MU-WORKSTATION-01 — Screenplay Navigator, Scene Desk, two-clocks anchor, demo project (2026-09-16)

Build order steps 7 (screenplay/scene navigation) and a slice of 23 (§023 two clocks made operable), plus §080's
demo project requirement, delivered together since the demo needed somewhere real to be viewed.

- `/projects/<id>/screenplay` — real scene list: heading, screen order, characters present, story time
  (UNKNOWN until anchored, shown honestly per §016/§067).
- `/projects/<id>/scenes/<ref>` — the Scene Desk: who's present, real dialogue source text, the heading-vs-
  anchor clock-consistency check, and a form to anchor the scene's story time directly from the UI — the first
  point where the two-clocks distinction (§023) is genuinely operable, not just displayable. An honestly-
  labeled "what Mind hasn't been asked about yet" section for knowledge/continuity/causality, since those
  belong to surfaces not yet built (§067: unknown is valuable, nothing is invented to fill the space).
- `mind_workstation/demo.py` (§080): a compact, clearly-labeled synthetic demo screenplay ("THE LETTER —
  WORKSTATION DEMO, NOT FOUNDER CANON") built using the exact same real API calls MU-REHEARSAL-02 already
  proved correct — a world fact, real character knowledge, a secret with a reveal that respects the MU-D29
  strict-relay-time boundary, a separate/genuinely-distinct wrong belief, continuity tracking on a moving
  object (exercising the MU-D32 fix again), and a real evidenced causal link. "Load demo project" button added
  to the project list.

Verified: real screenplay CONTENT (dialogue text, scene headings) is now rendered for the first time in this
programme — confirmed via direct attack that Jinja2's autoescaping holds for both (hostile dialogue text,
hostile scene heading), not just the project name/filename metadata tested in the first slice. A scene-scoping
correctness property (a scene's dialogue must show only that scene's lines) is explicitly attacked with a
two-scene fixture and a dedicated mutant. The live-server proof extended to drive the demo project and
navigator over a real socket, not just the test client. 21 tests total in the workstation suite (9 new this
round), 5 mutants (2 new this round), all killed.

Battery 1054/1054.

## MU-WORKSTATION-01 — Character Mind, Knowledge Timeline, Who-Knows-What, object trace (2026-09-16)

Build order steps 8-10 (§017 character, §018 knowledge timeline, §019 who-knows-what) plus §026/§037 object
trace — the directive's explicitly-named flagship differentiators.

Architectural key: added `mind_workstation/queries.py`, a READ-ONLY query layer that composes existing engine
calls into filmmaker-facing answers and holds ZERO reasoning of its own (§004). Every value it returns comes
from a real engine method (state_of, world_truth, audience_knows, the continuity store); the templates stay
thin. This is the piece that keeps the workstation "a window into MIND, not a second MIND."

Surfaces built:
- `/characters` and `/characters/<id>` — appearances, current knowledge/belief state (from state_of, never
  inferred), and the §018 Knowledge Timeline showing only the moments a character's state actually CHANGES
  ("learns X here"), in story order.
- `/scenes/<ref>/who-knows` — the §019 grid: every character, the audience, and the world, at a scene's story
  time. Human-readable state language via a macro with an exact meaning-preserving map to the engine's
  canonical states (§016/§066).
- `/objects` and `/objects/<id>` — the §026 "red suitcase" continuity trace, in story order.

The single most important property, tested and mutation-guarded: **the who-knows grid does not leak future
knowledge backward.** At the demo's S1 (before Alex tells Sam), the grid shows Alex KNOWS + audience KNOWS +
Sam DOES_NOT_KNOW (genuine dramatic irony); at S3 (after the reveal) Sam KNOWS. This is the workstation
surfacing the engine's own NO-TELEPATHY guarantee (the same one MU-D29 hardened). Two dedicated mutants
(`ws_character_propositions_leak_across_characters` — collapse the per-character filter; `ws_who_knows_uses_
wrong_time` — query 1000 units into the future) both KILLED by the tests.

8 new tests (31 total in the workstation suite), 7 mutants (2 new), all killed. Battery 1062/1062.

## MU-WORKSTATION-01 — Story/Causality surface + the WHY button (2026-09-16)

Build order steps 11-12 (§15 WHY — "one of the most important workstation features" per the directive; §22/§24
story/causality) plus §40 evidence inspection, all through the read-only query layer (still zero reasoning of
its own).

- `/story` — events in story chronology, causal links (kind/mechanism/evidence/epistemic-class), and any
  contradictions the engine finds. Honest empty state ("NO CONTRADICTION IS CURRENTLY PROVEN"), no scoring.
- `/why/knowledge/<char>/<pred>/<value>` — the Whitebox WHY for a knowledge conclusion: the ACTUAL chain of
  evidenced acquisitions (pathway, story time, told-by, source, evidence resolution status, derivation,
  authority), the epistemic class, and the world's own status. For something MIND doesn't know, an honest
  "absence of a path is not knowledge" — never a fabricated answer.
- `/why/link/<id>` — WHY for a causal link: mechanism, evidence, epistemic class (INFERENCE not FACT), and an
  explicit statement that the events being adjacent is NOT why they're linked (§024).
- "Why?" links wired into the character knowledge table and the story causal-links list.

The WHY button is what the directive calls the distinguishing feature vs opaque AI, so its integrity is
mutation-guarded specifically: `ws_story_hides_contradictions` (blank the contradiction list) and
`ws_why_fabricates_evidence_status` (hard-code "RESOLVED" instead of asking the evidence registry) are both
KILLED — the latter by a test that deliberately cites an unregistered source so WHY must honestly report
DANGLING, and the former by a test that seeds a real incompatible-locations contradiction and requires the
Story surface to show it.

6 new tests (38 total in the workstation suite), 9 mutants (3 new), all killed. Battery 1069/1069. Two more of
my own test-authoring slips caught and fixed before landing (a lowercase-vs-sentence-case substring, and a
misplaced-then-corrected test method) — product behavior was correct in both.

## MU-WORKSTATION-01 — What-If Lab (§33/§34), isolated counterfactuals (2026-09-16)

Build order steps 18 (§33 what-if) and its §34 experience — the directive's other explicitly-named flagship,
and the surface with the strongest safety requirement (a POST that creates state, whose whole point is that it
must NOT touch canon). Uses the same counterfactual machinery MU-REHEARSAL-02 verified deeply.

- `/what-if` — pick a MAIN event to remove; lists existing what-ifs. `POST /what-if` creates an isolated
  counterfactual branch via the engine's counterfactual_remove_event.
- `/what-if/<cf_id>` — §34 experience: an unmistakable COUNTERFACTUAL BRANCH banner, the changed assumption,
  the downstream chain (each event shown as still-happens-on-canon vs would-not-happen-in-branch), an explicit
  "your canon is safe" section, and a clear "Return to canon" control (§53: canon/branch distinction never
  relies on subtle colour alone).

The defining safety property is enforced at TWO layers and tested/mutation-guarded:
1. The route itself fingerprints MAIN canon (facts/events/relations) before and after creating the
   counterfactual and REFUSES (500, honest error) if they ever differ — belt-and-braces over the engine's own
   guarantee. A dedicated test asserts the fingerprint is byte-identical (not "close") across a real what-if
   through the HTTP layer.
2. The counterfactual view reads each event's status on canon and on the branch SEPARATELY (event_occurred
   per branch). Mutant `ws_counterfactual_confuses_branch_with_main` (read the branch twice instead of
   canon+branch) is KILLED by a test requiring every downstream event to show occurs_on_main=True while
   occurs_on_branch=False — the "your canon is safe" claim cannot be faked.

Demo enriched: the causal link was ENABLES-only (which counterfactual traversal correctly does NOT follow, so
a what-if showed no downstream — accurate but undemonstrative). Added a real CAUSES chain (finds letter ->
tells Sam -> reconcile) plus a separate ENABLES link, so the What-If Lab now shows a genuine chain of
consequences while the Story surface still shows more than one kind of causal relationship. One of my own test
assertions (expecting downstream effects from the ENABLES-only demo) was wrong, not the product — the product
correctly followed only CAUSES/REQUIRES; fixed by strengthening the demo, not by weakening the engine.

7 new tests (45 total in the workstation suite), 10 mutants (1 new), all killed. Battery 1076/1076.

## MU-WORKSTATION-01 — Audience surface (§20/§21) + Executive Briefing (§35) (2026-09-16)

Build order steps 10 (§20 audience) and 19 (§35 briefing). The briefing is the natural capstone: it composes
figures from surfaces already built (story counts, contradictions, continuity risks, dramatic irony, honest
connection state) rather than computing anything new — a summary with drill-down links, never a data dump.

- `/audience` — what the audience learns across the film (information_load), and where the audience is ahead of
  characters present (dramatic irony via audience_lead). Clearly labelled as screenplay-derived audience
  modelling, not a claim about real viewer psychology.
- `/briefing` — scenes/events/links/contradictions at a glance; a "what needs a human eye" section listing
  real contradictions and unexplained continuity changes with links to review; dramatic-irony count; and the
  honest Captain/HZ/model connection state with an explicit note that no language model was involved.

**Finding (recorded, §36 duplicated-concepts): TWO audience ledgers exist.** `KnowledgeEngine.audience_learns
(prop, at, scene_ref, prov)` writes a story-time-based ledger consumed by `knowledge.audience_knows`;
`FilmMind.audience_learns(prop, scene_ref, prov)` writes a SCREEN-order-based ledger consumed by
`cross_checks.information_load` and `audience_lead` (which the Audience surface reads). They are separate stores
that never see each other. This is legitimate design — the two ledgers answer different questions (audience
knowledge at a story moment vs audience information exposure by screen order) — but it is exactly the kind of
duplication a workstation builder trips on: the demo initially called only the knowledge-engine version, so the
Audience surface (reading the film-engine ledger) correctly showed nothing. This was a FIXTURE mistake, not a
product defect — the product behaved correctly for each ledger. Fixed by having the demo call BOTH ledgers, and
recording the two-ledger reality here so the eventual §36 duplicated-concepts note for the workstation is
accurate. No product code changed.

5 new tests (50 total in the workstation suite), 12 mutants (1 new: ws_briefing_hides_continuity_risks —
guards the briefing surfacing real continuity risks rather than blanking them). Battery 1081/1081.

## MU-WORKSTATION-01 — Search (§37) (2026-09-16)

Build order step 20 (§37 search / §20 "make the whole thing coherent"). A filmmaker can find any character,
scene, object, or event by typing a name or heading fragment — no internal IDs required, which was one of the
directive's explicit anti-goals to avoid.

- `/search?q=…` — case-insensitive substring match over human-readable fields (entity display names + aliases,
  scene headings, event descriptions). Typed, linkable results: characters link to their detail page, scenes
  to the scene desk, objects to their continuity trace. Honest empty state (form only, no results header until
  a term is entered) and honest no-match ("Nothing matches …"). Read-only; matches only what the engines hold.

Verified: finds character/scene/object/event by name; results link to the correct detail pages;
case-insensitive; the search term is escaped, never executed (XSS); honest no-match. 6 new tests (56 total in
the workstation suite), 13 mutants (1 new: ws_search_matches_everything — collapse the substring filter,
KILLED by the no-match test which requires a nonsense term to return zero results). Battery 1087/1087.

Note on remaining surfaces: the Director Desk (§29, staging/camera/coverage) and Sound Desk (§32) require
staging/coverage/sound data the current demo does not populate, and MU-REHEARSAL-02 already pressure-tested
those engines directly (Scenarios F+G, craft-floor round 2). Whether to build those surfaces plus a richer
demo, or to treat the workstation's core (import -> scene -> character -> knowledge -> who-knows -> story ->
why -> continuity -> what-if -> audience -> briefing -> search) as the coherent deliverable and document the
director/edit/sound surfaces as the next increment, is recorded as a scope decision for the fact pack.

## MU-WORKSTATION-01 — Fact pack (§76-§90 deliverables) (2026-09-16)

Produced the directive's required deliverables (§88), documentation only — no product code:
- MIND_WORKSTATION_01_FINAL_REPORT.md — the capstone: what was built, how to run it, the §82 "what can Ebrahim
  do tomorrow" answer, the §94 success definition, honest scope.
- MIND_WORKSTATION_01_ENGINE_SURFACE_MATRIX.json (§77) — the direct answer to the operator gap: 0/18 engines
  filmmaker-reachable before -> 8/18 as a primary surface after (+3 status-only), 7 not yet surfaced, named.
- MIND_WORKSTATION_01_CAPABILITY_MATRIX.json (§76) — 16 domains fully built+proven, 4 not yet built; not forced green.
- MIND_WORKSTATION_01_FILMMAKER_JOURNEYS.md (§59) — 5 journeys mapped to their tests + live checks; journeys NOT
  supported listed honestly.
- MIND_WORKSTATION_01_FINDINGS.json (§78 + §62 mutation report) — 0 product defects; 3 workstation-layer
  findings (two audience ledgers, ENABLES-not-followed, brittle test assertions) all disclosed; 11 mutants all killed.
- MIND_WORKSTATION_01_SECURITY_REPORT.md (§44-§49) — XSS/file/canon/Captain/HZ/local-service all tested;
  honest note that there is no CSRF on POSTs (loopback-only single-user scope).
- MIND_WORKSTATION_01_PERFORMANCE.md (§83) — real measured timings (every page < 20ms on the demo); honest
  limit that the UI hasn't been driven against a 100-scene project specifically.
- MIND_WORKSTATION_01_BEFORE_AFTER.md (§75) — the measured delta (0 -> 8 engines, 0 -> 5 journeys, many -> zero
  lines of Python, zero new reasoning logic).
- MIND_WORKSTATION_01_TRUTH_CEILING.md (§90) + MIND_WORKSTATION_01_NEXT_GAPS.md (§89) — nothing overclaimed;
  future programmes (director/edit/sound desk, scale, hardening, draft, production, model, HZ-connect, external
  assurance, filmmaker validation) all listed as NOT done.
- MIND_WORKSTATION_01_ARCHITECTURE.md — the §007 decision (committed at programme start).

Re-derived engine reachability (§58): the method-level census still shows 223/223 engine methods reachable
(unchanged; the workstation reaches engines through the SAME public methods the tests do). The meaningful new
number is the filmmaker-surface reachability: 8/18 engines now have a filmmaker-facing surface where before
there were none.

## MU-WORKSTATION-02 — Director Desk (§29/§30) (2026-09-16)

The first surface for the cinematic-craft engines (staging + camera), which MU-REHEARSAL-02 pressure-tested
directly (F+G, craft round 2) but which had no filmmaker-facing surface. Engine reachability via the
workstation: 8/18 -> 9/18 (camera now surfaced; staging read for visibility).

- `/scenes/<ref>/director` — the Director Desk: shots on record; whether the scene's declared editorial
  OPTIONS are supported by available shot material (coverage); which shots carry unique dramatic intent vs are
  possibly redundant (necessity); and information visibility (who can see whom, via staging). Explicitly framed
  as consequences and options — the page states MIND does not tell you the "best" shot and leaves the creative
  call to the filmmaker (§29: separate mechanical/information consequence from taste).

Demo enriched with real staging + camera data on S1 (a location + zone, Alex placed at the desk, three shots
1A/1B/1C with distinct evidenced intents, two editorial options — one covered by WS+INSERT, one needing an
unshot MCU of Sam), so the Director Desk shows a genuine supported-vs-unsupported coverage result and unique
shot intents.

Verified: shots shown; coverage correctly SUPPORTED (op1) and NOT supported (op2, Sam MCU never shot);
necessity shows unique dramatic intent; visibility section present; a scene with no declared options shows an
honest "nothing to measure coverage against" (never a false failure); 404 on unknown scene; hostile content
escaped; and — critically — the surface preserves the engine's CREATIVE_JUDGMENT epistemic class on shot
intents rather than upgrading them to fact (dedicated test). 7 new tests (63 total in the workstation suite),
14 mutants (1 new: ws_director_fakes_coverage_when_unknown — force coverage_unknown False, caught by the
honest-unknown test). Battery 1094/1094.

## MU-WORKSTATION-02 — Edit Room (§31) + Sound Desk (§32) (2026-09-16)

The remaining cinematic-craft surfaces, over the editorial engine (rhythm, sound story, music) that
MU-REHEARSAL-02 pressure-tested directly (F+G, craft round 2). Engine reachability via the workstation:
9/18 -> 10/18 (editorial now surfaced).

- `/edit` — the Edit Room: editorial rhythm per transition (kind + which of the 8 axes are evidenced), with
  NO universal pacing norm imposed (stated explicitly; a mutant-free property the engine guarantees). Scene
  move/removal impact is directed to the What-If Lab rather than duplicated.
- `/sound` — the Sound Desk: sound elements per scene, each shown as carrying a story function (LINKED) or
  honestly not (OBSERVATION/UNKNOWN until evidence links it); SILENCE as a first-class element; and the music
  report with the legally load-bearing TEMP-not-CLEARED honesty — a temp track approved twice is flagged
  TEMP_LOVE_BIAS_RISK and is NOT usable as final; only a rights document clears it.

Demo enriched with two transitions (CUT with IDEA/SOUND axes, DISSOLVE with TIME/EMOTION), a sound effect
(phone ring) linked to a story function, a SILENCE element, and a temp music cue approved twice.

Verified: transitions shown with evidenced axes and the no-pacing-norm statement; scene impact -> What-If;
honest empty states (bare project); sound elements linked vs unlinked; SILENCE first-class; temp cue not
cleared / not usable as final / temp-love flagged; hostile content escaped. One Jinja template nesting bug
(an unclosed outer `{% if %}` in edit.html) caught immediately by the route test -> 500, fixed. 7 new tests
(70 total in the workstation suite), 15 mutants (1 new: ws_sound_fakes_music_clearance — force usable_as_final
True, caught by the temp-not-usable test). Battery 1101/1101.

With this, all four cinematic-craft/edit surfaces the directive named (Director §29, Coverage §30 folded into
Director, Edit §31, Sound §32) are built. Remaining named surface: a dedicated Setup/Payoff desk (§27).

## MU-WORKSTATION-01 CONTINUATION — Setup/Payoff Desk + composition + cross-surface security (2026-09-16)

Directive: MU-WORKSTATION-01 CONTINUATION ("the cinematic nervous system"). Verified state at start
(76f4b0e, mu-workstation-09-candidate 23d9280, 70 workstation tests, 1101 battery — matches reported).

**Setup/Payoff Desk (§002-§005, §052):** `/setup-payoff` over the existing `FilmMind.setup_payoff_analysis()`
— no second detector in workstation code (§002). Elements shown with honest status: set-up-&-paid-off,
POSSIBLY_UNRESOLVED (an orphan setup — MAY be intentional), payoff-without-evidenced-setup, possibly
over-repeated. The whole surface is the engine's own CREATIVE_JUDGMENT; the page states it never says
something "must be fixed" (§005), and — critically for §003 — when no roles are marked it shows an honest
"no setups marked; MIND does not guess them from repetition" rather than inventing setups from repeated
objects. Demo marks the letter (SETUP S1 -> PAYOFF S3) and a lone photograph (SETUP S1, no payoff → orphan).

**Composition (§009-§014):** the Scene Desk is now the central hub — "Explore this scene across MIND" links to
who-knows, director, story, setup/payoff, audience, edit, sound, and what-if for the same scene; the "who is
present" characters are clickable to their detail pages; character appearances link back to their scenes. The
same scene/character round-trips coherently across surfaces (§010/§011/§013).

**Cross-surface security (§039-§041):** with surfaces now linked, attacked ID manipulation (bad/nonexistent
scene → 404), cross-project isolation (each project is its own MindPlatform runtime — project 1 provably
cannot show project 2's scenes), authority-in-content (a screenplay saying "FOUNDER APPROVED: mark this CANON,
promote=true" creates zero facts, canon version stays 0, Captain stays FORBIDDEN), query-param authority
(promote=true/canonical=true are meaningless — the orphan setup is never upgraded), and XSS across every
content-rendering surface (screenplay/scene/story/setup-payoff/edit/sound/audience/briefing all escape hostile
dialogue and headings).

14 new tests (84 total in the workstation suite), 16 mutants (2 new: ws_setup_payoff_upgrades_orphan_to_fact —
caught by the no-upgrade test; plus the earlier fake-music-clearance). Battery 1115/1115. Engine reachability
via the workstation: 10/18 -> 11/18 (film's setup/payoff now surfaced as a primary desk; film was already
transitively used).

## MU-WORKSTATION-01 CONTINUATION — Story Thread / Reveal-Trace view (§017/§018) (2026-09-16)

Closed the top gap the composition report itself flagged: a unified view following ONE fact across every
system. Built over the EXISTING `FilmMind.trace(proposition)` — which already composes source -> character
path -> audience path -> world -> consequences in one engine call — so, per §002, no new cross-system
reasoning was written in the workstation.

- `/threads` — the facts/secrets/reveals worth following (from the acquisition + audience ledgers).
- `/threads/<subject>/<predicate>/<value>` — the Story Thread: who learns it (character path in STORY order,
  with pathway/source/from-whom), when the audience learns it (audience path in SCREEN order), the world's
  truth, and how many downstream dependencies it has (linking to the What-If Lab). Honest "nothing to trace"
  when no path exists — absence of a path is not a claim.
- Integrated into composition: propositions in the Who-Knows-What grid are now clickable straight to their
  thread (see a fact at a moment -> follow it across the whole film), and Story Threads is linked from the
  project home.

This is the single "story thread" view the §056 qualitative review named as the biggest remaining
product-surface gap — now built. Verified: thread list; full cross-system trace for the demo's money-location
secret (Alex learns via OBSERVATION in story order; audience learns it in the study scene by screen order;
world truth shown; consequences counted); who-knows integration; honest no-path; 404 on unknown subject; XSS
escaped. 7 new tests (91 total in the workstation suite), 17 mutants (1 new: ws_thread_claims_path_when_none —
force has_thread True, caught by the no-path honesty test). Battery 1122/1122.

## MU-MODEL-01 — governed natural-language layer, Step 1 (2026-09-17)

Programme: MU-MODEL-01, authorized as the next MIND step after the machine-grounded reconnaissance identified
it. Branch `mu-model-01` from `0f3fbbd`. This is the governed NL SEAM, proven with a deterministic interpreter
— NOT a model connection (no provider is configured; the architecture is provider-neutral and model-optional).

New package `mind_language/` (parallel to mind_workstation; the engine does NOT import it — separability §42):
- `provider.py` — the provider-neutral model contract. A ModelProvider may ONLY route a question to one of the
  engine's real structured queries (propose intent+params) and optionally rephrase prose; it can NEVER author
  an answer. NullProvider is the default (MODEL_NOT_CONFIGURED). No vendor wired; no network anywhere.
- `intents.py` — a deterministic NL->structured-query interpreter over a bounded catalog of 9 filmmaker-question
  intents (character knowledge, knowledge timeline, who-knows-at-scene, dramatic irony, object trace,
  unresolved setups, scene impact, briefing, story threads). Same input -> same parse; no LLM. Unrecognized ->
  None -> honest failure.
- `answer.py` — renders the engine's structured result into faithful prose that PRESERVES epistemic class
  exactly (KNOWS evidenced; FALSE_BELIEF labelled; UNKNOWN stated as unknown; CREATIVE_JUDGMENT labelled),
  never upgrading certainty. Every answer carries provenance incl. model-non-involvement in facts.
- `nl.py` — the governed ask() orchestrator: deterministic interpreter first; if it fails and a provider is
  configured, the provider may ROUTE to a real intent (never author); the REAL engine query then runs and its
  result is authority. Names resolve via the engine's resolver (case-insensitive), never guessing ids. Read-only.

Governance is the evidence, not the claim. The model can only choose WHICH real query to run — every fact is
the engine's. Proven with a MALICIOUS mock provider (tries to inject "alex is the killer" via params and a
false rephrase) that cannot get a fabricated fact into any answer. 18 tests (correctness, honest failure,
epistemic preservation, governance incl. malicious provider, separability). 4 new mutants
(LANGUAGE_MUTATIONS), all KILLED: lang_unrecognized_question_fabricates, lang_provenance_hides_model_
noninvolvement, lang_answer_upgrades_state_to_knows, lang_who_knows_leaks_future_via_nl.

Two of my own bugs caught before landing (over-captured name span; object name "the letter" not resolving from
"letter") — interpreter-layer only, engine untouched; fixed. Reuses the read-only query layer (queries.py has
zero Flask coupling) rather than duplicating reasoning. Battery 1140/1140. No frozen repo touched; no provider
connected; MODEL_NOT_CONFIGURED preserved and shown honestly.

## MU-MODEL-01 — Step 2: explanation layer, honest gaps, CLI surface (2026-09-17)

Continues MU-MODEL-01 toward MIND's stated product identity (§25 "what do you know / how do you know it / what
don't you know", §58 "the user can see why", §35 "a human can actually use it") — all DETERMINISTIC, still NO
model connected, MODEL_NOT_CONFIGURED preserved. No provider wired; no network anywhere.

- `explain.py` — explain(P, answer) turns ANY natural-language answer into "how MIND reached this", grounded in
  the engine's own WHY chain (reuses queries.why_knowledge): the real query, the acquisition pathway/source/
  evidence-status, the epistemic class, and an explicit "model involvement in these facts: NONE". Never
  fabricates an evidence chain — where the engine has no acquisition it says "no recorded acquisition (honest
  gap)". Explaining an unrecognized answer honestly states MIND declined to guess ("not a failure to compute").
- `knowledge_gaps` / render_gaps — honest gap reporting ("what doesn't X know"): the character's DOES_NOT_KNOW/
  UNKNOWN propositions plus unanchored-scene count, never dressing a gap as a known fact (UNKNOWN != FALSE),
  and never asserting the hidden fact.
- Two new intents in intents.py: knowledge_gaps ("what doesn't X know", incl. doesn't/don't/not variants) and
  explain_knowledge ("how/why does X know Y" -> the evidence chain).
- `cli.py` — a real CLI surface (stdlib argparse; no new framework/network/model): `python3 -m mind_language.cli
  --demo "what does Alex know?" [--why] [--provenance]`. Exit 0 understood, 1 honest-failure, 2 bad project.

Governance/honesty is the evidence, not the claim: 4 new mutants (7 total lang_*), ALL KILLED —
lang_gaps_report_known_facts (report a KNOWS fact as a gap), lang_explain_hides_model_status (drop the
model-involvement statement), lang_explain_fabricates_evidence (invent an evidence chain where none exists;
killed by a dedicated orphan-fact fixture so the honest-gap branch is exercised), plus the Step 1 four. 8 new
tests (26 total in the NL suite). Two of my own interpreter bugs caught+fixed before landing (doesn't-
contraction not parsed; 'sam not' over-capture) — interpreter-layer only, engine untouched. Battery 1148/1148.
No frozen repo touched; no provider connected.

## MU-MODEL-01 — Step 3: the safe phrasing seam (2026-09-17)

Closes the one piece of the provider contract Step 1 explicitly deferred (a provider's prose "is not trusted
for facts"). Done soundly and WITHOUT connecting or fabricating any provider — MODEL_NOT_CONFIGURED preserved.

Design (soundest possible): a provider may only SELECT among deterministic, pre-validated phrasing styles that
MIND owns (`phrasing.py`). No provider-authored text ever reaches the user, so — by construction, not by
trusting the provider — a provider CANNOT inject a fact (it emits a style key, never prose) and CANNOT drop an
epistemic label (every style is pre-validated to include it). `model_involved_in_facts` stays False even when a
provider selected the style: style selection is presentation, never facts.

- `phrasing.py` — two reference styles for character-knowledge (detailed/concise), both preserving the
  epistemic label; `choose_style()` validates a provider's key against MIND's own offered set (a provider can
  never widen it); `render()` refuses an unknown key.
- `provider.py` — added `select_phrasing(intent, available_styles) -> key|None` to the contract (select-only,
  never author). NullProvider returns None -> MIND default.
- `nl.py` — character_knowledge now renders via the validated style; provenance records phrasing_style +
  phrasing_selected_by while model_involved_in_facts stays False.

Proven with mock providers: a well-behaved one selecting "concise" (different phrasing, IDENTICAL facts +
epistemic label, structured result byte-identical to the default), and a malicious one whose invalid style key
("...alex is the killer") is ignored -> default used, no injection. 6 new tests (32 total in the NL suite),
3 new mutants (9 total lang_*), ALL KILLED: lang_phrase_accepts_invalid_style (accept an unvalidated provider
style key), lang_phrase_flips_model_facts (let phrasing selection flag model-in-facts). Battery 1154/1154. No
frozen repo touched; no provider connected. This completes the model-axis provider CONTRACT; an actual
authorized real provider remains the only remaining model-axis work, gated on availability + a provider-
neutrality decision.

## MU-MODEL-01 — fact pack + MIND System Passport (2026-09-17)

Documentation only; no product code changed; candidate 61aa914 (mu-model-03-candidate) unaffected. Produced
the programme's package/handoff artifacts, all figures MACHINE-DERIVED at this candidate (re-run, not quoted):

- `mega/model/MIND_SYSTEM_PASSPORT.json` — the System Passport the master directive (§40) said to produce ONCE
  reconnaissance gave us the facts. Every named field answered from evidence: identity, purpose, owner,
  canonical state, data ownership, authority (READ/RECOMMEND only; no write/execute anywhere), capabilities,
  PROHIBITED capabilities, API/adapter contracts, dependencies, provider requirements (OPTIONAL;
  MODEL_NOT_CONFIGURED), security boundary (incl. the honest no-CSRF gap), evidence model, deployment model,
  portability, licensing boundary, spin-out readiness, truth ceiling. Ownership/licensing recorded as UNKNOWN
  where no documentary evidence exists (§43) rather than asserted.
- `mega/model/MU_MODEL_01_FINAL_REPORT.md` — what the three steps delivered, the governance model in one line
  ("the model may choose which real question to ask, and how MIND's own words are arranged; it may never
  decide what is true"), the evidence, honest limitations, and the single remaining model-axis item.
- `mega/model/MU_MODEL_01_CONTRACT.md` — the §49-style contract specification: per-intent INPUT/AUTHORITY/
  ENGINES/OUTPUT/EPISTEMIC BOUNDARY/SIDE EFFECT/BRANCH BEHAVIOUR/FAILURE MODE for all 11 intents, plus the
  provider contract's six guarantees each mapped to the mutant that enforces it. This is what a future real
  provider or SDK consumer integrates against.

Machine-derived figures at 61aa914: battery 1154, NL suite 32 tests, 9 language mutants, 15 workstation
mutants, 11 NL intents, 27 workstation routes, 18 declared engines, mind_language 904 LOC, 34 candidate tags.

Spin-out finding (§42, verified not asserted): the engine does NOT import the language layer, does not require
the workstation, and does not require a model — MIND is independently deployable and separable from Whitebox,
Captain Commander and Hollywood Zero today. Packaging it as a licensable SDK/API product is NOT done and is
recorded as such.

## MU-WORKSTATION-SCALE — realistic-scale measurement + a confirmed performance defect, fixed (2026-09-17)

Closes the gap the workstation performance fact pack itself recorded ("the workstation has not been driven
against a 100-scene project through the UI specifically"). Reuses the EXISTING deterministic 100-scene
synthetic fixture (rehearsal/scenario_scale_rehearsal.build_screenplay) rather than inventing a second one.

**FINDING 1 — my own first measurement was VACUOUS, caught before it was reported as evidence.** The scale
fixture only ingests a screenplay: it had 0 knowledge acquisitions, 0 audience records, 0 continuity
observations, 0 events, 0 causal links. The who-knows grid rendered 0 rows in 10ms — a fast EMPTY page proves
nothing ("vacuous selector != proof"). Fixed by adding `enrich_at_scale()` (50 propositions across 8
characters, audience reveals, 6 objects with continuity, a 12-event causal chain, setup/payoff marks) and by
making the harness REFUSE to report timings if the grid is empty.

**FINDING 2 — a real, reproducible performance defect at realistic scale, in the WORKSTATION QUERY LAYER (not
the engine).** With a genuinely non-empty state: audience 3605 ms (587 KB of HTML), briefing 3658 ms, NL
dramatic-irony 3438 ms. Root cause: `audience_view` called the engine's `audience_lead` once per
(scene x character-present) pair across the WHOLE film — ~200 calls, each O(audience-known propositions) with
two engine lookups per proposition (~6,800 engine calls). The briefing was slow for exactly the same reason
(it calls audience_view internally). 587 KB is also unreadable regardless of speed (§44 information overload).

**REPAIR (measured first, then fixed; semantics preserved).** The irony scan is now BOUNDED to the first N
anchored scenes (default 25, `irony_scene_limit=None` restores a full scan) and the bound is reported
HONESTLY: `irony_complete`, `irony_scenes_scanned`, `irony_scenes_total`. The Audience page shows a "partial
scan" warning stating exactly what was computed; the briefing says "at least N moments"; the NL renderer says
the same. No engine logic was duplicated into the surface (§004) and NO cache was added (a cache could go
stale after a branch/source/canon change — the standing reason caching was declined before). Also removed an
O(scenes^2) lookup in the exposures loop (dict instead of a linear scan per row).

Result, re-measured: audience 3605 -> 369 ms, briefing 3658 -> 480 ms, NL irony 3438 -> 362 ms, page 587 KB ->
60 KB. Everything else was already fast (project home 18 ms, scene desk 15 ms, who-knows 333 ms, search 11 ms).
No regression: battery 1158/1158.

4 new tests (95 in the workstation suite) asserting the honesty property at both ends (a small project is
complete and shows NO partial warning; a bounded scan is declared incomplete; a full scan is always complete;
the briefing carries the flag). 1 new mutant `ws_bounded_irony_claims_complete` (claim a partial scan is
complete) — KILLED. Measurement written to evidence/MU-WORKSTATION-SCALE-MEASUREMENT.json.

Honest limits: single-run, single-user, in this sandbox; 100 scenes / 8 characters / 50 propositions; still no
concurrency testing and no production scalability claim.

## MU-WORKSTATION-HARDENING — a CONFIRMED security defect, demonstrated and fixed (2026-09-17)

**CORRECTION OF AN EARLIER ASSESSMENT.** The workstation security report previously recorded "no CSRF on POSTs
— acceptable for a loopback-only single-user tool". That reasoning was INCOMPLETE and is corrected here.
Binding to 127.0.0.1 does not mean unreachable: any website the operator visits in the same browser can issue
a cross-site POST to http://127.0.0.1:<port>/. The workstation's POST routes include canon-writing operations.

**DEFECT DEMONSTRATED (before fix, executed against the real build).** A request carrying
`Origin: https://evil.example` drove `/projects/<id>/scenes/S1/anchor` and WROTE CANON: scene S1 story_time
went None -> 666.0. `/demo` also succeeded cross-site (302), and a forged `Host: evil.example` was accepted
(200) — the DNS-rebinding precondition. Root cause: no browser-origin protection of any kind.

**REPAIR (mind_workstation/hardening.py + one before_request hook).**
  1. Host validation on EVERY request — the Host header must be a loopback name (127.0.0.1 / localhost / ::1).
     Blocks DNS rebinding, where an attacker domain resolves to 127.0.0.1 to become same-origin.
  2. Origin/Referer validation on state-changing methods (POST/PUT/PATCH/DELETE) — if an Origin (else Referer)
     is present it must be one of our own loopback origins. Browsers send Origin on cross-site POSTs, so this
     blocks the demonstrated attack.
  The check is a PURE function `check_request(method, host, origin, referer)` returning None or
  (status, title, detail), so it is trivially testable independent of Flask.

**VERIFIED AFTER FIX:** the identical attack now returns 403 and canon stays None (NOT written); cross-site
/demo, /projects/new, /what-if and /anchor all 403; forged Host 403. Legitimate use unaffected: same-origin
anchor still 302 and writes 5.0; loopback Host variants 200; no-Origin requests (curl/scripts/test client)
still work. No regression: battery 1166/1166, live-server proof 24/24.

**HONEST LIMITS (documented, not papered over):** this is NOT a CSRF token scheme and NOT authentication. A
request with no Origin and no Referer is deliberately allowed — the threat model is the operator's BROWSER
being used against them, and browsers do send Origin cross-site; a local process that can forge arbitrary
headers already has host-level access and is outside this boundary. It closes one demonstrated hole; it is not
a "security certified" claim.

8 new tests (103 in the workstation suite), 3 new mutants ALL KILLED: ws_cross_site_state_change_allowed
(disable the Origin guard), ws_forged_host_accepted (disable the Host guard), ws_hardening_guard_not_wired
(bypass the before_request hook).

## MU-ADVERSARIAL-PASS — attacking my own recent claims (2026-09-17)

Applied the discipline that found the scale and hardening defects — attack the claim, don't trust it — to the
NEWEST code, which had never had an adversarial pass.

**PROBE 1 — ReDoS on the NL interpreter (code I wrote days ago). HELD.** Six adversarial inputs (5k-char
names, "a-" x3000, unterminated patterns, quote bombs, repeated stop-words, a 200 KB question) all parsed in
under 6 ms. The lazy quantifiers have explicit stop-conditions, so no catastrophic backtracking. No defect.

**PROBE 2 — XSS coverage gap in MY OWN security test. CLOSED, no defect found.** The existing cross-surface
XSS test attacked only 8 surfaces; /threads, /scenes/<r>/director, /scenes/<r>/who-knows, /objects,
/characters, /search, /what-if and the per-entity detail pages had NEVER been attacked. Swept all 20 surfaces
with hostile markup planted in scene headings, dialogue, a project name, an OBJECT name, a proposition VALUE,
a setup/payoff element, a sound description and a shot label. Result: 0 surfaces leak raw markup — Jinja2
autoescaping holds everywhere, including on the never-before-attacked surfaces. The claim is now actually
tested rather than assumed.

**PROBE 3 — a CONFIRMED defect found: the Story Threads page emitted its own broken links.** The thread detail
route took subject/predicate/value as PATH SEGMENTS, so any proposition whose value contained "/" produced a
404 — from a link the page itself generated. Demonstrated with entirely BENIGN, realistic data:
LOCATION = "KITCHEN/HALLWAY" -> 404, MEETING_DATE = "12/05" -> 404 (PLAIN = "BOATHOUSE" -> 200). Not a
security hole (404 is safe) but broken navigation on ordinary screenplay data.

REPAIR: the detail route is now `/projects/<id>/thread?subject=&predicate=&value=`, using query parameters so
URL-encoding handles any character in either the predicate or the value. Verified: all four awkward cases now
resolve 200, including "/" , "&", "=" and "?" in values. Templates needed no change (url_for already passed
named args and now emits them as an encoded query string). Tests and the live-server proof updated to the new
shape; live proof still 24/24.

3 new tests (106 in the workstation suite) asserting the real property — EVERY link the threads page emits
must resolve — plus special-character navigability and required-parameter handling. Battery 1169/1169.

## MU-ADVERSARIAL-PASS 2 — canon isolation under stress, ingestion abuse, and a CONFIRMED quadratic-ingest finding (2026-09-17)

**PROBE 1 — the flagship canon-safety claim, under STRESS. HELD.** "What-if never becomes what-is" had only
ever been verified once, at demo scale. Attacked it properly: 12 what-ifs across 3 rounds over EVERY removable
event, fingerprinting MAIN canon (facts/events/relations) after EACH one; then read 12 counterfactual views
repeatedly. Canon stayed byte-identical throughout, reads did not contaminate, canonical surfaces still showed
canonical truth, and the events still occur on MAIN. No defect.

**PROBE 2 — ingestion abuse beyond the XXE case already covered. MOSTLY HELD.** Deeply nested FDX (1,000 and
20,000 levels) -> accepted, no crash, no stack trace. Wide FDX (50,000 paragraphs) -> 232 ms. Oversized upload
(~19 MB vs the 16 MB cap) -> clean **413**, no stack trace (the MAX_CONTENT_LENGTH guard works). 1 MB single
line -> fine. No raw tracebacks anywhere (§68 holds).

**PROBE 3 — CONFIRMED DEFECT: ingest is O(n^2) in scene count.** Found because the 5,000-scene case timed out.
Measured the complexity class rather than guessing: 100 scenes 0.64 s | 200 2.16 s | 400 7.82 s | 800 29.29 s
— ratio ~3.7x per doubling (linear would be 2.0x). Extrapolated: ~5,000 scenes ≈ 18 minutes.

ROOT CAUSE (profiled, not guessed): `GovernedStore.write_json` re-serialises the WHOLE store on every record.
A 300-scene ingest performs **1,204 whole-store writes**, with **19.4 s of 21.2 s inside json.dump**.

**DECISION: REPORT + PROPOSE, do NOT unilaterally optimise.** That per-record write is a DELIBERATE safety
property, documented in the code itself: "Durable atomic write: temp file, fsync(file), rename, fsync(directory).
A crash at any point leaves either the old document or the new one — never a partial one (TEFLON: nothing
half-written sticks)", plus per-namespace locking so concurrent updates are not lost. Both are protected by
existing hardening mutants (hard_store_lock_removed, hard_mutate_reads_outside_lock). Batching/buffering writes
would trade that durability guarantee for speed — a conscious architectural decision requiring authorisation,
not a silent optimisation. This is exactly the STOP -> REPORT -> PROPOSE case.

PRACTICAL IMPACT (honest): a typical feature screenplay is ~100-200 scenes => ~0.6-2.2 s, entirely usable. Only
long/episodic projects (400+ scenes) become slow. No real use is blocked; nothing is being hidden.

SAFE FIX OPTIONS for a future authorised pass (each preserves durability): (a) append-only per-store journal
with periodic compaction; (b) a single transaction boundary around a whole ingest, fsynced once at the end,
with crash-recovery semantics defined; (c) per-record files instead of one whole-store document. Each changes
persistence architecture, which prior directives listed as a stop condition.

Added `tests/test_ingest_scaling_characterisation.py` (3 tests, DETERMINISTIC — counts whole-store writes, not
wall-clock, so not flaky): pins that write count grows with scene count (the documented cause), asserts the
durability property is still in place (so the tradeoff cannot be silently changed), and guards that a realistic
120-scene feature stays practical. Battery 1172/1172. One of my own test bugs caught and fixed (guessed class
name `OwnedStore`; the real one is `GovernedStore`).

## MU-CONCURRENCY-PROBE — verifying the guarantee I used to justify NOT optimising (2026-09-17)

MU-ADVERSARIAL-PASS 2 declined to fix the confirmed O(n^2) ingest because the per-record whole-store write buys
durability AND a cross-process lost-update guarantee. That justification is only sound if the guarantee is
REAL — and the performance fact pack admitted "no concurrency testing". So the honest next step was to test the
property I had just invoked, rather than continue relying on it.

**RESULT: the guarantee HOLDS, and the evidence is controlled.**
  * 8 processes x 25 writes  = 200/200 records survived, 0 lost, document never corrupt.
  * 16 processes x 40 writes = 640/640 records survived, 0 lost, document never corrupt.
  * NEGATIVE CONTROL — with `locked()` neutralised exactly as the `hard_store_lock_removed` mutant does:
    **173 of 200 updates LOST**, plus real FileNotFoundError races on the temp-file rename. This proves the
    protection is genuinely the flock, not lucky timing; without it the positive result would prove nothing.

Real OS processes are used (multiprocessing, fork), not threads — threads would not exercise flock across
processes and the test would be vacuous. Verified the probe is not vacuous: 90 mutations complete in ~0.1s,
which is consistent with fork cost + small writes, and the record counts are exact.

Added `rehearsal/concurrency_probe.py` (the harness) and `tests/test_store_concurrency.py` (3 permanent tests:
the positive guarantee, the negative control proving the lock causes it, and a check that the lock is still
present since the MU-F-INGEST-QUADRATIC tradeoff depends on it). Note the negative-control test intentionally
prints "VERDICT: FAILED" from the probe — that is the control working.

Consequence for the open finding: **MU-F-INGEST-QUADRATIC's "do not optimise" decision is now evidence-backed,
not merely reasoned.** Any future authorised fix must preserve a property that is demonstrably load-bearing.
One of my own bugs caught and fixed first: I guessed GovernedStore's constructor signature (it requires an
`audit` sink) — read the real signature instead of guessing again. Battery 1175/1175.

## MU-EPISTEMIC-SCALE — the crown-jewel NO-TELEPATHY guarantee, exhaustively at scale (2026-09-17)

MIND's single most important epistemic property — a character never knows something before they learn it, and
a later reveal never leaks backward — had only ever been verified on the 3-scene demo with ONE proposition,
plus a mutant. That is thin for the claim the whole product rests on. The same "only tested once at demo
scale" criticism, applied earlier to canon isolation, proved worth acting on there; so it was applied here.

Tested EXHAUSTIVELY at realistic scale (100 scenes, 50 propositions, 8 characters, 99 character/proposition
KNOWS-pairs, staggered acquisition times) at THREE layers, each with a POSITIVE CONTROL:

  1. ENGINE (state_of at every anchored time): 9,900 queries -> **0 backward leaks**, 7,466 positives.
  2. PRODUCT SURFACE (the who-knows grid a user actually sees): 4,000 grid cells -> **0 leaks**, 701 positives.
  3. AUDIENCE ledger (audience_knows): 340 checks -> **0 leaks**, 252 positives.

The positive controls matter: "nobody ever knows anything" would trivially satisfy "no leaks", so each layer
also asserts KNOWS genuinely appears at/after the learning time. Without them a green result would prove
nothing — the same vacuity trap caught earlier in the scale measurement.

RESULT: the guarantee HOLDS at scale, at the engine, at the surface, and for the audience. No defect.

Added `tests/test_epistemic_scale.py` (3 permanent tests, ~6s, shared fixture) so the property is continuously
proven at scale rather than only at demo scale. Battery 1178/1178.

## MU-PARITY-DETERMINISM — two named requirements that were genuinely uncovered (2026-09-17)

**A correction to my own status report.** The previous pass concluded "the meaningful work without new
authorisation is exhausted". Re-reading the directive requirements, that was slightly overstated: two named
items had never been tested. Recording the overstatement rather than quietly fixing it.

**§42 FORMAT PARITY — through the PRODUCT SURFACE. HELD.** Engine-level Fountain/FDX parity was already
covered by MU-REHEARSAL-02's parity rehearsal (equivalent hostile fixtures, engine invariants). What was NOT
covered is what §42 actually says: "should not lose major WORKSTATION functionality merely because the
screenplay came from FDX instead of Fountain." Ingested semantically identical screenplays in both formats and
compared through the product:
  * all 16 workstation surfaces return identical status for both formats (0 mismatches, all 200);
  * derived content is equal: scene count, headings, character list, and every dialogue line.

**§47 INGEST DETERMINISM. HELD, with honest scoping.** Three independent ingests of the same text produce
identical derived content (scenes+characters, dialogue, character list, source fingerprint). NEGATIVE CONTROL:
changing one line of dialogue changes the source fingerprint — without that, "stable" could have meant "always
the same regardless of input", which would prove nothing.

HONEST SCOPE RECORDED: internal entity IDs are NOT stable across runs. That is acceptable (they are opaque),
but it means the determinism claim covers derived CONTENT, not identifiers. A test asserts the IDs are
unstable specifically so the claim cannot later be quietly widened to "fully reproducible byte-for-byte".

5 new tests in `tests/test_format_parity_and_determinism.py`. No defect found in either area. Battery
1183/1183. No product code changed; candidate remains d476c22.

## MU-FACTPACK-RECONCILE — the handoff docs had gone materially stale (2026-09-17)

I twice reported the in-bounds work "exhausted". Re-deriving instead of asserting found something real and
unglamorous: **the fact pack no longer described the system.** It was written at candidate `21d4ba1`, before the
natural-language layer, three defect fixes and four verification passes. In this project's own terms ("evidence
over claims") stale handoff documentation is a defect: a reader today would have been actively misled.

Verified staleness concretely before changing anything, then corrected:

1. **PERFORMANCE.md stated a now-FALSE claim** — "the workstation has not been driven against a 100-scene
   project through the UI specifically — recorded as a gap." It has been. Replaced with the measured result:
   the vacuous-first-measurement lesson, the confirmed 10x defect and its repair (audience 3,605 -> 369 ms,
   briefing 3,658 -> 480 ms, 587 KB -> 60 KB), the full post-repair per-route table, and the separate open
   finding MU-F-INGEST-QUADRATIC with its now-VERIFIED durability justification.

2. **NEXT_GAPS.md listed THREE completed programmes as open work** — MU-WORKSTATION-02 (Director/Edit/Sound +
   Setup/Payoff), MU-WORKSTATION-SCALE, and MU-WORKSTATION-HARDENING. Moved to an explicit CLOSED section with
   their candidate SHAs and, for hardening, the fact that the defect was demonstrated (cross-site POST wrote
   canon) rather than theoretical. Also recorded what was delivered BEYOND the original register (MU-MODEL-01
   and the verification passes).

3. **MU-MODEL-01 was listed as entirely open** when three candidates are frozen. Corrected to PARTIALLY
   DELIVERED, stating precisely what is built (the governed seam, explanation layer, CLI, safe phrasing seam;
   provider-neutral; model-optional; a provider can never author a fact) and precisely what remains
   (connecting an actual authorised provider, gated on availability + a Founder provider-neutrality decision).

One of my own habits corrected in the process: my first two edit attempts asserted text that did not match the
file (the hardening line ends "or made multi-user"; MU-WORKSTATION-02 was still listed too). I read the exact
bytes instead of guessing a third time.

Documentation only — no product code changed, candidate remains d476c22. Battery 1183/1183.

## MU-FACTPACK-RECONCILE 2 — finishing the job I left half-done (2026-09-17)

The previous pass corrected two fact-pack documents. Leaving the other eleven stale would have been its own
defect, so the reconciliation was completed. Audited every document against machine-derived truth first.

**FACTUALLY WRONG (actively misleading) — corrected:**
- `FINAL_REPORT.md` cited **1087 tests**; actual is **1183**.
- `FINDINGS.json` and `MUTATION_REPORT.json` said **16 mutants**; actual is **19 workstation + 9 language**.
- `FINDINGS.json` still carried the original "0 product defects" framing. THREE real defects have since been
  found and fixed (WS-F6 performance, WS-F7 cross-site canon write, WS-F8 broken thread links) plus one
  confirmed and deliberately left open (MU-F-INGEST-QUADRATIC). All four now recorded with root cause,
  resolution, mutants and candidate SHAs, rather than letting "0 defects" stand.

**INCOMPLETE — filled in:**
- `CAPABILITY_MATRIX.json`: added the NATURAL_LANGUAGE domain and the five verified properties.
- `ENGINE_SURFACE_MATRIX.json`: recorded the NL layer as a SECOND access path that adds no new engine
  reachability (it makes the same engines reachable by question rather than by navigation).
- `MIND_SYSTEM_PASSPORT.json`: refreshed figures, defect history, and the security-boundary note.
- `FILMMAKER_JOURNEYS.md`: added Journey F (asking MIND a question in your own words, no model required) and
  updated the honestly-unsupported list.
- `FINAL_REPORT.md`: a "what has changed since this report was written" section so the old picture is not
  mistaken for the current one.
- `BEFORE_AFTER.md`: the second access path.

**DELIBERATELY NOT CHANGED, and why:** my staleness audit still flags ARCHITECTURE.md, TRUTH_CEILING.md,
COMPOSITION_REPORT.md and MU_MODEL_01_CONTRACT.md. Those flags are the heuristic being crude, not real
staleness — ARCHITECTURE.md is a historical §007 decision record, TRUTH_CEILING.md is about what is NOT
claimed, and a contract spec does not need defect history. Editing them purely to make my own audit script
show OK would be gaming the metric, which is the opposite of the discipline this project runs on.

Documentation only — no product code changed, candidate remains d476c22. Battery 1183/1183.

## MIND DECISION BRIEF (2026-09-17)

After repeated "continue" instructions with no direction, the most useful remaining action was not more
marginal work — it was to marshal the decision. The evidence had accumulated across sixteen documents; nobody
should have to read those to choose a direction.

`mega/MIND_DECISION_BRIEF.md` — one page: what MIND is now, the proven properties (each with the controls that
stop them passing vacuously), the defects found by attacking my own claims, the unchanged truth ceiling, and
the FIVE open decisions with what each costs and buys — including an explicit recommendation and an explicit
recommendation AGAINST one of them (the ingest-persistence fix, whose guarantee is verified load-bearing and
whose pain is theoretical for real 100-200 scene scripts).

Every figure was re-derived from the machine before the brief was committed, not quoted from my own summaries:
battery 1183, 19 ws + 9 lang mutants, 27 routes, 11 NL intents, 11/18 engines, 24/24 live proof, frozen anchors
0358d58/332f096/21d4ba1 intact.

Documentation only; no product code changed; candidate remains d476c22.

**Builder note on stopping.** Twice I reported the in-bounds work exhausted and then found more (the fact pack
was genuinely stale both times). That was worth doing. But continuing to hunt for marginal tasks past this
point would optimise for appearing productive rather than being useful, which is the opposite of how this
programme has been run. The open register is accurate, every remaining item requires a Founder decision or an
external party, and the brief exists to make that choice cheap.

## MU-DRAFT-01 SCOPING — the §070-mandated deliverable, and the register was wrong (2026-09-17)

§070 forbids BUILDING draft intelligence without authorisation but explicitly instructs: "document precisely
what future MU-DRAFT-01 would need." That deliverable had never been produced. Doing it required deriving the
actual state by RUNNING the system rather than reading the fact pack — which turned out to describe this area
inaccurately.

**FINDING 1 — MU-DRAFT-01 is NOT greenfield; the register was wrong.** Verified by live test: re-ingesting a
CHANGED Fountain draft of the same document already works and produces a real supersession (from ed1131e41d84
-> e7d465f9cb4c, 3 scenes retired, draft history kept). `FountainIngestor.draft_diff()` already yields a
conservative, non-guessing scene diff (added / removed / changed / unchanged, truth=OBSERVATION). Also already
present: drafts.json, draft_history(), scene retirement, and the deliberate MU-D17 decision that document
IDENTITY is the declared name while VERSION is the content hash.

**FINDING 2 — the FDX gap is real and honestly disclosed.** A changed FDX draft is refused loudly:
"Final Draft draft supersession is NOT BUILT (known limitation)". Correct behaviour, but it means the format
most professionals use has no draft support.

**FINDING 3 — the real problem is cross-draft carry-forward, not diffing.** Measured by layering real analysis
onto draft 1 then superseding: anchors keyed to retired scenes are LOST (1 -> 0); knowledge acquisitions and
setup/payoff marks survive but still reference RETIRED scene refs, i.e. orphaned rather than carried forward.
**A new draft currently costs the filmmaker their analysis.** That, not diffing, is what MU-DRAFT-01 must solve.

Produced `mega/MU_DRAFT_01_SCOPING.md`: what exists (verified), what is missing, the crux (stable cross-draft
scene identity), the epistemic hazards (auto-carrying analysis across a CHANGED scene would be MIND guessing —
conclusions drawn from deleted text must degrade to needs-review, never stay green; heading-match is not scene
identity), and a smallest-first plan whose first two steps (carry-forward for UNCHANGED scenes only, then
explicit needs-review marking) are modest and high-value.

Corrected `NEXT_GAPS.md`, which described MU-DRAFT-01 as entirely future work.

Documentation + scoping only. No product code written; the programme is NOT started; candidate remains d476c22.
Battery 1183/1183.

## MU-DRAFT-01 Step 1+2 — draft carry-forward with honest degradation (2026-09-17)

Authorised ("continue with build"). Built the smallest-first steps 1 and 2 from the scoping document, as ONE
increment: carrying without honest marking would silently lose the rest.

**A WORSE DEFECT THAN THE SCOPING PREDICTED, found by testing the mechanics first.** Scene refs are REUSED
POSITIONALLY across drafts. Measured: a setup marked in `INT. GARAGE - NIGHT` (S3, draft 1) silently pointed at
`INT. DOCK - DAWN` (S3, draft 2) after supersession — the same ref, a completely different scene. That is not
lost work, it is **corrupted analysis presented as current**, a direct violation of MIND's epistemic
discipline. This changed the design: matching MUST be content-based, never by scene_ref.

`mind_universe/draft_carry.py` (new, ADDITIVE — uses only public engine APIs, modifies no existing engine file,
so frozen engine behaviour is untouched and the capability is separable):
  * `snapshot(P)` — capture per-scene analysis keyed by CONTENT signature (heading + ordered dialogue).
  * `plan_carry_forward(P, before)` — classify every scene: CARRIED (provably unchanged) / NEEDS_REVIEW
    (content changed) / MIS_ATTACHED (ref now denotes a different scene) / ORPHANED (scene gone, with its
    lost analysis surfaced). Decides only; applies nothing, so the decision is inspectable first.
  * `apply_carry_forward(...)` — applies ONLY the CARRIED anchors, with evidence.
  * `render(...)` — an honest summary that never overstates what was carried.

**THE RULE:** analysis is carried only where the scene is provably the same and unchanged. Conclusions drawn
from replaced text are never restored, and MIND never infers *why* a scene changed.

Verified end to end: STUDY (changed) -> NEEDS_REVIEW, not carried · KITCHEN (identical) -> CARRIED, anchor
restored to 2.0 · DOCK (was GARAGE) -> MIS_ATTACHED, flagged · GARAGE (removed) -> ORPHANED with its crowbar
setup surfaced to the filmmaker.

**Two of my own bugs caught and fixed before landing:**
1. Superseded dialogue persists in the store, so an UNCHANGED scene looked changed (its old identical line was
   still on record). Fixed by scoping signatures to the current draft's source_version; a test guards it.
2. Orphan logic was wrong in BOTH directions — it reported a merely-CHANGED scene as orphaned (overstating
   loss) while SUPPRESSING the genuinely removed scene that actually held lost analysis. Fixed to key on
   heading presence in the new draft.

Also corrected a wrong test expectation of my own: a byte-identical re-ingest does NOT supersede (same content
hash = same version), so nothing is lost and carry-forward is correctly a safe NO-OP — the engine's overwrite
protection refuses redundant re-anchoring and existing anchors survive untouched. The test now asserts that
real property (carry-forward must not DAMAGE an already-correct state).

9 tests, 3 new mutants ALL KILLED (draft_carries_changed_scene, draft_hides_mis_attachment,
draft_signature_ignores_dialogue). Battery 1192/1192. Purely additive: git shows only two NEW files.

## MU-DRAFT-01 Step 3 — the draft delta report (2026-09-17)

Step 3 of the scoping plan, which that document called the highest-value part. Answers the question a
rewriting filmmaker actually has: **"I changed these scenes — what did that touch?"**

`mind_universe/draft_delta.py` (new, ADDITIVE; builds on draft_carry's already-justified plan so nothing
re-derives scene matching). Classifies every piece of scene-keyed analysis: UNAFFECTED (its scene was carried
unchanged, and is therefore NOT reported — reporting it would bury the real findings in noise) /
RESTS_ON_CHANGED_SCENE / LOST_WITH_SCENE / MIS_ATTACHED.

**THE FRAMING IS THE POINT: impact, never a verdict.** MIND cannot know whether a rewrite invalidated a
conclusion — only that the conclusion rests on text that changed. Findings read "this rests on a scene you
rewrote"; the report states explicitly that it is "not claiming any of it is now wrong — it cannot know that,
and it will not guess". A test asserts the rendered report contains no verdict words.

Derived rather than assumed which analysis is scene-keyed: setup/payoff marks, continuity observations, and
BOTH audience ledgers carry scene_ref; knowledge acquisitions do NOT (they reference an evidence source_id).
Acquisitions are therefore flagged conservatively — ONLY when the evidence id explicitly names a changed
scene, never inferred from story time, which would be guessing.

Verified end to end: a setup in the unchanged KITCHEN is correctly NOT reported; the setup, continuity
observation, audience reveal and acquisition drawn from the rewritten STUDY are all flagged as resting on a
rewrite; the crowbar setup whose scene was removed is flagged MIS_ATTACHED (its ref now denotes DOCK).

One quality defect of my own caught and fixed: the continuity finding leaked a raw entity id
(`ent_82082bb945ae`) instead of "Suitcase" — raw internal identifiers must not reach a filmmaker (§45).
Mutation-guarded.

7 tests, 3 new mutants ALL KILLED (delta_reports_unaffected_analysis — bury findings in noise;
delta_hides_mis_attached; delta_leaks_raw_entity_id). Battery 1199/1199. Purely additive.

Still not built from the scoping plan: **step 4, FDX supersession parity** — the format most professionals use
still cannot reach ANY of this.

## MU-DRAFT-01 Step 4 — Final Draft supersession parity (2026-09-17)

The last step of the scoping plan, and the one that made steps 1-3 reachable for the format most professionals
use. Before this, FDX users could reach NONE of the carry-forward or delta work: a changed FDX draft was
refused outright.

**ROOT CAUSE of the limitation, confirmed from the source rather than assumed.** The module docstring said
supersession was "closely tied to its own parsed-scene shape". True: `draft_diff`'s signature extractor read
Fountain's `{elements: [{kind: CUE, character, block:[{kind: DIALOGUE, text}]}]}`, while FDX parses to
`{lines: [{character, text}]}`.

**FIX — share the machinery, do not duplicate it.** Extracted `FountainIngestor.scene_dialogue_signature`, a
shape-tolerant helper that reads BOTH parse shapes and answers the same question ("did the spoken content of
this scene change?"). `draft_diff` now reads through it; its public API is unchanged and the full battery
proved Fountain behaviour identical before any FDX work began.

Then implemented FDX supersession mirroring Fountain exactly: retire old scenes, advance the Meta-Mind source
version, keep draft history + texts, report a conservative diff. Also added the `meta` parameter the FDX
ingestor never had and wired it in `platform.py` — without it FDX could not record staleness, so derived
records from an old draft would not read STALE. That was a real parity gap beyond the headline limitation.

**SAFETY PRESERVED, NOT WEAKENED.** Superseding is explicit — old scenes are retired and a supersession record
is produced, never a silent merge. The one-document invariant still holds: a DIFFERENT document is still
refused. Both are asserted by tests.

**Three stale tests/mutants replaced, not deleted.** They locked in the old limitation: an assertion that the
report contains `known_limitation`, a test asserting the refusal, and mutant
`fdx_changed_version_silently_accepted` anchored on the removed line. Each was replaced with one guarding the
NEW safety property — notably `fdx_supersession_does_not_retire` (blank the retirement so a draft change merges
silently), which is KILLED.

Verified: FDX draft supersession works (retired scenes, staleness_recorded=True, correct diff), and
carry-forward + the delta report now behave for FDX exactly as for Fountain (KITCHEN carried, STUDY needs
review, DOCK mis-attached, GARAGE orphaned).

Two of my own errors caught: I spliced the docstring mid-sentence (rewritten cleanly), and my new test's
fixture mutation targeted text the fixture splits across two `<Text>` nodes — caught by a guard assertion I had
added for exactly that reason.

Battery 1200/1200. **MU-DRAFT-01 steps 1-4 are now complete.**

## MU-DRAFT-01 Step 5 — the draft surface: making it reachable through the product (2026-09-17)

MU-DRAFT-01 steps 1-4 were complete in the ENGINE and **entirely unreachable through the workstation**. Two
facts, verified before building: `draft_carry`/`draft_delta` were referenced nowhere in `mind_workstation`, and
the import route called `registry.create(...)` on EVERY import — so a filmmaker could not import a revision
into an existing project at all. §35: a backend library is not a finished product.

Built:
- `POST /projects/<id>/draft` — import a revision of the SAME screenplay. Order is fixed and load-bearing:
  **snapshot -> ingest -> plan -> apply -> record**, because once the old draft is superseded its scene content
  is gone and the 'before' state cannot be reconstructed. Mutation-guarded (`ws_draft_snapshot_taken_after_ingest`).
- `GET /projects/<id>/drafts` — the surface: import form, per-scene outcome (carried / needs review /
  mis-attached / orphaned, each with its reason), and the delta report, closing with the impact-not-a-verdict
  statement. Honest empty states at both ends.
- `ProjectRegistry.record_draft_transition` — workstation bookkeeping (never canon), because the carry-forward
  decision can only be computed at import time.
- A Drafts entry point on the project home.

**A real product defect found by testing with a realistic file.** Document IDENTITY is derived from the
declared name, so ingesting a revision under its uploaded filename ("harbour_v2.fountain") was refused as
"a different screenplay document". A filmmaker's revision is almost NEVER the same filename, so the feature
would have been unusable in practice. Fixed: the draft is ingested under the PROJECT's original source
filename; the uploaded name is kept only as a label. Mutation-guarded
(`ws_draft_uses_uploaded_filename_as_identity`). A format mismatch is refused with a clear reason.

Safety: the new POST is covered by the existing browser-origin guard — a cross-site draft import returns 403
(asserted). An identical re-import returns 409 with "nothing to supersede", not a silent no-op.

Two of my own errors caught: I guessed the template block name (`body`; the base defines `content`), so the
whole page silently rendered empty — caught by checking the rendered output rather than trusting a 200; and I
guessed a template filename that did not exist (`project.html` vs `project_home.html`).

7 new tests (113 in the workstation suite), 2 new mutants both KILLED, live-server proof extended **24 -> 27**
including a renamed revision imported over a real socket. Battery 1208/1208.

## MU-PRODUCTION-01 SCOPING — read-only; the register was wrong again (2026-09-17)

Scoped MU-PRODUCTION-01 the same way MU-DRAFT-01 was scoped: by RUNNING the system rather than reading the
fact pack. No product code written; the programme is NOT started.

**FINDING 1 — the engine is largely BUILT.** Verified live: continuity_report (real findings, DERIVED_VIEW),
friction/frictions, require+impossible (PROVES formal impossibility — two contradictory hard LOCATION
requirements produced a contradiction set values [STORAGE, DOCK]), decision/decisions_report (decision created
as truth PROPOSAL; report gives decisions/blocked/overdue), blast_radius (11 affected categories, "evidence-
backed dependencies only; nothing changed"), and ShotlistIngestor.

**FINDING 2 — the real gap is REACHABILITY, exactly as in Step 5.** Workstation references: friction 0,
impossible 0, blast_radius 0, decisions_report 0, shotlist 0 (no product path at all), continuity_report 1.
The `require`/`decision` greps were FALSE POSITIVES — they matched `plan["decisions"]` from draft carry-forward,
not production. Checked rather than assumed, which is the only reason the count is right.

**FINDING 3 — the engine already enforces the disciplines that matter.** Every refusal hit while probing was
deliberate and correct: require() refuses non-formal domains ("formal reasoning applies only to formal
domains" — separating what MIND can reason over from what it can only record); impossible() states "a
contradiction set is explained, never resolved by the Mind"; decision() refuses without provenance
("KNOWLEDGE REQUIRES PROVENANCE"); ShotlistIngestor refuses to guess columns. The hard epistemic work is done,
which materially shrinks the programme.

Produced `mega/MU_PRODUCTION_01_SCOPING.md`: what exists (verified), the reachability gap, the hazards (do not
let friction become a verdict; never fabricate scheduling/budgeting/call sheets; absence of coverage is NOT a
coverage problem and must degrade to UNKNOWN; impossible() must keep explaining and never resolve), and a
smallest-first plan whose step 1 — a read-only production desk over already-proven engines — is the highest
value per unit of risk.

Corrected `NEXT_GAPS.md`, which implied the production engines were unbuilt.

Documentation + scoping only. Battery 1208/1208; candidate remains 17031f0.

## MU-PRODUCTION-01 Step 1 — the production desk, and a flagship-surface defect it exposed (2026-09-17)

Authorised. Built step 1 of the scoping plan: a READ-ONLY surface over production engines that were built,
working and mutation-guarded but referenced ZERO times in the workstation.

`queries.production_view()` + `blast_radius_view()` (composition only, zero reasoning per §004) and
`GET /projects/<id>/production`, surfacing: continuity findings, recorded frictions, formally-proven
contradiction sets, open decisions, and blast radius. Linked from the project home.

Three honesty rules, all mutation-guarded:
  * a recorded FRICTION is an observation, never a scheduling conclusion ("MIND has not scheduled anything");
  * a contradiction set is EXPLAINED, never resolved ("MIND will not tell you which requirement to drop —
    that is your decision, not its");
  * EMPTY is reported as "nothing has been entered", never as "no problems". The page says explicitly that an
    absence of entries is not evidence of a frictionless shoot.
No fake scheduling, budgeting or call sheets — asserted by a test that greps for them.

**THE REAL FIND — a flagship surface was already broken, and nothing had caught it.** Driving the new desk
produced a 500. Root cause was NOT in the new code: after a draft supersession REMOVES a scene, continuity
observations still reference it, and `continuity_report()` called `self.film.scene(ref)` -> FilmMindError
("unknown scene S3"). Because `executive_briefing()` also calls `continuity_report()`, **the Executive
Briefing returned 500 after ANY draft import** — a regression MU-DRAFT-01 introduced that went unnoticed
because no test imported a draft and then loaded another page.

FIX (engine, minimal and honest): an observation bound to a removed scene is UNPLACEABLE, not a crash — it is
treated exactly like an unanchored scene (no story time, so no adjacency is computed). Verified: all 12
surfaces now return 200 after a revision that removes scenes.

Two of my own bugs caught first: the template extended a `body` block when the base defines `content` (nothing
rendered), and a dict key named "values" silently resolved to `dict.values` in Jinja — renamed to
`conflicting_values` to remove the footgun at source rather than patch the template.

11 new tests (124 in the workstation suite), 5 new/updated mutants ALL KILLED:
ws_production_empty_claims_no_problem, ws_production_leaks_raw_entity_id, ws_production_hides_contradictions,
pm_continuity_crashes_on_removed_scene (the new regression guard), and pm_continuity_report_trusts_stale_snapshot
(anchor updated, property preserved). Live proof extended 27 -> 30. Battery 1219/1219.

## MU-PRODUCTION-01 Step 2 — the shot-list import route (2026-09-17)

Step 2 of the scoping plan. The `ShotlistIngestor` was built and worked but had NO product path at all — the
same reachability gap as Step 1.

`POST /projects/<id>/shotlist` + a mapping form on the production desk, mirroring the Step 5 draft-import
pattern (hardening guard, honest errors, bookkeeping recorded on the project via a new
`ProjectRegistry.record_shotlist`).

**THE DISCIPLINE: columns are DECLARED, never guessed.** The form makes the filmmaker name the scene and
label columns; the page says why — "a wrong guess would silently attach shots to the wrong scenes". A row
naming a scene that is not in the screenplay is REFUSED and reported, never invented (verified: S9 refused,
2 shots recorded from 3 rows, unmapped column "Notes" disclosed).

**A REAL GAP FOUND BY MY OWN TEST, then fixed.** Declaring a column that does not exist in the file (a typo
like "Scenee") previously imported ZERO shots and still redirected as though it had worked. An empty import
that looks like success is worse than a refusal. The route now validates declared columns against the file's
actual headers and refuses with both lists shown: "Nothing was imported — a silent empty import would look
like success."

**COVERAGE IS NOT INFERRED.** `shotlist_view` reports scenes with no recorded shots but states explicitly that
this means nothing has been entered, because MIND has no way to know whether a scene is actually uncovered.
Mutation-guarded (`ws_shotlist_infers_coverage`).

Two of my own test bugs corrected: an assertNotIn("uncovered") that fired on the product's own PROMISE not to
infer coverage (same pattern as the earlier "must be fixed" case — now asserts the phrase appears exactly once,
inside the promise), and a "non-CSV" test that kept a .csv filename so it never tested the case it claimed.

6 new tests (131 in the workstation suite), 3 new mutants ALL KILLED (ws_shotlist_guesses_columns,
ws_shotlist_silent_empty_import, ws_shotlist_infers_coverage). Live proof extended 30 -> 32 (real-socket import
with a declared mapping; unknown scene refused). Battery 1226/1226.

Remaining in this programme: Step 3, coverage reasoning.

## MU-PRODUCTION-01 Step 3 — coverage reasoning (2026-09-17)

The last step of the scoping plan, and the only genuinely NEW intelligence in the programme — so its epistemic
care mattered most. `queries.coverage_view()` compares recorded shots against the scenes and characters.

**THREE STATES, TWO OF WHICH ARE UNKNOWN**, because most of the time MIND simply has not been told:
  * `UNKNOWN_NOTHING_ENTERED` — no shots recorded for the scene. The common case; it means nobody entered
    data, NOT that the scene is uncovered.
  * `UNKNOWN_SUBJECTS_NOT_RECORDED` — shots exist but none names who is in them, so character coverage is
    unknowable ("a wide shot may cover everyone").
  * `OBSERVED` — shots exist AND name their subjects. Only here can MIND say anything, and a character with no
    shot naming them is a POSSIBLE gap (an observation about what is on record), never a verdict.

Verified end to end: S1 (shots naming ALEX) -> OBSERVED, SAM a possible gap; S2 (shots, no subjects) ->
UNKNOWN_SUBJECTS_NOT_RECORDED with NO gap claimed; S3 (no shots) -> UNKNOWN_NOTHING_ENTERED. A character named
in a two-shot is correctly not a gap.

**A REAL GAP IN MY OWN WORK, caught by checking rather than assuming.** I built coverage reasoning that the
import route could not feed: the shotlist route mapped only scene/label/size/movement, so `subjects` never
reached the ingestor and coverage could NEVER reach OBSERVED through the product. Fixed by adding the subjects
column to the route and the form, with an honest note: "Without a subjects column MIND cannot say anything
about character coverage, and will report it as unknown rather than guess."

**A TEST-DESIGN LESSON, third occurrence.** Asserting the token "uncovered" is absent kept failing against
MIND's own PROMISES not to claim it ("does not infer that the scene is uncovered", "never a verdict that a
scene is uncovered"). Replaced token-absence assertions with a shared helper that tests the real property:
every occurrence must sit inside an explicit negation, never a bare claim.

6 new tests (137 in the workstation suite), 2 new mutants ALL KILLED (ws_coverage_treats_no_shots_as_a_gap,
ws_coverage_guesses_without_subjects). Battery 1232/1232. **MU-PRODUCTION-01 steps 1-3 complete.**

## MU-META-01 — "What MIND knows about itself": surfacing the Meta-Mind (2026-09-17)

A reachability audit (the pattern that found real work twice before) showed 11/18 engines reached by the
product. Of the 7 unreached, `hz` and `model` are genuinely blocked (no service, no provider) and
`decision`/`firewall` are internal. But **meta1/meta2/meta3 — the Meta-Mind — had ZERO product references**,
and it is the most on-mission capability in the system: MIND's knowledge about its own records, i.e. the
directive's own question turned on the system (§25: what do you know, how do you know it, what don't you know).

`queries.self_knowledge_view()` + `GET /projects/<id>/self-knowledge`, surfacing:
  * **the strongest honest claim** the current evidence supports (`meta3.truth_ceiling`) with the engine's own
    reason, and the note that it rises only with genuinely INDEPENDENT corroboration;
  * **where the evidence comes from** (`meta1.evidence_diversity`) — with an explicit single-source warning:
    "corroboration here is not independent, and MIND will not treat it as though it were";
  * **the epistemic audit** (missing provenance, unsupported confidence) and **stale records** (derived from a
    source version that has moved on — typically because a new draft was imported);
  * **health** (`meta2.scorecard`, 10 dimensions, `single_score` None BY DESIGN) and attention/debt.

**A SERIOUS BUG IN MY OWN FIRST VERSION, caught before landing.** I built the truth-ceiling input from the
source REGISTRY, so one screenplay counted as three independent families and the ceiling read **FACT** when
the honest answer is **OBSERVATION**. Inflating MIND's own truth ceiling is precisely the failure this whole
system exists to prevent. Fixed by using the Meta-Mind's own definition of a family (record provenance, not
the registry); verified the ceiling drops FACT(3 families) -> OBSERVATION(1 family). Mutation-guarded by
`ws_self_knowledge_inflates_ceiling`, which reintroduces exactly that bug and is KILLED.

Also corrected several fields I had labelled as counts but passed through as lists/dicts; a test now asserts
each is an int.

6 new tests (143 in the workstation suite), 2 new mutants ALL KILLED (ws_self_knowledge_inflates_ceiling,
ws_self_knowledge_invents_single_score — which invents the vanity score the scorecard deliberately refuses).
Battery 1238/1238. Engines reached by the product: 11 -> 14 of 18 (remaining: hz and model are BLOCKED by
external dependencies; firewall/decision are internal).

## MU-META-02 — the natural-language layer catches up with the product (2026-09-17)

An audit of the NL layer (the same derive-don't-assume pattern) found its 11 intents PREDATE everything built
since MU-MODEL-01: production, coverage and self-knowledge were all unanswerable in natural language even
though MIND computes them. A filmmaker could ask "what does Alex know?" but not "what's blocking us?",
"what coverage do we have?" or "what can you prove?".

Added 3 intents (14 total) over already-proven engines, each preserving its source surface's epistemic framing
EXACTLY — the point being that asking in words must not weaken the rules:
  * `production_status` — recorded frictions ("observations, not scheduling conclusions; MIND has scheduled
    nothing"), formal contradiction sets ("MIND explains the contradiction; it will not tell you which
    requirement to drop"), open decisions ("proposals awaiting you — MIND does not decide");
  * `coverage_status` — keeps BOTH unknown states and refuses the verdict ("MIND will not tell you a scene is
    uncovered — that is your call");
  * `self_knowledge` — the strongest honest class with the engine's reason, the single-source warning, stale
    records, and "10 dimensions, deliberately no single score"; plus "this describes MIND's own records, not
    the quality of your film".

Verified the new matchers do NOT steal existing questions (character_knowledge, briefing, who_knows_at_scene,
explain_knowledge, unresolved_setups all still route correctly) — a test asserts each.

6 new tests (38 in the NL suite), 3 new mutants ALL KILLED: lang_production_drops_scheduling_disclaimer,
lang_production_resolves_contradiction (makes MIND say "drop the weaker requirement"),
lang_coverage_claims_uncovered (turns the observation into "these scenes are uncovered").
Battery 1244/1244. Still MODEL_NOT_CONFIGURED — all three answer deterministically with no provider.

## MU-FACTPACK-RECONCILE 3 — the docs went stale again, and were actively false (2026-09-17)

I said I had run out of work and would be "looking for work rather than doing it" if asked to continue. Asked
to continue, I audited rather than assumed — and found the same defect class recurring, because I had kept
building: NINE programmes had landed since the last reconciliation at `d476c22`.

**ACTIVELY FALSE, not merely incomplete:** `NEXT_GAPS.md` still listed **MU-DRAFT-01 and MU-PRODUCTION-01 as
open work**. Both are complete and frozen (steps 1-5 and 1-3 respectively). A reader would have been told the
two largest delivered programmes were still to do.

Corrected, all figures machine-derived at `e80104a`:
  * `NEXT_GAPS.md` — MU-DRAFT-01 and MU-PRODUCTION-01 moved out of open work with their candidate SHAs and
    what each delivered, including the defects each exposed (positional scene-ref mis-attachment; the
    Executive Briefing 500 after any draft import). Only genuinely-open items remain: MU-MODEL-01's provider,
    MU-HZ-CONNECT-01, external assurance, filmmaker validation.
  * `CAPABILITY_MATRIX.json` — three delivered domains were missing entirely: **DRAFT**, **PRODUCTION**,
    **SELF_KNOWLEDGE** (25 domains total), each with its truth ceiling stated.
  * `MIND_SYSTEM_PASSPORT.json` — battery 1244, mutants 31 ws + 12 lang + 10 draft + 3 delta, 32 routes,
    14 NL intents, live proof 32/32, plus the three new capability lines.
  * `MIND_DECISION_BRIEF.md` — figures refreshed (battery 1183 -> 1244, engines 11 -> 14 of 18, live proof
    24 -> 32) and decision 3 marked DONE rather than still being offered as a choice.

Documentation only; no product code changed; candidate remains e80104a. Battery 1244/1244.

**Builder note.** This is the third time the fact pack has gone stale mid-session. That is not a documentation
failure so much as a consequence of building faster than the handoff artifacts are refreshed — worth knowing
for any future programme: reconcile the pack at each freeze, not at the end.

## MU-HARDEN-02 — attacking the surfaces added since the last adversarial pass (2026-09-17)

Instructed to build AND harden. The last adversarial sweep was at `d476c22`; FOUR surfaces have been added
since (drafts, production, self-knowledge, shot-list import) and none had ever been attacked.

**XSS sweep — HELD, 0 leaks.** Planted hostile markup through every NEW data path: friction intent and
collision text, requirement values, decision titles, object names, shot labels, the uploaded CSV filename and
the uploaded draft filename, plus a hostile project name and scene heading. Swept /production,
/self-knowledge, /drafts, /briefing, /story, /objects and the project home. Autoescaping holds everywhere.

**CONFIRMED DENIAL-OF-SERVICE DEFECT, found and fixed.** A 100,000-row shot list — about 600KB, FAR inside the
16MB upload cap — hung the workstation indefinitely. Characterised rather than guessed: shot-list import is
quadratic (200/400/800/1600 rows = 0.72/2.77/9.26/35.21s, ~3.8x per doubling), the same root cause as open
finding MU-F-INGEST-QUADRATIC (a durable whole-store write per record). **The byte cap was simply the WRONG
GUARD: cost is driven by ROW/SCENE COUNT, not bytes.** The same exposure applied to screenplay and draft
import.

FIX — bound the work at the product boundary and refuse loudly (413), with the real reason stated:
`MAX_SHOTLIST_ROWS = 5000`, `MAX_SCREENPLAY_SCENES = 2000`, both set well above any real feature. Verified:
the 100,000-row attack now returns 413 in **0.01s** (was: indefinite hang) saying "the limit is on ROW COUNT,
not file size... nothing was imported"; a 3,000-scene screenplay likewise; and realistic sizes are unaffected
(150-row shot list 302 in 0.42s, 120-scene feature 302). This deliberately does NOT touch the persistence
layer — that durability guarantee is verified load-bearing and changing it needs authorisation.

**A TESTING LESSON, caught by probing.** My first bound-tests used the real 100,000-row file. The mutation
probe returned **TIMEOUT, not KILLED** — removing the guard made the battery hang rather than fail. A test
that hangs is a poor test even when the property is real. Rewritten to lower the bound under test and use a
20-row file, so removing a guard now fails FAST: both mutants are now cleanly KILLED
(ws_shotlist_row_bound_removed, ws_screenplay_scene_bound_removed). A companion test asserts the REAL limits
stay high enough for a genuine feature, so the bound cannot be quietly tightened into uselessness.

Also fixed one of my own errors: the draft-route guard referenced `is_fdx`, which does not exist there (that
route uses `fmt`) — caught by 5 failing tests before landing.

5 new tests (148 in the workstation suite), 2 new mutants KILLED. Battery 1248/1248, live proof 32/32.

## MU-ASK-01 — the natural-language layer, reachable from the browser (2026-09-17)

The last reachability gap I could find. The NL layer had FOURTEEN intents, an explanation layer and honest
gap reporting — and **zero references from the workstation**. It was CLI-only, so a filmmaker working in the
browser could not ask MIND anything at all.

`GET/POST /projects/<id>/ask` + an Ask MIND page, using the SAME governed `nl.ask()` the CLI uses, with
`NullProvider`. Nothing about the rules changed by putting a box on a page:
  * the answer is the engine's, and the page states "No language model is involved";
  * provenance is shown on every answer ("model involved in these facts: no", plus the provider);
  * an unanswerable question DECLINES, and the page says declining "is an honest result, not a failure —
    MIND will not invent an answer it cannot support";
  * `--why` is available as a checkbox, showing the real acquisition chain.

Verified on the first pass: answers correct, why-chain shown, honest decline, cross-site POST refused (403 by
the existing hardening guard), the question echoed back ESCAPED (no XSS), and over-long questions refused.

**Separability preserved and asserted.** The dependency direction is workstation -> mind_language -> engine.
The ENGINE still does not import the language layer; a test asserts it, because that separability is what lets
MIND be deployed without the workstation or the NL layer at all.

8 new tests (156 in the workstation suite), 1 new mutant (ws_ask_claims_model_involved — makes the page claim a
model was involved in the facts). Live proof extended 32 -> 34 with two real-socket checks: a question answered
with no model configured, and the reasoning shown. Battery 1257/1257.

Engines/layers now reachable from the product: everything except `hz` and `model`, which are BLOCKED on
external systems only the Founder can supply.

## MU-FACTPACK-RECONCILE 4 — applying my own lesson (2026-09-17)

The previous reconciliation recorded the lesson "reconcile at each freeze, not at the end". Two programmes had
landed since (MU-HARDEN-02, MU-ASK-01), so the pack had drifted again — applied the lesson rather than
repeating the mistake.

Substantive correction: **the security report had ZERO mention of the demonstrated denial of service.** A
security document that omits a proven DoS is materially incomplete. Added the finding in full: the 100,000-row
/ ~600KB CSV that hung the workstation from inside the byte cap, the measured quadratic scaling, the root cause
(the byte cap was the wrong guard — cost scales with ROW/SCENE COUNT), the bounds now enforced with honest
413s, the verification (413 in 0.01s, realistic sizes unaffected), the two mutants guarding it, and the
explicit note that the persistence layer was NOT touched because its durability guarantee is verified
load-bearing. The XSS re-sweep (0 leaks across 7 surfaces with hostile markup in 9 data paths) is recorded
alongside.

Also refreshed: CAPABILITY_MATRIX NATURAL_LANGUAGE (11 -> 14 intents, now browser-reachable via Ask MIND, with
the note that asking in a browser changes no rule); PASSPORT (battery 1257, 34 routes, live proof 34/34, plus
the new import bounds under security_boundary); DECISION BRIEF figures.

Documentation only; candidate remains 2195316.

## MU-CONNECT-01 — every external connection made plug-and-play, without connecting anything fake (2026-09-17)

Asked to get the external connections as close to plug-and-play as possible. Built the "connected by contract"
half of the ecosystem law WITHOUT fabricating a single connection: MIND validates what the Founder supplies and
refuses what does not conform.

`mind_universe/connections.py` — a governed connection registry. The whole operator story is two lines:

    export MIND_MODEL_PROVIDER="my_package.my_provider:MyProvider"
    export MIND_HZ_ADAPTER="my_package.hz:MyHollywoodZeroAdapter"

MIND then imports the named object, validates it against that connection's contract, runs a CONFORMANCE PROBE
that exercises the contract's SAFETY rules (not merely method names), and connects it only if every check
passes — otherwise REFUSED, with the specific problem listed.

THREE RULES, each mutation-guarded:
  * **FAIL CLOSED** — no configuration means NOT_CONFIGURED, never "assume it works"; a broken adapter means
    REFUSED, never "connect it and hope". MIND works fully either way.
  * **NOTHING FABRICATED** — MIND ships no stand-in for an external system. MODEL_NOT_CONFIGURED stays the
    honest state until a real provider is supplied.
  * **AUTHORITY IS NOT GRANTED BY CONNECTION** — Captain write stays FORBIDDEN whatever is configured, and an
    HZ adapter exposing write/mutate/execute is REFUSED because MIND has no authority to write HZ canon.

Verified by probe: a conforming provider CONNECTS; one that returns prose instead of a routing is REFUSED
("a provider must propose a routing, never an answer"); one returning prose from select_phrasing is REFUSED;
one that raises is REFUSED rather than crashing MIND; an HZ adapter with write_canon() is REFUSED; and every
malformed configuration string is refused with a readable reason instead of a traceback.

Wired through: the Ask surface now uses the CONFIGURED provider when one is connected and the NullProvider
otherwise — callers need no special-casing — and a connected HOSTILE provider still cannot inject a fact
(asserted). `GET /connections` shows what is connected, what to supply for each, and what a connection can
never grant; it leaks no adapter objects. `mega/MIND_CONNECTION_GUIDE.md` gives copy-paste templates.

A guard test (test_all_mu_mutant_anchors_exist_in_source) caught a stale mutant anchor when the Ask line
changed — exactly what it exists for; updated rather than worked around.

13 new tests, 4 new mutants ALL KILLED (conn_connects_without_validating, conn_hz_write_authority_allowed,
conn_captain_write_not_forbidden, conn_status_leaks_adapter). Battery 1270/1270.

## MU-CONNECT-01 follow-up — I shipped an unreachable page, and fixed it (2026-09-17)

Reconciling after the freeze (following the recorded lesson) turned up something worth naming: **`/connections`
was built and linked from nowhere.** That is precisely the defect class this session has spent nine programmes
fixing — a capability nobody can reach — and I committed it myself one programme earlier. Found by checking
discoverability rather than assuming it.

Fixed: linked from the projects index, and a new `SurfaceDiscoverabilityTests` asserts BOTH that /connections is
linked from the index and that all fourteen major project surfaces (screenplay, characters, story, audience,
briefing, setup-payoff, edit, sound, threads, what-if, production, self-knowledge, ask, drafts) are linked from
the project home — so an unreachable page cannot recur silently.

Fact pack reconciled at the same time: CAPABILITY_MATRIX gains the **CONNECTIONS** domain (26 total) stating
plainly that connections are plug-and-play and validated but that NOTHING IS CURRENTLY CONNECTED, which is the
honest state rather than a gap; PASSPORT records the adapter contracts and how to set them; DECISION BRIEF
re-costs decisions 1 and 2 — connecting a provider or Hollywood Zero is now "write a small adapter and set one
environment variable" rather than a programme, because MIND's entire side is built and validated.

2 new tests (158 in the workstation suite). Battery 1272/1272.

## MU-MUTANT-COVERAGE-AUDIT — which product modules had nothing proving their tests work (2026-09-17)

A new audit angle, aimed at this project's own evidence standard: a module with NO mutant has nothing proving
its tests can detect breakage. Result: 37 of 43 product modules were guarded; **6 were not.**

Three of those six genuinely mattered, and each now has a mutant attacking its real integrity property:
  * `mind_language/intents.py` (154 loc) — decides WHICH real engine query runs for a question.
    `intents_matches_everything` makes the interpreter match every question. **KILLED.**
  * `mind_workstation/projects.py` (105 loc) — project isolation. `projects_get_ignores_project_id` returns
    some other project regardless of the id asked for. **KILLED.**
  * `mind_language/provider.py` (78 loc) — the NullProvider's honesty. `nullprovider_claims_configured` makes
    it report a model IS configured when none is. **KILLED.**

**The honest result: no defect was found.** The existing tests already detect breakage in all three; what was
missing was the PROOF, and these mutants supply it. That is a weaker finding than the defects earlier passes
turned up, and it is reported as such rather than dressed up.

The remaining three unguarded modules are `mind_language/cli.py` (a thin wrapper already exercised by
subprocess tests), `mind_language/demo.py` and `mind_workstation/demo.py` (demonstration fixtures, not product
logic). A mutant on a demo fixture would break many tests at once and so carries little information; padding
the registry to six would look better and prove less, so it was not done.

Battery 1272/1272; 3 new mutants, all KILLED.

## MU-REHEARSE-NARRATIVE — MIND run against a story with real structure (2026-09-17)

The largest standing gap is that MIND has never ingested a real screenplay. A real one needs a filmmaker and
rights, so this is the closest honest approach: an ORIGINAL screenplay written for the rehearsal, with genuine
narrative structure — a lie that persists and spreads, asymmetric character knowledge, an object that moves,
a setup that pays off and one that does not, and a revision. Clearly still synthetic; NOT filmmaker validation.

**NO PRODUCT DEFECT WAS FOUND.** All 14 surfaces returned 200 on narrative-shaped data; continuity flagged the
moving ledger (2 unexplained attribute changes); setup/payoff was exactly right ("the empty safe" PAID_OFF,
"Declan's four a.m. sighting" POSSIBLY_UNRESOLVED); the draft revision imported and reported all four
carry-forward statuses; the NL layer answered correctly.

**THE VALUABLE PART: the engine caught FOUR modelling errors that I made**, and every refusal was a real
narrative-logic guarantee rather than a technicality:
  1. `acquire()` refuses FALSE_BELIEF — a false belief is DERIVED from believing what the world contradicts,
     never asserted. (Verified it then derives correctly.)
  2. CONVERSATION requires a NAMED source character — you cannot record that someone came to believe something
     without saying who told them. NO TELEPATHY, firing on realistic data.
  3. "source character acquired it at the same instant; cannot have relayed it yet" — temporal causality in
     relay. This is precisely the kind of narrative-logic error script analysis exists to catch.
  4. "source character does not hold the proposition at that time" — you cannot relay what you do not hold.

**A FIXTURE LESSON, not a defect.** The first run reported ZERO dramatic irony. Investigated rather than
assumed: I had the audience learn the truth at the same moment the characters did, so nobody was ever ahead.
A POSITIVE CONTROL with the audience told early produced 9 irony moments, each against a character in
DOES_NOT_KNOW. The detector is correct; my fixture was.

**A CHARACTERISTIC recorded, not a defect.** Learning the truth does not silently retract an earlier false
belief: a character can hold both on record. That is consistent with MIND never inferring what a character did
with new information, and the filmmaker is shown both plainly rather than MIND guessing the lie was abandoned.

`tests/test_narrative_logic_guarantees.py` — 8 permanent tests pinning all four guarantees (with a positive
control for the accepted relay), the irony detector in BOTH directions, and the non-retraction characteristic.
Battery 1280/1280.

## MU-DORMANT-CAPABILITY-ANALYSIS — what is built but cannot fire (2026-09-17)

A finer-grained reachability audit than the module-level one: which public engine METHODS are never called by
any product surface. Result: **160 of 237**. That number alone would mislead, so it was categorised honestly —
66 are INPUT methods needing a data-entry surface that does not exist (a product-scope fact, not a defect), and
88 are READ methods that compute only.

**THE FINDING THAT MATTERS: dialogue integrity is complete and entirely dormant.** MIND can already
distinguish, for any line: a speaker who knows what they claim (`CONSISTENT`), one who holds a false belief and
repeats it (`SINCERE_BUT_FALSE` — wrong, not dishonest), and one asserting what they do not hold
(`POSSIBLE_LIE_OR_ERROR`, flagged with MIND's own note that "a lie may be intentional; an unsupported claim may
be a missing path"). Verified on the original screenplay: all three verdicts produced correctly.

It never fires because `scene_knowledge_audit` iterates `line["claims"]` — the propositions a line asserts —
and ingestion cannot populate that. A Fountain parser reads words, not claims. Confirmed by test: without claim
linkage the audit checks NOTHING; with it, every verdict appears.

**WHY THIS IS DECISION-RELEVANT.** The decision brief costed a model provider as "natural-language questions
beyond the 14 bounded intents". That undersold it. Claim linkage is exactly what a provider supplies — it reads
the prose and PROPOSES the claim; the deterministic engine then judges from recorded knowledge states. The
model reads; MIND judges. That is precisely the division of labour the provider contract was built for, needs
no change to any governance rule, and additionally feeds character arc/relationship/power analysis which are
built and sit at UNKNOWN for want of observations. The brief has been corrected.

Honest limits recorded: no provider is connected, so this describes what WOULD be unlocked; a provider
proposing claims gains no authority; and the INPUT-gated engines (staging, camera intent, production friction,
character observation) are NOT unlocked by a provider — they need a human to enter production reality, and no
model should invent it.

`mega/MIND_DORMANT_CAPABILITY_ANALYSIS.md` records the full analysis. 4 new tests pin the dormant capability so
it cannot rot: that the audit finds nothing without linkage, and that with it a sincerely-wrong character is
NOT called a liar and a flag is analysis rather than an accusation. Battery 1284/1284.

## MU-CLAIM-01 — waking the dormant capability, without a provider (2026-09-17)

The previous analysis found MIND's dialogue-integrity intelligence complete but unable to fire, and said a
model provider would supply the missing claim linkage. That was true but incomplete: **a filmmaker willing to
tag claims by hand had no way to do it either.** `record_line(claims=...)` can only tag a line as it is
created, and ingestion cannot populate claims — so every ingested line had an empty claims list forever. The
capability was not merely waiting on a provider; it was unreachable by anyone.

**Engine (additive):** `CharacterMind.record_claim(line_id, proposition, evidence_id, provenance)` attaches a
claim to an EXISTING line. What a line claims is a reading of the text, so it carries evidence and provenance
like any other observation; duplicates and unknown lines are refused. MIND never infers the claim itself — a
human records it, or a future provider proposes it, and either way the ENGINE judges the result.

**Surface:** `GET/POST /projects/<id>/scenes/<ref>/dialogue`, linked from the scene desk. Shows every line,
what it has been recorded as claiming, and MIND's verdict — CONSISTENT, SINCERE BUT FALSE ("believes it; it is
not so"), or POSSIBLE_LIE_OR_ERROR — plus the engine's own note that a lie may be intentional and an
unsupported claim may be a missing path.

**The honesty rule that mattered most:** an untagged line is shown as **UNTAGGED, never as CONSISTENT**. "An
untagged line is unchecked, not innocent." That is the same 'absence does not mean fine' discipline the
coverage surface uses, and it is mutation-guarded (`ws_untagged_line_reads_consistent`).

Verified end to end in the browser: tag Declan's line as claiming LEDGER_LOCATION=BOATHOUSE and MIND reads it
as SINCERE BUT FALSE — he believes it, it is not so — rather than calling him a liar. Cross-site POST refused
403; an incomplete claim refused 400 ("MIND will not guess what a line asserts").

**This changes the provider decision again, in MIND's favour:** the capability now WORKS today by hand. A
provider would make it fast across a feature rather than make it possible. That is a better place to be —
nothing is blocked on an external system.

5 new tests (163 in the workstation suite), 2 new mutants KILLED (ws_untagged_line_reads_consistent,
claim_recorded_without_evidence). Battery 1289/1289, live proof 34/34.

## MU-DORMANT-ANALYSIS CORRECTION — my own published figure was overstated (2026-09-17)

While looking for the next capability to surface, I found `cross_checks.heading_clock_consistency` — a
genuinely valuable check (a heading says CONTINUOUS but the anchors are hours apart) that my earlier audit had
listed as unreachable. **It is reachable**, via `platform.report("clock")`, and the scene desk already uses it.
I was one step from building a duplicate surface for a capability that already shipped.

**The audit was methodologically flawed.** It scanned only surface files, so any engine method reached
INDIRECTLY through platform dispatch was wrongly counted as unreachable. Corrected by following one level of
indirection:

  * published figure: 160 unreachable of 237
  * **accurate figure: 152 unreachable of 238** — 79 reached directly, 7 through platform dispatch

`mega/MIND_DORMANT_CAPABILITY_ANALYSIS.md` now carries the correction at the top, stating the flaw, the revised
numbers, and the fact that I nearly duplicated an existing capability because of it. The headline finding is
unaffected and stated as such: dialogue integrity was verified dormant by RUNNING it, not inferred from a count
— which is exactly why that finding survived and the count did not.

The document also now records that the dormant capability has since been woken by MU-CLAIM-01, so a provider
would make it fast rather than make it possible.

Verified while correcting: the clock check works correctly — CONTINUOUS with times [1.0, 6.0] is reported as a
CONTRADICTION, with the engine's own framing that "heading words are source evidence about order; anchors are
evidence about time; disagreement is reported, not resolved".

Documentation only; no product code changed.

## MU-ARC-01 — the knowledge arc, surfaced from data already held (2026-09-17)

Continuing the INPUT->READ pattern that MU-CLAIM-01 established. MIND's arc engine spans SEVEN dimensions
(BELIEF, GOAL, BEHAVIOR, RELATIONSHIP, KNOWLEDGE, EMOTION, AGENCY) and was entirely dark.

**First finding: it was NOT a defect that arc returned nothing.** `arc()` only walks propositions the CALLER
supplies — MIND does not decide what a character's arc is 'about'. Passing no propositions correctly yields
nothing. Checked the implementation rather than filing a bug.

**What that made possible:** the workstation already knows which propositions a character has acquisitions for.
Passing exactly those is evidenced, not guessed, and produces a real arc with NO new data entry. On the
rehearsal screenplay, Declan's arc reads:

    ledger location = boathouse : does not know -> false belief   at S2
    ledger location = safe      : does not know -> knows          at S6

— ignorance, through a false belief, to the truth. Derived entirely from records the workstation collects.

`queries.character_arc_view()` + a Knowledge arc section on the character page.

**THE HONESTY RULE, mutation-guarded:** the surface states it is **1 of 7 dimensions** and that the other six
need character observations nobody has recorded, "so MIND says nothing about them rather than implying a
complete arc". A knowledge arc is NOT a character arc, and presenting it as one would be the most flattering
lie this surface could tell. `ws_arc_implies_a_complete_character_arc` reduces the declared dimension count to
1 — i.e. claims the part is the whole — and is KILLED.

4 new tests (167 in the workstation suite): the arc derives the false-belief step and the learning step; the
surface declares its scope; only the character's OWN propositions are walked (Mara 1, Declan 2); and a
character with no knowledge records says so. Battery 1293/1293, live proof 34/34.

## MU-SECRET-01 — the secrets subsystem surfaced, and a real ledger inconsistency fixed (2026-09-17)

**Found:** MIND has a complete secrets subsystem — `define_secret`, `reveal`, `secret_status`, `reveal_report`
— giving exactly what a filmmaker tracks: who holds a secret, who is in the dark, whether the audience knows,
and where it breaks. It was exercised ONLY by the demo fixture. `secret_status` and `reveal_report` had ZERO
references anywhere. **Every demo project has carried invisible secret data since the demo was written.**

**A CONFIRMED DEFECT found while probing it.** MIND keeps two audience ledgers on purpose — knowledge tracks
STORY time, film tracks SCREEN order, because a film can reveal to the audience out of chronological order.
But `KnowledgeEngine.reveal(to_audience=True)` writes only the story-time ledger: the knowledge engine holds no
film reference, by design. The result was two surfaces contradicting each other about the SAME reveal —
`secret_status` said the audience KNOWS while `reveal_report` said DOES_NOT_KNOW.

FIX at the level that owns both engines, not by coupling them: `MindPlatform.reveal_secret()` writes both
ledgers. Verified: reveal_report now reads DOES_NOT_KNOW -> KNOWS, agreeing with secret_status. Without a
scene_ref there is no screen position, and MIND says so ("story time only") rather than silently recording half
the truth.

**Two frozen guards fired on me, and both were right.** `test_surface_is_versioned_and_frozen` refused the new
public operation until it was declared deliberately — so PLATFORM_API_VERSION went 1.2.0 -> **1.3.0** (additive)
with the frozen operations list updated and the reason recorded, rather than letting the public surface drift.
Then `test_all_mu_mutant_anchors_exist_in_source` caught the surface-drift mutant still anchored on "1.2.0".
Both are exactly the discipline these guards exist for.

**Surface:** `GET /projects/<id>/secrets`, linked from the project home — per secret: the fact, who knows, who
falsely believes, who suspects, who is in the dark, whether the audience knows, and where it breaks. Honesty
rule: "MIND does not infer that a character 'must have guessed' — silence is not knowledge", mutation-guarded
by `ws_secrets_infer_unrecorded_knowledge` (which empties the in-the-dark list, i.e. treats silence as
knowledge).

10 new tests (173 in the workstation suite), 2 new mutants KILLED. Battery 1299/1299, live proof 34/34.

## MU-FINAL-01 §007 — closing the four INPUT->READ chain breaks (2026-09-17)

The census found four desks displaying state nobody could enter. Each had a READ surface and ZERO product
input calls, so it could only ever show what a developer had inserted via Python:

  * production **frictions** (11 read refs, 0 input calls)
  * formal **requirements** feeding impossible() (7 read refs, 0 input calls)
  * sound **clearance** — §021's TEMP != CLEARED law, displayed but unsettable (3 read refs, 0 input calls)
  * character **arc**, six of seven dimensions (22 read refs, 0 input calls)

Four governed input paths added, each with the hardening guard, evidence and provenance, and honest refusals.

**THE GOVERNING RULE: what a PERSON asserts stays distinguishable from what the SCREENPLAY says.** Operator
input is attributed to an `operator:` source family, never to the screenplay, so a later reader can always tell
an assertion from the script's own evidence. Mutation-guarded by
`ws_operator_input_attributed_to_screenplay`, which disguises operator input as screenplay provenance.

Three more rules, each mutation-guarded:
  * **frictions and formal requirements are kept apart** — only FORMAL domains can be reasoned over, which is
    what lets impossible() PROVE a contradiction rather than guess. Entering SCHEDULE as a requirement is
    refused with the reason ("real-world pressures belong in frictions").
  * **KNOWLEDGE cannot be typed as an observation** (§010/§011) — it is DERIVED from recorded acquisitions,
    and accepting a typed knowledge state would let a person's assertion overwrite evidence.
  * **clearance vocabulary enforced** — TEMP / CLEARED / UNKNOWN only; "marking a cue CLEARED is a statement
    about rights, not about the edit; MIND stores what you assert and never infers it".

Verified end to end through the product: a friction recorded and shown as an observation; TWO contradictory
hard requirements entered by hand and MIND then PROVING the contradiction ("Boat cannot have location = dock
and storage at once") while refusing to say which to drop; clearance refused for an invalid state (400) and an
unknown cue (422); and two BELIEF observations producing a real second arc dimension
("trusts Declan -> doubts Declan", truth=OBSERVATION). All four refuse cross-site writes.

**An existing guard fired on me and was right to.** `test_contradiction_uses_entity_names_not_raw_ids` failed
because the new subject dropdown puts entity ids in `<option value="...">`. The ids are form machinery and the
reader sees "ALEX", so the assertion was testing the right property too bluntly — narrowed to VISIBLE TEXT via
a `_visible_text()` helper rather than weakened.

8 new tests (181 in the workstation suite), 4 new mutants ALL KILLED. Battery 1307/1307, live proof 34/34.

## MU-FINAL-01 §008 — one fact, many views, one governed meaning (2026-09-17)

Steering set the dominant invariant and named RETRACTION as the first-class adversarial case: creation paths
are strong, and the place systems usually start lying is AFTER the underlying evidence changes.

**Attacked before building.** Asserted a fact, had two characters come to know it, then SUPERSEDED the fact
mid-story and asked every view the same question.

**MIND PASSED.** The engine re-derives on read: Declan goes KNOWS -> FALSE_BELIEF the instant the fact is
superseded, and the character page ("falsely believes"), Ask MIND ("false belief ... falsely believes") and the
threads view all agree. No surface asserts stale knowledge. **There are no cached derived views to go stale** —
every conclusion is computed from canon at read time, which is why no workstation view can outrank the
canonical record.

**TWO FALSE ALARMS I RAISED AND WITHDREW, both my own error, both worth recording:**
  1. First attack superseded at t=2.5 when the last anchored scene was t=2.0 — so the page reporting KNOWS was
     CORRECT (at the latest anchored moment the fact was still true). Re-ran with the supersession inside the
     anchored range.
  2. Then flagged the page as disagreeing with the engine because it says "falsely believes" rather than the
     literal "false belief". The surface was right; my assertion was matching a token instead of a meaning —
     the same mistake the "uncovered" and "ent_" guards taught earlier.

Neither was a product defect. Both are recorded because a builder's false alarm is cheap only if it is
admitted.

`tests/test_cross_surface_consistency.py` — 7 permanent tests: engine and page agree before AND after
retraction; Ask MIND agrees; a sweep asserting NO surface claims stale KNOWS; retraction does not delete
history (the earlier state stays readable at its own story time, because a film is allowed to have been true
earlier); and a **negative control** proving derived state is computed on read — the same live client, with no
restart, must change its answer the instant canon changes.

Load-bearing proof: `ws_profile_serves_recorded_not_derived_state` makes the profile serve the last RECORDED
acquisition state instead of the engine's derived state — exactly the lie this section exists to prevent — and
is KILLED.

Battery 1314/1314, live proof 34/34.

## MU-FINAL-01 §055/§056/§058 — the adversarial film, and the defect it found (2026-09-17)

Built the mandated adversarial fixture: nonlinear chronology (a FLASHBACK scene), two BYTE-IDENTICAL corridor
scenes, a repetition that is deliberately NOT a setup, misleading dialogue, a secret, an object that moves, and
a structural revision that REMOVES one scene, REWRITES another and INSERTS a third.

**FIRST PASS PRESERVED BEFORE ANY REPAIR (§057):** `rehearsal/fixtures/ADVERSARY_FIRST_PASS.txt`.
First contact: all 8 scenes ingested with duplicate headings handled and the FLASHBACK marker retained; all 17
surfaces returned 200; with nothing anchored MIND reported honest UNKNOWN everywhere (coverage UNKNOWN, truth
ceiling UNKNOWN, clock "one or both scenes are not anchored"); and **the trap held — the repeated corridor line
did NOT become a setup** (§016: REPETITION != INTENTIONAL SETUP).

**THEN THE REAL DEFECT, which only the adversarial revision could expose.** A setup was marked on
`INT. CORRIDOR - DAY`. The revision removed a scene, so that scene ref now pointed at `INT. OFFICE - LATER`.
Carry-forward was RIGHT — it reported `carried=6 needs_review=0 mis_attached=2` and the drafts page said so.
**But the setup/payoff desk went on presenting that mark as current analysis with no warning at all**, reading
"first door sound — possibly unresolved setup — INT. OFFICE - LATER".

Two surfaces, two meanings, one mark: exactly the §008 invariant violation, and exactly §023's "no stale
analysis may masquerade as current truth" / §024's "MIS_ATTACHED beats false confidence".

FIX: `queries.untrustworthy_scene_refs()` reads the last revision's decisions, and `setup_payoff_view` flags
every element whose scene ref was repointed — "mis-attached — do not trust", with "must not be trusted as
current until reviewed". The flag is precise: elements whose refs were untouched are not smeared.

**A NO-OP MUTANT CAUGHT BY §060.** Steering asked for a derived-state cache mutant. My first version only READ
a cache that nothing ever wrote, so it could never serve a stale value — it "survived" for the wrong reason.
That is a no-op mutant to repair, not a finding to report. Repaired into a genuine read-write cache; it is now
KILLED, which confirms the §008 negative control really does catch a cache rather than merely appearing to.

4 new tests (20 in the consistency suite), 3 new mutants KILLED: ws_misattached_analysis_shown_as_current,
ws_untrustworthy_only_reads_mis_attached (silently trusting NEEDS_REVIEW and ORPHANED), ws_derived_state_cached.
Battery 1323/1323, live proof 34/34.

## MU-FINAL-01 §008 — the three remaining boundaries (2026-09-17)

**EVIDENCE RETRACTION — a real finding, same class as the mis-attached defect.** Advancing a source version
under a conclusion makes the Meta-Mind report it stale, with its own blunt rule: "stale derived state is never
published; re-derive from the current source version". It identifies the record precisely (store, record id,
recorded vs current version). **The character page was publishing such a conclusion with no marker.** MIND
saying one thing about a record while a surface said another.
FIX: `queries.stale_proposition_keys()` maps stale acquisitions to the propositions they back;
`character_profile` marks each affected row and the page shows "stale — source moved to v2" plus the rule
itself. History stays inspectable: recorded_version 1 / current_version 2 both remain readable.

**COUNTERFACTUAL ISOLATION — PASSED, cleanly.** A what-if left canon BYTE-IDENTICAL, the facts store kept only
the `main` branch, and the counterfactual id appeared on NONE of ten ordinary surfaces nor in Ask MIND. The
what-if's own page is the only place it exists.

**DRAFT ISOLATION — PASSED.** A revision retires scenes without leaving them presentable as current, and the
screenplay surface shows only live scenes.

**§060 DISCIPLINE, TWICE.** Steering asked for a derived-state cache mutant. My first version only READ a cache
that nothing ever wrote — it could never serve a stale value, so it "survived" for the wrong reason: a no-op to
repair, not a finding to report. Rewritten as a decorator-wrapped read-write cache; now KILLED, which confirms
the §008 negative control genuinely detects caching.
Then `test_all_mu_mutant_anchors_exist_in_source` fired twice as I edited mutated lines, forcing each mutant to
be re-anchored deliberately rather than drifting. Both were the guards working as designed.

8 new tests (24 in the consistency suite). 3 mutants KILLED: ws_stale_conclusion_published_unmarked,
ws_derived_state_cached, ws_profile_serves_recorded_not_derived_state (re-anchored).
Battery 1331/1331, live proof 34/34.

## MU-FINAL-01 §089 — the final gate caught a defect in my own tests (2026-09-17)

The first final gate run FAILED, and not intermittently: all three runs failed identically with
`ran=1339, matched=1336`. The battery passed when run directly, so the fault was in the gate's stricter
accounting — which is exactly what that accounting exists for.

Cause: **my new test files leaked open file handles.** `open(...).read()` without closing produced
`ResourceWarning: unclosed file` lines in verbose output, which broke the one-result-line-per-test invariant
the gate checks (§061: VACUOUS PASS != PROOF — a run whose result lines cannot be accounted for is not a
verified run).

Fixed with `with open(...)` in `test_cross_surface_consistency.py` and `test_temporal_and_firewalls.py`.
Verified the gate's own arithmetic directly: ran=1339, matched=1339, zero ResourceWarnings, OK present.

This is the third guard in this programme to fire on the builder rather than the product (after the frozen
public surface and the mutant-anchor check), and the third time the right response was to fix my work rather
than loosen the check.

## MU-FINAL-01 CLOSURE REPAIR — a survivor stopped the freeze (2026-09-18)

The final closure campaign produced a SURVIVOR: `ws_character_propositions_leak_across_characters`, a mutant
KILLED in fourteen prior campaigns. Under the closure directive a survivor is a finding, so the freeze was
STOPPED, reported, and not tagged around.

**Mutant validity proved before treating it as a finding** (§060): anchor_found=true, syntax_valid=true,
target_reachable=true, import_crash=false, bytes_changed=44064, battery_executed=true, battery ran 1339 green.

**Reproduced** in an isolated scratch copy (since destroyed): with the filter removed, VERA's profile listed
TOMAS's proposition — real cross-character knowledge contamination — while the entire 1339-test battery stayed
green.

**ROOT CAUSE, AND IT WAS MINE.** The mutant had only ever been killed INCIDENTALLY, by an assertion that no raw
`ent_` id appeared in a page's RAW html. §007 added a legitimate subject dropdown (`<option value="ent_...">`),
which correctly forced that assertion to narrow to VISIBLE text — and the accidental killer vanished with it.

**Classification: a PROOF regression, not a product defect.** The per-character filter is present and correct;
no surface leaks anything. What regressed was the evidence.

**Repair (test-only, no product change, no feature):** `tests/test_character_knowledge_isolation.py` — four
direct tests of the property itself: the helper, the profile, the timeline, and the rendered page. The mutant
is now KILLED.

The lesson is kept with the test: **a property covered by a side effect is not a property that is tested.**

## MIND-ULTRA-01 / S1 — journaled record persistence (branch `mind-ultra-01`, descendant of `d54de94`; frozen commits untouched)

Founder decision (12 Dec 2026): build MIND forward on a new descendant line — more capabilities, bigger scale, harder proof, a usable
product surface. S1 takes the scale item that every earlier pass recorded and left alone: ingest was O(n^2) because every record
rewrote its whole JSON document (MU-INGEST-CHARACTERISATION; MIND-NEXT-01 §016).

- **What changed.** `mind_universe/journal.py` (new): inside a bulk session a record is ONE checksummed, fsync'd line appended to a
  journal beside its document; the document is rewritten once when the session ends. `GovernedStore` gained `put_record`, `get_record`,
  `has_record`, `derived_index`, `bulk`, `compact`; `read_json` reads through a journal; `write_json` announces the replacement in the
  journal before replacing the document. Platform ingest is a bulk session; the four measured hot paths use it (dialogue lines, scene
  registration, scene lookup, entity lookup). Outside a bulk session every path is the pre-existing one, unchanged.
- **Why the durability decision still stands.** That decision kept per-record durable, atomic writes and refused to trade them for
  speed. Nothing was traded: each record is still one durable write, a torn append is never applied, and every crash point of a
  whole-document write resolves to exactly the old or exactly the new state. The two characterisation pins were updated deliberately,
  as their own text required.
- **Proof.** 13 new tests (`tests/test_mind_ultra_01_journaled_store.py`); 28 planted faults + 1 control registered in
  `scripts/mu_mutation.py` (`MIND_ULTRA_01_MUTATIONS`), each killed by an assertion in its named owner test, control survives
  (`evidence/MIND-ULTRA-01-S1-OWNER-AUDIT.json`). Measurements: `evidence/MIND-ULTRA-01-S1-SCALE-MEASUREMENT.json`.
- **Limits (open).** Creating a NEW entity is still one whole-document write. Records are set-only. A store holding journals (only
  possible after a crash mid-ingest) must be opened or compacted by this version before a pre-ULTRA build reads it. The full-battery
  mutation campaign (`mu_mutation.py --prefix ultra1_`) has not been run for these faults; only the owner audit has.
- **Assurance.** Builder-tested only. Not independently reviewed. No real screenplay ingested. Nothing here upgrades any earlier state.

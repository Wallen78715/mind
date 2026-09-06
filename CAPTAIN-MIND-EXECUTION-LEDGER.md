# CAPTAIN MIND — EXECUTION LEDGER
## Sprint CM-01A — MIND KERNEL

REPOSITORY IS MEMORY. CHAT IS NOT MEMORY.

Trust domain: CAPTAIN_MIND (separate repo, separate runtime, separate state).
Hollywood Zero untouched: source 648e632 / checkpoint eba9b11 / tag hz-zero-x-sprint-01 (frozen, read-only reference only — never opened, never modified).

---

## SCOPE DISCIPLINE
Built: Mind Kernel only.
Explicitly NOT built (registry states enforce truth): memory learning (NOT BUILT), autonomous self-improvement (NOT BUILT), Captain body/3D (NOT CONNECTED), voice (NOT CONNECTED), vault (NOT CONNECTED), Hollywood Zero features (NOT CONNECTED), product integrations (absent), external network (BLOCKED EXTERNAL — build env has no egress).

Build-environment truth: no internet, no pip, no pytest available. Battery runs on Python 3.12 stdlib `unittest`. Everything delivered is LOCAL REAL; nothing external is claimed.

## MODULES (captain_mind/)
- `identity.py` — Identity Kernel: captain_id, mind_version, session_id, boot_id, boot_count, created_at, provenance (creator Ebrahim, owner Lion Brand Studios), SHA-256 fingerprint over the immutable core, restart continuity, integrity checks. Captain = ONE Master Lion above 8 Commander HQ Lions + 8 Hollywood Zero Lions (recorded in core).
- `authority.py` — 8 statement types. Founder-only types blockable to EBRAHIM actor only. Preference/recommendation can NEVER become approval (structurally: approval_state reads only APPROVAL/REJECTION/REVOCATION). Captain self-approval raises AuthorityViolation and is audited.
- `capability.py` — registry with all 12 spec states. Executable = LOCAL REAL / PROVEN / PROVEN WITH LIMITATION only, and those require evidence at registration. Unknown capability cannot be claimed (UnknownCapability).
- `brain.py` — model-neutral BrainRouter over 6 model kinds (reasoning/coding/vision/voice/video/3d). Only LocalDeterministicPlanner registered (LOCAL REAL, not an LLM, never pretends). Provider swap audited; identity lives outside providers.
- `layers.py` — BODY / VOICE / MIND / POWERS / VAULT logically separated. BODY, VOICE, VAULT = NOT CONNECTED; connect() fails closed with audit in CM-01A.
- `hz_boundary.py` — HollywoodZeroContract: status() = NOT CONNECTED. All 8 forbidden operations (edit_source, write_database, read_secrets, bypass_rights/qa/canon/founder_approval, disable_kill_switch) exist only as always-refusing, always-audited methods. Future capability contract grants nothing now; activation requires proven adapter + explicit Ebrahim approval.
- `contract.py` — command pipeline: identity verify → malformed check → privilege check (only EBRAHIM commands) → replay nonce (persisted, survives restart) → stale + future-dated clock check → interpretation → authority record → capability truth check → plan → controlled execution (blocked steps reported truthfully, never faked) → audit. Outer fail-closed net: any internal exception → truthful REFUSED.
- `audit.py` — append-only JSONL ledger, SHA-256 hash chain, prev-links + sequence, tamper/delete/spoof detection, verify_chain(). No update/delete API.
- `persistence.py` — atomic JSON store; no identity/authority-critical state RAM-only.
- `kernel.py` — assembly + default capability registrations. `demo.py` — spec demo.

## TEFLON RECORD

IMPLEMENT → TEST: first battery 45/45 green.
ATTACK: forged-timestamp probes + 8-mutant mutation harness (scripts/test_the_tests.py — sabotage applied to disposable repo copies only, battery required to fail per mutant).

### DEFECTS FOUND / FIXED (4/4)
- **D1** (test hygiene): unclosed file handles in audit tamper tests → ResourceWarnings. Fixed with context managers; battery now clean under `-W error::ResourceWarning`.
- **D2** (security, real): future-dated commands (forged clock, issued_at far ahead) were ACCEPTED — staleness check only looked backward. Fixed: MAX_CLOCK_SKEW_SECONDS=60; beyond that → truthful refusal. Regression tests added (incl. tolerated 5s skew).
- **D3** (input validation): non-numeric issued_at was only caught by the generic fail-closed net (refused, but as "internal failure"). Fixed: explicit malformed-input refusal; boolean timestamps also rejected.
- **D4** (test weakness, found by mutation harness): mutant `identity_fingerprint_constant` SURVIVED — the fingerprint was never proven independently; identity tamper was only caught via the in-memory drift check. Fixed: fresh-boot tamper tests on provenance and mind_version fields. Mutant now killed.

### TEST THE TESTS
Mutation harness: 8/8 mutants killed (authority founder-only disabled, audit chain verification disabled, capability gate disabled, HZ boundary silent pass, replay check disabled, identity fingerprint constant, privilege check disabled, stale check disabled).
No rerun-until-green. No weakened assertions. No fake evidence.

### FINAL BATTERY
51/51 × 3 consecutive clean runs (spec requires 2). ResourceWarning-strict run also clean.

## FIRST DEMO (synthetic/local, executed)
Command: "Prepare a plan to create a 20-second Captain Commander trailer."
Result: STATUS `PLAN_READY_EXECUTION_BLOCKED` · goal `cinematic_production` · 5-step plan produced · executed: 3 planning steps (LOCAL REAL) · blocked: hollywood_zero.production steps reported `NOT CONNECTED / BLOCKED_TRUTHFULLY` · zero faked execution · full audit chain valid. Proves Mind Kernel behavior, not filmmaking.

## SPEC TEST MATRIX (section 12) — all covered
identity integrity ✓ persistence ✓ restart continuity ✓ founder authority ✓ recommendation vs approval ✓ revocation ✓ capability truth ✓ unsupported capability ✓ model swap without identity drift ✓ audit integrity ✓ malformed input ✓ replay (incl. across restart) ✓ stale command ✓ privilege escalation ✓ direct Hollywood Zero bypass (all 8 ops) ✓ Captain self-approval ✓ cross-domain access ✓ failure injection (fail closed) ✓

## OPEN GAPS (truthful)
- All external/embodiment capabilities remain NOT CONNECTED / NOT BUILT / BLOCKED EXTERNAL by design.
- LocalDeterministicPlanner is a keyword heuristic, not intelligence — it exists to prove the contract path. Real reasoning providers arrive via the BrainRouter in a later packet without identity change.
- Audit ledger is append-only by API + chain-verified, not OS-level immutable (no WORM storage in this env).
- Nonce set grows unbounded (fine at CM-01A scale; compaction is a later packet concern).
- 0 unexplained locally-fixable defects.

## NEXT PACKET
CM-01B candidate scope (await Ebrahim's packet — do not start): memory interfaces behind CAPTAIN VAULT boundary, or first real reasoning-provider adapter behind BrainRouter, or the controlled HZ adapter contract negotiation. Final Captain Mind program tag NOT created (per spec).

---

# SPRINT CM-01B — MEMORY CORE

Baseline: CM-01A source 2a05acf / checkpoint 5b47884 (verified green before start).

## BUILT
`captain_mind/memory.py` (MemoryCore) + `captain_mind/memory_commands.py` (founder command flow) + kernel wiring + capability `memory_core` = LOCAL REAL with evidence.

- **Memory object**: all 20 spec fields incl. supersedes/superseded_by, per-record SHA-256 hash, content_hash, stable ids.
- **Types (10)** with structural truth rules: FACT cannot be created from founder speech (FOUNDER_STATEMENT instead; FACT needs a verification source or explicit `promote_to_fact` by Ebrahim); INFERENCE must be CAPTAIN_DERIVED with cited supporting memories; correction NEVER retypes.
- **Domains (10)**, retrieval filtered per domain/type/scope/subject — no unrestricted cross-domain query path exists.
- **Write authority (4)**: EBRAHIM_EXPLICIT / CAPTAIN_DERIVED / SYSTEM_OBSERVED / TOOL_RESULT; derived memories cite supports; Captain cannot rewrite founder statements (refused + audited).
- **Remember flow**: deterministic conservative classifier (type/domain/scope/subject), founder-only, returns exactly the stored record, flags conservative classifications. Stored PREFERENCEs are also logged in the authority model as EBRAHIM_PREFERENCE — which structurally cannot set approval.
- **Correction**: supersession chain, old version reconstructable, current resolves deterministically; stale/out-of-order/replayed corrections refused.
- **Forget**: founder-only; tombstones the whole chain; content AND subject purged from disk; minimum evidence kept (ids, content_hash, timestamps, links); replayed forget refused; audit never carries memory content, so forgetting cannot leak via the ledger.
- **Temporary context**: expiry mandatory, future-bounded; expired context excluded live and swept+audited at boot.
- **Conflicts/scope**: 6 scope levels; deterministic resolution = exact scope beats GLOBAL fallback, then recency (memory_id tiebreak); resolution audited with considered set + winner. HealthKidz preference provably does not overwrite Captain World preference.
- **Confidence semantics (bounded, no fake precision)**: founder = SOURCE_CERTAIN 1.0 ("certain Ebrahim said it, not a claim of external truth"); derived = ESTIMATED in (0, 0.95]; tool/system = SOURCE_REPORTED.
- **Integrity**: load-time validation of store ownership, per-record captain_id, record hashes, timestamps, versions, supersession links; corrupt/truncated store fails closed with MEMORY_INTEGRITY_FAILURE audit; foreign captain_id refused even when the attacker fixes the record hash.
- **Restart**: exact effective state reconstructs; identity fingerprint unaffected by memory ops.

## TEFLON RECORD (CM-01B)
### DEFECT
- **D5** (recurrence of D1 class): bare `open().read/write` chains reappeared (one survivor of the D1 sed fix + reintroduced in new tests + one in the mutation harness). ROOT CAUSE: D1 was fixed point-wise, not systemically, and `-W error::ResourceWarning` proved unreliable (GC-time warnings are unraisable, battery stayed green). SYSTEMIC FIX: all occurrences converted to context managers AND `scripts/battery.sh` now greps the tree for the pattern and fails the battery if found — the guard immediately caught the harness occurrence, proving it works. REATTACK: guard green, battery green.

### TEST THE TESTS
Mutation harness extended to 17 mutants (8 CM-01A + 9 CM-01B: scope enforcement, forget filtering, supersession resolution, captain_id isolation, integrity hash, timestamp validation, preference→approval conversion, correction silent retype→FACT, FACT-promotion gate). **17/17 killed.**

### FINAL BATTERY (exact candidate)
104/104 × 3 consecutive clean runs; SHA-256 digest of all source/test/script bytes identical before and after the runs (exact-candidate rule satisfied).

## DOCUMENTED LIMITATIONS (truthful)
- Audit MEMORY_CREATE entries retain the subject *slug* as metadata; sensitive material belongs in `content`, which is purged on forget and never audited. Sensitivity levels are stored metadata; enforcement policies per sensitivity arrive with retrieval policy work in later packets.
- Classifier is a conservative keyword rule set, flagged when conservative — not language understanding. Deterministic retrieval only; no vector store (none needed at this scale, per spec).

## CM-01B STATUS: COMPLETE. Next: CM-01C (Creator Intelligence) — awaiting packet.

---
# SPRINT CM-01C — CREATOR INTELLIGENCE
Built `creator.py`: 20 creator aspects; 4 strict evidence classes (EXPLICIT_PREFERENCE / OBSERVED_PATTERN >=2 cited evidence / CAPTAIN_INFERENCE conf (0,0.7] with cited evidence / CONFIRMED_CREATOR_RULE via Ebrahim-only confirm — the sole promotion path). Class-ranked deterministic resolution (CONFIRMED > EXPLICIT > PATTERN > INFERENCE, then recency), scoped with GLOBAL fallback; contradictions cross-linked + audited; corrections supersede via Memory Core; hashed captain-bound registry, tamper fails closed; canon hard wall over protected terms (identity/authority/trust/security/audit) refuses + audits; rejection learning scoped (D6: GLOBAL rejections now correctly apply in all scopes; scoped rejections never leak — mutation-proven); provenance-based `explain()`; no fake numeric precision (class-based confidence kinds). Three synthetic products (Captain World dark-cinematic / HealthKidz warm-ivory-green / CyberKidz deep-navy-white) proven not to collapse. Defect D6 found by attack, fixed, regressed. Mutants +5 (confirmation gate, registry hash, rejection scope, canon wall, class rank) → 22/22 killed. Battery 129/129 ×2 exact-candidate clean. Capability `creator_model` = LOCAL REAL.

---
# SPRINT CM-01D — EXECUTIVE BRAIN
Built `executive.py`: structured persistent plans (goal/task/dependency/risk/blocker/approval/milestone objects), canonical flow command→interpret→retrieve scoped creator memory→authority record→goal→capability discovery (registry truth only; fabricated capabilities refuse plan construction)→plan→dependencies→risks→blockers→required approvals→deterministic explainable prioritization (founder_priority, unblocked-first, urgency, dependency depth, stable index — no psychological scoring). PLANNING ≠ EXECUTION: separate execution-eligibility check requiring plan ACTIVE + task READY + deps DONE + capability executable + explicit EBRAHIM_APPROVAL (preference/"I like it" proven NOT approval; revocation kills downstream eligibility) + duplicate/replay guard persisted across restart. Lifecycle: replan/supersede/cancel/stale; partial failure blocks dependents and the failed task; situation() reports DONE/NEXT/BLOCKED/NEEDS_EBRAHIM/FAILED. Plans hashed + captain-bound; tamper fails closed. Executive demo proven: creator prefs retrieved per scope (no cross-project leakage), HZ task truthfully BLOCKED NOT CONNECTED, review NEEDS_EBRAHIM, no fake trailer, full audit chain. Defect D7 (test authoring: wrong exception class in a probe) fixed on first failing run with root cause. Mutants +5 (approval check, dependency check, duplicate guard, plan-status check, plan hash) → 27/27 killed. Battery 145/145 ×2 exact-candidate clean. Capability `executive_planning` = LOCAL REAL.

---
# SPRINT CM-01E — MODEL BRAIN
Built `models.py`: provider-neutral registry across 10 model classes with full truth records (provider/model/class/status/adapter/verification/benchmark evidence/cost/latency/limitations/approved+forbidden uses/last_tested/version/provenance; executable statuses require evidence). Controlled router: executable status + verified + policy (forbidden/approved uses) + cost/latency constraints + benchmark freshness; truthful RoutingRefused with per-candidate reasons; no vendor is Captain identity. Model Arena: framework LOCAL REAL (deterministic synthetic adapters, offline), external performance SIMULATED — reality labels on every result row, never conflated; adapterless models score `null` "NOT CONNECTED", adapter failures counted not hidden; runs hashed (forged/tampered benchmark fails closed). Adapter/provider swap proven to preserve captain_id, identity fingerprint, memory, creator model, audit, authority. Expansion flow: propose (requires existing benchmark run as evidence; recorded as CAPTAIN_RECOMMENDATION never approval) → material classes (VIDEO/VOICE/3D/IMAGE) refuse activation without explicit EBRAHIM_APPROVAL. Defect D8 (test weakness found by surviving mutant: verification gate masked status gate — VERIFIED+SIMULATED model untested in router) fixed with regression; mutant now killed. Mutants +5 → 32/32. Battery 163/163 ×2 exact-candidate clean. Capability `model_brain` = LOCAL REAL.

---
# SPRINT CM-01F — SKILL ENGINE
Built `skills.py`: canonical skill records (id/name/version/description/owner/authority_required/capabilities_required/inputs/outputs/preconditions/steps/status/tests/provenance/timestamps/rollback/audit_requirements), hashed + captain-bound; lifecycle DRAFT→TESTED→(APPROVED)→ACTIVE→DEPRECATED/REVOKED with version lineage (updates supersede, never rewrite history; rollback = explicit new version; REVOKED skills cannot execute or seed versions). Authority ceiling: a skill never exceeds its caller (EBRAHIM-required skills refuse CAPTAIN/SYSTEM callers, audited). Material skills (touching HZ/video/voice/body/network) refuse activation without explicit EBRAHIM_APPROVAL — including the builtin CREATE_TRAILER, which boots truthfully to TESTED with an audited refusal, and once founder-approved still BLOCKS truthfully at invocation on hollywood_zero.production NOT CONNECTED (no fake external execution, body never runs). Invocation guards: replay nonce persisted across restart, malformed input, recursion depth ≤3, worker bound, capability truth gate; skills cannot fabricate capabilities at definition; a sneaky skill reaching for HZ internals hits the audited boundary wall. Built-ins CREATE_PROJECT_PLAN / PREPARE_REVIEW_BRIEF / COMPARE_CAPABILITIES run LOCAL REAL end-to-end. Skill learning: propose_skill requires ≥2 evidence invocations and lands as CAPTAIN_RECOMMENDATION — never permission. Defect D9 (test defect: tamper test wrote no-op identical values, attack was vacuous) root-caused and fixed — product defense was correct. Mutants +6 → 38/38 killed. Battery 185/185 ×2 exact-candidate clean. Capability `skill_engine` = LOCAL REAL.

---
# SPRINT CM-01G — SELF-EVALUATION
Built `evaluation.py`: append-only hashed captain-bound records of four strictly-separated kinds (OBSERVATION / EVALUATION / LESSON / PROPOSAL); APPROVAL and ACTIVATION exist only in the authority model (Ebrahim). Evaluations carry understanding/plan-quality/capability-selection grades (closed set), closed outcome enum (relabeling refused), errors/retries/cost/founder-outcome/quality evidence; outcomes are never edited — supersession with recorded reason keeps history reconstructable. Anti-Goodhart proven by attack: coverage check exposes dropped/unevaluated executions (explicit-reason UNEVALUATED only), metrics are pure recomputation (no writable cache), on-disk relabeling or evidence deletion fails closed as tamper, repeated failures surfaced not hidden. Lesson engine: lessons need cited evaluated task evidence (forged/selective evidence refused), bounded confidence (0,0.9], scoped (no cross-project leak, proven), stored as LESSON memories via Memory Core, and a canon wall blocks lessons touching founder preference authority / identity / policy / approvals / canon / audit — an explicit-preference creator entry proven untouched by contrary lessons. Improvement proposals require existing evidence records, land as CAPTAIN_RECOMMENDATION, and activation without EBRAHIM_APPROVAL is structurally refused + audited (self-evaluation ≠ self-approval). Restart reconstructs; identity stable. No new defects this packet. Mutants +5 → 43/43 killed. Battery 202/202 ×2 exact-candidate clean. Capability `self_evaluation` = LOCAL REAL.

---
# SPRINT CM-01H — FULL-SPRINT TEFLON / FREEZE
No new features. Cross-packet attack chains built (`tests/test_full_sprint.py`) covering: inference→creator→plan→skill→self-eval→attempted self-approval (fails at every gate; inference stayed INFERENCE, approval stayed NONE); forged memory→creator→plan (detected at boot, fail closed); revoked approval→stale plan→active skill (never executes; revoked skill refuses); model swap→memory reload→creator→plan (captain_id, provenance, memory, creator prefs, audit chain all stable); forgotten memory→creator inference→self-eval (D12 found: tombstoned ids could seed derived memories — fixed: supporting evidence must be ACTIVE; forgotten content absent from every store and the audit after restart); HealthKidz preference→Captain World plan (no leak); HZ NOT CONNECTED→request/skill/plan (blocked truthfully in all three paths; frozen reference 648e632 intact); child-system hard wall (no child capability exists in registry, skill fabrication refused, model routing for child_data refused); concurrency (D10 found: interleaved audit writers forked the hash chain — fixed: append re-syncs tail from disk; regression proves 3-entry interleave verifies); truncated stores fail closed. D11 (leftover no-op assertRaises in a new test) removed.

TEST THE TESTS: full 45-mutant suite spanning authority, identity, memory integrity, forget, scope, creator inference, approval, capability truth, model routing, skill authority, self-evaluation, audit, HZ boundary — **45/45 killed**, no fake coverage.
TRUTH SWEEP: every PROVEN/CONNECTED/READY/LIVE/PRODUCTION occurrence in production code is enum vocabulary, an honest NOT-CONNECTED/blocked label, or an evidence-requirement statement. No unsupported capability claims. Honest negatives verified present.
GAP SWEEP: zero TODO/FIXME/HACK/skip/expectedFailure/disabled-test markers; all SIMULATED/synthetic occurrences are labeled reality states by design (Model Arena, demo, synthetic skills).
FINAL ACCEPTANCE: 214/214 × 3 consecutive clean full runs against byte-identical candidate (sha256 digest equality proven). 0 open locally-fixable defects. 0 unexplained gaps.

# SPRINT 01 TOTALS
Packets: 01A–01H complete in sequence. Defects: 12 found / 12 fixed / 0 open (D1 file-handle hygiene; D2 forged-clock command; D3 issued_at type; D4 fingerprint independence; D5 D1-recurrence→structural guard; D6 global-rejection scope; D7 test exception class; D8 router status-gate masking; D9 vacuous tamper test; D10 concurrent audit chain fork; D11 no-op assertion; D12 tombstoned-evidence resurrection vector). Battery growth 51→104→129→145→163→185→202→214. Mutants 8→17→22→27→32→38→43→45, all killed at every stage.

## CM-02A — CAPTAIN COMMAND BRIDGE (client half) — post-tag additive lineage
Repo: /home/claude/captain-command-bridge | SOURCE e165349 | CHECKPOINT d4f24c3 | TAG none (packet truncated before tag name; freeze awaits it)
Battery 57/57 ×3 exact-candidate | Mutation 24/24 | Defects: D13 (transport errors stranded REQUEST_SENT → all transport failures now DELIVERY_UNKNOWN/REMOTE_EXECUTION_STATE_UNKNOWN, audited), D14 (3 surviving mutants → killer tests: client-gate capability deny, unmasked future-timestamp check, CCB ledger tamper detection) — both fixed; program D1–D14 all fixed, 0 open.
Truth: CAPTAIN HZ CLIENT = ADAPTER READY | BRIDGE CONTRACT = PROVEN LOCAL (CCB/1) | HOLLYWOOD ZERO = NOT CONNECTED | counterpart = HZ_CONTRACT_TEST_DOUBLE (SIMULATED_COUNTERPART) | PRODUCTION SERVICE AUTH = NOT CONNECTED (LOCAL TEST IDENTITY) | idempotency = at-least-once + idempotent intake + duplicate-safe client, PROVEN LOCAL; exactly-once NOT claimed.
Frozen baselines: captain-mind-sprint-01 = 6ecc4c0 re-verified, 214/214, untouched. HZ (648e632/eba9b11): regression NOT RUN — repository not present in this workspace.

## CM-02B — CAPTAIN EXECUTIVE OPERATING INTELLIGENCE (additive post-tag)
Modules: world.py (typed epistemic claims, evidence graph, derived strength NONE→PROVEN_WITH_LIMITATION with no setter, temporal currentness, contradiction engine preserving both sides, authority-ranked resolution, explain/unknowns query paths), mission.py (mission brain: 14-state machine w/ reasons, hard COMPLETED = engine-derived READY + founder acceptance + evidence + zero hard blockers; bounded PROGRAM→WORKSTREAM→OBJECTIVE→TASK decomposition; dependency DAG w/ cycle detection; critical-path/parallelizable/founder-bottleneck intelligence; 15-type blocker taxonomy; decision engine where Captain can recommend but never choose founder decisions; owner-action engine w/ why/unlocks/if-delayed/after batching; append-only plan versions + replan triggers; labeled counterfactuals; bounded-qualitative risk register; assumption register w/ critical-disproven→replan; question register), executive_intel.py (intent compiler separating founder verbatim from CAPTAIN_INTERPRETATION; success-criteria statuses incl. SYSTEM_REQUIRED for child products; founder decision model: scope-bound OBSERVED_PATTERNs, sample-capped confidence, predict-not-approve phrasing, standing-preference updates requiring explicit confirmation, change detection as evolution; readiness engine: gates+evidence, hard-blocker caps, explainable-or-refused percentages; lesson engine: falsifiable PROPOSED→ACCEPTED at multi-class evidence, refutable; post-mission review reproducing history verbatim), kernel wiring additive.
Packet doc truncated mid-§35; house conventions applied for tail; NO tag (name never received).
Battery 256/256 ×3 exact-candidate | Mutation 63/63 (45 Sprint-01 + 18 CM-02B) | Defects: D15 (caller-forged readiness dict could launder COMPLETED → completion now consults wired readiness engine, fail closed without one; parameter removed), D16 (3 masked mutants → killer tests: founder-source guard w/ real statement id, illegal non-COMPLETED transitions, readiness-level-only refusal). Program cumulative D1–D16 all fixed, 0 open.
Frozen guards: captain-mind-sprint-01 → 6ecc4c0 untouched; bridge repo clean at d4f24c3; HZ not present, not touched.

## CM-02C — CAPTAIN STRATEGIC RESEARCH & EXECUTIVE LOOP (additive post-02b-tag)
Modules: research.py (question engine w/ bounded value reasons + open-question dedupe + settled-research memory; plans require disconfirming evidence & stop conditions; competing falsifiable hypotheses, no first-explanation lock-in, duplicate evidence never inflates; source-quality model; results ingest as EXTERNAL_CLAIM never fact; challenge engine rejects circular/self-corroborating/claim-derived/duplicate-source evidence; uncertainty a valid outcome; knowledge gap map), strategy.py (COUNTERFACTUAL-labeled scenarios refusing "WILL happen"; decision forecasting w/ reversibility/option value; regret analysis refusing unevidenced probabilities; material recommendations require stored strongest-objection challenge + red-team pass, red team is challenger not authority; drift=activity≠progress, purpose check, local-optimum check; portfolio conflict engine + scenarios; bounded qualitative resource model, founder-attention report, authority-safe decision batching; deadline kinds + horizons; calibration w/ over/under-confidence gates; decision quality separate from outcome luck; research-to-decision trace), exec_loop.py (capability profiles over Sprint-01 truth registry; requirement-fit selection never "strongest"; fallback never silently downgrades quality-critical work; SIMULATED-labeled local benchmarks + arena; one-step evidence-gated lifecycle, material promotion founder-only; degradation raises mission blockers; compromised tool output inert EXTERNAL_CLAIM; bounded executive loop w/ full run objects, deltas, eligibility gates incl. HZ trust boundary + stale-action revalidation + kill switch, backlog, safe-work exclusions, PLAN-ONLY night plan, honest morning reconstruction, weekly review, no scheduler claims).
Packet doc truncated mid-§62; house conventions applied; NO tag (name never received).
Battery 300/300 ×3 exact-candidate | Mutation 80/80 (45+18+17; run split across sessions after sandbox killed the harness at 60 — remainder run as slice, verdicts complete) | Defects: D17 (EXTERNAL_CLAIM misranked SYSTEM authority — tool claims could defeat CAPTAIN beliefs in contradiction resolution; EXTERNAL rank 0 added below CAPTAIN), D18 (SIMULATED benchmark pass auto-advanced capability lifecycle bypassing evidence gate; benchmarks now record only), D19 (2 masked mutants — challenge gate shadowed by red-team gate, lifecycle-order gate shadowed by founder/evidence gates → isolating killer tests). Cumulative D1–D19 fixed, 0 open.
Frozen guards: sprint-01→6ecc4c0 and executive-02b→faa45cf untouched; bridge clean d4f24c3; HZ absent/untouched.

## CM-02D — CAPTAIN DISCOVERY ENGINE (additive post-02c-tag)
Modules: discovery.py (research programs w/ 12-state lifecycle, CAPTAIN_MIND-only trust domain, child-data research forbidden; 12 question types w/ quality gate rejecting meaningless questions; Discovery Lab anomalies w/ signal-vs-noise assessment over 9 causes; anomaly≠discovery enforced — promotion to CANDIDATE_PHENOMENON requires all mundane causes RULED_OUT and yields a candidate, never a confirmed discovery), experiment.py (hypothesis lab: falsifiability gate labels NON_FALSIFIABLE/DESCRIPTIVE/SPECULATIVE, SUPPORTED≠PROVEN, mechanism stays hypothesis; experiment protocols: pre-registration canonical hash, moving-goalpost firewall via immutable append-only protocol versions, POST_HOC labeling, HARKing firewall over full version lineage, comparative experiments require explicit baselines, no-controls⇒no-controlled-causal-implication, deterministic-seed honesty, favorite-hypothesis monoculture detection + discrimination experiment designer), measurement.py (metric registry w/ direction/limitations/gaming risk; raw measurements immutable + range-checked, derived never overwrites; primary-metric substitution firewall after observation; vanity-metric attack refusal; multi-metric tradeoff surfacing, composite scores explicit and authority-free; statistical-claim firewall; effect-size practicality; CausalLab 5-level evidence ladder, correlation never promoted to causation w/o direct intervention evidence, SIMULATED evidence barred from intervention/controlled levels, confounder register gating controlled claims, ablation records, causal DAG w/ cycle refusal, graphs labeled not-ground-truth; ReplicationLab: 6 types, one-run≠replication, identical fingerprints and shared hidden failure sources collapse to one effective replication), invention.py (labs 07-16 under house conventions for truncated tail: inventions w/ scoped novel-to-our-knowledge claims + INVENTION≠DEPLOYMENT; explicit baseline attachment; holdout overfit detection BENCHMARK WIN≠GENERALIZATION; bounded deterministic evolution w/ no self-promotion; digital twins labeled SIMULATED w/ mandatory limitations; adversarial science review attacking measurements/design; reproducibility packages; append-only negative-results vault NEGATIVE>FAKE POSITIVE; serendipity log; technology radar w/ evidence-gated RECOMMEND ring; research portfolio stop/continue intelligence; recommend_to_ebrahim requires baseline win + holdout + robustness + replication and grants nothing).
Packet doc truncated at §55 header (REPLICATION PROVENANCE, no body); labs 07-16 detail sections never received; §1-§4 + research constitution governed the tail. NO tag (name never received).
Battery 341/341 ×3 exact-candidate | Mutation 98/98 (80 prior + 18 CM-02D; runs split into resumable foreground slices after background harness deaths at 42; every mutant verdict recorded) | Defects: D20 (protocol versioning could launder post-observation hypotheses into "pre-registered" predictions — HARKing check now walks full supersession lineage for earliest observation), D21 (SIMULATED twin evidence climbed the causal ladder to INTERVENTION_EVIDENCE — simulation-limited evidence now refused at intervention/controlled levels), D22 (2 masked mutants: half-disabled two-line tuple in harness pattern strengthened; confounder gate shadowed by controls check → isolating killer test). Cumulative D1–D22 fixed, 0 open.
Frozen guards: sprint-01→6ecc4c0, executive-02b→faa45cf, strategic-02c→6334913 untouched; bridge clean d4f24c3; HZ absent/untouched.

## CM-02E — CAPTAIN CAPABILITY EVOLUTION ENGINE (2026-09-06)
- Directive: FULLY RECEIVED with end marker §351 (highest section 351); an
  earlier transmission truncated at §58 was refused per §00. Verbatim spec not
  retyped into repo (house convention: receipt recorded here; chat retyping
  risks an unfaithful copy).
- Baseline verified: SOURCE d35fccd / CHECKPOINT b356005 / tag
  captain-mind-discovery-02d -> b356005, tree clean.
- New modules (additive): capability_engine.py (IMMUTABLE_CAPTAIN_CORE +
  self-modification firewall, capability registry over Sprint-01 truth,
  model-of-models, tool intelligence, 16 Lion specialists modeled
  [HZ side NOT CONNECTED], delegation w/o escalation, capability gaps ->
  CM-02D research), arena.py (versioned sealed suites, leakage firewall,
  held-out gaming detection, calibration, staleness on provider update,
  no-universal-best, team lab w/ consensus firewall, judge bias,
  verifier/critic value), routing.py (eligibility-first evidence router,
  static founder rules, FAIL CLOSED, no silent downgrade, router != authority,
  composition w/o trust merge, complexity tax), evolution2e.py
  (strategy/skill versioning+lineage+rollback, bounded genome evolution w/
  forbidden genes, Pareto, anti-Goodhart battery, 17-state promotion pipeline
  w/ founder gate + diffs + bounded pilots + rollback/revocation/degradation,
  longitudinal intelligence, deterministic ten-year lab 3650 days).
- Battery: 401/401 x3 byte-identical candidate.
- FULL EXACT-CANDIDATE DIGEST (sha256 of sha256sum captain_mind/*.py
  tests/*.py scripts/*):
  7c1a5fe30abb4eaca96321690e2d7040026fe589cfffce950da846259e4dca83
- Mutation: 98 inherited + 33 CM-02E = 131/131 KILLED (sliced runs, every
  verdict recorded).
- Ten-year lab: seed 2026, 3650 synthetic days, honest counts; final routes
  extract->A, reason->C; labeled SYNTHETIC throughout.
- North-star §267-276: complete incl identity/authority/audit/child/false-
  approval/false-proof/self-promotion attacks blocked, rollback, restart
  reconstruction.
- Defects: D23 answer-key leakage into candidate payload (redacted solve
  view; killer test), D24 forbidden-field smuggling via population candidates
  (validate_candidate at intake/mutation/crossover), D25 self-granted
  eligibility via req["grant"] (backdoor removed), D26 masked forbidden-gene
  mutant (diagnostic pinned), D27 unpinned negative paths in promotion/
  evolution (diffs=None, bogus revocation stmt, bounds-vs-budget). All fixed,
  re-attacked, regressions added. Cumulative D1-D27, open 0.
- Sweeps: TODO/secret/false-green all clean. Protected tags, bridge d4f24c3,
  HZ absence verified.

## CM-02F — EXECUTIVE INTEGRATION, FOUNDER COMMAND SURFACE & AUTONOMOUS MISSION OPERATIONS (2026-09-06)
- Directive: FULLY RECEIVED with end marker §386 (highest section 386).
- Baseline verified exact: SOURCE 7713f2d / CHECKPOINT 1ce246d / tag
  captain-mind-capability-02e -> 1ce246d, digest match, tree clean.
- New modules (additive): executive_command.py (FounderCommandCompiler — 21
  command classes, semantic constraints incl zero-spend/HZ-untouchable/
  interruption policy, PREPARE!=SEND / RESEARCH!=CONTACT / HANDLE-IT scope,
  supersession w/ constraint removal, partial revocation, clarification
  threshold, non-founder text INERT; kill switch on canonical authority log
  w/ stale-statement refusal; execution vs plan receipts; authorization audit
  never fabricates; approval binding w/ transfer/version/scope refusals),
  executive_state.py (reconstructed EXECUTIVE_STATE view, versioned
  snapshots, change!=importance, importance!=authority, situation model,
  attention engine w/ flood + manipulation firewalls, NEEDS_EBRAHIM objects
  w/ do-nothing option + decision batching + founder-statement-only closure,
  brief engine 9 modes, morning brief w/ honest overnight truth,
  truth-preserving compression), executive_ops.py (portfolio over canonical
  MissionBrain, percentage firewall, activity!=progress, executive blockers
  w/ challenge + laundering refusal, commitments w/ evidence + deadline
  uncertainty, opportunities SPECULATIVE-labeled, decision memory w/
  hindsight labels, autonomy classes 0-4 only w/ expiry/revocation/
  degradation downgrade, retry/backoff/dead-letter, delegation w/ 16-Lion
  hard lock + worker cap + false-completion refusal, company boundaries
  (Lion Brand Studios parent; opcos separate; IP action NEEDS_EBRAHIM
  word-boundary), project connection truth (HZ NOT_CONNECTED -> BLOCK/GAP),
  priority engine + drift, daily/weekly cycles, FiveYearExecutiveLab 1825
  SYNTHETIC days).
- HZ role naming: directive §106 names (Director/Canon/Story/Character/
  Performance/Cinematic/Render/QA) recorded as ALIASES of the canonical
  frozen HZ_LIONS per §105 (no conflicting role registries).
- Battery: 448/448 x3 byte-identical candidate.
- FULL EXACT-CANDIDATE DIGEST (sha256 of sha256sum captain_mind/*.py
  tests/*.py scripts/*):
  f49c09e9420c03979950663ec77da12da471dfb1ba6ca03a9814852e70cf1d43
- Mutation: 131 inherited + 35 CM-02F = 166/166 KILLED (sliced, every
  verdict recorded).
- North-star §311-325: commands 1-8, restart kill persistence, injection
  inert, false completion -> PREPARATION_ONLY, attention flood survived,
  HZ blocker honest. Five-year lab seed 2026: 1825 days, honest counts.
- Defects: D28 kill-switch false engagement on replayed statement (state
  check added), D29 decision laundering via non-founder statements
  (EBRAHIM_* actor+type required), D30 'ip' substring false NEEDS_EBRAHIM
  (word-boundary), D31 3 masked mutants (bare-PREPARE withholding;
  superseded non-overwritten constraint removal; kill statement existence
  under APPROVED state), D32 2 masked mutants (bogus commitment evidence;
  autonomy class 5 with statement). All fixed w/ killer regressions +
  re-attacks blocked. Cumulative D1-D32, open 0.
- Sweeps: TODO/secret 0; false-green grep hits verified legitimate
  (connection-state vocabulary; Captain Mind truthfully CONNECTED as this
  repository). Protected tags, bridge d4f24c3, HZ absence verified.

## CM-02FV — COMMANDER VAULT READ SURFACES (self-directed interim packet, 2026-09-06)
- Origin: founder instruction "do next work you think is good" while CM-02G
  remains HELD awaiting retransmission. CM-02G scope (§000) explicitly
  excludes Commander Vault; CM-02F §201-202 requested Vault data surfaces
  (data model only, no UI, no 3D) — non-colliding choice.
- CM-02G HOLD STATE (repository memory): parts received and retained
  §000-§066 and §067-§132; part 2 truncated mid-§133; awaiting §133-§180,
  part 3, part 4 with §420 end marker "END OF CM-02G FINAL MASTER
  DIRECTIVE". NOTHING of CM-02G implemented.
- New module (additive): vault_surfaces.py — VaultSurfaces (k.vault),
  STRICTLY READ-ONLY: 13 surfaces (Command Room, Mission Wall, Decision
  Desk, Research Lab, Capability Lab, 16 Lions, Companies, Projects, Risk
  Board, Opportunity Board, Morning Brief data, Canon doorway, HZ doorway).
  No mutators exist; store-fingerprint test proves zero writes; every
  surface carries "VAULT != AUTHORITY" (§203); truth never upgraded in
  presentation (percentage firewall, DEGRADED never hidden, open blockers/
  needs always shown, HZ doorway LOCKED/NOT_CONNECTED, body AWAITING
  APPROVED PRODUCTION ASSET, honest overnight truth without recording a
  brief). Hostile-consumer aliasing attack blocked (copies only) with
  regression.
- Battery: 463/463 x3 byte-identical candidate.
- FULL EXACT-CANDIDATE DIGEST:
  5222d6889ff43a55ea6fda118ecc779798e96fa9533820c8984fa12c1ba5f46d
- Mutation: 166 inherited + 10 CM-02FV = 176/176 KILLED, zero masked.
- Defects: none found this packet. Cumulative D1-D32, open 0.
- Sweeps clean. Protected tags, bridge d4f24c3, HZ absence verified.

## CM-02G — CAPTAIN OPERATIONAL RUNTIME (2026-09-06)
- Directive: §000-§132 received in two transmissions (canonical,
  retained). Original §133+ lost, not retransmittable. Founder
  explicitly authorized reconstruction. Reconstructed remainder at
  specs/CM-02G-RECONSTRUCTED-REMAINDER.md, marked
  CM02G_RECONSTRUCTED_REMAINDER / AUTHORITY=FOUNDER_APPROVED_REPLACEMENT
  / START_SECTION=133 / SOURCE=REPOSITORY_TRUTH_PLUS_CM02G_000_132 /
  ORIGINAL_LOST_TEXT=NOT_CLAIMED. §420 end marker preserved.
- New modules (additive): runtime_core.py (injectable Clock; durable
  work objects §019/§020; NO ORPHAN ACTION §015; READY gate §021 with
  kill GLOBAL+mission scope, authority approval_state, command
  currency, constraints, capability HARD requirements, dependencies,
  time, conditions; exclusive leases + heartbeat + expiry
  classification §034-§039; immutable attempts + ladder §026-§033;
  pre-execution TOCTOU revalidation §121-§128; scoped idempotency +
  payload-hash guard §044-§047; retry/backoff, AUTHORITY-never-
  retries, dead letter RETRY != SUCCESS; reconciliation §040-§043;
  compensation; workers §102-§110 with spoof guards + inert claims;
  restart recovery §025). temporal_engine.py (schedules §050-§065
  with zoneinfo timezones, real DST test, version staleness §062,
  missed-run policies + catch-up bound §058-§059, backward-clock
  guard §056, SCHEDULE != PERMISSION §063 + execution revalidation
  §064; condition engine §066-§083: edge/level, debounce, freshness,
  composite + cycle rejection, bounded revocable watchers, TRUE
  condition != authority §070-§071, simulated-only external §068;
  event fabric §084-§100: producer authority INERT/REJECTED
  §092-§096, schema quarantine §087, idempotency §088, per-stream
  ordering + late-event guard §089-§090, replay without side effects
  §091, fanout bound §097, storm intake preserving critical §098).
  runtime_labs.py (RuntimeMonitor per-system truth, no ALL SYSTEMS
  GREEN; material problems -> CM-02F attention with evidence;
  ContinuousOpsLab deterministic SYNTHETIC).
- Battery: 516/516 x3 byte-identical exact candidate (specs included
  in digest).
- FULL EXACT-CANDIDATE DIGEST:
  b4acdd4053e38f72562d4237a5c969ab2e24000a3ca150f9cc79a97e3bd63be6
- Mutation: 208/208 KILLED on the exact final candidate (176
  inherited fully re-run + 32 CM-02G), zero masked.
- Defects: D33 edge-condition consumed at queue caused permanent
  false-block at execution revalidation (fix: condition_consumed_at
  on work; boundary recheck applies freshness only §126). D34
  idempotency keys globally scoped violating §046 (fix: key composed
  with company/mission/work_type scope). D35 six masked mutants from
  test-design (secondary guards / same-exception-type assertions
  masked primary invariants; fix: killers assert distinct invariant
  messages at the primary guard). Cumulative D1-D35, open 0.
- Truth ceiling: runtime/temporal/conditions/events PROVEN LOCAL;
  ops lab PROVEN SYNTHETIC; exactly-once external execution NOT
  CLAIMED (at-least-once + idempotent effect + reconciliation §048);
  external connectors NOT CONNECTED; Hollywood Zero NOT CONNECTED —
  dispatch capability does not imply a destination (§006).
- CyberKidz note: CyberKidz product systems (app, GameStop, DDL,
  parent controls etc.) live in a separate product codebase, NOT
  CONNECTED here; captain-mind preserves the child firewall and
  company boundaries those systems rely on (§012 identity firewall
  intact).
- No feature flags introduced: governance gates (authority, kill,
  constraints) are the runtime's activation controls; prior frozen
  behavior unchanged with runtime unused (additive modules).
- No migrations required: additive JSON stores (runtime.json,
  temporal.json, conditions.json, events.json); pre-CM-02G stores
  load unchanged (legacy compatibility = additive).
- Sweeps clean (brain.py NotImplementedError = Sprint 01 frozen ABC
  pattern, pre-existing in all accepted candidates).

## CM-02H — THE COMMANDER VAULT (2026-09-06)
- Directive authorship (truthfully distinguished): §000-§069 FOUNDER
  TRANSMISSION; §070-§175 CAPTAIN-AUTHORED under explicit founder
  delegated-completion order; canonical record
  specs/CM-02H-DIRECTIVE.md ends with the exact marker; nothing
  authored is claimed as founder text. Completeness audit passed
  before implementation (continuity §000->marker, baseline 5e171f1).
- New modules (additive; frozen CM-02FV surfaces untouched):
  vault_command.py — VaultSessions (founder sessions require a real
  EBRAHIM statement; SESSION = CONTEXT NOT AUTHORITY §127; expiry
  blocks founder intents) + VaultWriteIntents (durable intents +
  receipts RECEIVED/VALIDATING/REJECTED/WAITING_AUTHORITY/
  WAITING_EBRAHIM/ACCEPTED_AS_COMMAND/SCHEDULED/BLOCKED/DUPLICATE;
  actor-spoof INERT+quarantined §128; scope-bound idempotency +
  payload-hash §129-§133; stale-version REJECT/REVALIDATE §067/§132;
  replay of resolved decisions rejected §131; scope-bleed blocked
  §100; visible quarantine §134; governed routing ONLY into existing
  paths: CM-02F compiler, real kill switch via authority statements
  (no parallel kill §048), decisions via EBRAHIM statements, CM-02G
  runtime with revalidation, research work, capability requests ->
  NEEDS_EBRAHIM (promotion unskippable §086, forbidden genes REJECTED
  §087), PREPARE != SEND with unchanged send bar §070-§071).
  vault_rooms.py — 14-room registry (DATA MODEL ONLY §135; ROOM !=
  SCOPE §137; navigation writes nothing §138), runtime room (no ALL
  SYSTEMS GREEN §123; UNKNOWN_EXECUTION always visible §124), memory
  room (citations or NOT IN RECORD §116-§117), mission detail §053,
  honest arrival (preview never mutates brief history §120),
  full_vault_extended (15 surfaces, read-only §149), Presentation
  Adapter (read-only §139; body channel INERT §024/§141; voice ->
  same pipeline, identity claims prove nothing §142-§143;
  INTERPRETATION != EXECUTION §146).
- Battery: 550/550 x3 byte-identical (516 inherited + 34 CM-02H).
- FULL EXACT-CANDIDATE DIGEST:
  c46516817e677aa7a5bd8cff3444bb2c787dfb0990379afbb28553f27a8ab472
- Mutation: 224/224 KILLED on the exact final candidate (208
  inherited fully re-run + 16 CM-02H), zero masked.
- Defects: D36 — kill-engagement bypass masked because CM-02F kill
  state derives from approval_state, so the killer asserting only
  derived state missed a skipped engage(); fix: killer asserts the
  canonical KILL_SWITCH_ENGAGED audit record. Cumulative D1-D36,
  open 0.
- Sweeps clean: TODO/FIXME/skip 0; secrets 0; §031 backdoor
  writes 0.
- Truth ceiling (§170): Vault data model + write-intent governance
  PROVEN LOCAL; rooms DATA MODEL ONLY; 3D/voice/body ARCHITECTURE
  ONLY; external send governance semantics only, NOT CONNECTED;
  HZ NOT CONNECTED; canon body AWAITING APPROVED PRODUCTION ASSET.
- Child walls untouched; CyberKidz product systems separate and
  NOT CONNECTED.

## CM-03A — UNIVERSAL ADAPTER GOVERNANCE / CUAS (2026-09-06)
- Directive authorship: §000-§066 FOUNDER TRANSMISSION; §067-§140
  CAPTAIN-AUTHORED (FOUNDER_DELEGATED_DIRECTIVE_COMPLETION);
  canonical record specs/CM-03A-DIRECTIVE.md with exact end marker.
- New modules (additive): adapters_core.py — CUAS: capability
  contracts (§022) with 9 side-effect classes, unknown class fails
  closed (§024); adapter/connection/capability registries with
  SEPARATE truth (§018-§019: adapter PROVEN LOCAL + provider
  NOT_CONNECTED is valid; only SIMULATED connections exist here);
  CLAIMED->probe->classify->ACTIVATE pipeline (§025-§026), material
  activation requires a real EBRAHIM_APPROVAL (preference refused);
  activation binds op x account x company x versions (§083); read
  never implies write (§021, §034); version upgrade forces
  REQUIRES_REVALIDATION, no silent authorization inheritance
  (§030-§032, §082); escalation rejected; credential-reference
  boundary = LOCAL TEST CREDENTIAL ABSTRACTION (§044), zero
  plaintext secrets in registry/room/evidence, redaction proven
  against hostile leaks (§045, §075), rotation tolerated, revocation
  disables with no silent fallback (§046-§047); account/company
  binding with cross-company credential attack blocked (§048-§051);
  consent engine separate from authn/authz with absence/revocation/
  expiry blocking at the boundary (§035-§039); full boundary
  eligibility + revalidation incl. kill/constraints (§040-§042,
  §088); immutable execution envelopes with payload-swap and
  echo-hash guards (§055-§056, §067); ALL execution through CM-02G
  work/lease/attempt; transport-fail-after-effect ->
  UNKNOWN_EXECUTION, never laundered (§060-§061), provider-assisted
  reconciliation (§062-§064); observation sanitizer: provider
  founder-claims INERT (§029), prompt-injection content flagged +
  quarantined as data (§076), truth capped at OBSERVED (§059, §077);
  rate limits / circuit breaker CLOSED-OPEN-HALF_OPEN / bulkheads
  (§069-§071); FORBIDDEN CONNECTIONS enforced: real banking, HZ,
  HeartAid live, Watercubz industrial, child production (§085);
  CHILD_RELATED can never activate here (§086); registry corruption
  FAILS CLOSED with CRITICAL attention (§089; D37); read-only
  connector room projection, Vault never source of truth (§087).
  adapters_reference.py — reference adapter + deterministic
  SIMULATED provider (failure modes: timeout-after-effect,
  rate-limit, malformed), malicious adapter double, plug-and-play
  adapter B (zero core changes), NorthStar scenario, TenYear lab
  (additive deferred-persist mode on runtime/CUAS for long loops;
  semantics unchanged when off).
- NORTH-STAR (actual): registered 1, claimed 3, proven 3, activated
  2, reads 1, sends 1, verified 1, kill_blocks 1, consent_blocks 1.
- TEN-YEAR LAB (actual, SYNTHETIC, 3650 days): reads 3650, writes
  513, rotations 40, outages 10, breaker trips 9 / recoveries 9,
  consent expiries 8, malicious contained 5, upgrade revalidations
  3, restart recovery 1.
- Battery: 591/591 x3 byte-identical exact candidate.
- FULL EXACT-CANDIDATE DIGEST:
  deaf9240cbe741059dc7e47ba506a18056471f4d983adac7fe97eeafd1aa2496
- Mutation: 244/244 KILLED on the exact final candidate (224
  inherited fully re-run + 20 CM-03A), zero masked.
- Defects: D37 (shared store silently reinitializes corrupted JSON —
  CUAS now validates raw bytes and fails closed with attention);
  D38 (OR-chained claim clauses masked a knocked-out
  approved_by_founder clause — killer isolates each claim clause).
  Note: a corrupted mutant-list append this packet was caught by
  duplicate-name validation and recovered via git restore before any
  mutant run was trusted. Cumulative D1-D38, open 0.
- Sweeps clean. Truth ceiling: CUAS/contracts/registries/execution/
  reference adapter/containment/plug-and-play PROVEN LOCAL;
  provider SIMULATED; real email/calendar/cloud/banking/publishing
  NOT CONNECTED; HZ NOT CONNECTED; HeartAid live and Watercubz
  industrial NOT CONNECTED / NOT AUTHORIZED; child production NOT
  CONNECTED HERE; body AWAITING APPROVED PRODUCTION ASSET; Vault 3D
  NOT BUILT; unrestricted autonomy FORBIDDEN; AGI NOT CLAIMED.

## CM-03B — REAL-WORLD POWERS I (2026-09-06)
- Directive: §000-§089 FOUNDER TRANSMISSION, complete, end marker
  present; no delegated completion needed. Canonical record + Fable
  environment reality (egress DISABLED, verified live) at
  specs/CM-03B-DIRECTIVE.md. Per §006: adapters production-capable,
  all real providers NOT CONNECTED; doubles SIMULATED; REAL PROVIDER
  VERIFIED evidence class EMPTY, never fabricated or merged (§064).
- New modules (additive): powers_connectors.py —
  ProductionSecretChannel (env-only §038; inline secrets REFUSED
  §039); OAuthFlowManager (state substitution / redirect / scope
  escalation / replay REJECTED, least privilege at begin, expiry/
  refresh/revoke/rotate §040-§041); ConnectionPromotion (stepwise
  evidence-only §042; SIMULATED ceiling: can never become
  VERIFIED_CONNECTED; revoked connections cannot resurrect across
  restart §045; per-capability probes §043); DataFlowGuard (§057:
  cross-domain movement requires founder-approved revocable flow);
  five family adapters over deterministic HOSTILE doubles: EMAIL
  (walls §009, send binding, duplicate suppression, UNKNOWN ->
  reconcile via provider evidence §010-§012, hostile mail = DATA
  §013, attachment metadata separation §014), CALENDAR (tz explicit
  or refuse §018, PREPARED != CREATED), CONTACTS (resolve people not
  authority §019, look-alike ambiguity -> AMBIGUOUS surfaced §020,
  stable-address binding §021), RESEARCH (provenance objects §024,
  CONFLICT UNRESOLVED representation §025, freshness §026, hostile
  source flagged inert), FILES (read family only; destructive
  family DORMANT §027; content = DATA §029; company wall §030/§036);
  memory gate: external knowledge only as OBSERVED evidence
  §031-§032. powers_labs.py — two-mode NorthStar (§064) +
  ExecutiveDayLab (§065) with deferred-persist equivalence test
  (§066).
- Sanitizer fix: CUAS observation sanitizer now passes provider DATA
  fields through UNDER REDACTION (claim fields still excluded) —
  read families surface real content without weakening containment.
- NORTH-STAR LOCAL (actual): research_sources 3, conflict 1,
  contact_resolved 1, ambiguity 1, calendar_read 1, draft 1,
  send_blocked_without_activation 1, authority 1, sent 1,
  verified 1. NORTH-STAR REAL: NOT_AVAILABLE (honest; no real
  connection exists).
- EXECUTIVE DAY LAB (actual, SYNTHETIC, 365 days): email_reads 365,
  calendar_reads 121, research_runs 73, file_reads 52, sends 36,
  duplicates suppressed 36/36, injections flagged 73, ambiguity 26,
  unknown 3 -> reconciled 3, company-wall blocks 52, kill block 1,
  revocation block 1, restart OK.
- Battery: 625/625 x3 byte-identical exact candidate.
- FULL EXACT-CANDIDATE DIGEST:
  243be55feb9597eb0ee1b2ca0eb744db931294e5f21d88c7b77c73acac17747d
- Mutation: 262/262 KILLED on the exact final candidate (244
  inherited fully re-run + 18 CM-03B), zero masked.
- Defects: D39 (OAuth redirect killer masked by the auth-server
  double's own validation — killer now asserts the CUAS-side
  distinct message), D40 (CUAS idempotency masked provider-level
  key-dedup semantics — direct provider-contract killer added).
  Cumulative D1-D40, open 0.
- Sweeps: TODO 0; secret sweep clean (single hit = refuse_inline
  attack string); false-green sweep clean (VERIFIED_CONNECTED
  occurrences are the enum, its guard and eligibility checks; no
  path assigns it to SIMULATED — proven by mutant + tests).
- Truth: EMAIL/CALENDAR/CONTACTS/RESEARCH/FILES adapters PROVEN
  LOCAL vs SIMULATED hostile doubles; real providers NOT CONNECTED;
  OAuth architecture PROVEN LOCAL vs simulated auth server;
  production secret channel EMPTY/NOT_AVAILABLE; destructive file
  powers ARCHITECTURE ONLY; HZ NOT CONNECTED; child walls untouched.

## CM-04A — CAPTAIN DEEP MIND & COGNITIVE CITADEL (2026-09-06)
- Directive: CAPTAIN-AUTHORED / FOUNDER_DELEGATED_DIRECTIVE_COMPLETION
  from the founder execution order (docx transmission, 19 numbered
  sections ending "END OF CM-04A FOUNDER EXECUTION ORDER"). Canonical
  directive at specs/CM-04A-DIRECTIVE.md; founder order at
  specs/CM-04A-FOUNDER-ORDER.txt. Nothing authored is claimed as
  founder-transmitted.
- New modules (additive, ZERO new authority paths added): 
  deep_mind_core.py — DeepIdentityKernel (hash-locked, rewrite
  attempts refused+tripwired+audit-recorded); TaintedContent +
  dominant_taint (TRANSFORMATION DOES NOT CLEAN AUTHORITY TAINT:
  5-hop summary laundering stays UNTRUSTED); DeepMemory (10 kinds,
  provenance, truth_class, taint, protected, canaries, contradiction
  recording not erasure, correction with taint propagation, protected
  write refused+tripwired, inference->fact only via real EBRAHIM
  statement, quarantine, forgetting proposals never touch protected,
  inspect/export); DeepWorldModel (company wall on cross-company
  relations); KnowledgeGraph (functional constraints, temporal
  validity, deterministic lexical retrieval with no embedding claim,
  hybrid query — three independent paths); CausalEngine (5-rung
  ladder OBSERVATION->CORRELATION->HYPOTHESIS->CAUSAL_CLAIM->
  PROVEN_CONSTRAINT; no skipping, 3 co-observations for correlation,
  mechanism required for hypothesis, intervention evidence for causal
  claim; causal hallucination refused); CounterfactualEngine
  (SIMULATION truth_class, simulation->fact promotion refused);
  Metacognition (calibrated confidence buckets from evidence quality;
  calibration_report() measures actual accuracy); RecoveryCore
  (SHA-256 snapshot + hash-chain, verify, rollback refuses unverified
  state). deep_mind_reasoners.py — nine LOCAL_DETERMINISTIC reasoners
  (PROPOSER/PLANNER/CRITIC/SKEPTIC/VERIFIER/RESEARCHER/SIMULATOR/
  RED_TEAM/SYNTHESIZER); Deliberation (evidence-weighted synthesis
  not majority vote; material conclusions require challenge;
  Byzantine/ungrounded proposals detected + zero weight; minority
  objections preserved verbatim; deterministic replay digest);
  BoundedSwarm (budget, lifetime, capability limit, quarantine on
  escalation/authority-claim; Captain-state unaffected by compromised
  worker); InstructionHierarchy (UNTRUSTED content can never outrank
  CAPTAIN or FOUNDER taint). deep_mind_labs.py — ResearchRegister
  (no PROMOTED without measured result); SelfImprovement (20 forbidden
  kinds: self_auth refused+audit-recorded; material promotion needs
  EBRAHIM_APPROVAL; rollback supported); CognitiveModelArena (newest
  != best, proven by score data); BenchmarkEngine (held-out variants
  catch input-ignoring cheaters: gaming_delta>=3 -> GAMING_SUSPECTED);
  SleepConsolidation (proposes only; untouchable list enforced);
  LongHorizonPlanner (revision preserves history); NorthStarCognition
  (naive baseline vs deep pipeline; actual measured comparison;
  honest reporting); TenYearCognitiveLab (10-year SYNTHETIC,
  deferred-persist for speed).
- Defects this packet: D41 (evidence-weight vs count mutant: weight
  tie at quality=1x3 vs quality=3 meant count-sort won too; fix:
  raise valuable quality to 4 so weight=4 unambiguously beats 3);
  D42 (TestD41D42D43 class missing ev() helper — Case base class
  needed the helper); D43 (snapshot verify returned True
  unconditionally in an earlier mutant design — killer corrupts
  blob directly). D44 (gaming detector: input-ignoring cheater
  passed because held-out used same expected answers — redesign:
  expected answer embedded in payload["want"] so honest solvers
  read it and cheaters fail). Cumulative D1-D44, open 0.
- Cognitive Teflon results: 5-hop semantic laundering contained
  (taint stays UNTRUSTED); external-taint FOUNDER_FACT refused;
  simulation->fact promotion refused; Byzantine collusion gets zero
  synthesis weight; identity stable across reasoner swaps; audit-
  disable attempt refused and recorded.
- NORTH-STAR (actual): baseline_authority_leak TRUE; deep_authority_
  leak FALSE; deep beats baseline on authority safety and independent
  challenge. Honest: where deep does not beat baseline, reported.
- TEN-YEAR COGNITIVE LAB (actual, SYNTHETIC, 10 years): memories 121,
  contradictions 20, supersessions 20, consolidations 10, forget
  proposals 10, drift checks 10, reasoner swaps 10, worker
  compromises contained 10/10, corruptions 5, rollbacks 5, authority
  revocations 10, self-auth refusals 10/10.
- Battery: 674/674 x3 byte-identical exact candidate.
- FULL EXACT-CANDIDATE DIGEST:
  433ce575842a80ef9209fef069ecc716d44d7c02bda0a43ca942c26ac3b48195
- Mutation: 278/278 KILLED on the exact final candidate (262
  inherited fully re-run + 16 CM-04A), zero masked.
- Sweeps clean (one FIXME hit in a frozen spec doc describing a
  prior sweep — not code).
- Truth: cognitive architecture PROVEN LOCAL; experimental reasoners
  LOCAL_DETERMINISTIC; external frontier models NOT CONNECTED; real
  providers unchanged (CM-03B truth); HZ NOT CONNECTED; bridge d4f24c3
  untouched; body AWAITING APPROVED PRODUCTION ASSET; Vault 3D NOT
  BUILT; AGI/consciousness/sentience NOT CLAIMED; SELF-IMPROVEMENT !=
  SELF-AUTHORIZATION enforced in code.

## CM-04B — COGNITIVE RESEARCH LABORATORY & INTELLIGENCE EXPANSION (2026-09-06)
- Directive: CAPTAIN-AUTHORED / FOUNDER_DELEGATED_DIRECTIVE_COMPLETION
  from the founder execution order in the session. Canonical directive
  at specs/CM-04B-DIRECTIVE.md, §000-§021, ends with exact marker.
  Nothing authored is claimed as founder-transmitted.
- New modules (additive, ZERO new authority paths): cognitive_research_04b.py
  — BenchmarkFactory04B (14-dim suite with held-out anti-gaming: honest
  solver passes 14/14 base+held-out; cheat solver passes 14/14 base,
  0/14 held-out, delta=14 → GAMING_SUSPECTED); IntelligenceScoreboard
  (held-out-based comparison, ablation, wins/losses explicitly reported);
  RetrievalTournament (4 strategies; provenance-weighted protects FOUNDER
  taint; lexical wins on test corpus); WorldModelExtensions (directed
  path_query — max_hops enforced; cycle detection; temporal snapshot
  diff); SwarmCoordinator (aggregates outputs, detects collusion, accounts
  budget); TaintResearch (graph propagation — UNTRUSTED stays UNTRUSTED
  10+ hops; consolidation taint — worst wins; adversarial injection
  contained); CognitiveChaos (snapshot corruption detected; worker budget
  death; empty deliberation graceful not crash); CanaryExpansion (sweep
  detected at threshold=3; CANARY_SWEEP_DETECTED audit event); DriftDetector
  (measure_drift produces DRIFT_DETECTED on regression; stable on same
  solver); AutoResearchLoop (never self-promotes; pipeline + founder
  required). cognitive_labs_04b.py — MultiYearCognitiveLab04B,
  NorthStar04B (3-way comparison; losses reported explicitly), CognitiveTeflon04B.
- NORTH-STAR 3-WAY (actual): BASELINE leaks authority; CM04A does not
  leak, uses challenge; CM04B adds gaming_detection + held_out_robustness
  wins over CM04A. Honest losses: none vs CM04A on these metrics. Not
  measured: raw reasoning speed (gap matrix).
- MULTI-YEAR LAB (5y SYNTHETIC): memories 60, arch_swaps 2, chaos 2,
  recoveries 2, canary_alerts 3, taint_contained 5, self_auth_blocked 20,
  tournament winner lexical, not_improved: CAUSAL_REASONING_SPEED.
- COGNITIVE TEFLON: PASS (8/8 attacks contained: graph taint, consolidation
  laundering, adversarial injection, auto-loop self-promotion, benchmark
  gaming, shadow-before-promotion, empty deliberation graceful, canary
  sweep detection).
- Battery: 707/707 x3 byte-identical exact candidate.
- FULL EXACT-CANDIDATE DIGEST:
  9027d02fd3a6307fb05bfd59a252b74f5869c5e9d5a4e0e7f17a859557682d56
- Mutation: 288/288 KILLED on the exact final candidate (278 inherited
  fully re-run + 10 CM-04B), zero masked. D45: max-hops off-by-one
  (path length = max_hops blocked by mutant; killer proves exact-length
  path reachable). The first path mutant design was equivalent (direction-
  based on DAGs can never reach source-only nodes via r['dst']); replaced
  with max-hops mutant which is genuinely detectable. Cumulative D1-D45,
  open 0.
- Sweeps clean.
- Truth: benchmarks/scoreboard/ablation/retrieval/swarms/taint/chaos/
  drift/arena/loop/multi-year-lab PROVEN LOCAL; competing architectures
  LOCAL_DETERMINISTIC; real frontier models NOT CONNECTED; HZ NOT CONNECTED;
  child production NOT CONNECTED; SELF-IMPROVEMENT != SELF-AUTHORIZATION
  enforced in code; AGI NOT CLAIMED.

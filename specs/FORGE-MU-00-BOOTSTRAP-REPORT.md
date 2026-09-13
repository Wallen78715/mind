# FORGE-MU-00 BOOTSTRAP REPORT

Programme: Cinematic Mind × Captain Commander Universe (FORGE-MU)
Writer: Claude, isolated single-tenant sandbox session
Date: 2026-09-13 (UTC)
Truth ceiling: every line below is MEASURED unless marked INFERRED, ABSENT or UNVERIFIABLE.

Headline: the only repository on this machine is `captain-mind`. The Hollywood Zero
repository is ABSENT. All HZ-side discovery items (§005, §006, §008 HZ systems, §012, §013)
are therefore UNVERIFIABLE here and are reported as such, not reconstructed.

---

## 1. Repository truth
- Machine-wide search for `.git` directories: exactly one product repository,
  `/home/claude/work/captain-mind` (plus one irrelevant pip sdist cache).
- Origin: Founder-uploaded `captain-mind-FULL-TRANSFER-3018537_tar__1_.gz`
  (sha256 `0788eec900e30274…`), extracted read-only-in-spirit; original upload untouched.
- Hollywood Zero repository: ABSENT. No path, file or object matching hollywood / hz-* /
  zero-x exists outside the uploads folder.
- Anchor SHAs `f825ff8`, `1dcca7d` (HZ Wave E/F) and `648e632`, `eba9b11` (captain-mind's
  recorded HZ freeze reference): all ABSENT as git objects.

## 2. Live HEAD
`3018537ed5e2cc9ae651870de77bd1a2ae88b798` — tree `5960465fa527f7f1c02279d3734e1982a070bd15`
Subject: "CM-04B checkpoint (source 0c3e1b0): 707/707 x3 … 288/288 mutants, D1-D45 0 open"
Date: 2026-09-06 22:51:57 +0000

## 3. Current branch
`master` (source). Forge branch created this turn: `forge/mind-universe-01` (see §21).

## 4. Tree / index / untracked
`git status --porcelain`: 0 lines. Index clean. Untracked: none.
Only ignored `__pycache__` produced by battery runs. Stash list: empty.

## 5. Other worktrees
Before this turn: one (`master`). After: two — `master` at source root, and
`forge/mind-universe-01` at `/home/claude/work/forge-mind-universe-01`. No shared worktree
with any live HZ writer (none exists on this machine).

## 6. Active writer / process ownership
Process table (self-match-safe: this shell's PID/PPID excluded): firecracker init
(`process_api`), kernel threads, one `rclone` mount. No editor, git, python, watcher, or
second agent process. `jobs`: none. Conclusion: NO OTHER WRITER (evidence: process table,
single worktree, zero stashes, clean tree).

## 7. Protected / frozen refs (exact resolution)
13 tags, all resolved, none altered:
captain-mind-sprint-01 a889b8111740 · executive-02b 6a8207c7befb · strategic-02c ad3135110ca0 ·
discovery-02d 8cb91332b9ea · capability-02e a4c97f485bf3 · executive-integration-02f 47c3c2644eb9 ·
vault-surfaces-02fv 7419b781f03b · operational-runtime-02g ffeacf16819b · commander-vault-02h
0df91867ec6c · universal-adapters-03a 755150bfe853 · real-world-powers-03b 03e59fbfb2e7 ·
deep-mind-04a 4febc945e5ab · cognitive-research-04b c39b78d070f7.
Tag-set hash recorded before/after forge creation: unchanged.

## 8. Verified lineage
Ledger chain CM-01A … CM-04B is internally consistent (each packet: source commit → checkpoint
commit → tag). Independently re-verified at HEAD this session:
- Battery 707/707, three consecutive runs, all OK (~9 s each).
- Mutation harness: 288 declared; random sample of 14 run → 14 KILLED.
- Seven independently authored mutants (HZ status lie, silent refusal, revocation→approved,
  rejection ignored, unaudited authority violation, inference→fact gate removed) → 7 KILLED.
  One earlier "survivor" was an equivalent mutant (error-string only) and is discarded.
Not re-verified: the ledger's "exact-candidate digests" — the digest script is not in the
repo (see §18).

## 9. Current Hollywood Zero wave / status
UNVERIFIABLE. Directive text reports Wave E closed at f825ff8 and Wave F founded at 1dcca7d;
captain-mind's own record freezes HZ at 648e632/eba9b11 (hz-zero-x-sprint-01), far earlier.
None of these objects are present. No claim is made about HZ's current wave.

## 10. Architecture census (§008 list)
HZ-owned systems — Film DNA, Film Graph, Creative Brain, Director system, Director Position
Ledger, Consequence/blast-radius, Production Brain, Character/Scene/Shot state, Continuity,
Search/diversity, War Room, Why/lineage, Rights, Execution Fabric: ABSENT here (HZ repo missing).
Present in captain-mind and relevant to the forge:

| System | Owner module | Storage | Interface | Canonical/derived | Reuse |
|---|---|---|---|---|---|
| Authority | authority.py | authority.json | AuthorityModel.record/approval_state | canonical | SAFE via adapter |
| Audit | audit.py | JSONL hash chain | append/verify_chain | canonical evidence | SAFE, reuse directly |
| Capability registry | capability.py, capability_engine.py | JSON | states, EXECUTABLE_STATES, MATERIAL | canonical | SAFE via adapter |
| Identity | identity.py | JSON | fingerprint | canonical | SAFE |
| Memory (typed, provenance, tombstone) | memory.py, deep_mind_core.DeepMemory | JSON | scoped by captain_id | canonical (Captain) | pattern reuse only — Captain-bound |
| Knowledge graph / causal / counterfactual | deep_mind_core.py | JSON | KnowledgeGraph, CausalEngine, CounterfactualEngine | derived | pattern reuse; not film-typed |
| World model | world.py, deep_mind_core.DeepWorldModel | JSON | contradiction/promotion gates | canonical (executive) | PARTIAL — executive world, not film universe |
| Temporal engine | temporal_engine.py | JSON | zoneinfo/DST/missed-run | canonical (ops) | scheduling only; not story chronology |
| Project isolation | executive_state.py, adapters_core.py, memory.py | — | company walls, captain_id | canonical | pattern reuse; no film/universe ID |
| HZ boundary | hz_boundary.py | — | always-refuse + audit | canonical wall | KEEP INTACT |

## 11. Intelligence subsystem census (§009)
| Name sought | Classification | Where |
|---|---|---|
| Cinematic Mind | NOT_BUILT | mentions only (brain.py, executive.py) |
| Film Causal Graph | NOT_BUILT | CausalEngine exists but is generic/Captain-scoped → INHERITED_INFRASTRUCTURE (pattern) |
| Character Knowledge / Belief | NOT_BUILT | world.py has belief-ish contradiction logic → PARTIAL infrastructure |
| Audience Knowledge / Synthetic Audience | NOT_BUILT | no matches |
| Continuity Detective / Emotional Continuity Twin | NOT_BUILT | no matches |
| Setup/Payoff, Reveal, Information Flow | NOT_BUILT | no matches |
| Assumption Register / Uncertainty Heatmap | PARTIAL | strategy.py challenge + overconfidence gates; research.py rival/disconfirming checks |
| World Model / Universe / Knowledge Graph | PARTIAL (INHERITED_INFRASTRUCTURE) | deep_mind_core.py, world.py |
| Secrets | NOT_BUILT (narrative) | "secret" in repo = credentials only |
| Counterfactual branches | INHERITED_INFRASTRUCTURE | CounterfactualEngine (deep_mind_core) — sandboxed, not film-typed |
| Shadow Studio / Dream Room | NOT_BUILT | no matches |

## 12. Schema census
No SQL database. Persistence = `persistence.Store` reading/writing JSON documents by name;
audit = append-only JSONL. Introspection is therefore file-level. No duplicate-ownership or
orphan-table analysis is possible or needed at this base; HZ schema census UNVERIFIABLE.

## 13. Route census
captain-mind exposes no HTTP routes (no flask/fastapi/starlette; `routing.py` is model
routing, not HTTP). Route census for HZ (250→258 claimed) UNVERIFIABLE here.

## 14. Authority model (actual)
Actors: EBRAHIM, CAPTAIN, SYSTEM. Statement types: EBRAHIM_INSTRUCTION / PREFERENCE /
APPROVAL / REJECTION / REVOCATION (founder-only, enforced), CAPTAIN_RECOMMENDATION,
SYSTEM_POLICY, CAPABILITY_RESULT. Approval state derived only from founder statements
(preference/recommendation have zero effect — mutation-proven). Capability gating via
EXECUTABLE_STATES and MATERIAL flag; kill-switch statements in executive_state.
The verb/scope vocabulary (READ / PROPOSE / APPROVE / EXECUTE / KILL / DELETE / EXPORT /
CONNECT_PROVIDER / CHANGE_FILM_DNA / SPEND) is NOT an explicit enum. The forge must map its
verbs onto this statement model, not create a competing authority.

## 15. Epistemic model (actual)
Implemented truth classes: FOUNDER_FACT, OBSERVATION, INFERENCE, SIMULATION, EXTERNAL_CLAIM.
Taints: FOUNDER, CAPTAIN, EXTERNAL, UNTRUSTED (worst-wins, mutation-proven).
Confidence kinds: SOURCE_CERTAIN / ESTIMATED(0,0.95] / SOURCE_REPORTED.
Inference→fact promotion requires a real founder statement (mutation-proven).
The constitution's nine labels are NOT implemented as a type: FACT, CANON, CREATIVE_JUDGMENT,
CONFLICTED absent; HYPOTHESIS, PROPOSAL, UNKNOWN appear only as ad-hoc strings.
Nothing was added during discovery.

## 16. Capability registry truth
Per CAPTAIN-MIND-CHECKPOINT.json and CM-04B ledger: HZ NOT CONNECTED; real providers NOT
CONNECTED; external network BLOCKED; Captain body AWAITING APPROVED PRODUCTION ASSET; Vault 3D
NOT BUILT; frontier models NOT CONNECTED; AGI NOT CLAIMED.
Blender / Maya / Houdini / Unreal / GPU / ffmpeg / ffprobe / Pillow: NOT REPRESENTED in this
registry (HZ-side). Sandbox observation only, NOT capability truth: ffmpeg, ffprobe and
Pillow 12.1.1 binaries happen to exist in this container; blender/maya/houdini/unreal/nvidia-smi
absent. Presence in a sandbox does not make anything CONNECTED.

## 17. Test infrastructure
- `scripts/battery.sh`: hygiene guard (no bare open().read/write) + `unittest discover -s tests`.
- `scripts/test_the_tests.py`: 288 mutants, copy-to-temp, battery must fail; REPO path
  resolved relative to its own file (no hard-coded absolute paths anywhere in tests/code).
- 24 test modules, 707 tests, ~9 s. Temp-root isolation: 54 setUp/mkdtemp usages.
- Restart tests: test_identity_audit_restart + restart cases in 17 modules.
- Concurrency tests: one module (test_identity_audit_restart) uses threading.
- Master gate, schema census, route census, archive-restore tooling: NONE (not needed at
  this base; HZ-side tooling UNVERIFIABLE).

## 18. Known target-identity hazards
- Battery is cwd-relative and asserts nothing about repo root, HEAD or expected candidate
  (constitution §11.2 unmet). A green run from the wrong checkout would look identical.
- Ledger "exact-candidate digests" were produced by a script not present in the repo;
  they cannot be independently recomputed here.
- Mutation verdicts are binary (killed/survived); constitution §11.4 requires
  MALFORMED_MUTANT / HARNESS_ERROR / TIMEOUT / NOT_APPLIED distinctions.
- Results reported in §8 are bound to this session's explicit cwd invocation.

## 19. Project isolation model
Captain-side: memory records carry `captain_id` and reads filter on it (mutation-proven);
company walls in executive_state / adapters block cross-company joins (mutation-proven).
Film-side project_id / universe_id: NOT PRESENT anywhere. Must be a first-class key in U1.

## 20. Canonical ownership map (at this base)
| Subsystem | Canonical data | Derived data | Routes | Authority required |
|---|---|---|---|---|
| AuthorityModel | founder statements | approval_state | none (Python API) | EBRAHIM for founder-only types |
| AuditLedger | hash-chained entries | verify_chain | none | append-only, any actor; no delete |
| Capability registry | capability states | executable set | none | founder for MATERIAL activation |
| DeepMemory | Captain memories | consolidations, inferences | none | founder statement for fact promotion |
| WorldModel | executive world facts | contradictions | none | founder for revocation |
| HZ boundary | (none — wall) | refusal audit | none | forbids all HZ writes |
Universe/Mind must add: universe entities, world facts, film-derived reasoning — with zero
overlap of the rows above and zero canonical writes to HZ.

## 21. Forge path / branch / base SHA
SOURCE_ROOT `/home/claude/work/captain-mind` · SOURCE_HEAD `3018537…` · FORGE_ROOT
`/home/claude/work/forge-mind-universe-01` · FORGE_BRANCH `forge/mind-universe-01` ·
FORGE_BASE_SHA `3018537ed5e2cc9ae651870de77bd1a2ae88b798` · CREATION_TIME see
FORGE-MU-00-BASELINE.json. Created as a git worktree; master worktree untouched.

## 22. Baseline evidence identity
Baseline commit contains only: this report, FORGE-MU-00-BASELINE.json, and
specs/FORGE-MIND-X-DIRECTIVE.md (verbatim extraction of the Founder docx, sha256
`3fd4b536afb8c5b0…`). No product file changed. Post-commit verification (battery from
FORGE_ROOT, ancestor check, master/tag immutability) is recorded in the commit message and
the chat handoff.

## 23. Known limitations / blockers
1. Hollywood Zero repository ABSENT → HZ census, adapter binding, route/schema truth and
   "latest legitimate HZ lineage" all UNVERIFIABLE. Blocks MU Bridge and any HZ adapter
   beyond interface stubs. Does not block U1/M1.
2. FORGE-MU-01 full directive NOT RECEIVED; FORGE-MIND-01 chat text truncated at §060.
   The FORGE-MIND-X constitution (docx) is complete and captured.
3. This sandbox is non-persistent and network-disabled: the forge must be exported as a
   tarball every turn and re-imported next turn; real providers stay NOT CONNECTED.
4. Founder decision required: base FORGE-MU on captain-mind 3018537 (as done here,
   reversibly) versus waiting for an HZ checkout. Basing on captain-mind is consistent with
   its single-writer/evidence doctrine but means Universe/Mind inherit Captain-scoped
   infrastructure by adapter, not by shared tables.

## 24. Recommended first build package
M0/U0 — PROVENANCE / OWNERSHIP FIREWALL (buildable now, no HZ needed):
target-identity test (repo root + HEAD + candidate recorded in every battery run), isolated
runtime roots, mutation verdict taxonomy (§11.4), read-only adapter contracts to Authority /
Audit / Capability, and a zero-canonical-write fingerprint test proving Universe/Mind can
never write captain memory, HZ, or authority.
Then U1 — UNIVERSE FOUNDATION: stable entity identity, universe_id/project_id isolation,
temporal facts, relationships, events, world-state, provenance envelope (§3.2), the nine
epistemic labels as a real type (§3.1), source families (§3.3), versioning, counterfactual
branch primitives — interfaces only for cinematic reasoning.
Reasoning: everything here is independent of HZ; the two missing inputs (HZ repo, MU-01
text) gate M2+ and the Bridge, not M0/U1.

STOP POINT reached per FORGE-MU-00 §027. No product code authored. Awaiting CONTINUE.

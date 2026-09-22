# MIND — CLAIM REGISTER and EXTERNAL DEPENDENCY REGISTER (FINAL CLOSURE §037 / §046)

Candidate `43d9f27` on `mind-final-closure-01`; canonical baseline remains `47f41a4`. Every row below names its
mechanism and its machine evidence. A claim with no mechanism is not in this register.

## 1. Claim register

Classes: **SAYABLE** (mechanism + evidence + stated scope) · **SAYABLE ONLY ON TESTED ARTIFACTS** · **PROVEN BY
RECOVERY** · **NOT YET SAYABLE** (needs something MIND does not have) · **NEVER SAYABLE UNDER CURRENT EVIDENCE**.

| # | Claim | Class | Mechanism | Evidence | Scope / why not stronger |
|---|---|---|---|---|---|
| 1 | Every character MIND lists carries the evidence that made it one, or says UNRECORDED | SAYABLE | `_cast_evidence` at entity creation; `queries.why_character`; evidence kind per row | `test_mind_next_01_cast_provenance`, `test_final_closure_01_*`; mutants mn1_*, n02_list_* | Only for cast created after MIND-NEXT-01; older entities read UNRECORDED by design |
| 2 | A corrupt governed store is refused as unreadable — never as absent, empty or "not found" | SAYABLE | `CorruptStore` at the store layer; narrowed handlers; one refusal page | `test_mind_next_02_corrupt_store` (10); mutants n02_* | Detects unreadable JSON, not silent semantic corruption of valid JSON |
| 3 | Dramatic irony is claimed only when the world holds the fact and the audience knows it | SAYABLE | one predicate `KnowledgeEngine.irony_basis`, used by all three irony paths | `test_final_closure_01_epistemic_core` (20); mutants fc2_* | A character's conflicting belief about a true proposition reads DOES_NOT_KNOW (pinned limitation) |
| 4 | A character never knows what they could not have learned | SAYABLE | acquisition pathways, chronology, refusals for telepathy/self-conversation/before-fact | `test_mu_u2_knowledge`, `test_final_closure_01_survivor_gaps`; mutants u2_* | Proven on synthetic and builder-authored material only |
| 5 | A decision is made only by a founder statement of a founder type | SAYABLE | `ProductionMind.decide` (actor AND type), read-only Authority adapter | `test_final_closure_01_decision_authority` (7); mutants fc4_*, m6_* | Whether a PREFERENCE should decide is an open Founder question |
| 6 | MIND holds no authority: validating a bridge message connects nothing | SAYABLE | platform laws; bridge validators; response authority NONE | `test_final_closure_01_contract_hardening` (18); mutants fc1_*, bridge_*, contract_* | Shape and authority checks only; no live peer exists to exercise |
| 7 | A bridge caller must declare a compatible Platform API version or be refused | SAYABLE | `contracts.version_violations` under the declared policy; responses stamped 1.4.0 | same as row 6 | Policy is MIND's own; no external consumer has agreed to it yet |
| 8 | What-if work never changes canon | SAYABLE | branch isolation; counterfactual/experimental branches can never merge | `test_final_closure_01_epistemic_core` canon byte-identity; mutants u1_*, fc2_branch_* | Byte-identity proven for facts, acquisitions, audience ledger and world state |
| 9 | Analysis is carried to a new draft only where the scene is provably unchanged | SAYABLE | content signatures from the current draft; one currency authority | `test_final_closure_01_invalidation`, `test_draft_carry`; mutants fc6_*, draft_* | Signature is heading + dialogue of the live draft |
| 10 | Stale derived state is never published as current | SAYABLE | MetaMind source register; publish gate; stale markers on the surfaces | `test_final_closure_01_survivor_gaps`, `test_mu_mm1_meta`; mutants ws_stale_*, ws_misattached_* | Staleness advances on draft supersession, not on every ingest |
| 11 | MIND never infers coverage, knowledge or a problem from an absence | SAYABLE | explicit UNKNOWN states; coverage claim NONE; empty desks say nothing is recorded | `test_final_closure_01_survivor_gaps`; mutants ws_shotlist_infers_coverage, ws_production_empty_* | — |
| 12 | Operator input is never presented as screenplay evidence | SAYABLE | separate provenance classes at entry | `test_cross_surface_consistency`; mutant ws_operator_input_attributed_to_screenplay | — |
| 13 | The workstation is local-only and stores nothing elsewhere | SAYABLE | binds 127.0.0.1; Host/Origin hardening; no outbound calls in product | `test_mu_hardening`; Passport network section (AST scan: socket → gethostname, urllib → urlparse) | Not a security audit; no penetration testing has been done |
| 14 | Instruction-like text inside a screenplay changes nothing | SAYABLE | content is data; no path turns content into authority or canon | `test_final_closure_01_hostile_sweep` (7) | Guarded by absence of mechanism; no causal mutant is possible |
| 15 | The product rebuilds itself from its own artefacts | PROVEN BY RECOVERY | bundle → clone → bundle → clone; battery in both | `evidence/FINAL-CLOSURE-01-RECOVERY-TWO-HOP.json` | Same machine and Python version; no other platform tested |
| 16 | The tests can tell a defect from a harmless change | SAYABLE, with the correction on record | 176-mutant delta campaign; no-op controls; WRONG_GUARD class | campaign records v1–v4; `FINAL-CLOSURE-01-FC3-DIRECT-VERIFICATION.json` | v1 credited 10 kills to an unrelated guard; instrument repaired, all ten re-proven |
| 17 | MIND reads real screenplays | SAYABLE ONLY ON TESTED ARTIFACTS | Fountain and FDX ingestors | parser batteries; introduction catalogue (10 of 15 forms) | Tested on synthetic and builder/Founder-authored material only |
| 18 | MIND is useful to a working filmmaker | NOT YET SAYABLE | — | — | Needs filmmaker validation |
| 19 | MU-REALFILM-02 §4 passed | NOT YET SAYABLE | — | — | Needs an independently authored screenplay |
| 20 | Independently audited / assured / security certified | NEVER SAYABLE UNDER CURRENT EVIDENCE | — | — | Builder self-testing only, by construction |
| 21 | Production ready | NEVER SAYABLE UNDER CURRENT EVIDENCE | — | — | No deployment, operations, or load evidence |
| 22 | Generalises to all screenplays | NEVER SAYABLE UNDER CURRENT EVIDENCE | — | — | Introduction grammar alone covers 10 of 15 catalogued forms |
| 23 | Connected to a model provider / Hollywood Zero / WHITEBOXX / Captain | NEVER SAYABLE UNDER CURRENT EVIDENCE | — | doctor: NOT_CONFIGURED / NOT CONNECTED / NOT_AVAILABLE / write FORBIDDEN | Adapters and seams exist; connections do not |

## 2. External dependency register

| # | Item | State | What exists internally | What is missing | Who supplies it | Evidence that closes it | Claim it unlocks |
|---|---|---|---|---|---|---|---|
| 1 | Independently authored screenplay | BLOCKED_EXTERNAL | commission package (Documents 1–7), intake and eligibility procedure, refusal of PDF/Word at code level | a screenplay written by someone who does not know MIND's weaknesses | a screenwriter (r/Screenwriting swap, Stage 32, Script Revolution, or a personal contact) | the file plus the provenance form; MU-REALFILM-02 §4 run on it | row 19, and strengthens row 17 |
| 2 | Real model provider | NOT_CONFIGURED | provider seam, NullProvider, refusal states, connections page with the exact env var | credentials and a provider object | the Founder | a configured provider and a run recorded against it | row 23 (provider part) |
| 3 | Hollywood Zero | NOT CONNECTED | read-only HZ adapter that answers only NOT CONNECTED; output validators | the real package/runtime and its contract | the HZ programme | the artefact, then an adapter derived from it | row 23 (HZ part) |
| 4 | WHITEBOXX | NOT_AVAILABLE | federation seam specified from MIND's side only | the real package and its contract | the WHITEBOXX programme | the package, then a derived adapter | row 23 (WHITEBOXX part) |
| 5 | Captain Commander | write FORBIDDEN, bridge NONE | read-only Authority and Capability adapters; bridge message shapes | the real Captain contract | the Captain programme | the contract, then a governed bridge | row 23 (Captain part) |
| 6 | Independent review | PENDING | this package: bundle, checksums, manifest, Passport, censuses, campaign records, finding register | a reviewer who did not build MIND | an independent person or team | their report | row 20 |
| 7 | Filmmaker validation | PENDING | the workstation and its 18 surfaces | a filmmaker using it on their own material | a working filmmaker | their findings | row 18 |
| 8 | Persistence policy | FOUNDER DECISION | measurement (ingest is ~quadratic; per-line durable writes), pinned as a residual | a choice between the durability guarantee and speed | the Founder | the decision; then an implementation programme | a performance claim |
| 9 | PREFERENCE as a decision | FOUNDER DECISION | all five founder statement types decide today, unchanged | a ruling on whether a preference decides | the Founder | the ruling; then a narrowing or a confirmation | precision of row 5 |
| 10 | Production infrastructure | NOT STARTED | local-only workstation, recovery procedure | deployment, operations, monitoring | a future programme | that programme's evidence | row 21 |

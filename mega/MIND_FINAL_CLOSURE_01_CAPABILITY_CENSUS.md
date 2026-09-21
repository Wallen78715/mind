# MIND — FINAL CLOSURE / BEAUTY / FREEZE-GATE — §003 CAPABILITY CENSUS

Candidate under test: `1f20f82` (`mind-next-02-candidate`), on the unified repository (MASTER `47f41a4` canonical,
unchanged). Derived mechanically at the opening of `mind-final-closure-01`: 47 product modules, 72 test files,
1505 tests, 488 registered mutants (harness selection), 280 evidence files, 6 residual pins. Classification vocabulary is
the directive's. A row is PRESENT only where implementation, owning tests and mutation evidence all exist; PARTIAL where a
known limitation is pinned; UNKNOWN where the property has not been attacked directly on this candidate and becomes work.

| # | Capability | Class | Machine evidence (modules · owning tests · mutants) | Known limitation / what makes it UNKNOWN |
|---|---|---|---|---|
| 1 | Ingestion and revision handling | PRESENT, with pinned PARTIAL | `ingest.py` (57 mutants), `ingest_finaldraft.py` (7), `ingest_shotlist.py` (6), `draft_carry.py`/`draft_delta.py` (3+3) · `test_mu_ingest*`, `test_realfilm_*` (REPAIR-01/02/03), `test_draft_*`, `test_format_parity_and_determinism`, `test_mind_next_02_corrupt_store` (display text, CSV) | Introduction grammar: 10 of 15 catalogued forms supported (`INTRODUCTION_FORM_CATALOGUE` test); never-introduced all-caps-only speaker → unparsed (ACCEPTED_LIMITATION pin); one document per universe; PDF/Word refused by contract |
| 2 | Temporal / story-world modelling | PRESENT | `universe.py` (16), `film_mind.py` (25), `epistemic.py` (16) · `test_mu_u1_universe`, `test_mu_m1_film_mind`, `test_temporal_and_firewalls`, `test_epistemic_scale` | Story time numeric or None; no calendar dates (documented) |
| 3 | Knowledge / belief / audience state | PRESENT | `knowledge.py` (17), `character_mind.py` (21) · `test_mu_u2_knowledge`, `test_character_knowledge_isolation`, `lang_who_knows_leaks_future_via_nl`, workstation who-knows/irony mutants | §014 of the directive asks for direct owning checks on chronology, belief≠truth, audience≠character, irony derivation — re-proven as work (row 16) |
| 4 | Continuity | PRESENT | `production_mind.py` (19) · `test_mu_m6_production`, continuity/malformed-record tests (NEXT-02) | Attribute continuity within declared kinds; missing scene → unknown time, malformed record → error, corrupt store → refusal (proven) |
| 5 | Setup / payoff | PRESENT | `causality.py` (18), `editorial_mind.py` (13) · `test_mu_u3_causality`, `test_mu_m5_editorial`, `ws_setup_payoff_upgrades_orphan_to_fact` | "Likely payoff" never becomes "is payoff" — guarded by mutant; multiple-candidate / reordered payoff semantics to be attacked (§010 of PRE-EXTERNAL) — row 16 |
| 6 | Evidence resolution and WHY paths | PRESENT, with documented DECISION | `evidence.py` (7), `mind_language/explain.py` (3), `queries.why_character` (NEXT-01) · `test_mu_evidence`, `test_mind_next_01_cast_provenance`, `ws_why_fabricates_evidence_status` | Registry proves existence/resolution, not content integrity (recorded Founder decision BA) |
| 7 | Counterfactual / what-if isolation | PRESENT | `universe.py` branches · `u1_counterfactual_merge_allowed`, `u1_branch_shadow_ignored`, `ws_counterfactual_confuses_branch_with_main`, `test_character_knowledge_isolation` | Byte-identity of canon after branch activity: to be re-proven directly on this candidate (§13A.4 requires the proof to stay green) — row 16 |
| 8 | Revision invalidation / staleness | PRESENT; reconciliation UNKNOWN | `draft_carry.py`, `draft_delta.py` · `ws_stale_conclusion_published_unmarked`, `ws_misattached_analysis_*`, `ws_derived_state_cached` | §012 (PRE-EXTERNAL): whether more than one invalidation mechanism can disagree has not been audited — row 17 |
| 9 | Operator assertions and provenance | PRESENT | `app._operator_evidence`, `queries.py` · `ws_operator_input_attributed_to_screenplay`, `ws_observation_accepts_typed_knowledge`, `test_cross_surface_consistency` (29) | §5.2: operator assertion → screenplay evidence laundering, to be attacked through serialization — row 15 |
| 10 | Workstation / CLI / API surfaces | PRESENT | `app.py` (22), `queries.py` (38), `cli_entry.py`, `platform.py` (8) · `test_mu_workstation_app` (181), `test_mu_cli`, `test_mu_platform`, `test_mu_gate_scripts` | Platform API 1.3.0; 33 views; binds 127.0.0.1 only; Host/Origin hardening (`test_mu_hardening`) |
| 11 | Bridge validation | PRESENT; version policy UNKNOWN | `connections.py` (4), `adapters_readonly.py` (6), M0 firewall (`ownership.py` 20) · `test_connections`, `test_universal_adapters` (41), `test_mu_m0_firewall` | §5.1: whether a wrong or missing PLATFORM_API_VERSION fails closed at the bridge has not been proven — row 14 |
| 12 | Persistence / recovery | PRESENT, with pinned PARTIAL | `ownership.py`, `runtime_root.py` (7) · `test_operational_runtime` (53), `test_mind_next_02_corrupt_store`, scale characterisation | Per-line durable writes → ~quadratic ingest (RESIDUAL pin; measured, attributed); policy = FOUNDER DECISION; corrupt store ≠ absent (proven) |
| 13 | External / model / provider connectivity | EXTERNAL | `connections.py`, `mind_language/provider.py` (NullProvider) · `test_connections`, `test_mind_language` | MODEL PROVIDER NOT_CONFIGURED; HOLLYWOOD ZERO NOT_CONNECTED; WHITEBOXX NOT_AVAILABLE; Captain write FORBIDDEN. Not improvable internally |

## Directive-required artefacts not yet present (work, not gaps in MIND's reasoning)

| # | Item | Class | Action |
|---|---|---|---|
| 14 | §5.1 version-mismatch fail-closed; §5.4 authority injection by text; §5.3 WHY stripping / foreign-project evidence; §5.2 truth-class laundering through serialization | UNKNOWN → attack | positive control, negative control and causal mutation per property; survivors disclosed |
| 15 | §006 hostile-input sweep on this candidate (prompt-like instructions inside screenplay content, replay/duplicate writes, cross-project ids, concurrent/interrupted writes) | PARTIAL (hardening batteries exist from MU-HARDENING/ADVERSARIAL; not re-run as a targeted sweep on 1f20f82) | targeted sweep; refusal is the valid outcome |
| 16 | §014 knowledge/belief/irony direct proofs; §010 setup/payoff semantics; §13A.4 canon byte-identity under branch activity | PARTIAL (guarded by inherited mutants; owning direct checks to be named) | one owning check per property |
| 17 | §012 invalidation reconciliation | UNKNOWN | mechanical map of every invalidation path and its scope; adjudicate any two that can disagree |
| 18 | §009 unplug / replacement proof | PARTIAL (`test_connections` proves NOT_CONFIGURED; umbrella-side "MIND NOT AVAILABLE" degradation not proven) | prove core operation with every optional adapter removed |
| 19 | §010 Brain Passport | NOT PRESENT | derive from verified machine truth only |
| 20 | §011 domain-neutral core map | NOT PRESENT | map only; no refactor |
| 21 | §013A Beauty Final | NOT PRESENT | presentation-only, after fingerprinting semantics; beauty truth gate |
| 22 | Decision-authority narrowing (PRE-EXTERNAL §013 / the other session's c5ac9ba work-in-progress) | UNADJUDICATED | the Founder ruling in c5ac9ba is a governance text to preserve; the product change is adopted only after verification under observation, attributed as ADOPTED |
| 23 | Persistence bounded-batch prototype (PRE-EXTERNAL §008/§016) | DEFERRED unless authorised by this programme's scope | measurement stands; prototype off-canonical only if the closure scope permits; policy remains the Founder's |
| 24 | §017 disposable temp-dir leak (15 of 48 test files use `mkdtemp` without cleanup) | INTERNALLY CLOSEABLE (test infrastructure) | repair the test infrastructure; product unchanged |

Rows 14–18 and 24 are the work programme in order; 19–21 follow; 22–23 are adjudicated, not built, unless the scope says
otherwise. No row above counts as PRESENT on the strength of prose.

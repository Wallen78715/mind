# MIND-NEXT-01 — CENSUS AND PROGRAMME REPORT

Branch `mind-next-01`, opened from the canonical MU-REALFILM-REPAIR-03 handoff `9a2768a` (bundle sha256 re-verified
before branching) in its own worktree. Directive sha256 `024225b438a1219842d59e8ea5702b4664b966ed2aad2cf6e1d7613bc33df3f8`.
Writer: Claude Sonnet, SOLE_WRITER before the first product byte. `mu-realfilm-repair-03` untouched throughout.

**Firewall (§005/§027), first:** MU-REALFILM-02 §4 is OPEN / BLOCKED_EXTERNAL — INDEPENDENT SCREENPLAY REQUIRED.
Nothing in this programme touches it. Every fixture below is synthetic; Last Beach remains `INDEPENDENCE: NONE`.

## 1. Census (§003/§004), recomputed from the machine at `9a2768a`

- Tests 1447 → 1471 at close. Registered mutants 460 → 473. Modules: 32 `mind_universe`, 51 `captain_mind`,
  6 workstation; 289 classes; 33 workstation views; 6 → 7 directives; 274 tracked evidence files.
- The repository's own registry (`mega/MU-MEGA-CAPABILITY-REGISTRY.json`, bound to `0358d58`; regenerating it at the new
  head changes only its timestamp — the content is stable): **29 capabilities, 27 engines**, in the repository's own
  states — 22 IMPLEMENTED_AND_BUILDER_VERIFIED; 5 IMPLEMENTED_WITH_LIMITATION (`source.ingest`, `source.evidence_registry`,
  `meta.mind3`, `firewall.process_forensics`, `firewall.readonly_adapters`); 2 EXPERIMENTAL_QUARANTINED
  (`lab.audience_belief_sim`, `lab.narrative_dynamics`).
- Layers present: U1 epistemic/world · U2 knowledge · U3 causality · M1 film · M2 character · M3 staging · M4 camera ·
  M5 editorial · M6 production · M7 decision · MM1–3 meta-audit · X1/X2 cross-checks · M0 firewalls · EVR · ING · CLI · LAB.
- Completion matrix (115 wave cells): 81 verified, 46 with limitation, **12 DEFERRED_BY_ARCHITECTURE**, **1
  BLOCKED_EXTERNAL**, 2 NOT_APPLICABLE, 0 hidden states.

**The 12 deferred-by-architecture cells, enumerated (not built — recorded):** AA theme interpretation (would be
CREATIVE_JUDGMENT over evidence) · AC tone lens · AH genre lenses · BA integrity verification separated from content
access in EvidenceRegistry (a DECISION, recorded) · BD CIRCULAR_POPULATION open as a class, mitigated by the census
cross-check · BE BRITTLE_STRING_MATCH open (proof-coverage token map) · BL no large-work measurement (1-CPU sandbox) ·
BP bridge contract not specified beyond read adapters · BQ HZ output contract unspecified, HZ absent · CA Founder
briefing engine not built · CB not-a-decision filter not built · CD creative brief generation not built.

**Blocked external:** BG `REAL_SCREENPLAY` — §4. **Experimental:** the two LAB modules, quarantined. **External
systems (§021):** Hollywood Zero absent (NOT CONNECTED by design); Captain Commander and WHITEBOXX separate; no adapters
invented.

## 2. The frontier, selected by evidence (§006/§007) — a defect, not just a gap

Tracing where REPAIR-01/02/03's parser outputs went: `"introductions"`, `name_aliases_applied` and `display_text` were
consumed by nothing outside `ingest.py`; the workstation discarded the ingest report after import; and every CHARACTER
entity — including a silent, introduced-only one — was persisted with the constant derivation `'character cue in S1'`.
The real evidence was computed, dropped, and replaced by a false reason (§008: confidence recorded as evidence). No view
could answer *why is X in the cast, why is QUINN the same person, why was GUARD/HALT. not a speaker*.

§007's questions, answered: **new question** — by what evidence is each cast member a character; **existing question
answered better** — the cast itself, now with its reasons; **evidence consumed** — what ingest already produces;
**epistemic type** — OBSERVATION, no inference; **authority** — none; **persists** — truthful provenance on the entity
and workstation bookkeeping, never canon; **on failure** — degrades to today's behaviour, UNRECORDED rather than
invented; **proof** — tests, named-killer mutants, the Last Beach cast's ten real derivations.

## 3. Three slices, one programme

| Slice | Commit | What changed | Tests | Mutants |
|---|---|---|---|---|
| 1 Cast provenance | `de75fc4` | `_cast_evidence()` builds the derivation from cue lines, introduction (form, line, description) and alias resolution (alias, kind, source introduction); `Universe.add_alias` gains an additive `evidence` field; envelope shape unchanged | 10 | 4 |
| 2 Why is this a character | `0bd7559` | `queries.why_character` (pure read of the persisted entity, OBSERVATION, UNRECORDED fallback); a card on the character page; `derivation`/`alias_kinds`/`alias_evidence` in the CLI characters report | 6 | 3 |
| 3 What ingest saw but did not make canon | `3a52823` | `display_text` in the ingest report; `ProjectRegistry.record_ingest_observations` (unparsed with the parser's reason, display text, per source version, replaced on every import); both import paths; a project-home card | 8 | 3 |
| Test defect fix | `256a4ae` | one named killer strengthened (see §5) | — | — |
| §007 answer sheet | `93ee71a` | CB not built (§029.3 stop: what counts as a decision is authority architecture); CD not built (weak answers); CA scoped as read-only composition | — | — |
| CA Founder decision brief | `9978c49` | `queries.founder_decision_brief`: open/blocked/overdue decisions, MATERIAL unknowns with the decisions they would change, unlinked unknowns as UNKNOWN, load-bearing assumptions with invalidation triggers; DERIVED_VIEW, authority NONE, nothing persisted, empty registers stated; a 'What needs your decision' section on the briefing page | 8 | 3 |

Product delta for the programme: `ingest.py`, `universe.py` (+3), `queries.py`, `app.py`, `projects.py`, `mu_cli.py`,
three templates — 9 files, +187/−12. Battery 1479/1479.

On the reproduction fixture the change reads: `CAPTAIN COMMANDER → introduced in S1 at line 3 (INTRO_LINE_INITIAL,
description: 'the lion, watches the door.')` — no "cue"; `MARA QUINN → character cue 'QUINN' in S1 at line 10;
introduced … line 13; 'QUINN' resolved to 'MARA QUINN' as NAME_VARIANT of the introduction in S1 at line 13`. On the
Last Beach artefact all ten cast members carry distinct, specific derivations; REPAIR-03's accepted limitation
(`GUARD`/`HALT.`) is now visible to the operator with the parser's reason — which is what that limitation always assumed.

## 4. Evidence (§025)

- `evidence/MIND-NEXT-01-DELTA-CAMPAIGN-3a52823.json` — every mutant whose target file changed since `9a2768a`: 46
  workstation, 18 ingest, 15 universe, 10 REPAIR-03, 9 REPAIR-02, 6 REPAIR-01, 10 MIND-NEXT-01, 9 other. Baseline
  GREEN 1471/1471. **123/123 KILLED**, 0 survived, 0 malformed, 0 timeouts; all 123 changed reachable, compilable bytes.
  Three programmes' parser kills and all workstation and universe kills stand on top of this programme's changes.
- Named killers for the 10 `mn1_` mutants checked against the recorded failing lists (capped at 5 by the harness) and
  directly where capped: 9 of 10 verified; the tenth is §5.
- `evidence/MIND-NEXT-01-SUPPLEMENTARY-mn1_why_query_drops_alias_evidence-256a4ae.json` — the corrected killer,
  SHA-bound: KILLED, named killer recorded.
- `evidence/MIND-NEXT-01-MN1-CAMPAIGN-9978c49.json` — all 13 `mn1_` mutants bound to the final commit (the 10 from
  slices 1–3 and the 3 CA mutants): baseline GREEN 1479/1479, **13/13 KILLED**, none no-op. 12 named killers in the
  recorded lists; `mn1_observations_not_recorded` falls off the 5-entry cap and was verified directly at `9978c49`
  (named killer fires). The inherited delta campaign (123/123 at `3a52823`) is not re-run: CA changed only
  `queries.py`/`app.py`/a template, and every inherited mutant targeting those files was killed at `3a52823` by
  tests CA did not touch — stated as a bounded claim, not a substitute for the campaign at the next product change.
- No incident this programme: every batch observed, SIGKILL-guarded; the resume file held exactly the observed count
  at the start of every session.

## 5. One kill that was not a kill — stated, not counted

`mn1_why_query_drops_alias_evidence` was recorded KILLED at `3a52823` with exactly one failing test: the anchor-existence
test. §025: killed only by an unrelated anchor test is not evidence of the target property. Direct verification
confirmed the named killer did not fire. Cause — **TEST DEFECT, product not blamed**: the alias evidence clause also
appears in the entity's derivation paragraph above the alias list (MARA QUINN was created via the THE QUEEN cue), and
the test asserted the clause anywhere in the card; the mutation removes it only from the alias list. Fixed at `256a4ae`
(assert on the list segment; assert the query's alias evidence directly); proven in a scratch copy and in the
SHA-bound supplementary run. The other 122 verdicts are unaffected — adding an assertion can only add failures.

## 5b. §016 Feature-film scale — measured, attributed, pinned; one decision for the Founder

Synthetic, deterministic, labelled fixture (`synthetic_feature`, 40-person cast, every name shared by two people).
Ingested at 30/60/120/240 scenes: 4.2s / 5.6s / 18.0s / 66.2s; time-vs-text exponent **~1.9-2.1** — quadratic.
Profiling at 120 scenes attributes 15.7s of 17.9s to `character_mind.record_line` rewriting its whole JSON store,
durably, once per dialogue line (813 whole-store writes for 480 lines). The document-wide parser passes added by
REPAIR-02/03 and this programme total **0.024s** — the assumption this section set out to attack (§024) survived.
Determinism: identical cast and aliases across independent ingests at every size. Cast safety under total name
collision: 40 full-name entities, zero false merges, zero silent picks; unresolvable bare cues became their own visible
entities. Evidence: `evidence/MIND-NEXT-01-SCALE-MEASUREMENT-<sha>.json`; tests pin the parser passes' linearity and,
as a RESIDUAL, the write-per-line property.

**Not changed, by §029.3.** Making ingestion linear means batching `character_mind`'s durable writes (per scene or per
ingest). Ingestion is deterministic from the source, so a crash mid-ingest loses nothing that a re-ingest would not
recreate — which is the argument for batching — but the per-record durability guarantee was measured by a prior
programme and kept by the Founder ("the ingest-persistence decision"). That is a persistence-architecture decision,
quantified here and left where it belongs. A real feature (~5,000 lines) extrapolates to ~30 minutes on this sandbox.

## 6. Residuals and out of scope (§023/§029)

- MU-REALFILM-02 §4 — OPEN, BLOCKED_EXTERNAL. Not closed, not closable here.
- BL (1-CPU scale measurement): now measured (§5b); the finding is a Founder persistence decision, not a build.
- Of the 12 deferred-by-architecture cells: CA built (above); CB — §029.3 stop, needs a Founder decision on what
  counts as a decision; CD — weak §007 answers, not built; AA/AC/AH lenses — same class as CD; BP/BQ — contracts for
  absent systems (§021); BD/BE — open meta-audit classes; BL — 1-CPU scale measurement. The §007 sheet is
  `mega/MIND_NEXT_01_SECTION_007_ANSWERS.md`.
- Harness evidence format caps `battery.failing` at five entries (`scripts/mu_mutation.py:1723`) — stated limitation;
  out of scope, worked around by direct verification.
- Regenerating the capability registry at the new head is a deliberate act for a later checkpoint, not done here.
- HZ / Captain / WHITEBOXX — separate; nothing invented.

## 7. What this programme claims, and does not

Claims: cast provenance is truthful and persisted; the Founder decision brief composes M6/M7 without authority or invention; the evidence reaches the operator on the character page, the
project page and the CLI as OBSERVATION with UNRECORDED fallbacks; inherited mutation strength preserved by
measurement (123/123); writer provenance clean; protected lineage unchanged.
Does not claim: MU-REALFILM-02 §4; real-world generalisation; independent assurance; anything about the 12 deferred
cells beyond having enumerated them.

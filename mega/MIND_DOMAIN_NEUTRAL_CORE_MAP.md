# MIND — domain-neutral core map (FINAL CLOSURE §011) — MAP ONLY

The directive forbids refactoring the frozen cinematic architecture to chase a generic-brain vision. This is a map and a
future recommendation. Nothing here changes code. Module names are the repository's; each classification cites where
the primitive lives today.

## General cognitive primitives (film-agnostic in substance)

| Primitive | Where it lives | Film coupling today | Classification |
|---|---|---|---|
| Evidence / provenance | `epistemic.make_provenance`, `evidence.EvidenceRegistry`, `ownership.GovernedStore` | none in the record shape; source types include SCREENPLAY | GENERAL |
| Truth classes | `epistemic.Truth` / `ALL_CLASSES`, `KNOWN_CLASSES`, `NON_TRUTH_CLASSES`, `UNRESOLVED_CLASSES` | none | GENERAL |
| Temporal state | `universe.world_state` (valid_from/valid_to), `knowledge.state_of(at=)` | story time is a number, not a film concept | GENERAL |
| Knowledge and belief | `knowledge.KnowledgeEngine` (acquire, state_of, world_truth, FALSE_BELIEF) | characters are entities of kind CHARACTER | GENERAL (agent-neutral) |
| Audience ledger / irony | `knowledge.audience_*`, `irony_basis` | the "audience" is an observer role | MOSTLY GENERAL (observer vs agent knowledge) |
| Contradiction | `causality.detect_contradictions`, `cross_checks` | world rules keyed by subject kind | GENERAL |
| Dependency / causality | `causality.link`, `effects_of`, `production.blast_radius` | events and scenes as nodes | GENERAL graph, film-typed nodes |
| Counterfactual branching | `universe.create_branch` / `merge_branch` / shadow facts | none | GENERAL |
| Freshness / staleness | `meta_mind.advance_source` register, `stale_records`, `publish_gate` | none | GENERAL |
| WHY / derivation | persisted `provenance.derivation`, `queries.why_character`, `mind_language.explain` | derivation strings mention cues/introductions | GENERAL mechanism, film-specific content |
| Revision invalidation | `draft_carry` (content signatures), `draft_delta` | scenes and dialogue are the signed units | FILM-SHAPED instance of a general idea |
| Bounded query / refusal | `contracts` validators, `ModelProviderSeam` (NOT_CONFIGURED), `CorruptStore` refusal | none | GENERAL |
| Decision authority | `production_mind.decide` (founder actor AND founder type), `decision_mind` registers | production decisions | GENERAL rule, production-typed records |

## Film-specific surfaces

| Surface | Where it lives | Classification |
|---|---|---|
| Screenplay grammar | `ingest.py` (Fountain), `ingest_finaldraft.py` (FDX) | FILM-SPECIFIC adapter |
| Scene / character semantics | `film_mind`, `character_mind` | FILM-SPECIFIC |
| Shot-list handling | `ingest_shotlist`, `camera_mind` | FILM-SPECIFIC |
| Dialogue-specific reasoning | `character_mind` (says vs knows), `queries` dialogue views | FILM-SPECIFIC |
| Continuity / setup-payoff adapters | `production_mind` continuity, `editorial_mind`, `causality` setup/payoff views | FILM-SPECIFIC adapters over GENERAL primitives |
| Staging / camera / editorial | `staging_mind`, `camera_mind`, `editorial_mind` | FILM-SPECIFIC |

## Recommendation for a future, separately authorised programme (not authorised here)

1. The general primitives already sit in their own modules with film-neutral record shapes; a future split would move
   `epistemic`, `ownership`, `evidence`, `universe`, `knowledge`, `causality`, `meta_mind` behind a package boundary and
   leave the film adapters importing them — no semantic change should be needed, and the existing batteries are the
   regression net.
2. `draft_carry`'s signature idea (content-addressed units, carry only what is provably unchanged) generalises to any
   revisable source; today its unit is the scene.
3. Do not generalise the screenplay grammar or the cinematic engines: they are the domain, not the core.
4. Any such split is a new programme with its own census, owner and freeze; this map is evidence for that decision,
   not a licence for it.

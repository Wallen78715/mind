# MU-MODEL-01 — CONTRACT SPECIFICATION

For every action the natural-language layer exposes: **input · authority · engines · output · epistemic
boundary · side effect · branch behaviour · failure mode.** This is the specification a future provider, SDK
consumer, or adapter integrates against.

## Global properties (hold for every action below)

| Property | Value |
|---|---|
| Authority | **READ / RECOMMEND only.** No write, no execute, anywhere. |
| Side effects | **None.** Every action is read-only; nothing is persisted, no canon is written. |
| Branch behaviour | Reads canon; never creates or mutates a branch. Counterfactuals stay in the What-If surface. |
| Model involvement in facts | **Always `False`.** Facts come from the deterministic engine. |
| Provenance | Every answer carries `{query, model_involved_in_facts, model_routed_selection, phrasing_style, phrasing_selected_by, provider, source}`. |
| Network | None. |

## Entry point

```
ask(platform, question, provider=NullProvider()) -> Answer
```
`Answer` = `{question, intent, prose, structured, provenance, understood}`. `structured` is the raw engine
result — the authority. `prose` faithfully reflects it.

## Actions (the 11 intents)

| Intent | Input | Engines used | Output | Epistemic boundary | Failure mode |
|---|---|---|---|---|---|
| `character_knowledge` | character name | universe, knowledge | current state per proposition | states exactly KNOWS/BELIEVES/SUSPECTS/FALSE_BELIEF/DOES_NOT_KNOW; never upgraded | name not unique → honest decline |
| `knowledge_timeline` | character name | universe, knowledge, film | state changes in story order | only evidenced transitions; unanchored scenes unplaceable | as above |
| `who_knows_at_scene` | scene ref | knowledge, film, universe | characters + audience + world at that moment | **no backward leak**: states computed at/before that story time | unknown scene → honest decline; unanchored → says so |
| `dramatic_irony` | — | cross, knowledge, film | moments audience is ahead of a character | requires WORLD known + AUDIENCE knows + character not; else nothing claimed | none (empty is an honest answer) |
| `object_trace` | object name | universe, production | evidenced appearances in story order | observations only; no invented transfer | name not unique → honest decline |
| `unresolved_setups` | — | film | possibly-unresolved setups | **CREATIVE_JUDGMENT**; "may be intentional"; never "must be fixed" | none |
| `scene_impact` | scene ref | film, causality | count of evidenced downstream dependencies | explicit dependency graph; absence ≠ guarantee of none | unknown scene → honest decline |
| `briefing` | — | universe, causality, production, cross | composed summary | composition only; computes nothing new | none |
| `story_threads` | — | knowledge, film | traceable propositions | only facts with a recorded path | none |
| `knowledge_gaps` | character name | universe, knowledge, film | DOES_NOT_KNOW/UNKNOWN + unanchored count | **UNKNOWN ≠ FALSE**; never asserts the hidden fact | name not unique → honest decline |
| `explain_knowledge` | character name | + evidence (via why_knowledge) | the real acquisition chain | reports DANGLING evidence honestly; never fabricates a chain | as above |

**Unrecognized question →** `understood=False`, `structured=None`, explicit refusal to guess. This is a
successful, honest outcome — not an error.

## The provider contract

```python
class ModelProvider:
    identity: str
    def is_configured(self) -> bool
    def route(self, question, catalog) -> QueryProposal | None      # choose WHICH real query
    def select_phrasing(self, intent, available_styles) -> str|None  # choose among MIND's own styles
    def rephrase(self, text) -> str | None                           # not trusted for facts
```

| Guarantee | How it is enforced |
|---|---|
| A provider cannot author a fact | `route()` returns an intent+params, never prose; the engine then runs the real query |
| A provider cannot reach an unknown query | the proposed intent is validated against `CATALOG_INTENTS`; anything else → honest decline |
| A provider cannot inject text | `select_phrasing()` returns a **key**; MIND renders with its own style |
| A provider cannot widen the style set | the key is validated against `available_styles()`; invalid → MIND default |
| A provider cannot drop an epistemic label | every registered style is pre-validated to include it |
| A provider cannot hide its involvement | provenance records routing and phrasing selection explicitly |

Each guarantee has a corresponding mutant in the campaign; all are KILLED.

## Integration notes for a future real provider

1. Implement `ModelProvider`; return `True` from `is_configured()`.
2. `route()` should map the question to one of the catalog intents with the parameters that intent needs.
   Returning `None` is always safe — MIND falls back to the deterministic interpreter's result.
3. Never attempt to return an answer; there is no code path that would accept one.
4. The provider runs **outside** the fact path by design. Connecting one does not change any guarantee above.

# MU-WORKSTATION-01 — Filmmaker Journeys

Each journey below is something a filmmaker can do through the workstation UI today, with the tests and
live-server checks that prove it. These are real routes exercised end to end, not endpoint pings.

## Journey A — Writer: "what does my character know, and why?"
1. Import a Fountain or Final Draft screenplay (or click **Load demo project**).
2. Open **Characters** → pick a character.
3. See their **appearances**, their current **knowledge & belief** state, and a **Knowledge Timeline** showing
   exactly where each thing they know changes ("learns X here"), in story order.
4. Click **Why?** on any knowledge row → the real derivation chain: pathway, story time, who told them, source,
   evidence resolution status, epistemic class. For something they don't know: an honest "absence of a path is
   not knowledge" — never a fabricated answer.

Proven by: `CharacterKnowledgeSurfaceTests`, `StoryAndWhyTests` (WHY), live checks
`real_http_characters_list`, `real_http_knowledge_timeline`, `real_http_why_button`.

## Journey B — Continuity: "does this object's story make sense?"
1. Open **Objects & continuity** → pick an object.
2. See its **trace** — every evidenced appearance, in story order.
3. The **Briefing** flags any attribute change with no evidenced cause as a continuity risk — MIND never
   invents a transfer to explain a gap, and never silently repairs.

Proven by: `CharacterKnowledgeSurfaceTests.test_object_trace_...`,
`AudienceAndBriefingTests.test_briefing_surfaces_a_real_contradiction_and_continuity_risk`.

## Journey C — "who knows what, at this exact moment?"
1. Open any **Scene** → **Who knows what at this moment**.
2. See a grid of every character, the audience, and the world at that scene's story time.
3. Where the audience is ahead of a character present, that is dramatic irony — surfaced explicitly.
4. Critically: a later reveal never leaks backward (mutation-guarded).

Proven by: `CharacterKnowledgeSurfaceTests.test_who_knows_does_not_leak_future_knowledge_backward`, live check
`real_http_who_knows_grid`.

## Journey D — Editor: "what if this event never happened?"
1. Open the **What-If Lab** → choose an event to remove.
2. MIND creates an isolated counterfactual branch and shows the downstream chain (each event: still-happens-on-
   canon vs would-not-happen-in-branch).
3. An unmistakable **COUNTERFACTUAL BRANCH** banner and a **Return to canon** control.
4. Your canonical story is byte-identical before and after — enforced at the route (fingerprint check that
   refuses any change) and proven in the view (canon read separately from branch, mutation-guarded).

Proven by: `WhatIfLabTests.test_running_a_what_if_leaves_canon_byte_identical`,
`test_counterfactual_view_proves_downstream_still_happens_on_main`, live checks `real_http_what_if_creates_branch`,
`real_http_counterfactual_shows_branch_and_canon_safe`.

## Journey E — Producer / Executive: "what actually matters here?"
1. Open the **Executive briefing**.
2. See scenes/events/links/contradictions at a glance; a "what needs a human eye" section (real contradictions
   and continuity risks, with links to review); dramatic-irony count; and the honest connection state.
3. Everything is deterministic and evidence-backed — no language model involved, and none required.

Proven by: `AudienceAndBriefingTests`, live check `real_http_briefing`.

## Cross-cutting: Search
From any project, **Search** finds a character, scene, object, or event by name — no internal IDs. Results
link to the right detail page. Proven by `SearchTests`, live check `real_http_search`.

## Journeys NOT yet supported (honestly)
- **Director Desk** (§29): staging/coverage/visibility — the engines exist and were pressure-tested in
  MU-REHEARSAL-02, but no filmmaker-facing surface yet.
- **Edit Room / Sound Desk** (§31/§32): editorial rhythm, sound-as-information — same status.
- **Setup/Payoff Desk** (§27): the underlying reasoning is reachable but there is no single dedicated surface;
  a filmmaker must compose continuity + causality + audience themselves.

---

## UPDATE (candidate `d476c22`) — Journey F: asking MIND a question in your own words

Added by MU-MODEL-01. This journey needs **no model configured** — it is deterministic, and
`MODEL_NOT_CONFIGURED` is the honest, real state.

```
python3 -m mind_language.cli --demo "What does Alex know?" --why
```

1. Ask in natural language. Eleven bounded intents are recognised: what a character knows, when they learn
   things, who knows what at a scene, dramatic irony, an object's appearances, unresolved setups, what depends
   on a scene, story threads, the briefing, **what a character does NOT know**, and **how MIND knows it**.
2. Get an evidence-backed answer whose epistemic class is preserved exactly — a KNOWS reads as evidenced, a
   CREATIVE_JUDGMENT reads as interpretation, an UNKNOWN reads as unknown.
3. Add `--why` to see **how MIND reached it**: the real acquisition chain (pathway, story time, source,
   evidence-resolution status), and an explicit "model involvement in these facts: NONE".
4. Ask something MIND cannot support and it **declines honestly** rather than guessing — "I can't map that to
   a question MIND can answer with evidence. I won't guess."

Proven by `tests/test_mind_language.py` (32 tests) and 9 mutants, including a MALICIOUS mock provider that
tries to inject a false fact via routing parameters, a false rephrase, and an invalid phrasing-style key —
none of which can reach the user, because a provider may only choose *which real query to run* and *which
MIND-owned phrasing style to use*. It can never author a fact.

## Journeys still NOT supported (honest, updated)

- Natural-language questions outside the 11 bounded intents (needs an authorised real provider — the contract
  is built and frozen, nothing is connected).
- Draft/revision comparison across screenplay versions (MU-DRAFT-01, not started).
- Anything requiring Hollywood Zero, Captain write, or a real filmmaker's authorised screenplay.

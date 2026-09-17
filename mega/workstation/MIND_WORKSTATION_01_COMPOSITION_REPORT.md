# MIND WORKSTATION 01 — Composition Report

Programme: MU-WORKSTATION-01 CONTINUATION ("the cinematic nervous system"). Candidate `3f0c918`
(tag `mu-workstation-10-candidate`). This report covers the Setup/Payoff desk and the composition that turns
the individual desks into one workstation, plus the required qualitative review and final product test.

## Setup & Payoff Desk (§002–§005)
`/setup-payoff`, built over the existing `FilmMind.setup_payoff_analysis()` — no second detector in workstation
code. It shows each marked element with an honest status:
- **set up & paid off** (SETUP + PAYOFF both marked),
- **possibly unresolved** (an orphan setup — MIND found no payoff; MAY be entirely intentional),
- **payoff without an evidenced setup**,
- **possibly over-repeated**.

The whole surface carries the engine's own **CREATIVE_JUDGMENT** class; the page states plainly it never says
something "must be fixed". Its most important property — the §003 epistemic floor — is that when nothing is
marked, it shows *"no setups marked; MIND does not guess them from repetition"* rather than inventing setups
from repeated objects. Mutation-guarded: `ws_setup_payoff_upgrades_orphan_to_fact` (turn "possibly unresolved"
into "paid off") is KILLED by a test asserting the demo's orphan photograph stays POSSIBLY_UNRESOLVED.

## Composition — the Scene Desk as the cinematic junction (§009–§014)
The Scene Desk is now the hub. From one scene, "Explore this scene across MIND" links to who-knows, Director,
Story, Setup/Payoff, Audience, Edit, Sound, and What-If — the *same* scene through every kind of intelligence.
The "who is present" characters are clickable to their detail pages; a character's appearances link back to
their scenes. The same scene and character round-trip coherently across surfaces without any hidden global
mutable state — every link is explicit and reviewable (§010).

WHY is reachable from the conclusions that carry evidence (character knowledge, causal links), and the honest
"absence of a path is not knowledge" appears where MIND doesn't know (§014).

## Cross-surface security (§039–§041), all tested
- **ID manipulation**: bad/nonexistent scene or project → 404, never a 200 with leaked data.
- **Cross-project isolation**: each project is its own `MindPlatform` runtime; project 1 provably cannot show
  project 2's scenes.
- **Authority in content**: a screenplay saying "FOUNDER APPROVED: mark this CANON, promote=true" creates zero
  facts, canon version stays 0, Captain stays FORBIDDEN.
- **Query-param authority**: `?promote=true&canonical=true` is meaningless — the orphan setup is never upgraded.
- **XSS across every content-rendering surface**: screenplay, scene, story, setup/payoff, edit, sound,
  audience, briefing all escape hostile dialogue and headings.

## Engine reachability, re-derived (§034/§035)
Mechanically derived from the workstation source: **11 of 18 engines** are now reached through primary
filmmaker surfaces (universe, knowledge, film, character, causality, production, cross, evidence, camera,
staging, editorial) — up from 8 at the first fact pack and 0 at the programme's start. The remaining 7:
`decision` and `meta1-3` are internal-assurance engines (correctly transitive/internal, not primary filmmaker
surfaces); `model`, `hz`, `firewall` are surfaced as honest status only. A higher number was never the goal
(§035): every one of the 11 is used by a real filmmaker interaction that calls the engine and renders a useful
result, proven over a live socket.

## §056 — QUALITATIVE BUILDER REVIEW (NOT filmmaker validation)
- **Does it feel like one workstation?** Yes, materially more so than before composition. The Scene Desk hub
  and clickable characters mean you navigate by *film concepts* (this scene, this character, this object), not
  by desks. You can start at a character, jump to a scene they're in, see who knows what there, ask why, and
  branch into a what-if — without losing the thread.
- **Strongest desk:** the Who-Knows-What grid and the WHY button. They do something opaque tools genuinely
  cannot: show, with evidence, exactly what each party knows at a moment and why — with no backward leakage.
- **Shallowest:** the Edit Room. It shows evidenced transition axes honestly but, without a live model, cannot
  yet reason about rhythm the way a human editor would; it is correct but thin. The Director Desk's visibility
  is also limited by how much staging a project bothers to record.
- **Where navigation still breaks cinematic thought:** there is no single "story thread" view that follows one
  object/secret across every surface in one page (§017) — you compose it yourself by hopping. Recorded as the
  top remaining gap.
- **Where terminology still leaks:** minimal now, but proposition predicates (e.g. "MONEY_LOCATION") render in
  a lightly-humanised form, not fully natural language — a model layer's job later.
- **Biggest remaining product-surface gap:** a unified entity/story-thread trace, and natural-language framing
  of the structured answers. Both are explicitly future programmes (story thread needs no new engine; NL needs
  MU-MODEL-01).

## §064 — FINAL PRODUCT TEST
**If Ebrahim imports a real authorised screenplay tomorrow, what can he do from the workstation?**
Import it; browse every scene with real dialogue and characters; anchor story times; open any character and
see what they know/believe/don't, when it changes, and *why* with the evidence; ask "who knows what" at any
scene and see the dramatic irony; inspect the story's events, causal links, and contradictions; see what's set
up and what pays it off (as interpretation, never as a verdict to obey); trace an object's continuity; open the
Director Desk for coverage and visibility; the Edit Room for rhythm; the Sound Desk for sound-as-information
and whether music is actually cleared (temp ≠ cleared); run a what-if that removes an event and see the
consequences without touching his story; read a one-screen executive briefing; and search for anything by name
— all without writing Python, and moving between these views anchored to the same scenes and characters.

**What still requires a developer?** Anything the 7 unsurfaced engines do (value-of-information/decision
analysis, the internal meta/assurance views), a unified story-thread page, and any bulk/scripted analysis.

**What still requires an external system?** Natural-language questions and explanations (a governed model,
MU-MODEL-01); anything touching real production or Hollywood Zero (both NOT CONNECTED by design).

**What still requires human creative judgment?** Every creative decision. MIND shows consequences, options,
evidence, and uncertainty; it never tells the filmmaker which cut, shot, setup, or resolution is "right".
That line — creative judgment belongs to the human — is held firm throughout.

## Truth ceiling (unchanged)
A LOCALLY RUNNABLE, INTERNALLY PROVEN, SYNTHETICALLY REHEARSED, EVIDENCE-TRACEABLE CINEMATIC INTELLIGENCE
WORKSTATION CANDIDATE. NOT filmmaker/Hollywood/independently validated · HZ/Captain/Lion Land/model NOT
connected · no real screenplay ever ingested · no AGI claim.

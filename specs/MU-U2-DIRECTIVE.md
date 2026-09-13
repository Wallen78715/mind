# MU-U2 — KNOWLEDGE / BELIEF / SECRET ENGINE

Programme: FORGE-MU · Depends on: MU-U1 · Authoring: CLAUDE-AUTHORED under
FOUNDER_DELEGATED_DIRECTIVE_COMPLETION from Founder §017-§022. Not founder-transmitted text.

## Domain separation (never merged)
WORLD_TRUTH — Universe facts, read only. CHARACTER_BELIEF — `acquisitions.json` per universe.
AUDIENCE_BELIEF — `audience.json`. SYSTEM_INFERENCE — `system_inference.json`. All under MIND/<uid>/.
The engine never writes the Universe (fingerprint-proven in tests).

## NO TELEPATHY — `mind_universe/knowledge.py`
A character's state about a proposition at story-time t is derived ONLY from that character's own
acquisitions at or before t. An acquisition needs: state ∈ {KNOWS, BELIEVES, SUSPECTS}, an authorized
pathway (OBSERVATION, CONVERSATION, MESSAGE, DOCUMENT, BROADCAST, INFERENCE, MEMORY, WORLD_MECHANIC),
a source id, a numeric time, and provenance. CONVERSATION/MESSAGE need a named source character who
holds the proposition (KNOWS/BELIEVES/FALSE_BELIEF) at that time; self-conversation refused.
OBSERVATION before the fact exists is refused (KNOWLEDGE_BEFORE_FACT). Each refusal is audited.

## Belief vs reality
FALSE_BELIEF is computed at query time against world truth and never stored. "KNOWS" without world
support degrades to BELIEVES. When the world changes, earlier knowledge becomes FALSE_BELIEF from that
point while history stays intact. `forget` records DOES_NOT_KNOW from a time; later acquisitions never
leak backwards.

## Secrets
`define_secret` records a proposition and initial holders (holders still need acquisitions).
`reveal` is an acquisition through a pathway (telepathy rules apply) and may also inform the audience.
`secret_status(at)` derives knowers / suspecters / false_believers / non_knowers / audience / world.

## Dramatic-irony primitive
`knowledge_gap` reports irony only when world truth is KNOWN and the audience KNOWS; otherwise truth
is UNKNOWN and no irony is claimed (Founder §036).

## Defect
MU-D6 — FALSE_BELIEF was excluded from "holding", so a character with a wrong belief could not pass it
on; misinformation must travel the same pathways. Fixed; beliefs still never become world truth.

## Mutation families registered (U2_MUTATIONS)
SYSTEM_TO_CHARACTER · AUDIENCE_TO_CHARACTER · WORLD_TO_CHARACTER · FALSE_BELIEF_TO_FACT ·
BELIEF_TO_WORLD_TRUTH · MISSING_PROVENANCE · TEMPORAL_LEAK · TELEPATHY · CROSS_CHARACTER_LEAK ·
CROSS_UNIVERSE_LEAK · STALE_MEMORY_ACCEPTED · IRONY_MANUFACTURED · SECRET_LEAK.

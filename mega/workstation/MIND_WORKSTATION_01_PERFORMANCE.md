# MU-WORKSTATION-01 — Performance

Measured in this sandbox against the synthetic demo project. These are honest local figures, NOT a production
scalability claim (§83). Larger, realistic-scale behaviour is covered by MU-REHEARSAL-02's §027 scale test
(100 scenes, all engine queries under 25 ms).

## Measured (demo project, sandbox)
| Interaction | Time |
|---|---|
| create_app (startup) | ~9 ms |
| demo project build + ingest | ~37 ms |
| project home | ~12 ms |
| screenplay navigator | ~6 ms |
| characters | ~4 ms |
| story surface | ~15 ms |
| audience surface | ~10 ms |
| executive briefing | ~17 ms |
| search | ~7 ms |
| who-knows grid | ~7 ms |

Every page renders in well under 20 ms on the demo. The briefing and story surfaces are the heaviest because
they compose several engine reads (events, links, contradiction detection, continuity, audience) — still
comfortably interactive.

## No precompute theater (§57)
No caching or precomputation was added. Every page reads the engines live on each request, so there is no
staleness risk after a branch change, source change, or new what-if — the correctness cost of a cache was not
worth taking at this scale, and none was taken. If a future realistic-scale deployment needs it, it must be
added with explicit branch/source/version invalidation and tested (see NEXT_GAPS).

## Honest limits
- Figures are single-run, single-user, in-sandbox. No concurrency testing.
- The demo is small; the §027 scale rehearsal (separate) is the evidence that the engines themselves hold at
  ~100 scenes.

## UPDATE — the workstation HAS now been driven at scale (MU-WORKSTATION-SCALE, candidate `7a0f34a`)

The gap recorded above is closed. The workstation UI and the natural-language layer were driven over a live
socket against a real 100-scene project (8 characters, 50 propositions, object continuity, a causal chain,
setup/payoff marks). Two findings:

1. **The first measurement was VACUOUS and was caught before being reported as evidence.** The 100-scene
   fixture only ingests a screenplay — it had zero knowledge/events/continuity, so the who-knows grid rendered
   0 rows in 10 ms. A fast empty page proves nothing. The fixture was enriched and the harness now REFUSES to
   report timings if the grid is empty.
2. **A real performance defect, found and fixed.** With a non-empty state: audience 3,605 ms (587 KB of HTML),
   briefing 3,658 ms, NL dramatic-irony 3,438 ms. Root cause (profiled): `audience_view` called the engine's
   `audience_lead` once per (scene × character-present) pair across the whole film — ~6,800 engine calls.
   Repaired by BOUNDING the irony scan with honest labelling (`irony_complete`, `irony_scenes_scanned`,
   `irony_scenes_total`, a visible "partial scan" warning, "at least N" in the briefing). No engine logic was
   duplicated into the surface and NO cache was added. Result: **3,605 → 369 ms**, **3,658 → 480 ms**,
   **587 KB → 60 KB**. Mutation-guarded (`ws_bounded_irony_claims_complete`).

Measured after repair (live socket, 100 scenes): project home 18 ms · screenplay 38 ms · scene desk 15 ms ·
characters 7 ms · story 57 ms · audience 369 ms · setup/payoff 11 ms · edit 14 ms · sound 17 ms · threads
15 ms · search 11 ms · briefing 480 ms · who-knows 333 ms · director 14 ms · what-if 7 ms.

## SEPARATE CONFIRMED FINDING — ingest is O(n²) (open, deliberately not fixed)

Measured: 100 scenes 0.64 s | 200 2.16 s | 400 7.82 s | 800 29.3 s (~3.7× per doubling; linear = 2.0×).
Root cause: `GovernedStore.write_json` rewrites the whole store per record (1,204 writes in a 300-scene
ingest; 19.4 s of 21.2 s inside `json.dump`). NOT fixed, deliberately: that write is a documented durability
property (temp+fsync+atomic rename, "nothing half-written sticks") plus a cross-process lost-update lock —
and that concurrency guarantee has since been VERIFIED (8×25 = 200/200 and 16×40 = 640/640 records survive;
removing the lock loses 173/200). Optimising trades a demonstrably load-bearing safety property for speed, so
it requires authorisation. Practical impact: a typical 100–200 scene feature ingests in 0.6–2.2 s. Tracked as
open finding **MU-F-INGEST-QUADRATIC** with three durability-preserving fix options.

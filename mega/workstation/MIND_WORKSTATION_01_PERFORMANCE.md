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
  ~100 scenes. The workstation has not been driven against a 100-scene project through the UI specifically —
  recorded as a gap.

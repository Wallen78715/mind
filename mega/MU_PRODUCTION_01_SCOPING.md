# MU-PRODUCTION-01 — SCOPING (what it would actually need)

**Read-only scoping, NOT a start of the programme.** No product code was written. Everything below was derived
by RUNNING the system at candidate `17031f0`, not by reading documentation — which again describes this area
inaccurately.

---

## Finding 1 — the register is wrong again. The engine is largely BUILT.

`NEXT_GAPS.md` lists MU-PRODUCTION-01 as "production intelligence (shotlist/coverage/continuity/constraints)"
as if unbuilt. Verified working by live test:

| capability | verified result |
|---|---|
| `continuity_report()` | 1 finding from contradictory observations, `truth: DERIVED_VIEW` |
| `friction()` / `frictions()` | records real-world friction against 6 domains |
| `require()` + `impossible()` | **proves formal impossibility**: two contradictory hard LOCATION requirements produced a contradiction set (`values: [STORAGE, DOCK]`) |
| `decision()` / `decisions_report()` | decision created as `truth: PROPOSAL`; report gives decisions / blocked / overdue |
| `blast_radius()` | propagates across 11 affected categories, "evidence-backed dependencies only; nothing changed" |
| `ShotlistIngestor` | exists and parses, requires an explicit column mapping |

## Finding 2 — the real gap is REACHABILITY, exactly as in MU-DRAFT-01 Step 5

Counted references from the workstation to each capability:

```
friction / frictions      0
impossible                0
blast_radius              0
decisions_report          0
shotlist                  0   <- no product path at all
continuity_report         1   (used by queries.py)
```

The `require` and `decision` "hits" were **false positives** — they matched `plan["decisions"]` from the draft
carry-forward, not production. So apart from continuity, **none of this intelligence is reachable by a
filmmaker.** It is exactly the Step 5 situation: the engine can do it; the product cannot show it.

## Finding 3 — the engine already enforces the disciplines that matter

Each refusal encountered while probing was deliberate and correct:

* `require()` refuses non-formal domains — *"formal reasoning applies only to formal domains"*. Formal
  constraints (TIME, LOCATION, AVAILABILITY, POSSESSION, RIGHTS, DEPENDENCY, CAPABILITY, RESOURCE, RULE) are
  reasoned over; real-world FRICTION (PHYSICAL, RIGHTS, ASSETS, SCHEDULE, COST, CAPABILITY) is only recorded.
  **That separation is the heart of an honest production intelligence** and it already exists.
* `impossible()` says *"a contradiction set is explained, never resolved by the Mind"* — it proves the
  conflict and hands the decision to the human.
* `decision()` refuses without provenance — *"a decision is Mind knowledge; KNOWLEDGE REQUIRES PROVENANCE"*.
* `ShotlistIngestor` refuses to guess columns — *"columns are never guessed"*.
* `blast_radius()` propagates *"along evidence-backed dependencies only; nothing changed"*.

This materially shrinks the programme: the hard epistemic work is done. What is missing is the surface.

## What MU-PRODUCTION-01 would actually need

1. **A production surface** — the real work. A desk showing: continuity findings, recorded frictions, formal
   contradiction sets (what is *provably* impossible), open decisions with reversibility and what blocks them,
   and blast radius for a proposed change.
2. **A shotlist import path** — the ingestor exists but has no route. Needs the same treatment the draft
   import got in Step 5, including the explicit column mapping (never guessed) and the hardening guard.
3. **Coverage reasoning** — comparing shots recorded against scenes, to answer "what have we not covered?"
   This is the one genuinely NEW intelligence, and it must distinguish *no shots recorded* from
   *coverage known to be incomplete*.

## Epistemic hazards

* **Do not let friction become a verdict.** A recorded friction ("tide window") is an observation, not a
  scheduling conclusion. MIND must never imply it has scheduled anything.
* **Never fabricate scheduling, budgeting or call sheets.** The register's own constraint, and the right one:
  MIND has no basis for any of them, and a plausible-looking schedule would be the most damaging fake it could
  produce.
* **Absence of coverage ≠ a coverage problem.** No shots recorded for a scene usually means nobody has entered
  them, not that the scene is uncovered. This must degrade to UNKNOWN, not to a finding.
* **`impossible()` must keep explaining, never resolving.** The moment it suggests which requirement to drop,
  MIND has taken a production decision that belongs to a human.

## Recommended shape (if authorised)

Smallest-first, each independently freezable:
1. **Production desk (read-only)** surfacing what already works: continuity, frictions, contradiction sets,
   decisions, blast radius. Highest value per unit of risk — pure surface over proven engines.
2. **Shotlist import route** with explicit mapping, mirroring the Step 5 draft-import pattern.
3. **Coverage reasoning**, with UNKNOWN as the honest default.

Step 1 alone converts a large amount of already-proven, currently-invisible intelligence into something a
filmmaker can actually use.

## Correction owed to the register

`NEXT_GAPS.md` implies the production engines are unbuilt. They are built, tested, and enforce the right
disciplines; what is missing is a product surface and a shotlist route. Corrected in this pass.

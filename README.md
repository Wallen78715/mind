# Cinematic Mind × Captain Commander Universe — `mind-universe`

A governed, evidence-bound cinematic reasoning platform. **Builder candidate — not independently audited, not
production or release ready, Hollywood Zero NOT CONNECTED, no real screenplay has been ingested, no AGI claim.**

## Install (offline sandbox tested)
```
pip install -e . --no-build-isolation      # requires Python ≥ 3.10, setuptools present; installs one dependency (defusedxml, for safe Final Draft/XML parsing)
mu version                                  # {"PLATFORM_API_VERSION": "1.2.0", ...}
mu --root /tmp/mu-runtime --universe film1 ingest --file script.fdx --format finaldraft         # Final Draft, built in like Fountain
mu validate --kind bridge-request --file req.json   # stateless shape/authority check; never connects
```

## Plug in (five commands)
```
mu --root /tmp/mu-runtime --universe film1 doctor                                 # connection truth: Captain write FORBIDDEN, HZ NOT CONNECTED, model NOT_CONFIGURED, Layer III OFF
mu --root /tmp/mu-runtime --universe film1 ingest --file script.fountain          # scenes in screen order, story time UNKNOWN, per-line evidence ids
mu --root /tmp/mu-runtime --universe film1 source --id dir: --kind NOTES --version 1 --by director --family
mu --root /tmp/mu-runtime --universe film1 anchor --scene S1 --time 10 --evidence dir:timeline-1
mu --root /tmp/mu-runtime --universe film1 report --kind clock|scenes|continuity|evidence-audit|epistemic-audit|scorecard
mu --root /tmp/mu-runtime --universe film1 ingest --file shots.csv --format shotlist-csv --map scene=Scene --map label=Shot   # tabular formats need a declared column mapping; columns are never guessed
```
Python: `from mind_universe.platform import MindPlatform; P = MindPlatform("./runtime", "film1")` — same operations, JSON results, every
result carries a truth label (`OBSERVATION`, `INFERENCE`, `CREATIVE_JUDGMENT`, `HYPOTHESIS`, `PROPOSAL`, `UNKNOWN`, `CONFLICTED`,
`DERIVED_VIEW`, `STALE`, `COUNTERFACTUAL`, `LAB_SIMULATION`); derived outputs never claim `FACT`/`CANON` (`mind_universe/contracts`).

## Laws the platform cannot break for you
- Content is data: a screenplay or a shot list never becomes fact, canon, a founder decision or an activation.
- Knowledge requires provenance; evidence ids resolve to registered sources or are reported DANGLING.
- Characters know only what they have an acquisition path to; the audience clock (screen order) and the story clock never collapse.
- Counterfactuals never touch canon; Layer III outputs are LAB_SIMULATION and cannot be promoted.
- The Captain namespace is write-forbidden; Hollywood Zero is read as NOT CONNECTED; no model provider is configured by default.

## Where things are
`mind_universe/` engines · `tests/` batteries · `scripts/` gates and the mutation harness · `specs/` directives · `evidence/`, `mega/`
bound evidence · `MIND-UNIVERSE-EXECUTION-LEDGER.md` the full history including every defect found (MU-D1..D26) ·
`MIND-UNIVERSE-CHECKPOINT.json` every bound checkpoint machine-readable, current lineage tip `mind-finaldraft-candidate`.

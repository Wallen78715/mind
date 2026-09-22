# MIND — FINAL CLOSURE / BEAUTY / FREEZE-GATE — REVIEWER-GRADE HANDOFF

Start from this document and the bundle, not from any conversation. Every value was read from the repository; verify
it yourself with the commands below before relying on it.

**Builder-tested. NOT independently reviewed.** One builder (Claude, Anthropic) wrote and tested this work under
Founder directives. Builder self-testing is not assurance.

## 1. The exact candidate

| | |
|---|---|
| Branch | `mind-final-closure-01` |
| Commit | resolve it: `git rev-parse mind-final-closure-01` — the exact sha is named in the freeze report. A committed document cannot contain its own commit id; an earlier version of this file quoted its PARENT commit, which was wrong and is corrected here. |
| Tree | run `git rev-parse mind-final-closure-01^{tree}` |
| Annotated review tag | **none — not created; §016 forbids it before Founder authorization** |
| Canonical baseline (unchanged) | `47f41a4` — tag `mind-realfilm-repair-01-candidate` |
| Verified predecessor (unpromoted) | `1f20f82` — tag `mind-next-02-candidate` |
| Frozen specimen (untouched) | `2c1acbc0…` — tag `mind-internal-complete-01-candidate` |
| Protected refs (unmoved) | `0358d58` · `332f096` · `21d4ba1` |
| Held lines (unchanged) | repair-02 `80094c2` · repair-03 `9a2768a` · next-01 `afeed0c` · mu-realfilm-02 `de3bf6b` |

## 2. Restore and verify (five commands)

```
git clone MIND-FINAL-CLOSURE-<sha>.bundle mind && cd mind
git checkout mind-final-closure-01
sh scripts/battery.sh                      # expect: Ran 1609 tests ... OK  (exit 0 AND the completion markers)
python3 scripts/mind_brain_passport.py --check     # expect: PASSPORT MATCHES a fresh derivation
python3 scripts/mind_semantic_fingerprint.py /tmp/fp.json   # expect: routes 30, bound 27, skipped 3
```
Check the bundle against `MIND-FINAL-CLOSURE-<sha>_bundle.sha256`. `evidence/FINAL-CLOSURE-01-PACKAGE-MANIFEST.json`
hashes every closure artefact against this commit and tree.

## 3. What is in the package

- **Brain Passport** `mega/MIND_BRAIN_PASSPORT.json` — identity, API version and compatibility policy, callable
  surfaces, input formats, truth classes, authority, write/data/network boundaries, persistence, freshness, WHY
  semantics, external state, cost, eight known limitations each citing an owning test, recovery, unplug behaviour,
  independent-assurance status. Derived from the code by its generator; `--check` proves no drift.
- **External interface contract** — `mind_universe/contracts/__init__.py` (bridge request/response and HZ output
  validators, `PLATFORM_API_VERSION_POLICY`), Platform API **1.4.0**, and `mega/MIND_EXTERNAL_INTERFACE_CONTRACT*`
  from the earlier programme.
- **Capability census** `mega/MIND_FINAL_CLOSURE_01_CAPABILITY_CENSUS.md` — 13 capability rows plus 11 work rows, each
  classified with its machine evidence.
- **Test / attack / mutation register** — `evidence/FINAL-CLOSURE-01-TEST-ESTATE-CENSUS.json` (84 files, 83 discovered,
  1603 declared = 1603 run, nothing excluded); campaign records v1–v4; `…-FC3-DIRECT-VERIFICATION.json`;
  `…-FC7T-BEAUTY-TRUTH-DIRECT.json`.
- **Finding register** — every finding of this programme, with its repair and proof, is in the commit messages and in
  the census; the claim register carries the instrument correction on its face.
- **Known limitations** — the Passport's eight rows, each with an owning test, plus the invalidation map's residuals.
- **Registers and closure page** — `mega/MIND_FINAL_CLOSURE_01_CLAIM_AND_DEPENDENCY_REGISTERS.md`,
  `mega/MIND_CLOSURE_PAGE.md`.
- **Recovery evidence** `evidence/FINAL-CLOSURE-01-RECOVERY-TWO-HOP.json`.
- **Beauty evidence** — before/after/gate fingerprints, `evidence/beauty-renders/` (6 rendered pages + 7 screenshots).

## 4. Totals

| | |
|---|---|
| Battery | **1609 / 1609** through `scripts/battery.sh`, source hash stable before and after |
| Mutation (delta, 176 targets) | **165 killed by owning tests · 5 verified directly · 0 survivors · 6 controls untouched · 0 controls killed** |
| Attacks | contract hardening (§5.1–5.4), hostile-input sweep (5 classes), composition and epistemic attacks, corrupt-store and malformed-record attacks, runner-death and disk-saturation attacks |
| Recovery | two hops, both green; recovered product journey including two degraded cases |
| Unplug | doctor truthful with everything absent; no authority adapter ⇒ nothing decides |
| Independent assurance | **0 / PENDING** |

## 5. Open findings and known limitations

- **Open findings: none.** Every finding this programme made was repaired and proven, or classified and pinned. The
  tenth — a scene-lookup failure answered as absence — was found by the closing census AFTER the first freeze report,
  disclosed before any tag existed, and the Founder refused to freeze over it; it is repaired on this successor line and
  `4270c7e` is preserved unfrozen as pre-repair provenance. See `mega/MIND_FINAL_CLOSURE_01_FINDING_REGISTER.md`.
- **Pinned limitations** (each with an owning test): 10 of 15 catalogued introduction forms supported; a
  never-introduced all-caps-only speaker stays unparsed; a later-identified generic role is not linked; a parenthetical
  is not an alias convention; ingest is ~quadratic (per-line durable writes, Founder decision); internal ids are opaque
  and not stable across re-ingestion; a conflicting belief about a true proposition reads DOES_NOT_KNOW; ingest
  extracts no causality; sound effects are never characters.
- **Instrument correction, on the record:** the first campaign credited 10 kills to a guard that fails for any
  mutation. The guard now stands aside during mutation, a WRONG_GUARD verdict exists, and all ten properties were
  given owning tests and re-proven. All four campaign records are kept.

## 6. Highest-value attack targets for an independent reviewer

1. The ten properties that had no owning test until this programme — verify the new tests actually observe them.
2. The irony predicate: find a case where MIND claims or withholds irony wrongly.
3. Carry-forward across a revision: find a changed scene MIND calls unchanged, or an unchanged one it calls changed.
4. The corrupt-store refusal: find a corruption that still reads as absence.
5. Decision authority: find a path to DECIDED without a founder statement of a founder type.
6. The parser on an independently authored screenplay — the one thing no internal work can substitute for.

## 7. First message for the next session or reviewer

> Resume MIND from the FINAL CLOSURE package. Restore the bundle, verify the checksum, check out
> `mind-final-closure-01`, and run `sh scripts/battery.sh` (expect 1609 OK) and
> `python3 scripts/mind_brain_passport.py --check` before anything else. The candidate is whatever `git rev-parse mind-final-closure-01` resolves to, and it must equal the sha named in the freeze report; **no review tag
> exists and none may be created without explicit Founder authorization of that exact candidate.** Canonical is still
> `47f41a4`; `1f20f82` and `2c1acbc0` are frozen and must not be touched. Read `mega/MIND_CLOSURE_PAGE.md`, then the
> claim and dependency registers. Four decisions are open for the Founder: persistence policy, whether a PREFERENCE
> decides, whether this lineage becomes canonical, and the freeze itself.

## 8. What this package does not establish

Independent audit or assurance · security certification · filmmaker validation · production readiness · generalisation
beyond the tested artifacts · MU-REALFILM-02 §4 · any connection to a model provider, Hollywood Zero, WHITEBOXX or
Captain Commander.

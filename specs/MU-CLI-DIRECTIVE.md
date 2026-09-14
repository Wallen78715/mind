# MU-CLI — OPERATOR COMMAND LINE

Programme: FORGE-MU · Depends on: ING, EVR, M1, X1/X2, MM1 · Authoring: CLAUDE-AUTHORED (operability, so a
Founder-supplied screenplay can be loaded without writing Python). Not founder-transmitted text.

## `scripts/mu_cli.py`
`init` (runtime root + universe), `source` (register an evidence source or family with kind/version/supplier),
`ingest` (Fountain file → scenes in screen order, story time UNKNOWN, per-line evidence, UNPARSED reported),
`anchor` (story time from a RESOLVABLE evidence id only; overwrite refused unless --supersede), `report`
(scenes · characters · lines · sources · clock · audience-lead · knowledge-audit · evidence-audit ·
epistemic-audit), `resolve` (evidence id → RESOLVED/DANGLING).

Laws: every output is JSON with truth labels; every write goes through the engines' own refusals; an engine
refusal is printed as `refused` with exit 3 — never converted into a success; an ambiguous character name is
never picked; the CAPTAIN namespace is never created, read or written; canon facts are never written.

## Mutation families (CLI_MUTATIONS, 3)
REFUSAL_HIDDEN · DANGLING_EVIDENCE_ACCEPTED · ALIAS_CONFUSION. The CLI is exercised in-process under its real
module name so the harness can prove it was reached; a subprocess test covers exit codes.

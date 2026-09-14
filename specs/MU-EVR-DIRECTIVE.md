# MU-EVR — EVIDENCE REGISTRY

Programme: FORGE-MU · Depends on: M0, MM1, ING · Authoring: CLAUDE-AUTHORED under the constitution's
provenance envelope (§3.2) and "unverifiable claims are labelled". Not founder-transmitted text.

## Why
Every engine required "evidence" but enforced only "a non-empty string". An evidence id that resolves to
nothing is a claim wearing the costume of evidence. The registry makes evidence verifiable without changing
any engine's contract.

## `mind_universe/evidence.py`
- `register_source(id, kind, version, supplied_by, family_prefix=False, sha256=None)`: exact source ids (a
  versioned screenplay `screenplay:<doc>@<hash12>`) or families (`dir:` = director's notes). Kind, version
  and supplier are mandatory; re-registering an id at another version is refused (new version = new id).
- `resolve(evidence_id)`: RESOLVED with source, kind, version, supplier and locator (the part after `#` or
  after the family prefix), or DANGLING. Longest match wins; an exact id beats a family of equal length; a
  family prefix by itself is not evidence.
- `audit_records(records)`: resolves every id in `evidence_ids` / `evidence` / `evidence_id` fields;
  DANGLING_EVIDENCE findings; nothing repaired (record fingerprint unchanged).
- MM1 `epistemic_audit(evidence_registry=...)` folds those findings in when a registry is supplied.
- Ingestion registers each draft's versioned document as an exact source, so per-line ids resolve.
- The system scenario declares its 21 evidence families (each with a supplier) and asserts that all 32
  evidence ids checked dangle before declaration and none after; the self-audit requires 0 dangling.

## Defect found while wiring the sweep (MU-D19)
MM1's derived-store list omitted the Layer III firewall stores (lab_activation / lab_outputs /
lab_promotions) and the draft register, so lab outputs were never swept for forbidden classes. Fixed; the
auditor now accepts LAB_SIMULATION as a legitimate non-class label and the scenario asserts the lab stores
are inside the sweep.

## Mutation families (EVR_MUTATIONS, 8)
DANGLING_EVIDENCE_ACCEPTED · SILENT_OVERWRITE · MISSING_PROVENANCE · MISSED_FINDING · SILENT_OMISSION.

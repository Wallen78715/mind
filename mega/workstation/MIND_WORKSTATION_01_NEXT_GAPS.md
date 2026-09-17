# NEXT GAPS REGISTER (§89)

Explicitly separate future programmes — none claimed complete here:

> **CLOSED SINCE THIS REGISTER WAS WRITTEN** — kept for traceability, NOT open work:
>
> - ~~**MU-WORKSTATION-02 (Director / Edit / Sound desks)**~~ — **DONE**. Director Desk (`d0e75e9`), Edit Room
>   + Sound Desk (`23d9280`), and the dedicated Setup/Payoff desk (`3f0c918`) are all built, tested and
>   mutation-guarded. A Story-Thread / reveal-trace view (`21d4ba1`) was added beyond the original register.
> - ~~**MU-WORKSTATION-SCALE**~~ — **DONE** (`7a0f34a`). UI + natural-language layer driven over a live socket
>   at 100 scenes. Found and fixed a 10x performance defect (audience 3,605 -> 369 ms; briefing 3,658 ->
>   480 ms; 587 KB -> 60 KB) by bounding the irony scan with honest labelling. No caching was added — a cache
>   could go stale after a branch/source/canon change. Separately surfaced open finding MU-F-INGEST-QUADRATIC.
> - ~~**MU-WORKSTATION-HARDENING**~~ — **DONE** (`8098c1e`), and NOT merely theoretical: before the fix, a
>   cross-site POST carrying `Origin: https://evil.example` was demonstrated to WRITE CANON (scene story_time
>   None -> 666.0). Closed with Host validation (anti-DNS-rebinding) and Origin/Referer validation on
>   state-changing methods. The earlier note calling missing CSRF "acceptable for a loopback-only tool" was
>   incomplete and has been corrected in the security report.
>
> Also delivered beyond this register: **MU-MODEL-01** (the governed natural-language layer, three frozen
> candidates `0c3afbb`/`64fe750`/`61aa914` — provider-neutral, model-optional, a provider may never author a
> fact), and verification passes proving canon isolation under stress, the NO-TELEPATHY guarantee at scale
> (9,900 engine queries / 4,000 grid cells / 340 audience checks, 0 leaks, with positive controls), the
> cross-process lost-update guarantee (with a negative control), §42 format parity through the product
> surface, and §47 ingest determinism.

### Still open

- **MU-DRAFT-01** — **PARTIALLY EXISTS (register was wrong).** Verified by live test at `d476c22`: Fountain
  draft supersession already WORKS (re-ingesting a changed draft produces a real supersession record, retires
  superseded scenes, keeps draft history), and `draft_diff()` already gives a conservative added/removed/
  changed/unchanged scene diff with no semantic guessing. FDX supersession is genuinely NOT built (refused
  loudly as a known limitation).
  **The real gap is not diffing — it is cross-draft carry-forward.** Measured: after a draft change, anchors
  keyed to retired scenes are LOST (1 → 0), while knowledge acquisitions and setup/payoff marks survive but
  now reference retired scene refs, i.e. orphaned rather than carried. In short: *a new draft currently costs
  the filmmaker their analysis.* Full scoping, hazards and a smallest-first plan: `mega/MU_DRAFT_01_SCOPING.md`.
- **MU-PRODUCTION-01** — **ENGINE LARGELY BUILT (register was wrong); the gap is REACHABILITY.** Verified by
  live test at `17031f0`: `continuity_report`, `friction`/`frictions`, `require`+`impossible` (which PROVES
  formal impossibility — two contradictory hard LOCATION requirements produce a contradiction set),
  `decision`/`decisions_report`, `blast_radius` and `ShotlistIngestor` all exist and work, and they already
  enforce the right disciplines (formal domains only; contradictions explained never resolved; provenance
  required for a decision; shotlist columns never guessed; propagation along evidence-backed dependencies).
  **But almost none of it is reachable by a filmmaker**: friction, impossible, blast_radius, decisions_report
  and shotlist are referenced ZERO times in the workstation (only continuity_report is used). This is exactly
  the MU-DRAFT-01 Step 5 situation — the engine can do it, the product cannot show it. Still genuinely new:
  coverage reasoning. No fake scheduling/budgeting/call-sheets. Full scoping, hazards and a smallest-first
  plan: `mega/MU_PRODUCTION_01_SCOPING.md`.
- **MU-MODEL-01** — **PARTIALLY DELIVERED.** The governed natural-language layer is BUILT and frozen in three
  candidates (`0c3afbb` seam + deterministic interpreter, `64fe750` explanation/honest-gaps/CLI, `61aa914`
  safe phrasing seam). It is provider-neutral and model-OPTIONAL: `MODEL_NOT_CONFIGURED` is the real state and
  the layer is fully useful with no model. Governance is structural and mutation-guarded — a provider may only
  route a question to a real engine query and select among MIND-owned phrasing styles; it can never author a
  fact or drop an epistemic label (proven against malicious mock providers).
  **STILL OPEN:** connecting an ACTUAL authorised real provider. That is gated on (a) a real provider being
  available and (b) a Founder decision on provider-neutrality. Fabricating one would violate the standing law
  against fake AI, so it was not done. Everything needed to plug one in — contract, validation, provenance,
  governance tests and mutants — is built and frozen.
- **MU-HZ-CONNECT-01** — a real Hollywood Zero connection when a real service exists.
- **MU-EXTERNAL-ASSURANCE** — genuine independent assurance (a separate evaluator, not the builder).
- **MU-FILMMAKER-VALIDATION** — a real filmmaker testing the workstation on a real (authorised) screenplay.

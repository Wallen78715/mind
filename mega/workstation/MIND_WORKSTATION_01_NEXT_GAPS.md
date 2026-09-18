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

- ~~**MU-DRAFT-01**~~ — **COMPLETE** (steps 1-5, candidates `4612e67` / `fff119b` / `3e5c3fe` / `17031f0`).
  Cross-draft carry-forward with honest degradation (CARRIED / NEEDS_REVIEW / MIS_ATTACHED / ORPHANED), the
  draft delta report ("what did my rewrite touch?" — impact, never a verdict), Final Draft supersession parity,
  and the draft SURFACE that made it all filmmaker-reachable. Motivated by a measured defect: scene refs are
  reused positionally, so a setup marked in one scene silently pointed at a different scene after supersession.
- ~~**MU-PRODUCTION-01**~~ — **COMPLETE** (steps 1-3, candidates `2fbc5ed` / `e93ef26` / `ccc334c`). The
  production desk (frictions, formally-proven contradiction sets, decisions, blast radius — all previously
  referenced ZERO times in the workstation), the shot-list import route (columns declared, never guessed), and
  coverage reasoning (three states, two of them honestly UNKNOWN). It also exposed and fixed a flagship
  regression: the Executive Briefing had been returning 500 after any draft import.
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

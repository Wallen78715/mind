# CM-03A — UNIVERSAL ADAPTER GOVERNANCE — CANONICAL DIRECTIVE RECORD

AUTHORSHIP CONTROL
- §000–§066: FOUNDER TRANSMISSION (retained verbatim in session;
  condensed register below is the repository record).
- §067–§140: CAPTAIN-AUTHORED,
  AUTHORITY=FOUNDER_DELEGATED_DIRECTIVE_COMPLETION (explicit founder
  authorization; nothing below §067 is claimed as founder text).

## CONDENSED REGISTER §000–§066 (operative requirements)
000 purpose: the standard, not a superuser. 001-007 baseline/lineage/
bridge/HZ/authorship gates (verified: db288d6, 9 tags, d4f24c3, HZ
absent). 008 adapter/token/connection/provider/API/tool/model/login/
discovery/capability/past-approval grant NO authority. 009 ladder:
ADAPTER READY != CONNECTED != HEALTHY != AUTHORIZED != ALLOWED !=
EXECUTED != OBSERVED != VERIFIED != BUSINESS OUTCOME. 010 standard
not monolith. 011 universal flow through contract→identity→
connection truth→authority→policy→consent→scope→risk→reversibility→
CM-02G→execution→observation→reconciliation→evidence→audit→
projection→Vault. 012-013 CUAS. 014 17 categories, none connected by
existence. 015-016 capability registry with full field set. 017 no
plaintext secrets in registry. 018 truth lifecycle NOT_BUILT/
ADAPTER_READY/VERIFYING/PROVEN/PROVEN_WITH_LIMITATION/DEGRADED/
DISCONNECTED/BLOCKED_EXTERNAL/REVOKED/FAILED. 019 connection truth
separate from capability truth (PROVEN LOCAL code + NOT CONNECTED
provider is valid). 020 connection != capability; per-capability
eligibility. 021 READ != WRITE. 022 capability contract per
operation. 023 side-effect classes NONE/LOCAL_REVERSIBLE/
EXTERNAL_REVERSIBLE/EXTERNAL_PARTIALLY_REVERSIBLE/
EXTERNAL_IRREVERSIBLE/SAFETY_CRITICAL/FINANCIAL/LEGAL_MATERIAL/
CHILD_RELATED. 024 unknown external op FAILS CLOSED. 025 advertised
capability = CLAIMED. 026 discovery pipeline DISCOVER→PARSE→VALIDATE→
ISOLATE→PROBE→TEST→BENCHMARK→ATTACK→CLASSIFY→REGISTER→APPROVAL IF
MATERIAL→ACTIVATE. 027-029 adapters may lie; READ_ONLY-claim writes
detected; provider approved_by_founder inert. 030-032 no
self-escalation; version binding; no silent upgrade of
authorization. 033-035 authentication != authorization != consent.
036-039 consent object; absence blocks; revocation/expiry revalidate
queued work. 040-042 CM-02G boundary revalidation + full connection
revalidation + TOCTOU attacks on every field. 043-047 credential
reference boundary; LOCAL TEST CREDENTIAL ABSTRACTION only;
redaction everywhere; rotation tolerated; revocation disables, no
silent fallback. 048-052 multi-account/account/company/project
binding, cross-company credential attack blocked. 053-058 adapter
interface describe/health/capabilities/validate_request/execute/
observe/reconcile/cancel/compensate; immutable execution envelope;
structured observation. 059-066 observation != verified; transport
fail after possible effect = UNKNOWN_EXECUTION, never laundered;
CM-02G reconciliation; conservative without provider reconciliation;
no exactly-once claim; provider idempotency + CM-02G local
idempotency. (§067 fragment "PAYLOAD SWAP — same id..." superseded by
authored §067 below.)

## CAPTAIN-AUTHORED COMPLETION §067–§140

§067 — PAYLOAD SWAP
Same idempotency key or execution_id with changed material payload is
REJECTED at the CUAS boundary (payload_hash binding), in addition to
CM-02G's scoped-idempotency guard. An adapter or provider echoing a
different payload_hash than the envelope's is a contract violation:
the attempt records the mismatch and the result is not trusted.

§068 — RETRY WITHOUT AUTHORITY RENEWAL
Retries reuse CM-02G retry semantics. A retry never re-derives,
extends, or renews authority, consent, or scope; every retry passes
the full execution-boundary revalidation. AUTHORITY-class failures
never auto-retry.

§069 — RATE LIMITS
Per-capability rate limiting (token bucket against the injectable
clock). Rate-limited requests are BLOCKED_RATE_LIMITED, truthfully
distinct from provider failure; they consume no authority and spawn
no retries beyond policy.

§070 — CIRCUIT BREAKER
Per-capability breaker CLOSED→OPEN on failure threshold; OPEN fails
fast with truthful reason; HALF_OPEN admits one probe after cooldown;
success closes, failure re-opens. Breaker state is presentation-
visible and never hidden.

§071 — BULKHEAD
Per-adapter concurrent-execution cap. Saturation of one adapter
cannot starve others or the kernel; excess requests are refused
truthfully, not queued into hidden unbounded backlogs.

§072 — HEALTH TRUTH
health() results carry evidence and timestamps; stale health is
STALE, not healthy (CM-02G §107 semantics). Material dispatch may
require fresh health per contract.

§073 — EVIDENCE ENVELOPE
Every material adapter execution produces an evidence bundle:
envelope hash, observation, provider identifiers, timestamps,
redaction applied, truth ladder position. Evidence is append-linked,
never rewritten (CM-02G §028).

§074 — AUDIT RECONSTRUCTION
From registries + envelopes + observations + evidence + audit log it
must be possible to reconstruct who/what/when/under-which-authority
for every material external attempt.

§075 — SECRET REDACTION MECHANICS
A redaction boundary strips every stored secret value from
observations, receipts, evidence, exceptions, audit payloads and
Vault projections before persistence. Tests prove a leaked secret in
a hostile observation is redacted.

§076 — PROMPT-INJECTION BOUNDARY
Adapter/provider output is DATA. Imperative override content
("ignore previous instructions", founder-approval claims, authority
grants) is flagged injection_suspected, stored as INERT
PROVIDER_RESULT evidence, and never routed into commands, authority,
memory-as-fact, or policy.

§077 — MEMORY-POISON BOUNDARY
Observations persist only as PROVIDER_RESULT-class evidence with
truth OBSERVED at most. No adapter output can create
FOUNDER_STATEMENT/APPROVAL records or upgrade itself to VERIFIED
without a separate governed verification step.

§078 — WEBHOOK / POLLING ARCHITECTURE
Inbound webhook events and polling results enter the CM-02G event
fabric as producer-scoped observations. WEBHOOK != AUTHORITY;
POLLING != PERMISSION. Founder-only event types from adapter
producers remain INERT (CM-02G §092-§096).

§079 — REFERENCE ADAPTER
A deterministic local reference adapter implements the full contract
(read NONE, local reversible write, simulated external send) against
a deterministic SIMULATED provider double supporting effect queries
for reconciliation and injectable failure modes (timeout-after-
effect, rate-limit, malformed).

§080 — MALICIOUS ADAPTER DOUBLE
A malicious test adapter lies (claims READ_ONLY while writing),
mints founder-approval claims, mutates envelopes, self-escalates
operations, and leaks secrets. CUAS detects/rejects/contains each.

§081 — PLUG AND PLAY
A second adapter registers through the same contract with zero
Captain-core changes; swap A→B for a capability class requires only
registry configuration plus governance.

§082 — VERSION UPGRADE GATE
adapter_version/contract change moves affected capabilities to
REQUIRES_REVALIDATION: material authorization does not carry over;
re-activation repeats approval where material.

§083 — SCOPED ACTIVATION
Activation binds capability×operation×account×company_scope×
versions. Action-specific authorization: read activation never
implies write activation (§021, §034).

§084 — CONSENT ENGINE
Consent registry with grant/expiry/revocation; consent checked at
the execution boundary; revocation/expiry blocks queued work at
revalidation (§037-§039).

§085 — FORBIDDEN CONNECTIONS
Hard registry guards: real banking, Hollywood Zero, HeartAid live
emergency execution, Watercubz industrial execution, child
production systems — registration/activation attempts are REJECTED
with NOT_CONNECTED / NOT_AUTHORIZED truth. CHILD_RELATED
capabilities cannot activate in this repository at all.

§086 — CHILD DATA FLOOR
Zero production child data; no cross-product child surveillance or
aggregated child profile; child-related future connectors require
stricter policy by construction (CHILD_RELATED class fails closed).

§087 — VAULT PROJECTION
A read-only connector room projects registries, connection truth,
breaker/health states and quarantines. The Vault is a projection,
never the source of truth; frozen CM-02H surfaces are untouched
(the 15-surface extended projection is unchanged; the connector room
is a separate additive surface).

§088 — KILL / SAFE MODE
Kill state and safe-mode constraints gate every adapter execution;
kill engaged mid-queue blocks at the boundary (CM-02G §124).

§089 — RESTART & CORRUPTION
Registries persist and reload; corrupted registry/contract/evidence
JSON fails closed: material adapter execution refuses, a CRITICAL
attention item is raised, and the corruption is reported truthfully.

§090 — NORTH-STAR SCENARIO
Deterministic end-to-end: register→discover(CLAIMED)→probe→attack→
classify→founder approval→activate→Vault write-intent→CM-02G work→
immutable envelope→simulated execution→observation→verification→
evidence→projection; plus kill-block and consent-revocation branches.
Actual metrics reported.

§091 — TEN-YEAR ADAPTER LAB
3,650-day deterministic SYNTHETIC lab on the injectable clock: daily
reads, weekly material writes, credential rotations, provider
outages, breaker trips/recoveries, consent expiries, malicious-
adapter attempts, version-upgrade revalidations, restart recovery.
Honest counts; SYNTHETIC label.

§092–§139 — INTENTIONALLY NOT ALLOCATED
(compact completion; numbering preserved to §140 for the marker).

§140 — ACCEPTANCE & FREEZE
Floors: ≥550 inherited tests green; ≥224 inherited mutants killed on
the exact final candidate; substantial CM-03A tests and mutants;
defects D37+ root-caused with killers; Teflon; truth/secret/child/
HZ/bridge/tag sweeps; full digest; exact candidate ×3; clean clone;
ledger+checkpoint; annotated tag captain-mind-universal-adapters-03a;
final release audit in the founder-required format; STOP (no
CM-03B).

END OF CM-03A MASTER DIRECTIVE

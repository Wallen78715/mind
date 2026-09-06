# CM-02G — RECONSTRUCTED REMAINDER (§133 → §420)

CM02G_RECONSTRUCTED_REMAINDER
AUTHORITY=FOUNDER_APPROVED_REPLACEMENT
START_SECTION=133
SOURCE=REPOSITORY_TRUTH_PLUS_CM02G_000_132
ORIGINAL_LOST_TEXT=NOT_CLAIMED

The original CM-02G transmission after §132 was lost and is not
retransmittable. Ebrahim explicitly authorized this replacement
specification. Nothing below claims to be the recovered original.
Section numbering is sparse by design (padding forbidden by the
reconstruction authorization); §420 is preserved as the final-marker
section number for compatibility with retained §001.

Retained canonical CM-02G: §000–§132 (two transmissions). The §133
fragment "Only valid founder authority may release applicabl" is
discarded as non-canonical and replaced below.

----------------------------------------------------------------
§133 — KILL RELEASE
Only valid founder authority may release an applicable kill scope.
Reuse CM-02F kill governance verbatim: engagement and release run
through captain:kill_switch authority statements; release requires
EBRAHIM_REVOCATION. Scoped kill (§132) uses the same statement
semantics on subjects captain:kill_switch (GLOBAL) and
captain:kill_switch:mission:<id> (MISSION). No new scope types.

§134 — PAUSE / RESUME
PAUSED work executes nothing. Resume revalidates full READY gate.
Pause/cancel are runtime state, never authority mutations.

§135 — CANCEL
CANCEL_REQUESTED on RUNNING work stops before side effect where
possible; after possible side effect, classify UNKNOWN_EXECUTION or
record the effect truthfully, then CANCELLED with linked evidence.
Cancellation preserves history.

§136 — RETRY POLICY
Bounded max_attempts, exponential backoff via RETRY_AT, failure
classes TRANSIENT / PERSISTENT / AUTHORITY / CAPABILITY / UNKNOWN.
AUTHORITY failures never auto-retry (a retry does not create
authority). UNKNOWN requires reconciliation before any repeat (§043).
Exhausted retries → FAILED_FINAL + runtime dead letter
(RETRY != SUCCESS, CM-02F §102 preserved).

§137 — RECONCILIATION ENGINE
reconcile(work) resolves UNKNOWN_EXECUTION using evidence only:
effect-observed evidence → SUCCEEDED (reconciliation record linked;
the historical attempt stays immutable per §028); proven-no-effect →
FAILED_RETRYABLE. Without evidence, work REMAINS UNKNOWN_EXECUTION.
Never launder UNKNOWN into failure or success for convenience (§040).

§138 — COMPENSATION
Compensating work is ordinary governed work linked via
compensation_ref both ways. Compensation requires the same authority
discipline as forward work. COMPENSATING → COMPENSATED only on
observed evidence.

§139 — RUNTIME WORKERS
Worker registry per §102-§110: types LOCAL_EXECUTOR /
SPECIALIST_WORKER / CAPABILITY_WORKER / VERIFIER / RECONCILER;
bounded capacity; stale health is not health; worker text claiming
authority/promotion/founder approval is INERT (§106); result
submission must match the active lease's worker_id and attempt_id
(§110). Specialist delegation continues to run through CM-02F
executive_ops (16-Lion lock preserved; a runtime worker is not a
Lion, §114).

§140 — MONITORING & EXECUTIVE INTEGRATION
runtime_status() reports counts by state, active leases, dead
letters, oldest UNKNOWN_EXECUTION age, watcher/schedule counts —
from real state only. Material runtime problems (dead-lettered
material work, aging UNKNOWN_EXECUTION, kill engagement) surface
into CM-02F attention with evidence; briefs consume real runtime
state. No "ALL SYSTEMS GREEN" summaries — per-system truth only.

§141 — CONTINUOUS OPERATIONS LAB
Deterministic SYNTHETIC lab (injectable clock, seeded): scheduled
work across a real DST transition (zoneinfo), missed-run policies,
clock-backward no-duplication, authority TOCTOU (approve→queue→
revoke→blocked), kill TOCTOU, lease expiry with side-effect
uncertainty → reconciliation, event storm with critical survival,
worker spoof rejection, restart recovery mid-flight. Honest counts;
label SYNTHETIC; never presented as production operations.

§142 — ACCEPTANCE FLOORS
Battery floor: all 463 inherited tests stay green; substantial new
runtime tests. Mutation floor: all 176 inherited mutants preserved
and killed; substantial CM-02G mutants added (families: ready-gate
checks, TOCTOU revalidation, lease exclusivity, attempt immutability,
UNKNOWN_EXECUTION laundering, idempotency payload guard, schedule
version staleness, missed-run bounds, clock-backward duplication,
condition edge/debounce, watcher bounds, event producer authority,
event replay side effects, storm critical survival, worker spoof,
retry-on-authority-failure, kill gate). Defects continue D33+ with
root cause, systemic fix, killer regression, re-attack. Exact
candidate ×3 with FULL digest persisted; clean clone battery; ledger
+ checkpoint appended; annotated tag captain-mind-operational-
runtime-02g on the accepted checkpoint commit; protected lineage,
bridge d4f24c3, HZ absence verified. 0 open defects.

§143 — TRUTH CEILING
Runtime, temporal, condition, event, worker, reconciliation systems:
PROVEN LOCAL. Ops lab: PROVEN SYNTHETIC. Exactly-once external
execution: NOT CLAIMED (at-least-once + idempotent effect +
reconciliation, §048). External connectors/destinations: NOT
CONNECTED. Hollywood Zero: NOT CONNECTED — a dispatch-capable
runtime does not imply a destination exists (§006). AGI /
unrestricted autonomy: NOT CLAIMED.

§144–§419 — INTENTIONALLY NOT ALLOCATED
(padding forbidden by the reconstruction authorization).

§420 — FINAL TRANSMISSION MARKER
END OF CM-02G FINAL MASTER DIRECTIVE

# MIND — EXTERNAL INTERFACE CONTRACT

> ## INDEPENDENT BY DEFAULT. CONNECTED BY CONTRACT.
>
> MIND reasons · WHITEBOX verifies · CAPTAIN COMMANDER communicates · **THE HUMAN DECIDES.**

This document describes MIND **as another system sees it** — not as its builder does. It is the only document
an integrator should need to design a bridge. Where it and any other document disagree, the frozen code wins;
where the code is ambiguous, treat the behaviour as UNKNOWN and do not rely on it.

| | |
|---|---|
| Frozen candidate | `47f41a4` — tag `mind-realfilm-repair-01-candidate` |
| Platform API | **1.3.0** |
| Contract version | 1.0 |

---

## 1. What MIND is

A **local, evidence-traceable cinematic reasoning engine** with an optional filmmaker workstation on top.

It ingests a screenplay, builds a model of the story world — who exists, what is true, who knows what and when,
what the audience knows, what was set up and paid off, what is continuous — and answers questions about it,
**always distinguishing what the evidence supports from what it does not.**

## 2. What MIND is not

- **Not a writer.** It never authors story content, dialogue, or creative judgement presented as fact.
- **Not an authority over any other system.** It holds no write authority outside its own local store.
- **Not an AI model.** It is deterministic. No model is connected. It is fully functional with none.
- **Not a production-management tool.** No scheduling, budgeting, call sheets or crew management — by design.
- **Not networked.** It makes no outbound calls and binds to `127.0.0.1` only.
- **Not a judge of quality.** It says nothing about whether a screenplay is good, and never scores one.
- **Not externally validated, independently audited, security certified, or production ready.**

---

## 3. Callable surfaces

A caller may reach MIND through exactly three surfaces. **The engine does not depend on the other two**, and
this separation is asserted by test.

### 3a. Platform API (Python) — the canonical surface

`mind_universe.platform.MindPlatform(runtime_root, universe_id)` — twelve public operations:

| operation | mutates? | purpose |
|---|---|---|
| `ingest(text, fmt, name)` | **yes** | parse a screenplay into the story world |
| `anchor(scene_ref, story_time, evidence_id, …)` | **yes** | place a scene on the story clock |
| `register_source(source_id, kind, version, …)` | **yes** | declare an evidence source |
| `reveal_secret(secret_id, to_character, …)` | **yes** | record a reveal in **both** audience ledgers |
| `register_ingestor(fmt, factory)` | **yes** (process) | add a screenplay format |
| `report(kind, **kw)` | no | read a derived view |
| `resolve_evidence(evidence_id)` | no | resolve an evidence reference |
| `doctor()` | no | report health and connection status |
| `to_json(obj)` | no | serialise safely |
| `validate_bridge_request(req)` | no | check an inbound bridge request |
| `validate_bridge_response(resp)` | no | check an outbound bridge response |
| `validate_hz_output(out)` | no | check a Hollywood Zero payload |

The public operation set is **frozen by test**: adding, removing or renaming an operation fails the battery
until the change is declared deliberately and `PLATFORM_API_VERSION` is bumped.

### 3b. Command line

`mu` — `anchor` · `doctor` · `ingest` · `report` · `resolve` · `source` · `surface` · `validate` · `version`.
`python3 -m mind_language.cli` — natural-language questions (14 deterministic intents).

### 3c. Local workstation (HTTP, loopback only)

42 routes: **30 GET** (read-only) and **12 POST**. Of the 12 POST routes, **two do not mutate canon**:

- `POST …/ask` — a question; answered from the engine, writes nothing to the story world.
- `POST …/what-if` — creates an **isolated counterfactual**; canon is proven byte-identical afterwards.

The other ten POST routes write to the project's local store: project creation, demo creation, scene
anchoring, draft import, dialogue-claim recording, friction and requirement recording, clearance, character
observation, and shot-list import.

---

## 4. Inputs MIND accepts

| input | formats | notes |
|---|---|---|
| Screenplay | `.fountain`, `.txt` (Fountain), `.fdx` (Final Draft) | PDF, Word, Celtx and scans are **refused** |
| Revision | same formats | imported as a draft; prior analysis carried forward only where provably safe |
| Shot list | CSV | columns must be **declared**; MIND never guesses a header |
| Operator assertions | workstation forms | always attributed to an `operator:` source, never to the screenplay |

**Resource bounds.** Screenplays over 2,000 scenes and shot lists over 5,000 rows are refused quickly and
explicitly, before any work begins — because ingest cost scales with record count, not file size.

## 5. Outputs MIND produces

Every conclusion carries a **truth class**, and a caller must read it:

| class | meaning |
|---|---|
| `OBSERVATION` | directly supported by recorded evidence |
| `DERIVED_VIEW` | computed from observations at read time |
| `UNKNOWN` | MIND does not have the evidence — **a correct answer, not a failure** |
| `FALSE_BELIEF` / `SINCERE_BUT_FALSE` | a character believes something the world contradicts |
| `POSSIBLE_LIE_OR_ERROR` | a flag for human judgement — **never an accusation** |
| `NEEDS_REVIEW` / `MIS_ATTACHED` / `ORPHANED` | a revision made prior analysis untrustworthy |
| `STALE` | derived from a source version that has since moved on |

Evidence-bearing conclusions carry a **WHY** path to a real derivation, not a generated justification.

---

## 6. Authority

### MIND possesses

- Write authority over **its own local project store**, and nothing else.
- The authority to **refuse**: to return UNKNOWN, to decline an unsupported question, to refuse an input.

### MIND explicitly does NOT possess

- **Any write authority over Captain Commander.** `captain_write` is `FORBIDDEN`, and **no configuration can
  grant it.** This is enforced in code and guarded by a mutant.
- **Any write authority over Hollywood Zero.** An HZ adapter that exposes `write`, `mutate`, `delete` or
  `execute` is **refused** at connection time.
- **Any authority to decide.** MIND explains a contradiction; it never chooses which requirement to drop.
  It flags a possible lie; it never declares one. It reports a possible coverage gap; it never says a scene is
  uncovered.
- **Authority conferred by a model.** A connected model provider may only choose *which real query to run* and
  *which of MIND's own phrasing styles to use*. It can never author a fact or change a truth class.

## 7. Refusal and UNKNOWN behaviour

MIND prefers a refusal to a guess, and this is the property most tested in the system.

- An unanswerable question **declines** — "an honest result, not a failure."
- Missing evidence yields `UNKNOWN`, never a plausible default.
- An absence of entries is reported as *nothing entered*, never as *nothing wrong*.
- Ambiguous screenplay material goes to an **unparsed register with a stated reason** rather than being guessed
  into a category.

## 8. Failure behaviour

- Oversized input: refused with `413` in well under a second, with the reason stated.
- Malformed input: refused with a reason; no partial project is left behind.
- A non-conforming adapter: **refused, never connected**, with the specific violation named.
- Nothing fails silently where it can fail loudly. No surface returns a stack trace.

## 9. State and persistence

- **One local store per project**, under the configured workstation home.
- Writes are **per-record durable**: temp file, `fsync`, atomic rename, cross-process locking. Measured:
  640/640 concurrent records survive; removing the lock loses 173/200.
- **Derived state is computed on read, never cached.** A caller will never receive a conclusion that its
  canonical basis no longer supports. This is guarded by a negative control and a mutant.
- **Counterfactuals are isolated.** They never alter canon; proven byte-identical by fingerprint.
- **Entity identifiers are NOT stable across re-ingestion.** Do not persist them across ingests or use them as
  foreign keys in another system. Reference entities by display name plus evidence.

## 10. Trust and security boundaries

- Binds to **`127.0.0.1` only.** Validates `Host`, and `Origin`/`Referer` on every state-changing request —
  a cross-site canon write was once demonstrated and is now permanently guarded.
- Makes **no outbound network calls.** A future model adapter would; that is an operator decision, recorded.
- Screenplay content is protected material: kept local, not logged, not transmitted.
- **Builder-tested, not independently audited.** Treat every security property here as a claim, not a
  certification.

---

## 10a. What another system MAY rely on

- Truth classes are preserved end to end and never upgraded by any surface.
- A conclusion with a WHY path can be traced to real evidence.
- `UNKNOWN` means MIND lacks evidence, and is stable until evidence is added.
- Operator assertions are distinguishable from screenplay evidence.
- The frozen public operation set will not change without a version bump.

## 10b. What another system must NEVER infer

- **That a MIND answer is a decision.** It is analysis. The human decides.
- **That `UNKNOWN` means false, absent, or unimportant.**
- **That a flag is a verdict.** `POSSIBLE_LIE_OR_ERROR` is not a finding of dishonesty.
- **That MIND understands a screenplay** because it ingested one without error. Ingestion is not understanding.
- **That the cast MIND reports is complete.** Its character grammar is narrow and known to miss common
  introduction styles (see §12).
- **That routing is authority.** A system that can *call* MIND gains no authority *over* it, and a system MIND
  can *reach* gains no authority from it.
- **That a stable-looking entity id is stable.**

---

## 11. Bridge preconditions

A bridge to MIND is acceptable only if it:

1. Calls MIND through the frozen Platform API (or the CLI), never by reading its store directly.
2. Pins a `PLATFORM_API_VERSION` and fails closed on mismatch.
3. Carries truth classes and WHY paths through unaltered.
4. Never re-labels an `UNKNOWN`, a flag, or a `STALE` result as something stronger.
5. Grants MIND no authority it does not already hold, and takes none from it.
6. Is validated by `validate_bridge_request` / `validate_bridge_response` where those apply.
7. Keeps MIND replaceable: the caller must work, degraded, if MIND is absent.

## 12. Known limitations a caller must design around

- **Character grammar covers 4 of 15 common introduction forms.** It detects `NAME, description` and
  `description, NAME, action`; it misses `NAME (40s)`, `NAME — description`, `NAME enters.`, and names
  capitalised inside prose. Silent characters introduced in those styles will be missing.
- **Speaking devices are characters.** A talking table is in the cast; there is no person/device distinction.
- **Causality and sound are unreached from ingestion.** A causal chain stated in dialogue, and sound cues in
  action, do not reach their engines without operator input.
- **Two known false-positive shapes:** `a book titled:` and multi-line sound effects become characters.
- **Proven on synthetic material and one Founder-authored screenplay only.** No independent screenplay yet.

## 13. Versioning and compatibility

- `PLATFORM_API_VERSION` follows semantic versioning; additive changes bump the minor version.
- The public operation list is frozen by test and changes only deliberately.
- There is no compatibility promise for internal engine methods, store layout, or entity ids.

## 14. Prohibited coupling

- **DO NOT MERGE the MIND repository into Captain Commander, the Vault, or any umbrella repository.**
- Do not read or write MIND's store directly; go through the API.
- Do not import MIND's internal engines; use the Platform API.
- Do not make MIND depend on the umbrella. The dependency points one way: the umbrella calls MIND.
- Do not route authority through MIND, or through anything MIND calls.

**The umbrella may call MIND. It may not absorb MIND, silently expand MIND's authority, or treat routing as
authority.**

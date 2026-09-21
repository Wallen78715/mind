# START HERE — MIND MASTER BUNDLE

> ## INDEPENDENT BY DEFAULT. CONNECTED BY CONTRACT.
> MIND reasons · WHITEBOX verifies · CAPTAIN COMMANDER communicates · **THE HUMAN DECIDES.**

You are holding the complete, self-contained handoff of **MIND** — a cinematic reasoning system. Everything
needed to understand it, verify it, restore it, and design a bridge to it is in this bundle. You do not need the
machine it was built on, or the conversation it was built in.

---

## 1. WHAT THIS IS

MIND is a **local, evidence-traceable cinematic reasoning engine** with a filmmaker workstation on top. It reads
a screenplay and models the story world: who exists, what is true, who knows what and when, what the audience
knows, what is set up and paid off, what is continuous. It answers questions about that world and **always
separates what the evidence supports from what it does not.**

It is deterministic, runs entirely locally, needs no AI model, and makes no network calls.

## 2. WHAT IS FROZEN

**The canonical frozen MIND is `47f41a4`** — tag `mind-realfilm-repair-01-candidate`.

This is the MU-FINAL-01 system plus one narrow, proven repair to how it recognises characters. It earned its
frozen status independently — its own gate, its own mutation campaign, its own checkpoint gate — and did not
inherit assurance from anything earlier.

Earlier frozen points are preserved and must never move:

| ref | what it is |
|---|---|
| `2c1acbc` — `mind-internal-complete-01-candidate` | MU-FINAL-01, the original internally-complete MIND |
| `0358d58` · `332f096` · `21d4ba1` | protected historical anchors |

Exact identities, digests and gate results are in **`MIND-MASTER-MANIFEST.json`**.

## 3. WHAT IS PAUSED

**MU-REALFILM-02 — PAUSED, awaiting an independently authored screenplay.**

It is not complete, not failed, and not part of the frozen candidate. It is waiting for a screenplay from a
writer who knew nothing about MIND — something that cannot be produced from inside the project. Read
**`MU-REALFILM-02-PAUSED.md`** for why, what has been proven, what has not, and exactly what event resumes it.

## 4. WHAT IS NOT INCLUDED

- **No model provider.** The adapter contract exists and is validated; nothing is connected.
- **No Hollywood Zero connection.** No service exists; `NOT_CONNECTED` is correct.
- **No Captain Commander write access.** Permanently `FORBIDDEN`; no configuration can grant it.
- **No independently authored screenplay** — see §3.
- **No external validation, independent audit, or security certification.** Everything here is builder-tested.
- **No production deployment.** Local, single-user, loopback only.
- **No screenplay text from the Founder.** Real screenplays are referenced by hash only.

## 5. HOW TO RESTORE IT

```bash
git clone MIND-MASTER-BUNDLE.bundle mind
cd mind
git checkout mind-realfilm-repair-01-candidate      # the frozen MIND
pip install -e .
```

To read the handoff documents, check out the `mind-master` branch — its product code is identical to the frozen
candidate; it adds only these documents.

## 6. HOW TO VERIFY IT

```bash
sha256sum -c MIND-MASTER-BUNDLE.bundle.sha256          # the bundle is intact
git rev-parse mind-realfilm-repair-01-candidate^{commit}   # must equal the manifest's frozen_commit
python3 -m unittest discover -s tests                  # expect: Ran 1361 tests ... OK
python3 scripts/mu_gate.py --runs 1 --source-root .    # expect: GATE MU-M0: PASS
python3 rehearsal/workstation_live_server_check.py     # expect: LIVE SERVER PROOF: 34/34 PASS
```

The manifest lists every transport-critical artifact with its SHA-256. Anything that doesn't match was not
delivered as frozen.

## 7. HOW TO CONNECT TO IT

**Read `MIND-EXTERNAL-INTERFACE-CONTRACT.md` before designing anything.** It is MIND described from the outside:
what it accepts, what it returns, what every truth class means, what authority it holds and refuses, and — most
importantly — what a caller must never infer from a MIND answer.

In brief: call MIND through its frozen Platform API (Python) or CLI. Pin `PLATFORM_API_VERSION` (1.3.0) and fail
closed on mismatch. Carry truth classes through unaltered. Never treat an `UNKNOWN` or a flag as something
stronger. Design the caller to work, degraded, if MIND is absent.

## 8. WHAT MUST NEVER BE MERGED OR GIVEN AUTHORITY

- **Never merge the MIND repository into Captain Commander, the Vault, or any umbrella repository.** MIND shares
  ancestry with Captain Commander (`3018537`); that is provenance, not an invitation. See
  **`MIND-REPOSITORY-INDEPENDENCE.md`**.
- **Never give MIND write authority over another system.** It writes only to its own local store.
- **Never let a connection grant authority.** A system that can call MIND gains no authority over it.
- **Never treat routing as authority.** The umbrella may *call* MIND; it may not *absorb* it.
- **Never let a model author facts.** A connected provider may choose which real query to run, nothing more.

---

## Reading order

1. `START-HERE.md` — this file
2. `MIND-EXTERNAL-INTERFACE-CONTRACT.md` — how another system sees MIND
3. `MIND-MASTER-MANIFEST.json` — identities, digests, gate results
4. `MU-REALFILM-02-PAUSED.md` — the open question
5. `MIND-REPOSITORY-INDEPENDENCE.md` — why MIND stays separate
6. `mega/` — full evidence history, programme by programme

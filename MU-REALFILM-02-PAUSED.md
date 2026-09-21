# MU-REALFILM-02 — PAUSED

## STATE: PAUSED — AWAITING EXTERNAL WRITER INPUT

This is an **intentional resting state**. MU-REALFILM-02 is **not** completed, **not** failed, **not** abandoned,
and **not** included in the frozen MIND candidate. It is waiting for one input that cannot be produced from
inside this project.

| | |
|---|---|
| Programme | MU-REALFILM-02 — Independent Screenplay Generalisation Test |
| Branch | `mu-realfilm-02` (tip `de3bf6b`), carried into `mind-master` |
| Directive | `mind_universe/directives/MU-REALFILM-02-DIRECTIVE.txt` · sha256 `f4be87f2cec840dc…` |
| Stopped at | **§4 — Input Gate** |
| Frozen candidate it tests | `47f41a4` (`mind-realfilm-repair-01-candidate`) — unaffected by this pause |

---

## Why it is paused

MU-REALFILM-02 asks one question: **does the repaired character representation survive a screenplay written by
someone who knew nothing about MIND?**

Answering it requires a screenplay that is genuinely independent. None exists. Every candidate available is
disqualified by the directive itself:

| candidate | why disqualified |
|---|---|
| *Captain Commander — The Case of the Missing Roar* | the artifact the repair was built against |
| `adversary.fountain`, `adversary_rev2.fountain`, `harbour.fountain` | written by the builder |
| `SALVAGE.fountain` | written by the builder, **after** seeing the repair |

**Independence cannot be manufactured.** Writing another screenplay from inside the project would test the
builder's assumptions against themselves, which is exactly what this programme exists to avoid.

## What external input is missing

**One screenplay, written by someone with no knowledge of MIND, its parser, or its repair.** Delivered as an
original `.fountain`, `.fdx`, or `.txt` file — not a PDF, not pasted text — with a completed provenance form.

A commission package for an external writer exists: a writer brief, a delivery specification, and a provenance
and rights form (all safe to send), plus an internal checklist (not to be sent).

## What has already been proven — before the pause

Three sections of the directive inspect the **repair itself** and need no new screenplay. They were run:

- **§16 overfit test — clean.** No semantic hardcoding: the only occurrences of the first film's names in the
  parser are two explanatory comments. No structural overfit: 12 of 12 varied introduction styles detected.
- **§17 false-positive campaign** — two real gaps found (below).
- **§10 / §18 introduction and false-negative campaigns** — one major gap found (below).

## What has NOT been proven

- **That the repair generalises.** Nothing about generalisation can be claimed until an independent screenplay
  has been run. The pre-gate work shows only that the repair is not overfit to one film; it does not show the
  repair works on another.

## Findings logged at the gate — none repaired

| id | class | finding |
|---|---|---|
| RF2-F1 | `DISPLAY_CONTEXT_FAILURE` | `a book titled:` is not in the display vocabulary → `THE LONG WINTER` became a character |
| RF2-F2 | `CHARACTER_FALSE_POSITIVE` | a **multi-line** sound effect (`THUD THUD / THUD.`) becomes a character |
| RF2-F3 | `INTRODUCTION_PATTERN_GAP` | the repaired grammar covers **4 of 15** common introduction forms |

**Repair is prohibited during this programme (§23).** These wait for adjudication and a possible
`MU-REALFILM-REPAIR-02`.

## A prediction recorded before the test

Written into the evidence before any independent screenplay exists, so it cannot be claimed retroactively:

> **Partial generalisation — §26 outcome B.** Not clean success, not gross overfit. If the independent
> screenplay favours `NAME (40s)`, `NAME — description`, or `NAME enters.`, MIND will miss characters.

## What event permits resumption

MU-REALFILM-02 resumes when, and only when:

1. an independently authored screenplay file is placed in the uploads location; and
2. it arrives with a completed provenance form establishing author, date, and that the author had no knowledge of
   MIND or its tests.

On resumption: verify state, fingerprint the file **before** anything touches it, record provenance under §5,
and run the frozen repair candidate against the **raw** file first. §2 and §3 are already complete and must not
be redone.

## Confirmation: this pause weakens nothing

**The frozen candidate `47f41a4` makes no claim that depends on MU-REALFILM-02.** Every claim it carries is
scoped to the artifacts it was actually tested against. The pause neither adds to nor subtracts from those
claims; it simply leaves the generalisation question open, which is where it honestly stands.

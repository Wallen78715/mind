# MIND — REPOSITORY INDEPENDENCE

## DO NOT MERGE THE MIND REPOSITORY INTO CAPTAIN COMMANDER, THE VAULT, OR ANY UMBRELLA REPOSITORY.

**Integrate through versioned contracts and bridges only. The umbrella references MIND as an independent
system.**

---

## Why this document exists

MIND's git history shares ancestry with Captain Commander. Its earliest commit descends from Captain Commander
base `3018537`, because MIND was built as a sibling working tree alongside it.

**That shared ancestry is historical provenance. It is not an invitation to merge.**

When MIND arrives in a room that already holds a Captain Commander repository, the two histories will *look*
related — and `git` will happily report a common ancestor and offer to combine them. They must not be combined.

## What the shared ancestry means, precisely

- MIND's history contains the Captain Commander commits up to `3018537`, because it began there.
- Nothing MIND built after that point was ever written into Captain Commander. MIND never modified it.
- Captain Commander base `3018537` was preserved unmodified throughout, and remains so.

## What independence means in practice

| do | do not |
|---|---|
| keep MIND as its own repository, with its own history | merge MIND's history into any other repository |
| reference MIND from the umbrella by version and contract | vendor MIND's source into another codebase |
| call MIND through its frozen Platform API | import MIND's internal engines |
| design bridges against `MIND-EXTERNAL-INTERFACE-CONTRACT.md` | read or write MIND's store directly |
| let the umbrella depend on MIND | let MIND depend on the umbrella |

## Why it matters

Every property that makes MIND trustworthy — frozen public surface, truth classes preserved end to end, no write
authority outside its own store, Captain write permanently forbidden — was proven **for MIND as an isolated
system**. Merging repositories would not merely tangle history; it would silently invalidate the conditions
under which those properties were proven.

**Independent by default. Connected by contract.**

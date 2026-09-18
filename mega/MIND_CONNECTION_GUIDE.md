# MIND — CONNECTION GUIDE

**Independent by default, connected by contract.** Every connection below is optional. MIND works fully with
none of them configured, and it never fabricates a stand-in for one.

Connecting is deliberately small: you write an adapter object, you point an environment variable at it, and
MIND validates it before trusting it. If your adapter does not satisfy the contract, MIND **refuses it and
tells you why** rather than connecting it and hoping.

Check status at any time: the **Connections** page in the workstation, or:

```python
from mind_universe import connections
connections.status()
```

---

## 1. Model provider  ·  `MIND_MODEL_PROVIDER`

**Status today: NOT_CONFIGURED.** This is the honest state, not a failure — the whole natural-language layer
works deterministically without a model.

**What you supply**

```python
# my_package/my_provider.py
from mind_language.provider import ModelProvider, QueryProposal

class MyProvider(ModelProvider):
    identity = "whichever-model-you-chose"          # recorded in every answer's provenance

    def is_configured(self):
        return True

    def route(self, question, catalog):
        """Map a natural-language question to ONE of MIND's real queries.

        `catalog` is the list of (intent, description, needs) MIND actually supports. Return a QueryProposal
        naming one of those intents, or None if you cannot map it — returning None is always safe, because
        MIND falls back to its deterministic interpreter.

        You are choosing WHICH REAL QUESTION TO ASK. You are not answering."""
        intent = ...      # one of the intent names in `catalog`
        return QueryProposal(intent, {"character": "ALEX"}, self.identity)

    def select_phrasing(self, intent, available_styles):
        """Choose one of MIND's OWN pre-written phrasing styles, by key. Return a key from
        `available_styles`, or None for MIND's default. You cannot supply prose here."""
        return available_styles[0]
```

Then:

```bash
export MIND_MODEL_PROVIDER="my_package.my_provider:MyProvider"
```

**What MIND validates before connecting it:** that `is_configured`, `route` and `select_phrasing` exist and are
callable; that `route()` returns a routing proposal and **not prose**; that `select_phrasing()` returns a style
**key** and not prose; and that neither raises. Any failure → `REFUSED`, with the specific problem listed.

**Authority once connected: INTERPRET / PRESENT ONLY.** The provider chooses which real query runs and which
MIND-owned phrasing style is used. It can never author a fact, never alter one, and never drop an epistemic
label — those paths do not exist in the code, and mutants prove it.

---

## 2. Hollywood Zero  ·  `MIND_HZ_ADAPTER`

**Status today: NOT_CONNECTED.** MIND has never been connected to a Hollywood Zero service.

**What you supply**

```python
# my_package/hz.py
class MyHollywoodZeroAdapter:
    def status(self):
        """Return at least {'state': 'CONNECTED'} (or your own richer status)."""
        return {"state": "CONNECTED", "endpoint": "https://..."}

    def read_project(self, project_id):
        """Return whatever your HZ service exposes for this project. READ ONLY."""
        return {...}
```

```bash
export MIND_HZ_ADAPTER="my_package.hz:MyHollywoodZeroAdapter"
```

**What MIND validates:** that `status()` and `read_project()` exist, that `status()` returns a dict with a
`state`, and — importantly — that the adapter does **not** expose `write`, `write_canon`, `mutate`,
`delete_project` or `execute`. An adapter offering any of those is **REFUSED**, because MIND has no authority
to write Hollywood Zero canon and an adapter that offers it is a mistake worth catching at connection time.

---

## 3. Captain Commander  ·  not configurable, by design

Captain write access is **FORBIDDEN** and no configuration can grant it. MIND reads Captain-facing adapters
(authority, capability) and never writes Captain state. This is asserted by a test and guarded by a mutant, so
it cannot be loosened by accident.

---

## 4. Whitebox  ·  contract only

Whitebox is a separate programme. MIND holds no Whitebox dependency and none is planned here: the intended
future shape is MIND produces a result with provenance → Whitebox evaluates trust/evidence boundaries → a
human decides. Nothing in MIND needs to change for that, which is the point of keeping them independent.

---

## What a connection can never do

* It cannot grant authority. Connecting a system does not give it write access to MIND's canon, and does not
  give MIND write access to it.
* It cannot make MIND claim more than its evidence supports. The truth ceiling is computed from records, not
  from what is connected.
* It cannot silently degrade. A connection that does not satisfy its contract is refused with a reason, and
  MIND carries on working without it.

## If a connection is refused

The Connections page and `connections.status()` give the exact problem — a missing method, prose returned where
a key was required, an import error, or a forbidden write method. Fix that one thing and the connection is
accepted. Nothing else in MIND needs to change.

"""MU-MODEL-01 — the provider-neutral model contract.

Governing law (from the master directive §2, §22, §48, §60): a model is an INTERPRETER/PRESENTER, never an
authority. The deterministic MIND engine is the sole source of facts. This contract enforces that structurally:

  * A `ModelProvider` may only do two things:
      1. `route(question, catalog)` — map a natural-language question to ONE of the engine's *existing*
         structured queries (an intent name + parameters). It proposes *which real question to ask*. It does
         NOT answer. The engine then runs that real query and the engine's result is authority.
      2. `rephrase(text)` — optionally offer alternative prose for an answer whose FACTS were already fixed by
         the deterministic renderer. In Step 1 the renderer's factual text is authoritative; a provider's
         rephrase is not trusted for facts. The seam exists for the future; it cannot inject a claim.

  * Because a provider can only pick a real query (never author a result), a misbehaving or hostile provider
    cannot fabricate a fact. The worst it can do is route to the wrong real query or an unknown one — both of
    which fail honestly.

  * `NullProvider` is the default and returns nothing: MODEL_NOT_CONFIGURED. The whole layer is fully useful
    without any provider, via the deterministic interpreter (intents.py). No vendor is wired here; the
    architecture is provider-neutral.

No network, no vendor SDK, no external call lives in this module or anywhere in mind_language. A real provider
would be a separate, injected adapter — additive and removable — and would still be bound by this contract.
"""


class QueryProposal:
    """A provider's proposal to run one real engine query. It is a ROUTING decision, not an answer."""

    __slots__ = ("intent", "params", "proposed_by")

    def __init__(self, intent: str, params: dict, proposed_by: str):
        self.intent = intent
        self.params = dict(params or {})
        self.proposed_by = proposed_by   # provenance: which provider proposed this routing


class ModelProvider:
    """Contract for an optional natural-language model. Subclasses may ONLY route and rephrase."""

    #: human-readable identity, recorded in every answer's provenance (§48 explicit model provenance)
    identity = "abstract-provider"

    def is_configured(self) -> bool:
        return False

    def route(self, question: str, catalog) -> "QueryProposal | None":
        """Map NL -> a proposed (intent, params) drawn from the catalog of REAL queries, or None if it cannot.
        Must never return an answer; only a routing proposal. Returning None means 'I cannot route this'."""
        return None

    def rephrase(self, text: str) -> "str | None":
        """Optionally offer alternative prose for already-fixed factual text. Not trusted for facts in Step 1."""
        return None

    def select_phrasing(self, intent: str, available_styles) -> "str | None":
        """SELECT one of MIND's own pre-validated phrasing styles by key (Step 3). The provider may ONLY pick
        from `available_styles`; it never authors text. Returning a key not in the set, or None, means MIND
        uses its default. This is presentation only — it never affects facts or epistemic labels."""
        return None


class NullProvider(ModelProvider):
    """The default: no model configured. The deterministic interpreter does all the work."""

    identity = "none (MODEL_NOT_CONFIGURED)"

    def is_configured(self) -> bool:
        return False

    def route(self, question, catalog):
        return None

    def rephrase(self, text):
        return None

    def select_phrasing(self, intent, available_styles):
        return None

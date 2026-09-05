"""Model-neutral brain interface.

Captain Mind is not hardwired to one AI model. Providers are registered
per kind (reasoning / coding / vision / voice / video / model_3d).
Captain identity lives in the IdentityKernel, never inside a provider,
so model swaps cannot change who Captain is.

For CM-01A only a local deterministic planner is LOCAL REAL. All other
kinds are honestly absent until real adapters exist.
"""

MODEL_KINDS = ("reasoning", "coding", "vision", "voice", "video", "model_3d")


class BrainError(Exception):
    pass


class BrainProvider:
    name = "abstract"
    kind = "reasoning"

    def complete(self, prompt: str) -> str:
        raise NotImplementedError


class LocalDeterministicPlanner(BrainProvider):
    """Local, deterministic, dependency-free planner. LOCAL REAL only —
    it is not a large language model and never pretends to be one."""

    name = "local-deterministic-planner-v1"
    kind = "reasoning"

    def complete(self, prompt: str) -> str:
        return f"[local-plan] {prompt.strip()}"

    def interpret(self, text: str) -> dict:
        low = text.lower()
        needed = ["planning"]
        goal = "general"
        if any(w in low for w in ("trailer", "film", "movie", "video", "render", "shot")):
            goal = "cinematic_production"
            needed.append("hollywood_zero.production")
        if any(w in low for w in ("speak", "voice", "say")):
            goal = "voice_output" if goal == "general" else goal
            needed.append("captain_voice")
        return {"goal": goal, "needed_capabilities": needed, "interpreter": self.name}

    def plan(self, text: str) -> list:
        low = text.lower()
        if "trailer" in low:
            return [
                {"step": "Define trailer concept and 20-second beat sheet", "capability": "planning"},
                {"step": "Draft shot list (est. 6-8 shots for 20s)", "capability": "planning"},
                {"step": "Define required assets: approved Captain body, voice, music rights", "capability": "planning"},
                {"step": "Submit production order to Hollywood Zero", "capability": "hollywood_zero.production"},
                {"step": "Hollywood Zero QA + founder review of cut", "capability": "hollywood_zero.production"},
            ]
        return [{"step": f"Produce written plan for: {text.strip()}", "capability": "planning"}]


class BrainRouter:
    def __init__(self, audit):
        self.audit = audit
        self._providers = {}

    def register(self, provider: BrainProvider):
        if provider.kind not in MODEL_KINDS:
            raise BrainError(f"unknown model kind '{provider.kind}'")
        prev = self._providers.get(provider.kind)
        self._providers[provider.kind] = provider
        self.audit.append({
            "event": "BRAIN_PROVIDER_SWAP" if prev else "BRAIN_PROVIDER_REGISTERED",
            "kind": provider.kind,
            "provider": provider.name,
            "previous": prev.name if prev else None,
        })
        return provider

    def provider_for(self, kind: str) -> BrainProvider:
        if kind not in self._providers:
            raise BrainError(f"no provider registered for kind '{kind}'")
        return self._providers[kind]

    def registered(self) -> dict:
        return {k: p.name for k, p in self._providers.items()}

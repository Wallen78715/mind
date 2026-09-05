"""Capability registry.

Captain must never claim a capability exists unless registry truth
supports it. States (spec section 5):

  NOT BUILT / ADAPTER READY / NOT CONNECTED / BLOCKED EXTERNAL /
  SIMULATED / LOCAL REAL / VERIFYING / PROVEN / PROVEN WITH LIMITATION /
  FAILED / DEGRADED / NEEDS EBRAHIM

Executable states: LOCAL REAL, PROVEN, PROVEN WITH LIMITATION.
Those three require evidence at registration/promotion time.
"""
import enum
import time


class CapabilityState(str, enum.Enum):
    NOT_BUILT = "NOT BUILT"
    ADAPTER_READY = "ADAPTER READY"
    NOT_CONNECTED = "NOT CONNECTED"
    BLOCKED_EXTERNAL = "BLOCKED EXTERNAL"
    SIMULATED = "SIMULATED"
    LOCAL_REAL = "LOCAL REAL"
    VERIFYING = "VERIFYING"
    PROVEN = "PROVEN"
    PROVEN_WITH_LIMITATION = "PROVEN WITH LIMITATION"
    FAILED = "FAILED"
    DEGRADED = "DEGRADED"
    NEEDS_EBRAHIM = "NEEDS EBRAHIM"


EXECUTABLE_STATES = {
    CapabilityState.LOCAL_REAL,
    CapabilityState.PROVEN,
    CapabilityState.PROVEN_WITH_LIMITATION,
}

EVIDENCE_REQUIRED = EXECUTABLE_STATES


class CapabilityError(Exception):
    pass


class UnknownCapability(CapabilityError):
    pass


class CapabilityNotExecutable(CapabilityError):
    pass


class CapabilityRegistry:
    FILE = "capabilities.json"

    def __init__(self, store, audit):
        self.store = store
        self.audit = audit
        self._caps = store.read_json(self.FILE, {})

    def _persist(self):
        self.store.write_json(self.FILE, self._caps)

    def register(self, name: str, state, evidence: str = None, note: str = "") -> dict:
        state = CapabilityState(state)
        if state in EVIDENCE_REQUIRED and not evidence:
            raise CapabilityError(
                f"state '{state.value}' requires evidence; none supplied for '{name}'"
            )
        rec = {
            "name": name,
            "state": state.value,
            "evidence": evidence,
            "note": note,
            "updated_at": time.time(),
        }
        self._caps[name] = rec
        self._persist()
        self.audit.append({"event": "CAPABILITY_REGISTERED", **rec})
        return rec

    def register_if_absent(self, name: str, state, evidence: str = None, note: str = ""):
        if name not in self._caps:
            return self.register(name, state, evidence=evidence, note=note)
        return self._caps[name]

    def known(self, name: str) -> bool:
        return name in self._caps

    def truth(self, name: str) -> dict:
        if name not in self._caps:
            raise UnknownCapability(f"capability '{name}' is not in the registry")
        return dict(self._caps[name])

    def state_of(self, name: str) -> CapabilityState:
        return CapabilityState(self.truth(name)["state"])

    def assert_executable(self, name: str) -> CapabilityState:
        st = self.state_of(name)
        if st not in EXECUTABLE_STATES:
            raise CapabilityNotExecutable(
                f"capability '{name}' is '{st.value}' and may not be executed"
            )
        return st

    def all_truth(self) -> dict:
        return {k: dict(v) for k, v in self._caps.items()}

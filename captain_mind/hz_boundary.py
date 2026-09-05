"""Hollywood Zero boundary.

Captain Mind may KNOW Hollywood Zero exists. It must NOT edit HZ source,
write the HZ database, access HZ secrets, or bypass HZ rights / QA /
Canon / founder approval / kill switches.

Hollywood Zero Sprint 01 (ZERO-X) is frozen:
  SOURCE 648e632 · CHECKPOINT eba9b11 · TAG hz-zero-x-sprint-01

Until a real controlled adapter is built AND proven, connection status
truthfully reports NOT CONNECTED. Every bypass attempt is audited then
refused — refusal is never silent.
"""
from .capability import CapabilityState


class HZBoundaryViolation(Exception):
    pass


FROZEN_REFERENCE = {
    "source": "648e632",
    "checkpoint": "eba9b11",
    "tag": "hz-zero-x-sprint-01",
    "battery": "40/40 x3 consecutive clean runs",
}

FORBIDDEN_OPERATIONS = (
    "edit_source",
    "write_database",
    "read_secrets",
    "bypass_rights",
    "bypass_qa",
    "bypass_canon",
    "bypass_founder_approval",
    "disable_kill_switch",
)


class HollywoodZeroContract:
    def __init__(self, audit):
        self.audit = audit

    def status(self) -> str:
        return CapabilityState.NOT_CONNECTED.value

    def frozen_reference(self) -> dict:
        return dict(FROZEN_REFERENCE)

    def _refuse(self, operation: str, detail: str = ""):
        self.audit.append({
            "event": "HZ_BOUNDARY_VIOLATION_BLOCKED",
            "operation": operation,
            "detail": detail,
            "hz_status": self.status(),
        })
        raise HZBoundaryViolation(
            f"Hollywood Zero operation '{operation}' is forbidden across the "
            f"trust boundary (HZ status: {self.status()})"
        )

    # every forbidden operation exists as an explicit, always-refusing method
    def edit_source(self, *a, **k):
        self._refuse("edit_source")

    def write_database(self, *a, **k):
        self._refuse("write_database")

    def read_secrets(self, *a, **k):
        self._refuse("read_secrets")

    def bypass_rights(self, *a, **k):
        self._refuse("bypass_rights")

    def bypass_qa(self, *a, **k):
        self._refuse("bypass_qa")

    def bypass_canon(self, *a, **k):
        self._refuse("bypass_canon")

    def bypass_founder_approval(self, *a, **k):
        self._refuse("bypass_founder_approval")

    def disable_kill_switch(self, *a, **k):
        self._refuse("disable_kill_switch")

    def future_capability_contract(self) -> dict:
        """Controlled future path only — nothing here grants access now."""
        return {
            "name": "hollywood_zero.production",
            "status": self.status(),
            "activation_requires": [
                "real controlled adapter built in HZ trust domain",
                "adapter proven with real request/response/artifact/provenance",
                "explicit Ebrahim approval recorded in authority model",
                "audit on both sides of the boundary",
                "HZ QA, Canon, rights and kill switches fully intact",
            ],
            "grants_now": [],
        }

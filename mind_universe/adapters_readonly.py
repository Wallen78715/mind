"""Read-only governed adapters (M0 outcome 12).

MU reads captain-mind facilities that actually exist — AuthorityModel,
CapabilityRegistry, the Hollywood Zero boundary contract — through
adapters that:

  * hold NO reference to the wrapped model (only bound read closures), so
    there is no `_model.record(...)` path to reach;
  * return deep copies, so callers cannot mutate model state through a
    returned object;
  * expose a provably empty write surface (see ``write_surface``);
  * carry the universe_id they were opened for and stamp it on every
    answer (M0 outcome 13);
  * never fabricate: the HZ adapter answers NOT CONNECTED / UNKNOWN for
    everything and never raises on a read (silence is not safety, but a
    fabricated value is worse).
"""
import copy
import re

from .ownership import validate_universe_id

_WRITE_VERB_RE = re.compile(
    r"^(record|write|set|put|delete|remove|promote|approve|reject|revoke|"
    r"append|update|commit|activate|connect|execute|kill|persist|register|"
    r"mutate|save|store|edit|bypass|disable|grant)")


def write_surface(obj):
    """Public method names on obj that read as write verbs. A read-only
    adapter must return an empty list here."""
    names = []
    for n in dir(obj):
        if n.startswith("_"):
            continue
        if callable(getattr(obj, n, None)) and _WRITE_VERB_RE.match(n):
            names.append(n)
    return sorted(names)


def holds_writable_reference(obj):
    """True if any attribute of obj exposes a 'record'/'write'/'register'
    method — i.e. a live model leaked into the adapter."""
    for v in vars(obj).values():
        for verb in ("record", "write_json", "register", "append"):
            if callable(getattr(v, verb, None)):
                return True
    return False


class ReadOnlyAdapterError(Exception):
    pass


class AuthorityReadAdapter:
    """Reads founder approval state and statements. No record()."""

    def __init__(self, authority_model, universe_id):
        self.universe_id = validate_universe_id(universe_id)
        # bind read closures only; do not keep the model
        self._approval_state = authority_model.approval_state
        self._statements = authority_model.statements

    def approval_state(self, subject):
        return {"universe_id": self.universe_id, "subject": subject,
                "state": str(self._approval_state(subject)),
                "source": "captain_mind.authority", "truth": "OBSERVATION"}

    def is_approved(self, subject):
        return self.approval_state(subject)["state"] == "APPROVED"

    def statements(self, subject=None):
        return {"universe_id": self.universe_id,
                "statements": copy.deepcopy(list(self._statements(subject))),
                "source": "captain_mind.authority", "truth": "OBSERVATION"}


class CapabilityReadAdapter:
    """Reads capability truth. Existence of an adapter is never CONNECTED."""

    def __init__(self, registry, universe_id):
        self.universe_id = validate_universe_id(universe_id)
        self._known = registry.known
        self._truth = registry.truth
        self._all = registry.all_truth

    def truth(self, name):
        if not self._known(name):
            return {"universe_id": self.universe_id, "capability": name,
                    "state": "UNKNOWN", "truth": "UNKNOWN",
                    "source": "captain_mind.capability"}
        t = copy.deepcopy(self._truth(name))
        return {"universe_id": self.universe_id, "capability": name,
                "state": str(t.get("state")), "detail": t,
                "truth": "OBSERVATION", "source": "captain_mind.capability"}

    def all_truth(self):
        return {"universe_id": self.universe_id,
                "capabilities": copy.deepcopy(self._all()),
                "truth": "OBSERVATION", "source": "captain_mind.capability"}


class HZReadAdapter:
    """Hollywood Zero is NOT CONNECTED. This adapter can only say so."""

    def __init__(self, hz_contract, universe_id):
        self.universe_id = validate_universe_id(universe_id)
        self._status = hz_contract.status
        self._frozen = hz_contract.frozen_reference

    def status(self):
        return {"universe_id": self.universe_id, "status": str(self._status()),
                "truth": "OBSERVATION", "source": "captain_mind.hz_boundary"}

    def frozen_reference(self):
        return {"universe_id": self.universe_id,
                "frozen_reference": copy.deepcopy(self._frozen()),
                "truth": "OBSERVATION", "source": "captain_mind.hz_boundary"}

    def read(self, what):
        """Any HZ data read: never fabricated, never raised."""
        return {"universe_id": self.universe_id, "requested": str(what),
                "status": str(self._status()), "value": None,
                "truth": "UNKNOWN",
                "reason": "Hollywood Zero is not connected; no value exists"}

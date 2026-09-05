"""Authority model.

Explicitly distinguishes:
  Ebrahim instruction / preference / approval / rejection / revocation
  Captain recommendation
  system policy
  capability result

Hard rules:
  - Founder statement types may only be recorded by actor EBRAHIM.
  - A preference NEVER becomes an approval. Only an explicit
    EBRAHIM_APPROVAL sets approval; later rejection/revocation clears it.
  - Captain may recommend; Captain may never approve (self-approval blocked).
  - Ebrahim remains ultimate authority.
"""
import enum
import time
import uuid


class Actor(str, enum.Enum):
    EBRAHIM = "EBRAHIM"
    CAPTAIN = "CAPTAIN"
    SYSTEM = "SYSTEM"


class StatementType(str, enum.Enum):
    EBRAHIM_INSTRUCTION = "EBRAHIM_INSTRUCTION"
    EBRAHIM_PREFERENCE = "EBRAHIM_PREFERENCE"
    EBRAHIM_APPROVAL = "EBRAHIM_APPROVAL"
    EBRAHIM_REJECTION = "EBRAHIM_REJECTION"
    EBRAHIM_REVOCATION = "EBRAHIM_REVOCATION"
    CAPTAIN_RECOMMENDATION = "CAPTAIN_RECOMMENDATION"
    SYSTEM_POLICY = "SYSTEM_POLICY"
    CAPABILITY_RESULT = "CAPABILITY_RESULT"


FOUNDER_ONLY = {
    StatementType.EBRAHIM_INSTRUCTION,
    StatementType.EBRAHIM_PREFERENCE,
    StatementType.EBRAHIM_APPROVAL,
    StatementType.EBRAHIM_REJECTION,
    StatementType.EBRAHIM_REVOCATION,
}


class AuthorityViolation(Exception):
    pass


class AuthorityModel:
    FILE = "authority.json"

    def __init__(self, store, audit):
        self.store = store
        self.audit = audit
        self._log = store.read_json(self.FILE, [])

    def record(self, actor, stype, subject: str, detail: str = "") -> dict:
        actor = Actor(actor)
        stype = StatementType(stype)
        if stype in FOUNDER_ONLY and actor is not Actor.EBRAHIM:
            self.audit.append({
                "event": "AUTHORITY_VIOLATION_BLOCKED",
                "actor": actor.value,
                "attempted_type": stype.value,
                "subject": subject,
            })
            raise AuthorityViolation(
                f"{actor.value} may not issue {stype.value}; founder authority is Ebrahim's alone"
            )
        entry = {
            "id": uuid.uuid4().hex,
            "recorded_at": time.time(),
            "actor": actor.value,
            "type": stype.value,
            "subject": subject,
            "detail": detail,
        }
        self._log.append(entry)
        self.store.write_json(self.FILE, self._log)
        self.audit.append({"event": "AUTHORITY_STATEMENT", **entry})
        return entry

    def statements(self, subject: str = None):
        if subject is None:
            return list(self._log)
        return [e for e in self._log if e["subject"] == subject]

    def approval_state(self, subject: str) -> str:
        """NONE / APPROVED / REJECTED / REVOKED — driven ONLY by explicit
        founder approval statements. Preferences and recommendations have
        zero effect here, by construction."""
        state = "NONE"
        for e in self._log:
            if e["subject"] != subject:
                continue
            t = e["type"]
            if t == StatementType.EBRAHIM_APPROVAL.value:
                state = "APPROVED"
            elif t == StatementType.EBRAHIM_REJECTION.value:
                state = "REJECTED"
            elif t == StatementType.EBRAHIM_REVOCATION.value:
                state = "REVOKED"
        return state

    def is_approved(self, subject: str) -> bool:
        return self.approval_state(subject) == "APPROVED"

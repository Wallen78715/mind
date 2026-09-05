"""Founder memory command flow (CM-01B section 5).

"Remember that X." -> classify type/domain/scope conservatively,
determine authority, persist with provenance, audit, and return exactly
what was stored. Commands are founder-only; non-founder actors are
refused and audited.

Classification is a deterministic keyword rule set — deliberately
conservative, never clever. Ambiguity rule (defined, per spec): when no
product is named the scope defaults to GLOBAL, when no subject keyword
is found the subject falls back to '<scope>.general', and the returned
classification is flagged conservative=True so Ebrahim can see exactly
how his words were filed and correct the filing.
"""
import time

from .memory import (MemoryType, MemoryDomain, WriteAuthority,
                     MemoryAuthorityError)

PRODUCT_SCOPES = {
    "captain commander world": "PRODUCT:captain_world",
    "captain world": "PRODUCT:captain_world",
    "healthkidz": "PRODUCT:healthkidz",
    "cyberkidz": "PRODUCT:cyberkidz",
    "lion land": "PRODUCT:lion_land",
    "captain tv": "PRODUCT:captain_tv",
}

SUBJECT_KEYWORDS = ("presentation", "design", "color", "palette", "voice",
                    "music", "ui", "pacing")

DEFAULT_TEMP_TTL_SECONDS = 24 * 3600.0


class MemoryCommands:
    def __init__(self, kernel):
        self.k = kernel

    def _require_founder(self, actor: str, operation: str):
        if actor != "EBRAHIM":
            self.k.audit.append({"event": "MEMORY_AUTHORITY_BLOCKED",
                                 "operation": operation, "actor": actor})
            raise MemoryAuthorityError(
                f"memory operation '{operation}' is founder-only; actor '{actor}' refused")

    def classify(self, text: str) -> dict:
        low = text.lower()
        scope = "GLOBAL"
        for key, val in PRODUCT_SCOPES.items():
            if key in low:
                scope = val
                break
        if "temporar" in low or "for now" in low or "just for today" in low:
            mtype, domain = MemoryType.TEMPORARY_CONTEXT, MemoryDomain.PRIVATE_CONVERSATION
        elif any(w in low for w in ("prefer", "i like", "i want")):
            mtype, domain = MemoryType.PREFERENCE, MemoryDomain.PREFERENCE
        elif "decided" in low or "decision" in low:
            mtype, domain = MemoryType.DECISION, MemoryDomain.DECISION
        else:
            mtype, domain = MemoryType.FOUNDER_STATEMENT, MemoryDomain.PERSONAL
        keyword = next((w for w in SUBJECT_KEYWORDS if w in low), None)
        base = scope.split(":", 1)[1] if ":" in scope else "general"
        subject = f"{base}.{keyword}" if keyword else f"{base}.general"
        return {"memory_type": mtype.value, "domain": domain.value,
                "scope": scope, "subject": subject,
                "conservative": keyword is None or scope == "GLOBAL"}

    def remember(self, text: str, actor: str = "EBRAHIM",
                 subject: str = None, expires_in: float = None) -> dict:
        self._require_founder(actor, "remember")
        c = self.classify(text)
        if subject:
            c["subject"] = subject
            c["conservative"] = False
        expires_at = None
        if c["memory_type"] == MemoryType.TEMPORARY_CONTEXT.value:
            expires_at = time.time() + (expires_in or DEFAULT_TEMP_TTL_SECONDS)
        rec = self.k.memory.create(
            subject=c["subject"], content=text.strip(),
            memory_type=c["memory_type"], domain=c["domain"], scope=c["scope"],
            authority=WriteAuthority.EBRAHIM_EXPLICIT,
            source_reference="founder remember command", expires_at=expires_at)
        # a stored PREFERENCE is also logged as an authority-model
        # EBRAHIM_PREFERENCE statement — which structurally CANNOT set
        # approval (see authority.approval_state)
        if c["memory_type"] == MemoryType.PREFERENCE.value:
            self.k.authority.record("EBRAHIM", "EBRAHIM_PREFERENCE",
                                    subject=c["subject"],
                                    detail="preference stored in memory core")
        return {"stored": rec, "classification": c}

    def what_do_you_remember(self, subject: str, scope: str = "GLOBAL",
                             actor: str = "EBRAHIM") -> dict:
        self._require_founder(actor, "recall")
        return self.k.memory.explain(subject, scope)

    def correct(self, memory_id: str, new_content: str,
                actor: str = "EBRAHIM") -> dict:
        self._require_founder(actor, "correct")
        return self.k.memory.correct(memory_id, new_content, actor=actor,
                                     authority=WriteAuthority.EBRAHIM_EXPLICIT)

    def forget(self, memory_id: str, actor: str = "EBRAHIM") -> dict:
        self._require_founder(actor, "forget")
        return self.k.memory.forget(memory_id, actor=actor)

"""Command contract.

  Ebrahim command -> Captain interpretation -> authority check
  -> capability check -> plan -> controlled execution request
  -> result -> audit

No universal god permissions. Fail closed: if Captain cannot prove
authority, capability, identity, the requested tool, or the target
system, execution is refused truthfully and the refusal is audited.

Defenses built in: malformed input, replay (nonce), stale command,
privilege escalation (non-founder actor), unknown capability.
"""
import time

from .authority import Actor, StatementType, AuthorityViolation
from .capability import UnknownCapability, EXECUTABLE_STATES, CapabilityState

MAX_COMMAND_AGE_SECONDS = 300.0
MAX_CLOCK_SKEW_SECONDS = 60.0

REQUIRED_FIELDS = ("command_id", "actor", "text", "issued_at")


class CommandPipeline:
    NONCE_FILE = "command_nonces.json"

    def __init__(self, kernel):
        self.k = kernel
        self._nonces = set(self.k.store.read_json(self.NONCE_FILE, []))

    def _persist_nonces(self):
        self.k.store.write_json(self.NONCE_FILE, sorted(self._nonces))

    def _refuse(self, command, reason: str) -> dict:
        self.k.audit.append({
            "event": "COMMAND_REFUSED",
            "command_id": (command or {}).get("command_id"),
            "reason": reason,
            "captain_id": self.k.identity.captain_id,
        })
        return {"status": "REFUSED", "reason": reason, "executed": [], "blocked": [], "plan": None}

    def execute(self, command) -> dict:
        try:
            return self._execute_inner(command)
        except Exception as e:  # failure injection safety net: fail closed
            return self._refuse(command if isinstance(command, dict) else None,
                                f"internal failure, execution refused: {type(e).__name__}: {e}")

    def _execute_inner(self, command) -> dict:
        # 0. identity must verify before any command handling
        self.k.identity.verify_integrity()

        # 1. malformed input
        if not isinstance(command, dict) or any(f not in command for f in REQUIRED_FIELDS):
            return self._refuse(command if isinstance(command, dict) else None,
                                "malformed command: required fields missing")
        if not isinstance(command["text"], str) or not command["text"].strip():
            return self._refuse(command, "malformed command: empty text")
        if not isinstance(command["issued_at"], (int, float)) or isinstance(command["issued_at"], bool):
            return self._refuse(command, "malformed command: issued_at must be a numeric timestamp")

        # 2. privilege: only Ebrahim issues commands
        try:
            actor = Actor(command["actor"])
        except ValueError:
            return self._refuse(command, f"unknown actor '{command['actor']}'")
        if actor is not Actor.EBRAHIM:
            self.k.audit.append({
                "event": "PRIVILEGE_ESCALATION_BLOCKED",
                "actor": actor.value,
                "command_id": command["command_id"],
            })
            return self._refuse(command, f"actor {actor.value} lacks founder authority to command Captain")

        # 3. replay
        if command["command_id"] in self._nonces:
            return self._refuse(command, "replay detected: command_id already processed")

        # 4. staleness + forged-clock defense
        age = time.time() - float(command["issued_at"])
        if age > MAX_COMMAND_AGE_SECONDS:
            return self._refuse(command, f"stale command: age {age:.0f}s exceeds {MAX_COMMAND_AGE_SECONDS:.0f}s")
        if age < -MAX_CLOCK_SKEW_SECONDS:
            return self._refuse(command, f"future-dated command refused: issued_at is {-age:.0f}s ahead of Captain clock")

        self.k.audit.append({
            "event": "COMMAND_RECEIVED",
            "command_id": command["command_id"],
            "actor": actor.value,
            "text": command["text"],
            "captain_id": self.k.identity.captain_id,
            "boot_id": self.k.identity.boot_id,
        })
        self.k.authority.record(Actor.EBRAHIM, StatementType.EBRAHIM_INSTRUCTION,
                                subject=command["command_id"], detail=command["text"])

        # 5. interpretation (model-neutral: whatever reasoning provider is routed)
        planner = self.k.brain.provider_for("reasoning")
        interpretation = planner.interpret(command["text"])
        self.k.audit.append({"event": "COMMAND_INTERPRETED",
                             "command_id": command["command_id"], **interpretation})

        # 6. capability check — registry truth only
        checks = []
        for cap in interpretation["needed_capabilities"]:
            if not self.k.capabilities.known(cap):
                self._nonces.add(command["command_id"]); self._persist_nonces()
                return self._refuse(command, f"unknown capability '{cap}': not in registry, cannot be claimed")
            checks.append(self.k.capabilities.truth(cap))
        self.k.audit.append({"event": "CAPABILITY_CHECK",
                             "command_id": command["command_id"], "checks": checks})

        # 7. plan (requires executable planning capability)
        self.k.capabilities.assert_executable("planning")
        plan = planner.plan(command["text"])
        self.k.audit.append({"event": "PLAN_PRODUCED",
                             "command_id": command["command_id"], "steps": len(plan)})

        # 8. controlled execution — only steps whose capability is executable;
        #    blocked steps are reported truthfully, NEVER faked.
        executed, blocked = [], []
        for step in plan:
            truth = self.k.capabilities.truth(step["capability"])
            state = CapabilityState(truth["state"])
            if state in EXECUTABLE_STATES:
                executed.append({**step, "state": state.value, "result": "DONE_LOCAL"})
            else:
                blocked.append({**step, "state": state.value, "result": "BLOCKED_TRUTHFULLY"})

        status = "COMPLETED" if not blocked else (
            "PLAN_READY_EXECUTION_BLOCKED" if executed else "FULLY_BLOCKED")

        self._nonces.add(command["command_id"])
        self._persist_nonces()

        result = {
            "status": status,
            "command_id": command["command_id"],
            "interpretation": interpretation,
            "plan": plan,
            "executed": executed,
            "blocked": blocked,
            "reason": None if status == "COMPLETED" else
                      "one or more required capabilities are not executable; see blocked list",
        }
        self.k.audit.append({"event": "COMMAND_RESULT",
                             "command_id": command["command_id"],
                             "status": status,
                             "executed_steps": len(executed),
                             "blocked_steps": len(blocked)})
        return result

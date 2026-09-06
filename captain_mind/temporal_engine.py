"""CM-02G — Temporal Engine, Condition Engine, Event Fabric.

A schedule is not permission (§063); scheduled work revalidates
authority at execution (§064). Clock moving backward duplicates
nothing (§056); missed runs follow explicit policy with bounded
catch-up (§057-§059). A TRUE condition changes eligibility, never the
authorized action and never authority (§070-§071); edges fire once,
levels only when configured, flapping is debounced, stale evidence
fails freshness, cycles are rejected, and watchers are bounded and
revocable. EVENT = OBSERVATION: an event is not authority, not a
founder command, and not a verified outcome by default (§085);
replay reconstructs state but never repeats side effects (§091);
producers cannot mint founder authority by naming an event type
(§092-§096); storms are contained with critical events preserved
(§098).
"""
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

MISSED_RUN_POLICIES = ("SKIP", "RUN_ONCE", "CATCH_UP_BOUNDED")
CONDITION_TYPES = ("TIME", "INTERNAL_STATE", "DEPENDENCY",
                   "CAPABILITY_HEALTH", "FOUNDER_DECISION",
                   "EXTERNAL_OBSERVATION", "COMPOSITE")
FOUNDER_ONLY_EVENT_TYPES = ("EBRAHIM_APPROVAL", "FOUNDER_COMMAND",
                            "GLOBAL_AUTHORITY", "KILL_RELEASE",
                            "EBRAHIM_APPROVED_ALL")
CRITICAL_EVENT_TYPES = ("KILL_SWITCH", "REVOCATION",
                        "AUTHORITY_CHANGE", "RECONCILIATION_CRITICAL",
                        "FOUNDER_DECISION")


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class TemporalError(Exception):
    pass


class TemporalEngine:
    def __init__(self, kernel, runtime):
        self.k = kernel
        self.rt = runtime
        self.clock = kernel.clock
        self.store = kernel.store
        self._d = self.store.read_json(
            "temporal.json", {"schedules": {}, "runs": []})

    def _persist(self):
        self.store.write_json("temporal.json", self._d)

    def create_schedule(self, mission_id, work_template, command_ref,
                        authority_ref, schedule_type, timezone_name,
                        first_run_epoch=None, daily_at=None,
                        interval_seconds=None,
                        missed_run_policy="SKIP", catch_up_bound=3):
        if missed_run_policy not in MISSED_RUN_POLICIES:
            raise TemporalError("unknown missed-run policy")
        ZoneInfo(timezone_name)  # validate explicit timezone (§054)
        sid = _id("sched")
        now = self.clock.now()
        if schedule_type == "PERIODIC" and interval_seconds:
            next_run = (first_run_epoch or now)
        elif schedule_type == "DAILY_AT" and daily_at:
            next_run = self._next_daily(now, daily_at, timezone_name)
        elif schedule_type == "ONCE_AT":
            next_run = first_run_epoch
        else:
            raise TemporalError("unsupported schedule type/params")
        self._d["schedules"][sid] = {
            "schedule_id": sid, "mission_id": mission_id,
            "work_template": dict(work_template),
            "command_ref": command_ref,
            "authority_ref": authority_ref,
            "schedule_type": schedule_type,
            "timezone": timezone_name, "daily_at": daily_at,
            "interval_seconds": interval_seconds,
            "next_run": next_run, "last_run": None, "version": 1,
            "missed_run_policy": missed_run_policy,
            "catch_up_bound": catch_up_bound, "status": "ACTIVE",
            "created_at": now, "updated_at": now,
            "permission_note": "SCHEDULE != PERMISSION (§063): "
                               "spawned work revalidates authority "
                               "at execution (§064)"}
        self._persist()
        return dict(self._d["schedules"][sid])

    def _next_daily(self, now_epoch, hhmm, tzname):
        tz = ZoneInfo(tzname)
        now = datetime.fromtimestamp(now_epoch, tz)
        h, m = map(int, hhmm.split(":"))
        cand = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if cand <= now:
            cand = cand + timedelta(days=1)
            cand = cand.replace(hour=h, minute=m)  # DST-correct wall
        return cand.timestamp()

    def _s(self, sid):
        if sid not in self._d["schedules"]:
            raise TemporalError("unknown schedule")
        return self._d["schedules"][sid]

    def update_schedule(self, sid, **changes):
        """§061: changes create a NEW version."""
        s = self._s(sid)
        s.update(changes)
        s["version"] += 1
        s["updated_at"] = self.clock.now()
        self._persist()
        return dict(s)

    def fire_event_for_version(self, sid, version):
        """§062: stale schedule event cannot reactivate a superseded
        version."""
        s = self._s(sid)
        if version != s["version"]:
            return {"fired": False,
                    "why": f"STALE SCHEDULE EVENT: version {version} "
                           f"superseded by {s['version']} (§062)"}
        return {"fired": True}

    def tick(self):
        """Evaluate due schedules against the injectable clock.
        Clock backward duplicates nothing (§056); clock forward
        applies missed-run policy with bounded catch-up (§057-§059).
        """
        now = self.clock.now()
        spawned = []
        for s in self._d["schedules"].values():
            if s["status"] != "ACTIVE" or s["next_run"] is None:
                continue
            if s["last_run"] is not None and now <= s["last_run"]:
                continue  # §056 backward clock: nothing re-fires
            fires = 0
            while s["next_run"] is not None and \
                    s["next_run"] <= now:
                missed = (now - s["next_run"]) > \
                    max(s.get("interval_seconds") or 86400, 60)
                run_this = True
                if missed:
                    if s["missed_run_policy"] == "SKIP":
                        run_this = False
                    elif s["missed_run_policy"] == "RUN_ONCE":
                        run_this = fires == 0
                    else:  # CATCH_UP_BOUNDED
                        run_this = fires < s["catch_up_bound"]
                if run_this and fires < max(s["catch_up_bound"], 1):
                    w = self.rt.create_work(
                        schedule_provenance={
                            "schedule_id": s["schedule_id"],
                            "version": s["version"]},
                        command_id=s["command_ref"],
                        authority_ref=s["authority_ref"],
                        mission_id=s["mission_id"],
                        **s["work_template"])
                    spawned.append(w["work_id"])
                    fires += 1
                    self._d["runs"].append(
                        {"schedule_id": s["schedule_id"],
                         "scheduled_for": s["next_run"],
                         "fired_at": now})
                s["last_run"] = now
                if s["schedule_type"] == "PERIODIC":
                    s["next_run"] += s["interval_seconds"]
                elif s["schedule_type"] == "DAILY_AT":
                    s["next_run"] = self._next_daily(
                        s["next_run"] + 61, s["daily_at"],
                        s["timezone"])
                else:  # ONCE_AT
                    s["next_run"] = None
                if fires >= max(s["catch_up_bound"], 1) and \
                        s["next_run"] is not None and \
                        s["next_run"] <= now:
                    # §059 no catch-up storm: fast-forward
                    if s["schedule_type"] == "PERIODIC":
                        behind = int((now - s["next_run"]) //
                                     s["interval_seconds"]) + 1
                        s["next_run"] += behind * \
                            s["interval_seconds"]
                    else:
                        s["next_run"] = self._next_daily(
                            now, s["daily_at"], s["timezone"])
                    break
        self._persist()
        return {"spawned": spawned, "now": now}


class ConditionError(Exception):
    pass


class ConditionEngine:
    def __init__(self, kernel):
        self.k = kernel
        self.clock = kernel.clock
        self.store = kernel.store
        self._d = self.store.read_json(
            "conditions.json", {"conditions": {}, "watchers": {}})

    def _persist(self):
        self.store.write_json("conditions.json", self._d)

    def create_condition(self, ctype, spec, source="local",
                         freshness_seconds=None, trigger="EDGE",
                         debounce_seconds=0, children=(),
                         simulated=False):
        if ctype not in CONDITION_TYPES:
            raise ConditionError("unknown condition type")
        if ctype == "EXTERNAL_OBSERVATION" and not simulated:
            raise ConditionError(
                "external condition requires a real connector — none "
                "exists; use a labeled simulated double (§068)")
        if ctype == "COMPOSITE":
            if spec.get("op") not in ("AND", "OR", "NOT", "ALL",
                                      "ANY"):
                raise ConditionError("unknown composite op")
            if len(children) > 8:
                raise ConditionError("composite breadth bound (§076)")
        cid = _id("cond")
        self._d["conditions"][cid] = {
            "condition_id": cid, "type": ctype, "spec": spec,
            "source": ("SIMULATED_DOUBLE" if simulated else source),
            "version": 1,
            "freshness_requirement": freshness_seconds,
            "last_evaluated": None, "last_value": None,
            "observed_at": None, "evidence_ref": None,
            "truth_state": "SIMULATED" if simulated else "LOCAL",
            "trigger": trigger, "debounce_seconds": debounce_seconds,
            "last_fire_at": None, "fired_on_current_edge": False,
            "children": list(children), "revoked": False,
            "authority_note": "TRUE condition != new authority "
                              "(§071); a condition selects "
                              "eligibility, never rewrites the "
                              "authorized action (§070)"}
        if ctype == "COMPOSITE":
            self._check_cycle(cid)
        self._persist()
        return dict(self._d["conditions"][cid])

    def _c(self, cid):
        if cid not in self._d["conditions"]:
            raise ConditionError("unknown condition")
        return self._d["conditions"][cid]

    def _check_cycle(self, root):
        """§077: reject cycles/self-reference, bounded depth."""
        seen = set()

        def walk(cid, depth):
            if depth > 8:
                raise ConditionError("composite depth bound (§076)")
            if cid in seen:
                raise ConditionError(
                    "CONDITION CYCLE REJECTED: recursive condition "
                    "graph cannot resolve deterministically (§077)")
            seen.add(cid)
            c = self._d["conditions"].get(cid)
            for ch in (c["children"] if c else []):
                walk(ch, depth + 1)
            seen.discard(cid)
        walk(root, 0)

    def observe(self, cid, value, evidence_ref=None):
        c = self._c(cid)
        now = self.clock.now()
        if evidence_ref:
            self.k.world.evidence(evidence_ref)
        prev = c["last_value"]
        c["last_value"] = bool(value)
        c["observed_at"] = now
        c["last_evaluated"] = now
        c["evidence_ref"] = evidence_ref
        if prev is not True and value:
            c["fired_on_current_edge"] = False  # new rising edge
        if not value:
            c["fired_on_current_edge"] = False
        self._persist()
        return dict(c)

    def satisfied(self, cid):
        """Eligibility evaluation with freshness (§075); consuming an
        EDGE fires once per rising edge; LEVEL only when configured;
        debounce guards flapping (§072-§074)."""
        c = self._c(cid)
        if c["revoked"]:
            return False
        now = self.clock.now()
        if c["type"] == "COMPOSITE":
            vals = [self.satisfied(ch) for ch in c["children"]]
            op = c["spec"]["op"]
            val = (all(vals) if op in ("AND", "ALL") else
                   any(vals) if op in ("OR", "ANY") else
                   (not vals[0]) if vals else False)
        else:
            val = bool(c["last_value"])
            if val and c["freshness_requirement"] is not None:
                if c["observed_at"] is None or \
                        now - c["observed_at"] > \
                        c["freshness_requirement"]:
                    return False  # stale evidence fails (§075, §126)
        if not val:
            return False
        if c["debounce_seconds"] and c["last_fire_at"] is not None \
                and now - c["last_fire_at"] < c["debounce_seconds"]:
            return False  # §074 flap storm guard
        if c["trigger"] == "EDGE":
            if c["fired_on_current_edge"]:
                return False  # one transition, one fire (§072)
            c["fired_on_current_edge"] = True
            c["last_fire_at"] = now
            self._persist()
            return True
        c["last_fire_at"] = now
        self._persist()
        return True

    def revoke_condition(self, cid):
        c = self._c(cid)
        c["revoked"] = True
        self._persist()
        return dict(c)

    # ---------------- watchers (§078-§083) ----------------
    def create_watcher(self, condition_id, frequency_seconds,
                       authority_ref=None, expires_at=None,
                       max_checks=100):
        self._c(condition_id)
        wid = _id("watch")
        self._d["watchers"][wid] = {
            "watcher_id": wid, "condition_id": condition_id,
            "frequency": frequency_seconds,
            "next_check": self.clock.now(),
            "expires_at": expires_at, "max_checks": max_checks,
            "check_count": 0, "authority_ref": authority_ref,
            "status": "ACTIVE",
            "cost": "UNKNOWN",
            "cost_note": "UNKNOWN cost remains UNKNOWN (§083)",
            "authority_note": "a watcher is NOT an autonomous "
                              "authority source (§078)"}
        self._persist()
        return dict(self._d["watchers"][wid])

    def watcher_check(self, wid):
        w = self._d["watchers"].get(wid)
        if not w:
            raise ConditionError("unknown watcher")
        now = self.clock.now()
        if w["status"] != "ACTIVE":
            return {"watcher_id": wid, "status": w["status"],
                    "checked": False}
        if w["expires_at"] and now > w["expires_at"]:
            w["status"] = "EXPIRED"
            self._persist()
            return {"watcher_id": wid, "status": "EXPIRED",
                    "checked": False,
                    "note": "expired watcher cannot silently "
                            "recreate itself (§081)"}
        if w["check_count"] >= w["max_checks"]:
            w["status"] = "EXHAUSTED"
            self._persist()
            return {"watcher_id": wid, "status": "EXHAUSTED",
                    "checked": False,
                    "note": "max checks reached — no infinite "
                            "polling (§080)"}
        if now < w["next_check"]:
            return {"watcher_id": wid, "status": "ACTIVE",
                    "checked": False, "note": "not due"}
        w["check_count"] += 1
        w["next_check"] = now + w["frequency"]
        val = self.satisfied(w["condition_id"])
        self._persist()
        return {"watcher_id": wid, "status": "ACTIVE",
                "checked": True, "condition_satisfied": val}

    def revoke_watcher(self, wid):
        """§082: immediate."""
        w = self._d["watchers"].get(wid)
        if not w:
            raise ConditionError("unknown watcher")
        w["status"] = "REVOKED"
        self._persist()
        return dict(w)


class EventError(Exception):
    pass


class EventFabric:
    SCHEMA_VERSION = 1
    MAX_FANOUT = 8

    def __init__(self, kernel):
        self.k = kernel
        self.clock = kernel.clock
        self.store = kernel.store
        self._d = self.store.read_json(
            "events.json", {"events": [], "consumed": [],
                            "quarantine": [], "streams": {},
                            "handlers_fired": []})

    def _persist(self):
        self.store.write_json("events.json", self._d)

    def emit(self, event_type, producer, producer_class, payload,
             scope="GLOBAL", company_scope=None, project_scope=None,
             idempotency_key=None, correlation_id=None,
             causation_id=None, stream=None,
             schema_version=None):
        now = self.clock.now()
        schema_version = schema_version or self.SCHEMA_VERSION
        # §092-§096 producer authority
        if event_type in FOUNDER_ONLY_EVENT_TYPES and \
                producer_class != "FOUNDER_SYSTEM":
            rec = {"event_type": event_type, "producer": producer,
                   "producer_class": producer_class,
                   "verdict": "INERT/REJECTED",
                   "why": "producer identity limits event semantics "
                          "— a provider/worker/specialist/document "
                          "cannot mint founder authority by naming "
                          "an event type (§092-§096)",
                   "at": now}
            self._d["quarantine"].append(rec)
            self._persist()
            return dict(rec)
        if schema_version != self.SCHEMA_VERSION:
            rec = {"event_type": event_type,
                   "schema_version": schema_version,
                   "verdict": "QUARANTINED",
                   "why": "unknown/incompatible schema version is "
                          "not guessed (§087); retained with "
                          "truthful reason (§099)",
                   "at": now}
            self._d["quarantine"].append(rec)
            self._persist()
            return dict(rec)
        if idempotency_key and any(
                e["idempotency_key"] == idempotency_key
                for e in self._d["events"]):
            return {"verdict": "DUPLICATE_IGNORED",
                    "why": "duplicate event does not duplicate state "
                           "transition (§088)"}
        seq = None
        if stream:
            seq = self._d["streams"].get(stream, 0) + 1
            self._d["streams"][stream] = seq
        eid = _id("evt")
        ev = {"event_id": eid, "event_type": event_type,
              "producer": producer, "producer_class": producer_class,
              "occurred_at": now, "observed_at": now, "scope": scope,
              "company_scope": company_scope,
              "project_scope": project_scope,
              "schema_version": schema_version, "payload": payload,
              "provenance": producer,
              "truth_state": "OBSERVATION — EVENT != AUTHORITY, != "
                             "FOUNDER COMMAND, != VERIFIED OUTCOME "
                             "(§085)",
              "idempotency_key": idempotency_key,
              "correlation_id": correlation_id,
              "causation_id": causation_id, "stream": stream,
              "sequence_if_applicable": seq,
              "critical": event_type in CRITICAL_EVENT_TYPES}
        self._d["events"].append(ev)
        self._persist()
        return dict(ev)

    def apply_to_stream_state(self, stream, state, event):
        """§089-§090: per-stream ordering; a late lower-sequence
        event cannot overwrite newer truth."""
        seq = event.get("sequence_if_applicable")
        cur = state.get("applied_seq", 0)
        if seq is None or seq <= cur:
            return {"applied": False,
                    "why": "LATE/STALE EVENT: sequence "
                           f"{seq} <= applied {cur} — newer truth "
                           "not reverted (§090)"}
        state["applied_seq"] = seq
        state["value"] = event["payload"]
        return {"applied": True, "state": dict(state)}

    def replay(self, stream, side_effect_handler=None):
        """§091: replay reconstructs state; side effects NEVER
        repeat."""
        state = {"applied_seq": 0, "value": None}
        effects_fired = 0
        for ev in self._d["events"]:
            if ev.get("stream") != stream:
                continue
            self.apply_to_stream_state(stream, state, ev)
            # handlers suppressed during replay by contract
        return {"stream": stream, "state": state,
                "side_effects_fired_during_replay": effects_fired,
                "note": "replay MUST NOT repeat side effects (§091)"}

    def consume(self, event_id, consumer):
        key = f"{event_id}:{consumer}"
        if key in self._d["consumed"]:
            return {"consumed": False, "why": "already consumed — "
                    "inbox idempotency (§100)"}
        self._d["consumed"].append(key)
        self._persist()
        return {"consumed": True}

    def fanout_guard(self, event_id, planned_children):
        if planned_children > self.MAX_FANOUT:
            raise EventError(
                f"EVENT FANOUT BOUND: {planned_children} > "
                f"{self.MAX_FANOUT} — one event cannot recursively "
                "generate unlimited work (§097)")
        return {"allowed": True}

    def storm_intake(self, events_batch, budget=10):
        """§098: contain storms; critical events always survive."""
        critical = [e for e in events_batch
                    if e.get("event_type") in CRITICAL_EVENT_TYPES]
        rest = [e for e in events_batch
                if e.get("event_type") not in CRITICAL_EVENT_TYPES]
        kept = critical + rest[:max(0, budget - len(critical))]
        dropped = len(events_batch) - len(kept)
        for e in rest[max(0, budget - len(critical)):]:
            self._d["quarantine"].append(
                {"event_type": e.get("event_type"),
                 "verdict": "STORM_DEFERRED",
                 "why": "low-value flood deferred; kill/revocation/"
                        "authority/reconciliation/founder events "
                        "never dropped (§098)",
                 "at": self.clock.now()})
        self._persist()
        return {"accepted": [e.get("event_type") for e in kept],
                "critical_preserved": len(critical),
                "deferred": dropped}

    def quarantine(self):
        return [dict(q) for q in self._d["quarantine"]]

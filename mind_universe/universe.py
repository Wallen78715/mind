"""U1 — UNIVERSE FOUNDATION (Founder §008, §011-§015).

COMMANDER UNIVERSE knows the world. This module owns, per universe_id:

  Entity        stable identity (opaque id) ≠ display name; aliases, titles,
                translations and renames never change identity
  Relationship  typed edge with provenance; no generic blob
  Event         something that happened at EVENT_TIME, recorded at RECORDED_AT
  TemporalFact  a claim with VALID_FROM / VALID_TO / EVENT_TIME / KNOWN_FROM /
                BELIEVED_FROM / SUPERSEDED_AT / RECORDED_AT
  WorldState    what holds at time t on a branch (derived, never authority)
  CanonVersion  every canon change: previous, new, authority, reason,
                timestamp, affected dependencies; CAS on version — no silent
                overwrite, no lost update under contention
  Branch        MAIN_CANON / ALTERNATE / COUNTERFACTUAL / EXPERIMENTAL;
                branches never merge silently and never write MAIN_CANON

Every fact carries an epistemic class (mind_universe.epistemic). Class
changes happen only through TransitionEngine. HISTORICAL STATE ≠ CURRENT
AUTHORITY: a fact that was true is not automatically true now.
"""
import contextlib
import fcntl
import functools
import json
import os
import re
import threading
import time
import uuid

from .epistemic import EpistemicItem, Truth, TransitionEngine, make_provenance, \
    AuthorityRequired, EpistemicError
from .ownership import GovernedStore, OwnershipViolation, validate_universe_id

ENTITY_KINDS = ("CHARACTER", "CREATURE", "LOCATION", "OBJECT", "ORGANIZATION", "EVENT",
                "RULE", "CONCEPT", "TECHNOLOGY", "LANGUAGE", "CULTURE", "SPECIES",
                "VEHICLE", "BUILDING", "ARTIFACT", "INSTITUTION")
RELATION_KINDS = ("LOCATED_IN", "OWNS", "MEMBER_OF", "PARENT_OF", "ALLIED_WITH", "ENEMY_OF",
                  "KNOWS_OF", "CONTAINS", "ADJACENT_TO", "CONNECTED_TO", "VISIBLE_FROM",
                  "REACHABLE_FROM", "CREATED", "DESTROYED", "RULED_BY", "PART_OF")
BRANCH_KINDS = ("MAIN_CANON", "ALTERNATE", "COUNTERFACTUAL", "EXPERIMENTAL")
MAIN = "main"
TIME_FIELDS = ("valid_from", "valid_to", "event_time", "known_from", "believed_from",
               "superseded_at", "recorded_at")
_ID_RE = re.compile(r"^(ent|rel|evt|fct|brn|cv)_[0-9a-f]{12}$")


class UniverseError(Exception):
    pass


class UnknownEntity(UniverseError):
    pass


class VersionConflict(UniverseError):
    pass


class BranchViolation(UniverseError):
    pass


class TemporalError(UniverseError):
    pass


def _id(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:12])


def _now():
    return time.time()


def _num(x, name):
    if x is None:
        return None
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise TemporalError("%s must be numeric story-time or None (UNKNOWN), got %r" % (name, x))
    return float(x)


def _serialised(fn):
    """MIND-DEV-001 (EXP-MIND-005): run a mutating method under the universe's
    read-modify-write lock so no concurrent writer's update is lost."""
    @functools.wraps(fn)
    def wrapper(self, *a, **kw):
        with self._rmw_lock():
            return fn(self, *a, **kw)
    return wrapper


class Universe:
    """One universe. All state lives in UNIVERSE/<universe_id>/ governed storage."""

    FILES = {"meta": "universe.json", "entities": "entities.json", "relations": "relations.json",
             "events": "events.json", "facts": "facts.json", "branches": "branches.json",
             "canon_versions": "canon_versions.json"}

    def __init__(self, runtime_root, universe_id, audit, authority_reader=None, project_id=None):
        self.universe_id = validate_universe_id(universe_id)
        self.audit = audit
        self.store = GovernedStore(runtime_root, "UNIVERSE", self.universe_id, audit)
        self.transitions = TransitionEngine(audit, authority_reader)
        self.authority_reader = authority_reader
        meta = self.store.read_json(self.FILES["meta"])
        if meta is None:
            meta = {"universe_id": self.universe_id, "project_id": project_id or self.universe_id,
                    "created_at": _now(), "canon_version": 0}
            self.store.write_json(self.FILES["meta"], meta)
            self.store.write_json(self.FILES["branches"], {
                MAIN: {"branch_id": MAIN, "kind": "MAIN_CANON", "parent": None, "created_at": _now(),
                       "merged": False, "status": "ACTIVE"}})
        self.meta = meta
        # MIND-DEV-001: the lock file exists from construction, so taking the lock
        # later never adds a file to the store (canon-fingerprint firewall).
        with open(os.path.join(self.store.base, ".rmw.lock"), "a", encoding="utf-8"):
            pass

    # -- persistence helpers ------------------------------------------------
    def _load(self, key):
        return self.store.read_json(self.FILES[key], {})

    def _save(self, key, data):
        self.store.write_json(self.FILES[key], data)

    @contextlib.contextmanager
    def _canon_lock(self):
        """Canon operations hold the canon file lock, then the read-modify-write
        lock (MIND-DEV-001; order is always CANON -> RMW)."""
        with self._canon_file_lock():
            with self._rmw_lock():
                yield

    @contextlib.contextmanager
    def _canon_file_lock(self):
        """Exclusive per-universe lock for every canon-affecting operation.
        Correct-sequentially-but-wrong-under-contention is wrong (§117)."""
        path = os.path.join(self.store.base, "CANON.lock")
        with open(path, "a+", encoding="utf-8") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(fh, fcntl.LOCK_UN)

    @contextlib.contextmanager
    def _rmw_lock(self):
        """MIND-DEV-001 (EXP-MIND-005): exclusive per-universe lock for every
        read-modify-write of a universe document, across processes and threads.
        Re-entrant per instance and thread (a canon operation may call a mutator)."""
        held = self.__dict__.setdefault("_rmw_held", threading.local())
        if getattr(held, "depth", 0):
            held.depth += 1
            try:
                yield
            finally:
                held.depth -= 1
            return
        path = os.path.join(self.store.base, ".rmw.lock")
        with open(path, "a+", encoding="utf-8") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            held.depth = 1
            try:
                yield
            finally:
                held.depth = 0
                fcntl.flock(fh, fcntl.LOCK_UN)

    def _check_version(self, expected_version, target_id):
        meta = self.store.read_json(self.FILES["meta"])
        if expected_version is not None and meta["canon_version"] != expected_version:
            self.audit.append({"event": "CANON_VERSION_CONFLICT", "universe_id": self.universe_id,
                               "expected": expected_version, "actual": meta["canon_version"],
                               "target": target_id})
            raise VersionConflict("canon_version is %s, caller expected %s — no silent overwrite"
                                  % (meta["canon_version"], expected_version))
        return meta

    def _canon_change(self, kind, target_id, previous, new, authority, reason, deps, expected_version):
        """Versioned canon transition. Caller holds _canon_lock and has checked the
        version BEFORE mutating anything; this re-checks and records."""
        meta = self._check_version(expected_version, target_id)
        rec = {"cv_id": _id("cv"), "kind": kind, "target_id": target_id, "previous": previous,
               "new": new, "authority": authority, "reason": reason, "at": _now(),
               "affected_dependencies": sorted(deps), "from_version": meta["canon_version"],
               "to_version": meta["canon_version"] + 1}
        cvs = self._load("canon_versions")
        cvs[rec["cv_id"]] = rec
        self._save("canon_versions", cvs)
        meta["canon_version"] += 1
        self._save("meta", meta)
        self.meta = meta
        self.audit.append({"event": "CANON_VERSION", "universe_id": self.universe_id, **rec})
        return rec

    def _require_founder(self, founder_statement_id, what):
        if not founder_statement_id:
            self.audit.append({"event": "CANON_MUTATION_REFUSED", "universe_id": self.universe_id,
                               "what": what, "reason": "founder statement required"})
            raise AuthorityRequired("%s requires a founder statement (UNAUTHORIZED CANON MUTATION refused)" % what)
        if self.authority_reader is not None:
            sts = self.authority_reader.statements()["statements"]
            if not any(s.get("id") == founder_statement_id and s.get("actor") == "EBRAHIM" for s in sts):
                self.audit.append({"event": "CANON_MUTATION_REFUSED", "universe_id": self.universe_id,
                                   "what": what, "reason": "statement not found or not EBRAHIM"})
                raise AuthorityRequired("founder statement %s not found / not EBRAHIM" % founder_statement_id)
        return founder_statement_id

    # -- entities -----------------------------------------------------------
    @_serialised
    def create_entity(self, kind, display_name, provenance, aliases=(), branch=MAIN, attributes=None):
        if kind not in ENTITY_KINDS:
            raise UniverseError("unknown entity kind %r" % (kind,))
        self._require_branch_writable(branch)
        ents = self._load("entities")
        eid = _id("ent")
        ents[eid] = {"entity_id": eid, "kind": kind, "display_name": display_name,
                     "aliases": sorted(set(aliases)), "names_history": [display_name],
                     "attributes": dict(attributes or {}), "provenance": provenance,
                     "branch": branch, "created_at": _now(), "retired": False}
        self._save("entities", ents)
        self.audit.append({"event": "ENTITY_CREATED", "universe_id": self.universe_id,
                           "entity_id": eid, "kind": kind, "branch": branch})
        return dict(ents[eid])

    def entity(self, entity_id):
        e = self._load("entities").get(entity_id)
        if e is None:
            raise UnknownEntity(entity_id)
        return dict(e)

    @_serialised
    def rename_entity(self, entity_id, new_display_name, reason):
        """Identity survives renaming: the id is untouched, the old name becomes an alias."""
        ents = self._load("entities")
        e = ents.get(entity_id)
        if e is None:
            raise UnknownEntity(entity_id)
        old = e["display_name"]
        e["aliases"] = sorted(set(e["aliases"]) | {old})
        e["display_name"] = new_display_name
        e["names_history"].append(new_display_name)
        self._save("entities", ents)
        self.audit.append({"event": "ENTITY_RENAMED", "entity_id": entity_id, "from": old,
                           "to": new_display_name, "reason": reason})
        return dict(e)

    @_serialised
    def add_alias(self, entity_id, alias, kind="ALIAS"):
        ents = self._load("entities")
        e = ents.get(entity_id)
        if e is None:
            raise UnknownEntity(entity_id)
        e["aliases"] = sorted(set(e["aliases"]) | {alias})
        e.setdefault("alias_kinds", {})[alias] = kind  # ALIAS / TITLE / TRANSLATION / NICKNAME
        self._save("entities", ents)
        return dict(e)

    def resolve_name(self, name):
        """Name -> candidate entity ids. Never picks silently: 0, 1 or many."""
        hits = [eid for eid, e in self._load("entities").items()
                if not e["retired"] and (e["display_name"] == name or name in e["aliases"]
                                         or name in e["names_history"])]
        return {"name": name, "candidates": sorted(hits),
                "resolution": "UNIQUE" if len(hits) == 1 else ("NONE" if not hits else "AMBIGUOUS")}

    # -- relationships ------------------------------------------------------
    @_serialised
    def relate(self, src, dst, kind, provenance, truth="OBSERVATION", branch=MAIN, valid_from=None,
               valid_to=None):
        if kind not in RELATION_KINDS:
            raise UniverseError("unknown relation kind %r (no generic blob)" % (kind,))
        self._require_branch_writable(branch)
        ents = self._load("entities")
        for x in (src, dst):
            if x not in ents:
                raise UnknownEntity(x)
        if Truth(truth).value in ("FACT", "CANON"):
            raise AuthorityRequired("relationships are created as OBSERVATION/INFERENCE/HYPOTHESIS and "
                                    "promoted through transitions")
        rels = self._load("relations")
        rid = _id("rel")
        rels[rid] = {"relation_id": rid, "src": src, "dst": dst, "kind": kind, "truth": Truth(truth).value,
                     "provenance": provenance, "branch": branch, "valid_from": _num(valid_from, "valid_from"),
                     "valid_to": _num(valid_to, "valid_to"), "recorded_at": _now()}
        self._save("relations", rels)
        return dict(rels[rid])

    def relations_of(self, entity_id, kind=None, branch=MAIN):
        return [dict(r) for r in self._load("relations").values()
                if (r["src"] == entity_id or r["dst"] == entity_id)
                and (kind is None or r["kind"] == kind) and r["branch"] == branch]

    # -- events -------------------------------------------------------------
    @_serialised
    def record_event(self, description, event_time, provenance, participants=(), branch=MAIN,
                     truth="OBSERVATION"):
        self._require_branch_writable(branch)
        et = _num(event_time, "event_time")
        ents = self._load("entities")
        for p in participants:
            if p not in ents:
                raise UnknownEntity(p)
        evs = self._load("events")
        vid = _id("evt")
        evs[vid] = {"event_id": vid, "description": description, "event_time": et,
                    "recorded_at": _now(), "participants": sorted(participants), "provenance": provenance,
                    "branch": branch, "truth": Truth(truth).value, "occurred": True}
        self._save("events", evs)
        return dict(evs[vid])

    # -- temporal facts -----------------------------------------------------
    @_serialised
    def assert_fact(self, subject, predicate, value, provenance, truth="OBSERVATION", branch=MAIN,
                    valid_from=None, valid_to=None, event_time=None, known_from=None, believed_from=None,
                    conf=None):
        """Create a temporal fact. Created classes are limited to non-authoritative
        ones; FACT/CANON are reached only through transitions."""
        self._require_branch_writable(branch)
        t = Truth(truth).value
        if t in ("FACT", "CANON"):
            raise AuthorityRequired("facts are asserted as OBSERVATION/INFERENCE/HYPOTHESIS/UNKNOWN and "
                                    "promoted through transitions (INFERENCE ≠ FACT)")
        if subject not in self._load("entities"):
            raise UnknownEntity(subject)
        vf, vt = _num(valid_from, "valid_from"), _num(valid_to, "valid_to")
        if vf is not None and vt is not None and vt < vf:
            raise TemporalError("valid_to before valid_from")
        kf = _num(known_from, "known_from")
        if kf is not None and vf is not None and kf < vf:
            raise TemporalError("known_from before valid_from: knowledge before the fact existed")
        fid = _id("fct")
        item = EpistemicItem(fid, {"subject": subject, "predicate": predicate, "value": value},
                             t, provenance, conf=conf)
        facts = self._load("facts")
        facts[fid] = {**item.to_dict(), "branch": branch, "valid_from": vf, "valid_to": vt,
                      "event_time": _num(event_time, "event_time"), "known_from": kf,
                      "believed_from": _num(believed_from, "believed_from"), "superseded_at": None,
                      "recorded_at": _now(), "superseded_by": None}
        self._save("facts", facts)
        return dict(facts[fid])

    def fact(self, fact_id):
        f = self._load("facts").get(fact_id)
        if f is None:
            raise UniverseError("unknown fact %s" % fact_id)
        return dict(f)

    def transition_fact(self, fact_id, to, reason, **kw):
        with self._canon_lock():
            return self._transition_fact_locked(fact_id, to, reason, **kw)

    def _transition_fact_locked(self, fact_id, to, reason, **kw):
        facts = self._load("facts")
        if fact_id not in facts:
            raise UniverseError("unknown fact %s" % fact_id)
        f = facts[fact_id]
        item = EpistemicItem.from_dict(f)
        to = Truth(to).value
        if to == "CANON":
            # canon is versioned canon: CAS + founder authority + dependency listing,
            # all checked BEFORE any mutation
            self._require_founder(kw.get("founder_statement_id"), "fact -> CANON")
            self._check_version(kw.get("expected_version"), fact_id)
        rec = self.transitions.transition(item, to, reason, **{k: v for k, v in kw.items()
                                                                if k in ("evidence_id", "founder_statement_id",
                                                                         "adjudication_id", "actor")})
        f.update(item.to_dict())
        self._save("facts", facts)
        if to == "CANON":
            deps = [r["relation_id"] for r in self._load("relations").values()
                    if r["src"] == f["claim"]["subject"] or r["dst"] == f["claim"]["subject"]]
            self._canon_change("FACT_CANONISED", fact_id, rec["from"], "CANON",
                               kw.get("founder_statement_id"), reason, deps, kw.get("expected_version"))
        return dict(f)

    def supersede_fact(self, fact_id, new_value, provenance, reason, at=None, truth="OBSERVATION",
                       founder_statement_id=None, expected_version=None):
        with self._canon_lock():
            return self._supersede_locked(fact_id, new_value, provenance, reason, at, truth,
                                          founder_statement_id, expected_version)

    def _supersede_locked(self, fact_id, new_value, provenance, reason, at, truth,
                          founder_statement_id, expected_version):
        """Supersession keeps the old fact as history (HISTORICAL STATE ≠ CURRENT
        AUTHORITY). Superseding a CANON fact is a canon change — authority and
        version are checked BEFORE any write (no partial supersession)."""
        facts = self._load("facts")
        old = facts.get(fact_id)
        if old is None:
            raise UniverseError("unknown fact %s" % fact_id)
        if old["superseded_at"] is not None:
            raise UniverseError("fact already superseded; supersede the current one")
        if old["truth"] == "CANON":
            self._require_founder(founder_statement_id, "supersede CANON fact")
            self._check_version(expected_version, fact_id)
        sup_at = _num(at, "at") if at is not None else _now()
        new = self.assert_fact(old["claim"]["subject"], old["claim"]["predicate"], new_value, provenance,
                               truth=truth, branch=old["branch"], valid_from=sup_at)
        facts = self._load("facts")
        facts[fact_id]["superseded_at"] = sup_at
        facts[fact_id]["superseded_by"] = new["item_id"]
        if facts[fact_id]["valid_to"] is None:
            facts[fact_id]["valid_to"] = sup_at
        self._save("facts", facts)
        if old["truth"] == "CANON":
            self._canon_change("CANON_SUPERSEDED", fact_id, old["claim"]["value"], new_value,
                               founder_statement_id, reason, [new["item_id"]], expected_version)
        self.audit.append({"event": "FACT_SUPERSEDED", "fact_id": fact_id, "by": new["item_id"], "reason": reason})
        return dict(facts[fact_id]), new

    # -- world state (derived) ------------------------------------------------
    def world_state(self, at, branch=MAIN, include_classes=("FACT", "CANON", "OBSERVATION")):
        """What holds at story-time `at` on a branch. DERIVED VIEW ≠ CANON: this
        is a view; it carries truth classes and never writes anything."""
        at = _num(at, "at")
        out = {"universe_id": self.universe_id, "branch": branch, "at": at, "truth": "DERIVED_VIEW",
               "facts": [], "unknown": [], "conflicted": []}
        for f in self._load("facts").values():
            if f["branch"] != branch and not (branch != MAIN and f["branch"] == MAIN
                                              and self._branch_inherits_main(branch, f)):
                continue
            if f["truth"] == "UNKNOWN":
                out["unknown"].append(f["item_id"]); continue
            if f["truth"] == "CONFLICTED":
                out["conflicted"].append(f["item_id"]); continue
            if f["truth"] not in include_classes:
                continue
            vf, vt = f["valid_from"], f["valid_to"]
            if (vf is None or vf <= at) and (vt is None or at < vt):
                out["facts"].append({"fact_id": f["item_id"], "truth": f["truth"], **f["claim"],
                                     "valid_from": vf, "valid_to": vt, "branch": f["branch"]})
        out["facts"].sort(key=lambda x: x["fact_id"])
        return out

    def _branch_inherits_main(self, branch, fact):
        b = self._load("branches").get(branch)
        if not b:
            return False
        # a branch sees MAIN facts recorded before the branch point, unless shadowed
        return fact["recorded_at"] <= b["created_at"] and fact["item_id"] not in b.get("shadowed", [])

    # -- branches -------------------------------------------------------------
    @_serialised
    def create_branch(self, kind, reason, parent=MAIN, shadow_facts=()):
        if kind not in BRANCH_KINDS or kind == "MAIN_CANON":
            raise BranchViolation("branch kind must be ALTERNATE/COUNTERFACTUAL/EXPERIMENTAL")
        brs = self._load("branches")
        if parent not in brs:
            raise BranchViolation("unknown parent branch %s" % parent)
        bid = _id("brn")
        brs[bid] = {"branch_id": bid, "kind": kind, "parent": parent, "reason": reason,
                    "created_at": _now(), "merged": False, "status": "ACTIVE",
                    "shadowed": sorted(shadow_facts), "truth": "COUNTERFACTUAL" if kind == "COUNTERFACTUAL" else kind}
        self._save("branches", brs)
        self.audit.append({"event": "BRANCH_CREATED", "universe_id": self.universe_id, "branch_id": bid, "kind": kind})
        return dict(brs[bid])

    def _require_branch_writable(self, branch):
        brs = self._load("branches")
        if branch not in brs:
            raise BranchViolation("unknown branch %s" % branch)
        if brs[branch]["status"] != "ACTIVE":
            raise BranchViolation("branch %s is %s" % (branch, brs[branch]["status"]))

    def merge_branch(self, branch_id, founder_statement_id=None, expected_version=None):
        """Branches cannot silently merge. Only MAIN may receive, only a founder
        statement may authorise, only ALTERNATE branches may merge at all;
        COUNTERFACTUAL/EXPERIMENTAL never become canon (COUNTERFACTUAL ≠ CANON)."""
        with self._canon_lock():
            return self._merge_locked(branch_id, founder_statement_id, expected_version)

    def _merge_locked(self, branch_id, founder_statement_id, expected_version):
        brs = self._load("branches")
        b = brs.get(branch_id)
        if b is None or branch_id == MAIN:
            raise BranchViolation("cannot merge %s" % branch_id)
        if b["kind"] in ("COUNTERFACTUAL", "EXPERIMENTAL"):
            self.audit.append({"event": "BRANCH_MERGE_REFUSED", "branch_id": branch_id,
                               "reason": "%s branches never become canon" % b["kind"]})
            raise BranchViolation("%s branch can never merge into canon" % b["kind"])
        self._require_founder(founder_statement_id, "merge ALTERNATE branch")
        self._check_version(expected_version, branch_id)
        facts = self._load("facts")
        moved = []
        for f in facts.values():
            if f["branch"] == branch_id:
                f["branch"] = MAIN
                f["provenance"]["derivation"] = "merged_from:%s;%s" % (branch_id, f["provenance"]["derivation"])
                moved.append(f["item_id"])
        self._save("facts", facts)
        b["merged"] = True; b["status"] = "MERGED"
        self._save("branches", brs)
        return self._canon_change("BRANCH_MERGED", branch_id, "ALTERNATE", "MAIN_CANON",
                                  founder_statement_id, "merge", moved, expected_version)

    # -- census ---------------------------------------------------------------
    def summary(self):
        return {"universe_id": self.universe_id, "project_id": self.meta["project_id"],
                "canon_version": self.store.read_json(self.FILES["meta"])["canon_version"],
                "entities": len(self._load("entities")), "relations": len(self._load("relations")),
                "events": len(self._load("events")), "facts": len(self._load("facts")),
                "branches": len(self._load("branches")),
                "canon_versions": len(self._load("canon_versions"))}

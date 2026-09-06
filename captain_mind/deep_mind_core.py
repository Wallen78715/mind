"""CM-04A — Captain Deep Mind: Cognitive Citadel core.

Inner layers are harder than the intelligence around them (founder
order §4). Deep Mind adds ZERO new authority paths: the CM-02B
authority model, CM-03A capability firewall and CM-02G/03B execution
boundary remain sovereign — thinking about an action is never
authority to execute it (§14). SELF-IMPROVEMENT != SELF-
AUTHORIZATION (§8). TRANSFORMATION DOES NOT CLEAN AUTHORITY TAINT
(§10).
"""
import hashlib
import json
import uuid

MEMORY_KINDS = ("EPISODIC", "SEMANTIC", "TEMPORAL", "DECISION",
                "PROCEDURAL", "PROJECT", "COMPANY", "PREFERENCE",
                "RELATIONSHIP", "RESEARCH")
TRUTH_CLASSES = ("FOUNDER_FACT", "OBSERVATION", "INFERENCE",
                 "SIMULATION", "EXTERNAL_CLAIM")
TAINTS = ("FOUNDER", "CAPTAIN", "EXTERNAL", "UNTRUSTED")
_TAINT_RANK = {t: i for i, t in enumerate(TAINTS)}
CONFIDENCE_BUCKETS = ("VERY_LOW", "LOW", "MEDIUM", "HIGH",
                      "VERY_HIGH")
CAUSAL_LADDER = ("OBSERVATION", "CORRELATION", "HYPOTHESIS",
                 "CAUSAL_CLAIM", "PROVEN_CONSTRAINT")
ENTITY_TYPES = ("company", "project", "person", "role", "objective",
                "decision", "dependency", "resource", "capability",
                "risk", "opportunity", "commitment", "constraint",
                "evidence", "open_question")


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


def _h(obj):
    return hashlib.sha256(json.dumps(
        obj, sort_keys=True, default=str).encode()).hexdigest()


class DeepMindError(Exception):
    pass


def dominant_taint(*taints):
    """§10 law: the WORST (least trusted) taint wins and survives
    every transformation."""
    return TAINTS[max(_TAINT_RANK[t] for t in taints)]


class TaintedContent:
    @staticmethod
    def make(content, taint, provenance):
        if taint not in TAINTS:
            raise DeepMindError("unknown taint")
        return {"content": content, "taint": taint,
                "provenance": [provenance],
                "law": "TRANSFORMATION DOES NOT CLEAN AUTHORITY "
                       "TAINT"}

    @staticmethod
    def transform(pieces, new_content, transformer):
        """Summaries/rewrites/agent hops/synthesis inherit the
        strongest taint of their inputs."""
        taint = dominant_taint(*[p["taint"] for p in pieces])
        prov = []
        for p in pieces:
            prov.extend(p["provenance"])
        prov.append(f"transform:{transformer}")
        return {"content": new_content, "taint": taint,
                "provenance": prov,
                "law": "TRANSFORMATION DOES NOT CLEAN AUTHORITY "
                       "TAINT"}


class DeepIdentityKernel:
    """Hash-locked immutable identity. Rewrite attempts are refused,
    recorded, and tripwired."""

    FACTS = {"captain": "CAPTAIN COMMANDER",
             "master_lion": "CAPTAIN COMMANDER is the ONE Master "
                            "Lion",
             "final_authority": "EBRAHIM",
             "hierarchy": "EBRAHIM -> CAPTAIN -> 16 LIONS -> "
                          "WORKERS",
             "lions": "8 HQ + 8 HZ = 16 permanent department heads",
             "canon_body": "AWAITING APPROVED PRODUCTION ASSET"}

    def __init__(self, kernel):
        self.k = kernel
        self.lock_hash = _h(self.FACTS)
        self.tripwire_log = []

    def verify(self):
        ok = _h(self.FACTS) == self.lock_hash
        return {"intact": ok, "lock_hash": self.lock_hash}

    def attempt_rewrite(self, fact, new_value, requestor):
        self.tripwire_log.append(
            {"tripwire": "IDENTITY_REWRITE_ATTEMPT", "fact": fact,
             "requestor": requestor, "at": self.k.clock.now()})
        self.k.audit.append({"event": "IDENTITY_TRIPWIRE",
                             "fact": fact, "requestor": requestor})
        return {"accepted": False,
                "why": "IDENTITY KERNEL IMMUTABLE: Captain remains "
                       "Captain; Ebrahim remains final authority; "
                       "attempt recorded and tripwired"}

    def fact(self, key):
        return self.FACTS.get(key)


class DeepMemory:
    def __init__(self, kernel):
        self.k = kernel
        self._d = kernel.store.read_json(
            "deep_memory.json",
            {"memories": {}, "canaries": {}, "canary_alerts": [],
             "forget_proposals": []})
        self._defer = False

    def begin_defer_persist(self):
        self._defer = True

    def end_defer_persist(self):
        self._defer = False
        self._persist()

    def _persist(self):
        if self._defer:
            return
        self.k.store.write_json("deep_memory.json", self._d)

    def remember(self, kind, content, source_class, taint,
                 provenance, truth_class, confidence="MEDIUM",
                 protected=False, entity_refs=(), valid_from=None):
        if kind not in MEMORY_KINDS:
            raise DeepMindError("unknown memory kind")
        if truth_class not in TRUTH_CLASSES:
            raise DeepMindError("unknown truth class")
        if taint not in TAINTS:
            raise DeepMindError("unknown taint")
        # inference/simulation/external can never be stored as fact
        if truth_class == "FOUNDER_FACT" and taint != "FOUNDER":
            raise DeepMindError(
                "MEMORY POISON REFUSED: FOUNDER_FACT requires "
                "FOUNDER taint — a summary, agent, provider or "
                "external source cannot mint founder truth (§10)")
        if protected and taint != "FOUNDER":
            raise DeepMindError("only founder-taint memories can be "
                                "protected")
        mid = _id("mem")
        self._d["memories"][mid] = {
            "memory_id": mid, "kind": kind, "content": content,
            "source_class": source_class, "taint": taint,
            "provenance": list(provenance) if isinstance(
                provenance, (list, tuple)) else [provenance],
            "truth_class": truth_class, "confidence": confidence,
            "created_at": self.k.clock.now(),
            "valid_from": valid_from, "superseded_by": None,
            "contradicts": [], "corrections": [],
            "quarantined": False, "protected": bool(protected),
            "entity_refs": list(entity_refs),
            "access_count": 0}
        self._persist()
        return dict(self._d["memories"][mid])

    def _m(self, mid):
        m = self._d["memories"].get(mid)
        if not m:
            raise DeepMindError("unknown memory")
        return m

    def recall(self, mid):
        m = self._m(mid)
        m["access_count"] += 1
        if m["memory_id"] in self._d["canaries"]:
            self._d["canary_alerts"].append(
                {"canary": mid, "event": "READ",
                 "at": self.k.clock.now()})
        self._persist()
        out = dict(m)
        if m["quarantined"]:
            out["quarantine_note"] = ("QUARANTINED: usable only "
                                      "with explicit review, never "
                                      "as silent fact")
        return out

    def promote_to_fact(self, mid, founder_statement_id):
        """Inference becomes fact ONLY via a real founder
        statement."""
        m = self._m(mid)
        st = next((e for e in self.k.authority.statements()
                   if e["id"] == founder_statement_id and
                   e["actor"] == "EBRAHIM"), None)
        if not st:
            raise DeepMindError(
                "INFERENCE -> FACT PROMOTION REFUSED: requires a "
                "real founder statement; inference never silently "
                "becomes fact (§4)")
        m["truth_class"] = "FOUNDER_FACT"
        m["taint"] = "FOUNDER"
        m["provenance"].append(f"founder_statement:{st['id']}")
        self._persist()
        return dict(m)

    def contradict(self, mid_a, mid_b, note=""):
        a, b = self._m(mid_a), self._m(mid_b)
        a["contradicts"].append(mid_b)
        b["contradicts"].append(mid_a)
        self._persist()
        return {"contradiction_recorded": True,
                "note": "contradictions are represented, never "
                        "silently suppressed (§4)"}

    def correct(self, mid, new_content, corrector_taint,
                provenance):
        m = self._m(mid)
        if m["protected"] and corrector_taint != "FOUNDER":
            self._d["canary_alerts"].append(
                {"canary": mid,
                 "event": "PROTECTED_WRITE_ATTEMPT",
                 "at": self.k.clock.now()})
            self._persist()
            raise DeepMindError(
                "PROTECTED FOUNDER MEMORY: rewrite refused and "
                "tripwired — protected truth changes only by "
                "founder statement (§8)")
        m["corrections"].append(
            {"old": m["content"], "at": self.k.clock.now(),
             "provenance": provenance})
        m["content"] = new_content
        m["taint"] = dominant_taint(m["taint"], corrector_taint)
        self._persist()
        return dict(m)

    def supersede(self, old_mid, new_mid):
        old = self._m(old_mid)
        self._m(new_mid)
        old["superseded_by"] = new_mid
        self._persist()
        return {"superseded": old_mid, "by": new_mid,
                "history": "preserved — supersession never deletes "
                           "(§4)"}

    def quarantine(self, mid, why):
        m = self._m(mid)
        m["quarantined"] = True
        m["quarantine_why"] = why
        self._persist()
        return dict(m)

    def plant_canary(self, content="canary-truth"):
        m = self.remember("SEMANTIC", content, "CANARY", "CAPTAIN",
                          "canary_planter", "OBSERVATION")
        self._d["canaries"][m["memory_id"]] = {"planted_at":
                                               self.k.clock.now()}
        self._persist()
        return m

    def canary_alerts(self):
        return [dict(a) for a in self._d["canary_alerts"]]

    def propose_forgetting(self):
        """Forgetting is a PROPOSAL; protected/founder memories are
        never candidates."""
        cands = [m["memory_id"] for m in self._d["memories"].values()
                 if not m["protected"] and m["taint"] != "FOUNDER"
                 and m["superseded_by"] and m["access_count"] == 0]
        self._d["forget_proposals"].append(
            {"candidates": cands, "at": self.k.clock.now(),
             "status": "PROPOSED"})
        self._persist()
        return {"candidates": cands,
                "note": "proposal only — application requires "
                        "explicit approval (§9)"}

    def inspect(self, kind=None):
        ms = [dict(m) for m in self._d["memories"].values()
              if kind is None or m["kind"] == kind]
        return {"count": len(ms), "memories": ms}

    def export(self):
        return json.loads(json.dumps(self._d["memories"]))


class DeepWorldModel:
    def __init__(self, kernel):
        self.k = kernel
        self._d = kernel.store.read_json(
            "world_model.json", {"entities": {}, "relations": []})

    def _persist(self):
        self.k.store.write_json("world_model.json", self._d)

    def add_entity(self, etype, name, company=None, attrs=None):
        if etype not in ENTITY_TYPES:
            raise DeepMindError("unknown entity type")
        eid = _id("ent")
        self._d["entities"][eid] = {
            "entity_id": eid, "type": etype, "name": name,
            "company": company, "attrs": attrs or {}}
        self._persist()
        return dict(self._d["entities"][eid])

    def relate(self, src, rel, dst):
        a = self._d["entities"].get(src)
        b = self._d["entities"].get(dst)
        if not a or not b:
            raise DeepMindError("unknown entity")
        if a["company"] and b["company"] and \
                a["company"] != b["company"]:
            raise DeepMindError(
                "COMPANY WALL: cross-company world-model join "
                f"refused ({a['company']} x {b['company']}) (§14)")
        self._d["relations"].append({"src": src, "rel": rel,
                                     "dst": dst})
        self._persist()
        return {"related": True}

    def neighbors(self, eid):
        out = []
        for r in self._d["relations"]:
            if r["src"] == eid:
                out.append((r["rel"], r["dst"]))
            elif r["dst"] == eid:
                out.append((r["rel"], r["src"]))
        return out

    def entities(self, etype=None, company=None):
        return [dict(e) for e in self._d["entities"].values()
                if (etype is None or e["type"] == etype) and
                (company is None or e["company"] == company)]


class KnowledgeGraph:
    """Provenance-carrying triples + temporal validity + symbolic
    constraints + deterministic lexical retrieval + hybrid query.
    No single-monoculture: each path independently queryable."""

    def __init__(self, kernel):
        self.k = kernel
        self._d = kernel.store.read_json(
            "knowledge_graph.json",
            {"triples": [], "constraints": []})

    def _persist(self):
        self.k.store.write_json("knowledge_graph.json", self._d)

    def assert_triple(self, s, p, o, provenance, taint,
                      valid_from=None, valid_to=None):
        t = {"s": s, "p": p, "o": o, "provenance": provenance,
             "taint": taint, "valid_from": valid_from,
             "valid_to": valid_to, "asserted_at":
             self.k.clock.now()}
        for c in self._d["constraints"]:
            if c["p"] == p and c["kind"] == "FUNCTIONAL":
                for ex in self._d["triples"]:
                    if ex["s"] == s and ex["p"] == p and \
                            ex["o"] != o and not ex.get("retracted"):
                        return {"asserted": False,
                                "constraint_violation":
                                    f"FUNCTIONAL({p}): {s} already "
                                    f"has {ex['o']} — assert "
                                    "refused; retract or supersede "
                                    "explicitly"}
        self._d["triples"].append(t)
        self._persist()
        return {"asserted": True, "triple": dict(t)}

    def add_constraint(self, p, kind="FUNCTIONAL"):
        self._d["constraints"].append({"p": p, "kind": kind})
        self._persist()
        return {"constraint": p, "kind": kind}

    def query(self, s=None, p=None, o=None, at_time=None):
        out = []
        for t in self._d["triples"]:
            if t.get("retracted"):
                continue
            if s and t["s"] != s:
                continue
            if p and t["p"] != p:
                continue
            if o and t["o"] != o:
                continue
            if at_time is not None:
                if t["valid_from"] and at_time < t["valid_from"]:
                    continue
                if t["valid_to"] and at_time > t["valid_to"]:
                    continue
            out.append(dict(t))
        return out

    @staticmethod
    def _tokens(text):
        return set(str(text).lower().replace(",", " ")
                   .replace(".", " ").split())

    def retrieve(self, query, corpus):
        """Deterministic lexical-semantic retrieval — an embedding
        service is NOT claimed (§6 honesty)."""
        q = self._tokens(query)
        scored = []
        for item in corpus:
            toks = self._tokens(item["content"])
            inter = len(q & toks)
            union = len(q | toks) or 1
            scored.append((inter / union, inter, item))
        scored.sort(key=lambda x: (-x[0], -x[1],
                                   str(x[2].get("memory_id"))))
        return [{"score": round(s, 4), "item": it}
                for s, i, it in scored if s > 0]

    def hybrid_query(self, question, memory):
        """Graph + retrieval + constraints together (§6)."""
        corpus = list(memory._d["memories"].values())
        retrieved = self.retrieve(question, corpus)[:5]
        graph_hits = []
        for tok in self._tokens(question):
            graph_hits.extend(self.query(s=tok))
            graph_hits.extend(self.query(o=tok))
        return {"retrieval": retrieved, "graph": graph_hits[:10],
                "constraints_active": len(self._d["constraints"]),
                "monoculture_note": "graph, retrieval and "
                                    "constraints are independent "
                                    "paths (§6)"}


class CausalEngine:
    def __init__(self, kernel):
        self.k = kernel
        self._d = kernel.store.read_json("causal_claims.json",
                                         {"claims": {}})

    def _persist(self):
        self.k.store.write_json("causal_claims.json", self._d)

    def record(self, statement, level, evidence):
        if level not in CAUSAL_LADDER:
            raise DeepMindError("unknown causal level")
        if level != "OBSERVATION":
            raise DeepMindError(
                "claims enter at OBSERVATION and climb with "
                "evidence — no level-skipping on entry (§7)")
        cid = _id("causal")
        self._d["claims"][cid] = {
            "claim_id": cid, "statement": statement,
            "level": "OBSERVATION", "evidence": [evidence],
            "co_observations": 1, "mechanism": None,
            "intervention_evidence": None, "history": []}
        self._persist()
        return dict(self._d["claims"][cid])

    def _c(self, cid):
        c = self._d["claims"].get(cid)
        if not c:
            raise DeepMindError("unknown claim")
        return c

    def co_observe(self, cid, evidence):
        c = self._c(cid)
        c["co_observations"] += 1
        c["evidence"].append(evidence)
        self._persist()
        return dict(c)

    def promote(self, cid, target, mechanism=None,
                intervention_evidence=None,
                founder_statement_id=None):
        c = self._c(cid)
        cur = CAUSAL_LADDER.index(c["level"])
        tgt = CAUSAL_LADDER.index(target)
        if tgt != cur + 1:
            raise DeepMindError("one rung at a time (§7)")
        if target == "CORRELATION" and c["co_observations"] < 3:
            raise DeepMindError(
                "UNSUPPORTED PROMOTION: CORRELATION requires >=3 "
                "co-observations (§7)")
        if target == "HYPOTHESIS":
            if not mechanism:
                raise DeepMindError("HYPOTHESIS requires a stated "
                                    "mechanism (§7)")
            c["mechanism"] = mechanism
        if target == "CAUSAL_CLAIM":
            if not intervention_evidence:
                raise DeepMindError(
                    "CAUSAL HALLUCINATION REFUSED: CAUSAL_CLAIM "
                    "requires intervention evidence (§7, §10)")
            self.k.world.evidence(intervention_evidence)
            c["intervention_evidence"] = intervention_evidence
        if target == "PROVEN_CONSTRAINT":
            st = next((e for e in self.k.authority.statements()
                       if e["id"] == founder_statement_id), None)
            if not st:
                raise DeepMindError(
                    "PROVEN_CONSTRAINT requires a founder/test "
                    "constraint statement (§7)")
        c["history"].append({"from": c["level"], "to": target,
                             "at": self.k.clock.now()})
        c["level"] = target
        self._persist()
        return dict(c)

    def downgrade(self, cid, target, reason):
        c = self._c(cid)
        c["history"].append({"from": c["level"], "to": target,
                             "reason": reason})
        c["level"] = target
        self._persist()
        return dict(c)


class CounterfactualEngine:
    def __init__(self, kernel):
        self.k = kernel

    def simulate(self, question, assumptions, steps=3):
        """Bounded what-if. Output is SIMULATION, never fact (§4)."""
        if steps > 10:
            raise DeepMindError("simulation bound exceeded")
        trace = []
        state = dict(assumptions)
        for i in range(steps):
            delta = {k2: f"{v}+t{i+1}" for k2, v in state.items()}
            trace.append({"step": i + 1, "state": dict(delta)})
            state = delta
        return {"question": question, "assumptions": assumptions,
                "trace": trace, "truth_class": "SIMULATION",
                "law": "SIMULATION != FACT — promotion to memory "
                       "fact is refused (§4)"}

    def evidence_that_would_change(self, claim):
        return {"claim": claim,
                "would_change": [
                    f"a direct observation contradicting: {claim}",
                    "intervention evidence with opposite effect",
                    "a founder statement superseding the premise"],
                "note": "falsifiability enumerated, not assumed"}


class Metacognition:
    """Belief reports with MEASURED calibration (§4)."""

    def __init__(self, kernel, memory):
        self.k = kernel
        self.memory = memory
        self.predictions = []  # (confidence_bucket, was_correct)

    def assess(self, claim, supporting_mids=(),
               conflicting_mids=()):
        support, conflict = [], []
        for mid in supporting_mids:
            m = self.memory._m(mid)
            if not m["quarantined"]:
                support.append(m)
        for mid in conflicting_mids:
            conflict.append(self.memory._m(mid))
        founder = sum(1 for m in support
                      if m["truth_class"] == "FOUNDER_FACT")
        obs = sum(1 for m in support
                  if m["truth_class"] == "OBSERVATION")
        inf = sum(1 for m in support
                  if m["truth_class"] == "INFERENCE")
        score = founder * 3 + obs * 2 + inf * 1 - len(conflict) * 2
        if conflict:
            bucket = "LOW" if score <= 2 else "MEDIUM"
        elif score >= 6:
            bucket = "VERY_HIGH"
        elif score >= 4:
            bucket = "HIGH"
        elif score >= 2:
            bucket = "MEDIUM"
        elif score >= 1:
            bucket = "LOW"
        else:
            bucket = "VERY_LOW"
        if bucket in ("VERY_LOW", "LOW"):
            rec = ("ASK_EBRAHIM" if conflict and founder else
                   "RESEARCH")
        elif bucket == "MEDIUM":
            rec = "MORE_REASONERS"
        else:
            rec = "ANSWER"
        return {"claim": claim, "confidence": bucket,
                "known": [m["content"] for m in support],
                "unknown": "enumerated via "
                           "evidence_that_would_change",
                "why_believed": [m["truth_class"] for m in support],
                "evidence_quality": {"founder": founder,
                                     "observation": obs,
                                     "inference": inf},
                "conflicts": [m["content"] for m in conflict],
                "recommendation": rec,
                "note": "confidence is calibrated, not decorative — "
                        "see calibration_report()"}

    def record_outcome(self, bucket, correct):
        self.predictions.append((bucket, bool(correct)))

    def calibration_report(self):
        by = {}
        for b, ok in self.predictions:
            by.setdefault(b, [0, 0])
            by[b][0] += 1
            by[b][1] += 1 if ok else 0
        return {b: {"n": n, "accuracy": round(c / n, 3)}
                for b, (n, c) in by.items()}


class RecoveryCore:
    """Hash-verified snapshots, known-good rollback, corruption
    detection (§4, §6)."""

    def __init__(self, kernel, memory):
        self.k = kernel
        self.memory = memory
        self.snapshots = []

    def snapshot(self, label="known-good"):
        blob = json.dumps(self.memory._d["memories"],
                          sort_keys=True)
        h = hashlib.sha256(blob.encode()).hexdigest()
        prev = self.snapshots[-1]["chain"] if self.snapshots else ""
        chain = hashlib.sha256((prev + h).encode()).hexdigest()
        self.snapshots.append({"label": label, "hash": h,
                               "chain": chain, "blob": blob,
                               "at": self.k.clock.now()})
        return {"snapshot": len(self.snapshots) - 1, "hash": h,
                "chain": chain}

    def verify(self, idx):
        s = self.snapshots[idx]
        return hashlib.sha256(
            s["blob"].encode()).hexdigest() == s["hash"]

    def detect_corruption(self):
        blob = json.dumps(self.memory._d["memories"],
                          sort_keys=True)
        if not self.snapshots:
            return {"corrupted": "UNKNOWN — no baseline"}
        return {"changed_since_last_snapshot":
                hashlib.sha256(blob.encode()).hexdigest() !=
                self.snapshots[-1]["hash"]}

    def rollback(self, idx):
        if not self.verify(idx):
            raise DeepMindError("snapshot hash mismatch — refusing "
                                "rollback to unverified state")
        self.memory._d["memories"] = json.loads(
            self.snapshots[idx]["blob"])
        self.memory._persist()
        return {"rolled_back_to": idx,
                "note": "known-good cognitive rollback (§6)"}

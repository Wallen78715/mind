"""U2 — KNOWLEDGE / BELIEF / SECRET ENGINE (Founder §017-§022).

Four separate ledgers that are never merged:
  WORLD_TRUTH        lives in the Universe (U1 facts); read here, never written
  CHARACTER_BELIEF   per character: KNOWS / BELIEVES / SUSPECTS / DOES_NOT_KNOW /
                     FALSE_BELIEF / UNKNOWN, each with acquisition provenance
  AUDIENCE_BELIEF    what the audience has been shown; tracked separately
  SYSTEM_INFERENCE   what the Mind inferred; never a character state

NO TELEPATHY. A character knows X only through a recorded acquisition event
with an authorized pathway (OBSERVATION, CONVERSATION, MESSAGE, DOCUMENT,
BROADCAST, INFERENCE, MEMORY, WORLD_MECHANIC) from a source the character
could actually reach at that time. The system knowing X, the audience knowing
X, the script containing X, another character knowing X, or a model inferring
X never puts X in a character's head.

FALSE_BELIEF is computed against world truth at query time, never stored as
truth: a belief that contradicts a current world fact is FALSE_BELIEF; a
belief about an UNKNOWN world fact is BELIEVES, not FALSE.

Secrets: a secret is a world fact plus the set of who knows / suspects /
falsely believes / does not know, derived from the ledgers; reveal events are
acquisition events with a REVEAL pathway record.
"""
import time
import uuid

from .ownership import GovernedStore, validate_universe_id

KNOWLEDGE_STATES = ("KNOWS", "BELIEVES", "SUSPECTS", "DOES_NOT_KNOW", "FALSE_BELIEF", "UNKNOWN")
PATHWAYS = ("OBSERVATION", "CONVERSATION", "MESSAGE", "DOCUMENT", "BROADCAST", "INFERENCE",
            "MEMORY", "WORLD_MECHANIC")
# pathways that require a named source character (someone told them)
SOCIAL_PATHWAYS = ("CONVERSATION", "MESSAGE")
# a source character must themselves KNOW or BELIEVE the proposition to pass it on
LEDGERS = ("CHARACTER_BELIEF", "AUDIENCE_BELIEF", "SYSTEM_INFERENCE")
# states that count as "holding" a proposition (for propagation). A false
# belief is still held — misinformation spreads through the same pathways;
# it just never becomes world truth.
HOLDING = ("KNOWS", "BELIEVES", "FALSE_BELIEF")


class KnowledgeError(Exception):
    pass


class TelepathyRefused(KnowledgeError):
    pass


class PathwayRequired(KnowledgeError):
    pass


class TemporalKnowledgeError(KnowledgeError):
    pass


def _id(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:12])


def _now():
    return time.time()


class KnowledgeEngine:
    """Per-universe knowledge ledgers under MIND/<uid>/ (derived domain). Reads
    the Universe for world truth and entity existence; never writes it."""

    FILES = {"beliefs": "beliefs.json", "acquisitions": "acquisitions.json",
             "audience": "audience.json", "system": "system_inference.json",
             "secrets": "secrets.json"}

    def __init__(self, runtime_root, universe, audit):
        self.universe = universe
        self.universe_id = validate_universe_id(universe.universe_id)
        self.audit = audit
        self.store = GovernedStore(runtime_root, "MIND", self.universe_id, audit)

    def _load(self, key):
        return self.store.read_json(self.FILES[key], {})

    def _save(self, key, data):
        self.store.write_json(self.FILES[key], data)

    def _refuse(self, exc, event, **kw):
        self.audit.append({"event": event, "universe_id": self.universe_id, **kw})
        raise exc("%s: %s" % (event, kw))

    def _character(self, cid):
        e = self.universe.entity(cid)          # raises UnknownEntity across universes
        if e["kind"] != "CHARACTER":
            raise KnowledgeError("%s is a %s, not a CHARACTER" % (cid, e["kind"]))
        return e

    # -- propositions -------------------------------------------------------
    @staticmethod
    def proposition(subject, predicate, value):
        return {"subject": subject, "predicate": predicate, "value": value}

    @staticmethod
    def _pkey(p):
        return "%s|%s|%s" % (p["subject"], p["predicate"], p["value"])

    # -- acquisition (the ONLY way a character gains a knowledge state) -------
    def acquire(self, character_id, proposition, state, pathway, at, source_id, provenance,
                from_character=None, branch="main"):
        """Record that `character_id` reaches `state` about `proposition` at
        story-time `at` via `pathway` from `source_id`. Refuses telepathy."""
        self._character(character_id)
        if state not in ("KNOWS", "BELIEVES", "SUSPECTS"):
            raise KnowledgeError("acquire records positive states only; use forget/contradict for others")
        if pathway not in PATHWAYS:
            self._refuse(PathwayRequired, "KNOWLEDGE_PATHWAY_REFUSED", character=character_id,
                         pathway=pathway, reason="not an authorized pathway")
        if at is None or isinstance(at, bool) or not isinstance(at, (int, float)):
            self._refuse(TemporalKnowledgeError, "KNOWLEDGE_TIME_REQUIRED", character=character_id)
        if not source_id:
            self._refuse(PathwayRequired, "KNOWLEDGE_SOURCE_REQUIRED", character=character_id, pathway=pathway)
        if not provenance:
            self._refuse(PathwayRequired, "KNOWLEDGE_PROVENANCE_REQUIRED", character=character_id)
        # social pathways need a source character who holds the proposition at that time
        if pathway in SOCIAL_PATHWAYS:
            if not from_character:
                self._refuse(TelepathyRefused, "TELEPATHY_REFUSED", character=character_id, pathway=pathway,
                             reason="conversation/message needs a named source character")
            self._character(from_character)
            if from_character == character_id:
                self._refuse(TelepathyRefused, "TELEPATHY_REFUSED", character=character_id,
                             reason="a character cannot tell themselves something they do not hold")
            src = self.state_of(from_character, proposition, at, branch)
            src_state = src["state"]
            if src_state not in HOLDING:
                self._refuse(TelepathyRefused, "TELEPATHY_REFUSED", character=character_id,
                             from_character=from_character, source_state=src_state,
                             reason="source character does not hold the proposition at that time")
            # MU-REHEARSAL-02 finding: holding it "at or before" this instant is not enough license for THIS
            # relay — a source who acquired it at the identical story-time cannot yet have told anyone; some
            # time, however small, must separate learning something from relaying it. state_of()'s own <=
            # semantics stay correct for ordinary queries ("what does X know AT this moment" legitimately
            # includes something just learned); only the social-pathway telepathy check needs strictness.
            if src["acquired_at"] >= at:
                self._refuse(TelepathyRefused, "TELEPATHY_REFUSED", character=character_id,
                             from_character=from_character, source_state=src_state,
                             reason="source character acquired it at the same instant; cannot have relayed it yet")
        # a fact cannot be observed before it exists in the world
        if pathway == "OBSERVATION":
            wt = self.world_truth(proposition, at, branch)
            if wt["status"] == "NOT_YET":
                self._refuse(TemporalKnowledgeError, "KNOWLEDGE_BEFORE_FACT_REFUSED", character=character_id,
                             at=at, valid_from=wt.get("valid_from"))
        acq = {"acq_id": _id("acq"), "character": character_id, "proposition": proposition,
               "state": state, "pathway": pathway, "at": float(at), "source_id": source_id,
               "from_character": from_character, "provenance": provenance, "branch": branch,
               "recorded_at": _now()}
        acqs = self._load("acquisitions")
        acqs[acq["acq_id"]] = acq
        self._save("acquisitions", acqs)
        self.audit.append({"event": "KNOWLEDGE_ACQUIRED", "universe_id": self.universe_id,
                           "character": character_id, "state": state, "pathway": pathway, "at": at})
        return dict(acq)

    def forget(self, character_id, proposition, at, reason, provenance, branch="main"):
        self._character(character_id)
        acq = {"acq_id": _id("acq"), "character": character_id, "proposition": proposition,
               "state": "DOES_NOT_KNOW", "pathway": "MEMORY", "at": float(at), "source_id": "forget",
               "from_character": None, "provenance": provenance, "branch": branch,
               "reason": reason, "recorded_at": _now()}
        acqs = self._load("acquisitions")
        acqs[acq["acq_id"]] = acq
        self._save("acquisitions", acqs)
        return dict(acq)

    # -- world truth (read from Universe; never written) ----------------------
    def world_truth(self, proposition, at, branch="main"):
        """Current world truth for the proposition's subject/predicate at `at`."""
        ws = self.universe.world_state(at, branch=branch)
        matches = [f for f in ws["facts"] if f["subject"] == proposition["subject"]
                   and f["predicate"] == proposition["predicate"]]
        if matches:
            m = matches[-1]
            return {"status": "KNOWN", "value": m["value"], "truth": m["truth"], "fact_id": m["fact_id"],
                    "agrees": m["value"] == proposition["value"]}
        # does a matching fact exist later (not yet valid)?
        later = [f for f in self.universe._load("facts").values()
                 if f["claim"]["subject"] == proposition["subject"] and f["claim"]["predicate"] == proposition["predicate"]
                 and f["branch"] == branch and f["valid_from"] is not None and f["valid_from"] > at]
        if later:
            return {"status": "NOT_YET", "valid_from": min(f["valid_from"] for f in later)}
        return {"status": "UNKNOWN"}

    # -- character state (derived at query time) --------------------------------
    def state_of(self, character_id, proposition, at, branch="main"):
        """What `character_id` holds about `proposition` at story-time `at`.
        Derived only from that character's own acquisitions at or before `at`.
        FALSE_BELIEF is computed against world truth; never stored."""
        self._character(character_id)
        key = self._pkey(proposition)
        mine = sorted((a for a in self._load("acquisitions").values()
                       if a["character"] == character_id and self._pkey(a["proposition"]) == key
                       and a["branch"] == branch and a["at"] <= at), key=lambda a: (a["at"], a["recorded_at"]))
        if not mine:
            return {"character": character_id, "state": "DOES_NOT_KNOW", "at": at, "basis": None,
                    "truth": "OBSERVATION", "note": "no acquisition recorded; absence of a path is not knowledge"}
        last = mine[-1]
        state = last["state"]
        wt = self.world_truth(proposition, at, branch)
        if state in ("KNOWS", "BELIEVES") and wt["status"] == "KNOWN" and not wt["agrees"]:
            state = "FALSE_BELIEF"
        elif state == "KNOWS" and wt["status"] != "KNOWN":
            state = "BELIEVES"  # cannot "know" what the world does not (yet/anymore) hold
        return {"character": character_id, "state": state, "at": at, "basis": last["acq_id"],
                "pathway": last["pathway"], "acquired_at": last["at"], "world": wt,
                "truth": "OBSERVATION" if state != "FALSE_BELIEF" else "INFERENCE"}

    # -- audience & system ledgers (separate, never merged) --------------------
    def audience_learns(self, proposition, at, scene_ref, provenance, branch="main"):
        aud = self._load("audience")
        rec = {"aud_id": _id("aud"), "proposition": proposition, "at": float(at), "scene_ref": scene_ref,
               "provenance": provenance, "branch": branch, "recorded_at": _now(), "truth": "OBSERVATION"}
        aud[rec["aud_id"]] = rec
        self._save("audience", aud)
        return dict(rec)

    def audience_knows(self, proposition, at, branch="main"):
        key = self._pkey(proposition)
        hits = [a for a in self._load("audience").values()
                if self._pkey(a["proposition"]) == key and a["branch"] == branch and a["at"] <= at]
        return {"state": "KNOWS" if hits else "DOES_NOT_KNOW", "at": at, "basis": [h["aud_id"] for h in hits],
                "ledger": "AUDIENCE_BELIEF"}

    def system_infers(self, proposition, derivation, provenance, branch="main", conf=None):
        sysl = self._load("system")
        rec = {"inf_id": _id("inf"), "proposition": proposition, "derivation": derivation,
               "provenance": provenance, "branch": branch, "confidence": conf, "recorded_at": _now(),
               "truth": "INFERENCE", "ledger": "SYSTEM_INFERENCE"}
        sysl[rec["inf_id"]] = rec
        self._save("system", sysl)
        return dict(rec)

    # -- secrets ------------------------------------------------------------------
    def define_secret(self, proposition, holder_ids, at, provenance, label, branch="main"):
        """A secret is a proposition plus who initially holds it. Holders still
        need acquisitions — defining a secret does not put it in anyone's head."""
        for h in holder_ids:
            self._character(h)
        secrets = self._load("secrets")
        rec = {"secret_id": _id("sec"), "label": label, "proposition": proposition, "defined_at": float(at),
               "initial_holders": sorted(holder_ids), "provenance": provenance, "branch": branch,
               "reveals": [], "recorded_at": _now()}
        secrets[rec["secret_id"]] = rec
        self._save("secrets", secrets)
        return dict(rec)

    def reveal(self, secret_id, to_character, at, pathway, from_character, source_id, provenance, scene_ref=None,
               to_audience=False):
        """A reveal is an acquisition via an authorized pathway (telepathy rules apply)."""
        secrets = self._load("secrets")
        s = secrets.get(secret_id)
        if s is None:
            raise KnowledgeError("unknown secret %s" % secret_id)
        acq = self.acquire(to_character, s["proposition"], "KNOWS", pathway, at, source_id, provenance,
                           from_character=from_character, branch=s["branch"])
        rec = {"to": to_character, "at": float(at), "pathway": pathway, "from": from_character,
               "acq_id": acq["acq_id"], "scene_ref": scene_ref}
        if to_audience:
            a = self.audience_learns(s["proposition"], at, scene_ref or "reveal", provenance, branch=s["branch"])
            rec["audience_aud_id"] = a["aud_id"]
        secrets = self._load("secrets")
        secrets[secret_id]["reveals"].append(rec)
        self._save("secrets", secrets)
        self.audit.append({"event": "SECRET_REVEALED", "secret_id": secret_id, "to": to_character, "at": at})
        return rec

    def secret_status(self, secret_id, at, character_ids):
        s = self._load("secrets").get(secret_id)
        if s is None:
            raise KnowledgeError("unknown secret %s" % secret_id)
        out = {"secret_id": secret_id, "label": s["label"], "at": at, "knowers": [], "suspecters": [],
               "false_believers": [], "non_knowers": [], "audience": self.audience_knows(s["proposition"], at, s["branch"])["state"],
               "world": self.world_truth(s["proposition"], at, s["branch"]), "truth": "DERIVED_VIEW"}
        for c in character_ids:
            st = self.state_of(c, s["proposition"], at, s["branch"])["state"]
            if st == "KNOWS":
                out["knowers"].append(c)
            elif st == "SUSPECTS":
                out["suspecters"].append(c)
            elif st == "FALSE_BELIEF":
                out["false_believers"].append(c)
            elif st == "BELIEVES":
                out["knowers"].append(c) if out["world"]["status"] == "KNOWN" and out["world"]["agrees"] else out["suspecters"].append(c)
            else:
                out["non_knowers"].append(c)
        out["reveals"] = [r for r in s["reveals"] if r["at"] <= at]
        return out

    # -- dramatic irony primitive (audience knows, character does not) -----------
    @staticmethod
    def irony_basis(world, audience_state):
        """THE one definition of when dramatic irony may be claimed (Founder §036), used by every irony mechanism
        (knowledge_gap, FilmMind.dramatic_irony_at_scene, CrossChecks.audience_lead) so they cannot disagree.
        Established only when the world HOLDS the proposition (truth KNOWN *and agreeing* — FINAL CLOSURE: an
        audience holding a proposition the world contradicts is misdirected, not ahead of anyone) and the audience
        knows it. Returns (established, reason_if_not)."""
        if world.get("status") == "KNOWN" and not world.get("agrees"):
            return False, "the world contradicts this proposition: holding it is a false belief (misdirection), not dramatic irony; no irony claimed"
        if world.get("status") != "KNOWN" or audience_state != "KNOWS":
            return False, "domains not established; no irony claimed"
        return True, None

    def knowledge_gap(self, proposition, character_id, at, branch="main"):
        """Audience/character separation for one proposition. Only reports irony
        when all three domains are established (Founder §036) — see irony_basis."""
        wt = self.world_truth(proposition, at, branch)
        aud = self.audience_knows(proposition, at, branch)["state"]
        ch = self.state_of(character_id, proposition, at, branch)["state"]
        established, why_not = self.irony_basis(wt, aud)
        irony = established and ch in ("DOES_NOT_KNOW", "FALSE_BELIEF", "SUSPECTS")
        return {"proposition": proposition, "at": at, "world": wt["status"], "audience": aud, "character": ch,
                "dramatic_irony": irony, "truth": "INFERENCE" if established else "UNKNOWN",
                "note": why_not}

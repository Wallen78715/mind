"""MU PLATFORM FAÇADE — the plug surface.

One object wires every engine over a runtime root exactly as the system
scenario does, and exposes a small, versioned, JSON-only public surface.
Nothing here adds a law or removes one: every call goes through the engines'
own refusals. The façade adds:

  * PLATFORM_API_VERSION and a machine-readable surface description
  * `doctor()` — a health report: namespaces, firewall states, evidence
    registry, Layer III states, model provider (NOT_CONFIGURED), HZ
    (NOT CONNECTED), Captain (READ-ONLY via adapters)
  * a source-ingestor registry: Fountain and Final Draft (FDX) are built in;
    other formats plug in by name; nothing is guessed about formats that are
    not registered
  * a model-provider seam that is NOT CONFIGURED by default (§508): any call
    that would need a live model answers MODEL_NOT_CONFIGURED instead of
    manufacturing output
  * `validate_bridge_request` / `validate_bridge_response` / `validate_hz_output`
    — shape+authority validators for a future governed Captain bridge or HZ
    consumer; pure functions of the message, never a connection
  * `to_json()` on every result (truth labels preserved)
"""
import json
import os
import time

from captain_mind.audit import AuditLedger
from captain_mind.authority import AuthorityModel
from captain_mind.capability import CapabilityRegistry
from captain_mind.hz_boundary import HollywoodZeroContract
from captain_mind.persistence import Store

from . import adapters_readonly as ro, camera_mind as cam, causality as cz, character_mind as cm, contracts as ct
from . import cross_checks as xc, decision_mind as dm, editorial_mind as em, epistemic as ep, evidence as evr
from . import film_mind as fm, frontier_lab as lab, ingest as ig, ingest_finaldraft as igf, ingest_shotlist as igs, knowledge as kn, meta_mind as mm, meta_mind2 as mm2
from . import meta_mind3 as mm3, ownership as own, production_mind as pm, runtime_root as rr, staging_mind as sm, universe as uv

PLATFORM_API_VERSION = "1.4.0"   # 1.4.0: FINAL CLOSURE §5.1 — bridge requests must declare platform_api_version and
                                 #        responses must be stamped with it; missing/mismatch fails closed (policy declared in
                                 #        contracts.PLATFORM_API_VERSION_POLICY). Not purely additive for a caller that omitted the
                                 #        field; no such caller exists (NOT_CONNECTED), stated rather than hidden.
                                 # 1.3.0: additive — reveal_secret(), which keeps BOTH audience ledgers
                                 #        (knowledge/story-time and film/screen-order) consistent for one reveal.
                                 # 1.2.0: additive — Final Draft (FDX) built in as a second screenplay format
PLATFORM_LAWS = ("CAPTAIN namespace write FORBIDDEN", "HOLLYWOOD ZERO NOT CONNECTED", "Layer III OFF by default; outputs LAB_SIMULATION",
                 "no model provider configured by default (MODEL_NOT_CONFIGURED, never manufactured output)",
                 "every result carries a truth label; every write goes through engine refusals",
                 "bridge/HZ output validators check shape and authority only; validating a message never connects it")


class PlatformError(Exception):
    pass


class ModelNotConfigured(PlatformError):
    pass


class SourceFormatNotRegistered(PlatformError):
    pass


def _jsonable(obj):
    return json.loads(json.dumps(obj, default=str))


class ModelProviderSeam:
    """Explicitly NOT CONFIGURED. A future governed provider can be attached by a
    separately authorised programme; until then every use refuses honestly."""

    def __init__(self, provider=None):
        self.provider = provider

    @property
    def state(self):
        return "CONFIGURED" if self.provider is not None else "NOT_CONFIGURED"

    def complete(self, *args, **kwargs):
        if self.provider is None:
            raise ModelNotConfigured("no live model is configured; deterministic Mind capability does not need one")
        return self.provider.complete(*args, **kwargs)


class MindPlatform:
    def __init__(self, runtime_root, universe_id, project_id=None, model_provider=None):
        self.root = rr.IsolatedRuntimeRoot(runtime_root)
        self.universe_id = universe_id
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        cap = os.path.join(self.root.path, "captain")
        cap_store, cap_audit = Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl"))
        # the Captain models exist for READ adapters only; the platform never writes them
        self._authority = AuthorityModel(cap_store, cap_audit)
        self._registry = CapabilityRegistry(cap_store, cap_audit)
        self.authority_reader = ro.AuthorityReadAdapter(self._authority, universe_id)
        self.capability_reader = ro.CapabilityReadAdapter(self._registry, universe_id)
        self.universe = uv.Universe(self.root.path, universe_id, self.audit, authority_reader=self.authority_reader, project_id=project_id)
        self.knowledge = kn.KnowledgeEngine(self.root.path, self.universe, self.audit)
        self.film = fm.FilmMind(self.root.path, self.universe, self.knowledge, self.audit)
        self.character = cm.CharacterMind(self.root.path, self.universe, self.knowledge, self.film, self.audit)
        self.causality = cz.WorldCausality(self.root.path, self.universe, self.audit, knowledge=self.knowledge)
        self.staging = sm.StagingMind(self.root.path, self.universe, self.knowledge, self.film, self.character, self.causality, self.audit)
        self.camera = cam.CameraMind(self.root.path, self.universe, self.film, self.character, self.staging, self.audit, authority_reader=self.authority_reader)
        self.editorial = em.EditorialMind(self.root.path, self.universe, self.film, self.camera, self.audit)
        self.production = pm.ProductionMind(self.root.path, self.universe, self.knowledge, self.causality, self.film, self.character,
                                            self.staging, self.camera, self.editorial, self.audit, capability_reader=self.capability_reader)
        self.cross = xc.CrossChecks(self.universe, self.knowledge, self.film, self.character)
        self.decision = dm.DecisionMind(self.root.path, self.universe, self.knowledge, self.film, self.character, self.production, self.cross,
                                        self.audit, authority_reader=self.authority_reader)
        self.meta1 = mm.MetaMind(self.root.path, self.universe, self.audit)
        self.meta2 = mm2.MetaMind2(self.root.path, self.universe, self.meta1, production=self.production, decision=self.decision,
                                   capability_reader=self.capability_reader, audit=self.audit)
        self.meta3 = mm3.MetaMind3(self.root.path, self.universe, self.meta1, self.meta2, self.audit)
        self.firewall = lab.FrontierFirewall(self.root.path, self.universe, self.audit, authority_reader=self.authority_reader)
        self.evidence = evr.EvidenceRegistry(self.root.path, self.universe, self.audit)
        self.model = ModelProviderSeam(model_provider)
        self.hz = ro.HZReadAdapter(HollywoodZeroContract(cap_audit), universe_id)   # answers NOT CONNECTED only
        self._ingestors = {"fountain": lambda: ig.FountainIngestor(self.universe, self.film, self.character, self.audit, meta=self.meta1, evidence_registry=self.evidence),
                           "finaldraft": lambda: igf.FinalDraftIngestor(self.universe, self.film, self.character, self.audit, evidence_registry=self.evidence, meta=self.meta1),
                           "shotlist-csv": lambda: igs.ShotlistIngestor(self.universe, self.film, self.camera, self.audit, evidence_registry=self.evidence)}

    # -- surface -----------------------------------------------------------------
    @staticmethod
    def surface():
        return {"PLATFORM_API_VERSION": PLATFORM_API_VERSION, "laws": PLATFORM_LAWS,
                "operations": sorted(n for n in dir(MindPlatform) if not n.startswith("_") and callable(getattr(MindPlatform, n)) and n != "surface"),
                "engines": ["universe", "knowledge", "film", "character", "causality", "staging", "camera", "editorial", "production", "cross",
                            "decision", "meta1", "meta2", "meta3", "firewall", "evidence", "model", "hz"], "truth": "OBSERVATION"}

    def register_ingestor(self, fmt, factory):
        if not fmt or not callable(factory):
            raise PlatformError("an ingestor needs a format name and a factory")
        self._ingestors[fmt.lower()] = factory

    # -- bridge / HZ output validation (§ready-for-connection) --------------------
    # Pure shape+authority checks; no state, no network, no connection. A future governed
    # Captain bridge or HZ consumer validates its own messages against these before relying
    # on them. Static because validation depends only on the message, never on a runtime.
    @staticmethod
    def validate_bridge_request(req):
        v = ct.validate_bridge_request(req)
        return {"valid": not v, "violations": v, "truth": "OBSERVATION"}

    @staticmethod
    def validate_bridge_response(resp):
        v = ct.validate_bridge_response(resp)
        return {"valid": not v, "violations": v, "truth": "OBSERVATION"}

    @staticmethod
    def validate_hz_output(out):
        v = ct.validate_hz_output(out)
        return {"valid": not v, "violations": v, "truth": "OBSERVATION"}
        return {"format": fmt.lower(), "truth": "OBSERVATION"}

    def ingest(self, text, fmt="fountain", name=None, **options):
        f = self._ingestors.get(fmt.lower())
        if f is None:
            raise SourceFormatNotRegistered("no ingestor registered for %r; nothing is guessed about unknown formats" % (fmt,))
        # MIND-ULTRA-01: ingestion is a bulk session -- per-record writes are durable journal appends, folded back into
        # their documents when the session ends, so cost grows with the screenplay and not with its square
        with self.film.store.bulk(), self.universe.store.bulk():
            rep = f().ingest(text, name=name or ("source.%s" % fmt.lower()), **options)
        return _jsonable(rep)

    def register_source(self, source_id, kind, version, supplied_by, description="", family_prefix=False):
        return _jsonable(self.evidence.register_source(source_id, kind, version, supplied_by, description=description, family_prefix=family_prefix))

    def resolve_evidence(self, evidence_id):
        return _jsonable(self.evidence.resolve(evidence_id))

    def anchor(self, scene_ref, story_time, evidence_id, reason="", supersede=False):
        res = self.evidence.resolve(evidence_id)
        if res["status"] != "RESOLVED":
            return {"refused": "evidence id does not resolve; register its source first", "resolution": res, "truth": "UNKNOWN"}
        pv = ep.make_provenance(res["source_id"], "NOTES", self.universe_id, res["version"], "story-time anchor")
        return _jsonable(self.film.anchor_story_time(scene_ref, float(story_time), evidence_id, pv, reason=reason, supersede=supersede))

    def reveal_secret(self, secret_id, to_character, at, pathway, from_character, evidence_id, scene_ref=None,
                      to_audience=False, reason="secret revealed"):
        """Reveal a secret, keeping BOTH audience ledgers consistent (MU-SECRET-01).

        MIND keeps two audience ledgers on purpose: the knowledge engine tracks what the audience knows in
        STORY time, the film engine in SCREEN order — a film can reveal something to the audience out of
        chronological order, which is exactly why both exist.

        `KnowledgeEngine.reveal(to_audience=True)` can only write the story-time ledger: the knowledge engine
        holds no film reference, by design. So calling it alone left `secret_status` reporting the audience
        KNOWS while `reveal_report` reported DOES_NOT_KNOW — two surfaces contradicting each other about the
        same event. This method owns both engines and writes both, making the correct thing the easy thing."""
        res = self.evidence.resolve(evidence_id)
        if res["status"] != "RESOLVED":
            return {"refused": "evidence id does not resolve; register its source first", "resolution": res,
                    "truth": "UNKNOWN"}
        pv = ep.make_provenance(res["source_id"], "NOTES", self.universe_id, res["version"], reason)
        rec = self.knowledge.reveal(secret_id, to_character, float(at), pathway, from_character, evidence_id,
                                    pv, scene_ref=scene_ref, to_audience=to_audience)
        film_recorded = False
        if to_audience and scene_ref:
            secret = self.knowledge._load("secrets")[secret_id]
            self.film.audience_learns(secret["proposition"], scene_ref, pv)
            film_recorded = True
        out = dict(rec)
        out["audience_screen_order_recorded"] = film_recorded
        if to_audience and not scene_ref:
            out["note"] = ("the audience was told in story time only: without a scene_ref there is no screen "
                           "position to record, so screen-order surfaces will not show this reveal")
        return _jsonable(out)

    def report(self, kind, **kw):
        if kind == "scenes":
            return {"scenes": sorted(_jsonable(list(self.film._load("scenes").values())), key=lambda s: s["screen_order"]), "truth": "DERIVED_VIEW"}
        if kind == "clock":
            return _jsonable(self.cross.heading_clock_consistency())
        if kind == "audience-lead":
            return _jsonable(self.cross.audience_lead(kw["character_id"], kw["scene_ref"]))
        if kind == "knowledge-audit":
            return _jsonable(self.cross.scene_knowledge_audit(kw["scene_ref"]))
        if kind == "continuity":
            return _jsonable(self.production.continuity_report(character_ids=kw.get("character_ids", ())))
        if kind == "evidence-audit":
            return _jsonable(self.evidence.audit_records(self.meta1._iter_records()))
        if kind == "epistemic-audit":
            return _jsonable(self.meta1.epistemic_audit(evidence_registry=self.evidence))
        if kind == "scorecard":
            return _jsonable(self.meta2.scorecard())
        raise PlatformError("unknown report kind %r" % (kind,))

    def doctor(self):
        """Health and connection truth. Never repairs; never connects."""
        census = own.census(self.root.path)
        states = {e: self.firewall.state(e) for e in lab.ENGINES}
        return _jsonable({
            "PLATFORM_API_VERSION": PLATFORM_API_VERSION, "runtime_root": self.root.path, "universe_id": self.universe_id,
            "namespaces": {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in census.items()},
            "orphans": census.get("ORPHAN", []),
            "captain": {"write": "FORBIDDEN", "read_adapters": ["authority", "capability"], "bridge": "NONE"},
            "hollywood_zero": self.hz.status(),
            "model_provider": {"state": self.model.state, "note": "deterministic capability needs no model; nothing is manufactured"},
            "layer_iii": {"states": states, "active": [e for e, s in states.items() if s not in ("OFF",)], "breaches": len(self.firewall.report()["breaches"])},
            "contracts": {"available": sorted(list(ct.CONTRACTS) + ["bridge_request", "bridge_response", "hz_output"])},
            "evidence_registry": {"sources": len(self.evidence.sources()["sources"])},
            "audit_chain_ok": self.audit.verify_chain() == len(self.audit.entries()),
            "ingestors": sorted(self._ingestors), "truth": "OBSERVATION", "at": time.time()})

    def to_json(self, obj):
        return json.dumps(_jsonable(obj), indent=1, sort_keys=True)

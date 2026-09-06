"""Captain Mind kernel assembly.

CaptainMind(root_dir) boots the whole Mind Kernel from persistent state.
Constructing a second instance on the same root_dir simulates a process
restart: same captain_id, new boot_id/session_id, boot_count increments.
"""
import os

from .persistence import Store
from .audit import AuditLedger
from .identity import IdentityKernel
from .authority import AuthorityModel
from .capability import CapabilityRegistry, CapabilityState
from .brain import BrainRouter, LocalDeterministicPlanner
from .layers import LayerRegistry
from .hz_boundary import HollywoodZeroContract
from .contract import CommandPipeline
from .memory import MemoryCore
from .memory_commands import MemoryCommands
from .creator import CreatorModel
from .executive import ExecutiveBrain
from .models import ModelBrain
from .skills import SkillEngine
from .evaluation import SelfEvaluation
from .world import WorldModel
from .mission import MissionBrain
from .executive_intel import (IntentCompiler, FounderDecisionModel,
                              ReadinessEngine, LessonEngine)
from .research import ResearchEngine
from .strategy import StrategyEngine
from .exec_loop import CapabilityIntelligence, ExecutiveLoop
from .discovery import DiscoveryEngine
from .experiment import HypothesisLab, ExperimentLab
from .measurement import MeasurementLab, CausalLab, ReplicationLab
from .invention import InventionLab, ResearchPortfolio
from .capability_engine import ImmutableCore, CapabilityRegistry2E
from .arena import ModelArena
from .routing import RoutingEngine, CompositionEngine
from .evolution2e import (StrategySkillEngine, EvolutionEngine2E,
                          PromotionEngine, LongitudinalIntelligence,
                          TenYearCapabilityLab)
from .executive_command import FounderCommandCompiler
from .executive_state import ExecutiveState
from .executive_ops import ExecutiveOps, FiveYearExecutiveLab
from .vault_surfaces import VaultSurfaces
from .runtime_core import Clock, OperationalRuntime
from .temporal_engine import (TemporalEngine, ConditionEngine,
                              EventFabric)
from .runtime_labs import RuntimeMonitor, ContinuousOpsLab
from .vault_command import VaultSessions, VaultWriteIntents
from .vault_rooms import VaultRooms, PresentationAdapter
from .adapters_core import (CredentialStore, ConsentEngine,
                            AdapterRegistry)
from .adapters_reference import (NorthStarAdapterScenario,
                                 TenYearAdapterLab)
from .powers_connectors import (ProductionSecretChannel,
                                OAuthFlowManager,
                                ConnectionPromotion,
                                RealWorldPowers)
from .powers_labs import NorthStarPowers, ExecutiveDayLab
from .deep_mind_core import (DeepIdentityKernel, DeepMemory,
                             KnowledgeGraph, CausalEngine,
                             CounterfactualEngine, Metacognition,
                             RecoveryCore, DeepWorldModel)
from .deep_mind_reasoners import (Deliberation, BoundedSwarm,
                                  InstructionHierarchy)
from .deep_mind_labs import (ResearchRegister, SelfImprovement,
                             BenchmarkEngine,
                             SleepConsolidation, LongHorizonPlanner,
                             NorthStarCognition, TenYearCognitiveLab,
                             CognitiveModelArena)
from .cognitive_research_04b import (BenchmarkFactory04B as _BF04B,
    IntelligenceScoreboard as _IS04B, RetrievalTournament as _RT,
    WorldModelExtensions as _WME, SwarmCoordinator as _SC,
    TaintResearch as _TR, CognitiveChaos as _CC,
    CanaryExpansion as _CE, DriftDetector as _DD)
from .cognitive_labs_04b import (MultiYearCognitiveLab04B,
    NorthStar04B, CognitiveTeflon04B)


class CaptainMind:
    def __init__(self, root_dir: str):
        self.root_dir = root_dir
        self.store = Store(os.path.join(root_dir, "var"))
        self.audit = AuditLedger(os.path.join(root_dir, "var", "audit.jsonl"))
        self.identity = IdentityKernel(self.store)
        self.audit.append({
            "event": "CAPTAIN_BOOT",
            "captain_id": self.identity.captain_id,
            "boot_id": self.identity.boot_id,
            "session_id": self.identity.session_id,
            "boot_count": self.identity.boot_count,
            "mind_version": self.identity.mind_version,
        })
        self.authority = AuthorityModel(self.store, self.audit)
        self.capabilities = CapabilityRegistry(self.store, self.audit)
        self.layers = LayerRegistry(self.store, self.audit)
        self.hollywood_zero = HollywoodZeroContract(self.audit)
        self.brain = BrainRouter(self.audit)
        self.brain.register(LocalDeterministicPlanner())
        self.memory = MemoryCore(self.store, self.audit, self.identity)
        self.memory_commands = MemoryCommands(self)
        self.creator = CreatorModel(self.store, self.audit, self.identity,
                                    self.memory, self.authority)
        self._register_default_capabilities()
        self.exec_brain = ExecutiveBrain(self)
        self.model_brain = ModelBrain(self)
        self.skills = SkillEngine(self)
        self.evaluation = SelfEvaluation(self)
        # CM-02B — Captain Executive Operating Intelligence (additive)
        self.world = WorldModel(self.store, self.audit)
        self.missions = MissionBrain(self)
        self.intent = IntentCompiler(self)
        self.founder_model = FounderDecisionModel(self)
        self.readiness = ReadinessEngine(self, self.missions)
        self.missions.readiness_provider = self.readiness  # D15 wiring
        self.lessons = LessonEngine(self)
        # CM-02C — Strategic Research & Executive Loop (additive)
        self.research = ResearchEngine(self)
        self.strategy = StrategyEngine(self)
        self.capability_intel = CapabilityIntelligence(self)
        self.exec_loop = ExecutiveLoop(self)
        # CM-02D — Captain Discovery Engine (additive)
        self.discovery = DiscoveryEngine(self)
        self.hypothesis_lab = HypothesisLab(self, self.discovery)
        self.experiment_lab = ExperimentLab(self, self.discovery,
                                            self.hypothesis_lab)
        self.measurement_lab = MeasurementLab(self, self.experiment_lab)
        self.causal_lab = CausalLab(self)
        self.replication_lab = ReplicationLab(self, self.experiment_lab)
        self.invention_lab = InventionLab(self, self.discovery,
                                          self.experiment_lab,
                                          self.measurement_lab,
                                          self.replication_lab)
        self.research_portfolio = ResearchPortfolio(self, self.discovery,
                                                    self.invention_lab)
        # CM-02E — Capability Evolution Engine (additive)
        self.immutable_core = ImmutableCore()
        self.capability2e = CapabilityRegistry2E(self)
        self.arena = ModelArena(self, self.capability2e)
        self.router = RoutingEngine(self, self.capability2e, self.arena)
        self.composer = CompositionEngine(self, self.capability2e)
        self.strategy_skill = StrategySkillEngine(self)
        self.evolution2e = EvolutionEngine2E(self)
        self.promotion = PromotionEngine(self, self.capability2e,
                                         self.arena)
        self.longitudinal = LongitudinalIntelligence(self, self.router)
        self.ten_year_lab = TenYearCapabilityLab(
            self, self.capability2e, self.arena, self.router,
            self.promotion)
        # CM-02F — Executive Integration (additive)
        self.founder_commands = FounderCommandCompiler(self)
        self.executive_state = ExecutiveState(self)
        self.executive_ops = ExecutiveOps(self)
        self.five_year_lab = FiveYearExecutiveLab(self,
                                                 self.executive_ops)
        # CM-02FV — Commander Vault read surfaces (additive, read-only)
        self.vault = VaultSurfaces(self)
        # CM-02G — Operational Runtime (additive)
        self.clock = Clock()
        self.runtime = OperationalRuntime(self)
        self.temporal = TemporalEngine(self, self.runtime)
        self.conditions = ConditionEngine(self)
        self.events = EventFabric(self)
        self.runtime_monitor = RuntimeMonitor(
            self, self.runtime, self.temporal, self.conditions,
            self.events)
        self.ops_lab = ContinuousOpsLab(self)
        # CM-02H — Commander Vault (additive)
        self.vault_sessions = VaultSessions(self)
        self.vault_intents = VaultWriteIntents(self)
        self.vault_rooms = VaultRooms(self)
        self.presentation = PresentationAdapter(self,
                                                self.vault_rooms)
        # CM-03A — Universal Adapter Standard (additive)
        self.credstore = CredentialStore(self)
        self.consent = ConsentEngine(self)
        self.cuas = AdapterRegistry(self)
        self.northstar_adapters = NorthStarAdapterScenario(self)
        self.tenyear_adapters = TenYearAdapterLab(self)
        # CM-03B — Real-World Powers I (additive)
        self.secret_channel = ProductionSecretChannel()
        self.oauth = OAuthFlowManager(self)
        self.power_conn = ConnectionPromotion(self)
        self.powers = RealWorldPowers(self)
        self.northstar_powers = NorthStarPowers(self)
        self.executive_day_lab = ExecutiveDayLab(self)
        # CM-04A — Captain Deep Mind (additive)
        self.identity_kernel = DeepIdentityKernel(self)
        self.deep_memory = DeepMemory(self)
        self.world_model = DeepWorldModel(self)
        self.knowledge_graph = KnowledgeGraph(self)
        self.causal = CausalEngine(self)
        self.counterfactual = CounterfactualEngine(self)
        self.metacognition = Metacognition(self, self.deep_memory)
        self.recovery_core = RecoveryCore(self, self.deep_memory)
        self.deliberation = Deliberation(self)
        self.swarm = BoundedSwarm(self)
        self.instruction_hierarchy = InstructionHierarchy()
        self.research_register = ResearchRegister(self)
        self.self_improve = SelfImprovement(self)
        self.cognitive_arena = CognitiveModelArena(self)
        self.benchmarks = BenchmarkEngine(self)
        self.sleep = SleepConsolidation(self, self.deep_memory)
        self.long_horizon = LongHorizonPlanner(self)
        self.northstar_cognition = NorthStarCognition(self)
        self.tenyear_cognition = TenYearCognitiveLab(self)
        # CM-04B — Cognitive Research Lab (additive)
        self.benchmark_factory = _BF04B()
        self.scoreboard = _IS04B(self)
        self.retrieval_tournament = _RT()
        self.world_extensions = _WME(self.world_model)
        self.swarm_coordinator = _SC(self)
        self.taint_research = _TR()
        self.chaos = _CC(self)
        self.canary_expansion = _CE(self.deep_memory, self.clock)
        self.drift_detector = _DD(self, self.benchmark_factory)
        self.multi_year_04b = MultiYearCognitiveLab04B(self)
        self.northstar_04b = NorthStar04B(self)
        self.teflon_04b = CognitiveTeflon04B(self)
        self.pipeline = CommandPipeline(self)

    def _register_default_capabilities(self):
        c = self.capabilities
        c.register_if_absent(
            "planning", CapabilityState.LOCAL_REAL,
            evidence="local deterministic planner executes offline; exercised by test battery")
        c.register_if_absent(
            "audit", CapabilityState.LOCAL_REAL,
            evidence="hash-chained append-only ledger verified by test battery")
        c.register_if_absent(
            "identity_persistence", CapabilityState.LOCAL_REAL,
            evidence="identity survives restart; exercised by test battery")
        c.register_if_absent(
            "memory_core", CapabilityState.LOCAL_REAL,
            evidence="typed/scoped/versioned persistent memory; exercised by CM-01B battery")
        c.register_if_absent(
            "creator_model", CapabilityState.LOCAL_REAL,
            evidence="scoped explainable creator model; exercised by CM-01C battery")
        c.register_if_absent(
            "executive_planning", CapabilityState.LOCAL_REAL,
            evidence="bounded deterministic executive planning; exercised by CM-01D battery")
        c.register_if_absent(
            "model_brain", CapabilityState.LOCAL_REAL,
            evidence="provider-neutral registry/router/arena; exercised by CM-01E battery")
        c.register_if_absent(
            "skill_engine", CapabilityState.LOCAL_REAL,
            evidence="bounded versioned skill engine; exercised by CM-01F battery")
        c.register_if_absent(
            "self_evaluation", CapabilityState.LOCAL_REAL,
            evidence="append-only evaluation/lesson/proposal engine; exercised by CM-01G battery")
        c.register_if_absent("hollywood_zero.production", CapabilityState.NOT_CONNECTED,
                             note="controlled future contract only; see hz_boundary")
        c.register_if_absent("video_generation", CapabilityState.NOT_BUILT)
        c.register_if_absent("captain_voice", CapabilityState.NOT_CONNECTED,
                             note="approved voice identity not connected in CM-01A")
        c.register_if_absent("captain_body_3d", CapabilityState.NOT_CONNECTED,
                             note="approved body/rig not connected in CM-01A")
        c.register_if_absent("captain_vault", CapabilityState.NOT_CONNECTED)
        c.register_if_absent("external_network", CapabilityState.BLOCKED_EXTERNAL,
                             note="build environment has no egress")
        c.register_if_absent("memory_learning", CapabilityState.NOT_BUILT,
                             note="explicitly out of scope for CM-01A")
        c.register_if_absent("self_improvement", CapabilityState.NOT_BUILT,
                             note="explicitly out of scope for CM-01A")

    def status(self) -> dict:
        return {
            "identity": self.identity.summary(),
            "layers": self.layers.all_status(),
            "capabilities": self.capabilities.all_truth(),
            "hollywood_zero": self.hollywood_zero.status(),
            "brain": self.brain.registered(),
            "audit_entries": self.audit.verify_chain(),
        }

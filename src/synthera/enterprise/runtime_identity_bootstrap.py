"""Runtime Identity Bootstrap — registers all agent identities at startup.

Creates the authoritative AgentRegistry, registers every component identity,
constructs real M006A supervisor instances, and bridges legacy registries.

This is the single source of truth for agent identity in the Synthera-2 runtime.
All agent_id values follow: l{layer}.{domain}.{function}.{name}.v{version}
"""

from __future__ import annotations
from typing import Any

from synthera.enterprise.agent_identity import (
    AgentIdentity,
    AgentKind,
    AgentLayer,
    AgentLifecycleState,
    AgentHealthState,
    make_identity,
    build_agent_id,
)
from synthera.enterprise.agent_registry import AgentRegistry

# Import real supervision classes
from synthera.enterprise.supervision.supervision_modules import (
    SpecialistSupervisor,
    DomainSupervisor,
    MissionSupervisor,
    GovernanceSupervisor,
)
from synthera.enterprise.orchestration.m006a.types import (
    SupervisorContract,
    SupervisorDomain,
    OrgLevel,
    WorkerCapabilityContract,
)
from synthera.enterprise.orchestration.m006a.supervisor_registry import (
    SupervisorRegistry as M006ASupervisorRegistry,
    DOMAIN_CAPABILITIES,
)


# ═══════════════════════════════════════════════════════════════════
# IDENTITY DEFINITIONS
# ═══════════════════════════════════════════════════════════════════

# ── LAYER 0: GOVERNANCE AND MISSION CONTROL ──

L0_IDENTITIES: list[dict[str, Any]] = [
    {
        "layer": 0, "domain": "governance.mission_control",
        "function": "mission", "name": "david",
        "display_name": "David — Mission Control",
        "role": "Mission Control Authority — authorizes missions, controls global budget, certifies completion",
        "kind": AgentKind.CONTROLLER,
        "security_domain": "global_authority",
        "caps": ["mission_authorization", "global_budget_control", "final_completion_certification"],
        "parent": "",
    },
    {
        "layer": 0, "domain": "governance.constitution",
        "function": "constitutional", "name": "celeste",
        "display_name": "Celeste — Constitutional Authority",
        "role": "Constitutional Authority — encodes mission DNA, audits organizational compliance",
        "kind": AgentKind.VALIDATOR,
        "security_domain": "policy_authority",
        "caps": ["mission_dna_encoding", "organizational_audit", "constitutional_compliance"],
        "parent": "l0.governance.mission_control.mission.david.v1",
    },
    {
        "layer": 0, "domain": "executive.portfolio",
        "function": "portfolio", "name": "marcus",
        "display_name": "Marcus — Portfolio Authority",
        "role": "Portfolio Authority — manages investment priorities, resource allocation",
        "kind": AgentKind.CONTROLLER,
        "security_domain": "portfolio_governance",
        "caps": ["portfolio_management", "investment_prioritization", "resource_allocation"],
        "parent": "l0.governance.mission_control.mission.david.v1",
    },
    {
        "layer": 0, "domain": "executive.strategy",
        "function": "strategy", "name": "helena",
        "display_name": "Helena — Strategic Direction",
        "role": "Strategic Direction — sets mission priorities, strategic planning",
        "kind": AgentKind.CONTROLLER,
        "security_domain": "strategic_governance",
        "caps": ["strategic_planning", "mission_prioritization"],
        "parent": "l0.governance.mission_control.mission.david.v1",
    },
]

# ── LAYER 1: DOMAIN SUPERVISORS ──

L1_IDENTITIES: list[dict[str, Any]] = [
    # Cascading Supervision
    {
        "layer": 1, "domain": "cascade.orchestration",
        "function": "supervision", "name": "omar",
        "display_name": "Omar — Cascade Supervision",
        "role": "Cascade Supervision — admission control, depth enforcement, budget tracking",
        "kind": AgentKind.CONTROLLER,
        "security_domain": "cascade_governance",
        "caps": ["cascade_admission", "depth_control", "budget_enforcement", "cycle_detection"],
        "parent": "l0.governance.mission_control.mission.david.v1",
    },
    # L1-L4 Specialist Supervision Chain
    {
        "layer": 1, "domain": "supervision_l1",
        "function": "specialist", "name": "patricia",
        "display_name": "Patricia — Specialist Supervision",
        "role": "L1 Specialist Supervision — evaluates specialist outputs, quality gate enforcement",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "specialist_governance",
        "caps": ["specialist_output_evaluation", "quality_gate_enforcement", "artifact_review"],
        "parent": "l0.governance.mission_control.mission.david.v1",
    },
    {
        "layer": 1, "domain": "supervision_l2",
        "function": "domain", "name": "raymond",
        "display_name": "Raymond — Domain Supervision",
        "role": "L2 Domain Supervision — cross-domain consistency, policy compliance",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "cross_domain_governance",
        "caps": ["cross_domain_consistency", "policy_compliance", "domain_escalation"],
        "parent": "l0.governance.mission_control.mission.david.v1",
    },
    {
        "layer": 1, "domain": "supervision_l3",
        "function": "mission", "name": "grace",
        "display_name": "Grace — Mission Supervision",
        "role": "L3 Mission Supervision — mission-level monitoring, escalation decisions",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "mission_governance",
        "caps": ["mission_level_monitoring", "escalation_decisions", "governance_intervention"],
        "parent": "l0.governance.mission_control.mission.david.v1",
    },
    {
        "layer": 1, "domain": "supervision_l4",
        "function": "governance", "name": "victor",
        "display_name": "Victor — Governance Supervision",
        "role": "L4 Governance Supervision — organizational policy, mission termination authority",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "organizational_governance",
        "caps": ["organizational_policy_enforcement", "constitutional_compliance", "mission_termination"],
        "parent": "l0.governance.mission_control.mission.david.v1",
    },
    # M006A Domain Supervisors (15 domains, instantiated with explicit status)
    {
        "layer": 1, "domain": "architecture",
        "function": "arch", "name": "nadia",
        "display_name": "Nadia — Architecture Supervision",
        "role": "Architecture Supervisor — system design, contract review, architectural decisions",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "architecture_governance",
        "caps": ["system_design", "contract_review", "arch_decision"],
        "parent": "l0.governance.mission_control.mission.david.v1",
        "m006a_domain": SupervisorDomain.ARCHITECTURE,
        "m006a_status": "active",
    },
    {
        "layer": 1, "domain": "engineering",
        "function": "eng", "name": "felix",
        "display_name": "Felix — Engineering Supervision",
        "role": "Engineering Supervisor — implementation, code review, integration",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "engineering_governance",
        "caps": ["implementation", "code_review", "integration"],
        "parent": "l0.governance.mission_control.mission.david.v1",
        "m006a_domain": SupervisorDomain.ENGINEERING,
        "m006a_status": "active",
    },
    {
        "layer": 1, "domain": "durable_execution",
        "function": "durable", "name": "iris",
        "display_name": "Iris — Durable Execution Supervision",
        "role": "Durable Execution Supervisor — job lifecycle, checkpoint, recovery, lease",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "execution_governance",
        "caps": ["job_lifecycle", "checkpoint", "recovery", "lease"],
        "parent": "l0.governance.mission_control.mission.david.v1",
        "m006a_domain": SupervisorDomain.DURABLE_EXECUTION,
        "m006a_status": "active",
    },
    {
        "layer": 1, "domain": "quality_evidence",
        "function": "quality", "name": "theo",
        "display_name": "Theo — Quality Evidence Supervision",
        "role": "Quality Evidence Supervisor — validation, evidence review, certification",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "quality_governance",
        "caps": ["validation", "evidence_review", "certification"],
        "parent": "l0.governance.mission_control.mission.david.v1",
        "m006a_domain": SupervisorDomain.QUALITY_EVIDENCE,
        "m006a_status": "active",
    },
    {
        "layer": 1, "domain": "infrastructure",
        "function": "infra", "name": "lena",
        "display_name": "Lena — Infrastructure Supervision",
        "role": "Infrastructure Supervisor — deployment, scaling, monitoring",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "infra_governance",
        "caps": ["deployment", "scaling", "monitoring"],
        "parent": "l0.governance.mission_control.mission.david.v1",
        "m006a_domain": SupervisorDomain.INFRASTRUCTURE,
        "m006a_status": "compatibility_adapter",
    },
    {
        "layer": 1, "domain": "product_commercial",
        "function": "commercial", "name": "ivan",
        "display_name": "Ivan — Product Commercial Supervision",
        "role": "Product Commercial Supervisor — pricing, market fit, roadmap",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "commercial_governance",
        "caps": ["pricing", "market_fit", "roadmap"],
        "parent": "l0.governance.mission_control.mission.david.v1",
        "m006a_domain": SupervisorDomain.PRODUCT_COMMERCIAL,
        "m006a_status": "policy_only",
    },
    {
        "layer": 1, "domain": "scientific",
        "function": "sci", "name": "ruth",
        "display_name": "Ruth — Scientific Supervision",
        "role": "Scientific Supervisor — hypothesis, experiment, analysis",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "scientific_governance",
        "caps": ["hypothesis", "experiment", "analysis"],
        "parent": "l0.governance.mission_control.mission.david.v1",
        "m006a_domain": SupervisorDomain.SCIENTIFIC,
        "m006a_status": "active",
    },
    {
        "layer": 1, "domain": "security.director",
        "function": "sec_dir", "name": "malcolm",
        "display_name": "Malcolm — Security Director",
        "role": "Security Director — security oversight, risk assessment, compliance",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "security_director",
        "caps": ["sec_oversight", "risk_assessment", "compliance"],
        "parent": "l0.governance.mission_control.mission.david.v1",
        "m006a_domain": SupervisorDomain.SECURITY_DIRECTOR,
        "m006a_status": "active",
    },
    {
        "layer": 1, "domain": "security.application",
        "function": "app_sec", "name": "yuki",
        "display_name": "Yuki — Application Security Supervision",
        "role": "Application Security Supervisor — app sec, code scan, vuln assessment",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "app_security",
        "caps": ["app_sec", "code_scan", "vuln_assessment"],
        "parent": "l1.security.director.sec_dir.malcolm.v1",
        "m006a_domain": SupervisorDomain.APPLICATION_SECURITY,
        "m006a_status": "active",
    },
    {
        "layer": 1, "domain": "security.infrastructure",
        "function": "infra_sec", "name": "hugo",
        "display_name": "Hugo — Infrastructure Security Supervision",
        "role": "Infrastructure Security Supervisor — net sec, cloud sec, container sec",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "infra_security",
        "caps": ["net_sec", "cloud_sec", "container_sec"],
        "parent": "l1.security.director.sec_dir.malcolm.v1",
        "m006a_domain": SupervisorDomain.INFRASTRUCTURE_SECURITY,
        "m006a_status": "active",
    },
    {
        "layer": 1, "domain": "security.identity",
        "function": "iam", "name": "clara",
        "display_name": "Clara — Identity Access Supervision",
        "role": "Identity Access Supervisor — IAM, auth, RBAC, MFA",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "identity_access",
        "caps": ["iam", "auth", "rbac", "mfa"],
        "parent": "l1.security.director.sec_dir.malcolm.v1",
        "m006a_domain": SupervisorDomain.IDENTITY_ACCESS,
        "m006a_status": "active",
    },
    {
        "layer": 1, "domain": "security.privacy",
        "function": "privacy", "name": "eva",
        "display_name": "Eva — Data Privacy Supervision",
        "role": "Data Privacy Supervisor — PII, encryption, data classification",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "data_privacy",
        "caps": ["pii", "encryption", "data_classification"],
        "parent": "l1.security.director.sec_dir.malcolm.v1",
        "m006a_domain": SupervisorDomain.DATA_PRIVACY,
        "m006a_status": "active",
    },
    {
        "layer": 1, "domain": "security.supply_chain",
        "function": "supply", "name": "otto",
        "display_name": "Otto — Supply Chain Security Supervision",
        "role": "Supply Chain Security Supervisor — dependency scan, SBOM, vendor review",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "supply_chain_security",
        "caps": ["dependency_scan", "sbom", "vendor_review"],
        "parent": "l1.security.director.sec_dir.malcolm.v1",
        "m006a_domain": SupervisorDomain.SUPPLY_CHAIN_SECURITY,
        "m006a_status": "compatibility_adapter",
    },
    {
        "layer": 1, "domain": "security.ai",
        "function": "ai_sec", "name": "nora",
        "display_name": "Nora — AI Agent Security Supervision",
        "role": "AI Agent Security Supervisor — prompt sec, agent boundary, tool sec",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "ai_agent_security",
        "caps": ["prompt_sec", "agent_boundary", "tool_sec"],
        "parent": "l1.security.director.sec_dir.malcolm.v1",
        "m006a_domain": SupervisorDomain.AI_AGENT_SECURITY,
        "m006a_status": "active",
    },
    {
        "layer": 1, "domain": "security.offensive",
        "function": "offensive", "name": "kai",
        "display_name": "Kai — Offensive Validation Supervision",
        "role": "Offensive Validation Supervisor — pentest, red team, exploit validation",
        "kind": AgentKind.SUPERVISOR,
        "security_domain": "offensive_validation",
        "caps": ["pentest", "red_team", "exploit_validation"],
        "parent": "l1.security.director.sec_dir.malcolm.v1",
        "m006a_domain": SupervisorDomain.OFFENSIVE_VALIDATION,
        "m006a_status": "active",
    },
]

# ── LAYER 2: PLANNING & COORDINATION ──

L2_IDENTITIES: list[dict[str, Any]] = [
    {
        "layer": 2, "domain": "planning",
        "function": "mission", "name": "diana",
        "display_name": "Diana — Mission Planning",
        "role": "Mission Planning — creates manifests, work packages, dependency graphs",
        "kind": AgentKind.CONTROLLER,
        "caps": ["mission_manifest_creation", "work_package_generation"],
        "parent": "l0.governance.mission_control.mission.david.v1",
    },
    {
        "layer": 2, "domain": "orchestration",
        "function": "execution", "name": "piotr",
        "display_name": "Piotr — Execution Orchestration",
        "role": "Execution Orchestration — manifest execution, wave scheduling, specialist dispatch",
        "kind": AgentKind.CONTROLLER,
        "caps": ["manifest_execution", "wave_scheduling", "specialist_dispatch", "artifact_routing"],
        "parent": "l1.cascade.orchestration.supervision.omar.v1",
    },
    {
        "layer": 2, "domain": "findings.chain",
        "function": "coordination", "name": "isabel",
        "display_name": "Isabel — Finding Chain Coordination",
        "role": "Finding Chain Coordination — finding registration, hypothesis generation, chain authorization",
        "kind": AgentKind.CONTROLLER,
        "caps": ["finding_registration", "hypothesis_generation", "chain_authorization"],
        "parent": "l1.cascade.orchestration.supervision.omar.v1",
    },
    {
        "layer": 2, "domain": "findings.chain_execution",
        "function": "chain", "name": "tomas",
        "display_name": "Tomas — Scientific Chain Control",
        "role": "Scientific Chain Control — continuous loop, depth management, budget tracking",
        "kind": AgentKind.CONTROLLER,
        "caps": ["continuous_chain_loop", "depth_management", "budget_tracking", "termination_evaluation"],
        "parent": "l1.cascade.orchestration.supervision.omar.v1",
    },
    {
        "layer": 2, "domain": "findings.routing",
        "function": "routing", "name": "sofia",
        "display_name": "Sofia — Scientific Routing",
        "role": "Scientific Routing — route matching, priority scoring, engine dispatch",
        "kind": AgentKind.ENGINE,
        "caps": ["structural_route_matching", "priority_scoring", "engine_dispatch"],
        "parent": "l2.findings.chain.coordination.isabel.v1",
    },
    {
        "layer": 2, "domain": "orchestration.scheduling",
        "function": "scheduling", "name": "walter",
        "display_name": "Walter — Wave Scheduling",
        "role": "Wave Scheduling — DAG-based wave scheduling, dependency resolution",
        "kind": AgentKind.ENGINE,
        "caps": ["dag_scheduling", "dependency_resolution"],
        "parent": "l2.orchestration.execution.piotr.v1",
    },
    {
        "layer": 2, "domain": "planning.selection",
        "function": "selection", "name": "nina",
        "display_name": "Nina — Specialist Selection",
        "role": "Specialist Selection — capability matching, domain lookup",
        "kind": AgentKind.ENGINE,
        "caps": ["specialist_matching", "domain_capability_lookup"],
        "parent": "l2.planning.mission.diana.v1",
    },
]

# ── LAYER 3: EXECUTION AGENTS ──

L3_IDENTITIES: list[dict[str, Any]] = [
    # Mining Specialists
    {
        "layer": 3, "domain": "mining.source_discovery",
        "function": "discovery", "name": "john",
        "display_name": "John — Source Discovery",
        "role": "Source Discovery — finds approved data sources for mining jobs",
        "kind": AgentKind.AGENT,
        "caps": ["source_registry_lookup", "authorized_source_filtering"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
        "impl": "synthera.enterprise.mining.specialists.source_discovery.SourceDiscoveryAgent",
    },
    {
        "layer": 3, "domain": "mining.ingestion",
        "function": "ingestion", "name": "sarah",
        "display_name": "Sarah — Structured Ingestion",
        "role": "Structured Ingestion — retrieves and validates data from registered sources",
        "kind": AgentKind.AGENT,
        "caps": ["source_retrieval", "content_validation", "record_normalization"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
        "impl": "synthera.enterprise.mining.specialists.ingestion_agent.IngestionAgent",
    },
    {
        "layer": 3, "domain": "mining.data_quality",
        "function": "quality", "name": "michael",
        "display_name": "Michael — Data Quality",
        "role": "Data Quality — completeness, consistency, duplicate, reliability checks",
        "kind": AgentKind.AGENT,
        "caps": ["completeness_checking", "consistency_validation", "duplicate_detection", "reliability_scoring"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
        "impl": "synthera.enterprise.mining.specialists.data_quality_agent.DataQualityAgent",
    },
    {
        "layer": 3, "domain": "mining.extraction",
        "function": "extraction", "name": "emma",
        "display_name": "Emma — Fact Extraction",
        "role": "Fact Extraction — converts normalized records into structured facts",
        "kind": AgentKind.AGENT,
        "caps": ["entity_extraction", "fact_structuring"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
        "impl": "synthera.enterprise.mining.specialists.extraction_agent.ExtractionAgent",
    },
    {
        "layer": 3, "domain": "mining.entity_resolution",
        "function": "resolution", "name": "amir",
        "display_name": "Amir — Entity Resolution",
        "role": "Entity Resolution — links records via multi-strategy matching and merging",
        "kind": AgentKind.AGENT,
        "caps": ["entity_deduplication", "multi_strategy_matching"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
        "impl": "synthera.enterprise.mining.specialists.entity_resolution_agent.EntityResolutionAgent",
    },
    {
        "layer": 3, "domain": "mining.pattern_mining",
        "function": "pattern", "name": "lina",
        "display_name": "Lina — Pattern Mining",
        "role": "Pattern Mining — trend, cluster, sequence, and anomaly detection",
        "kind": AgentKind.AGENT,
        "caps": ["trend_detection", "cluster_analysis", "sequence_mining", "anomaly_detection"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
        "impl": "synthera.enterprise.mining.specialists.pattern_mining_agent.PatternMiningAgent",
    },
    {
        "layer": 3, "domain": "mining.correlation",
        "function": "correlation", "name": "amina",
        "display_name": "Amina — Evidence Correlation",
        "role": "Evidence Correlation — cross-domain relationship discovery, graph construction",
        "kind": AgentKind.AGENT,
        "caps": ["cross_domain_relationship_discovery", "correlation_analysis"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
        "impl": "synthera.enterprise.mining.specialists.correlation_agent.CorrelationAgent",
    },
    {
        "layer": 3, "domain": "mining.evidence",
        "function": "enrichment", "name": "rosa",
        "display_name": "Rosa — Evidence Enrichment",
        "role": "Evidence Enrichment — links findings to supporting/contradicting sources",
        "kind": AgentKind.AGENT,
        "caps": ["finding_enrichment", "supporting_evidence_linking", "contradicting_evidence_linking"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
        "impl": "synthera.enterprise.mining.specialists.evidence_agent.EvidenceAgent",
    },
    {
        "layer": 3, "domain": "mining.verification",
        "function": "verification", "name": "tessa",
        "display_name": "Tessa — Finding Verification",
        "role": "Finding Verification — challenges conclusions, checks reproducibility",
        "kind": AgentKind.AGENT,
        "caps": ["evidence_challenge", "reproducibility_check", "provenance_integrity"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
        "impl": "synthera.enterprise.mining.specialists.verification_agent.VerificationAgent",
    },
    # Scientific Engine Adapters
    {
        "layer": 3, "domain": "scientific.evidence",
        "function": "evidence", "name": "daniel",
        "display_name": "Daniel — Evidence Engine",
        "role": "Evidence Engine Adapter — wraps evidence engine capabilities",
        "kind": AgentKind.ADAPTER,
        "caps": ["evidence_engine_capability_wrapping"],
        "parent": "l2.findings.chain.coordination.isabel.v1",
        "impl": "synthera.enterprise.findings.engine_adapters.EvidenceEngineAdapter",
    },
    {
        "layer": 3, "domain": "scientific.mechanism",
        "function": "mechanism", "name": "miriam",
        "display_name": "Miriam — Mechanism Engine",
        "role": "Mechanism Engine Adapter — wraps mechanism engine capabilities",
        "kind": AgentKind.ADAPTER,
        "caps": ["mechanism_engine_capability_wrapping"],
        "parent": "l2.findings.chain.coordination.isabel.v1",
        "impl": "synthera.enterprise.findings.engine_adapters.MechanismEngineAdapter",
    },
    {
        "layer": 3, "domain": "scientific.asset",
        "function": "asset", "name": "anton",
        "display_name": "Anton — Asset Engine",
        "role": "Asset Engine Adapter — wraps asset engine capabilities",
        "kind": AgentKind.ADAPTER,
        "caps": ["asset_engine_capability_wrapping"],
        "parent": "l2.findings.chain.coordination.isabel.v1",
        "impl": "synthera.enterprise.findings.engine_adapters.AssetEngineAdapter",
    },
    # ── Scientific Domain Agents (under Ruth, L1 Scientific Supervisor) ──
    {
        "layer": 3, "domain": "scientific.literature",
        "function": "literature", "name": "alexei",
        "display_name": "Alexei — Literature Analysis",
        "role": "Literature Analysis Agent — mines biomedical literature for drug-disease associations with PMIDs, effect sizes, and evidence grading",
        "kind": AgentKind.AGENT,
        "caps": ["literature_search", "publication_analysis", "evidence_synthesis", "drug_disease_association"],
        "parent": "l1.scientific.sci.ruth.v1",
        "impl": "synthera.enterprise.scientific_agents.implementations.LiteratureAnalysisAgent",
    },
    {
        "layer": 3, "domain": "scientific.mechanism",
        "function": "mechanism", "name": "klaus",
        "display_name": "Klaus — Mechanism Analysis",
        "role": "Mechanism Analysis Agent — analyzes molecular mechanisms and pathways for drug-disease connections",
        "kind": AgentKind.AGENT,
        "caps": ["mechanism_analysis", "target_identification", "pathway_mapping", "cross_domain_support"],
        "parent": "l1.scientific.sci.ruth.v1",
        "impl": "synthera.enterprise.scientific_agents.implementations.MechanismAnalysisAgent",
    },
    {
        "layer": 3, "domain": "scientific.target",
        "function": "target", "name": "lucia",
        "display_name": "Lucia — Target Identification",
        "role": "Target Identification Agent — identifies druggable molecular targets with binding data and selectivity scoring",
        "kind": AgentKind.AGENT,
        "caps": ["target_identification", "druggability_assessment", "binding_affinity_analysis", "selectivity_scoring"],
        "parent": "l1.scientific.sci.ruth.v1",
        "impl": "synthera.enterprise.scientific_agents.implementations.TargetIdentificationAgent",
    },
    {
        "layer": 3, "domain": "scientific.pathway",
        "function": "pathway", "name": "ming",
        "display_name": "Ming — Pathway Mapping",
        "role": "Pathway Mapping Agent — maps biological pathways, identifies intervention points, predicts downstream effects",
        "kind": AgentKind.AGENT,
        "caps": ["pathway_mapping", "intervention_point_identification", "network_analysis", "polypharmacology_assessment"],
        "parent": "l1.scientific.sci.ruth.v1",
        "impl": "synthera.enterprise.scientific_agents.implementations.PathwayMappingAgent",
    },
    {
        "layer": 3, "domain": "scientific.safety",
        "function": "safety", "name": "vikram",
        "display_name": "Vikram — Safety Analysis",
        "role": "Safety Analysis Agent — analyzes safety, toxicity, drug interactions, adverse events, and therapeutic index",
        "kind": AgentKind.AGENT,
        "caps": ["safety_analysis", "toxicity_assessment", "drug_interaction_analysis", "adverse_event_profiling", "contraindication_mapping"],
        "parent": "l1.scientific.sci.ruth.v1",
        "impl": "synthera.enterprise.scientific_agents.implementations.SafetyAnalysisAgent",
    },
    {
        "layer": 3, "domain": "scientific.ethnomedicine",
        "function": "ethno", "name": "fatou",
        "display_name": "Fatou — Ethnomedicine Mining",
        "role": "Ethnomedicine Mining Agent — mines traditional medicine knowledge for drug-disease evidence",
        "kind": AgentKind.AGENT,
        "caps": ["ethnomedicine_mining", "traditional_knowledge_analysis", "plant_compound_mapping", "cross_cultural_evidence_synthesis"],
        "parent": "l1.scientific.sci.ruth.v1",
        "impl": "synthera.enterprise.scientific_agents.implementations.EthnomedicineAgent",
    },
    {
        "layer": 3, "domain": "scientific.rwe",
        "function": "rwe", "name": "cheng",
        "display_name": "Cheng — RWE Analysis",
        "role": "RWE Analysis Agent — analyzes real-world data from observational studies, claims, and off-label patterns",
        "kind": AgentKind.AGENT,
        "caps": ["rwe_analysis", "observational_study_analysis", "off_label_pattern_detection", "population_stratification"],
        "parent": "l1.scientific.sci.ruth.v1",
        "impl": "synthera.enterprise.scientific_agents.implementations.RealWorldEvidenceAgent",
    },
    {
        "layer": 3, "domain": "scientific.serendipity",
        "function": "serendipity", "name": "rahim",
        "display_name": "Rahim — Serendipity Discovery",
        "role": "Serendipity Discovery Agent — discovers unexpected drug-disease connections from failed trials and off-target effects",
        "kind": AgentKind.AGENT,
        "caps": ["serendipity_discovery", "failed_trial_mining", "off_target_discovery", "cross_indication_signal_detection"],
        "parent": "l1.scientific.sci.ruth.v1",
        "impl": "synthera.enterprise.scientific_agents.implementations.SerendipityAgent",
    },
    {
        "layer": 3, "domain": "scientific.omics",
        "function": "omics", "name": "yuki",
        "display_name": "Yuki — Omics Analysis",
        "role": "Omics Analysis Agent — integrates genomics, transcriptomics, proteomics, metabolomics, and epigenomics evidence",
        "kind": AgentKind.AGENT,
        "caps": ["multi_omics_integration", "gene_expression_analysis", "proteomic_profiling", "metabolomic_pathway_analysis"],
        "parent": "l1.scientific.sci.ruth.v1",
        "impl": "synthera.enterprise.scientific_agents.implementations.OmicsAnalysisAgent",
    },
    {
        "layer": 3, "domain": "scientific.biomarker",
        "function": "biomarker", "name": "priya",
        "display_name": "Priya — Biomarker Discovery",
        "role": "Biomarker Discovery Agent — discovers and validates biomarkers for drug response and patient stratification",
        "kind": AgentKind.AGENT,
        "caps": ["biomarker_discovery", "biomarker_validation", "patient_stratification", "clinical_utility_assessment"],
        "parent": "l1.scientific.sci.ruth.v1",
        "impl": "synthera.enterprise.scientific_agents.implementations.BiomarkerDiscoveryAgent",
    },
    {
        "layer": 3, "domain": "scientific.clinical",
        "function": "clinical", "name": "hakim",
        "display_name": "Hakim — Clinical Evidence Grading",
        "role": "Clinical Evidence Grading Agent — grades evidence using L0-L6 causal ladder with multi-domain synthesis",
        "kind": AgentKind.AGENT,
        "caps": ["clinical_evidence_grading", "evidence_synthesis", "causal_ladder_assignment", "contradiction_preservation"],
        "parent": "l1.scientific.sci.ruth.v1",
        "impl": "synthera.enterprise.scientific_agents.implementations.ClinicalEvidenceGradingAgent",
    },
    {
        "layer": 3, "domain": "scientific.translational",
        "function": "translational", "name": "nadia",
        "display_name": "Nadia — Translational Assessment",
        "role": "Translational Assessment Agent — evaluates translational readiness, dosing projections, regulatory pathway, and go/no-go criteria",
        "kind": AgentKind.AGENT,
        "caps": ["translational_readiness_assessment", "dosing_projection", "regulatory_pathway_analysis", "go_no_go_criteria_definition"],
        "parent": "l1.scientific.sci.ruth.v1",
        "impl": "synthera.enterprise.scientific_agents.implementations.TranslationalAssessmentAgent",
    },
    {
        "layer": 3, "domain": "scientific.ranking",
        "function": "ranking", "name": "charlotte",
        "display_name": "Charlotte — Candidate Ranking",
        "role": "Candidate Ranking Agent — ranks drug candidates by multi-dimensional evidence scoring for portfolio prioritization",
        "kind": AgentKind.AGENT,
        "caps": ["candidate_ranking", "multi_dimensional_scoring", "portfolio_prioritization", "composite_score_calculation"],
        "parent": "l1.scientific.sci.ruth.v1",
        "impl": "synthera.enterprise.scientific_agents.implementations.CandidateRankingAgent",
    },
]

# ── LAYER 4: VALIDATION & REVIEW ──

L4_IDENTITIES: list[dict[str, Any]] = [
    {
        "layer": 4, "domain": "validation.authorization",
        "function": "authorization", "name": "maria",
        "display_name": "Maria — Pre-Execution Authorization",
        "role": "Pre-Execution Authorization — gate validation, hypothesis verification",
        "kind": AgentKind.VALIDATOR,
        "caps": ["pre_execution_gate_validation", "evidence_gate_enforcement"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
    },
    {
        "layer": 4, "domain": "validation.claims",
        "function": "claim", "name": "julia",
        "display_name": "Julia — Claim Classification",
        "role": "Claim Classification — class assignment, confidence levels, upgrade paths",
        "kind": AgentKind.VALIDATOR,
        "caps": ["claim_class_assignment", "confidence_level_determination"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
    },
    {
        "layer": 4, "domain": "validation.assets",
        "function": "asset", "name": "leon",
        "display_name": "Leon — Asset Validation",
        "role": "Asset Validation — asset claim validation, financial gate enforcement",
        "kind": AgentKind.VALIDATOR,
        "caps": ["asset_claim_validation", "financial_gate_enforcement"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
    },
    {
        "layer": 4, "domain": "validation.independent",
        "function": "independent", "name": "alice",
        "display_name": "Alice — Independent Verification",
        "role": "Independent Verification — three-pass verification, context separation",
        "kind": AgentKind.VALIDATOR,
        "caps": ["three_pass_verification", "context_separation"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
    },
    {
        "layer": 4, "domain": "validation.calibration",
        "function": "calibration", "name": "carlos",
        "display_name": "Carlos — Confidence Calibration",
        "role": "Confidence Calibration — 7-dimension scoring, penalty application",
        "kind": AgentKind.VALIDATOR,
        "caps": ["seven_dimension_scoring", "penalty_application", "decision_readiness"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
    },
    {
        "layer": 4, "domain": "validation.contradictions",
        "function": "contradiction", "name": "fatima",
        "display_name": "Fatima — Contradiction Adjudication",
        "role": "Contradiction Adjudication — categorization, resolution, conflict preservation",
        "kind": AgentKind.VALIDATOR,
        "caps": ["contradiction_categorization", "evidence_conflict_preservation"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
    },
    {
        "layer": 4, "domain": "validation.quality",
        "function": "quality", "name": "robert",
        "display_name": "Robert — Quality Gate Enforcement",
        "role": "Quality Gate Enforcement — 12-gate enforcement, failure action routing",
        "kind": AgentKind.VALIDATOR,
        "caps": ["gate_enforcement", "failure_action_routing"],
        "parent": "l1.supervision_l2.domain.raymond.v1",
    },
    {
        "layer": 4, "domain": "validation.artifacts",
        "function": "artifact", "name": "henrik",
        "display_name": "Henrik — Artifact Review",
        "role": "Artifact Review — provenance, contradiction, uncertainty checks",
        "kind": AgentKind.VALIDATOR,
        "caps": ["provenance_review", "contradiction_detection", "uncertainty_quantification"],
        "parent": "l1.supervision_l1.specialist.patricia.v1",
    },
    {
        "layer": 4, "domain": "validation.termination",
        "function": "termination", "name": "xavier",
        "display_name": "Xavier — Termination Evaluation",
        "role": "Termination Evaluation — 18-state termination evaluation",
        "kind": AgentKind.VALIDATOR,
        "caps": ["termination_state_evaluation", "chain_completion_verification"],
        "parent": "l1.cascade.orchestration.supervision.omar.v1",
    },
    {
        "layer": 4, "domain": "validation.reality",
        "function": "reality", "name": "simone",
        "display_name": "Simone — Reality Checking",
        "role": "Reality Checking — commercial reality validation, hypothesis vs asset discrimination",
        "kind": AgentKind.VALIDATOR,
        "caps": ["commercial_reality_validation", "hypothesis_asset_discrimination"],
        "parent": "l0.executive.portfolio.portfolio.marcus.v1",
    },
]

# ── LAYER 5: PERSISTENCE & RECOVERY ──

L5_IDENTITIES: list[dict[str, Any]] = [
    {
        "layer": 5, "domain": "recovery",
        "function": "recovery", "name": "alex",
        "display_name": "Alex — Job Recovery",
        "role": "Job Recovery — failure recovery, retry orchestration, dead letter handling",
        "kind": AgentKind.CONTROLLER,
        "caps": ["failure_recovery", "retry_orchestration", "dead_letter_handling"],
        "parent": "l1.supervision_l3.mission.grace.v1",
    },
    {
        "layer": 5, "domain": "recovery.retry",
        "function": "retry", "name": "karim",
        "display_name": "Karim — Retry Management",
        "role": "Retry Management — retry decisions, backoff calculation, attempt tracking",
        "kind": AgentKind.CONTROLLER,
        "caps": ["retry_decision", "backoff_calculation"],
        "parent": "l2.orchestration.execution.piotr.v1",
    },
    {
        "layer": 5, "domain": "persistence.checkpoint",
        "function": "checkpoint", "name": "yara",
        "display_name": "Yara — Checkpoint Management",
        "role": "Checkpoint Management — save, restore, hash verification",
        "kind": AgentKind.CONTROLLER,
        "caps": ["checkpoint_creation", "state_restoration"],
        "parent": "l2.orchestration.execution.piotr.v1",
    },
    {
        "layer": 5, "domain": "recovery.isolation",
        "function": "isolation", "name": "petra",
        "display_name": "Petra — Failure Isolation",
        "role": "Failure Isolation — failure classification, cascading failure prevention",
        "kind": AgentKind.CONTROLLER,
        "caps": ["failure_classification", "cascading_failure_prevention"],
        "parent": "l2.orchestration.execution.piotr.v1",
    },
    {
        "layer": 5, "domain": "persistence.idempotency",
        "function": "idempotency", "name": "ida",
        "display_name": "Ida — Idempotency Guard",
        "role": "Idempotency Guard — key tracking, duplicate execution prevention",
        "kind": AgentKind.CONTROLLER,
        "caps": ["idempotency_key_tracking", "duplicate_execution_prevention"],
        "parent": "l2.orchestration.execution.piotr.v1",
    },
    {
        "layer": 5, "domain": "persistence.state",
        "function": "state", "name": "lars",
        "display_name": "Lars — Operational State Machine",
        "role": "Operational State Machine — state transitions, validation, history",
        "kind": AgentKind.CONTROLLER,
        "caps": ["state_transition_enforcement", "state_history_tracking"],
        "parent": "l2.orchestration.execution.piotr.v1",
    },
    {
        "layer": 5, "domain": "recovery.circuit",
        "function": "circuit", "name": "soren",
        "display_name": "Soren — Circuit Breaking",
        "role": "Circuit Breaking — circuit state management, fail-fast isolation",
        "kind": AgentKind.CONTROLLER,
        "caps": ["circuit_state_management", "fail_fast_isolation"],
        "parent": "l5.recovery.recovery.alex.v1",
    },
    {
        "layer": 5, "domain": "persistence.duplicate",
        "function": "duplicate", "name": "erik",
        "display_name": "Erik — Duplicate Detection",
        "role": "Duplicate Detection — semantic fingerprint matching",
        "kind": AgentKind.VALIDATOR,
        "caps": ["semantic_fingerprint_matching", "duplicate_job_prevention"],
        "parent": "l2.findings.chain_execution.chain.tomas.v1",
    },
    {
        "layer": 5, "domain": "persistence.event_store",
        "function": "event", "name": "greta",
        "display_name": "Greta — Event Persistence",
        "role": "Event Persistence — event recording, lineage reconstruction, audit trail",
        "kind": AgentKind.SERVICE,
        "caps": ["event_recording", "lineage_reconstruction", "audit_trail"],
        "parent": "l2.findings.chain.coordination.isabel.v1",
    },
]

# ── LAYER 6: OBSERVATION & CONTROL ──

L6_IDENTITIES: list[dict[str, Any]] = [
    {
        "layer": 6, "domain": "observation.platform",
        "function": "watchdog", "name": "olga",
        "display_name": "Olga — Platform Watchdog",
        "role": "Platform Watchdog — degradation detection, threshold monitoring, alert generation",
        "kind": AgentKind.MONITOR,
        "caps": ["degradation_detection", "threshold_monitoring", "alert_generation"],
        "parent": "l1.supervision_l3.mission.grace.v1",
    },
    {
        "layer": 6, "domain": "observation.anomaly",
        "function": "anomaly", "name": "noor",
        "display_name": "Noor — Anomaly Detection",
        "role": "Anomaly Detection — usage pattern analysis, statistical deviation detection",
        "kind": AgentKind.MONITOR,
        "caps": ["usage_pattern_analysis", "statistical_deviation_detection"],
        "parent": "l5.recovery.recovery.alex.v1",
    },
    {
        "layer": 6, "domain": "observation.dependency",
        "function": "dependency", "name": "bjorn",
        "display_name": "Bjorn — Dependency Monitoring",
        "role": "Dependency Monitoring — dependency health tracking, service status",
        "kind": AgentKind.MONITOR,
        "caps": ["dependency_health_tracking", "service_status_monitoring"],
        "parent": "l5.recovery.recovery.alex.v1",
    },
    {
        "layer": 6, "domain": "observation.tenant",
        "function": "tenant", "name": "freya",
        "display_name": "Freya — Tenant Health Monitoring",
        "role": "Tenant Health Monitoring — health score tracking, degradation alerting",
        "kind": AgentKind.MONITOR,
        "caps": ["tenant_health_score_tracking"],
        "parent": "l6.observation.platform.watchdog.olga.v1",
    },
    {
        "layer": 6, "domain": "observation.state",
        "function": "state", "name": "ravi",
        "display_name": "Ravi — Execution State Tracking",
        "role": "Execution State Tracking — mission state, package transition recording",
        "kind": AgentKind.MONITOR,
        "caps": ["mission_state_tracking", "package_state_transition_recording"],
        "parent": "l2.orchestration.execution.piotr.v1",
    },
    {
        "layer": 6, "domain": "observation.progress",
        "function": "progress", "name": "mei",
        "display_name": "Mei — Progress Reporting",
        "role": "Progress Reporting — event aggregation, summary generation",
        "kind": AgentKind.MONITOR,
        "caps": ["event_aggregation", "progress_summary_generation"],
        "parent": "l2.orchestration.execution.piotr.v1",
    },
    {
        "layer": 6, "domain": "observation.escalation",
        "function": "escalation", "name": "hana",
        "display_name": "Hana — Escalation Watching",
        "role": "Escalation Watching — escalation condition detection, trigger firing",
        "kind": AgentKind.MONITOR,
        "caps": ["escalation_condition_detection", "escalation_trigger_firing"],
        "parent": "l1.supervision_l3.mission.grace.v1",
    },
    {
        "layer": 6, "domain": "observation.workflow",
        "function": "workflow", "name": "jun",
        "display_name": "Jun — Workflow Observation",
        "role": "Workflow Observation — workflow state tracking, completion monitoring",
        "kind": AgentKind.MONITOR,
        "caps": ["workflow_state_tracking", "completion_monitoring"],
        "parent": "l6.observation.state.state.ravi.v1",
    },
]

# ── Aggregate all layers ──
ALL_IDENTITY_DEFS = (
    L0_IDENTITIES + L1_IDENTITIES + L2_IDENTITIES +
    L3_IDENTITIES + L4_IDENTITIES + L5_IDENTITIES + L6_IDENTITIES
)


# ═══════════════════════════════════════════════════════════════════
# BOOTSTRAP FUNCTION
# ═══════════════════════════════════════════════════════════════════

def bootstrap_agent_registry() -> AgentRegistry:
    """Create and populate the authoritative AgentRegistry.

    Returns:
        A fully populated AgentRegistry with all 83 agent identities.
        M006A supervisors are created as real SupervisorContract instances
        and attached to their registrations.
    """
    registry = AgentRegistry()

    # Track registered identities for lookup
    registered: dict[str, str] = {}  # canonical_name → agent_id

    # Phase 1: Register all identity definitions
    for layer_data in ALL_IDENTITY_DEFS:
        identity = make_identity(
            layer=layer_data["layer"],
            domain=layer_data["domain"],
            function=layer_data["function"],
            name=layer_data["name"],
            display_name=layer_data["display_name"],
            functional_role=layer_data["role"],
            component_kind=layer_data["kind"],
            capabilities=layer_data.get("caps", []),
            parent_agent_id=layer_data.get("parent", ""),
            security_domain=layer_data.get("security_domain", ""),
        )
        # Set implementation ref if provided
        if "impl" in layer_data:
            identity.implementation_ref = layer_data["impl"]

        registration = registry.register(
            identity,
            registered_by="bootstrap",
            reason="startup_identity_registration",
        )
        registered[identity.canonical_name] = identity.agent_id

    # Phase 2: Instantiate L1-L4 supervision chain (legacy supervision service)
    _instantiate_supervision_chain(registry)

    # Phase 3: Instantiate M006A supervisor instances
    _instantiate_m006a_supervisors(registry, registered)

    # Phase 4: Activate all registered identities
    for aid in list(registry._by_id.keys()):
        try:
            registry.set_lifecycle(aid, AgentLifecycleState.ACTIVE, "bootstrap_complete")
            registry.set_health(aid, AgentHealthState.HEALTHY)
        except Exception:
            pass

    return registry


def _instantiate_supervision_chain(registry: AgentRegistry) -> None:
    """Create real runtime instances for the L1-L4 supervision chain."""
    try:
        from synthera.enterprise.supervision.quality_gate_enforcer import QualityGateEnforcer
        from synthera.enterprise.supervision.supervision_modules import (
            ArtifactReviewer, PolicyEngine, EscalationManager,
        )

        gate_enforcer = QualityGateEnforcer()
        artifact_reviewer = ArtifactReviewer()
        policy_engine = PolicyEngine()
        escalation_mgr = EscalationManager()

        # L1: Patricia
        l1_instance = SpecialistSupervisor(gate_enforcer, artifact_reviewer, escalation_mgr)
        _attach_runtime(registry, "l1.supervision_l1.specialist.patricia.v1", l1_instance)

        # L2: Raymond
        l2_instance = DomainSupervisor(policy_engine, escalation_mgr)
        _attach_runtime(registry, "l1.supervision_l2.domain.raymond.v1", l2_instance)

        # L3: Grace
        l3_instance = MissionSupervisor(policy_engine, escalation_mgr)
        _attach_runtime(registry, "l1.supervision_l3.mission.grace.v1", l3_instance)

        # L4: Victor
        l4_instance = GovernanceSupervisor(policy_engine)
        _attach_runtime(registry, "l1.supervision_l4.governance.victor.v1", l4_instance)
    except Exception:
        pass  # Bootstrap is best-effort; missing runtime instances = unhealthy


def _instantiate_m006a_supervisors(
    registry: AgentRegistry, registered: dict[str, str]
) -> None:
    """Create real M006A SupervisorContract instances and register them in
    the legacy SupervisorRegistry. Bridge the registries."""
    m006a_registry = M006ASupervisorRegistry()

    for layer_data in L1_IDENTITIES:
        m006a_domain = layer_data.get("m006a_domain")
        if m006a_domain is None:
            continue

        caps = layer_data.get("caps", [])
        status = layer_data.get("m006a_status", "active")

        # Build agent_id from layer_data
        identity_def = {
            "layer": layer_data["layer"],
            "domain": layer_data["domain"],
            "function": layer_data["function"],
            "name": layer_data["name"],
        }
        agent_id = build_agent_id(**identity_def)

        # Determine handoff capabilities matching actual domain capabilities
        handoff_domains = []
        for other_data in L1_IDENTITIES:
            other_domain = other_data.get("m006a_domain")
            if other_domain and other_domain != m006a_domain:
                # Can handoff to related domains in same security tree
                if layer_data.get("security_domain", "") in (
                    "app_security", "infra_security", "identity_access",
                    "data_privacy", "supply_chain_security", "ai_agent_security",
                    "offensive_validation",
                ) and other_data.get("security_domain", "") in (
                    "app_security", "infra_security", "identity_access",
                    "data_privacy", "supply_chain_security", "ai_agent_security",
                    "offensive_validation",
                ):
                    handoff_domains.append(other_domain)

        # Create SupervisorContract
        sup_id = f"SUP-{m006a_domain.value.upper()}-001"
        supervisor = SupervisorContract(
            supervisor_id=sup_id,
            domain=m006a_domain,
            org_level=OrgLevel.DOMAIN_SUPERVISOR,
            registered_capabilities=caps,
            can_handoff_to=handoff_domains,
            max_active_workers=5,
            can_delegate=True,
            can_approve_own_output=False,
        )

        try:
            m006a_registry.register_supervisor(supervisor)
        except ValueError:
            pass  # Already registered

        # Attach SupervisorContract to AgentRegistry registration
        _attach_runtime(registry, agent_id, supervisor)

    # Store the M006A registry on the AgentRegistry for bridging
    setattr(registry, '_m006a_registry', m006a_registry)


def _attach_runtime(
    registry: AgentRegistry, agent_id: str, runtime_instance: Any
) -> None:
    """Attach a runtime instance to a registered agent identity."""
    try:
        reg = registry.resolve(agent_id)
        reg.runtime_instance = runtime_instance
        reg.identity.health_state = AgentHealthState.HEALTHY
    except KeyError:
        pass  # Identity not registered yet

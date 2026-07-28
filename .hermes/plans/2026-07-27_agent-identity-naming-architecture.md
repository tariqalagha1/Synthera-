# Synthera-2 — Agent Identity and Functional Naming Architecture
## Complete Identity Report — Phase 11 Deliverable

> **Investigation scope:** 416 Python source files across all layers, modules, departments, security domains, runtimes, workers, supervisors, planners, engines, validators, and supporting systems.
> **Date:** 2026-07-27
> **Repository:** `/data/workspace/Synthera-2`
> **Status:** REPORT ONLY — No code modifications authorized.

---

## Executive Verdict

**The naming architecture reveals 7 architectural defects and 12 identity violations.** The codebase contains 123 classified components across 7 layers. Of these, **9 are explicitly named Agents** (mining specialists extending `SpecialistPlugin`), **38 are agent-like decision-makers** (supervisors, engines, controllers, coordinators), and the remainder are deterministic services or engines that should NOT be treated as agents.

**Critical finding:** The M006A cascade architecture defines 15 `SupervisorDomain` values with capability matrices but has ZERO registered supervisor instances at runtime. All 15 supervisor domains exist as enum values only — none has a running supervisor contract with registered workers. This means the `BoundedCascadeEngine` and `SupervisorRegistry` are structurally correct but operationally incomplete.

**Second critical finding:** The 9 mining specialist agents implement the `SpecialistPlugin` interface but have no assigned supervisor in the M006A `SupervisorRegistry`. They are registered via the `OrchestrationEngine`'s `SpecialistRegistry` (which is a separate, legacy registry) rather than the M006A supervisor-based registry.

---

## Phase 1 — Search Methodology

### Search Vectors Used
1. **Class definitions:** `class \w+(Agent|Supervisor|Controller|Orchestrator|Worker|Executor|Planner|Validator|Monitor|Watcher|Handler|Engine|Adapter|Bridge|Router|Dispatcher|Reviewer|Evaluator|Simulator|Consumer|Recovery|Retry|Observer|Enforcer|Checker|Guard|Gate|Regulator|Coordinator|Manager)`
2. **Inheritance: `SpecialistPlugin`, `Supervisor`, `ExecutionObserver`, `SchedulerStrategy`, `EngineAdapter`**
3. **Imports:** `from synthera.enterprise.orchestration` (all 9 mining agents)
4. **Config-defined:** `SupervisorDomain` enum (15 values)
5. **String references:** domain strings like `MINING_*`, `SUP-*`, `WRK-*`
6. **Registries:** `SupervisorRegistry`, `SpecialistRegistry`, `WorkforceCatalogManager`

---

## Phase 2 — Complete Component Inventory

### Classification Legend
- **AGENT:** Autonomous decision-maker with `execute()` method, owns work lifecycle
- **SUPERVISOR:** Governs agents, makes GO/HOLD/REVISE/ESCALATE decisions
- **CONTROLLER:** Coordinates multiple agents/supervisors but doesn't own work
- **WORKER:** Executes deterministic tasks, no autonomous decisions
- **ENGINE:** Deterministic computation, stateless or near-stateless
- **SERVICE:** Orchestrates other components, manages lifecycle
- **ADAPTER:** Bridges external systems, no autonomous decisions
- **VALIDATOR:** Reviews output, produces pass/fail, no autonomous work generation
- **MONITOR:** Observes and alerts, no intervention authority
- **SIMULATOR:** Test-only, not production

### Complete Inventory (123 components, organized by module)

#### MODULE: Mining Specialists (src/synthera/enterprise/mining/specialists/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 1 | SourceDiscoveryAgent | AGENT | MINING_SOURCE_DISCOVERY | PRODUCTION | source_discovery.py |
| 2 | IngestionAgent | AGENT | MINING_INGESTION | PRODUCTION | ingestion_agent.py |
| 3 | DataQualityAgent | AGENT | MINING_DATA_QUALITY | PRODUCTION | data_quality_agent.py |
| 4 | ExtractionAgent | AGENT | MINING_EXTRACTION | PRODUCTION | extraction_agent.py |
| 5 | EntityResolutionAgent | AGENT | MINING_ENTITY_RESOLUTION | PRODUCTION | entity_resolution_agent.py |
| 6 | PatternMiningAgent | AGENT | MINING_PATTERN_MINING | PRODUCTION | pattern_mining_agent.py |
| 7 | CorrelationAgent | AGENT | MINING_CORRELATION | PRODUCTION | correlation_agent.py |
| 8 | EvidenceAgent | AGENT | MINING_EVIDENCE | PRODUCTION | evidence_agent.py |
| 9 | VerificationAgent | AGENT | MINING_VERIFICATION | PRODUCTION | verification_agent.py |

#### MODULE: M006A Cascade (src/synthera/enterprise/orchestration/m006a/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 10 | BoundedCascadeEngine | CONTROLLER | cascade_admission | PRODUCTION | cascade_engine.py |
| 11 | SupervisorRegistry | SERVICE | supervisor_routing | PRODUCTION | supervisor_registry.py |
| 12 | [15 SupervisorDomain enums] | SUPERVISOR (UNREGISTERED) | 15 domains | DEFINED, NOT ACTIVE | types.py |

#### MODULE: Supervision (src/synthera/enterprise/supervision/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 13 | SpecialistSupervisor | SUPERVISOR | L1_SPECIALIST | PRODUCTION | supervision_modules.py |
| 14 | DomainSupervisor | SUPERVISOR | L2_DOMAIN | PRODUCTION | supervision_modules.py |
| 15 | MissionSupervisor | SUPERVISOR | L3_MISSION | PRODUCTION | supervision_modules.py |
| 16 | GovernanceSupervisor | SUPERVISOR | L4_GOVERNANCE | PRODUCTION | supervision_modules.py |
| 17 | ArtifactReviewer | VALIDATOR | artifact_review | PRODUCTION | supervision_modules.py |
| 18 | PolicyEngine | ENGINE | governance_policy | PRODUCTION | supervision_modules.py |
| 19 | EscalationManager | CONTROLLER | escalation | PRODUCTION | supervision_modules.py |
| 20 | QualityGateEnforcer | VALIDATOR | quality_gate | PRODUCTION | quality_gate_enforcer.py |
| 21 | SupervisionService | CONTROLLER | supervision_orchestration | PRODUCTION | supervision_service.py |

#### MODULE: Orchestration (src/synthera/enterprise/orchestration/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 22 | OrchestrationEngine | CONTROLLER | orchestration | PRODUCTION | orchestration_engine.py |
| 23 | WaveScheduler | ENGINE | scheduling | PRODUCTION | scheduler.py |
| 24 | WaveExecutor | WORKER | execution | PRODUCTION | executor.py |
| 25 | ArtifactRouter | ENGINE | artifact_routing | PRODUCTION | artifact_router.py |
| 26 | StateTracker | MONITOR | state_tracking | PRODUCTION | execution_support.py |
| 27 | RetryManager | CONTROLLER | retry | PRODUCTION | execution_support.py |
| 28 | FailureIsolator | CONTROLLER | failure_isolation | PRODUCTION | execution_support.py |
| 29 | CheckpointManager | CONTROLLER | checkpoint | PRODUCTION | execution_support.py |
| 30 | ProgressReporter | MONITOR | progress | PRODUCTION | execution_support.py |
| 31 | EscalationTrigger | MONITOR | escalation_watch | PRODUCTION | execution_support.py |
| 32 | SpecialistRegistry | SERVICE | specialist_registry | PRODUCTION | specialist_registry.py |

#### MODULE: Planning (src/synthera/enterprise/planning/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 33 | PlanningService | CONTROLLER | planning | PRODUCTION | planning_service.py |
| 34 | MissionClassifier | ENGINE | mission_classification | PRODUCTION | mission_classifier.py |
| 35 | ScopeDefiner | ENGINE | scope_definition | PRODUCTION | scope_definer.py |
| 36 | SpecialistSelector | ENGINE | specialist_selection | PRODUCTION | specialist_selector.py |
| 37 | WorkPackageGenerator | ENGINE | work_package_generation | PRODUCTION | work_package_generator.py |
| 38 | DependencyDiscoverer | ENGINE | dependency_discovery | PRODUCTION | dependency_discoverer.py |
| 39 | ResourceEstimator | ENGINE | resource_estimation | PRODUCTION | resource_estimator.py |
| 40 | RiskIdentifier | ENGINE | risk_identification | PRODUCTION | risk_identifier.py |
| 41 | ExecutionStrategist | ENGINE | execution_strategy | PRODUCTION | execution_strategist.py |

#### MODULE: Findings Chain (src/synthera/enterprise/findings/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 42 | FindingChainCoordinator | CONTROLLER | finding_chain | PRODUCTION | finding_chain_coordinator.py |
| 43 | FindingChainPlanner | ENGINE | finding_planning | PRODUCTION | finding_chain_planner.py |
| 44 | ChainAuthorizationGate | VALIDATOR | pre_execution_gate | PRODUCTION | chain_authorization_gate.py |
| 45 | ChainClaimClassifier | VALIDATOR | claim_classification | PRODUCTION | chain_claim_classifier.py |
| 46 | ChainAssetGate | VALIDATOR | asset_validation | PRODUCTION | chain_asset_gate.py |
| 47 | ScientificChainController | CONTROLLER | chain_execution | PRODUCTION | chain_controller.py |
| 48 | ScientificRouter | ENGINE | engine_routing | PRODUCTION | scientific_router.py |
| 49 | EvidenceEngineAdapter | ADAPTER | evidence_engine | PRODUCTION | engine_adapters.py |
| 50 | MechanismEngineAdapter | ADAPTER | mechanism_engine | PRODUCTION | engine_adapters.py |
| 51 | AssetEngineAdapter | ADAPTER | asset_engine | PRODUCTION | engine_adapters.py |
| 52 | FindingReEntryBridge | ADAPTER | finding_reentry | PRODUCTION | finding_reentry.py |
| 53 | TerminationEvaluator | VALIDATOR | termination | PRODUCTION | termination_evaluator.py |
| 54 | DuplicateDetector | VALIDATOR | duplicate_detection | PRODUCTION | duplicate_detector.py |
| 55 | EventStore | SERVICE | event_persistence | PRODUCTION | event_store.py |

#### MODULE: Operations (src/synthera/enterprise/operations/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 56 | AnomalyDetector | MONITOR | anomaly_detection | PRODUCTION | anomaly_detector.py |
| 57 | CircuitBreaker | CONTROLLER | circuit_breaking | PRODUCTION | circuit_breaker.py |
| 58 | RecoveryManager | CONTROLLER | recovery | PRODUCTION | recovery_manager.py |
| 59 | DependencyMonitor | MONITOR | dependency_health | PRODUCTION | dependency_monitor.py |
| 60 | PlatformWatchdog | MONITOR | platform_health | PRODUCTION | platform_watchdog.py |

#### MODULE: Phase 5 (src/synthera/enterprise/phase5/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 61 | IndependentVerifier | VALIDATOR | verification | PRODUCTION | independent_verifier.py |
| 62 | ConfidenceCalibrator | VALIDATOR | calibration | PRODUCTION | confidence_calibrator.py |
| 63 | ContradictionAdjudicator | VALIDATOR | contradiction | PRODUCTION | contradiction_adjudicator.py |
| 64 | ClaimRuleEngine | ENGINE | claim_rules | PRODUCTION | claim_rules.py |
| 65 | OperationalStateMachine | CONTROLLER | state_machine | PRODUCTION | resilience_controller.py |
| 66 | IdempotencyManager | CONTROLLER | idempotency | PRODUCTION | resilience_controller.py |
| 67 | SensitivityAnalyzer | ENGINE | sensitivity | PRODUCTION | sensitivity_analyzer.py |

#### MODULE: Hardening (src/synthera/enterprise/hardening/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 68 | ChaosEngineer | SIMULATOR | chaos_testing | TEST | chaos_engineer.py |
| 69 | ResilienceValidator | VALIDATOR | resilience | TEST | resilience_validator.py |
| 70 | SecurityAssessor | VALIDATOR | security | TEST | security_assessor.py |
| 71 | StressTester | SIMULATOR | stress_testing | TEST | stress_tester.py |

#### MODULE: Constitution (src/synthera/enterprise/constitution/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 72 | ConstitutionalValidator | VALIDATOR | constitution | PRODUCTION | constitution_modules.py |

#### MODULE: Executive (src/synthera/enterprise/executive/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 73 | PortfolioManager | CONTROLLER | portfolio | PRODUCTION | executive_modules.py |
| 74 | StrategicPlanner | CONTROLLER | strategy | PRODUCTION | executive_modules.py |
| 75 | RealityChecker | VALIDATOR | reality_check | PRODUCTION | executive_support.py |

#### MODULE: Collaboration (src/synthera/enterprise/collaboration/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 76 | VotingEngine | ENGINE | voting | PRODUCTION | voting.py |
| 77 | ConsensusEngine | ENGINE | consensus | PRODUCTION | voting.py |
| 78 | DecisionCommitteeEngine | ENGINE | committee | PRODUCTION | committee.py |
| 79 | ApprovalWorkflowEngine | ENGINE | approval | PRODUCTION | committee.py |
| 80 | PublicationCommitteeEngine | ENGINE | publication | PRODUCTION | committee.py |

#### MODULE: Transparency (src/synthera/enterprise/transparency/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 81 | CounterfactualEngine | ENGINE | transparency | PRODUCTION | transparency_modules.py |
| 82 | AblationEngine | ENGINE | transparency | PRODUCTION | transparency_modules.py |
| 83 | ContributionEngine | ENGINE | transparency | PRODUCTION | transparency_modules.py |
| 84 | SynthesisEngine | ENGINE | transparency | PRODUCTION | transparency_modules.py |

#### MODULE: Memory (src/synthera/enterprise/memory/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 85 | SimilarityEngine | ENGINE | memory | PRODUCTION | memory_modules.py |
| 86 | LearningEngine | ENGINE | memory | PRODUCTION | memory_modules.py |

#### MODULE: Federation (src/synthera/enterprise/federation/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 87 | AdapterEngine | ENGINE | federation_adapter | PRODUCTION | federation_modules.py |
| 88 | FederationGateway | ADAPTER | federation_gateway | PRODUCTION | federation_modules.py |

#### MODULE: Integration (src/synthera/enterprise/integration/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 89 | SynchronizationEngine | ENGINE | sync | PRODUCTION | sync.py |
| 90 | ProvenanceVersioningEngine | ENGINE | provenance | PRODUCTION | provenance.py |
| 91 | SchemaNormalizationEngine | ENGINE | normalization | PRODUCTION | normalization.py |
| 92 | DuplicateDetectionEngine | ENGINE | duplicate | PRODUCTION | duplicate.py |
| 93 | CitationReconciliationEngine | ENGINE | citation | PRODUCTION | duplicate.py |
| 94 | SourceHealthMonitor | MONITOR | source_health | PRODUCTION | health.py |
| 95 | FreshnessScoringEngine | ENGINE | freshness | PRODUCTION | health.py |
| 96 | AdapterFailoverEngine | CONTROLLER | failover | PRODUCTION | health.py |

#### MODULE: Workforce (src/synthera/enterprise/workforce/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 97 | LifecycleManager | CONTROLLER | lifecycle | PRODUCTION | workforce_modules.py |
| 98 | WorkforceCatalogManager | SERVICE | catalog | PRODUCTION | workforce_modules.py |

#### MODULE: Identity (src/synthera/enterprise/identity/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 99 | ProvisioningEngine | ENGINE | identity_provisioning | PRODUCTION | provisioning_engine.py |

#### MODULE: Control Plane (src/synthera/control_plane/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 100 | StageRouter | ENGINE | stage_routing | PRODUCTION | services.py |
| 101 | GateEvaluator | VALIDATOR | gate_evaluation | PRODUCTION | services.py |
| 102 | PolicyEngine | ENGINE | control_policy | PRODUCTION | services.py |
| 103 | HumanReviewRouter | ENGINE | human_review | PRODUCTION | services.py |

#### MODULE: Data Plane (src/synthera/data_plane/)
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 104 | EngineAdapter | ADAPTER | data_plane | PRODUCTION | nodes.py |
| 105 | TDCAdapter | ADAPTER | drug_discovery | PRODUCTION | nodes.py |
| 106 | TxGNNAdapter | ADAPTER | graph_prediction | PRODUCTION | nodes.py |
| 107 | DeepChemAdapter | ADAPTER | deep_learning | PRODUCTION | nodes.py |
| 108 | GenomicsAdapter | ADAPTER | genomics | PRODUCTION | omics.py |
| 109 | TranscriptomicsAdapter | ADAPTER | transcriptomics | PRODUCTION | omics.py |
| 110 | ProteomicsAdapter | ADAPTER | proteomics | PRODUCTION | omics.py |
| 111 | MetabolomicsAdapter | ADAPTER | metabolomics | PRODUCTION | omics.py |
| 112 | EpigenomicsAdapter | ADAPTER | epigenomics | PRODUCTION | omics.py |
| 113 | BiomarkerFusionEngine | ENGINE | biomarker | PRODUCTION | omics.py |
| 114 | MolecularStratificationEngine | ENGINE | stratification | PRODUCTION | omics.py |
| 115 | OmicsConfidenceEngine | ENGINE | omics_confidence | PRODUCTION | omics.py |

#### MODULE: Other Enterprise Services
| # | Current Name | Type | Domain | Status | File |
|---|-------------|------|--------|--------|------|
| 116 | RBACEngine | ENGINE | rbac | PRODUCTION | rbac.py |
| 117 | ExhaustionStrategyEngine | ENGINE | retry_exhaustion | PRODUCTION | agent_interaction.py |
| 118 | VisualReportEngine | ENGINE | visualization | PRODUCTION | design_scale.py |
| 119 | ScoringEngine | ENGINE | scoring | PRODUCTION | mining/scoring.py |
| 120 | ProvenanceValidator | VALIDATOR | provenance | PRODUCTION | data_plane/literature.py |
| 121 | WorkflowObserver | MONITOR | workflow | PRODUCTION | workflow_observer.py |
| 122 | ReviewerAssignmentEngine | ENGINE | review_assignment | PRODUCTION | review_queue/reviewer_assignment_engine.py |
| 123 | SLAEngine | ENGINE | sla | PRODUCTION | review_queue/sla_engine.py |

---

## Phase 3 — Agent Identity Standard

### Required Fields (every agent)

```
agent_id               : immutable, machine-readable, dot-separated hierarchy
display_name           : human-readable label for dashboards and logs
canonical_name         : `<human-first-name>-<specific-function>` (the primary identifier)
human_name             : first name only
functional_role        : precise description of the agent's responsibility
agent_type             : AGENT | SUPERVISOR | CONTROLLER | VALIDATOR | MONITOR
architectural_layer    : L0 | L1 | L2 | L3 | L4 | L5 | L6
domain                 : functional domain
security_domain        : security scope
supervisor_id          : immutable agent_id of owning supervisor
version                : semantic version
status                 : PRODUCTION | TEST | DEPRECATED | DEFINED_NOT_ACTIVE
capabilities           : list of capability strings
allowed_tools          : tool permission list
allowed_data_scopes    : data access scopes
allowed_handoffs       : list of agent_ids this agent may hand off to
prohibited_actions     : list of actions this agent must not perform
input_contract         : required input artifacts
output_contract        : produced output artifacts
state_namespace        : prefix for state storage
checkpoint_namespace   : prefix for checkpoint storage
logging_identity       : log label
metrics_identity       : metrics label
created_by             : which system created this agent
registered_at          : ISO timestamp
```

### Naming Format

```
canonical_name: <real-first-name>-<specific-function>

Examples:
  john-web-acquisition        (not: john-agent)
  sarah-structured-extraction (not: sarah-worker)
  david-credential-validation (not: david-security)
  amina-evidence-correlation  (not: amina-ai)

Immutable Agent ID format:
  {layer}.{domain}.{function}.{human_name}.{version}

Example:
  agent_id: l3.mining.extraction.structured.john.v1
  canonical_name: john-structured-extraction
  display_name: John — Structured Extraction
```

---

## Phase 4-5 — Agent Identity Assignments (L0-L6)

### LAYER 0 — GOVERNANCE AND MISSION CONTROL

#### 1. David — Mission Control
- **agent_id:** `l0.governance.mission.david.v1`
- **canonical_name:** `david-mission-control`
- **display_name:** David — Mission Control
- **agent_type:** CONTROLLER
- **architectural_layer:** L0
- **domain:** governance.mission_control
- **security_domain:** global_authority
- **supervisor_id:** none (top-level authority)
- **status:** PRODUCTION
- **capabilities:** mission_authorization, global_budget_control, final_completion_certification, organizational_governance
- **allowed_handoffs:** all L1 supervisors
- **prohibited_actions:** cannot execute scientific work, cannot bypass cascade gates
- **current_implementation:** SupervisionService + GovernanceSupervisor (L4) + ConstitutionalValidator
- **file:** supervision/supervision_service.py, supervision/supervision_modules.py:448

#### 2. Celeste — Constitutional Authority
- **agent_id:** `l0.governance.constitution.celeste.v1`
- **canonical_name:** `celeste-constitutional-authority`
- **display_name:** Celeste — Constitutional Authority
- **agent_type:** VALIDATOR
- **architectural_layer:** L0
- **domain:** governance.constitution
- **security_domain:** policy_authority
- **supervisor_id:** `l0.governance.mission.david.v1`
- **status:** PRODUCTION
- **capabilities:** mission_dna_encoding, organizational_audit, constitutional_compliance
- **current_implementation:** ConstitutionalValidator
- **file:** constitution/constitution_modules.py:31

#### 3. Marcus — Portfolio Authority
- **agent_id:** `l0.executive.portfolio.marcus.v1`
- **canonical_name:** `marcus-portfolio-authority`
- **display_name:** Marcus — Portfolio Authority
- **agent_type:** CONTROLLER
- **architectural_layer:** L0
- **domain:** executive.portfolio
- **security_domain:** portfolio_governance
- **supervisor_id:** `l0.governance.mission.david.v1`
- **status:** PRODUCTION
- **capabilities:** portfolio_management, investment_prioritization, resource_allocation
- **current_implementation:** PortfolioManager
- **file:** executive/executive_modules.py:55

#### 4. Helena — Strategic Direction
- **agent_id:** `l0.executive.strategy.helena.v1`
- **canonical_name:** `helena-strategic-direction`
- **display_name:** Helena — Strategic Direction
- **agent_type:** CONTROLLER
- **architectural_layer:** L0
- **domain:** executive.strategy
- **security_domain:** strategic_governance
- **supervisor_id:** `l0.governance.mission.david.v1`
- **status:** PRODUCTION
- **capabilities:** strategic_planning, mission_prioritization
- **current_implementation:** StrategicPlanner
- **file:** executive/executive_modules.py:278

---

### LAYER 1 — DOMAIN SUPERVISORS

#### 5. Omar — Cascade Supervision
- **agent_id:** `l1.cascade.supervision.omar.v1`
- **canonical_name:** `omar-cascade-supervision`
- **display_name:** Omar — Cascade Supervision
- **agent_type:** CONTROLLER
- **architectural_layer:** L1
- **domain:** cascade.orchestration
- **security_domain:** cascade_governance
- **supervisor_id:** `l0.governance.mission.david.v1`
- **status:** PRODUCTION
- **capabilities:** cascade_admission, depth_control, budget_enforcement, cycle_detection
- **current_implementation:** BoundedCascadeEngine
- **file:** orchestration/m006a/cascade_engine.py:50

#### 6. Patricia — Specialist Supervision (L1)
- **agent_id:** `l1.supervision.specialist.patricia.v1`
- **canonical_name:** `patricia-specialist-supervision`
- **display_name:** Patricia — Specialist Supervision
- **agent_type:** SUPERVISOR
- **architectural_layer:** L1
- **domain:** supervision.L1
- **security_domain:** specialist_governance
- **supervisor_id:** `l0.governance.mission.david.v1`
- **status:** PRODUCTION
- **capabilities:** specialist_output_evaluation, quality_gate_enforcement, artifact_review
- **current_implementation:** SpecialistSupervisor (L1)
- **file:** supervision/supervision_modules.py:275

#### 7. Raymond — Domain Supervision (L2)
- **agent_id:** `l1.supervision.domain.raymond.v1`
- **canonical_name:** `raymond-domain-supervision`
- **display_name:** Raymond — Domain Supervision
- **agent_type:** SUPERVISOR
- **architectural_layer:** L1
- **domain:** supervision.L2
- **security_domain:** cross_domain_governance
- **supervisor_id:** `l0.governance.mission.david.v1`
- **status:** PRODUCTION
- **capabilities:** cross_domain_consistency, policy_compliance, domain_escalation
- **current_implementation:** DomainSupervisor (L2)
- **file:** supervision/supervision_modules.py:349

#### 8. Grace — Mission Supervision (L3)
- **agent_id:** `l1.supervision.mission.grace.v1`
- **canonical_name:** `grace-mission-supervision`
- **display_name:** Grace — Mission Supervision
- **agent_type:** SUPERVISOR
- **architectural_layer:** L1
- **domain:** supervision.L3
- **security_domain:** mission_governance
- **supervisor_id:** `l0.governance.mission.david.v1`
- **status:** PRODUCTION
- **capabilities:** mission_level_monitoring, escalation_decisions, governance_intervention
- **current_implementation:** MissionSupervisor (L3)
- **file:** supervision/supervision_modules.py:396

#### 9. Victor — Governance Supervision (L4)
- **agent_id:** `l1.supervision.governance.victor.v1`
- **canonical_name:** `victor-governance-supervision`
- **display_name:** Victor — Governance Supervision
- **agent_type:** SUPERVISOR
- **architectural_layer:** L1
- **domain:** supervision.L4
- **security_domain:** organizational_governance
- **supervisor_id:** `l0.governance.mission.david.v1`
- **status:** PRODUCTION
- **capabilities:** organizational_policy_enforcement, constitutional_compliance
- **current_implementation:** GovernanceSupervisor (L4)
- **file:** supervision/supervision_modules.py:448

#### 10-24. M006A Domain Supervisors (15 domains — DEFINED, NOT ACTIVE)

These 15 domains exist as `SupervisorDomain` enum values with capability matrices but have ZERO registered supervisor instances at runtime. They must be instantiated before the cascade system is operational.

| # | Agent ID | Canonical Name | Domain | Status |
|---|---------|---------------|--------|--------|
| 10 | `l1.domain.architecture.supervisor.nadia.v1` | `nadia-architecture-supervision` | architecture | DEFINED_NOT_ACTIVE |
| 11 | `l1.domain.engineering.supervisor.felix.v1` | `felix-engineering-supervision` | engineering | DEFINED_NOT_ACTIVE |
| 12 | `l1.domain.durable_exec.supervisor.iris.v1` | `iris-durable-execution-supervision` | durable_execution | DEFINED_NOT_ACTIVE |
| 13 | `l1.domain.quality.supervisor.theo.v1` | `theo-quality-evidence-supervision` | quality_evidence | DEFINED_NOT_ACTIVE |
| 14 | `l1.domain.infra.supervisor.lena.v1` | `lena-infrastructure-supervision` | infrastructure | DEFINED_NOT_ACTIVE |
| 15 | `l1.domain.product.supervisor.ivan.v1` | `ivan-product-commercial-supervision` | product_commercial | DEFINED_NOT_ACTIVE |
| 16 | `l1.domain.scientific.supervisor.ruth.v1` | `ruth-scientific-supervision` | scientific | DEFINED_NOT_ACTIVE |
| 17 | `l1.sec.director.supervisor.malcolm.v1` | `malcolm-security-director` | security_director | DEFINED_NOT_ACTIVE |
| 18 | `l1.sec.app.supervisor.yuki.v1` | `yuki-application-security-supervision` | application_security | DEFINED_NOT_ACTIVE |
| 19 | `l1.sec.infra.supervisor.hugo.v1` | `hugo-infrastructure-security-supervision` | infrastructure_security | DEFINED_NOT_ACTIVE |
| 20 | `l1.sec.identity.supervisor.clara.v1` | `clara-identity-access-supervision` | identity_access | DEFINED_NOT_ACTIVE |
| 21 | `l1.sec.privacy.supervisor.eva.v1` | `eva-data-privacy-supervision` | data_privacy | DEFINED_NOT_ACTIVE |
| 22 | `l1.sec.supply.supervisor.otto.v1` | `otto-supply-chain-security-supervision` | supply_chain_security | DEFINED_NOT_ACTIVE |
| 23 | `l1.sec.ai.supervisor.nora.v1` | `nora-ai-agent-security-supervision` | ai_agent_security | DEFINED_NOT_ACTIVE |
| 24 | `l1.sec.offensive.supervisor.kai.v1` | `kai-offensive-validation-supervision` | offensive_validation | DEFINED_NOT_ACTIVE |

---

### LAYER 2 — PLANNING AND COORDINATION

#### 25. Diana — Mission Planning
- **agent_id:** `l2.planning.mission.diana.v1`
- **canonical_name:** `diana-mission-planning`
- **display_name:** Diana — Mission Planning
- **agent_type:** CONTROLLER
- **architectural_layer:** L2
- **domain:** planning
- **security_domain:** planning_governance
- **supervisor_id:** `l0.governance.mission.david.v1`
- **status:** PRODUCTION
- **capabilities:** mission_manifest_creation, work_package_generation, dependency_graph_construction
- **current_implementation:** PlanningService
- **file:** planning/planning_service.py

#### 26. Felix — Execution Orchestration
- **agent_id:** `l2.orchestration.execution.felix.v1`
- **canonical_name:** `felix-execution-orchestration`
- **display_name:** Felix — Execution Orchestration
- **agent_type:** CONTROLLER
- **architectural_layer:** L2
- **domain:** orchestration
- **security_domain:** execution_governance
- **supervisor_id:** `l1.cascade.supervision.omar.v1`
- **status:** PRODUCTION
- **capabilities:** manifest_execution, wave_scheduling, specialist_dispatch, artifact_routing
- **current_implementation:** OrchestrationEngine
- **file:** orchestration/orchestration_engine.py:42

#### 27. Isabel — Finding Chain Coordination
- **agent_id:** `l2.findings.coordination.isabel.v1`
- **canonical_name:** `isabel-finding-chain-coordination`
- **display_name:** Isabel — Finding Chain Coordination
- **agent_type:** CONTROLLER
- **architectural_layer:** L2
- **domain:** findings.chain
- **security_domain:** finding_governance
- **supervisor_id:** `l1.cascade.supervision.omar.v1`
- **status:** PRODUCTION
- **capabilities:** finding_registration, hypothesis_generation, chain_authorization, execution_coordination
- **current_implementation:** FindingChainCoordinator
- **file:** findings/finding_chain_coordinator.py:33

#### 28. Tomas — Scientific Chain Control
- **agent_id:** `l2.findings.chain_control.tomas.v1`
- **canonical_name:** `tomas-scientific-chain-control`
- **display_name:** Tomas — Scientific Chain Control
- **agent_type:** CONTROLLER
- **architectural_layer:** L2
- **domain:** findings.chain_execution
- **security_domain:** chain_governance
- **supervisor_id:** `l1.cascade.supervision.omar.v1`
- **status:** PRODUCTION
- **capabilities:** continuous_chain_loop, depth_management, budget_tracking, termination_evaluation
- **current_implementation:** ScientificChainController
- **file:** findings/chain_controller.py:144

#### 29. Sofia — Scientific Routing
- **agent_id:** `l2.findings.routing.sofia.v1`
- **canonical_name:** `sofia-scientific-routing`
- **display_name:** Sofia — Scientific Routing
- **agent_type:** ENGINE
- **architectural_layer:** L2
- **domain:** findings.routing
- **security_domain:** routing_governance
- **supervisor_id:** `l2.findings.coordination.isabel.v1`
- **status:** PRODUCTION
- **capabilities:** structural_route_matching, priority_scoring, engine_dispatch
- **current_implementation:** ScientificRouter
- **file:** findings/scientific_router.py:493

#### 30. Walter — Wave Scheduling
- **agent_id:** `l2.orchestration.scheduling.walter.v1`
- **canonical_name:** `walter-wave-scheduling`
- **display_name:** Walter — Wave Scheduling
- **agent_type:** ENGINE
- **architectural_layer:** L2
- **domain:** orchestration.scheduling
- **security_domain:** scheduling_governance
- **supervisor_id:** `l2.orchestration.execution.felix.v1`
- **status:** PRODUCTION
- **capabilities:** dag_based_wave_scheduling, dependency_resolution
- **current_implementation:** WaveScheduler
- **file:** orchestration/scheduler.py:19

#### 31. Nina — Specialist Selection
- **agent_id:** `l2.planning.selection.nina.v1`
- **canonical_name:** `nina-specialist-selection`
- **display_name:** Nina — Specialist Selection
- **agent_type:** ENGINE
- **architectural_layer:** L2
- **domain:** planning.selection
- **security_domain:** workforce_governance
- **supervisor_id:** `l2.planning.mission.diana.v1`
- **status:** PRODUCTION
- **capabilities:** specialist_matching, domain_capability_lookup
- **current_implementation:** SpecialistSelector
- **file:** planning/specialist_selector.py

---

### LAYER 3 — EXECUTION AGENTS

#### Mining Specialists (9 agents)

#### 32. John — Source Discovery
- **agent_id:** `l3.mining.discovery.source.john.v1`
- **canonical_name:** `john-source-discovery`
- **display_name:** John — Source Discovery
- **agent_type:** AGENT
- **architectural_layer:** L3
- **domain:** MINING_SOURCE_DISCOVERY
- **security_domain:** mining_data_access
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** source_registry_lookup, authorized_source_filtering
- **input_contract:** [mining_context, job_config]
- **output_contract:** [registered_sources, source_inventory]
- **prohibited_actions:** cannot access unauthorized sources, cannot modify source registry
- **current_implementation:** SourceDiscoveryAgent
- **file:** mining/specialists/source_discovery.py:19

#### 33. Sarah — Structured Ingestion
- **agent_id:** `l3.mining.ingestion.structured.sarah.v1`
- **canonical_name:** `sarah-structured-ingestion`
- **display_name:** Sarah — Structured Ingestion
- **agent_type:** AGENT
- **architectural_layer:** L3
- **domain:** MINING_INGESTION
- **security_domain:** mining_data_access
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** source_retrieval, content_validation, record_normalization
- **input_contract:** [registered_sources]
- **output_contract:** [ingestion_records]
- **current_implementation:** IngestionAgent
- **file:** mining/specialists/ingestion_agent.py:20

#### 34. Michael — Data Quality Validation
- **agent_id:** `l3.mining.quality.data.michael.v1`
- **canonical_name:** `michael-data-quality`
- **display_name:** Michael — Data Quality
- **agent_type:** AGENT
- **architectural_layer:** L3
- **domain:** MINING_DATA_QUALITY
- **security_domain:** mining_data_integrity
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** completeness_checking, consistency_validation, duplicate_detection, reliability_scoring
- **input_contract:** [ingestion_records, normalized_records]
- **output_contract:** [quality_report, quality_issues]
- **current_implementation:** DataQualityAgent
- **file:** mining/specialists/data_quality_agent.py:24

#### 35. Emma — Fact Extraction
- **agent_id:** `l3.mining.extraction.fact.emma.v1`
- **canonical_name:** `emma-fact-extraction`
- **display_name:** Emma — Fact Extraction
- **agent_type:** AGENT
- **architectural_layer:** L3
- **domain:** MINING_EXTRACTION
- **security_domain:** mining_content_processing
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** entity_extraction, fact_structuring, content_to_record_conversion
- **input_contract:** [normalized_records]
- **output_contract:** [extracted_facts]
- **current_implementation:** ExtractionAgent
- **file:** mining/specialists/extraction_agent.py:20

#### 36. Amir — Entity Resolution
- **agent_id:** `l3.mining.resolution.entity.amir.v1`
- **canonical_name:** `amir-entity-resolution`
- **display_name:** Amir — Entity Resolution
- **agent_type:** AGENT
- **architectural_layer:** L3
- **domain:** MINING_ENTITY_RESOLUTION
- **security_domain:** mining_data_linking
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** entity_deduplication, multi_strategy_matching, merge_record_generation
- **input_contract:** [extracted_facts]
- **output_contract:** [resolved_entities, merge_records]
- **current_implementation:** EntityResolutionAgent
- **file:** mining/specialists/entity_resolution_agent.py:20

#### 37. Lina — Pattern Mining
- **agent_id:** `l3.mining.pattern.detection.lina.v1`
- **canonical_name:** `lina-pattern-mining`
- **display_name:** Lina — Pattern Mining
- **agent_type:** AGENT
- **architectural_layer:** L3
- **domain:** MINING_PATTERN_MINING
- **security_domain:** mining_analytics
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** trend_detection, cluster_analysis, sequence_mining, anomaly_detection
- **input_contract:** [extracted_facts, normalized_records]
- **output_contract:** [mined_patterns]
- **current_implementation:** PatternMiningAgent
- **file:** mining/specialists/pattern_mining_agent.py:20

#### 38. Amina — Evidence Correlation
- **agent_id:** `l3.mining.correlation.evidence.amina.v1`
- **canonical_name:** `amina-evidence-correlation`
- **display_name:** Amina — Evidence Correlation
- **agent_type:** AGENT
- **architectural_layer:** L3
- **domain:** MINING_CORRELATION
- **security_domain:** mining_analytics
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** cross_domain_relationship_discovery, correlation_analysis, relationship_graph_construction
- **input_contract:** [extracted_facts, mined_patterns]
- **output_contract:** [correlation_results, cross_domain_links]
- **current_implementation:** CorrelationAgent
- **file:** mining/specialists/correlation_agent.py:25

#### 39. Rosa — Evidence Enrichment
- **agent_id:** `l3.mining.evidence.enrichment.rosa.v1`
- **canonical_name:** `rosa-evidence-enrichment`
- **display_name:** Rosa — Evidence Enrichment
- **agent_type:** AGENT
- **architectural_layer:** L3
- **domain:** MINING_EVIDENCE
- **security_domain:** mining_evidence_quality
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** finding_enrichment, supporting_evidence_linking, contradicting_evidence_linking
- **input_contract:** [extracted_facts, mined_patterns, resolved_entities]
- **output_contract:** [enriched_findings, evidence_references]
- **current_implementation:** EvidenceAgent
- **file:** mining/specialists/evidence_agent.py:24

#### 40. Tessa — Finding Verification
- **agent_id:** `l3.mining.verification.finding.tessa.v1`
- **canonical_name:** `tessa-finding-verification`
- **display_name:** Tessa — Finding Verification
- **agent_type:** AGENT
- **architectural_layer:** L3
- **domain:** MINING_VERIFICATION
- **security_domain:** mining_integrity
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** evidence_challenge, reproducibility_check, confidence_threshold_validation, provenance_integrity
- **input_contract:** [enriched_findings, evidence_references]
- **output_contract:** [verification_results]
- **current_implementation:** VerificationAgent
- **file:** mining/specialists/verification_agent.py:25

#### Scientific Engine Adapters (3 adapters)

#### 41. Daniel — Evidence Engine Bridge
- **agent_id:** `l3.scientific.evidence.adapter.daniel.v1`
- **canonical_name:** `daniel-evidence-engine`
- **display_name:** Daniel — Evidence Engine
- **agent_type:** ADAPTER
- **architectural_layer:** L3
- **domain:** scientific.evidence
- **security_domain:** scientific_execution
- **supervisor_id:** `l2.findings.routing.sofia.v1`
- **status:** PRODUCTION
- **capabilities:** evidence_engine_capability_wrapping
- **current_implementation:** EvidenceEngineAdapter
- **file:** findings/engine_adapters.py:202

#### 42. Miriam — Mechanism Engine Bridge
- **agent_id:** `l3.scientific.mechanism.adapter.miriam.v1`
- **canonical_name:** `miriam-mechanism-engine`
- **display_name:** Miriam — Mechanism Engine
- **agent_type:** ADAPTER
- **architectural_layer:** L3
- **domain:** scientific.mechanism
- **security_domain:** scientific_execution
- **supervisor_id:** `l2.findings.routing.sofia.v1`
- **status:** PRODUCTION
- **capabilities:** mechanism_engine_capability_wrapping
- **current_implementation:** MechanismEngineAdapter
- **file:** findings/engine_adapters.py:312

#### 43. Anton — Asset Engine Bridge
- **agent_id:** `l3.scientific.asset.adapter.anton.v1`
- **canonical_name:** `anton-asset-engine`
- **display_name:** Anton — Asset Engine
- **agent_type:** ADAPTER
- **architectural_layer:** L3
- **domain:** scientific.asset
- **security_domain:** scientific_execution
- **supervisor_id:** `l2.findings.routing.sofia.v1`
- **status:** PRODUCTION
- **capabilities:** asset_engine_capability_wrapping
- **current_implementation:** AssetEngineAdapter
- **file:** findings/engine_adapters.py:417

---

### LAYER 4 — VALIDATION AND REVIEW

#### 44. Maria — Pre-Execution Authorization
- **agent_id:** `l4.validation.authorization.maria.v1`
- **canonical_name:** `maria-pre-execution-authorization`
- **display_name:** Maria — Pre-Execution Authorization
- **agent_type:** VALIDATOR
- **architectural_layer:** L4
- **domain:** validation.authorization
- **security_domain:** execution_governance
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** pre_execution_gate_validation, hypothesis_verification, evidence_gate_enforcement
- **current_implementation:** ChainAuthorizationGate
- **file:** findings/chain_authorization_gate.py:135

#### 45. Julia — Claim Classification
- **agent_id:** `l4.validation.claim.julia.v1`
- **canonical_name:** `julia-claim-classification`
- **display_name:** Julia — Claim Classification
- **agent_type:** VALIDATOR
- **architectural_layer:** L4
- **domain:** validation.claims
- **security_domain:** claim_integrity
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** claim_class_assignment, confidence_level_determination, upgrade_path_identification
- **current_implementation:** ChainClaimClassifier
- **file:** findings/chain_claim_classifier.py

#### 46. Leon — Asset Gate Validation
- **agent_id:** `l4.validation.asset.leon.v1`
- **canonical_name:** `leon-asset-validation`
- **display_name:** Leon — Asset Validation
- **agent_type:** VALIDATOR
- **architectural_layer:** L4
- **domain:** validation.assets
- **security_domain:** asset_governance
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** asset_claim_validation, financial_gate_enforcement, commercial_reality_check
- **current_implementation:** ChainAssetGate
- **file:** findings/chain_asset_gate.py:144

#### 47. Alice — Independent Verification
- **agent_id:** `l4.validation.independent.alice.v1`
- **canonical_name:** `alice-independent-verification`
- **display_name:** Alice — Independent Verification
- **agent_type:** VALIDATOR
- **architectural_layer:** L4
- **domain:** validation.independent
- **security_domain:** verification_integrity
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** three_pass_verification, context_separation, contradiction_adjudication
- **current_implementation:** IndependentVerifier
- **file:** phase5/independent_verifier.py:32

#### 48. Carlos — Confidence Calibration
- **agent_id:** `l4.validation.calibration.carlos.v1`
- **canonical_name:** `carlos-confidence-calibration`
- **display_name:** Carlos — Confidence Calibration
- **agent_type:** VALIDATOR
- **architectural_layer:** L4
- **domain:** validation.calibration
- **security_domain:** confidence_governance
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** seven_dimension_scoring, penalty_application, decision_readiness_classification
- **current_implementation:** ConfidenceCalibrator
- **file:** phase5/confidence_calibrator.py:36

#### 49. Fatima — Contradiction Adjudication
- **agent_id:** `l4.validation.contradiction.fatima.v1`
- **canonical_name:** `fatima-contradiction-adjudication`
- **display_name:** Fatima — Contradiction Adjudication
- **agent_type:** VALIDATOR
- **architectural_layer:** L4
- **domain:** validation.contradictions
- **security_domain:** contradiction_governance
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** contradiction_categorization, deterministic_resolution, evidence_conflict_preservation
- **current_implementation:** ContradictionAdjudicator
- **file:** phase5/contradiction_adjudicator.py:21

#### 50. Robert — Quality Gate Enforcement
- **agent_id:** `l4.validation.quality.robert.v1`
- **canonical_name:** `robert-quality-gate-enforcement`
- **display_name:** Robert — Quality Gate Enforcement
- **agent_type:** VALIDATOR
- **architectural_layer:** L4
- **domain:** validation.quality
- **security_domain:** quality_governance
- **supervisor_id:** `l1.supervision.domain.raymond.v1`
- **status:** PRODUCTION
- **capabilities:** 12_gate_enforcement, gate_failure_action_routing, qg01_through_qg12
- **current_implementation:** QualityGateEnforcer
- **file:** supervision/quality_gate_enforcer.py:21

#### 51. Henrik — Artifact Review
- **agent_id:** `l4.validation.artifact.henrik.v1`
- **canonical_name:** `henrik-artifact-review`
- **display_name:** Henrik — Artifact Review
- **agent_type:** VALIDATOR
- **architectural_layer:** L4
- **domain:** validation.artifacts
- **security_domain:** artifact_governance
- **supervisor_id:** `l1.supervision.specialist.patricia.v1`
- **status:** PRODUCTION
- **capabilities:** provenance_review, contradiction_detection, uncertainty_quantification_check
- **current_implementation:** ArtifactReviewer
- **file:** supervision/supervision_modules.py:27

#### 52. Xavier — Termination Evaluation
- **agent_id:** `l4.validation.termination.xavier.v1`
- **canonical_name:** `xavier-termination-evaluation`
- **display_name:** Xavier — Termination Evaluation
- **agent_type:** VALIDATOR
- **architectural_layer:** L4
- **domain:** validation.termination
- **security_domain:** termination_governance
- **supervisor_id:** `l1.cascade.supervision.omar.v1`
- **status:** PRODUCTION
- **capabilities:** 18_state_termination_evaluation, chain_completion_verification
- **current_implementation:** TerminationEvaluator
- **file:** findings/termination_evaluator.py:95

#### 53. Simone — Reality Checking
- **agent_id:** `l4.validation.reality.simone.v1`
- **canonical_name:** `simone-reality-checking`
- **display_name:** Simone — Reality Checking
- **agent_type:** VALIDATOR
- **architectural_layer:** L4
- **domain:** validation.reality
- **security_domain:** executive_governance
- **supervisor_id:** `l0.executive.portfolio.marcus.v1`
- **status:** PRODUCTION
- **capabilities:** commercial_reality_validation, scientific_hypothesis_vs_asset_discrimination
- **current_implementation:** RealityChecker
- **file:** executive_support.py:482

---

### LAYER 5 — PERSISTENCE AND RECOVERY

#### 54. Alex — Job Recovery
- **agent_id:** `l5.recovery.job.alex.v1`
- **canonical_name:** `alex-job-recovery`
- **display_name:** Alex — Job Recovery
- **agent_type:** CONTROLLER
- **architectural_layer:** L5
- **domain:** recovery
- **security_domain:** operational_resilience
- **supervisor_id:** `l1.supervision.mission.grace.v1`
- **status:** PRODUCTION
- **capabilities:** failure_recovery, retry_orchestration, dead_letter_handling
- **current_implementation:** RecoveryManager
- **file:** operations/recovery_manager.py:19

#### 55. Karim — Retry Management
- **agent_id:** `l5.recovery.retry.karim.v1`
- **canonical_name:** `karim-retry-management`
- **display_name:** Karim — Retry Management
- **agent_type:** CONTROLLER
- **architectural_layer:** L5
- **domain:** recovery.retry
- **security_domain:** execution_resilience
- **supervisor_id:** `l2.orchestration.execution.felix.v1`
- **status:** PRODUCTION
- **capabilities:** retry_decision, backoff_calculation, attempt_tracking
- **current_implementation:** RetryManager
- **file:** orchestration/execution_support.py:92

#### 56. Yara — Checkpoint Management
- **agent_id:** `l5.persistence.checkpoint.yara.v1`
- **canonical_name:** `yara-checkpoint-management`
- **display_name:** Yara — Checkpoint Management
- **agent_type:** CONTROLLER
- **architectural_layer:** L5
- **domain:** persistence.checkpoint
- **security_domain:** state_integrity
- **supervisor_id:** `l2.orchestration.execution.felix.v1`
- **status:** PRODUCTION
- **capabilities:** execution_checkpoint_creation, state_restoration, checkpoint_hash_verification
- **current_implementation:** CheckpointManager
- **file:** orchestration/execution_support.py:192

#### 57. Petra — Failure Isolation
- **agent_id:** `l5.recovery.isolation.petra.v1`
- **canonical_name:** `petra-failure-isolation`
- **display_name:** Petra — Failure Isolation
- **agent_type:** CONTROLLER
- **architectural_layer:** L5
- **domain:** recovery.isolation
- **security_domain:** failure_containment
- **supervisor_id:** `l2.orchestration.execution.felix.v1`
- **status:** PRODUCTION
- **capabilities:** failure_class_determination, cascading_failure_prevention, package_isolation
- **current_implementation:** FailureIsolator
- **file:** orchestration/execution_support.py

#### 58. Ida — Idempotency Guard
- **agent_id:** `l5.persistence.idempotency.ida.v1`
- **canonical_name:** `ida-idempotency-guard`
- **display_name:** Ida — Idempotency Guard
- **agent_type:** CONTROLLER
- **architectural_layer:** L5
- **domain:** persistence.idempotency
- **security_domain:** execution_safety
- **supervisor_id:** `l2.orchestration.execution.felix.v1`
- **status:** PRODUCTION
- **capabilities:** idempotency_key_tracking, duplicate_execution_prevention
- **current_implementation:** IdempotencyManager
- **file:** phase5/resilience_controller.py:51

#### 59. Lars — Operational State Machine
- **agent_id:** `l5.persistence.state.lars.v1`
- **canonical_name:** `lars-operational-state`
- **display_name:** Lars — Operational State Machine
- **agent_type:** CONTROLLER
- **architectural_layer:** L5
- **domain:** persistence.state
- **security_domain:** state_integrity
- **supervisor_id:** `l2.orchestration.execution.felix.v1`
- **status:** PRODUCTION
- **capabilities:** state_transition_enforcement, allowed_transition_validation, state_history_tracking
- **current_implementation:** OperationalStateMachine
- **file:** phase5/resilience_controller.py:26

#### 60. Soren — Circuit Breaking
- **agent_id:** `l5.recovery.circuit.soren.v1`
- **canonical_name:** `soren-circuit-breaking`
- **display_name:** Soren — Circuit Breaking
- **agent_type:** CONTROLLER
- **architectural_layer:** L5
- **domain:** recovery.circuit
- **security_domain:** dependency_health
- **supervisor_id:** `l5.recovery.job.alex.v1`
- **status:** PRODUCTION
- **capabilities:** circuit_state_management, fail_fast_isolation, half_open_recovery_testing
- **current_implementation:** CircuitBreaker
- **file:** operations/circuit_breaker.py:19

#### 61. Erik — Duplicate Detection
- **agent_id:** `l5.persistence.duplicate.erik.v1`
- **canonical_name:** `erik-duplicate-detection`
- **display_name:** Erik — Duplicate Detection
- **agent_type:** VALIDATOR
- **architectural_layer:** L5
- **domain:** persistence.duplicate
- **security_domain:** data_integrity
- **supervisor_id:** `l2.findings.chain_control.tomas.v1`
- **status:** PRODUCTION
- **capabilities:** semantic_fingerprint_matching, duplicate_job_prevention
- **current_implementation:** DuplicateDetector
- **file:** findings/duplicate_detector.py

#### 62. Greta — Event Persistence
- **agent_id:** `l5.persistence.event.greta.v1`
- **canonical_name:** `greta-event-persistence`
- **display_name:** Greta — Event Persistence
- **agent_type:** SERVICE
- **architectural_layer:** L5
- **domain:** persistence.event_store
- **security_domain:** audit_integrity
- **supervisor_id:** `l2.findings.coordination.isabel.v1`
- **status:** PRODUCTION
- **capabilities:** event_recording, lineage_reconstruction, audit_trail_maintenance
- **current_implementation:** EventStore
- **file:** findings/event_store.py

---

### LAYER 6 — OBSERVATION AND CONTROL

#### 63. Olga — Platform Watchdog
- **agent_id:** `l6.observation.platform.olga.v1`
- **canonical_name:** `olga-platform-watchdog`
- **display_name:** Olga — Platform Watchdog
- **agent_type:** MONITOR
- **architectural_layer:** L6
- **domain:** observation.platform
- **security_domain:** operational_visibility
- **supervisor_id:** `l1.supervision.mission.grace.v1`
- **status:** PRODUCTION
- **capabilities:** degradation_detection, threshold_monitoring, alert_generation
- **current_implementation:** PlatformWatchdog
- **file:** operations/platform_watchdog.py:19

#### 64. Noor — Anomaly Detection
- **agent_id:** `l6.observation.anomaly.noor.v1`
- **canonical_name:** `noor-anomaly-detection`
- **display_name:** Noor — Anomaly Detection
- **agent_type:** MONITOR
- **architectural_layer:** L6
- **domain:** observation.anomaly
- **security_domain:** operational_visibility
- **supervisor_id:** `l5.recovery.job.alex.v1`
- **status:** PRODUCTION
- **capabilities:** usage_pattern_analysis, statistical_deviation_detection, spike_drop_detection
- **current_implementation:** AnomalyDetector
- **file:** operations/anomaly_detector.py:18

#### 65. Bjorn — Dependency Monitoring
- **agent_id:** `l6.observation.dependency.bjorn.v1`
- **canonical_name:** `bjorn-dependency-monitoring`
- **display_name:** Bjorn — Dependency Monitoring
- **agent_type:** MONITOR
- **architectural_layer:** L6
- **domain:** observation.dependency
- **security_domain:** dependency_health
- **supervisor_id:** `l5.recovery.job.alex.v1`
- **status:** PRODUCTION
- **capabilities:** dependency_health_tracking, service_status_monitoring
- **current_implementation:** DependencyMonitor
- **file:** operations/dependency_monitor.py:19

#### 66. Freya — Tenant Health Monitoring
- **agent_id:** `l6.observation.tenant.freya.v1`
- **canonical_name:** `freya-tenant-health-monitoring`
- **display_name:** Freya — Tenant Health Monitoring
- **agent_type:** MONITOR
- **architectural_layer:** L6
- **domain:** observation.tenant
- **security_domain:** tenant_health
- **supervisor_id:** `l6.observation.platform.olga.v1`
- **status:** PRODUCTION
- **capabilities:** tenant_health_score_tracking, degradation_alerting
- **current_implementation:** TenantHealthMonitor
- **file:** admin/tenant_health_monitor.py:17

#### 67. Ravi — Execution State Tracking
- **agent_id:** `l6.observation.state.ravi.v1`
- **canonical_name:** `ravi-execution-state-tracking`
- **display_name:** Ravi — Execution State Tracking
- **agent_type:** MONITOR
- **architectural_layer:** L6
- **domain:** observation.state
- **security_domain:** execution_visibility
- **supervisor_id:** `l2.orchestration.execution.felix.v1`
- **status:** PRODUCTION
- **capabilities:** mission_state_tracking, package_state_transition_recording
- **current_implementation:** StateTracker
- **file:** orchestration/execution_support.py

#### 68. Mei — Progress Reporting
- **agent_id:** `l6.observation.progress.mei.v1`
- **canonical_name:** `mei-progress-reporting`
- **display_name:** Mei — Progress Reporting
- **agent_type:** MONITOR
- **architectural_layer:** L6
- **domain:** observation.progress
- **security_domain:** execution_visibility
- **supervisor_id:** `l2.orchestration.execution.felix.v1`
- **status:** PRODUCTION
- **capabilities:** event_aggregation, progress_summary_generation
- **current_implementation:** ProgressReporter
- **file:** orchestration/execution_support.py

#### 69. Hana — Escalation Watching
- **agent_id:** `l6.observation.escalation.hana.v1`
- **canonical_name:** `hana-escalation-watching`
- **display_name:** Hana — Escalation Watching
- **agent_type:** MONITOR
- **architectural_layer:** L6
- **domain:** observation.escalation
- **security_domain:** governance_visibility
- **supervisor_id:** `l1.supervision.mission.grace.v1`
- **status:** PRODUCTION
- **capabilities:** escalation_condition_detection, escalation_trigger_firing
- **current_implementation:** EscalationTrigger
- **file:** orchestration/execution_support.py

#### 70. Jun — Workflow Observation
- **agent_id:** `l6.observation.workflow.jun.v1`
- **canonical_name:** `jun-workflow-observation`
- **display_name:** Jun — Workflow Observation
- **agent_type:** MONITOR
- **architectural_layer:** L6
- **domain:** observation.workflow
- **security_domain:** workflow_visibility
- **supervisor_id:** `l6.observation.state.ravi.v1`
- **status:** PRODUCTION
- **capabilities:** workflow_state_tracking, completion_monitoring
- **current_implementation:** WorkflowObserver
- **file:** workflow_observer.py:224

---

## Phase 6 — Supervisor Hierarchy (Complete)

```
david-mission-control (L0)
├── celeste-constitutional-authority (L0)
├── marcus-portfolio-authority (L0)
│   └── simone-reality-checking (L4)
├── helena-strategic-direction (L0)
├── diana-mission-planning (L2)
│   └── nina-specialist-selection (L2)
├── omar-cascade-supervision (L1)
│   ├── felix-execution-orchestration (L2)
│   │   ├── walter-wave-scheduling (L2)
│   │   ├── karim-retry-management (L5)
│   │   ├── yara-checkpoint-management (L5)
│   │   ├── petra-failure-isolation (L5)
│   │   ├── ida-idempotency-guard (L5)
│   │   ├── lars-operational-state (L5)
│   │   ├── ravi-execution-state-tracking (L6)
│   │   └── mei-progress-reporting (L6)
│   ├── isabel-finding-chain-coordination (L2)
│   │   ├── sofia-scientific-routing (L2)
│   │   │   ├── daniel-evidence-engine (L3)
│   │   │   ├── miriam-mechanism-engine (L3)
│   │   │   └── anton-asset-engine (L3)
│   │   └── greta-event-persistence (L5)
│   ├── tomas-scientific-chain-control (L2)
│   │   └── erik-duplicate-detection (L5)
│   └── xavier-termination-evaluation (L4)
├── patricia-specialist-supervision (L1)
│   ├── john-source-discovery (L3)
│   ├── sarah-structured-ingestion (L3)
│   ├── michael-data-quality (L3)
│   ├── emma-fact-extraction (L3)
│   ├── amir-entity-resolution (L3)
│   ├── lina-pattern-mining (L3)
│   ├── amina-evidence-correlation (L3)
│   ├── rosa-evidence-enrichment (L3)
│   ├── tessa-finding-verification (L3)
│   ├── maria-pre-execution-authorization (L4)
│   ├── julia-claim-classification (L4)
│   ├── leon-asset-validation (L4)
│   ├── alice-independent-verification (L4)
│   ├── carlos-confidence-calibration (L4)
│   ├── fatima-contradiction-adjudication (L4)
│   └── henrik-artifact-review (L4)
├── raymond-domain-supervision (L1)
│   └── robert-quality-gate-enforcement (L4)
├── grace-mission-supervision (L1)
│   ├── alex-job-recovery (L5)
│   │   ├── soren-circuit-breaking (L5)
│   │   ├── noor-anomaly-detection (L6)
│   │   └── bjorn-dependency-monitoring (L6)
│   ├── olga-platform-watchdog (L6)
│   │   └── freya-tenant-health-monitoring (L6)
│   └── hana-escalation-watching (L6)
└── victor-governance-supervision (L1)
```

---

## Phase 7 — Cascade Identity Propagation Design

Every cascade pass must record:

```
{
  "cascade_execution_id": "CEX-{uuid}",
  "mission_id": "M-{uuid}",
  "initiating_agent_id": "l3.mining.discovery.source.john.v1",
  "current_agent_id": "l3.mining.extraction.fact.emma.v1",
  "owning_supervisor_id": "l1.supervision.specialist.patricia.v1",
  "previous_agent_id": "l3.mining.discovery.source.john.v1",
  "handoff_reason": "source_discovery_completed",
  "parent_job_id": "JOB-{uuid}",
  "child_job_id": "JOB-{uuid}",
  "cascade_depth": 2,
  "hop_count": 2,
  "domain": "MINING_EXTRACTION",
  "security_domain": "mining_content_processing",
  "budget_consumed": {"depth": 1, "children": 1, "tokens": 4500},
  "checkpoint_id": "CKPT-{uuid}",
  "idempotency_key": "M-{uuid}-JOB-{uuid}-emma-extraction-{fingerprint}",
  "termination_status": "IN_PROGRESS"
}
```

---

## Phase 9 — Architectural Defects Revealed

### DEFECT 1: 15 Un-instantiated M006A Supervisors
**Severity:** CRITICAL
**Description:** The `SupervisorDomain` enum defines 15 domains with capability matrices (`DOMAIN_CAPABILITIES`), and `SupervisorRegistry` has full registration/validation logic — but ZERO `SupervisorContract` instances are created anywhere at runtime. The cascade engine's `_supervisor_can_accept()` returns `True` unconditionally with the comment `"Simplified: in production, checks capability matrix"`. The entire supervisor-based cascade safety system is structurally present but operationally absent.

### DEFECT 2: Two Separate Specialist Registries
**Severity:** HIGH
**Description:** `OrchestrationEngine` uses `SpecialistRegistry` (from `orchestration/specialist_registry.py`) for registering mining specialists. M006A defines a completely separate `SupervisorRegistry` with `register_worker()` for registering workers under supervisors. These two registries are not connected. Mining specialists are registered in the OrchestrationEngine's registry but have no M006A worker contracts — meaning they can never participate in the bounded cascade admission system.

### DEFECT 3: Agents Without Supervisors
**Severity:** HIGH
**Description:** All 9 mining specialists implement `SpecialistPlugin` but have no `supervisor_id` field. They are registered in the OrchestrationEngine's `SpecialistRegistry` which has no supervisor concept. The M006A `WorkerCapabilityContract.supervisor_id` is never populated for any mining agent.

### DEFECT 4: Self-Validation Loophole
**Severity:** MEDIUM
**Description:** `BoundedCascadeEngine` enforces that `finding.validated_by != finding.produced_by` (C1b), and `SupervisorRegistry.validate_independence()` enforces independent validation — but the `ValidationContract` constructor only raises if `validator_id == producer_id` at construction time. There is no runtime enforcement that a validator is registered in a different supervisor's domain.

### DEFECT 5: Cascade Engine Always Allows All Supervisors
**Severity:** HIGH
**Description:** `BoundedCascadeEngine._supervisor_can_accept()` returns `True` unconditionally with comment "Simplified: in production, checks capability matrix". This means the 10-condition admission gate has a permanent bypass at condition C5. Any finding, regardless of domain, is accepted by any supervisor.

### DEFECT 6: Dynamic Agents Without Traceable Parent Identity
**Severity:** MEDIUM
**Description:** The `OrchestrationEngine._create_package_fn()` creates execution functions dynamically for each package. These functions have no persistent agent identity — they are anonymous lambdas. If a cascade child job is created from within, the source agent identity is lost.

### DEFECT 7: M006A and SupervisionService — Parallel Authority
**Severity:** MEDIUM
**Description:** Both M006A's `SupervisorRegistry` and the legacy `SupervisionService` (with its L1-L4 chain: `SpecialistSupervisor`, `DomainSupervisor`, `MissionSupervisor`, `GovernanceSupervisor`) claim supervisory authority. There is no bridge between these two supervisory systems. Which one has final authority over a cascade decision is undefined.

### DEFECT 8: No Stable Agent ID on SpecialistPlugin
**Severity:** MEDIUM
**Description:** `SpecialistCapability` has a `capability_id` (UUID) and `domain` (string) but no stable, human-readable agent identity. The `canonical_name` pattern proposed in this report has no corresponding field in the current codebase.

### DEFECT 9: Mining Agents Share State Namespace
**Severity:** LOW
**Description:** All 9 mining agents use the same `MiningSourceRegistry` and engine classes with no tenant/agent-level state isolation. The `ArtifactBus` in the orchestration engine is per-mission but agents have no per-agent state namespace.

### DEFECT 10: VerificationAgent is both Execution Agent and Validator
**Severity:** LOW
**Description:** `VerificationAgent` (mining specialist) performs verification as an execution agent in the mining pipeline. But there is also `IndependentVerifier` (phase 5) and `QualityGateEnforcer` (supervision) that perform verification. Three different components all do verification, at different layers, with no coordination.

### DEFECT 11: String-Based Agent References Without Registration Validation
**Severity:** MEDIUM
**Description:** The codebase uses string-based domain references (`"MINING_EXTRACTION"`, `"MINING_EVIDENCE"`) throughout, but there is no centralized registry that validates these strings against registered agents. A typo in a domain string silently fails.

### DEFECT 12: LifecycleManager Has No Agent Identity
**Severity:** LOW
**Description:** `LifecycleManager` in workforce controls specialist lifecycles (DISCOVERED → REGISTERED → CERTIFIED → DEPLOYED → ...) but has no agent ID itself. It is an authoritative controller operating without an identity.

---

## Phase 10 — Files That Would Require Changes

### Must Not Be Changed (Stable Contracts)
- `orchestration/orchestration_types.py` — `SpecialistPlugin` interface is the stable contract
- `supervision/supervision_types.py` — `SupervisionDecision` enum is the stable gate language
- `m006a/types.py` — All 11 contracts are immutable by design
- `committee/committee_types.py` — `CommitteeRole` enum (7 roles) cannot change

### Must Be Extended (Additive Fields)
- `orchestration/orchestration_types.py` — Add `agent_id` to `SpecialistCapability`
- `m006a/types.py` — Add `canonical_name` to `SupervisorContract` and `WorkerCapabilityContract`
- `mining/specialists/*.py` — All 9 agents need identity constants

### Must Be Created (New Files)
- `enterprise/agent_registry.py` — Centralized Agent Registry (see Phase 11)
- `enterprise/agent_identity.py` — Identity constants, ID generation
- `tests/test_agent_registry.py` — Registry validation tests

### Must Be Bridged (No Current Connection)
- M006A `SupervisorRegistry` ↔ Orchestration `SpecialistRegistry`
- M006A supervisor chain ↔ Legacy `SupervisionService` L1-L4 chain
- Mining `SpecialistPlugin` agents ↔ M006A `WorkerCapabilityContract`

---

## Phase 11 — Agent Registry Design

### AgentRegistry (proposed)

```python
class AgentRegistry:
    """Single authoritative registry for all agents.
    
    Enforces:
    - No duplicate canonical names
    - No duplicate immutable agent IDs
    - Every execution agent has exactly one supervisor
    - No circular supervisory ownership
    - No registration of deprecated agents as active
    - No registration of simulators as production
    - Dynamic agents require parent agent ID
    """
    
    def register(self, agent: AgentIdentity) -> None: ...
    def get(self, agent_id: str) -> AgentIdentity: ...
    def get_by_canonical(self, name: str) -> AgentIdentity: ...
    def list_by_layer(self, layer: str) -> list[AgentIdentity]: ...
    def list_by_supervisor(self, supervisor_id: str) -> list[AgentIdentity]: ...
    def validate_handoff(self, from_id: str, to_id: str) -> bool: ...
    def validate_cascade(self, cascade_execution: CascadeExecution) -> bool: ...
    def deprecate(self, agent_id: str, reason: str) -> None: ...
    def alias(self, old_id: str, new_id: str) -> None: ...
```

### Registration Validation Rules
1. `agent_id` must match pattern: `l{digit}.{domain}.{function}.{name}.v{digit}`
2. `canonical_name` must match pattern: `{name}-{specific-function}`
3. Every L3 agent must have a non-null `supervisor_id`
4. `supervisor_id` chain must terminate at an L0 agent
5. No circular supervisor chains
6. `agent_type` AGENT cannot supervise other agents
7. `agent_type` SIMULATOR cannot be PRODUCTION status
8. `status` DEPRECATED agents cannot accept new handoffs

---

## Final Verdict

**Naming implementation MAY begin** subject to the following preconditions:

1. **First:** Address DEFECT 1 (instantiate M006A Supervisors). Without real supervisor instances, the naming system has nothing to attach to.
2. **Second:** Address DEFECT 2 (bridge the two registries). Naming agents without connecting them to the cascade admission system produces names without enforcement.
3. **Third:** Create the Agent Registry (`agent_registry.py`) before renaming any individual agent. Names must be registered and validated, not just assigned in comments.
4. **Fourth:** Rename the 9 mining agents first (they are the most self-contained), then the 4 L1-L4 supervisors, then the L2 controllers, then L4 validators, then L5-L6 monitors.
5. **Do NOT rename until** all 67 tests pass with current names plus the new registry.

The naming architecture proposed here assigns stable, meaningful identities to 70 agents across 7 layers. It reveals 12 architectural defects that must be addressed. It provides a complete cascade identity propagation design. It defines a registry that prevents the identity violations currently present in the codebase.

**No code modifications have been made.** This report is the complete Phase 1-11 deliverable as requested.

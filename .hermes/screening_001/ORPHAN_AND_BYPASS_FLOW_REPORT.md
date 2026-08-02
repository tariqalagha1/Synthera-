# ORPHAN AND BYPASS FLOW REPORT

## Orphan Outputs/Unused Agents: 18

- **l3.mining.source_discovery.discovery.john.v1**: MINING_SPECIALIST_NOT_IN_A2A_CHAIN — Wired through SpecialistPipeline, not A2A cascade. Output consumed internally by pipeline. [DIRECT_FUNCTION_CALL]
- **l3.mining.ingestion.ingestion.sarah.v1**: MINING_SPECIALIST_NOT_IN_A2A_CHAIN — Wired through SpecialistPipeline, not A2A cascade. Output consumed internally by pipeline. [DIRECT_FUNCTION_CALL]
- **l3.mining.data_quality.quality.michael.v1**: MINING_SPECIALIST_NOT_IN_A2A_CHAIN — Wired through SpecialistPipeline, not A2A cascade. Output consumed internally by pipeline. [DIRECT_FUNCTION_CALL]
- **l3.mining.extraction.extraction.emma.v1**: MINING_SPECIALIST_NOT_IN_A2A_CHAIN — Wired through SpecialistPipeline, not A2A cascade. Output consumed internally by pipeline. [DIRECT_FUNCTION_CALL]
- **l3.mining.entity_resolution.resolution.amir.v1**: MINING_SPECIALIST_NOT_IN_A2A_CHAIN — Wired through SpecialistPipeline, not A2A cascade. Output consumed internally by pipeline. [DIRECT_FUNCTION_CALL]
- **l3.mining.pattern_mining.pattern.lina.v1**: MINING_SPECIALIST_NOT_IN_A2A_CHAIN — Wired through SpecialistPipeline, not A2A cascade. Output consumed internally by pipeline. [DIRECT_FUNCTION_CALL]
- **l3.mining.correlation.correlation.amina.v1**: MINING_SPECIALIST_NOT_IN_A2A_CHAIN — Wired through SpecialistPipeline, not A2A cascade. Output consumed internally by pipeline. [DIRECT_FUNCTION_CALL]
- **l3.mining.evidence.enrichment.rosa.v1**: MINING_SPECIALIST_NOT_IN_A2A_CHAIN — Wired through SpecialistPipeline, not A2A cascade. Output consumed internally by pipeline. [DIRECT_FUNCTION_CALL]
- **l3.mining.verification.verification.tessa.v1**: MINING_SPECIALIST_NOT_IN_A2A_CHAIN — Wired through SpecialistPipeline, not A2A cascade. Output consumed internally by pipeline. [DIRECT_FUNCTION_CALL]
- **pubchem_lookup**: MCP_TOOL_REGISTERED_AS_AGENT — Registered as L3 adapter. Not called by A2A scientific agents (use LiveDataService directly). [DECLARED_BUT_NOT_EXECUTED]
- **literature_search**: MCP_TOOL_REGISTERED_AS_AGENT — Registered as L3 adapter. Not called by A2A scientific agents (use LiveDataService directly). [DECLARED_BUT_NOT_EXECUTED]
- **database_query**: MCP_TOOL_REGISTERED_AS_AGENT — Registered as L3 adapter. Not called by A2A scientific agents (use LiveDataService directly). [DECLARED_BUT_NOT_EXECUTED]
- **protein_structure_lookup**: MCP_TOOL_REGISTERED_AS_AGENT — Registered as L3 adapter. Not called by A2A scientific agents (use LiveDataService directly). [DECLARED_BUT_NOT_EXECUTED]
- **l1.cascade.orchestration.supervision.omar.v1**: METADATA_ONLY_SUPERVISOR — No runtime instance. Not in A2A chain. Ruth is the sole functional L1 supervisor. [METADATA_HIERARCHY_ONLY]
- **l1.supervision_l1.specialist.patricia.v1**: METADATA_ONLY_SUPERVISOR — No runtime instance. Not in A2A chain. Ruth is the sole functional L1 supervisor. [METADATA_HIERARCHY_ONLY]
- **l1.supervision_l2.domain.raymond.v1**: METADATA_ONLY_SUPERVISOR — No runtime instance. Not in A2A chain. Ruth is the sole functional L1 supervisor. [METADATA_HIERARCHY_ONLY]
- **l1.supervision_l3.mission.grace.v1**: METADATA_ONLY_SUPERVISOR — No runtime instance. Not in A2A chain. Ruth is the sole functional L1 supervisor. [METADATA_HIERARCHY_ONLY]
- **l1.supervision_l4.governance.victor.v1**: METADATA_ONLY_SUPERVISOR — No runtime instance. Not in A2A chain. Ruth is the sole functional L1 supervisor. [METADATA_HIERARCHY_ONLY]

## Bypasses: 0

No unauthorized bypasses detected. All A2A scientific communication uses governed InternalA2ATask/Artifact contracts through Ruth.

## Direct Calls (not bypasses): 9

9 mining specialists use SpecialistPipeline direct function calls — internal pipeline communication, not A2A.

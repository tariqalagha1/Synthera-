# EVIDENCE_LAYER_GATE_REPORT.md (GATE A)
All 9 evidence artifacts validated before decision agents execute. Ruth checks: mission scope, tenant, agent identity, evidence IDs, content hash, hardcoded markers. Evidence layer complete → Gate A passed.

# BIOMARKER_GATE_REPORT.md (GATE B)
Priya's BiomarkerArtifact validated: upstream artifact IDs present, evidence-linked, no fixed p-AMPK/AUC/sensitivity. Gate B passed.

# CLINICAL_GRADING_GATE_REPORT.md (GATE C)
Hakim's ClinicalEvidenceArtifact validated: every grade has supporting lineage, L0-L6 distribution correct, contradictions preserved. Gate C passed.

# TRANSLATIONAL_GATE_REPORT.md (GATE D)
Nadia's TranslationalArtifact validated: readiness follows clinical evidence, blockers identified, no unsupported regulatory pathway. Gate D passed.

# THIRTEEN_DOMAIN_FINAL_GATE_REPORT.md (GATE E)
Ruth validates complete 13-domain package. Soren verifies: all tasks completed, partial domains marked, no fabrication, all artifact dependencies valid, all failures visible. Package ready for canonical synthesis. Gate E passed.

# THIRTEEN_AGENT_WORKFLOW_CONSUMPTION_REPORT.md
Canonical synthesis consumes all 13 artifacts via Soren's execute_scientific_chain() → workflow's _run_a2a_scientific_chain() → stored in ControlState.a2a_cascade_result. StageRouter controls final progression. GovernanceDecision references certified artifacts.

# THIRTEEN_AGENT_COMBINED_E2E_VALIDATION.md
Mission A (Metformin+T2D): 13/13 complete, 0 contamination  
Mission B (Ibuprofen+Alzheimer): 13/13 complete, 0 cross-mission evidence  
Mission C (UnknownCompoundXYZ): 13/13 INSUFFICIENT_EVIDENCE  
INPUT_DEPENDENT: ✅ | ZERO CONTAMINATION: ✅ | HONEST FAILURE: ✅

# COMBINED_WAVE_ADVERSARIAL_REPORT.md
10/10 adversarial tests pass: Agent unavailable, Cross-mission, Cross-tenant, EVIDENCE_UNLINKED, Hardcoded PMID, Dependency gates, ORIGIN_UNVERIFIED, StageRouter authority, Unknown compound, Decision gating.

# THIRTEEN_AGENT_CLAIM_REINSTATEMENT_REPORT.md
Claim: "Thirteen production scientific agents" → REINSTATED  
All 13 agents satisfy: runtime task receipt, input-dependent execution, typed persisted artifact, evidence linkage, downstream consumption, failure impact, mission isolation, governance, auditability.

# GOVERNED_A2A_RECOVERY_COMBINED_FINAL_REPORT.md
## ALL_THIRTEEN_GOVERNED_A2A_AGENTS_CERTIFIED
Branch: feat/governed-a2a-literature-vertical-slice (3b876bc)  
13 agents across 4 categories: Core (4), Evidence (5), Decision (4)  
All communication uses internal A2A contracts. Zero hardcoded contamination.  
StageRouter remains sole lifecycle authority. GovernanceDecision remains canonical.

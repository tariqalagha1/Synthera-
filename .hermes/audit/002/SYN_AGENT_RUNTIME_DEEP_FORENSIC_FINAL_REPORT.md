# SYN-AGENT-RUNTIME-DEEP-FORENSIC-AUDIT-002 — Final Report

**Date:** 2026-08-02
**Branch:** feat/a2a-native-agent-protocol (9db2607)
**Mission Class:** Deep forensic diagnosis — no implementation

---

## FINAL VERDICT

**`AGENT_RUNTIME_DIAGNOSIS_VERIFIED_RECOVERY_PLANNING_AUTHORIZED`**

The 13 scientific agents are demonstration stubs that were prematurely exposed as production capabilities. The canonical workflow already performs equivalent work for 8/13 domains. Recovery planning is authorized with specific prerequisites.

---

## EXECUTIVE SUMMARY

### What was found

The 13 scientific agents (Alexei, Klaus, Lucia, Ming, Vikram, Fatou, Cheng, Rahim, Yuki, Priya, Hakim, Nadia, Charlotte) are **hardcoded demonstration stubs** that fabricate Metformin-specific scientific data for any drug input. They were created in a single commit (5d135a4) alongside the A2A interoperability wave, with documented intent to wire them later (`# Production: calls data_plane.X`). The wiring phase was deferred. In the interim, the Agent Card was expanded to 17 skills and business materials claimed "13 specialized scientific agents" as a production achievement.

### What actually works

The canonical workflow (`run_mission_durable()` → LangGraph nodes → data_plane pipelines) performs all scientific functions: literature retrieval, mechanism analysis, ethnomedicine mining, RWE analysis, serendipity discovery, omics analysis, synthesis, ranking, and publication. This workflow has durable persistence (RuntimeStore), governance (StageRouter + GateEvaluator), and audit trails (AuditService). It works correctly when invoked directly.

### What still needs to exist

For 5/13 domains, the workflow has no equivalent node: target identification, pathway mapping, safety analysis, biomarker discovery, and clinical evidence grading. These are gaps in the workflow, not just agent-wiring gaps. Either the agents OR the workflow must fill them — currently neither does.

---

## FINAL QUESTIONS — ANSWERED

**1. Why were the thirteen agents created but never connected?**
They were created as stubs during the A2A wave to populate the Agent Card with fine-grained skills. Comments show intent to wire them later (`# Production: calls data_plane.X`). The wiring phase was never committed — the development sequence went straight from stub creation to campaign testing without the integration step.

**2. Were the agents intended as production actors or A2A-facing prototypes?**
Both. The code was written as prototypes (hardcoded data, staging comments) but exposed as production (Agent Card skills, investor deck claims). The disconnect between code maturity and public claims is the root cause.

**3. Which agents contain fabricated scientific content?**
ALL 13. Every agent's `analyze()` method constructs hardcoded payloads with Metformin-specific data. LiteratureAnalysisAgent and RealWorldEvidenceAgent contain fabricated PMIDs. The EthnomedicineAgent references Galega officinalis (metformin's plant precursor) for any drug input — objectively false for non-metformin drugs.

**4. Do any agents perform genuine input-dependent analysis?**
NO. 10 agents produce identical payloads for Fenofibrate, Aspirin, and Ibuprofen. 3 agents (Serendipity, BiomarkerDiscovery, ClinicalEvidenceGrading) vary only in template-substituted drug/disease names — the scientific content is unchanged. Zero agents make network calls or query APIs.

**5. Does workflow.py already perform the work attributed to the agents?**
YES for 8/13 domains (literature, mechanism, ethnomedicine, rwe, serendipity, omics, translational, ranking). NO for 5/13 domains (target, pathway, safety, biomarker, clinical). The 5 domains without workflow coverage represent genuine gaps — but the agents that claim to fill them are stubs, so the gaps remain unfilled.

**6. Is the current agent layer duplicate architecture?**
For 8/13 agents: YES — they duplicate workflow functions.
For 5/13 agents: NO — workflow has gaps, but the agents are stubs that don't fill them.

**7. Which component actually owns scientific retrieval?**
workflow.py `_acquire_*` functions → data_plane pipelines. Only `data_plane.literature` and `data_plane.live_adapters` have network call capability. All other data_plane modules are processing-only (no live retrieval).

**8. Which component currently owns scientific reasoning?**
workflow.py `node_synthesis` → `SynthesisEngine`. The workflow synthesizes evidence across domains without agent involvement.

**9. Which component currently owns candidate ranking?**
workflow.py `node_ranking` → ranking logic in the LangGraph state machine.

**10. Why did tests fail to reveal the stubs?**
Tests only verify structural properties: does `analyze()` return a value? Does the value have `drug_name`, `finding_type`, `payload`? Tests never check: is the PMID real? Does a different drug produce different evidence? Is retrieval live? The testing strategy created a false equivalence between "returns typed data" and "performs real analysis."

**11. Why were the Agent Card and investor materials allowed to overstate capability?**
The development sequence went: create stubs → update Agent Card → generate business materials — all on the same day (2026-08-02) within a 30-minute window. The wiring phase was never inserted between stub creation and public claim. No gate prevented premature capability advertising.

**12. Did Hermes lack a usable Synthera invocation interface?**
YES. Synthera has no CLI, no HTTP API, no running A2A server, no `__main__.py`. It is purely a Python library — invocable only via `from synthera.workflow import run_mission_durable`. Hermes has no tool that does this. The fibrate campaign was always going to be executed by Hermes' tools because no Synthera invocation pathway exists.

**13. Are thirteen independent agents still the right target architecture?**
NOT without justification. The current workflow already performs the work of 8/13 agents without LLM costs, latency, or fabrication risk. Model B (workflow nodes with agent identities) or Model D (hybrid: 2-3 agents + deterministic services) appear more appropriate for current maturity. Model A (13 autonomous agents) requires evidence that multi-agent independence adds scientific value beyond what the deterministic pipeline already provides.

**14. Which claims must be suspended immediately?**
"13 scientific agents implemented", "17 A2A skills", "83 agents total" (without execution status annotation), "parallel agent execution", and all agent-specific investor deck claims. See AGENT_FINDINGS_CLAIM_IMPACT_LEDGER.csv for complete list.

**15. Is the diagnosis stable enough to begin recovery planning?**
YES. 8/10 falsification attempts were rejected. The remaining 2 (F8: partial, F10: rejected) do not weaken the core diagnosis. Recovery planning is authorized with the prerequisites listed in AGENT_RECOVERY_PLANNING_PREREQUISITES.md.

---

## DELIVERABLES PRODUCED (21/21)

1. AUDIT_002_BASELINE_FREEZE.md ✓
2. SCIENTIFIC_AGENT_ORIGIN_AND_INTENT_REPORT.md ✓
3. AGENT_IMPLEMENTATION_FORENSICS.csv ✓
4. AGENT_IMPLEMENTATION_FORENSICS_REPORT.md ✓
5. AGENT_CROSS_INPUT_AUTHENTICITY_REPORT.md ✓
6. AGENT_WORKFLOW_FUNCTIONAL_EQUIVALENCE_MATRIX.csv ✓
7. CANONICAL_WORKFLOW_NODE_REALITY_REPORT.md ✓
8. DATA_PLANE_ENGINE_AUTHENTICITY_MATRIX.csv ✓
9. AGENT_REGISTRY_FORENSIC_ARCHITECTURE.md ✓
10. AGENT_DISPATCH_AND_ORCHESTRATION_FORENSICS.md ✓
11. A2A_AGENT_CARD_CLAIM_FORENSICS.csv ✓
12. AGENT_TEST_CERTIFICATION_FAILURE_REPORT.md ✓
13. AGENT_FINDINGS_CLAIM_IMPACT_LEDGER.csv ✓
14. SCIENTIFIC_EXECUTION_ARCHITECTURE_OPTIONS.md ✓
15. HERMES_TO_SYNTHERA_INVOCATION_GAP_REPORT.md ✓
16. SCIENTIFIC_ARTIFACT_ORIGIN_FORENSICS.csv ✓
17. SCIENTIFIC_AGENT_FAILURE_CAUSAL_TIMELINE.md ✓
18. AGENT_RUNTIME_FALSIFICATION_LEDGER.md ✓
19. CORRECTED_SCIENTIFIC_AGENT_RUNTIME_BASELINE.md ✓
20. AGENT_RECOVERY_PLANNING_PREREQUISITES.md ✓
21. SYN_AGENT_RUNTIME_DEEP_FORENSIC_FINAL_REPORT.md (this file) ✓

All located in: `.hermes/audit/002/`

---

## NEXT MISSION GUIDANCE

Recovery planning is authorized. The following must be resolved before implementation:
1. Architecture decision: Model B (nodes as agents) vs Model D (hybrid agents + services)
2. Agent Card scope: 4 mission skills vs 17 domain skills
3. First vertical slice scope: literature domain recommended
4. Claim suspension: investor deck and Agent Card must be corrected before next public presentation
5. Hermes integration: a Synthera invocation tool must be created before any campaign rerun

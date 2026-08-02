# DIRECTED AGENT-TO-AGENT FLOW

## Forward Command Path

```
User Request
    │ Sends: ScientificWorkPlan
    ▼
Soren (L2 Scientific Manager)
    │ Sends: Delegated 13-domain plan
    ▼
Ruth (L1 Scientific Supervisor)
    │
    ├─→ Alexei (Literature) ──→ Ruth
    ├─→ Klaus (Mechanism)  ──→ Ruth  
    ├─→ Lucia (Target)     ──→ Ruth
    ├─→ Ming (Pathway)     ──→ Ruth
    ├─→ Vikram (Safety)    ──→ Ruth  [parallel]
    ├─→ Fatou (Ethnomed)   ──→ Ruth  [parallel]
    ├─→ Cheng (RWE)        ──→ Ruth  [parallel]
    ├─→ Rahim (Serendip)   ──→ Ruth  [parallel]
    ├─→ Yuki (Omics)       ──→ Ruth  [parallel]
    │   ═══ GATE A ═══
    ├─→ Priya (Biomarker)  ──→ Ruth
    │   ═══ GATE B ═══
    ├─→ Hakim (Clinical)   ──→ Ruth
    │   ═══ GATE C ═══
    ├─→ Nadia (Translational) ──→ Ruth
    │   ═══ GATE D ═══
    └─→ Charlotte (Ranking) ──→ Ruth
```

## Return Evidence Path

```
Ruth (validates all 13 artifacts)
    │ Sends: Validated scientific package
    ▼
Soren (aggregates chain summary)
    │ Sends: ScientificChainSummary
    ▼
Canonical Workflow (LangGraph)
    │ Sends: MissionState
    ▼
StageRouter (lifecycle decision)
    │ Sends: PROMOTE
    ▼
GovernanceDecision
    │ Sends: Final Outcome
    ▼
User → PROCEED_TO_FURTHER_VALIDATION
```
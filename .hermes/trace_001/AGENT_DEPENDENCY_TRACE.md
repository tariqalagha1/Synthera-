# AGENT_DEPENDENCY_TRACE.md
## SYN-NEW-TREATMENT-TRACE-001 — Doxycycline + Knee Osteoarthritis

### Dependency Chain Enforced

```
User request → Doxycycline + Knee Osteoarthritis
│
├─ [1] Alexei (Literature) ──────────────────┐
│   Status: PARTIAL | 9 PMIDs                 │
│   → feeds: Klaus, Lucia, Biomarker,         │
│     Clinical, Ranking                       │
│                                             │
├─ [2] Klaus (Mechanism) ← Alexei ────────────┤
│   Status: PARTIAL | 20 bioactivities        │
│   → feeds: Lucia, Pathway, Biomarker,       │
│     Clinical, Translational, Ranking        │
│                                             │
├─ [3] Lucia (Target) ← Alexei + Klaus ───────┤
│   Status: PARTIAL | 10 targets, 8 druggable │
│   → feeds: Pathway, Biomarker, Clinical,    │
│     Translational, Ranking                  │
│                                             │
├─ [4] Ming (Pathway) ← Klaus + Lucia ────────┤
│   Status: PARTIAL | 2 pathways, 14 papers   │
│   → feeds: Biomarker, Clinical,             │
│     Translational, Ranking                  │
│                                             │
├─ [5] Vikram (Safety) ───────────────────────┤
│   Status: PARTIAL | 9 PMIDs, ChEMBL+PubChem │
│   → feeds: Clinical, Translational, Ranking │
│                                             │
├─ [6] Fatou (Ethnomedicine) ─────────────────┤
│   Status: PARTIAL | 10 entries              │
│   → feeds: Clinical, Ranking                │
│                                             │
├─ [7] Cheng (RWE) ───────────────────────────┤
│   Status: PARTIAL | 10 studies              │
│   → feeds: Clinical, Translational, Ranking │
│                                             │
├─ [8] Rahim (Serendipity) ───────────────────┤
│   Status: PARTIAL | 10 signals              │
│   → feeds: Clinical, Ranking                │
│                                             │
├─ [9] Yuki (Omics) ──────────────────────────┤
│   Status: PARTIAL | 10 records              │
│   → feeds: Biomarker, Clinical, Ranking     │
│                                             │
│   ═══════ GATE A: Evidence Package ═══════  │
│                                             │
├─ [10] Priya (Biomarker) ← 5 upstream ───────┤
│   Status: INSUFFICIENT_EVIDENCE             │
│   Bug: urllib.quote import error            │
│   → feeds: Translational, Ranking           │
│                                             │
│   ═══════ GATE B: Biomarker ══════════════  │
│                                             │
├─ [11] Hakim (Clinical) ← 9 evidence ────────┤
│   Status: PARTIAL | L6 highest, 30 findings │
│   → feeds: Translational, Ranking           │
│                                             │
│   ═══════ GATE C: Clinical ══════════════  │
│                                             │
├─ [12] Nadia (Translational) ← 7 upstream ───┤
│   Status: PARTIAL | PRECLINICAL, 2 blockers │
│   → feeds: Ranking                          │
│                                             │
│   ═══════ GATE D: Translational ═════════  │
│                                             │
└─ [13] Charlotte (Ranking) ← 12 upstream ────┘
    Status: PARTIAL | composite 0.60
    
→ canonical synthesis → StageRouter → GovernanceDecision
```

### Key Finding
- **12/13 agents** produced valid artifacts with real data
- **1 agent** (Priya) hit a code-level import bug (`urllib.quote` should be `urllib.parse.quote`)
- **0 cross-mission contamination** detected
- **0 hardcoded values** returned
- **All agents** retrieved live data from native Synthera services
- **Hermes performed zero scientific work**

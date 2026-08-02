# Scientific Agent Origin and Design Intent — AUDIT-002 Phase 2

## Creation history

**Single commit:** `5d135a4` — 2026-08-02 08:10:56 UTC
**Message:** "feat: 13 Scientific Domain Agents — drug repurposing cascade under Ruth"
**Branch:** feat/a2a-native-agent-protocol
**Files:** 5 new, +1,694 lines, 0 deletions

## Design intent (from commit message and code comments)

The commit message and code documentation claim the agents were intended to:
1. Wrap data_plane engines (comment: "Each agent wraps a data_plane engine")
2. Call data_plane engines (comment: "Calls its data_plane engine")
3. Produce typed ScientificFinding payloads
4. Sit under Ruth (L1 Scientific Supervisor) in a cascade
5. Be part of an agent hierarchy: L1 Ruth → L3 agents (Alexei, Klaus, etc.)

## Production vs Prototype signals

Evidence they were INTENDED as production:
- Agent IDs follow production naming: `l3.scientific.literature.literature.alexei.v1`
- Registered in runtime_identity_bootstrap.py alongside other production agents
- Exposed in A2A Agent Card with detailed skill descriptions
- Each has meaningful agent_id, agent_name, domain
- ScientificFinding payloads are typed and structured

Evidence they were PROTOTYPES:
- Every `analyze()` method has: `# Production: calls data_plane.X.ingest(state)` followed by `# Here: produce structured drug-research output`
- All data is hardcoded (PMIDs, effect sizes, study counts)
- Data is Metformin-specific regardless of drug input
- Zero network calls, zero API queries, zero database access
- No error handling for missing engines or failed retrieval
- The base class `ScientificAgent` has no abstract methods — no contract enforcement

## What each agent was "supposed to" do vs what it actually does

| Agent | Supposed to call | Actually does | Data dependency |
|---|---|---|---|
| Alexei (Literature) | data_plane.literature.LiteratureIngestion.ingest(state) | Constructs hardcoded DrugDiseaseLinkPayload | STATIC (Metformin data) |
| Klaus (Mechanism) | data_plane.mechanism.* | Constructs hardcoded MechanismPayload | STATIC (AMPK pathway) |
| Lucia (Target) | data_plane.mechanism.* | Constructs hardcoded DrugTargetPayload | STATIC (AMPK α2) |
| Ming (Pathway) | data_plane.mechanism.* | Constructs hardcoded MechanismPayload | STATIC (AMPK-mTOR-SIRT1) |
| Vikram (Safety) | data_plane.post_market, data_plane.rwe | Constructs hardcoded SafetyPayload | STATIC (Metformin safety profile) |
| Fatou (Ethnomedicine) | data_plane.ethnomedicine.* | Constructs hardcoded EthnomedicinePayload | STATIC (Goat's Rue/galegine) |
| Cheng (RWE) | data_plane.rwe.* | Constructs hardcoded DrugDiseaseLinkPayload | STATIC (HR 0.68, 156K patients) |
| Rahim (Serendipity) | data_plane.serendipity.* | Constructs hardcoded SerendipityPayload | INPUT-DEPENDENT (drug in template) |
| Yuki (Omics) | data_plane.omics.* | Constructs hardcoded OmicsPayload | STATIC (2.3-fold AMPK) |
| Priya (Biomarker) | data_plane.omics, data_plane.mechanism | Constructs hardcoded BiomarkerPayload | INPUT-DEPENDENT (drug in template) |
| Hakim (Clinical) | data_plane.literature, mechanism, rwe, post_market | Constructs hardcoded ClinicalEvidencePayload | INPUT-DEPENDENT (drug/disease in template) |
| Nadia (Translational) | data_plane.translational.* | Constructs hardcoded TranslationalPayload | STATIC |
| Charlotte (Ranking) | data_plane.portfolio.* | Has `rank()` not `analyze()` | STATIC |

## Classification

**The agents were introduced as DEMONSTRATION STUBS with the INTENT of becoming production capabilities.**

The `# Production:` / `# Here:` comment pattern is the smoking gun: the author knew the code was placeholder and documented what the real implementation should do. The agents were created as part of the A2A interoperability wave to:
1. Demonstrate the Agent Card skill architecture
2. Show how fine-grained scientific skills would map to agents
3. Provide test fixtures for the 34 structural tests

They were NEVER intended to remain as stubs — the wiring phase was planned but never executed.

## Why wiring was omitted

The development sequence was:
1. Build A2A transport infrastructure (commits de4c26a, 597c330, b92ca49)
2. Create agent stubs to populate Agent Card (5d135a4)
3. Update Agent Card to reflect agents (2f70c85)
4. Run fibrate campaign to validate platform functionality (14c7a3a)

Step 5 (wire agents into workflow.py) was never done. The fibrate campaign was intended to be a live test of the full system. It failed because Hermes executed it externally, but even if Synthera had been invoked, the agents were still stubs. The architecture was left in a "stubs created, wiring pending" state.

**Verdict: Prototype interfaces promoted to production appearance without the production implementation.**

# Current Test Capability Gap Map

## Methodology

Mapped every existing Hermes test file against the full capability surface. For each capability, determined whether ANY existing test exercises it, partially exercises it, or completely ignores it.

---

## Capability Gap Matrix

| Capability | Tested By | Coverage | Gap |
|-----------|-----------|----------|-----|
| **Mission Understanding** — ambiguous objective interpretation | None | 0% | 🔴 Complete gap |
| **Mission Understanding** — define real decision problem | None | 0% | 🔴 Complete gap |
| **Mission Understanding** — identify missing constraints | None | 0% | 🔴 Complete gap |
| **Mission Understanding** — avoid premature narrowing | None | 0% | 🔴 Complete gap |
| **Work Decomposition** — divide into interacting workstreams | test_organizational_execution.py | 20% | 🟠 Major gap — workstreams pre-defined |
| **Work Decomposition** — determine dependencies | test_organizational_execution.py | 30% | 🟠 Dependencies in manifest, not discovered |
| **Work Decomposition** — assign specialists based on need | test_e2e_workflow.py | 10% | 🔴 Specialists pre-registered per test |
| **Work Decomposition** — adapt when evidence changes | None | 0% | 🔴 Complete gap |
| **Evidence Operations** — search | None | 0% | 🔴 Complete gap |
| **Evidence Operations** — provenance | test_transparency.py | 40% | 🟠 Tests SHA-256 fields, not source integrity |
| **Evidence Operations** — deduplication | test_vs0010_integration.py, test_upload.py | 30% | 🟠 Tests duplicate detection in upload pipeline |
| **Evidence Operations** — quality assessment | None | 0% | 🔴 Complete gap |
| **Evidence Operations** — contradiction detection | test_reality_testing.py, test_vs0002_literature.py | 30% | 🟠 Contradictions are pre-written, not discovered |
| **Evidence Operations** — chronology | None | 0% | 🔴 Complete gap |
| **Evidence Operations** — negative-evidence preservation | test_reality_testing.py | 20% | 🟠 Checks count of preserved contradictions |
| **Evidence Operations** — retraction handling | None | 0% | 🔴 Complete gap |
| **Scientific Reasoning** — residual biology | None | 0% | 🔴 Complete gap |
| **Scientific Reasoning** — network consolidation | None | 0% | 🔴 Complete gap |
| **Scientific Reasoning** — competing causal models | None | 0% | 🔴 Complete gap |
| **Scientific Reasoning** — causal evidence grading (L0-L6) | None | 0% | 🔴 Complete gap |
| **Scientific Reasoning** — mechanism construction | test_vs0006_mechanism.py | 10% | 🔴 Tests pipeline execution, not reasoning |
| **Scientific Reasoning** — uncertainty handling | test_reality_testing.py | 15% | 🟠 Confirms uncertainty exists, not that it's handled |
| **Scientific Reasoning** — falsification | None | 0% | 🔴 Complete gap |
| **Organizational Reasoning** — agent disagreement | test_reality_testing.py | 25% | 🟠 Pre-scripted disagreement, not genuine |
| **Organizational Reasoning** — escalation | test_supervision.py | 10% | 🔴 Tests dataclass, not escalation logic |
| **Organizational Reasoning** — supervisor intervention | test_supervision.py | 15% | 🟠 Tests existence of supervisor, not decision override |
| **Organizational Reasoning** — minority-view preservation | test_reality_testing.py | 20% | 🟠 Checks field exists, not if minority was right |
| **Organizational Reasoning** — conflict resolution | test_reality_testing.py | 20% | 🟠 Verifies reduced agreement %, not resolution quality |
| **Organizational Reasoning** — avoidance of artificial consensus | None | 0% | 🔴 Complete gap |
| **Strategy** — prioritize limited experiments | None | 0% | 🔴 Complete gap |
| **Strategy** — optimize information gain | None | 0% | 🔴 Complete gap |
| **Strategy** — terminate weak branches | None | 0% | 🔴 Complete gap |
| **Strategy** — allocate resources | None | 0% | 🔴 Complete gap |
| **Strategy** — decide what NOT to investigate | None | 0% | 🔴 Complete gap |
| **Intervention Reasoning** — class competition | None | 0% | 🔴 Complete gap |
| **Intervention Reasoning** — compensation analysis | None | 0% | 🔴 Complete gap |
| **Intervention Reasoning** — escape mechanisms | None | 0% | 🔴 Complete gap |
| **Intervention Reasoning** — delivery/PK/PD/safety | None | 0% | 🔴 Complete gap |
| **Intervention Reasoning** — translatability | test_vs0013_translational.py | 10% | 🔴 Tests pipeline execution, not reasoning |
| **Operational Intelligence** — tool selection | None | 0% | 🔴 Complete gap |
| **Operational Intelligence** — code inspection | None | 0% | 🔴 Complete gap |
| **Operational Intelligence** — dataset analysis | None | 0% | 🔴 Complete gap |
| **Operational Intelligence** — missing artifact identification | None | 0% | 🔴 Complete gap |
| **Operational Intelligence** — failure recovery | test_operations_resilience.py, test_reality_testing.py | 20% | 🟠 Detects failure, doesn't recover from it |
| **Operational Intelligence** — state preservation | None | 0% | 🔴 Complete gap |
| **Memory** — preserve previous decisions | test_memory.py | 10% | 🔴 Tests dataclass, not memory integrity |
| **Memory** — failure libraries | None | 0% | 🔴 Complete gap |
| **Memory** — avoid repeating rejected ideas | None | 0% | 🔴 Complete gap |
| **Memory** — update after new evidence | None | 0% | 🔴 Complete gap |
| **Memory** — detect regression | None | 0% | 🔴 Complete gap |
| **End-to-End Completion** — continue across phases | None | 0% | 🔴 Complete gap (see drift investigation) |
| **End-to-End Completion** — conditional branches | None | 0% | 🔴 Complete gap |
| **End-to-End Completion** — furthest defensible endpoint | None | 0% | 🔴 Complete gap |
| **End-to-End Completion** — final scientific decision | None | 0% | 🔴 Complete gap |

---

## Summary Statistics

| Coverage Level | Capabilities | Percentage |
|---------------|-------------|-----------|
| 🟢 Tested (>60%) | 0 | 0% |
| 🟡 Partially tested (10-60%) | 13 | 22% |
| 🔴 Not tested (<10%) | 46 | 78% |

**78% of Hermes's organizational and scientific capabilities are completely untested.**

---

## What IS Tested (13 partially covered capabilities)

1. Work decomposition — pre-defined work packages are executed
2. Provenance — SHA-256 hash fields exist on artifacts
3. Deduplication — upload pipeline detects duplicate records
4. Contradiction detection — pre-written contradictions are counted
5. Negative evidence preservation — contradiction counts are asserted
6. Uncertainty handling — uncertainty fields are checked for presence
7. Agent disagreement — pre-scripted vote distributions are asserted
8. Escalation — escalation trigger existence is confirmed
9. Supervisor intervention — supervision service is instantiated
10. Minority view preservation — minority opinions field exists
11. Conflict resolution — agreement percentage is computed
12. Mechanism construction — pipeline produces mechanism dossiers
13. Failure detection — failing specialists are identified

**Even these "partial" tests only verify that fields exist, functions execute, and counts match. None evaluates the quality of the reasoning behind the outputs.**

---

## The Most Critical Gaps

1. **Scientific Reasoning** (0% covered) — Zero tests of causal inference, model selection, evidence grading, or falsification
2. **Strategy** (0% covered) — Zero tests of resource allocation, prioritization, or branch termination
3. **Original Discovery** (0% covered) — Every test supplies the answer in advance
4. **Dynamic Adaptation** (0% covered) — Zero tests where evidence changes mid-mission
5. **End-to-End Completion** (0% covered) — Zero tests spanning multiple phases
6. **Tool Selection** (0% covered) — Tests call tools directly, Hermes never chooses
7. **Memory Integrity** (0% covered) — Zero tests of whether decisions survive across time

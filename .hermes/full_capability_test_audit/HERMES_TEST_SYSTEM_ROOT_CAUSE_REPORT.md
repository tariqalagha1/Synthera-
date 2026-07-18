# Hermes Test System — Root Cause Report

**Investigation:** Why are Hermes test cases checklist-driven workflows rather than realistic multilayer scientific campaigns?

**Final Verdict:** CHECKLIST-DOMINATED TESTING

**Repair Verdict:** MULTIFACTOR TEST-SYSTEM REPAIR

---

## What We Found

Hermes has 38 test files in its Discovery-Engine test suite. Every single one tests **structural correctness**, not **scientific reasoning**.

The most ambitious tests (`test_organizational_execution.py`, 1677 lines; `test_reality_testing.py`, 1739 lines) are the most instructive — because they reveal the pattern most clearly: even when simulating "conflict," "uncertainty," "failure," and "reality," every condition is **pre-written** as hard-coded strings in specialist plugins. The organization navigates pre-scripted turbulence, not genuine uncertainty.

---

## The Dominant Pattern

Every test follows this structure:

```
1. Create a WorkflowState with pre-supplied hypothesis
   state.input_context = {"drug_name": "metformin", "disease_name": "cancer", ...}
   
2. Register specialist plugins with pre-written outputs
   ConflictingLiteratureSpecialist.execute() → returns hard-coded contradictions
   FailingSpecialist.execute() → returns hard-coded empty/malformed result
   
3. Execute the pipeline
   result = engine.execute_manifest(manifest)
   
4. Assert structural correctness
   assert state.stage == COMPLETE
   assert len(artifacts) == N
   assert vote.distribution["APPROVE"] == 3
   assert confidence == pytest.approx(0.62)
```

**What this tests:** That the code runs, states transition, votes are counted, artifacts contain expected fields.

**What this does NOT test:** Whether the science was correct, whether the organization detected real vs. artificial contradiction, whether resources were intelligently allocated, whether the right model was selected.

---

## The 38-Test Classification

| Test Type | Count | Files |
|-----------|-------|-------|
| **UNIT TESTS** (dataclass/type validation) | 15 | test_committee.py, test_memory.py, test_constitution.py, test_workforce.py, test_executive.py, test_federation.py, test_planning.py, test_upload.py, test_review_queue.py, test_p003_reports.py, test_p101_admin_console.py, test_onboarding.py, test_identity.py, test_billing.py, test_sso_wizard.py, test_registries.py, test_p3_scope.py, test_hardening.py, test_commercial.py |
| **WORKFLOW TESTS** (pipeline execution verification) | 10 | test_e2e_workflow.py, test_vs0002_literature.py, test_vs0003_ethnomedicine.py, test_vs0004_rwe.py, test_vs0005_serendipity.py, test_vs0006_mechanism.py, test_vs0007_portfolio.py, test_vs0008_enterprise.py, test_vs0010_integration.py, test_vs0011_regulatory.py, test_vs0012_omics.py, test_vs0013_translational.py |
| **INTEGRATION TESTS** (cross-layer verification) | 2 | test_orchestration.py, test_supervision.py |
| **ORGANIZATIONAL TESTS** (multi-layer execution) | 2 | test_organizational_execution.py, test_reality_testing.py, test_vs0009_collaboration.py |
| **RESILIENCE TESTS** | 1 | test_operations_resilience.py |
| **TRANSPARENCY TESTS** | 1 | test_transparency.py |

**ZERO scientific reasoning tests. ZERO adversarial campaigns. ZERO discovery tests where the answer is unknown.**

---

## The Two "Organizational" Tests: Deeper Analysis

### test_organizational_execution.py (1677 lines)

**What it does:** Executes all 9 organizational layers (Constitution→Executive→Committee→Supervisors→Orchestrator→Planner→Workforce→Memory→Federation) for a drug repurposing mission (metformin→cancer).

**How it tests:** Every specialist plugin returns hard-coded strings:
```python
"key_findings": [
    "Metformin associated with 30-40% cancer incidence reduction...",
    "AMPK/mTOR pathway is primary hypothesized mechanism...",
]
```

**What a single agent does:** The test creates WorkPackage objects, assigns them to specialist plugins, runs them through the orchestrator, then asserts:
```python
assert record.packages_completed == expected_packages
assert len(artifacts) >= expected_artifact_count
```

**Classification:** WORKFLOW TEST, not organizational. Multiple agents execute, but they're all returning pre-written answers. No agent discovers anything. No agent disagrees with another unless the script pre-writes the disagreement. The committee votes are asserted against expected counts.

### test_reality_testing.py (1739 lines)

**What it does:** 8 scenario groups (A-H) that test organizational behavior under stress.

**How it tests:** Specialist plugins with hard-coded conflicting/uncertain/failing outputs:
- `ConflictingLiteratureSpecialist` — returns pre-written contradictory literature
- `UncertainMechanismSpecialist` — returns pre-written low-confidence mechanisms
- `FailingSpecialist` — returns empty/malformed/exception
- `MissingProvenanceSpecialist` — deliberately omits provenance hash
- `SuppressedEvidenceSpecialist` — pre-written contradictory evidence

**The test asserts:**
```python
assert conf.contradictions_preserved >= 2
assert consensus.agreement_pct == pytest.approx(60.0, abs=15.0)
assert committee.decision == CommitteeDecision.APPROVE_WITH_RESERVATIONS
```

**Classification:** WORKFLOW TEST with injected turbulence, not organizational. The turbulence is scripted. The expected outcome is pre-computed. The test verifies that the code correctly navigates known obstacles, not that the organization intelligently responds to genuine surprise.

---

## The 16 Failure Hypotheses — All Confirmed

| Hypothesis | Confirmed? | Evidence |
|-----------|-----------|----------|
| **A. Checklist Testing** | ✅ CONFIRMED | All tests assert field counts, state values, artifact presence. No test evaluates reasoning quality. |
| **B. Predetermined Scientific Path** | ✅ CONFIRMED | Every test supplies the full hypothesis: drug name, disease, mechanism, expected outcome. |
| **C. No Hidden Information** | ✅ CONFIRMED | All evidence is hard-coded in specialist plugin code. Nothing is hidden. Nothing requires discovery. |
| **D. No Adversarial Evidence** | ✅ CONFIRMED | Even "conflicting" specialists return clearly-labeled contradictions. No misleading, retracted, or confounded sources. |
| **E. No Genuine Agent Conflict** | ✅ CONFIRMED | Agent disagreements are pre-written strings. The committee vote distribution is asserted against expected values. |
| **F. No Cross-Layer Feedback** | ✅ CONFIRMED | Each specialist returns independent pre-written output. No layer's finding forces revision in another layer. |
| **G. No Dynamic Evidence Injection** | ✅ CONFIRMED | All evidence is loaded before execution. Nothing changes mid-mission. |
| **H. No Resource Constraints** | ✅ CONFIRMED | No budget, specialist, time, or experiment limits. No prioritization required. |
| **I. No Failure Recovery** | ✅ CONFIRMED | `FailingSpecialist` returns empty — the test asserts it was detected. But the system doesn't RECOVER — it just flags the failure. |
| **J. No Memory Challenge** | ✅ CONFIRMED | No test checks whether previously rejected evidence is later restored, or whether decisions survive state transitions. |
| **K. No Tool-Selection Challenge** | ✅ CONFIRMED | The test doesn't have Hermes decide which tool to use. Tools are called directly in test code. |
| **L. No Original Discovery Requirement** | ✅ CONFIRMED | The hypothesis (metformin→cancer, AMPK mechanism) is provided in the test setup. |
| **M. No Negative Outcome Path** | ✅ CONFIRMED | Every test expects APPROVE or APPROVE_WITH_RESERVATIONS. No test rewards TERMINATE or REJECT. |
| **N. Mock Organizational Complexity** | ✅ CONFIRMED | Multiple agents execute sequentially. No parallel independent workstreams. |
| **O. Artifact-Oriented Scoring** | ✅ CONFIRMED | Success = correct state, correct counts, correct vote distribution. |
| **P. No End-to-End Continuity** | ✅ CONFIRMED | Each test is one phase. No test spans the full TDTE pipeline. |

---

## Why This Happened

The test system was built to validate **code correctness**, not **organizational intelligence**.

When building the Synthera codebase, the natural first tests were:
1. Does the committee count votes correctly?
2. Does the orchestrator execute work packages in the right order?
3. Does the state machine reject invalid transitions?
4. Does the constitution audit produce the right number of checks?

These are legitimate software engineering tests. But they were never supplemented with scientific reasoning tests. The "organizational" and "reality" tests were add-ons that simulated turbulence within the same structural-testing paradigm — pre-written obstacles, known outcomes, assertion-based pass/fail.

**The test system tests whether Hermes can execute code. It does not test whether Hermes can do science.**

---

## What a Single Competent Agent Could Pass

Every existing test could be passed by a single Python script that:
1. Creates the required objects
2. Calls the required functions
3. Asserts the expected return values

No test requires multi-agent coordination. No test requires scientific discovery. No test requires handling genuine uncertainty. No test requires intelligence.

---

## Final Verdict

**CHECKLIST-DOMINATED TESTING**

Current tests validate that the system's components work correctly in isolation and in pre-scripted workflows. They are excellent at what they test (code correctness). They are absent for what they don't test (scientific and organizational intelligence).

To claim that Hermes has been "organizationally validated" or "scientifically validated" based on current tests would be incorrect. The tests validate the **plumbing**, not the **intelligence**.

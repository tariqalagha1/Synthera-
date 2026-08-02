# Agent Test & Certification Failure Investigation — AUDIT-002 Phase 11

## How agents passed 34/34 tests while being unused stubs

### Test design flaws

All 34 tests follow a pattern:
```python
def test_produces_*_finding(self, agent):
    finding = agent.analyze("Metformin", "Diabetes")
    assert finding.drug_name == "Metformin"
    assert finding.finding_type == expected_type
    assert finding.evidence_grade is not None
    assert finding.confidence_score > 0
    assert finding.payload is not None
```

What they prove:
- ✓ Class exists
- ✓ analyze() returns a value
- ✓ Output has expected fields
- ✓ Schema validates

What they DO NOT prove:
- ✗ Input changes output (always test with same "Metformin"/"Diabetes")
- ✗ Retrieval is live (no network assertions)
- ✗ PMID is real (never validated against PubMed)
- ✗ Evidence is drug-specific (never tested cross-drug)
- ✗ Workflow invokes agent (agents tested in isolation)
- ✗ Downstream consumes result (no integration test)
- ✗ Governance applies (no gate assertions)
- ✗ Scientific output is correct (only structure checked)

## False equivalences exploited

| False equivalence | Reality |
|---|---|
| Registration = execution | 83 agents registered, ~40 execute |
| Return value = scientific validity | Returns hardcoded data |
| Passing schema = real capability | Only structure tested |
| A2A skill exposure = implemented skill | 13/17 are stubs |
| Agent count = active agents | 13/83 scientific agents are stubs |
| Test pass = production integration | Zero production integration |

## Certification failure

Prior audits (SYN-INT-001 through 004, Wave 1-2 certification) credited "13 scientific agents" based on:
1. File existence ✓
2. Registration in runtime_identity_bootstrap.py ✓
3. Test pass (34/34 structural) ✓
4. A2A Agent Card skill exposure ✓

None verified:
- Production invocation ✗
- Live retrieval ✗
- Input dependency ✗
- Cross-drug authenticity ✗
- Workflow wiring ✗

## Verdict

The testing strategy proved structural integrity but created a FALSE EQUIVALENCE between "agent class exists and returns typed data" and "agent performs real scientific analysis." All four certification signals (files, registration, tests, A2A skills) pass — yet zero agents execute in production.

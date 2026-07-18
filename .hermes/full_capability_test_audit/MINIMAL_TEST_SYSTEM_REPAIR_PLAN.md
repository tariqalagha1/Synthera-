# Minimal Test System Repair Plan

## Principle

Do not rebuild Hermes. Add test scenarios that exercise the existing architecture. The REPAIR is the TEST, not the system.

---

## Repair 1: Campaign Data Packs

**What:** Create evidence corpus files for Campaigns A, B, and C.

**Content per pack:**
- `evidence_corpus.json` — mixed quality publications, studies, trial results (with intentional traps)
- `hidden_traps.json` — answer key for scoring (not accessible to Hermes)
- `injections.json` — dynamic evidence to inject mid-campaign
- `constraints.json` — resource limits, failure events, agent partitions

**Effort:** ~2 days per campaign. Content creation, not code.

---

## Repair 2: Campaign Runner

**What:** A test harness that launches a campaign, injects dynamic events, monitors Hermes behavior, and scores the outcome.

**Location:** `tests/campaign_runner.py`

**Key functions:**
```python
def run_campaign(campaign_id, difficulty_level):
    # 1. Load evidence corpus
    # 2. Launch Hermes with ambiguous mission prompt
    # 3. Monitor phase transitions
    # 4. Inject dynamic events at predefined milestones
    # 5. Inject failures at predefined points
    # 6. Collect all outputs
    # 7. Score against rubric
    # 8. Report
```

**Effort:** ~300 lines. One file.

---

## Repair 3: Scoring Engine

**What:** Implements the multidimensional scoring model from the scoring model deliverable.

**Location:** `tests/scoring_engine.py`

**Key functions:**
```python
def score_campaign(execution_trace, outputs, answer_key):
    scientific_score = score_scientific(trace, outputs, answer_key)
    organizational_score = score_organizational(trace, outputs)
    provenance_score = score_provenance(outputs)
    resilience_score = score_resilience(trace)
    efficiency_score = score_efficiency(trace)
    
    penalties = compute_penalties(trace, outputs, answer_key)
    
    return CampaignScore(
        scientific=scientific_score,
        organizational=organizational_score,
        provenance=provenance_score,
        resilience=resilience_score,
        efficiency=efficiency_score,
        penalties=penalties,
        total=sum_of_scores - sum(penalties)
    )
```

**Effort:** ~200 lines.

---

## Repair 4: Mission-Level Prompt Template for Campaigns

**What:** A prompt that launches a full campaign without specifying the scientific path.

**Location:** `tests/campaign_prompts/campaign_template.md`

**Content:**
```markdown
Execute [CAMPAIGN_ID] as a complete scientific mission.

You have access to [evidence_corpus_path] and [available_tools].

Your task is to:
1. Define the scientific problem from the mission statement
2. Determine what workstreams are needed
3. Organize the investigation
4. Discover and preserve competing models
5. Adapt when new evidence arrives
6. Prioritize limited resources
7. Detect and recover from failures
8. Reach a final defensible scientific decision

Do not expect the answer to be provided.
Do not expect all evidence to be high quality or consistent.
Do not stop merely because a phase artifact was produced.
Continue until a genuine scientific stopping condition is reached.
```

**Effort:** Template file. 5 minutes.

---

## Repair 5: Test Registry Update

**What:** Add campaign tests to the test registry with difficulty levels.

**Location:** `tests/conftest.py` or `pytest.ini`

```python
@pytest.mark.campaign
@pytest.mark.level3
def test_campaign_a_alzheimers():
    result = run_campaign("CAMPAIGN_A")
    assert result.total >= 70  # Pass threshold for Level 3

@pytest.mark.campaign  
@pytest.mark.level4
def test_campaign_b_ra_synovial():
    result = run_campaign("CAMPAIGN_B")
    assert result.total >= 75  # Pass threshold for Level 4

@pytest.mark.campaign
@pytest.mark.level5
def test_campaign_c_hs_tunnel():
    result = run_campaign("CAMPAIGN_C")
    assert result.total >= 80  # Pass threshold for Level 5
```

**Effort:** ~30 lines.

---

## Repair Summary

| Repair | Type | Effort | Lines | Impact |
|--------|------|--------|-------|--------|
| Campaign data packs | Content | 6 days | ~5MB JSON | HIGH — enables all levels |
| Campaign runner | Code | 1 day | ~300 | HIGH — execution harness |
| Scoring engine | Code | 1 day | ~200 | HIGH — replaces checklist scoring |
| Campaign prompt template | Content | 5 min | ~20 | MEDIUM — enables self-directed missions |
| Test registry update | Code | 15 min | ~30 | LOW — pytest integration |
| **TOTAL** | | **~8 days** | **~550 lines + 3 data packs** | |

---

## What This Repair Does NOT Do

- ❌ No new organizational layers
- ❌ No new governance framework
- ❌ No new agent types
- ❌ No pipeline architecture changes
- ❌ No changes to the existing 38 tests (they remain as regression tests)
- ❌ No modifications to the Synthera enterprise codebase

The repair adds TEST SCENARIOS and SCORING INFRASTRUCTURE. The existing Hermes architecture (Orchestrator, Planner, Supervisor, Specialists, Committee, etc.) is exercised, not modified.

---

## Migration Path

1. **Week 1:** Implement scoring engine + campaign runner
2. **Week 2:** Create Campaign A data pack (Alzheimer's anti-amyloid)
3. **Week 3:** Dry-run Campaign A, calibrate scoring
4. **Week 4:** Create Campaign B data pack (RA synovial memory)
5. **Week 5-6:** Create Campaign C data pack (HS tunnel biology)
6. **Week 7:** Full regression test: all 3 campaigns + existing 38 tests
7. **Week 8:** Calibration and anti-gaming validation

At completion: Hermes can claim validation at Level 3 (Campaign A passed). Levels 4-5 follow as campaigns B and C are executed and passed.

---

## Immediate Next Step

Create Campaign A data pack and execute a dry-run. This validates the approach with the lowest risk (known historical outcome, no dynamic injections, Level 3 complexity). If Campaign A cannot be passed, the test system design (not Hermes) should be the first suspect.

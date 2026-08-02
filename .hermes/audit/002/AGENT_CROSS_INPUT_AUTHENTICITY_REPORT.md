# Cross-Input Authenticity Report — AUDIT-002 Phase 4

## Test design

Three inputs tested on all 13 agents:
- Input A: Fenofibrate + Prediabetes
- Input B: Aspirin + Alzheimer's Disease
- Input C: Ibuprofen + Migraine

## Results by agent

| Agent | Payload hash identical? | Drug name varies? | Summary varies? | Classification |
|---|---|---|---|---|
| LiteratureAnalysis | YES | YES | YES (template) | TEMPLATE_SUBSTITUTION_ONLY |
| MechanismAnalysis | YES | YES | YES (template) | TEMPLATE_SUBSTITUTION_ONLY |
| TargetIdentification | YES | YES | YES (template) | TEMPLATE_SUBSTITUTION_ONLY |
| PathwayMapping | YES | YES | YES (template) | TEMPLATE_SUBSTITUTION_ONLY |
| SafetyAnalysis | YES | YES | YES (template) | TEMPLATE_SUBSTITUTION_ONLY |
| Ethnomedicine | YES | YES | YES (template) | TEMPLATE_SUBSTITUTION_ONLY |
| RealWorldEvidence | YES | YES | YES (template) | TEMPLATE_SUBSTITUTION_ONLY |
| Serendipity | NO | YES | YES (template) | TEMPLATE_SUBSTITUTION_ONLY (drug in payload) |
| OmicsAnalysis | YES | YES | YES (template) | TEMPLATE_SUBSTITUTION_ONLY |
| BiomarkerDiscovery | NO | YES | YES (template) | TEMPLATE_SUBSTITUTION_ONLY (drug in payload) |
| ClinicalEvidenceGrading | NO | YES | YES (template) | TEMPLATE_SUBSTITUTION_ONLY (drug/disease in payload) |
| TranslationalAssessment | YES | YES | YES (template) | TEMPLATE_SUBSTITUTION_ONLY |
| CandidateRanking | N/A | N/A | N/A | NOT_EXECUTABLE (no analyze()) |

## Nature of fake values

All fake values are **explicit string/numeric literals** in the source code:
- PMIDs: `["38001234", "38001567", "38001890"]` — explicit list literals
- Effect sizes: `"HR 0.72 (95% CI 0.58–0.89)"` — hardcoded string
- Study counts: `47` — hardcoded integer
- Confidence scores: `0.72`, `0.78`, `0.85` — hardcoded floats
- Mechanism descriptions: full paragraph strings

Values are NOT:
- Generated from LLM calls
- Retrieved from APIs
- Randomized
- Cached from prior retrieval
- Derived from test fixtures

The Serendipity and BiomarkerDiscovery agents have `drug` in a payload string field, making their hash vary — but the scientific content (mechanism, study counts, evidence) is still identical.

## Evidence of Metformin-specific fabrication

The EthnomedicineAgent is the definitive proof. It references:
- "Galega officinalis (Goat's Rue)" — the plant that led to metformin
- "Galegine" — the guanidine derivative that is the direct chemical precursor to metformin

This data is valid for Metformin and ONLY Metformin. When called with Fenofibrate (a fibrate drug with no ethnomedicine history), it still outputs Galega officinalis and galegine. This is objectively false for any non-metformin drug.

**Verdict: ALL 13 agents produce fabricated scientific output. 10 are fully static. 3 vary only in template-substituted drug names. Zero perform genuine input-dependent analysis.**

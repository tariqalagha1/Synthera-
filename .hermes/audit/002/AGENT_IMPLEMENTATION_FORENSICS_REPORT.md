# Agent Implementation Forensics — AUDIT-002 Phase 3 Summary

## Key finding: ALL agents are hardcoded with Metformin-specific data

Every agent's `analyze()` method constructs a payload with data specific to **Metformin** — not the input drug. The `drug` parameter is only used for templating the summary string. The evidence (PMIDs, effect sizes, mechanisms, safety profiles, ethnomedicine origins) is identical across all inputs.

## Metformin-specific data in stubs

| Agent | Metformin-specific data |
|---|---|
| LiteratureAnalysis | AMPK activation mechanism, PMIDs about metformin |
| MechanismAnalysis | AMPK activator / mitochondrial complex I inhibitor |
| TargetIdentification | AMPK α2 subunit (PRKAA2), Metformin as known ligand |
| PathwayMapping | AMPK-mTOR-SIRT1 axis |
| SafetyAnalysis | GI intolerance (20-30%), lactic acidosis, B12 deficiency — classic metformin profile |
| Ethnomedicine | Galega officinalis (Goat's Rue), galegine — precursor to METFORMIN |
| RWE | HR 0.68, 156K patients — classic metformin RWE literature |
| Serendipity | "Anti-neoplastic effect beyond diabetes" — metformin cancer literature |
| Omics | AMPK upregulation 2.3-fold — metformin omics |
| Biomarker | p-AMPK(Thr172) ratio — metformin PD biomarker |
| ClinicalEvidence | 6 evidence domains, 60+ year safety — metformin |
| Translational | 500-2000 mg/day, 505(b)(2) — metformin dosing |
| CandidateRanking | Generic available, LOW risk — metformin profile |

## Maturity distribution

- **STATIC_DEMO:** 10 agents — payload hashes identical across 3 drug inputs
- **INPUT_DEPENDENT_STUB:** 3 agents — hash varies but data still hardcoded (drug name in payload fields but scientific content unchanged)
- **BROKEN:** 1 agent — CandidateRankingAgent has `rank()` not `analyze()`, crashes when called via dispatch_to_agent()

## What 0/13 agents do:
- Make network calls
- Query databases
- Call data_plane engines (despite comment claiming they do)
- Produce drug-specific scientific evidence
- Handle errors
- Persist results
- Produce audit trails

## What 13/13 agents do:
- Construct hardcoded payloads with Metformin data
- Template-substitute the drug and disease name into summary strings
- Return structurally valid ScientificFinding objects
- Pass structural tests (34/34)

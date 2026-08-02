# COMBINED_WAVE_DOMAIN_CAPABILITY_MAP.md
## SYN-GOVERNED-A2A-RECOVERY-WAVE-003-004-COMBINED
### Domain Capability Map — All 13 Scientific Domains

| # | Domain | Agent | LiveDataService Method | API Source | Status |
|---|---|---|---|---|---|
| 1 | Literature | Alexei | acquire_literature() | EuropePMC | ✅ EXISTS (W001) |
| 2 | Mechanism | Klaus | acquire_mechanism() | ChEMBL + UniProt | ✅ EXISTS (W002) |
| 3 | Target | Lucia | acquire_target() | ChEMBL + UniProt + OT | ✅ BUILT (W002) |
| 4 | Pathway | Ming | acquire_pathway() | EuropePMC + ChEMBL | ✅ BUILT (W002) |
| 5 | Safety | Vikram | acquire_safety() | PubMed + ChEMBL + PubChem | ✅ BUILT (W003) |
| 6 | Ethnomedicine | Fatou | acquire_ethnomedicine() | PubMed | ✅ EXISTS |
| 7 | RWE | Cheng | acquire_rwe() | PubMed | ✅ EXISTS |
| 8 | Serendipity | Rahim | acquire_serendipity() | PubMed | ✅ EXISTS |
| 9 | Omics | Yuki | acquire_omics() | PubMed | ✅ EXISTS |
| 10 | Biomarker | Priya | omics + literature query | EuropePMC + PubMed | ✅ BUILT (W003) |
| 11 | Clinical Grading | Hakim | literature + rwe query | EuropePMC + PubMed | ✅ BUILT (W003) |
| 12 | Translational | Nadia | acquire_translational() | PubMed | ✅ EXISTS |
| 13 | Ranking | Charlotte | cross-domain aggregation | All evidence | ✅ BUILT (W003) |

**All 13 domains have live data sources. Zero fabrications.**

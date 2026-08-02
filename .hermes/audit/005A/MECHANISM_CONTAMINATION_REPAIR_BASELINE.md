# Mechanism Contamination Repair Baseline — RECOVERY-001 Phase 1

## Environment
- **Repository:** /data/workspace/Synthera-2
- **Branch:** fix/canonical-mechanism-contamination (created from 23cd523)
- **HEAD:** 23cd523
- **mechanism.py pre-fix hash:** 8976512d60323554
- **Python:** 3.13.14

## Affected file
- `src/synthera/data_plane/mechanism.py` (694 lines)

## Four contaminated locations (pre-fix)
| Line | Location | Default |
|---|---|---|
| 189 | `_classify_drug()` | `return "AMPK"` |
| 192 | `_get_pathways()` | `KNOWN_PATHWAYS["AMPK"]` fallback |
| 228 | `BiologicalProcessNode.identify()` | `drug_class = "AMPK"` |
| 237 | `BiologicalProcessNode.identify()` | `PROCESS_MAP["AMPK"]` fallback |

## Downstream consumers of mechanism output
- node_synthesis (SynthesisEngine)
- node_ranking
- node_portfolio
- node_human_review
- node_publication
- GovernanceDecision

## Pre-fix test baseline
- test_interoperability_plane.py: 48/49 pass (1 pre-existing: msgpack serialization)
- test_scientific_agents.py: 34/34 pass
- Total: 82/83 pass (1 pre-existing failure)

## Mechanism outputs marked: REVALIDATION_REQUIRED
All mechanism-derived outputs produced before this repair on branch feat/a2a-native-agent-protocol.

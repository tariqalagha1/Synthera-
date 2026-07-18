"""CorrelationAgent — identifies relationships across datasets and domains.

Domain: MINING_CORRELATION
Inputs: extracted_facts, mined_patterns
Outputs: correlation_results, cross_domain_links
"""

from __future__ import annotations

from typing import Any

from synthera.enterprise.mining.mining_types import (
    ExtractedFact,
    MinedPattern,
    NormalizedRecord,
)
from synthera.enterprise.mining.pattern_mining import PatternMiningEngine
from synthera.enterprise.mining.relationship_graph import RelationshipGraph
from synthera.enterprise.orchestration.orchestration_types import (
    SpecialistCapability,
    SpecialistPlugin,
)


class CorrelationAgent(SpecialistPlugin):
    """Discovers cross-dataset and cross-domain relationships via correlation
    mining and relationship graph construction."""

    @property
    def capability(self) -> SpecialistCapability:
        return SpecialistCapability(
            name="CorrelationAgent",
            description="Identifies relationships across datasets and domains",
            domain="MINING_CORRELATION",
            version="1.0.0",
            input_artifacts=["extracted_facts", "mined_patterns"],
            output_artifacts=["correlation_results", "cross_domain_links"],
        )

    def execute(self, inputs: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        """Run correlation analysis and build cross-domain relationship links.

        Args:
            inputs: 'extracted_facts' and 'mined_patterns' (lists of dicts).
            context: Execution context (tenant_id, etc.).

        Returns:
            Dict with 'artifacts' and 'metadata'.
        """
        try:
            fact_dicts = inputs.get("extracted_facts", [])
            pattern_dicts = inputs.get("mined_patterns", [])

            if not isinstance(fact_dicts, list):
                fact_dicts = []
            if not isinstance(pattern_dicts, list):
                pattern_dicts = []

            tenant_id = context.get("tenant_id", "")

            # Rebuild facts
            facts: list[ExtractedFact] = []
            for d in fact_dicts:
                try:
                    facts.append(ExtractedFact(**d))
                except Exception:
                    continue

            # Rebuild patterns
            patterns: list[MinedPattern] = []
            for d in pattern_dicts:
                try:
                    patterns.append(MinedPattern(**d))
                except Exception:
                    continue

            # Build relationship graph for cross-domain links
            # Prefer injected graph from context; fall back to in-memory for backward compat
            graph = context.get("graph")
            if graph is None:
                from synthera.enterprise.mining.relationship_graph import RelationshipGraph
                graph = RelationshipGraph()
            graph.build_from_extraction(facts, tenant_id=tenant_id)
            graph.build_from_patterns(patterns, tenant_id=tenant_id)

            # Collect cross-domain links: edges between different node types
            cross_domain_links: list[dict] = []
            edges = getattr(graph, "_edges", {})
            nodes = getattr(graph, "_nodes", {})
            for edge_id, edge in edges.items():
                source_node = nodes.get(edge.source_id)
                target_node = nodes.get(edge.target_id)
                if source_node and target_node and source_node.node_type != target_node.node_type:
                    cross_domain_links.append({
                        "edge_id": edge_id,
                        "edge_type": edge.edge_type.value,
                        "source": {
                            "node_id": edge.source_id,
                            "node_type": source_node.node_type.value,
                            "label": source_node.label,
                        },
                        "target": {
                            "node_id": edge.target_id,
                            "node_type": target_node.node_type.value,
                            "label": target_node.label,
                        },
                    })

            # Run correlation mining via PatternMiningEngine
            # Derive numeric records and field pairs from facts for correlation
            pm_engine = PatternMiningEngine()
            correlation_patterns: list[MinedPattern] = []

            field_pairs = _infer_correlation_field_pairs(facts)
            if field_pairs:
                # Convert facts to dict records for correlation mining
                fact_records: list[dict] = [f.to_dict() for f in facts]
                correlation_patterns = pm_engine.mine_correlations(
                    records=fact_records,
                    field_pairs=field_pairs,
                )

            correlation_dicts: list[dict] = [p.to_dict() for p in correlation_patterns]

            return {
                "artifacts": correlation_dicts,
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "tenant_id": tenant_id,
                    "total_correlations": len(correlation_patterns),
                    "total_cross_domain_links": len(cross_domain_links),
                    "cross_domain_links": cross_domain_links,
                },
            }
        except Exception:
            return {
                "artifacts": [],
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "cross_domain_links": [],
                    "error": "Correlation analysis failed",
                },
            }


def _infer_correlation_field_pairs(
    facts: list[ExtractedFact],
) -> list[tuple[str, str]]:
    """Infer field pairs for correlation analysis from fact entity types.

    Returns up to a few sensible pairings of entity-type fields.
    """
    # Collect entity values grouped by entity type
    type_values: dict[str, list[str]] = {}
    for f in facts:
        etype = f.entity_type.value if hasattr(f.entity_type, "value") else str(f.entity_type)
        type_values.setdefault(etype, []).append(f.entity_value)

    # Build unique types list
    types = list(type_values.keys())
    if len(types) < 2:
        return []

    # Return pairs of types (first values for each)
    pairs: list[tuple[str, str]] = []
    for i in range(min(len(types), 5)):
        for j in range(i + 1, min(len(types), 5)):
            pairs.append((types[i], types[j]))

    return pairs

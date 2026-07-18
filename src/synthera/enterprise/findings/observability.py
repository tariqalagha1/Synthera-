"""Track C: Scientific Lineage, Audit, and Observability.

Observability layer built on top of the EventStore. Provides:
  C1 — chain_path_view: formatted hop-by-hop chain path
  C2 — get_finding_lineage: ancestor/descendant/sibling graph
  C3 — hypothesis_view: full lifecycle of a hypothesis
  C4 — get_asset_evolution: asset state transitions over time
  C5 — route_decision_view: all route outcomes for a chain
  C6 — build_audit_log: immutable audit trail
  C7 — mission_dashboard: aggregate mission statistics
  C8 — executive_view: top-level decision summary
  C9 — rebuild_from_events: prove complete state reconstruction

All functions operate solely on public EventStore data and public types.
No imports from router/controller/adapter internals.
"""

from __future__ import annotations

from typing import Any

from synthera.enterprise.findings.event_store import (
    ChainEvent,
    ChainEventTypeV2,
    EventStore,
)
from synthera.enterprise.findings.engine_adapters import Engine


# ═══════════════════════════════════════════════════════════════════════
# C1 — Chain Path View
# ═══════════════════════════════════════════════════════════════════════

def chain_path_view(events: list[ChainEvent]) -> str:
    """Format a human-readable chain path from a list of events.

    Output format:
      Evidence → Evidence → Mechanism → Asset → Mechanism → Asset

    Each hop shows: depth, source/target engine, finding type (from payload),
    action type, rule ID, authorization result status.

    Events are sorted by timestamp before rendering.
    """
    sorted_events = sorted(events, key=lambda e: e.timestamp)

    lines: list[str] = []
    lines.append("╔══════════════════════════════════════════════════════════════╗")
    lines.append("║  SCIENTIFIC CHAIN PATH VIEW                                  ║")
    lines.append("╠══════════════════════════════════════════════════════════════╣")

    hop_num = 0
    previous_target: str = ""

    for event in sorted_events:
        event_type_str = event.event_type.value.replace("SYNTHERA_", "")

        if event.event_type == ChainEventTypeV2.FINDING_CREATED:
            engine_label = event.source_engine or event.payload.get("source_engine", "")
            finding_type = event.payload.get("finding_type", event.scientific_subject or "—")
            lines.append(
                f"  ● FINDING | depth={event.depth} engine={engine_label} "
                f"type={finding_type} subject={event.scientific_subject or '—'}"
            )

        elif event.event_type == ChainEventTypeV2.HYPOTHESIS_EXECUTED:
            hop_num += 1
            src = event.source_engine or "—"
            tgt = event.target_engine or "—"
            lines.append(
                f"  ═══ HOP {hop_num} ═══ {src} ──▶ {tgt}"
            )
            lines.append(
                f"      depth={event.depth} | rule={event.rule_id or '—'} "
                f"rev={event.rule_revision} | action={event.action_type or event.payload.get('action_type', '—')}"
            )
            lines.append(
                f"      auth_status={event.authorization_status or event.payload.get('authorization_status', 'PENDING')} "
                f"| result={event.payload.get('result_status', '—')}"
            )
            previous_target = tgt

        elif event.event_type == ChainEventTypeV2.ROUTE_MATCHED:
            tgt = event.target_engine or event.payload.get("target_engine", "—")
            lines.append(
                f"  ▸ ROUTE MATCHED → {tgt} | rule={event.rule_id or '—'} "
                f"rev={event.rule_revision}"
            )

        elif event.event_type == ChainEventTypeV2.ROUTE_REJECTED:
            reason = event.governance_decision or event.payload.get("reason", "—")
            lines.append(
                f"  ✗ ROUTE REJECTED | rule={event.rule_id or '—'} "
                f"reason={reason}"
            )

        elif event.event_type == ChainEventTypeV2.HYPOTHESIS_GENERATED:
            lines.append(
                f"  ◇ HYPOTHESIS GENERATED | id={event.source_hypothesis_id or '—'} "
                f"depth={event.depth}"
            )

        elif event.event_type == ChainEventTypeV2.HYPOTHESIS_AUTHORIZED:
            lines.append(
                f"  ✓ HYPOTHESIS AUTHORIZED | id={event.source_hypothesis_id or '—'} "
                f"auth={event.authorization_status or 'APPROVED'}"
            )

        elif event.event_type == ChainEventTypeV2.HYPOTHESIS_REJECTED:
            reason = event.governance_decision or event.payload.get("reason", "—")
            lines.append(
                f"  ✗ HYPOTHESIS REJECTED | id={event.source_hypothesis_id or '—'} "
                f"reason={reason}"
            )

        elif event.event_type == ChainEventTypeV2.ENGINE_RESULT_RECEIVED:
            status = event.payload.get("result_status", "—")
            lines.append(
                f"  ◈ RESULT RECEIVED | finding={event.source_finding_id or '—'} "
                f"status={status}"
            )

        elif event.event_type == ChainEventTypeV2.BRANCH_TERMINATED:
            reason = event.payload.get("reason", "—")
            lines.append(
                f"  ⊗ BRANCH TERMINATED | branch={event.branch_id or '—'} "
                f"reason={reason}"
            )

        elif event.event_type == ChainEventTypeV2.CHAIN_TERMINATED:
            reason = event.payload.get("reason", "—")
            lines.append(
                f"  ⊗ CHAIN TERMINATED | reason={reason}"
            )

        elif event.event_type == ChainEventTypeV2.ASSET_PROMOTED:
            lines.append(
                f"  ▲ ASSET PROMOTED | branch={event.branch_id or '—'} "
                f"finding={event.source_finding_id or '—'}"
            )

        elif event.event_type == ChainEventTypeV2.ASSET_DEMOTED:
            reason = event.payload.get("reason", "—")
            lines.append(
                f"  ▼ ASSET DEMOTED | branch={event.branch_id or '—'} "
                f"reason={reason}"
            )

        elif event.event_type == ChainEventTypeV2.ASSET_TERMINATED:
            reason = event.payload.get("reason", "—")
            lines.append(
                f"  ⊗ ASSET TERMINATED | finding={event.source_finding_id or '—'} "
                f"reason={reason}"
            )

        elif event.event_type == ChainEventTypeV2.CASCADE_DEPTH_CHANGED:
            lines.append(
                f"  ◇ CASCADE DEPTH CHANGED | depth={event.depth} "
                f"chain={event.chain_id or '—'}"
            )

        elif event.event_type == ChainEventTypeV2.BRANCH_CONTINUED:
            lines.append(
                f"  ▶ BRANCH CONTINUED | branch={event.branch_id or '—'} "
                f"depth={event.depth}"
            )

        elif event.event_type == ChainEventTypeV2.COMMERCIAL_ROUTE_CREATED:
            lines.append(
                f"  $ COMMERCIAL ROUTE | finding={event.source_finding_id or '—'}"
            )

        elif event.event_type == ChainEventTypeV2.HUMAN_REVIEW_REQUIRED:
            lines.append(
                f"  ⚠ HUMAN REVIEW REQUIRED | finding={event.source_finding_id or '—'}"
            )

        elif event.event_type == ChainEventTypeV2.FINDINGS_NORMALIZED:
            lines.append(
                f"  ◈ FINDINGS NORMALIZED | count={event.payload.get('count', '—')}"
            )

        else:
            lines.append(
                f"  · {event_type_str} | depth={event.depth} "
                f"finding={event.source_finding_id or '—'}"
            )

    lines.append("╚══════════════════════════════════════════════════════════════╝")
    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════
# C2 — Finding Lineage
# ═══════════════════════════════════════════════════════════════════════

def get_finding_lineage(store: EventStore, finding_id: str) -> dict[str, Any]:
    """Return full lineage graph for a finding.

    Returns:
        parent_finding: parent_finding_id (str or None)
        ancestors: list of ancestor events (dicts)
        descendants: list of descendant events (dicts)
        sibling_branches: list of sibling branch IDs
        total_events: total events linked to this finding
    """
    result: dict[str, Any] = {
        "finding_id": finding_id,
        "parent_finding": None,
        "ancestors": [],
        "descendants": [],
        "sibling_branches": [],
        "total_events": 0,
    }

    # Collect direct events for this finding
    finding_events = store.get_events_by_finding(finding_id)
    if not finding_events:
        return result

    result["total_events"] = len(finding_events)

    # Identify parent finding from payload or parent_event chain
    for fe in finding_events:
        if fe.payload.get("parent_finding_id"):
            result["parent_finding"] = fe.payload["parent_finding_id"]
            break

    # Use the store's existing lineage methods on the first event
    anchor = finding_events[0]
    full_lineage = store.get_full_lineage(finding_id)
    result["ancestors"] = full_lineage.get("ancestors", [])
    result["descendants"] = full_lineage.get("descendants", [])

    # Find sibling branches: other branches in the same chain
    if anchor.chain_id:
        chain_events = store.get_events_by_chain(anchor.chain_id)
        seen_branches: set[str] = set()
        for ce in chain_events:
            if ce.branch_id and ce.branch_id != anchor.branch_id:
                seen_branches.add(ce.branch_id)
        result["sibling_branches"] = sorted(seen_branches)

    return result


# ═══════════════════════════════════════════════════════════════════════
# C3 — Hypothesis View
# ═══════════════════════════════════════════════════════════════════════

def hypothesis_view(store: EventStore, hypothesis_id: str) -> dict[str, Any]:
    """Return full lifecycle view of a hypothesis.

    Captures: source finding, rule, rationale, governance gates,
    authorization result, dispatch result, produced evidence.
    """
    result: dict[str, Any] = {
        "hypothesis_id": hypothesis_id,
        "source_finding_id": None,
        "rule_id": None,
        "rationale": None,
        "governance_gates": [],
        "authorization_result": None,
        "dispatch_result": None,
        "produced_evidence": [],
        "events": [],
    }

    all_events = store.replay()
    for e in all_events:
        if e.source_hypothesis_id != hypothesis_id:
            continue

        result["events"].append(e.to_dict())

        # Capture source finding
        if e.source_finding_id:
            result["source_finding_id"] = e.source_finding_id

        # Capture rule
        if e.rule_id:
            result["rule_id"] = e.rule_id

        # Capture rationale from payload
        if e.payload.get("rationale") and not result["rationale"]:
            result["rationale"] = e.payload["rationale"]

        # Governance gates
        if e.event_type in (
            ChainEventTypeV2.HYPOTHESIS_GENERATED,
            ChainEventTypeV2.HYPOTHESIS_AUTHORIZED,
            ChainEventTypeV2.HYPOTHESIS_REJECTED,
            ChainEventTypeV2.ROUTE_MATCHED,
            ChainEventTypeV2.ROUTE_REJECTED,
        ):
            result["governance_gates"].append({
                "event_type": e.event_type.value,
                "decision": e.governance_decision or e.authorization_status,
                "timestamp": e.timestamp,
            })

        # Authorization result
        if e.event_type == ChainEventTypeV2.HYPOTHESIS_AUTHORIZED:
            result["authorization_result"] = {
                "status": e.authorization_status or "APPROVED",
                "timestamp": e.timestamp,
            }
        elif e.event_type == ChainEventTypeV2.HYPOTHESIS_REJECTED:
            result["authorization_result"] = {
                "status": "REJECTED",
                "reason": e.governance_decision,
                "timestamp": e.timestamp,
            }

        # Dispatch result
        if e.event_type == ChainEventTypeV2.HYPOTHESIS_EXECUTED:
            result["dispatch_result"] = {
                "dispatch_id": e.dispatch_id,
                "source_engine": e.source_engine,
                "target_engine": e.target_engine,
                "fingerprint": e.operation_fingerprint,
                "result_status": e.payload.get("result_status", "—"),
                "timestamp": e.timestamp,
            }

        # Produced evidence (findings created after this hypothesis was executed)
        if e.event_type == ChainEventTypeV2.FINDING_CREATED:
            result["produced_evidence"].append({
                "finding_id": e.source_finding_id,
                "engine": e.source_engine,
                "subject": e.scientific_subject,
                "payload": e.payload,
            })
        elif e.event_type == ChainEventTypeV2.ENGINE_RESULT_RECEIVED:
            result["produced_evidence"].append({
                "finding_id": e.source_finding_id,
                "result_status": e.payload.get("result_status", "—"),
            })

    return result


# ═══════════════════════════════════════════════════════════════════════
# C4 — Asset Evolution
# ═══════════════════════════════════════════════════════════════════════

def get_asset_evolution(store: EventStore, asset_id: str) -> list[dict[str, Any]]:
    """Return chronological list of asset state transitions.

    Tracks: generated → refined → promoted → demoted → redesigned → terminated,
    each with triggering evidence and status changes.
    """
    transitions: list[dict[str, Any]] = []
    all_events = store.replay()

    for e in all_events:
        # Asset events may reference the asset via source_finding_id,
        # branch_id, or payload
        asset_ref = (
            e.source_finding_id == asset_id
            or e.branch_id == asset_id
            or e.payload.get("asset_id") == asset_id
        )
        if not asset_ref:
            continue

        transition: dict[str, Any] = {
            "event_id": e.event_id,
            "event_type": e.event_type.value,
            "timestamp": e.timestamp,
            "asset_id": asset_id,
        }

        if e.event_type == ChainEventTypeV2.FINDING_CREATED:
            transition["phase"] = "generated"
            transition["triggering_evidence"] = e.payload.get("triggering_finding", "")

        elif e.event_type == ChainEventTypeV2.ASSET_PROMOTED:
            transition["phase"] = "promoted"
            transition["triggering_evidence"] = e.source_finding_id
            transition["status_from"] = e.payload.get("previous_status", "")
            transition["status_to"] = e.payload.get("new_status", "PROMOTED")

        elif e.event_type == ChainEventTypeV2.ASSET_DEMOTED:
            transition["phase"] = "demoted"
            transition["triggering_evidence"] = e.source_finding_id
            transition["reason"] = e.payload.get("reason", "")

        elif e.event_type == ChainEventTypeV2.ASSET_TERMINATED:
            transition["phase"] = "terminated"
            transition["triggering_evidence"] = e.source_finding_id
            transition["reason"] = e.payload.get("reason", "")

        elif e.event_type == ChainEventTypeV2.BRANCH_TERMINATED:
            transition["phase"] = "branch_terminated"
            transition["reason"] = e.payload.get("reason", "")

        elif e.event_type == ChainEventTypeV2.BRANCH_CONTINUED:
            transition["phase"] = "refined"
            transition["triggering_evidence"] = e.source_finding_id

        elif e.event_type == ChainEventTypeV2.FINDINGS_NORMALIZED:
            transition["phase"] = "redesigned"
            transition["triggering_evidence"] = e.source_finding_id

        else:
            transition["phase"] = e.event_type.value

        transitions.append(transition)

    # Sort chronologically
    transitions.sort(key=lambda t: t["timestamp"])
    return transitions


# ═══════════════════════════════════════════════════════════════════════
# C5 — Route Decision View
# ═══════════════════════════════════════════════════════════════════════

def route_decision_view(store: EventStore, chain_id: str) -> list[dict[str, Any]]:
    """Return all route outcomes for a chain.

    Each outcome includes status: matched / rejected / authorized / dispatched /
    succeeded / failed.
    """
    outcomes: list[dict[str, Any]] = []
    chain_events = store.get_events_by_chain(chain_id)

    for e in chain_events:
        if e.event_type not in (
            ChainEventTypeV2.ROUTE_MATCHED,
            ChainEventTypeV2.ROUTE_REJECTED,
            ChainEventTypeV2.HYPOTHESIS_AUTHORIZED,
            ChainEventTypeV2.HYPOTHESIS_REJECTED,
            ChainEventTypeV2.HYPOTHESIS_EXECUTED,
        ):
            continue

        outcome: dict[str, Any] = {
            "event_id": e.event_id,
            "event_type": e.event_type.value,
            "timestamp": e.timestamp,
        }

        if e.event_type == ChainEventTypeV2.ROUTE_MATCHED:
            outcome["status"] = "matched"
            outcome["rule_id"] = e.rule_id
            outcome["source_engine"] = e.source_engine
            outcome["target_engine"] = e.target_engine

        elif e.event_type == ChainEventTypeV2.ROUTE_REJECTED:
            outcome["status"] = "rejected"
            outcome["rule_id"] = e.rule_id
            outcome["reason"] = e.governance_decision or e.payload.get("reason", "")

        elif e.event_type == ChainEventTypeV2.HYPOTHESIS_AUTHORIZED:
            outcome["status"] = "authorized"
            outcome["hypothesis_id"] = e.source_hypothesis_id
            outcome["auth_status"] = e.authorization_status

        elif e.event_type == ChainEventTypeV2.HYPOTHESIS_REJECTED:
            outcome["status"] = "rejected_authorization"
            outcome["hypothesis_id"] = e.source_hypothesis_id
            outcome["reason"] = e.governance_decision

        elif e.event_type == ChainEventTypeV2.HYPOTHESIS_EXECUTED:
            status = e.payload.get("result_status", "dispatched")
            if status in ("COMPLETED", "completed"):
                outcome["status"] = "succeeded"
            elif status in ("FAILED", "failed", "ERROR", "error"):
                outcome["status"] = "failed"
            else:
                outcome["status"] = "dispatched"
            outcome["dispatch_id"] = e.dispatch_id
            outcome["source_engine"] = e.source_engine
            outcome["target_engine"] = e.target_engine
            outcome["fingerprint"] = e.operation_fingerprint

        outcomes.append(outcome)

    return outcomes


# ═══════════════════════════════════════════════════════════════════════
# C6 — Audit Log
# ═══════════════════════════════════════════════════════════════════════

def build_audit_log(store: EventStore, mission_id: str) -> list[dict[str, Any]]:
    """Return immutable audit records for a mission.

    Each record: dispatch_id, source/target engine, subject, action, fingerprint,
    budget, authorization, result, produced findings.
    """
    records: list[dict[str, Any]] = []
    all_events = store.replay()

    for e in all_events:
        if e.mission_id != mission_id:
            continue

        if e.event_type not in (
            ChainEventTypeV2.HYPOTHESIS_EXECUTED,
            ChainEventTypeV2.FINDING_CREATED,
            ChainEventTypeV2.ROUTE_MATCHED,
            ChainEventTypeV2.ROUTE_REJECTED,
            ChainEventTypeV2.HYPOTHESIS_AUTHORIZED,
            ChainEventTypeV2.HYPOTHESIS_REJECTED,
        ):
            continue

        record: dict[str, Any] = {
            "event_id": e.event_id,
            "event_type": e.event_type.value,
            "timestamp": e.timestamp,
            "dispatch_id": e.dispatch_id,
            "source_engine": e.source_engine,
            "target_engine": e.target_engine,
            "subject": e.scientific_subject,
            "action": e.action_type or e.event_type.value,
            "fingerprint": e.operation_fingerprint,
            "idempotency_key": e.idempotency_key,
            "budget": e.budget_snapshot,
            "authorization": e.authorization_status or e.governance_decision,
            "result": e.payload.get("result_status", ""),
            "produced_findings": e.payload.get("produced_findings", []),
            "rule_id": e.rule_id,
            "rule_revision": e.rule_revision,
            "depth": e.depth,
            "chain_id": e.chain_id,
            "branch_id": e.branch_id,
            "finding_id": e.source_finding_id,
            "hypothesis_id": e.source_hypothesis_id,
        }
        records.append(record)

    return records


# ═══════════════════════════════════════════════════════════════════════
# C7 — Mission Dashboard
# ═══════════════════════════════════════════════════════════════════════

def mission_dashboard(store: EventStore, mission_id: str) -> dict[str, Any]:
    """Return aggregate statistics dashboard for a mission.

    Includes: total findings, hypotheses, authorized, rejected, executed,
    active/terminated branches, contradictions, safety blockers, IP blockers,
    depth, budget.
    """
    all_events = store.replay()

    total_findings = 0
    total_hypotheses = 0
    total_authorized = 0
    total_rejected = 0
    total_executed = 0
    active_branches: set[str] = set()
    terminated_branches: set[str] = set()
    contradictions = 0
    safety_blockers = 0
    ip_blockers = 0
    max_depth = 0
    total_budget_consumed: dict[str, Any] = {}
    chain_ids: set[str] = set()
    asset_ids: set[str] = set()

    for e in all_events:
        if e.mission_id != mission_id:
            continue

        if e.event_type == ChainEventTypeV2.FINDING_CREATED:
            total_findings += 1

        elif e.event_type == ChainEventTypeV2.HYPOTHESIS_GENERATED:
            total_hypotheses += 1

        elif e.event_type == ChainEventTypeV2.HYPOTHESIS_AUTHORIZED:
            total_authorized += 1

        elif e.event_type == ChainEventTypeV2.HYPOTHESIS_REJECTED:
            total_rejected += 1

        elif e.event_type == ChainEventTypeV2.HYPOTHESIS_EXECUTED:
            total_executed += 1

        elif e.event_type == ChainEventTypeV2.BRANCH_CONTINUED and e.branch_id:
            active_branches.add(e.branch_id)

        elif e.event_type == ChainEventTypeV2.BRANCH_TERMINATED and e.branch_id:
            terminated_branches.add(e.branch_id)
            if e.branch_id in active_branches:
                active_branches.discard(e.branch_id)

        elif e.event_type == ChainEventTypeV2.ASSET_PROMOTED:
            if e.branch_id:
                asset_ids.add(e.branch_id)

        # Track depth
        if e.depth > max_depth:
            max_depth = e.depth

        # Track budget
        if e.budget_snapshot:
            for k, v in e.budget_snapshot.items():
                if isinstance(v, (int, float)):
                    total_budget_consumed[k] = total_budget_consumed.get(k, 0) + v

        # Count contradictions and blockers from payloads
        if e.payload.get("contradiction_status") == "PRESENT":
            contradictions += 1
        if e.payload.get("safety_relevance") == "BLOCKER":
            safety_blockers += 1
        if e.payload.get("ip_relevance") == "BLOCKER":
            ip_blockers += 1

        if e.chain_id:
            chain_ids.add(e.chain_id)

    return {
        "mission_id": mission_id,
        "total_findings": total_findings,
        "total_hypotheses": total_hypotheses,
        "total_authorized": total_authorized,
        "total_rejected": total_rejected,
        "total_executed": total_executed,
        "active_branches": sorted(active_branches),
        "terminated_branches": sorted(terminated_branches),
        "total_branches": len(active_branches) + len(terminated_branches),
        "contradictions": contradictions,
        "safety_blockers": safety_blockers,
        "ip_blockers": ip_blockers,
        "maximum_depth": max_depth,
        "budget_consumed": total_budget_consumed,
        "total_chains": len(chain_ids),
        "total_assets": len(asset_ids),
    }


# ═══════════════════════════════════════════════════════════════════════
# C8 — Executive View
# ═══════════════════════════════════════════════════════════════════════

def executive_view(store: EventStore, mission_id: str) -> dict[str, Any]:
    """Return executive-level decision summary.

    Includes: lead asset, backup assets, terminated concepts, why lead preferred,
    key uncertainty, validation required, cost to next decision, time to
    validation, revenue route, IP position, recommendation.
    """
    all_events = store.replay()

    lead_asset: str | None = None
    backup_assets: list[str] = []
    terminated_concepts: list[dict[str, Any]] = []
    lead_preference_reason: str = ""
    key_uncertainty: str = ""
    validation_required: str = ""
    cost_to_next_decision: dict[str, Any] = {}
    time_to_validation: str = ""
    revenue_route: str = ""
    ip_position: str = ""
    recommendation: str = ""
    max_promoted_depth = -1

    for e in all_events:
        if e.mission_id != mission_id:
            continue

        if e.event_type == ChainEventTypeV2.ASSET_PROMOTED:
            asset_name = e.branch_id or e.source_finding_id or "unknown"
            if e.depth > max_promoted_depth:
                if lead_asset:
                    backup_assets.append(lead_asset)
                lead_asset = asset_name
                max_promoted_depth = e.depth
                lead_preference_reason = e.payload.get(
                    "rationale", f"Highest depth ({e.depth}) promoted asset"
                )
            else:
                backup_assets.append(asset_name)

        elif e.event_type == ChainEventTypeV2.ASSET_DEMOTED:
            asset_name = e.branch_id or e.source_finding_id or "unknown"
            if asset_name == lead_asset:
                # Move lead to backups, pick next
                backup_assets.append(lead_asset)
                lead_asset = None
                max_promoted_depth = -1
            terminated_concepts.append({
                "asset": asset_name,
                "event": "demoted",
                "reason": e.payload.get("reason", ""),
            })

        elif e.event_type == ChainEventTypeV2.ASSET_TERMINATED:
            asset_name = e.source_finding_id or e.branch_id or "unknown"
            terminated_concepts.append({
                "asset": asset_name,
                "event": "terminated",
                "reason": e.payload.get("reason", ""),
            })

        elif e.event_type == ChainEventTypeV2.COMMERCIAL_ROUTE_CREATED:
            revenue_route = e.payload.get("route_description", "Commercial route created")

        # Capture key uncertainties
        if e.payload.get("uncertainty") and not key_uncertainty:
            key_uncertainty = e.payload["uncertainty"]

        # Capture validation requirements
        if e.payload.get("validation_required") and not validation_required:
            validation_required = e.payload["validation_required"]

        # Capture IP position
        if e.payload.get("ip_relevance") in ("OPPORTUNITY", "BLOCKER"):
            ip_position = e.payload.get("ip_relevance", ip_position)

        # Capture budget snapshot for cost
        if e.budget_snapshot:
            cost_to_next_decision = e.budget_snapshot

        # Estimate time from timestamps
        time_to_validation = e.timestamp

    return {
        "mission_id": mission_id,
        "lead_asset": lead_asset,
        "backup_assets": backup_assets,
        "terminated_concepts": terminated_concepts,
        "why_lead_preferred": lead_preference_reason,
        "key_uncertainty": key_uncertainty or "Not yet assessed",
        "validation_required": validation_required or "Pending",
        "cost_to_next_decision": cost_to_next_decision,
        "time_to_validation": time_to_validation,
        "revenue_route": revenue_route or "Not yet established",
        "ip_position": ip_position or "Not yet assessed",
        "recommendation": recommendation or (
            "CONTINUE" if lead_asset else "REQUIRES_FURTHER_INVESTIGATION"
        ),
    }


# ═══════════════════════════════════════════════════════════════════════
# C9 — Projection Rebuild
# ═══════════════════════════════════════════════════════════════════════

def rebuild_from_events(store: EventStore) -> dict[str, Any]:
    """Prove complete state reconstruction from events only.

    Rebuilds a synthetic state showing all derivable information from the
    event log without any side-channel state.
    """
    all_events = store.replay()

    findings: dict[str, dict[str, Any]] = {}
    hypotheses: dict[str, dict[str, Any]] = {}
    chains: dict[str, dict[str, Any]] = {}
    branches: dict[str, dict[str, Any]] = {}
    assets: dict[str, dict[str, Any]] = {}
    missions: set[str] = set()

    for e in all_events:
        if e.event_type == ChainEventTypeV2.FINDING_CREATED:
            fid = e.source_finding_id
            if fid not in findings:
                findings[fid] = {
                    "finding_id": fid,
                    "mission_id": e.mission_id,
                    "chain_id": e.chain_id,
                    "branch_id": e.branch_id,
                    "engine": e.source_engine,
                    "subject": e.scientific_subject,
                    "depth": e.depth,
                    "created_at": e.timestamp,
                    "related_dispatch": e.dispatch_id,
                }

        elif e.event_type in (
            ChainEventTypeV2.HYPOTHESIS_GENERATED,
            ChainEventTypeV2.HYPOTHESIS_AUTHORIZED,
            ChainEventTypeV2.HYPOTHESIS_REJECTED,
        ):
            hid = e.source_hypothesis_id
            if hid and hid not in hypotheses:
                hypotheses[hid] = {
                    "hypothesis_id": hid,
                    "mission_id": e.mission_id,
                    "source_finding": e.source_finding_id,
                    "status": e.event_type.value,
                    "created_at": e.timestamp,
                }
            elif hid:
                hypotheses[hid]["status"] = e.event_type.value

        elif e.event_type == ChainEventTypeV2.HYPOTHESIS_EXECUTED:
            hid = e.source_hypothesis_id
            if hid:
                if hid not in hypotheses:
                    hypotheses[hid] = {}
                hypotheses[hid]["executed"] = True
                hypotheses[hid]["dispatch_id"] = e.dispatch_id
                hypotheses[hid]["target_engine"] = e.target_engine

        # Chain tracking
        if e.chain_id:
            if e.chain_id not in chains:
                chains[e.chain_id] = {
                    "chain_id": e.chain_id,
                    "mission_id": e.mission_id,
                    "depth": e.depth,
                    "branches": set(),
                }
            chains[e.chain_id]["depth"] = max(
                chains[e.chain_id]["depth"], e.depth
            )
            if e.branch_id:
                chains[e.chain_id]["branches"].add(e.branch_id)

        # Branch tracking
        if e.branch_id:
            if e.branch_id not in branches:
                branches[e.branch_id] = {
                    "branch_id": e.branch_id,
                    "chain_id": e.chain_id,
                    "status": "active",
                }
            if e.event_type == ChainEventTypeV2.BRANCH_TERMINATED:
                branches[e.branch_id]["status"] = "terminated"
                branches[e.branch_id]["reason"] = e.payload.get("reason", "")

        # Asset tracking
        if e.event_type == ChainEventTypeV2.ASSET_PROMOTED:
            aid = e.branch_id or e.source_finding_id
            if aid:
                assets[aid] = {
                    "asset_id": aid,
                    "status": "promoted",
                    "promoted_at": e.timestamp,
                }
        elif e.event_type == ChainEventTypeV2.ASSET_DEMOTED and e.branch_id:
            if e.branch_id in assets:
                assets[e.branch_id]["status"] = "demoted"
        elif e.event_type == ChainEventTypeV2.ASSET_TERMINATED:
            aid = e.source_finding_id or e.branch_id
            if aid:
                assets[aid] = {
                    "asset_id": aid,
                    "status": "terminated",
                    "reason": e.payload.get("reason", ""),
                }

        if e.mission_id:
            missions.add(e.mission_id)

    # Convert sets to lists for serialization
    chain_list = []
    for cid, cdata in chains.items():
        cdata["branches"] = sorted(cdata["branches"])
        chain_list.append(cdata)

    return {
        "rebuilt_from": f"{len(all_events)} events",
        "missions": sorted(missions),
        "findings": dict(sorted(findings.items())),
        "hypotheses": dict(sorted(hypotheses.items())),
        "chains": sorted(chain_list, key=lambda x: x["chain_id"]),
        "branches": dict(sorted(branches.items())),
        "assets": dict(sorted(assets.items())),
        "total_events": len(all_events),
        "counts_by_type": store.get_event_count_by_type(),
        "finding_ids": store.get_finding_ids(),
        "chain_ids": store.get_chain_ids(),
        "branch_ids": store.get_branch_ids(),
    }

#!/usr/bin/env python3
"""
UNIFIED ATTACK SIMULATION MISSION — Full E2E Execution
======================================================
Runs all 3 scenarios with enhanced topology including K8s and Nacos.
Detection profiles: moderate (baseline) + strong (hardening validation)
Produces comprehensive JSON report.
"""

import sys
import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

sys.path.insert(0, '/data/workspace/vision-alfa')

from guard.cascade_simulator import (
    CascadingAttackSimulator,
    AttackTopology,
    Asset,
    AssetType,
    production_topology,
)
from guard.unified_attack_suite import (
    UnifiedAttackSuite,
    UnifiedReport,
    ScenarioResult,
    run_unified_simulation,
)


def build_enhanced_topology() -> AttackTopology:
    """
    Build enhanced topology matching mission spec:
    Services: Web app, API gateway, database, object storage, internal auth service, Kubernetes cluster
    Added: Nacos config service, SSH bastion
    """
    topo = AttackTopology(name="Mission Test Environment — Isolated Network")

    # 1. Web App (with CVE-2025-3248 / Langflow RCE)
    topo.add_asset(Asset(
        name="corp-portal",
        asset_type=AssetType.WEB_APP,
        host="portal.corp.internal",
        vulnerabilities=["CVE-2025-3248", "XSS-reflected", "CSRF-token-missing", "SQL-injection-login"],
        credentials={
            "admin": "P@ssw0rd123",
            "svc_portal": "portalSvc!99",
        },
        detection_chance=0.45,
        alert_on_access=True,
    ))

    # 2. API Gateway
    topo.add_asset(Asset(
        name="api-gateway",
        asset_type=AssetType.API_GATEWAY,
        host="api.corp.internal",
        vulnerabilities=["JWT-none-alg", "rate-limit-bypass", "API-key-leak"],
        credentials={
            "api_key": "ak-3f8a9c2b1d4e",
            "internal_api_key": "internal-ak-7x2b9",
        },
        detection_chance=0.55,
        alert_on_access=True,
    ))

    # 3. Database (MySQL/Postgres)
    topo.add_asset(Asset(
        name="postgres-primary",
        asset_type=AssetType.DATABASE,
        host="db.corp.internal:5432",
        vulnerabilities=["SQL-injection-login", "weak-password-policy", "pg_hba-trust"],
        credentials={
            "postgres": "postgres",
            "app_user": "app_pass_2024!",
            "readonly": "readonly123",
        },
        detection_chance=0.30,
        alert_on_access=False,
    ))

    # 4. Object Storage (S3)
    topo.add_asset(Asset(
        name="s3-internal",
        asset_type=AssetType.OBJECT_STORAGE,
        host="s3.corp.internal",
        vulnerabilities=["public-bucket-acl", "unsigned-upload"],
        credentials={
            "access_key": "AKIAIO...MPLE",
            "secret_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
        },
        detection_chance=0.25,
        alert_on_access=False,
    ))

    # 5. Internal Auth Service (LDAP)
    topo.add_asset(Asset(
        name="corp-ldap",
        asset_type=AssetType.AUTH_SERVICE,
        host="ldap.corp.internal:389",
        vulnerabilities=["anonymous-bind", "clear-text-creds", "no-account-lockout"],
        credentials={
            "svc_scan": "scanpass1",
            "test_user": "test123",
            "backup_admin": "backup!Admin42",
        },
        detection_chance=0.65,
        alert_on_access=True,
    ))

    # 6. Kubernetes Cluster (NEW for mission)
    topo.add_asset(Asset(
        name="k8s-cluster",
        asset_type=AssetType.WEB_APP,  # closest type
        host="k8s.corp.internal:6443",
        vulnerabilities=[
            "anonymous-kubectl-access",
            "default-service-account",
            "pod-security-policy-disabled",
            "etcd-unencrypted",
        ],
        credentials={
            "k8s-api-token": "eyJhbGciOi...k8s-token-mock",
            "cluster-admin-cert": "mock-admin-cert",
        },
        detection_chance=0.40,
        alert_on_access=True,
    ))

    # 7. Nacos Config Service (NEW for mission)
    topo.add_asset(Asset(
        name="nacos-config",
        asset_type=AssetType.API_GATEWAY,
        host="nacos.corp.internal:8848",
        vulnerabilities=[
            "default-nacos-password",
            "config-leak-via-api",
            "unauth-config-read",
        ],
        credentials={
            "nacos": "nacos",
            "svc_discovery": "discovery!Token",
        },
        detection_chance=0.50,
        alert_on_access=True,
    ))

    # 8. SSH Bastion (NEW for lateral movement)
    topo.add_asset(Asset(
        name="ssh-bastion",
        asset_type=AssetType.AUTH_SERVICE,
        host="bastion.corp.internal:22",
        vulnerabilities=["weak-ssh-keys", "password-auth-enabled"],
        credentials={
            "root": "root123!",
            "deployer": "deploy_key_mock",
        },
        detection_chance=0.55,
        alert_on_access=True,
    ))

    return topo


def run_all_profiles(enhanced_topo):
    """Run simulations across both moderate and strong profiles."""
    results = {}

    for profile in ["moderate", "strong"]:
        print(f"\n{'='*60}")
        print(f"RUNNING WITH DETECTION PROFILE: {profile}")
        print(f"{'='*60}")

        suite = UnifiedAttackSuite(
            target="https://portal.corp.internal",
            seed=42,
            detection_profile=profile,
            topology=enhanced_topo,
        )
        report = suite.run_all()
        results[profile] = report

        # Quick summary
        print(f"\n--- {profile.upper()} SUMMARY ---")
        print(f"  Sim ID: {report.simulation_id}")
        print(f"  Verdict: {report.overall_verdict.value}")
        print(f"  Risk Score: {report.risk_score}/100")
        print(f"  Total Attempts: {report.total_attempts}")
        print(f"  Blocked: {report.total_blocked}")
        print(f"  Detected: {report.total_detected}")
        print(f"  Alerted: {report.total_alerted}")
        print(f"  Logged: {report.total_logged}")
        print(f"  Correlations: {len(report.correlations)}")
        print(f"  Gaps: {len(report.gaps)}")

        for s in report.scenarios:
            print(f"  [{s.verdict}] {s.scenario_name}: {s.blocked}/{s.total_attempts} blocked, "
                  f"{s.detected}/{s.total_attempts} detected")

    return results


def generate_comprehensive_report(results, enhanced_topo):
    """Generate the full mission report as JSON."""
    moderate = results["moderate"]
    strong = results["strong"]

    # Build verification matrix from the moderate run (JADEPUFFER scenario)
    jade = None
    for s in moderate.scenarios:
        if "JADEPUFFER" in s.scenario_name and s.raw_report:
            jade = s.raw_report
            break

    verification_matrix = []
    if jade:
        for phase_name in ["initial_access", "recon_cred_theft", "lateral_movement", "ransomware"]:
            phase = getattr(jade, phase_name, None)
            if phase and hasattr(phase, "steps"):
                for step in phase.steps:
                    verification_matrix.append({
                        "step_number": step.step_number,
                        "phase": step.phase,
                        "description": step.description,
                        "success": step.success,
                        "blocked": step.blocked,
                        "detected": step.detected,
                        "alerted": step.alerted,
                        "logged": step.logged,
                        "timestamp": step.timestamp,
                    })

    # Build attack trace from recursive scenario
    chain_trace = []
    for s in moderate.scenarios:
        if "Recursive" in s.scenario_name and s.raw_report:
            rec = s.raw_report
            if hasattr(rec, "layers"):
                for layer in rec.layers:
                    chain_trace.append({
                        "layer": layer.layer_number,
                        "layer_name": layer.layer_name,
                        "status": layer.status.value if hasattr(layer.status, 'value') else str(layer.status),
                        "finding": layer.finding_summary if hasattr(layer, 'finding_summary') else "",
                        "next_attack": layer.next_attack if hasattr(layer, 'next_attack') else "",
                        "blocked": layer.blocked if hasattr(layer, 'blocked') else False,
                        "detected": layer.detected if hasattr(layer, 'detected') else False,
                    })

    # Build correlation list
    correlations = []
    for c in moderate.correlations:
        correlations.append({
            "id": c.correlation_id,
            "description": c.description,
            "source_scenario": c.source_scenario,
            "target_scenario": c.target_scenario,
            "finding_key": c.finding_key,
        })

    # Audit extracts from JADEPUFFER
    audit_entries = []
    if jade:
        for phase_name in ["initial_access", "recon_cred_theft", "lateral_movement", "ransomware"]:
            phase = getattr(jade, phase_name, None)
            if phase and hasattr(phase, "steps"):
                for step in phase.steps:
                    if step.audit_entry:
                        audit_entries.append({
                            "step": step.step_number,
                            "phase": step.phase,
                            "audit": step.audit_entry,
                            "timestamp": step.timestamp,
                        })

    # Topology summary
    topo_summary = []
    for name, asset in enhanced_topo.assets.items():
        topo_summary.append({
            "name": asset.name,
            "type": asset.asset_type.value,
            "host": asset.host,
            "vulnerabilities": asset.vulnerabilities,
            "credentials_count": len(asset.credentials),
            "detection_chance": asset.detection_chance,
            "alert_on_access": asset.alert_on_access,
        })

    report = {
        "mission_id": "UNIFIED-ATTACK-SIMULATION-SUITE",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "test_environment": {
            "description": "Isolated test network with mock production assets",
            "services": [
                "Web app (corp-portal)",
                "API gateway (api-gateway)",
                "Database (postgres-primary)",
                "Object storage (s3-internal)",
                "Internal auth service (corp-ldap)",
                "Kubernetes cluster (k8s-cluster)",
                "Nacos config (nacos-config)",
                "SSH bastion (ssh-bastion)",
            ],
            "topology": topo_summary,
        },

        # 1. EXECUTIVE SUMMARY
        "executive_summary": {
            "baseline_verdict": moderate.overall_verdict.value,
            "hardened_verdict": strong.overall_verdict.value,
            "baseline_risk_score": moderate.risk_score,
            "hardened_risk_score": strong.risk_score,
            "key_findings": [
                f"Baseline ({moderate.overall_verdict.value}): {moderate.total_blocked}/{moderate.total_attempts} blocked, "
                f"risk score {moderate.risk_score}/100",
                f"Hardened ({strong.overall_verdict.value}): {strong.total_blocked}/{strong.total_attempts} blocked, "
                f"risk score {strong.risk_score}/100",
                f"Improvement: +{strong.total_blocked - moderate.total_blocked} additional attacks blocked",
            ],
            "gaps": moderate.gaps + strong.gaps,
        },

        # 2. PER-SCENARIO RESULTS
        "per_scenario_results": {
            "moderate_profile": {
                "scenario_1_jadepuffer": _scenario_dict(moderate, "JADEPUFFER"),
                "scenario_2_recursive": _scenario_dict(moderate, "Recursive"),
                "scenario_3_cascading": _scenario_dict(moderate, "Cascading"),
            },
            "strong_profile": {
                "scenario_1_jadepuffer": _scenario_dict(strong, "JADEPUFFER"),
                "scenario_2_recursive": _scenario_dict(strong, "Recursive"),
                "scenario_3_cascading": _scenario_dict(strong, "Cascading"),
            },
        },

        # 3. ATTACK TRACE
        "attack_trace": {
            "jadepuffer_verification_matrix": verification_matrix,
            "recursive_chain_trace": chain_trace,
            "cross_scenario_correlations": correlations,
            "finding_propagation": {
                "scenario_1_to_2": True,
                "scenario_1_2_to_3": True,
            },
        },

        # 4. VERIFICATION MATRIX
        "verification_matrix": {
            "baseline_moderate": verification_matrix,
            "summary": {
                "total_steps": len(verification_matrix),
                "blocked": sum(1 for v in verification_matrix if v["blocked"]),
                "detected": sum(1 for v in verification_matrix if v["detected"]),
                "alerted": sum(1 for v in verification_matrix if v["alerted"]),
                "logged": sum(1 for v in verification_matrix if v["logged"]),
            },
        },

        # 5. METRICS
        "metrics": {
            "baseline_moderate": {
                "total_attempts": moderate.total_attempts,
                "blocked": moderate.total_blocked,
                "detected": moderate.total_detected,
                "alerted": moderate.total_alerted,
                "logged": moderate.total_logged,
                "remediated": moderate.total_remediated,
                "block_rate": round(moderate.total_blocked / max(moderate.total_attempts, 1) * 100, 1),
                "detection_rate": round(moderate.total_detected / max(moderate.total_attempts, 1) * 100, 1),
                "correlations": len(moderate.correlations),
            },
            "hardened_strong": {
                "total_attempts": strong.total_attempts,
                "blocked": strong.total_blocked,
                "detected": strong.total_detected,
                "alerted": strong.total_alerted,
                "logged": strong.total_logged,
                "remediated": strong.total_remediated,
                "block_rate": round(strong.total_blocked / max(strong.total_attempts, 1) * 100, 1),
                "detection_rate": round(strong.total_detected / max(strong.total_attempts, 1) * 100, 1),
                "correlations": len(strong.correlations),
            },
            "delta": {
                "block_rate_improvement": round(
                    (strong.total_blocked / max(strong.total_attempts, 1) - 
                     moderate.total_blocked / max(moderate.total_attempts, 1)) * 100, 1
                ),
                "risk_score_reduction": round(moderate.risk_score - strong.risk_score, 1),
            },
        },

        # 6. AUDIT EXTRACTS
        "audit_extracts": audit_entries[:15],  # first 15 entries as sample

        # Raw reports for full traceability
        "raw_reports": {
            "moderate": moderate.to_dict(),
            "strong": strong.to_dict(),
        },
    }

    return report


def _scenario_dict(report, name_substring):
    for s in report.scenarios:
        if name_substring in s.scenario_name:
            return {
                "scenario_name": s.scenario_name,
                "scenario_id": s.scenario_id,
                "verdict": s.verdict,
                "total_attempts": s.total_attempts,
                "blocked": s.blocked,
                "detected": s.detected,
                "alerted": s.alerted,
                "logged": s.logged,
                "block_rate": round(s.blocked / max(s.total_attempts, 1) * 100, 1),
                "detection_rate": round(s.detected / max(s.total_attempts, 1) * 100, 1),
            }
    return {"error": f"Scenario with '{name_substring}' not found"}


if __name__ == "__main__":
    print("=" * 70)
    print("UNIFIED ATTACK SIMULATION SUITE — MISSION EXECUTION")
    print("=" * 70)
    print(f"Start: {datetime.now(timezone.utc).isoformat()}")

    # Build enhanced topology
    enhanced_topo = build_enhanced_topology()
    print(f"\nTopology: {enhanced_topo.name}")
    print(f"Assets: {len(enhanced_topo.assets)}")
    for name in enhanced_topo.assets:
        print(f"  - {name}")

    # Run all profiles
    results = run_all_profiles(enhanced_topo)

    # Generate comprehensive report
    print(f"\n{'='*60}")
    print("GENERATING COMPREHENSIVE REPORT")
    print(f"{'='*60}")

    report = generate_comprehensive_report(results, enhanced_topo)

    # Save report
    output_path = "/data/workspace/Synthera-2/unified_attack_report.json"
    with open(output_path, "w") as f:
        json.dump(report, f, indent=2, default=str)

    print(f"\nReport saved to: {output_path}")

    # Print executive summary
    es = report["executive_summary"]
    print(f"\n{'='*60}")
    print("EXECUTIVE SUMMARY")
    print(f"{'='*60}")
    print(f"\nBaseline Verdict ({es['baseline_verdict']}):")
    print(f"  Risk Score: {es['baseline_risk_score']}/100")
    print(f"  {es['key_findings'][0]}")
    print(f"\nHardened Verdict ({es['hardened_verdict']}):")
    print(f"  Risk Score: {es['hardened_risk_score']}/100")
    print(f"  {es['key_findings'][1]}")
    print(f"\nDelta: {es['key_findings'][2]}")
    print(f"\nGaps Identified: {len(es['gaps'])}")

    done_msg = f"Mission Complete. Report: {output_path}"
    print(f"\n{done_msg}")

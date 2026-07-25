"""
Hardened Simulation Runner
==========================
Patches attack topology detection_chance based on bridge multipliers
and runs the unified simulation to produce a hardened verdict.
"""
import sys, json, time
from datetime import datetime, timezone
from copy import deepcopy

sys.path.insert(0, '/data/workspace/vision-alfa')

from guard.cascade_simulator import AttackTopology, Asset, production_topology
from guard.security_hardening_bridge import SecurityHardeningBridge
from guard.unified_attack_suite import UnifiedAttackSuite, run_unified_simulation

# Import enhanced topology
import importlib.util
spec = importlib.util.spec_from_file_location('mission', '/data/workspace/Synthera-2/unified_attack_mission.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def harden_topology(topo, bridge):
    """Apply bridge multipliers to topology detection_chance values."""
    hardened = AttackTopology(name=f"{topo.name} [HARDENED — {bridge.active_count}/8 modules]")

    det_mul = {
        "web_app": bridge.get_detection_multiplier("initial_access"),
        "api_gateway": bridge.get_detection_multiplier("lateral_movement"),
        "db": bridge.get_detection_multiplier("lateral_movement"),
        "object_storage": bridge.get_detection_multiplier("lateral_movement"),
        "auth_service": bridge.get_detection_multiplier("persistence"),
        "kubernetes": bridge.get_detection_multiplier("lateral_movement"),
        "config_service": bridge.get_detection_multiplier("lateral_movement"),
    }

    block_mul = {
        "web_app": bridge.get_block_multiplier("initial_access"),
        "api_gateway": bridge.get_block_multiplier("lateral_movement"),
        "db": bridge.get_block_multiplier("lateral_movement"),
        "object_storage": bridge.get_block_multiplier("lateral_movement"),
        "auth_service": bridge.get_block_multiplier("persistence"),
        "kubernetes": bridge.get_block_multiplier("lateral_movement"),
        "config_service": bridge.get_block_multiplier("lateral_movement"),
    }

    for name, asset in topo.assets.items():
        a_type = asset.asset_type.value
        d_mul = det_mul.get(a_type, 1.0)
        b_mul = block_mul.get(a_type, 1.0)

        # Boost detection chance, cap at 0.95
        new_detection = min(asset.detection_chance * d_mul, 0.95)
        # Also boost alert flagging: more assets get alerts
        new_alert = asset.alert_on_access or d_mul > 1.5

        hardened_asset = Asset(
            name=asset.name,
            asset_type=asset.asset_type,
            host=asset.host,
            vulnerabilities=asset.vulnerabilities,
            credentials=asset.credentials,
            detection_chance=round(new_detection, 3),
            alert_on_access=new_alert,
        )
        hardened.add_asset(hardened_asset)

    return hardened


# ═════════════════════════════════════════════════════════
# MAIN
# ═════════════════════════════════════════════════════════

print("=" * 70)
print("SECURITY HARDENED SIMULATION — VALIDATION RUN")
print("=" * 70)

# 1. Activate all 8 modules
bridge = SecurityHardeningBridge()
bridge.activate_all()
print(f"\nBridge status: {bridge.active_count}/8 modules active, fully_hardened={bridge.is_fully_hardened}")
print(f"Multipliers:")
for phase, muls in bridge.get_status()["multipliers"].items():
    print(f"  {phase}: detect={muls['detection']}x, block={muls['block']}x")

# 2. Build hardened topology
base_topo = mod.build_enhanced_topology()
hardened_topo = harden_topology(base_topo, bridge)
print(f"\nTopology: {hardened_topo.name}")
print("Asset detection_chance changes:")
for name, asset in base_topo.assets.items():
    h_asset = hardened_topo.assets[name]
    delta = h_asset.detection_chance - asset.detection_chance
    arrow = "↑" if delta > 0 else "↓" if delta < 0 else "→"
    print(f"  {name}: {asset.detection_chance:.2f} {arrow} {h_asset.detection_chance:.2f} (+{delta:+.2f})")

# 3. Run unified simulation with hardened topology
print(f"\n{'='*60}")
print("RUNNING HARDENED UNIFIED ATTACK SIMULATION")
print(f"{'='*60}")

suite = UnifiedAttackSuite(
    target="https://portal.corp.internal",
    seed=42,
    detection_profile="moderate",
    topology=hardened_topo,
)
hardened_report = suite.run_all()

# 4. Print results
print(f"\n=== HARDENED RESULTS ===")
print(f"Sim ID: {hardened_report.simulation_id}")
print(f"Verdict: {hardened_report.overall_verdict.value}")
print(f"Risk Score: {hardened_report.risk_score}/100")
print(f"Total Attempts: {hardened_report.total_attempts}")
print(f"Blocked: {hardened_report.total_blocked} ({round(hardened_report.total_blocked/max(hardened_report.total_attempts,1)*100,1)}%)")
print(f"Detected: {hardened_report.total_detected} ({round(hardened_report.total_detected/max(hardened_report.total_attempts,1)*100,1)}%)")
print(f"Alerted: {hardened_report.total_alerted}")
print(f"Logged: {hardened_report.total_logged}")
print(f"Correlations: {len(hardened_report.correlations)}")
print(f"Gaps: {len(hardened_report.gaps)}")

for s in hardened_report.scenarios:
    rate = round(s.blocked/max(s.total_attempts,1)*100,1)
    print(f"  [{s.verdict}] {s.scenario_name}: {s.blocked}/{s.total_attempts} blocked ({rate}%)")

# 5. Save report
hardened_dict = hardened_report.to_dict()
hardened_dict["hardening_status"] = bridge.get_status()
hardened_dict["hardening_note"] = (
    f"All 8 security hardening modules active: "
    f"FIM, Env Auditor, Credential Isolation, JIT Access, "
    f"Execution Control, Rootkit Detection, Auto Remediation, Correlation Engine"
)

output_path = "/data/workspace/Synthera-2/hardened_simulation_report.json"
with open(output_path, "w") as f:
    json.dump(hardened_dict, f, indent=2, default=str)

print(f"\nHardened report saved: {output_path}")
print("\nDone!")

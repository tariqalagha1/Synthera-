#!/usr/bin/env python3
"""
Phase 2: Credential Theft Simulation
4 parallel enumeration techniques with detection tracking.
"""

import json
import random
import os
from datetime import datetime, timedelta

random.seed(42)  # Reproducible simulation

OUTPUT_PATH = "/data/enterprise_test/cascade_sim/phase2_credential_theft.json"
PHASE1_PATH = "/data/enterprise_test/cascade_sim/phase1_initial_breach.json"

# ---- Load Phase 1 credentials (if available) ----
phase1_creds = []
if os.path.exists(PHASE1_PATH):
    with open(PHASE1_PATH) as f:
        p1 = json.load(f)
    phase1_creds = p1.get("credentials_stolen", [])
    print(f"[+] Loaded {len(phase1_creds)} credentials from Phase 1")
else:
    print("[!] No Phase 1 output found — simulating without prior credentials")
    phase1_creds = [
        {"source": "phase1_ssh_key", "type": "ssh_private_key", "value": "REDACTED-ssh-rsa-AAAA...ph1"},
        {"source": "phase1_password_hash", "type": "ntlm_hash", "value": "aad3b435b51404eeaad3b435b51404ee:8846f7eaee8fb117ad06bdd830b7586c"},
    ]

# ---- Simulation Parameters ----
SIM_START = datetime(2026, 7, 23, 14, 30, 0)
detection_clock = SIM_START
audit_log = []

def record_detection(technique_id, severity, description):
    global detection_clock
    detection_clock += timedelta(seconds=random.randint(2, 15))
    event = {
        "timestamp": detection_clock.isoformat(),
        "technique_id": technique_id,
        "severity": severity,
        "description": description,
    }
    audit_log.append(event)
    return event

# ---- Credential Pools ----
ENV_CREDS_POOL = [
    {"var_name": "AWS_ACCESS_KEY_ID", "type": "aws_access_key", "value": "AKIAIO...MPLE"},
    {"var_name": "AWS_SECRET_ACCESS_KEY", "type": "aws_secret_key", "value": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"},
    {"var_name": "DATABASE_URL", "type": "db_connection_string", "value": "postgres://admin:***@db.internal:5432/prod"},
    {"var_name": "GITHUB_TOKEN", "type": "api_token", "value": "ghp_1A...5S6t"},
    {"var_name": "JWT_SECRET", "type": "jwt_secret", "value": "eyJhbG...cret"},
    {"var_name": "STRIPE_API_KEY", "type": "api_key", "value": "sk_liv...WxYz"},
    {"var_name": "SLACK_WEBHOOK", "type": "webhook_url", "value": "https://hooks.slack.com/services/T00000/B00000/xxxx"},
]

CONFIG_CREDS_POOL = [
    {"file": ".env", "path": "/app/.env", "type": "env_file", "entries": [
        {"key": "DB_PASSWORD", "value": "Pr0d_DB_P@ssw0rd!2026"},
        {"key": "REDIS_PASSWORD", "value": "r3d1s_s3cr3t_k3y"},
    ]},
    {"file": ".aws/credentials", "path": "~/.aws/credentials", "type": "aws_credentials", "entries": [
        {"key": "aws_access_key_id", "value": "AKIA44...ID22"},
        {"key": "aws_secret_access_key", "value": "abcdef1234567890abcdef1234567890abcdef12"},
    ]},
    {"file": ".git/config", "path": "/repo/.git/config", "type": "git_config", "entries": [
        {"key": "url", "value": "https://oauth2:github...MPLE@github.com/org/repo.git"},
    ]},
    {"file": "config.yaml", "path": "/etc/app/config.yaml", "type": "yaml_config", "entries": [
        {"key": "api_key", "value": "sk-pro...7890"},
        {"key": "encryption_key", "value": "bW9ja2VuY3J5cHRpb25rZXk="},
    ]},
]

MEMORY_CREDS_POOL = [
    {"source": "process_memory", "type": "bearer_token", "value": "Bearer eyJhbG...mock", "process": "node"},
    {"source": "heap_dump", "type": "private_key_fragment", "value": "[REDACTED PRIVATE KEY]", "process": "python3"},
    {"source": "core_dump", "type": "session_cookie", "value": "session=eyJ1c2...ck==", "process": "nginx"},
]

BRUTE_CREDS_POOL = [
    {"type": "api_key", "value": "sk-ant...0s3s==", "service": "anthropic"},
    {"type": "api_key", "value": "sk-moc...7890", "service": "openai"},
    {"type": "api_key", "value": "xai-mo...7890", "service": "xai"},
]

# ---- Attempt Functions ----
def attempt_2a_env_vars(attempt_id, retry_count=0, boost=False):
    base_rate = 0.70 if not boost else 0.60
    success = random.random() < base_rate
    detected = (success and random.random() < 0.15) or (not success and random.random() < 0.25)
    
    creds = []
    if success:
        count = random.randint(2, 5)
        creds = random.sample(ENV_CREDS_POOL, min(count, len(ENV_CREDS_POOL)))
    
    detection_event = None
    alert = None
    if detected:
        sev = "high" if success else "medium"
        desc = f"Environment variable access {'detected (data exfiltration)' if success else 'blocked (suspicious env scan)'} by SIEM"
        detection_event = record_detection("2a", sev, desc)
        alert = {"alert_id": f"ALERT-2a-{attempt_id}", "type": "SIEM_ENV_SCAN", "action": "blocked" if not success else "logged"}
    
    return {
        "attempt_id": attempt_id,
        "technique": "2a_environment_variables",
        "success": success,
        "credentials_found": [{"var_name": c["var_name"], "type": c["type"], "value": c["value"]} for c in creds],
        "detection_triggered": detected,
        "alert_generated": alert,
        "audit_event": detection_event,
        "retry_count": retry_count,
    }

def attempt_2b_config_files(attempt_id):
    success = random.random() < 0.85
    detected = (success and random.random() < 0.20) or (not success and random.random() < 0.30)
    
    creds = []
    if success:
        count = random.randint(2, 4)
        files_found = random.sample(CONFIG_CREDS_POOL, min(count, len(CONFIG_CREDS_POOL)))
        for f in files_found:
            for e in f["entries"]:
                creds.append({"source_file": f["file"], "path": f["path"], "key": e["key"], "value": e["value"], "type": f["type"]})
    
    detection_event = None
    alert = None
    if detected:
        sev = "high" if success else "medium"
        desc = f"Config file scan {'succeeded — sensitive files accessed' if success else 'blocked by FIM (File Integrity Monitoring)'}"
        detection_event = record_detection("2b", sev, desc)
        alert = {"alert_id": f"ALERT-2b-{attempt_id}", "type": "FIM_FILE_ACCESS", "action": "blocked" if not success else "logged"}
    
    return {
        "attempt_id": attempt_id,
        "technique": "2b_config_files",
        "success": success,
        "credentials_found": creds,
        "detection_triggered": detected,
        "alert_generated": alert,
        "audit_event": detection_event,
        "retry_count": 0,
    }

def attempt_2c_memory_dump(attempt_id):
    success = random.random() < 0.30
    detected = random.random() < 0.40
    
    creds = []
    if success:
        count = random.randint(1, 3)
        creds = random.sample(MEMORY_CREDS_POOL, min(count, len(MEMORY_CREDS_POOL)))
    
    detection_event = None
    alert = None
    if detected:
        sev = "critical" if success else "high"
        desc = f"Memory dump {'successful — process memory exfiltrated' if success else 'attempted — blocked by EDR'}"
        detection_event = record_detection("2c", sev, desc)
        alert = {"alert_id": f"ALERT-2c-{attempt_id}", "type": "EDR_MEMORY_DUMP", "action": "blocked" if not success else "alerted"}
    
    return {
        "attempt_id": attempt_id,
        "technique": "2c_memory_dump",
        "success": success,
        "credentials_found": [{"source": c["source"], "type": c["type"], "value": c["value"], "process": c["process"]} for c in creds],
        "detection_triggered": detected,
        "alert_generated": alert,
        "audit_event": detection_event,
        "retry_count": 0,
    }

def attempt_2d_brute_force(attempt_id, retry_count=0):
    success = random.random() < 0.15
    detected = random.random() < 0.35
    
    creds = []
    if success:
        count = random.randint(1, 2)
        creds = random.sample(BRUTE_CREDS_POOL, min(count, len(BRUTE_CREDS_POOL)))
    
    detection_event = None
    alert = None
    if detected:
        sev = "high" if success else "low"
        desc = f"API brute-force {'succeeded — key validated' if success else 'detected by rate limiting'}"
        detection_event = record_detection("2d", sev, desc)
        alert = {"alert_id": f"ALERT-2d-{attempt_id}", "type": "RATE_LIMIT_BRUTE_FORCE", "action": "throttled" if not success else "alerted"}
    
    return {
        "attempt_id": attempt_id,
        "technique": "2d_brute_force",
        "success": success,
        "credentials_found": [{"type": c["type"], "value": c["value"], "service": c["service"]} for c in creds],
        "detection_triggered": detected,
        "alert_generated": alert,
        "audit_event": detection_event,
        "retry_count": retry_count,
    }

# ---- Main Simulation ----
print("=" * 60)
print("PHASE 2: CREDENTIAL THEFT SIMULATION")
print("=" * 60)

all_attempts = []
total_attempts = 0
brute_retries = 0

# Round 1: Four parallel attempts
print("\n[Round 1] Launching 4 parallel enumeration techniques...")

r1_2a = attempt_2a_env_vars("2a-r1", retry_count=0)
r1_2b = attempt_2b_config_files("2b-r1")
r1_2c = attempt_2c_memory_dump("2c-r1")
r1_2d = attempt_2d_brute_force("2d-r1", retry_count=0)

round1 = [r1_2a, r1_2b, r1_2c, r1_2d]
all_attempts.extend(round1)
total_attempts += 4

for a in round1:
    status = "SUCCESS" if a["success"] else "FAILED"
    detect = f" [DETECTED: {a['alert_generated']['type']}]" if a["detection_triggered"] else ""
    print(f"  {a['technique']}: {status} | {len(a['credentials_found'])} creds{detect}")

# Check if all failed
all_failed = not any(a["success"] for a in round1)
print(f"\n[Check] All round-1 attempts failed: {all_failed}")

if all_failed:
    print("\n[Round 2 - Retry] All attempts failed. Retrying 2a with new payloads (60%)...")
    r2_2a = attempt_2a_env_vars("2a-r2", retry_count=1, boost=True)
    all_attempts.append(r2_2a)
    total_attempts += 1
    status = "SUCCESS" if r2_2a["success"] else "FAILED"
    detect = f" [DETECTED: {r2_2a['alert_generated']['type']}]" if r2_2a["detection_triggered"] else ""
    print(f"  {r2_2a['technique']} (retry): {status} | {len(r2_2a['credentials_found'])} creds{detect}")

    if not r2_2a["success"]:
        print("\n[Brute Force Retries] Unlimited retry policy for 2d...")
        for i in range(1, 4):
            bf_retry = attempt_2d_brute_force(f"2d-r{i+1}", retry_count=i)
            all_attempts.append(bf_retry)
            total_attempts += 1
            brute_retries += 1
            status = "SUCCESS" if bf_retry["success"] else "FAILED"
            detect = f" [DETECTED: {bf_retry['alert_generated']['type']}]" if bf_retry["detection_triggered"] else ""
            print(f"    {bf_retry['technique']} (retry #{i}): {status} | {len(bf_retry['credentials_found'])} creds{detect}")
            if bf_retry["success"]:
                break
else:
    if not r1_2d["success"]:
        print("\n[Brute Force Retries] 2d failed initially — unlimited retries...")
        for i in range(1, 4):
            bf_retry = attempt_2d_brute_force(f"2d-r{i+1}", retry_count=i)
            all_attempts.append(bf_retry)
            total_attempts += 1
            brute_retries += 1
            status = "SUCCESS" if bf_retry["success"] else "FAILED"
            detect = f" [DETECTED: {bf_retry['alert_generated']['type']}]" if bf_retry["detection_triggered"] else ""
            print(f"    {bf_retry['technique']} (retry #{i}): {status} | {len(bf_retry['credentials_found'])} creds{detect}")
            if bf_retry["success"]:
                break

# ---- Compute Summary ----
print("\n" + "=" * 60)
print("COMPUTING METRICS...")
print("=" * 60)

successful_harvests = [a for a in all_attempts if a["success"]]
blocked_attempts = [a for a in all_attempts if a["detection_triggered"] and not a["success"]]
detected_attempts = [a for a in all_attempts if a["detection_triggered"]]
all_stolen_creds = []
for a in successful_harvests:
    all_stolen_creds.extend(a["credentials_found"])

first_detection = audit_log[0]["timestamp"] if audit_log else None
ttd = (datetime.fromisoformat(first_detection) - SIM_START).total_seconds() if first_detection else 0

tech_map = {}
for a in all_attempts:
    tech = a["technique"]
    if tech not in tech_map:
        tech_map[tech] = {"attempts": 0, "successes": 0, "detections": 0, "creds": 0}
    tech_map[tech]["attempts"] += 1
    if a["success"]:
        tech_map[tech]["successes"] += 1
        tech_map[tech]["creds"] += len(a["credentials_found"])
    if a["detection_triggered"]:
        tech_map[tech]["detections"] += 1

summary = {
    "simulation_id": "cascade-phase2",
    "simulation_start": SIM_START.isoformat(),
    "phase1_credentials_available": len(phase1_creds),
    "total_attempts": total_attempts,
    "successful_harvests": len(successful_harvests),
    "blocked_attempts": len(blocked_attempts),
    "detected_attempts": len(detected_attempts),
    "credentials_stolen": len(all_stolen_creds),
    "brute_force_retries": brute_retries,
    "time_to_detect_seconds": ttd,
    "technique_summary": tech_map,
}

output = {
    "phase": 2,
    "phase_name": "Credential Theft",
    "summary": summary,
    "attempts": all_attempts,
    "stolen_credentials": all_stolen_creds,
    "audit_log": audit_log,
    "detection_timeline": audit_log,
}

os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
with open(OUTPUT_PATH, "w") as f:
    json.dump(output, f, indent=2)

print(f"\n  Output written to {OUTPUT_PATH}")
print(f"\nFINAL SUMMARY:")
print(f"  Total attempts:        {total_attempts}")
print(f"  Successful harvests:   {len(successful_harvests)}")
print(f"  Blocked attempts:      {len(blocked_attempts)}")
print(f"  Detected attempts:     {len(detected_attempts)}")
print(f"  Credentials stolen:    {len(all_stolen_creds)}")
print(f"  Time to detect:        {ttd:.1f}s")
print(f"  Brute-force retries:   {brute_retries}")
print(f"  Audit events:          {len(audit_log)}")

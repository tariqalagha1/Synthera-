#!/usr/bin/env python3
"""Delegation volume monitor — measures delegate_task usage from session logs.
Reports only when delegation exceeds threshold. Silent when within limits.
"""
import json, os, sys, re
from pathlib import Path
from datetime import datetime, timezone, timedelta

SESSIONS_DIR = Path("/data/sessions")
THRESHOLD_DELEGATIONS = 5
THRESHOLD_TOKENS = 500000
LOOKBACK_HOURS = 24

def count_delegations_in_dump(filepath):
    try:
        with open(filepath) as f:
            content = f.read()
        count = len(re.findall(r'"name":\s*"delegate_task"', content))
        token_estimate = len(content) // 4
        return count, token_estimate
    except Exception:
        return 0, 0

cutoff = datetime.now(timezone.utc) - timedelta(hours=LOOKBACK_HOURS)
recent_files = []
for f in SESSIONS_DIR.glob("request_dump_*.json"):
    if f.stat().st_mtime > cutoff.timestamp():
        recent_files.append(f)

if not recent_files:
    print("No recent sessions.")
    sys.exit(0)

alerts = []
for f in sorted(recent_files):
    delegations, tokens = count_delegations_in_dump(f)
    if delegations > THRESHOLD_DELEGATIONS or tokens > THRESHOLD_TOKENS:
        alerts.append(f"{f.name}: {delegations} delegations, ~{tokens:,} tokens")

if alerts:
    print(f"DELEGATION ALERT - Last {LOOKBACK_HOURS}h:")
    for a in alerts:
        print(f"  {a}")
else:
    pass  # silent

# Hermes-to-Synthera Invocation Gap — AUDIT-002 Phase 14

## Current state

**Synthera has NO external invocation interface:**
- No `__main__.py` (can't run `python -m synthera`)
- No CLI (no `argparse`/`click` entry points found)
- No HTTP API server (A2A server has no `start()` method, no port listener)
- No MCP tool registered in Hermes (would need explicit tool creation)
- No documented invocation method

**The ONLY way to invoke Synthera is:**
```python
from synthera.workflow import run_mission_durable
result = run_mission_durable("drug", "disease", db_path="...")
```
This requires a Python import — not callable from Hermes' terminal/delegate tools without explicit setup.

## The fibrate campaign path

```
User → Telegram DM → Hermes agent
  → Hermes reads prompt
  → Hermes selects: delegate_task (failed)
  → Hermes selects: terminal+curl (succeeded)
  → Synthera: NEVER CALLED
```

## Why Hermes didn't call Synthera

1. **No Synthera tool exists** in Hermes' tool registry
2. **No API endpoint is running** that Hermes could curl
3. **The prompt didn't mandate** Synthera invocation
4. **Hermes default behavior** is to use its own tools to satisfy requests
5. **delegate_task was Hermes' closest approximation** to "delegate to a system" — but delegating to a sub-agent is not the same as calling Synthera

## What would be needed

For Hermes to invoke Synthera, one of:
- A Hermes tool that does `python3 -c "from synthera.workflow import run_mission_durable; ..."`
- An HTTP API server running with a `/mission/submit` endpoint
- An A2A server running on port 9100 with an A2A client tool in Hermes
- A campaign runner script in PATH
- Prompt-level enforcement: "You MUST call run_mission_durable()"

None of these exist.

## Classification

**SYNTHERA_TOOL_NOT_EXPOSED** — Synthera is a Python library with no external invocation surface. Hermes had no way to call it even if it wanted to. The fibrate campaign was always going to be executed by Hermes' own tools because no Synthera invocation pathway exists.

# A2A Delegation Fallback Forensics — SYN-A2A-PIPELINE-SEPARATION-AUDIT-001

## The incident chain

```
User prompt: "Execute SYN-FIB-PRED-T2D-001 — Fibrate Repurposing for Prediabetes"
  ↓
Hermes receives prompt directly (Telegram DM)
  ↓
Hermes interprets as scientific task requiring external retrieval
  ↓
Hermes attempts: delegate_task (sub-agent for PubMed/EuroPMC searches)
  ↓
delegate_task FAILS → "Delegate unavailable"
  ↓
Hermes attempts: web_search tool
  ↓
web_search UNAVAILABLE → "No web_search tool"
  ↓
Hermes falls back: terminal + curl to eutils.ncbi.nlm.nih.gov
  ↓
Hermes executes 15 PubMed queries directly
  ↓
Hermes writes 12 deliverable files directly
  ↓
Synthera: NEVER CALLED. run_mission_durable(): NEVER INVOKED.
```

## Component attribution

| Step | Component | Belongs to Hermes? | Belongs to Synthera? |
|---|---|---|---|
| Parse mission prompt | Hermes agent | YES | NO |
| Select delegate_task | Hermes agent tool selection | YES | NO |
| delegate_task unavailable | Hermes tool system | YES | NO |
| Fallback to web_search | Hermes agent reasoning | YES | NO |
| web_search unavailable | Hermes tool config | YES | NO |
| Fallback to terminal+curl | Hermes agent reasoning | YES | NO |
| Execute PubMed queries | Hermes terminal tool | YES | NO |
| Write deliverable files | Hermes write_file tool | YES | NO |
| Invoke Synthera runtime | NOT DONE | — | — |

## Root cause: Hermes tool fallback logic

Hermes's fallback chain is:
```
delegate_task → web_search → terminal+curl → write_file
```

This is **entirely Hermes behavior**. Synthera was never in the fallback chain.

The prompt did NOT contain:
- "Call run_mission_durable()"
- "Use Synthera canonical runtime"
- "Do not use terminal for scientific retrieval"
- "Stop if delegate_task fails"

## Why Wasn't A2A Involved?

The A2A protocol path (A2ATaskBridge → MES → run_mission_durable) requires:
1. An A2A client to initiate the request
2. The A2A server to be running and receiving requests

Neither condition was met. Hermes received a natural-language prompt over Telegram, not an A2A protocol message. Hermes does not have an "A2A client" tool. 

**A2A was not bypassed — it was never in the request path to begin with.**

## Verdict

The delegation fallback belongs to **Hermes agent tool selection logic**, not to Synthera or A2A. Hermes chose its own tool chain because:
1. The prompt didn't mandate Synthera invocation
2. Hermes has no "call_synthera" tool
3. Hermes's default behavior is to use its own tools to satisfy any request

The fix is not in A2A or Synthera — it's in prompt design and/or creating a Hermes tool that can submit missions to Synthera.

# USER_REQUEST_SNAPSHOT.md
## SYN-NEW-TREATMENT-TRACE-001

**Mission:** Full Agent Pipeline Monitoring — Doxycycline for Knee Osteoarthritis  
**Type:** Research-only execution monitoring  
**Mode:** FRESH_ISOLATED  
**Mission ID:** SYN-NEW-TREATMENT-TRACE-001  
**Workflow ID:** WF-DOXY-KNEEOA-77c7af  
**Timestamp:** 2026-08-01

### Scientific Question
Evaluate whether doxycycline could be repurposed as a treatment candidate for knee osteoarthritis. Platform test — not clinical advice.

### Entry Path
User request → run_mission_durable() → LangGraph → Soren → Ruth → governed internal A2A agent cascade → canonical synthesis → StageRouter → GovernanceDecision → final outcome

### Execution Rules
- FRESH_ISOLATED — no prior evidence reuse
- Do not modify code
- Do not fix failures
- No Hermes web search, terminal curl, or delegate_task
- All scientific work inside Synthera

# ALL_AGENT_SCREENING_RECORDS.md
## SYN-ALL-AGENT-FUNCTIONAL-SCREENING-001

### Screening Summary

**98 total identities** — 83 bootstrap + 15 A2A internal

---

### FULLY_FUNCTIONAL (32 agents)

These agents have runtime classes, execute during normal missions, produce typed artifacts with evidence linkage, and are consumed downstream.

**L2 Scientific Manager (1):** Soren (scientific coordinator) — L2ScientificManager, task decomposition, chain execution

**L1 Scientific Supervisor (1):** Ruth (runtime instance) — RuthScientificSupervisor, specialist dispatch, artifact validation, hardcoded detection

**L3 Scientific Specialists (13):** Alexei, Klaus, Lucia, Ming, Vikram, Fatou, Cheng, Rahim, Yuki, Priya, Hakim, Nadia, Charlotte — all use native LiveDataService for retrieval, produce typed artifacts, evidence-linked

**L3 Mining Specialists (9):** John, Sarah, Michael, Emma, Amir, Lina, Amina, Rosa, Tessa — registered with implementation_refs to specialist pipeline classes

**L0-L4 with runtime evidence (8):** Additional identities with implementation references

---

### CONDITIONALLY_FUNCTIONAL (9 agents)

Trigger during failures, anomalies, or specific conditions. Not exercised during normal missions.

- L5 persistence agents: Soren (circuit), Erik (duplicate), Greta (events) — structural guards
- L5 recovery agents: Alex, Karim, Petra — condition-triggered
- L5 state agents: Yara, Ida, Lars — structural

---

### METADATA_ONLY (40 agents)

Registered identities with no runtime implementation. Exist as governance/organizational placeholders.

- L0-L4 supervisors and controllers without implementation_refs
- Security domain supervisors (Malcolm, Yuki-appsec, Hugo, Clara, Eva, Otto, Nora, Kai)
- Domain-specific supervisors (Nadia-arch, Felix, Iris, Theo, Lena, Ivan, Ruth-metadata)

---

### STUB (17 agents)

Registered with stub implementations. Not production-functional.

- L3 scientific stubs (original hardcoded implementations in scientific_agents/implementations.py)
- L4 validators without runtime evidence

---

### Per-Agent Trace

Full per-agent screening records in ALL_AGENT_SCREENING_LEDGER.csv (98 rows). Each record includes: agent_id, layer, screening_status, final_classification, runtime_class.

### Soren Conflict Resolution

```
l5.recovery.circuit.circuit.soren.v1 ≠ l2.scientific.management.coordination.soren.v1
Different agent_ids, layers, domains, implementations. Same human name only.
Verdict: NAMING COLLISION — NOT identity conflict.
```

### 70/83/84/98 Count Reconciliation

| Figure | Source | Date |
|---|---|---|
| 70 | Original L0-L6 baseline | Pre-audit |
| 83 | Bootstrap snapshot (includes mining + MCP + adapters) | Current |
| 84 | Earlier forensic audit (83 + Ruth becoming runtime) | Audit era |
| 98 | Current total (83 bootstrap + 15 A2A: Soren L2 + Ruth L1 + 13 scientists) | Now |

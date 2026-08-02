# Agent Registry Forensic Architecture — AUDIT-002 Phase 8

## Registries that can resolve scientific agents

### 1. SCIENTIFIC_AGENTS dict (scientific_agents/__init__.py)
- **Writes:** Import-time instantiation of all 13 agent classes
- **Reads:** dispatch_to_agent() only
- **Stores:** Live agent instances (executable objects)
- **Queried by workflow.py:** NO
- **Queried by A2A:** YES (dispatch_to_agent)
- **Registration implies execution:** YES — it instantiates and holds live objects
- **But execution never happens:** Because dispatch_to_agent is dead code

### 2. Runtime Identity Bootstrap (runtime_identity_bootstrap.py)
- **Writes:** Manual identity registration entries
- **Reads:** Agent identity introspection (who am I?)
- **Stores:** Metadata (agent_id, name, layer, parent, impl class)
- **Queried by workflow.py:** NO
- **Registration implies execution:** NO — only identity registration

### 3. External Agent Registry (interoperability/registry/agent_registry.py)
- **Writes:** A2A client approve flow
- **Reads:** A2A client delegation
- **Stores:** External agent lifecycle (pending→approved→suspended→revoked)
- **For EXTERNAL agents only** — not Synthera's internal agents
- **Registration implies execution:** NO — only approval status

### 4. Enterprise Agent Registry (enterprise/agent_registry.py)
- **Writes:** Agent identity bootstrap
- **Reads:** Cascade engine, specialist selection
- **For legacy/mining specialists** — not the 13 scientific agents
- **13 scientific agents ARE registered here but never dispatched**

### 5. Agent Identity (enterprise/agent_identity.py)
- **Purely metadata registry** — resolves agent names from IDs
- No execution implications

## The architectural error

Synthera has confused **four distinct concepts** into one "agent" label:

| Concept | What it means | Scientific agents? |
|---|---|---|
| **Identity registration** | "Alexei exists as a named entity" | YES (registered) |
| **Runtime instantiation** | "Alexei can execute analyze()" | YES (instantiated) |
| **Workflow integration** | "Alexei receives tasks from workflow" | NO (never called) |
| **Production capability** | "Alexei produces verified scientific output" | NO (hardcoded stub) |

The gap between "identity registration" and "workflow integration" is the root cause.
Agents can be registered AND instantiated AND pass structural tests while having ZERO production execution.

## Verdict

The agent system has a **metadata registry** and a **runtime registry** (SCIENTIFIC_AGENTS dict), but no **routing registry** that connects the two to workflow.py. The registries agree with each other (both say Alexei exists) but neither connects to the production execution path.

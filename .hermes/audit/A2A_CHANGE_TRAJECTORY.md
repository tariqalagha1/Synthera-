# A2A Change Trajectory — SYN-A2A-PIPELINE-SEPARATION-AUDIT-001

## Baseline (d59dff2 — "production certification", 2026-07-29)

**State:** Pre-A2A. No scientific agents. No interoperability plane. `run_mission_durable()` existed and was fully functional. workflow.py had 22 node functions (intake, normalization, TDC, TxGNN, DeepChem, literature, ethnomedicine, rwe, serendipity, omics, mechanism, translational, aggregation, synthesis, ranking, portfolio, human_review, publication, post_market). Zero references to scientific agents.

## Commit 1: de4c26a (2026-08-01 18:49) — HERMES-A2A-NATIVE-001

**Files:** 22 files changed, +5,165 / -122 lines

**Added:**
- `src/synthera/a2a/` — server.py, client.py, governance.py, orchestrator.py, protocol.py, __init__.py
- `src/synthera/synthesis/` — models.py, node.py, causal_grader.py, claim_extractor.py, evidence_grouper.py
- `src/synthera/enterprise/human_review_package.py`
- `src/synthera/enterprise/output_intelligence.py`
- Tests: test_a2a_integration.py (760 lines), test_r1_adversarial.py, test_r3_adversarial.py

**Modified:**
- `workflow.py` — 544 lines changed: added _persist_evidence(), added synthesis imports, added _runtime_store global
- `control_plane/services.py` — 270 lines added
- `state/schema.py` — 18 lines added
- `execution/runtime_store.py` — 11 lines added

**Impact on routing:** First A2A server created with Agent Card. Added synthesis pipeline. workflow.py was modified for evidence persistence — but agents were NOT wired.

**Key: This commit did NOT add scientific agents.** Only governance, synthesis, A2A transport infrastructure.

## Commit 2: 597c330 (2026-08-01 19:09) — SYNTHERA-NATIVE-A2A-MCP-PLANE-001

**Files:** 6 new files, +1,300 lines

**Added:**
- `src/synthera/interoperability/execution/service.py` — MissionExecutionService (9 operations)
- `src/synthera/interoperability/contracts/models.py` — CapabilityDomain, TrustTier, DataSensitivity
- `src/synthera/interoperability/routing/router.py` — PolicyRouter (6 rules)
- `src/synthera/interoperability/a2a/server.py` — A2A server with 6 coarse skills
- `tests/test_interoperability_plane.py` — 25 runtime proofs

**Impact on routing:** Created interoperability plane. Moved A2A from `src/synthera/a2a/` to `src/synthera/interoperability/a2a/`. A2ATaskBridge routes through MissionExecutionService → run_mission_durable(). **Still no scientific agents.**

## Commit 3: b92ca49 (2026-08-01 19:37) — Complete Interoperability Plane

**Files:** 17 files, +2,381 / -205 lines

**Added:**
- `mcp/integration.py` — MCP tool routing
- `a2a/client.py` — 5-gate delegation
- `registry/agent_registry.py` — ExternalAgentRegistry
- `execution/durable.py` — SQLite DurableStore
- `execution/streaming.py` — SSE streaming
- `security/auth_bridge.py` — AuthBridge
- `security/injection_guard.py` — InjectionGuard
- `observability/tracing.py` — ObservabilityManager

**Impact:** Full plane built. Tests: 49/49 pass. **Still no scientific agents.**

## Commit 4: 5d135a4 (2026-08-02 08:10) — 13 Scientific Domain Agents

**Files:** 5 files, +1,694 lines

**Added:**
- `src/synthera/enterprise/scientific_agents/implementations.py` (695 lines)
- `src/synthera/enterprise/scientific_agents/contracts.py` (301 lines)
- `src/synthera/enterprise/scientific_agents/__init__.py` (68 lines)
- `tests/test_scientific_agents.py` (498 lines)

**Modified:**
- `runtime_identity_bootstrap.py` — 133 lines added: registered 13 agents under Ruth

**Impact:** 13 named agent classes added (Alexei, Klaus, Lucia, Ming, Vikram, Fatou, Cheng, Rahim, Yuki, Priya, Hakim, Nadia, Charlotte). Each has `analyze()` method. CRITICAL: analyze() returns hardcoded data — does NOT call data_plane engines. Comments say "Production: calls data_plane.X" but code fabricates payloads. **Agents were NEVER imported or called by workflow.py.**

## Commit 5: 2f70c85 (2026-08-02 08:18) — A2A plane reflects 13-agent cascade

**Files:** 3 files, +355 / -36 lines

**Modified:**
- `interoperability/a2a/server.py` — Agent Card expanded: 6→17 skills, added dispatch_to_agent()
- `interoperability/contracts/models.py` — 13 new CapabilityDomain values
- `tests/test_interoperability_plane.py` — +24 lines

**Impact:** Agent Card now advertises 17 skills. dispatch_to_agent() function created — directly calls agent.analyze(), bypassing run_mission_durable(). BUT: dispatch_to_agent() is NEVER called by any request handler. It's orphan code.

## Commits 6-7: 389f0ec, 82ae0cb, 14c7a3a, 9235402

Business reports, fibrate campaign, audit. No architectural changes.

---

## Key Finding: The "wiring" never happened

At no point did ANY commit:
1. Import scientific agents into workflow.py
2. Call agent.analyze() from within workflow.py
3. Call agent.analyze() from within node_discovery_* functions
4. Add agent execution to the LangGraph state machine
5. Add agent dispatch to StageRouter

The 13 agents were created, registered in identity bootstrap, advertised in A2A Agent Card — but NEVER connected to the production execution path.

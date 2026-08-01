"""
Synthera-2 A2A Client — discovers and delegates to external A2A agents.

Enables Synthera-2 to:
  1. Discover external A2A agents via their Agent Card
  2. Delegate tasks (e.g., literature search, mechanism analysis) to them
  3. Poll for task results or receive streaming updates
  4. Cancel delegated tasks

Integration: A2A agents are NOT registered as MCP tools. They have their
own registry (A2AAgentRegistry) and are governed through the same
StageRouter, audit, cancellation, and budget infrastructure as local tasks.
"""

from __future__ import annotations
import json, urllib.request, urllib.error, threading, time
from datetime import datetime, timezone
from uuid import uuid4
from typing import Any

from synthera.a2a.protocol import (
    Task, TaskState, Message, Part, PartType, Artifact,
    AgentCard, AgentSkill, AgentCapabilities, RegisteredAgent,
    JSONRPCRequest, JSONRPCResponse, JSONRPCErrorCode,
    TaskSendParams, TaskGetParams,
    TaskSendResult, TaskGetResult, TaskCancelParams, TaskCancelResult,
)


class A2AAgentRegistry:
    """Registry of approved external A2A agents.

    Agents must be explicitly approved before Synthera-2 will delegate to them.
    This prevents unauthorized agents from being invoked via A2A, and ensures
    A2A agents are never confused with MCP tools.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._agents: dict[str, RegisteredAgent] = {}

    def discover(self, url: str) -> AgentCard | None:
        """Discover an agent by fetching its Agent Card."""
        card_url = f"{url.rstrip('/')}/.well-known/agent.json"
        try:
            req = urllib.request.Request(card_url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read())

            # Parse skills
            skills = []
            for s in data.get("skills", []):
                skills.append(AgentSkill(
                    id=s.get("id", ""), name=s.get("name", ""),
                    description=s.get("description", ""),
                    tags=s.get("tags", []),
                    examples=s.get("examples", []),
                    input_modes=s.get("inputModes", s.get("input_modes", [])),
                    output_modes=s.get("outputModes", s.get("output_modes", [])),
                ))

            caps = data.get("capabilities", {})
            return AgentCard(
                name=data.get("name", ""),
                description=data.get("description", ""),
                url=data.get("url", url),
                version=data.get("version", ""),
                capabilities=AgentCapabilities(
                    streaming=caps.get("streaming", False),
                    push_notifications=caps.get("pushNotifications", caps.get("push_notifications", False)),
                    state_transition_history=caps.get("stateTransitionHistory", caps.get("state_transition_history", True)),
                ),
                skills=skills,
            )
        except Exception:
            return None

    def register(self, agent: RegisteredAgent) -> RegisteredAgent:
        with self._lock:
            self._agents[agent.agent_id] = agent
        return agent

    def approve(self, agent_id: str) -> bool:
        with self._lock:
            agent = self._agents.get(agent_id)
            if agent:
                agent.approved = True
                return True
        return False

    def revoke(self, agent_id: str) -> bool:
        with self._lock:
            agent = self._agents.get(agent_id)
            if agent:
                agent.approved = False
                return True
        return False

    def get(self, agent_id: str) -> RegisteredAgent | None:
        with self._lock:
            return self._agents.get(agent_id)

    def list_approved(self) -> list[RegisteredAgent]:
        with self._lock:
            return [a for a in self._agents.values() if a.approved]

    def list_all(self) -> list[RegisteredAgent]:
        with self._lock:
            return list(self._agents.values())

    def remove(self, agent_id: str):
        with self._lock:
            self._agents.pop(agent_id, None)


class A2AClient:
    """Synthera-2 A2A Client — delegates tasks to external A2A agents.

    Usage:
        client = A2AClient(registry)
        result = client.send_task(agent_id, "Search literature for metformin T2D")
        task = client.get_task(agent_id, result.task.id)
    """

    def __init__(self, registry: A2AAgentRegistry, timeout: int = 300):
        self.registry = registry
        self.timeout = timeout

    def send_task(self, agent_id: str, text: str,
                  data: dict | None = None,
                  session_id: str = "",
                  blocking: bool = True) -> Task | None:
        """Send a task to an approved A2A agent.

        Args:
            agent_id: Registered agent ID
            text: Text instruction for the agent
            data: Optional structured data payload
            session_id: Session correlation ID
            blocking: If True, polls until task completes or times out

        Returns:
            Task result, or None if agent not found/not approved/failed.
        """
        agent = self.registry.get(agent_id)
        if not agent or not agent.approved:
            return None

        # Build message
        parts = [Part(type="text", text=text)]
        if data:
            parts.append(Part(type="data", data=data))

        message = Message(role="user", parts=parts)

        # Build JSON-RPC request
        task_id = str(uuid4())
        request = JSONRPCRequest(
            id=str(uuid4()),
            method="tasks/send",
            params={
                "id": task_id,
                "sessionId": session_id,
                "message": {
                    "messageId": message.message_id,
                    "role": message.role,
                    "parts": [
                        {
                            "type": p.type,
                            "text": p.text if p.type == "text" else "",
                            "data": p.data if p.type == "data" else {},
                        }
                        for p in message.parts
                    ],
                    "metadata": message.metadata,
                },
                "metadata": {},
            },
        )

        try:
            resp_data = self._rpc_call(agent.url, request)
            if resp_data is None:
                return None

            task_dict = resp_data.get("result", {}).get("task", {})
            task = self._parse_task(task_dict)

            if blocking:
                task = self._poll_until_complete(agent, task)

            return task
        except Exception:
            return None

    def get_task(self, agent_id: str, task_id: str) -> Task | None:
        """Poll for task status."""
        agent = self.registry.get(agent_id)
        if not agent or not agent.approved:
            return None

        request = JSONRPCRequest(
            id=str(uuid4()),
            method="tasks/get",
            params={"id": task_id},
        )
        try:
            resp_data = self._rpc_call(agent.url, request)
            if resp_data is None:
                return None
            task_dict = resp_data.get("result", {}).get("task", {})
            return self._parse_task(task_dict)
        except Exception:
            return None

    def cancel_task(self, agent_id: str, task_id: str) -> bool:
        """Cancel a delegated task."""
        agent = self.registry.get(agent_id)
        if not agent or not agent.approved:
            return False

        request = JSONRPCRequest(
            id=str(uuid4()),
            method="tasks/cancel",
            params={"id": task_id},
        )
        try:
            resp_data = self._rpc_call(agent.url, request)
            return resp_data is not None and "error" not in resp_data
        except Exception:
            return False

    def _poll_until_complete(self, agent: RegisteredAgent,
                             task: Task) -> Task:
        """Poll task status until complete or timeout."""
        deadline = time.time() + agent.timeout_seconds
        while time.time() < deadline:
            if task.status in (TaskState.COMPLETED, TaskState.FAILED,
                               TaskState.CANCELLED, TaskState.REJECTED):
                return task
            time.sleep(2)
            updated = self.get_task(agent.agent_id, task.id)
            if updated:
                task = updated
        return task

    def _rpc_call(self, url: str, request: JSONRPCRequest) -> dict | None:
        """Make a JSON-RPC 2.0 call to an A2A endpoint."""
        body = json.dumps({
            "jsonrpc": request.jsonrpc,
            "id": request.id,
            "method": request.method,
            "params": request.params,
        }).encode()

        req = urllib.request.Request(
            url.rstrip("/"),
            data=body,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            try:
                return json.loads(e.read())
            except Exception:
                return None
        except Exception:
            return None

    @staticmethod
    def _parse_task(data: dict) -> Task:
        """Parse A2A task dict into Task object."""
        task = Task(
            id=data.get("id", ""),
            session_id=data.get("sessionId", data.get("session_id", "")),
            context_id=data.get("contextId", data.get("context_id", "")),
            metadata=data.get("metadata", {}),
        )

        status_data = data.get("status", {})
        state_str = status_data.get("state", "submitted")
        try:
            task.status = TaskState(state_str)
        except ValueError:
            task.status = TaskState.SUBMITTED

        task.error = data.get("error", "") or ""

        # Parse history
        for msg_data in data.get("history", []):
            parts = []
            for p in msg_data.get("parts", []):
                parts.append(Part(
                    type=p.get("type", "text"),
                    text=p.get("text", ""),
                    file_uri=p.get("fileUri", p.get("file_uri", "")),
                    file_mime_type=p.get("mimeType", p.get("file_mime_type", "")),
                    data=p.get("data", {}),
                ))
            task.history.append(Message(
                message_id=msg_data.get("messageId", ""),
                role=msg_data.get("role", "user"),
                parts=parts,
                metadata=msg_data.get("metadata", {}),
            ))

        # Parse artifacts
        for art_data in data.get("artifacts", []):
            parts = []
            for p in art_data.get("parts", []):
                parts.append(Part(
                    type=p.get("type", "text"),
                    text=p.get("text", ""),
                    data=p.get("data", {}),
                ))
            task.artifacts.append(Artifact(
                artifact_id=art_data.get("artifactId", ""),
                name=art_data.get("name", ""),
                description=art_data.get("description", ""),
                parts=parts,
                metadata=art_data.get("metadata", {}),
            ))

        return task

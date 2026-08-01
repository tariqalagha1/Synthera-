"""
Synthera-2 A2A Server — exposes Synthera-2 as a discoverable A2A agent.

Routes: GET /.well-known/agent.json | POST / (JSON-RPC tasks/send, tasks/get, tasks/cancel)
"""
from __future__ import annotations
import json, threading, time, queue, os, sys
from datetime import datetime, timezone
from http.server import HTTPServer, BaseHTTPRequestHandler
from uuid import uuid4

from synthera.a2a.protocol import (
    Task, TaskState, Message, Part, Artifact, AgentCard, AgentSkill, AgentCapabilities,
    JSONRPCResponse, JSONRPCErrorCode, A2AMissionMapping, TaskStatusUpdateEvent,
)

def build_synthera_agent_card(base_url: str = "http://localhost:9100") -> AgentCard:
    return AgentCard(
        name="Synthera-2", version="2.0.0", url=base_url,
        description="Synthera-2 Therapeutic Discovery Engine — AI-native drug repurposing with 10-domain discovery, L0-L6 causal grading, full provenance, 6 stakeholder packages.",
        capabilities=AgentCapabilities(streaming=True, push_notifications=False, state_transition_history=True),
        skills=[
            AgentSkill(id="drug_repurposing_discovery", name="Drug Repurposing Discovery",
                description="Full repurposing mission. Provide drug + disease name.",
                tags=["drug-repurposing","discovery","evidence-synthesis"],
                examples=["Repurpose Metformin for Type 2 Diabetes"],
                input_modes=["text","data"], output_modes=["text","data"]),
            AgentSkill(id="evidence_synthesis_only", name="Evidence Synthesis",
                description="Synthesis only — provide evidence records.",
                tags=["evidence","synthesis","causal-grading"],
                input_modes=["data"], output_modes=["data"]),
        ],
    )

class A2ATaskStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._tasks: dict[str, Task] = {}
        self._mappings: dict[str, A2AMissionMapping] = {}
        self._queues: dict[str, queue.Queue] = {}
    def create(self, t: Task) -> Task:
        with self._lock: self._tasks[t.id] = t; self._queues[t.id] = queue.Queue(); return t
    def get(self, tid: str) -> Task | None:
        with self._lock: return self._tasks.get(tid)
    def update(self, tid: str, status: TaskState | None = None, history=None, artifacts=None, error=""):
        with self._lock:
            t = self._tasks.get(tid)
            if not t: return None
            if status: t.status = status
            if history is not None: t.history = history
            if artifacts is not None: t.artifacts = artifacts
            if error: t.error = error
            t.updated_at = datetime.now(timezone.utc).isoformat()
            final = t.status in (TaskState.COMPLETED, TaskState.FAILED, TaskState.CANCELLED)
            try: self._queues.get(tid, queue.Queue()).put_nowait(TaskStatusUpdateEvent(task_id=tid, status=t.status, final=final))
            except: pass
            return t
    def queue(self, tid: str): return self._queues.get(tid)
    def set_mapping(self, m: A2AMissionMapping):
        with self._lock: self._mappings[m.a2a_task_id] = m
    def get_mapping(self, tid: str):
        with self._lock: return self._mappings.get(tid)

class A2ATaskExecutor:
    def __init__(self, store: A2ATaskStore, db_path: str = "/tmp/synthera_a2a.db"):
        self.store = store; self.db_path = db_path; self._running: dict[str, threading.Thread] = {}
    def execute(self, task: Task, message: Message):
        self.store.update(task.id, status=TaskState.WORKING)
        t = threading.Thread(target=self._run, args=(task, message), daemon=True, name=f"a2a-{task.id[:8]}")
        self._running[task.id] = t; t.start()
    def _run(self, task: Task, message: Message):
        try:
            drug, disease, mtype = self._parse(message)
            history = list(task.history) + [Message(role="agent", parts=[Part(type="text", text=f"Processing: {drug} for {disease}")])]
            self.store.update(task.id, history=history)
            sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
            from synthera.workflow import run_mission_durable
            db = f"{self.db_path}.{task.id[:8]}"
            r = run_mission_durable(drug_name=drug, disease_name=disease, db_path=db, mission_type=mtype, silent=True)
            artifacts = self._to_artifacts(task.id, r, drug, disease)
            cs = r.get("control_state", {})
            mid = cs.workflow_id if hasattr(cs, "workflow_id") else cs.get("workflow_id", task.id)
            m = A2AMissionMapping(a2a_task_id=task.id, synthera_mission_id=mid, drug_name=drug, disease_name=disease)
            m.correlation_hash = m.compute_hash(); self.store.set_mapping(m)
            sci = r.get("scientific_state", {}); ctx = sci.input_context if hasattr(sci, "input_context") else sci.get("input_context", {})
            syn = ctx.get("synthesis_result"); nc = getattr(syn, "total_claims", 0) if syn else 0; bl = getattr(syn, "highest_causal_level", "L0") if syn else "L0"
            history.append(Message(role="agent", parts=[Part(type="text", text=f"Complete. {nc} claims, level {bl}. 6 packages generated.")]))
            self.store.update(task.id, status=TaskState.COMPLETED, history=history, artifacts=artifacts)
        except Exception as e:
            self.store.update(task.id, status=TaskState.FAILED, error=str(e))
        finally:
            self._running.pop(task.id, None)
            try:
                for ext in ["", "-wal", "-shm"]: os.unlink(f"{self.db_path}.{task.id[:8]}{ext}")
            except: pass
    @staticmethod
    def _parse(msg: Message) -> tuple[str, str, str]:
        d, dis, mt = "Metformin", "Type 2 Diabetes", "FULL_DISCOVERY"
        for p in msg.parts:
            if p.type == "data" and p.data:
                d = p.data.get("drug_name", d); dis = p.data.get("disease_name", dis); mt = p.data.get("mission_type", mt)
            elif p.type == "text" and p.text and " for " in p.text.lower():
                parts = p.text.split(" for ", 1); d = parts[0].strip(); dis = parts[1].strip()
        return d, dis, mt
    @staticmethod
    def _to_artifacts(tid: str, r: dict, drug: str, disease: str) -> list[Artifact]:
        sci = r.get("scientific_state", {}); ctx = sci.input_context if hasattr(sci, "input_context") else sci.get("input_context", {})
        cs = r.get("control_state", {}); syn = ctx.get("synthesis_result"); pkg = ctx.get("human_review_package", {})
        text = f"# Synthera-2 Report\n**Drug:** {drug}\n**Disease:** {disease}\n"
        if syn:
            text += f"## Synthesis\n- {getattr(syn,'total_claims',0)} claims, {getattr(syn,'total_evidence',0)} evidence\n- Best level: {getattr(syn,'highest_causal_level','L0')}\n- {getattr(syn,'claims_with_provenance',0)} provenanced\n"
        if pkg: text += f"## Review\n- {pkg.get('recommended_action','N/A')}: {pkg.get('action_rationale','N/A')[:200]}\n"
        arts = [Artifact(name="Executive Summary", description=f"{drug} → {disease}", parts=[Part(type="text", text=text)])]
        pkgs = ctx.get("stakeholder_packages", {})
        if pkgs: arts.append(Artifact(name="Stakeholder Packages", description="6 packages", parts=[Part(type="data", data=pkgs)]))
        claims = ctx.get("synthesis_claims", [])
        if claims: arts.append(Artifact(name="Scientific Claims", description=f"{len(claims)} claims", parts=[Part(type="data", data={"claims": claims[:50]})]))
        return arts
    def cancel(self, tid: str) -> bool:
        t = self._running.get(tid)
        if not t or not t.is_alive(): return False
        self.store.update(tid, status=TaskState.CANCELLED); return True

class A2AHandler(BaseHTTPRequestHandler):
    task_store: A2ATaskStore = None; task_executor: A2ATaskExecutor = None; agent_card: AgentCard = None
    def do_GET(self):
        if self.path == "/.well-known/agent.json": self._json(200, self.agent_card.to_dict())
        elif self.path.startswith("/tasks/") and self.path.endswith("/stream"): self._stream(self.path.split("/")[-2])
        elif self.path == "/health": self._json(200, {"status":"healthy"})
        else: self._err(404, JSONRPCErrorCode.METHOD_NOT_FOUND, "Not found", http=404)
    def do_POST(self):
        if self.path != "/": return self._err(404, JSONRPCErrorCode.METHOD_NOT_FOUND, "JSON-RPC at /", http=404)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            m, rid, p = body.get("method",""), body.get("id",""), body.get("params",{})
            if body.get("jsonrpc") != "2.0": return self._err(400, JSONRPCErrorCode.INVALID_REQUEST, "JSON-RPC 2.0 required", http=400)
            if m == "tasks/send": resp = self._send(p, rid)
            elif m == "tasks/get": resp = self._get(p, rid)
            elif m == "tasks/cancel": resp = self._cancel(p, rid)
            else: return self._err(400, JSONRPCErrorCode.METHOD_NOT_FOUND, f"Unknown: {m}", req=rid)
            self._json(200, resp.to_dict() if hasattr(resp, 'to_dict') else resp)
        except Exception as e: self._err(500, JSONRPCErrorCode.INTERNAL_ERROR, str(e), req=rid)
    def _send(self, p, rid):
        tid = p.get("id", str(uuid4())); msg_d = p.get("message",{})
        msg = Message(message_id=msg_d.get("messageId",str(uuid4())), role=msg_d.get("role","user"),
            parts=[Part(type=x.get("type","text"), text=x.get("text",""), file_uri=x.get("fileUri",""),
                file_mime_type=x.get("mimeType",""), data=x.get("data",{})) for x in msg_d.get("parts",[])])
        task = Task(id=tid, session_id=p.get("sessionId",""), metadata=p.get("metadata",{})); task.history.append(msg)
        self.task_store.create(task); self.task_executor.execute(task, msg)
        return JSONRPCResponse.success(rid, {"task": self._tdict(task)})
    def _get(self, p, rid):
        t = self.task_store.get(p.get("id",""))
        if not t: return JSONRPCResponse.error_response(rid, JSONRPCErrorCode.TASK_NOT_FOUND, "Not found")
        return JSONRPCResponse.success(rid, {"task": self._tdict(t)})
    def _cancel(self, p, rid):
        t = self.task_store.get(p.get("id",""))
        if not t: return JSONRPCResponse.error_response(rid, JSONRPCErrorCode.TASK_NOT_FOUND, "Not found")
        if t.status not in (TaskState.SUBMITTED, TaskState.WORKING):
            return JSONRPCResponse.error_response(rid, JSONRPCErrorCode.TASK_NOT_CANCELABLE, f"State: {t.status.value}")
        self.task_executor.cancel(t.id)
        return JSONRPCResponse.success(rid, {"task": self._tdict(t)})
    def _stream(self, tid):
        q = self.task_store.queue(tid)
        self.send_response(200); self.send_header("Content-Type","text/event-stream"); self.send_header("Cache-Control","no-cache"); self.end_headers()
        if not q: return
        try:
            while True:
                try:
                    ev = q.get(timeout=30); d = json.dumps({"taskId":ev.task_id,"status":ev.status.value,"final":ev.final,"timestamp":ev.timestamp})
                    self.wfile.write(f"data: {d}\n\n".encode()); self.wfile.flush()
                    if ev.final: break
                except queue.Empty: self.wfile.write(b": keepalive\n\n"); self.wfile.flush()
        except: pass
    @staticmethod
    def _tdict(t: Task) -> dict:
        return {"id":t.id,"sessionId":t.session_id,"contextId":t.context_id,"status":{"state":t.status.value},
            "history":[{"messageId":m.message_id,"role":m.role,"parts":[{"type":p.type,"text":p.text if p.type=="text" else "","fileUri":p.file_uri if p.type=="file" else "","mimeType":p.file_mime_type if p.type=="file" else "","data":p.data if p.type=="data" else {}} for p in m.parts],"metadata":m.metadata} for m in t.history],
            "artifacts":[{"artifactId":a.artifact_id,"name":a.name,"description":a.description,"parts":[{"type":p.type,"text":p.text if p.type=="text" else "","data":p.data if p.type=="data" else {}} for p in a.parts],"metadata":a.metadata} for a in t.artifacts],
            "metadata":t.metadata,"error":t.error or None,"createdAt":t.created_at,"updatedAt":t.updated_at}
    def _json(self, s, d):
        b = json.dumps(d, default=str).encode(); self.send_response(s); self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(b))); self.send_header("Access-Control-Allow-Origin","*"); self.end_headers(); self.wfile.write(b)
    def _err(self, s, c, m, data=None, req="", http=None):
        resp = JSONRPCResponse.error_response(req or str(uuid4()), c, m, data)
        b = json.dumps({"jsonrpc":"2.0","id":resp.id,"error":resp.error}, default=str).encode()
        self.send_response(http or s); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass

class SyntheraA2AServer:
    def __init__(self, port=9100, host="0.0.0.0", db_path=""):
        self.port=port; self.host=host; self.db_path=db_path or "/tmp/synthera_a2a.db"
        self.agent_card=build_synthera_agent_card(f"http://localhost:{port}")
        self.task_store=A2ATaskStore(); self.task_executor=A2ATaskExecutor(self.task_store, self.db_path)
        self._http=None; self._thread=None
    def start(self, blocking=False):
        A2AHandler.task_store=self.task_store; A2AHandler.task_executor=self.task_executor; A2AHandler.agent_card=self.agent_card
        self._http=HTTPServer((self.host, self.port), A2AHandler)
        if blocking: print(f"A2A Server on {self.host}:{self.port}"); self._http.serve_forever()
        else: self._thread=threading.Thread(target=self._http.serve_forever, daemon=True, name="a2a-server"); self._thread.start(); time.sleep(0.3)
    def stop(self):
        if self._http: self._http.shutdown(); self._http.server_close()
        if self._thread: self._thread.join(timeout=5)

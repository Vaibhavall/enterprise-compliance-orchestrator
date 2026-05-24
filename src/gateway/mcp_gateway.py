from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from src.gateway.throttling import gateway_limiter
from src.agents.audit_graph import audit_orchestrator_graph

app = FastAPI(
    title="Enterprise Agentic Audit & Compliance Orchestrator",
    description="Contract-First Gateway utilizing OpenAPI specs and LangGraph HITL state routing.",
    version="1.0.0"
)

# --- Extended Request/Response Schemas ---
class AuditRequest(BaseModel):
    session_id: str
    audit_target_id: str
    raw_payload: str

class HumanApprovalRequest(BaseModel):
    session_id: str
    approve: bool = Field(..., description="Set True to mark compliant, False to reject.")
    notes: str = Field(..., description="Audit override commentary provided by the human supervisor.")

class AuditStepDetail(BaseModel):
    node_name: str
    thought_process: str
    tool_invoked: Optional[str] = None
    observation: Optional[str] = None

class AuditResponse(BaseModel):
    session_id: str
    status: str
    execution_trace: List[AuditStepDetail] = []
    humanized_summary: str

# --- Core Gateway Endpoints ---

@app.post("/api/v1/audit", response_model=AuditResponse)
async def process_compliance_audit(payload: AuditRequest):
    # Apply Layer 1 Rate Limit Defenses
    if not gateway_limiter.is_allowed(payload.session_id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded at Ingress Gateway (Layer 1)."
        )

    # Establish an internal compilation dictionary configuration tracking this thread sequence
    thread_config = {"configurable": {"thread_id": payload.session_id}}
    
    # Map raw input schema values into the state container variables
    initial_state = {
        "session_id": payload.session_id,
        "audit_target_id": payload.audit_target_id,
        "raw_payload": payload.raw_payload
    }

    # Execute graph processing loops. It will step through nodes and freeze automatically at the breakpoint.
    async for event in audit_orchestrator_graph.astream(initial_state, config=thread_config, stream_mode="values"):
        current_running_state = event

    # Fetch snapshot metadata to confirm the state machine is successfully paused in memory
    graph_snapshot = await audit_orchestrator_graph.aget_state(thread_config)
    
    return {
        "session_id": payload.session_id,
        "status": current_running_state.get("current_status", "PROCESSING"),
        "execution_trace": current_running_state.get("execution_trace", []),
        "humanized_summary": f"Automation processing paused. Workflow successfully caught by an infrastructure breakpoint condition '{graph_snapshot.next}'. Awaiting supervisor manual review override actions."
    }

@app.post("/api/v1/audit/resume", response_model=AuditResponse)
async def resume_compliance_audit(approval: HumanApprovalRequest):
    thread_config = {"configurable": {"thread_id": approval.session_id}}
    
    # Verify if a frozen tracking instance matches the provided session ID configuration
    graph_snapshot = await audit_orchestrator_graph.aget_state(thread_config)
    if not graph_snapshot.next:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active suspended transaction thread matches this tracking criteria sequence."
        )

    # Inject human interaction flags directly into the frozen graph memory space using None updates
    await audit_orchestrator_graph.aupdate_state(
        thread_config,
        {"is_approved_by_human": approval.approve, "human_notes": approval.notes},
        as_node="ValidateCompliance" # Sets the entry scope to mimic updating variables from the previous step boundary
    )

    # Resume graph execution loop. Passing None signals the runtime instance to seamlessly resume processing from the checkpoint.
    async for event in audit_orchestrator_graph.astream(None, config=thread_config, stream_mode="values"):
        final_state = event

    return {
        "session_id": approval.session_id,
        "status": final_state.get("current_status"),
        "execution_trace": final_state.get("execution_trace", []),
        "humanized_summary": f"Workflow resumed successfully. A structural formatting pass evaluated the text to narrative guidelines. Review complete."
    }
from typing import Dict, Any, List
import logging
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from src.agents.state import AgentAuditState
from src.evaluation.judge_framework import eval_judge_gate # Import our new evaluation framework

logger = logging.getLogger("AuditGraph")

# ==========================================
# DEFINING THE GRAPH WORKFLOW NODES
# ==========================================

async def ingestion_node(state: AgentAuditState) -> Dict[str, Any]:
    logger.info(f"--- Running Ingestion Node for Session {state.session_id} ---")
    trace_step = {
        "node_name": "IngestionNode",
        "thought_process": "Parsed raw incoming payload. Extracted targeted profile metadata for verification.",
        "tool_invoked": None,
        "observation": "Ingestion criteria met successfully."
    }
    return {"execution_trace": state.execution_trace + [trace_step]}

async def validation_node(state: AgentAuditState) -> Dict[str, Any]:
    logger.info(f"--- Running Validation Node ---")
    trace_step = {
        "node_name": "ValidationNode",
        "thought_process": "Cross-referencing ledger documents. Identified a validation mismatch in regional credentials.",
        "tool_invoked": "mcp_verify_credentials",
        "observation": "Discrepancy flagged. State requires supervisor evaluation."
    }
    return {
        "current_status": "PENDING_HUMAN_INTERVENTION",
        "execution_trace": state.execution_trace + [trace_step]
    }

async def finalization_node(state: AgentAuditState) -> Dict[str, Any]:
    logger.info(f"--- Running Finalization Node ---")
    status_resolution = "COMPLIANT" if state.is_approved_by_human else "NON_COMPLIANT"
    trace_step = {
        "node_name": "FinalizationNode",
        "thought_process": f"Human review processed. Notes: '{state.human_notes}'. Resolving transaction state.",
        "tool_invoked": None,
        "observation": f"Audit complete. Automated state status updated."
    }
    return {
        "current_status": status_resolution,
        "execution_trace": state.execution_trace + [trace_step]
    }

async def evaluation_judge_node(state: AgentAuditState) -> Dict[str, Any]:
    """
    New Automated Node: Intercepts the completed trace logs and evaluates 
    quality adherence against the established threshold before final routing.
    """
    logger.info("--- Running Evaluation Judge Node ---")
    
    # Run our evaluation logic passing the current state trace history
    judge_result = await eval_judge_gate.evaluate_execution_trace(state.execution_trace)
    
    # Add the evaluation metrics directly onto the history stack for observability tracing
    trace_step = {
        "node_name": "EvaluationJudgeNode",
        "thought_process": f"Automated LLM Judge analyzed the execution history path. Result Pass: {judge_result.is_passing}.",
        "tool_invoked": "llm_as_a_judge_validator",
        "observation": f"Scores -> Groundedness: {judge_result.groundedness_score}, Adherence: {judge_result.task_adherence_score}. Notes: {judge_result.critique_notes}"
    }
    
    # If the evaluation fails, append an alert tag to the status string
    final_status = state.current_status
    if not judge_result.is_passing:
        final_status += "_WITH_QUALITY_ALERTS"
        
    return {
        "current_status": final_status,
        "execution_trace": state.execution_trace + [trace_step]
    }

# ==========================================
# BUILDING AND COMPILING THE REVISED GRAPH
# ==========================================

workflow = StateGraph(AgentAuditState)

workflow.add_node("IngestPayload", ingestion_node)
workflow.add_node("ValidateCompliance", validation_node)
workflow.add_node("FinalizeAudit", finalization_node)
workflow.add_node("EvaluateQualityGate", evaluation_judge_node) # Append the evaluation node

# Structural wiring sequences
workflow.add_edge(START, "IngestPayload")
workflow.add_edge("IngestPayload", "ValidateCompliance")

def route_after_validation(state: AgentAuditState) -> str:
    if state.current_status == "PENDING_HUMAN_INTERVENTION":
        return "FinalizeAudit"
    return END

workflow.add_conditional_edges("ValidateCompliance", route_after_validation)

# Route through the evaluation gate right after finalization processing completes
workflow.add_edge("FinalizeAudit", "EvaluateQualityGate")
workflow.add_edge("EvaluateQualityGate", END)

memory_checkpoint = MemorySaver()

audit_orchestrator_graph = workflow.compile(
    checkpointer=memory_checkpoint,
    interrupt_before=["FinalizeAudit"]
)
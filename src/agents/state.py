from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class AgentAuditState(BaseModel):
    """
    The unified schema representing the ongoing memory state 
    of our LangGraph compliance workflow.
    """
    session_id: str
    audit_target_id: str
    raw_payload: str
    
    # Trace history tracking Chain-of-Thought (CoT) steps programmatically
    execution_trace: List[Dict[str, Any]] = []
    
    # Internal routing controls
    current_status: str = "PROCESSING"
    is_approved_by_human: Optional[bool] = None
    human_notes: Optional[str] = None
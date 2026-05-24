import streamlit as st
import requests
import uuid

# Set browser window tab configuration layout parameters
st.set_page_config(page_title="Enterprise AI Audit Hub", layout="wide")

# Initialize persistent session tracking metrics so browser refreshes don't break graph memory
if "session_id" not in st.session_state:
    st.session_state.session_id = f"session_{uuid.uuid4().hex[:8]}"
if "audit_history" not in st.session_state:
    st.session_state.audit_history = None

st.title("🛡️ Enterprise Agentic Audit & Compliance Orchestrator")
st.caption("Architectural Showcase: Multi-Layer Throttling, LangGraph HITL, and Automated LLM-as-a-Judge Verification.")

# Establish dual-column screen distribution matrices
col_chat, col_ledger = st.columns([1.2, 1.0])

with col_chat:
    st.subheader("Conversational Audit Workspace")
    
    # Target profile selection tools
    target_id = st.text_input("Target Audit Profile Reference Key:", value="TRG_VAL_2026_IND")
    raw_text_payload = st.text_area(
        "Payload for Audit Evaluation Input Context:", 
        placeholder="Paste background data, transaction files, or verification logs here..."
    )
    
    if st.button("Initiate Autonomous Compliance Audit Flow", type="primary"):
        if not raw_text_payload.strip():
            st.warning("Please supply a baseline text payload to begin execution cycles.")
        else:
            with st.spinner("Executing Graph Nodes... Layer 1 passing, Layer 3 backoff verification monitoring active..."):
                try:
                    # Ingest the request payload directly to our FastAPI system instance endpoint
                    response = requests.post(
                        "http://127.0.0.1:8000/api/v1/audit",
                        json={
                            "session_id": st.session_state.session_id,
                            "audit_target_id": target_id,
                            "raw_payload": raw_text_payload
                        }
                    )
                    
                    if response.status_code == 200:
                        st.session_state.audit_history = response.json()
                        st.toast("LangGraph workflow paused at Human Intervention Breakpoint!", icon="⏸️")
                    else:
                        st.error(f"Gateway Interception Error: {response.json().get('detail')}")
                except Exception as e:
                    st.error(f"Unable to safely pull connection from underlying FastAPI engine: {str(e)}")

    # Render Human-in-the-Loop Override Decision Form if state is currently frozen at the breakpoint
    if st.session_state.audit_history and st.session_state.audit_history.get("status") == "PENDING_HUMAN_INTERVENTION":
        st.markdown("---")
        st.info("⚠️ **Infrastructure Breakpoint Halt Condition Enforced**: A system mismatch requires supervisor manual sign-off.")
        
        with st.form("human_intervention_override_form"):
            approve_choice = st.radio("Supervisor Overrule Verification Flag:", ["Approve / Mark Compliant", "Reject / Mark Non-Compliant"])
            override_notes = st.text_input("Compliance Ledger Commentary Notes (Required):", placeholder="Document reasoning for verification override logs...")
            submit_override = st.form_submit_button("Submit Override Decision and Resume Processing")
            
            if submit_override:
                if not override_notes.strip():
                    st.error("You must explicitly supply commentary notes to commit changes onto the audit path.")
                else:
                    is_approved = True if approve_choice == "Approve / Mark Compliant" else False
                    with st.spinner("Injecting state variables, resuming graph loop, and triggering Automated Quality Judge..."):
                        try:
                            # Submit human parameters directly to our resume transaction route
                            resume_resp = requests.post(
                                "http://127.0.0.1:8000/api/v1/audit/resume",
                                json={
                                    "session_id": st.session_state.session_id,
                                    "approve": is_approved,
                                    "notes": override_notes
                                }
                            )
                            if resume_resp.status_code == 200:
                                st.session_state.audit_history = resume_resp.json()
                                st.success("Graph execution completely resolved.")
                            else:
                                st.error(f"Resumption Error: {resume_resp.json().get('detail')}")
                        except Exception as e:
                            st.error(f"Resumption Connection Drop: {str(e)}")

    # Display final humanized executive text summary response layout
    if st.session_state.audit_history:
        st.markdown("### Executive Summary Report Output")
        st.write(st.session_state.audit_history.get("humanized_summary"))

with col_ledger:
    st.subheader("Architectural Trace Ledger")
    st.markdown("This live debugging pane demonstrates your system's underlying state metrics directly to an interviewer.")
    
    if st.session_state.audit_history:
        # Display current workflow operational status badge parameter
        status_val = st.session_state.audit_history.get("status", "INACTIVE")
        if "ALERT" in status_val:
            st.error(f"Current System State Status: {status_val}")
        elif "COMPLIANT" in status_val:
            st.success(f"Current System State Status: {status_val}")
        else:
            st.warning(f"Current System State Status: {status_val}")
            
        st.caption(f"Active Memory Thread Key ID: `{st.session_state.session_id}`")
        
        # Unpack and visualize each step trace independently
        st.markdown("#### Programmatic Graph Node Tracing Matrix")
        for idx, step in enumerate(st.session_state.audit_history.get("execution_trace", [])):
            with st.expander(f"Step {idx+1}: {step.get('node_name')}", expanded=True):
                st.markdown(f"**Chain-of-Thought (CoT) Reasoning:**\n*{step.get('thought_process')}*")
                if step.get("tool_invoked"):
                    st.code(f"MCP Tool Triggered: {step.get('tool_invoked')}()", language="python")
                    st.info(f"**Tool Observation Response Payload:**\n{step.get('observation')}")
    else:
        st.info("Awaiting execution trigger parameters to initialize real-time ledger tracing widgets.")
# Enterprise Agentic Audit & Compliance Orchestrator

An enterprise-grade, contract-first reference architecture demonstrating multi-agent compliance validation loops built on top of **LangGraph**, **FastAPI**, and the open **Model Context Protocol (MCP)** standard. 

This repository showcases production-hardened AI engineering solutions handling real-world deployment challenges: multi-layer API rate-limit throttling, Human-in-the-Loop (HITL) context preservation, and automated LLM-as-a-Judge quality evaluation gates.

## 🏗️ Core Architecture Blueprint

The application utilizes a decoupled, asynchronous state-machine design layout. Instead of loose, unpredictable linear prompt pipelines, user interactions trigger state transitions managed explicitly by a `StateGraph` compilation running over memory checkpoints.

```text
[User Ingress via Streamlit App]
              │
              ▼
    ┌───────────────────┐
    │  FastAPI Gateway  │ <─── Layer 1: Sliding Window Throttle (Max 5 req / 10s)
    └───────────────────┘
              │
              ▼ (Async State-Graph Initialized)
   ┌─────────────────────┐
   │    IngestionNode    │
   └─────────────────────┘
              │
              ▼
   ┌─────────────────────┐
   │   ValidationNode    │ <─── Layer 3: Exponential Backoff Client (Shields MCP 429 Errors)
   └─────────────────────┘
              │
              ▼
   [⏸️ INFRASTRUCTURE BREAKPOINT] ─── Awaiting Supervisor Manual Notes & Override Sign-off
              │
              ▼ (Thread Resumed via State Modification)
   ┌─────────────────────┐
   │  FinalizationNode   │
   └─────────────────────┘
              │
              ▼
   ┌─────────────────────┐
   │ EvaluateQualityGate │ <─── LLM-as-a-Judge: Evaluates Groundedness & Completion Thresholds
   └─────────────────────┘
              │
              ▼
    [Final Summary Report]
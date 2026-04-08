# Agent Runtime (LangGraph)

This package now contains the core agent runtime stack:

- ReAct runtime: app/agents/langgraph_react_agent.py
- Planning runtime: app/agents/planning_agent.py
- Multi-agent orchestration: app/agents/orchestrator.py

## What changed

- ReAct execution moved from a hand-written loop to a LangGraph StateGraph.
- Graph loop is explicit and inspectable:
  - llm -> tools -> llm (until no tool call)
  - finalize / max_iterations
- Streaming events are unchanged for frontend SSE consumers:
  - iteration_start, thought, action, observation, answer, error
- Planning and orchestration logic were migrated from app/services into app/agents.

## Backward compatibility

Legacy service imports are preserved via shim modules:

- app/services/react_agent.py
- app/services/planning_agent.py
- app/services/multi_agent_system.py

Routers and workers can import directly from app/agents going forward.

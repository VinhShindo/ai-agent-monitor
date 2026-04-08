"""Compatibility shim for the new LangGraph agent runtime.

Import paths across the project currently use `app.services.react_agent`.
This module re-exports the LangGraph implementation from `app.agents`.
"""

from app.agents.langgraph_react_agent import ReActAgent, react_agent
from app.agents.types import AgentStep, AgentTrace

__all__ = [
    "AgentStep",
    "AgentTrace",
    "ReActAgent",
    "react_agent",
]

"""Compatibility shim for migrated multi-agent orchestrator implementation."""

from app.agents.orchestrator import (
    AGENT_DESCRIPTIONS,
    AGENT_PROFILES,
    SYSTEM_PROFILE,
    AgentType,
    MultiAgentOrchestrator,
    lecturer_multi_agent_system,
    multi_agent_system,
)

__all__ = [
    "AgentType",
    "AGENT_PROFILES",
    "AGENT_DESCRIPTIONS",
    "SYSTEM_PROFILE",
    "MultiAgentOrchestrator",
    "multi_agent_system",
    "lecturer_multi_agent_system",
]

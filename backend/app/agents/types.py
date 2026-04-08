"""Shared datatypes for agent execution."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, TypedDict


@dataclass
class AgentStep:
    """One reasoning step produced by the agent."""

    step_number: int
    thought: str
    action: Optional[str] = None
    action_input: Optional[Dict[str, Any]] = None
    observation: Optional[str] = None
    observation_full: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class AgentTrace:
    """Full execution trace for a single request."""

    steps: List[AgentStep] = field(default_factory=list)
    final_answer: Optional[str] = None
    success: bool = False
    error: Optional[str] = None
    total_steps: int = 0
    created_tasks: List[int] = field(default_factory=list)

    def add_step(self, step: AgentStep) -> None:
        self.steps.append(step)
        self.total_steps = len(self.steps)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "steps": [
                {
                    "step": s.step_number,
                    "thought": s.thought,
                    "action": s.action,
                    "action_input": s.action_input,
                    "observation": s.observation,
                }
                for s in self.steps
            ],
            "final_answer": self.final_answer,
            "success": self.success,
            "total_steps": self.total_steps,
        }


class ReActGraphState(TypedDict, total=False):
    """LangGraph state for tool-calling ReAct execution."""

    query: str
    context: Dict[str, Any]
    model_preference: str
    messages: List[Dict[str, Any]]
    iteration: int
    max_iterations: int
    current_message: Dict[str, Any]
    tool_calls: List[Dict[str, Any]]
    trace: AgentTrace
    tool_call_history: Dict[str, int]
    final_answer: str
    error: str
    stream_events: List[Dict[str, Any]]

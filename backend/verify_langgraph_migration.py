#!/usr/bin/env python3
"""Lightweight static verification for LangGraph migration wiring.

This script avoids importing heavy runtime dependencies (TensorFlow/Transformers/Chroma)
by validating file presence and import/text patterns only.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Tuple

ROOT = Path(__file__).resolve().parent


def _read(rel_path: str) -> str:
    path = ROOT / rel_path
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {rel_path}")
    return path.read_text(encoding="utf-8")


def _check_required_files() -> List[str]:
    required_files = [
        "app/agents/langgraph_react_agent.py",
        "app/agents/orchestrator.py",
        "app/agents/planning_agent.py",
        "app/services/react_agent.py",
        "app/services/multi_agent_system.py",
        "app/services/planning_agent.py",
    ]

    errors: List[str] = []
    for rel_path in required_files:
        if not (ROOT / rel_path).exists():
            errors.append(f"Missing required file: {rel_path}")
    return errors


def _check_contains(rel_path: str, required_snippets: Iterable[str]) -> List[str]:
    text = _read(rel_path)
    errors: List[str] = []
    for snippet in required_snippets:
        if snippet not in text:
            errors.append(f"{rel_path}: expected snippet not found: {snippet}")
    return errors


def _check_import_wiring() -> List[str]:
    checks: List[Tuple[str, List[str]]] = [
        (
            "app/agents/langgraph_react_agent.py",
            [
                "from langgraph.graph import END, START, StateGraph",
                "class ReActAgent",
                "def _build_graph",
            ],
        ),
        (
            "app/services/react_agent.py",
            ["from app.agents.langgraph_react_agent import ReActAgent, react_agent"],
        ),
        (
            "app/services/planning_agent.py",
            ["from app.agents.planning_agent import Plan, PlanStep, PlanningAgent, planning_agent"],
        ),
        (
            "app/services/multi_agent_system.py",
            ["from app.agents.orchestrator import ("],
        ),
        (
            "app/routers/students.py",
            ["from app.agents.orchestrator import multi_agent_system"],
        ),
        (
            "app/routers/lecturers.py",
            ["from app.agents.orchestrator import ("],
        ),
        (
            "app/routers/ai_chat.py",
            ["from app.agents.orchestrator import multi_agent_system, lecturer_multi_agent_system"],
        ),
        (
            "app/routers/social_chat.py",
            ["from app.agents.orchestrator import multi_agent_system"],
        ),
        (
            "app/routers/agent_monitoring.py",
            ["from app.agents.orchestrator import AgentType"],
        ),
        (
            "app/services/task_runner.py",
            ["from app.agents.langgraph_react_agent import ReActAgent"],
        ),
        (
            "app/services/plan_executor_worker.py",
            ["from app.agents.langgraph_react_agent import ReActAgent"],
        ),
    ]

    errors: List[str] = []
    for rel_path, snippets in checks:
        errors.extend(_check_contains(rel_path, snippets))

    return errors


def _check_no_legacy_imports() -> List[str]:
    """Verify routers/workers no longer import legacy service runtime modules directly."""
    forbidden = [
        "from app.services.multi_agent_system import",
        "from app.services.react_agent import",
        "from app.services.planning_agent import",
    ]

    targets = [
        "app/routers",
        "app/services/task_runner.py",
        "app/services/plan_executor_worker.py",
    ]

    errors: List[str] = []
    for target in targets:
        path = ROOT / target
        files = [path] if path.is_file() else sorted(path.rglob("*.py"))

        for file_path in files:
            text = file_path.read_text(encoding="utf-8")
            rel_path = file_path.relative_to(ROOT).as_posix()
            for item in forbidden:
                if item in text:
                    errors.append(f"{rel_path}: found legacy import -> {item}")

    return errors


def main() -> int:
    errors: List[str] = []

    errors.extend(_check_required_files())
    errors.extend(_check_import_wiring())
    errors.extend(_check_no_legacy_imports())

    if errors:
        print("LangGraph migration verification: FAIL")
        for err in errors:
            print(f" - {err}")
        return 1

    print("LangGraph migration verification: PASS")
    print(" - Required files present")
    print(" - LangGraph runtime wiring detected")
    print(" - Shims and router/worker imports point to app.agents")
    print(" - No legacy service imports in migrated runtime entry points")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

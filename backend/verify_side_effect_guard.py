#!/usr/bin/env python3
"""Static verification for side-effect execution guard wiring.

This checker avoids importing runtime-heavy modules by validating source snippets only.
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


def _check_contains(rel_path: str, required_snippets: Iterable[str]) -> List[str]:
    text = _read(rel_path)
    errors: List[str] = []
    for snippet in required_snippets:
        if snippet not in text:
            errors.append(f"{rel_path}: expected snippet not found: {snippet}")
    return errors


def main() -> int:
    checks: List[Tuple[str, List[str]]] = [
        (
            "app/agents/langgraph_react_agent.py",
            [
                "SIDE_EFFECT_APPROVAL_STATES",
                "TRUSTED_SIDE_EFFECT_SOURCES",
                "def _validate_side_effect_execution",
                "side-effect tool",
                "requires approved execution context",
                "runtime_context=context",
            ],
        ),
        (
            "app/services/task_runner.py",
            [
                "context[\"agent_execution\"]",
                "\"source\": \"task_runner\"",
                "\"allow_side_effect_tools\": is_acting",
                "\"approval_state\": approval_state",
            ],
        ),
        (
            "app/services/plan_executor_worker.py",
            [
                "context[\"agent_execution\"]",
                "\"source\": \"plan_executor_worker\"",
                "self.react_agent._validate_side_effect_execution",
                "\"error_type\": \"guard_blocked\"",
            ],
        ),
    ]

    errors: List[str] = []
    for rel_path, snippets in checks:
        errors.extend(_check_contains(rel_path, snippets))

    if errors:
        print("Side-effect guard verification: FAIL")
        for err in errors:
            print(f" - {err}")
        return 1

    print("Side-effect guard verification: PASS")
    print(" - Runtime side-effect approval policy detected")
    print(" - Task worker injects trusted agent_execution context")
    print(" - Plan worker enforces guard for direct tool execution")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

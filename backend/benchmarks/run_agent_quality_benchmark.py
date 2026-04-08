#!/usr/bin/env python3
"""Deterministic benchmark for agent routing quality.

This benchmark intentionally avoids importing heavy runtime dependencies.
It reads RouterAgent keyword patterns directly from source code and
replays a curated benchmark dataset to compute routing metrics.
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import re
import statistics
import time
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple


@dataclass
class BenchmarkCase:
    case_id: str
    query: str
    expected_agent: str


def _parse_agent_key(node: ast.AST) -> str:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value.strip().lower()

    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "AgentType":
        return node.attr.strip().lower()

    raise ValueError(f"Unsupported agent key node: {ast.dump(node)}")


def _parse_keyword_values(node: ast.AST) -> List[str]:
    if not isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        raise ValueError(f"Expected list/tuple/set of keywords, got: {type(node).__name__}")

    values: List[str] = []
    for item in node.elts:
        if isinstance(item, ast.Constant) and isinstance(item.value, str):
            values.append(item.value.strip().lower())
        else:
            raise ValueError(f"Unsupported keyword node: {ast.dump(item)}")

    return values


def extract_keyword_patterns(orchestrator_path: Path) -> Dict[str, List[str]]:
    source = orchestrator_path.read_text(encoding="utf-8")
    tree = ast.parse(source)

    for node in tree.body:
        if not isinstance(node, ast.ClassDef) or node.name != "RouterAgent":
            continue

        for class_stmt in node.body:
            if not isinstance(class_stmt, ast.Assign):
                continue

            is_target = any(isinstance(target, ast.Name) and target.id == "KEYWORD_PATTERNS" for target in class_stmt.targets)
            if not is_target:
                continue

            if not isinstance(class_stmt.value, ast.Dict):
                raise ValueError("RouterAgent.KEYWORD_PATTERNS is not a dict")

            patterns: Dict[str, List[str]] = {}
            for key_node, value_node in zip(class_stmt.value.keys, class_stmt.value.values):
                if key_node is None:
                    continue
                agent_name = _parse_agent_key(key_node)
                patterns[agent_name] = _parse_keyword_values(value_node)

            if not patterns:
                raise ValueError("No keyword patterns found in RouterAgent.KEYWORD_PATTERNS")
            return patterns

    raise ValueError("RouterAgent.KEYWORD_PATTERNS not found")


def load_cases(cases_path: Path) -> List[BenchmarkCase]:
    payload = json.loads(cases_path.read_text(encoding="utf-8"))
    raw_cases = payload.get("cases")

    if not isinstance(raw_cases, list) or not raw_cases:
        raise ValueError("Benchmark cases file must contain a non-empty 'cases' list")

    cases: List[BenchmarkCase] = []
    for item in raw_cases:
        case_id = str(item["id"])
        query = str(item["query"])
        expected_agent = str(item["expected_agent"]).strip().lower()
        cases.append(BenchmarkCase(case_id=case_id, query=query, expected_agent=expected_agent))

    return cases


def normalize_for_keyword_match(text: str) -> str:
    lowered = text.lower().strip()
    lowered = lowered.replace("đ", "d")
    decomposed = unicodedata.normalize("NFD", lowered)
    no_accents = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", no_accents)


def classify_keyword(query: str, keyword_patterns: Dict[str, List[str]]) -> Tuple[str, int]:
    message = normalize_for_keyword_match(query)
    scores = {agent: 0 for agent in keyword_patterns}

    for agent, keywords in keyword_patterns.items():
        for keyword in keywords:
            if keyword in message:
                scores[agent] += 1

    max_score = max(scores.values()) if scores else 0
    if max_score < 1:
        return "unclassified", 0

    for agent, score in scores.items():
        if score == max_score:
            return agent, score

    return "unclassified", 0


def _percentile(values: List[float], ratio: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(len(ordered) * ratio) - 1))
    return ordered[index]


def run_benchmark(cases: List[BenchmarkCase], keyword_patterns: Dict[str, List[str]]) -> Dict[str, object]:
    normalized_patterns = {
        agent: [normalize_for_keyword_match(keyword) for keyword in keywords]
        for agent, keywords in keyword_patterns.items()
    }

    latencies_ms: List[float] = []
    correct = 0
    classified = 0
    per_agent_total: Dict[str, int] = {}
    per_agent_correct: Dict[str, int] = {}
    confusion: Dict[str, Dict[str, int]] = {}
    details: List[Dict[str, object]] = []

    for case in cases:
        start = time.perf_counter()
        predicted_agent, score = classify_keyword(case.query, normalized_patterns)
        elapsed_ms = (time.perf_counter() - start) * 1000.0

        latencies_ms.append(elapsed_ms)
        is_correct = predicted_agent == case.expected_agent
        if is_correct:
            correct += 1

        if predicted_agent != "unclassified":
            classified += 1

        per_agent_total[case.expected_agent] = per_agent_total.get(case.expected_agent, 0) + 1
        if is_correct:
            per_agent_correct[case.expected_agent] = per_agent_correct.get(case.expected_agent, 0) + 1

        row = confusion.setdefault(case.expected_agent, {})
        row[predicted_agent] = row.get(predicted_agent, 0) + 1

        details.append(
            {
                "id": case.case_id,
                "expected": case.expected_agent,
                "predicted": predicted_agent,
                "keyword_score": score,
                "latency_ms": round(elapsed_ms, 6),
                "correct": is_correct,
                "query": case.query,
            }
        )

    total = len(cases)
    accuracy = (correct / total) if total else 0.0
    coverage = (classified / total) if total else 0.0
    accuracy_on_classified = (correct / classified) if classified else 0.0

    per_agent_accuracy = {
        agent: {
            "total": per_agent_total.get(agent, 0),
            "correct": per_agent_correct.get(agent, 0),
            "accuracy": (
                per_agent_correct.get(agent, 0) / per_agent_total.get(agent, 1)
                if per_agent_total.get(agent, 0)
                else 0.0
            ),
        }
        for agent in sorted(per_agent_total)
    }

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_cases": total,
        "correct": correct,
        "classified": classified,
        "accuracy": accuracy,
        "coverage": coverage,
        "accuracy_on_classified": accuracy_on_classified,
        "latency_ms": {
            "mean": statistics.fmean(latencies_ms) if latencies_ms else 0.0,
            "p50": _percentile(latencies_ms, 0.50),
            "p95": _percentile(latencies_ms, 0.95),
            "max": max(latencies_ms) if latencies_ms else 0.0,
        },
        "per_agent": per_agent_accuracy,
        "confusion": confusion,
        "cases": details,
    }

    return summary


def evaluate_thresholds(summary: Dict[str, object], min_accuracy: float, min_coverage: float, max_p95_latency_ms: float) -> Dict[str, bool]:
    accuracy = float(summary["accuracy"])
    coverage = float(summary["coverage"])
    p95 = float(summary["latency_ms"]["p95"])  # type: ignore[index]

    return {
        "accuracy": accuracy >= min_accuracy,
        "coverage": coverage >= min_coverage,
        "p95_latency": p95 <= max_p95_latency_ms,
    }


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parents[1]

    parser = argparse.ArgumentParser(description="Run deterministic routing quality benchmark")
    parser.add_argument(
        "--cases",
        type=Path,
        default=root / "benchmarks" / "routing_benchmark_cases.json",
        help="Path to benchmark case file",
    )
    parser.add_argument(
        "--orchestrator",
        type=Path,
        default=root / "app" / "agents" / "orchestrator.py",
        help="Path to orchestrator source file",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=root / "benchmarks" / "latest_routing_benchmark.json",
        help="Path to write benchmark result JSON",
    )
    parser.add_argument("--min-accuracy", type=float, default=0.85)
    parser.add_argument("--min-coverage", type=float, default=0.95)
    parser.add_argument("--max-p95-latency-ms", type=float, default=5.0)
    parser.add_argument(
        "--enforce-thresholds",
        action="store_true",
        help="Exit non-zero if thresholds are not met",
    )

    return parser.parse_args()


def main() -> int:
    args = parse_args()

    cases = load_cases(args.cases)
    patterns = extract_keyword_patterns(args.orchestrator)
    summary = run_benchmark(cases, patterns)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    threshold_status = evaluate_thresholds(
        summary,
        min_accuracy=args.min_accuracy,
        min_coverage=args.min_coverage,
        max_p95_latency_ms=args.max_p95_latency_ms,
    )

    print("Routing Benchmark Summary")
    print(f"- total_cases: {summary['total_cases']}")
    print(f"- correct: {summary['correct']}")
    print(f"- accuracy: {float(summary['accuracy']) * 100:.2f}%")
    print(f"- coverage: {float(summary['coverage']) * 100:.2f}%")
    print(f"- p95_latency_ms: {float(summary['latency_ms']['p95']):.6f}")
    print(f"- output: {args.output}")

    print("Threshold Check")
    print(f"- accuracy >= {args.min_accuracy:.2f}: {threshold_status['accuracy']}")
    print(f"- coverage >= {args.min_coverage:.2f}: {threshold_status['coverage']}")
    print(f"- p95_latency <= {args.max_p95_latency_ms:.2f}ms: {threshold_status['p95_latency']}")

    if args.enforce_thresholds and not all(threshold_status.values()):
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

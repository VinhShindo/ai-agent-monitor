#!/usr/bin/env python3
"""Backend quality gate for architecture integrity and routing benchmark quality.

This script is CI-friendly and avoids importing heavy ML runtime dependencies.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

import verify_langgraph_migration
import verify_side_effect_guard
from benchmarks.run_agent_quality_benchmark import (
    evaluate_thresholds,
    extract_keyword_patterns,
    load_cases,
    run_benchmark,
)


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parent

    parser = argparse.ArgumentParser(description="Run backend quality gate")
    parser.add_argument("--min-routing-accuracy", type=float, default=0.85)
    parser.add_argument("--min-keyword-coverage", type=float, default=0.95)
    parser.add_argument("--max-p95-latency-ms", type=float, default=5.0)
    parser.add_argument("--min-per-agent-accuracy", type=float, default=0.80)
    parser.add_argument(
        "--baseline-file",
        type=Path,
        default=root / "benchmarks" / "baseline_routing_benchmark.json",
        help="Baseline benchmark file used for regression checks",
    )
    parser.add_argument("--max-accuracy-drop", type=float, default=0.03)
    parser.add_argument("--max-coverage-drop", type=float, default=0.03)
    parser.add_argument(
        "--skip-regression-check",
        action="store_true",
        help="Skip baseline regression checks",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=root / "benchmarks" / "latest_quality_gate_report.json",
        help="Path to write quality gate report",
    )
    parser.add_argument(
        "--benchmark-output",
        type=Path,
        default=root / "benchmarks" / "latest_routing_benchmark.json",
        help="Path to write routing benchmark result",
    )
    parser.add_argument(
        "--cases",
        type=Path,
        default=root / "benchmarks" / "routing_benchmark_cases.json",
        help="Path to routing benchmark cases",
    )
    parser.add_argument(
        "--orchestrator",
        type=Path,
        default=root / "app" / "agents" / "orchestrator.py",
        help="Path to orchestrator source for extracting keyword patterns",
    )

    return parser.parse_args()


def build_gate_result(name: str, passed: bool, actual: str, target: str) -> Dict[str, object]:
    return {
        "name": name,
        "passed": passed,
        "actual": actual,
        "target": target,
    }


def load_baseline(path: Path) -> Optional[Dict[str, object]]:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    args = parse_args()

    gate_results: List[Dict[str, object]] = []

    verify_exit_code = verify_langgraph_migration.main()
    gate_results.append(
        build_gate_result(
            name="langgraph_migration_verifier",
            passed=(verify_exit_code == 0),
            actual=f"exit_code={verify_exit_code}",
            target="exit_code=0",
        )
    )

    side_effect_guard_exit_code = verify_side_effect_guard.main()
    gate_results.append(
        build_gate_result(
            name="side_effect_guard_verifier",
            passed=(side_effect_guard_exit_code == 0),
            actual=f"exit_code={side_effect_guard_exit_code}",
            target="exit_code=0",
        )
    )

    cases = load_cases(args.cases)
    patterns = extract_keyword_patterns(args.orchestrator)
    benchmark_summary = run_benchmark(cases, patterns)

    args.benchmark_output.parent.mkdir(parents=True, exist_ok=True)
    args.benchmark_output.write_text(
        json.dumps(benchmark_summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    thresholds = evaluate_thresholds(
        benchmark_summary,
        min_accuracy=args.min_routing_accuracy,
        min_coverage=args.min_keyword_coverage,
        max_p95_latency_ms=args.max_p95_latency_ms,
    )

    accuracy = float(benchmark_summary["accuracy"])
    coverage = float(benchmark_summary["coverage"])
    p95_latency = float(benchmark_summary["latency_ms"]["p95"])  # type: ignore[index]

    gate_results.append(
        build_gate_result(
            name="routing_accuracy",
            passed=thresholds["accuracy"],
            actual=f"{accuracy:.6f}",
            target=f">={args.min_routing_accuracy:.6f}",
        )
    )
    gate_results.append(
        build_gate_result(
            name="keyword_coverage",
            passed=thresholds["coverage"],
            actual=f"{coverage:.6f}",
            target=f">={args.min_keyword_coverage:.6f}",
        )
    )
    gate_results.append(
        build_gate_result(
            name="routing_p95_latency_ms",
            passed=thresholds["p95_latency"],
            actual=f"{p95_latency:.6f}",
            target=f"<={args.max_p95_latency_ms:.6f}",
        )
    )

    per_agent_data = benchmark_summary.get("per_agent", {})
    if isinstance(per_agent_data, dict):
        for agent_name in sorted(per_agent_data):
            agent_info = per_agent_data.get(agent_name, {})
            if not isinstance(agent_info, dict):
                continue

            agent_accuracy = float(agent_info.get("accuracy", 0.0))
            gate_results.append(
                build_gate_result(
                    name=f"per_agent_accuracy:{agent_name}",
                    passed=(agent_accuracy >= args.min_per_agent_accuracy),
                    actual=f"{agent_accuracy:.6f}",
                    target=f">={args.min_per_agent_accuracy:.6f}",
                )
            )

    baseline_accuracy: Optional[float] = None
    baseline_coverage: Optional[float] = None
    accuracy_drop: Optional[float] = None
    coverage_drop: Optional[float] = None

    if args.skip_regression_check:
        gate_results.append(
            build_gate_result(
                name="baseline_regression_check",
                passed=True,
                actual="skipped",
                target="enabled",
            )
        )
    else:
        baseline = load_baseline(args.baseline_file)
        if baseline is None:
            gate_results.append(
                build_gate_result(
                    name="baseline_file_present",
                    passed=False,
                    actual="missing",
                    target=str(args.baseline_file),
                )
            )
        else:
            baseline_accuracy = float(baseline.get("accuracy", 0.0))
            baseline_coverage = float(baseline.get("coverage", 0.0))

            accuracy_drop = baseline_accuracy - accuracy
            coverage_drop = baseline_coverage - coverage

            gate_results.append(
                build_gate_result(
                    name="routing_accuracy_regression",
                    passed=(accuracy_drop <= args.max_accuracy_drop),
                    actual=f"drop={accuracy_drop:.6f}",
                    target=f"drop<={args.max_accuracy_drop:.6f}",
                )
            )
            gate_results.append(
                build_gate_result(
                    name="routing_coverage_regression",
                    passed=(coverage_drop <= args.max_coverage_drop),
                    actual=f"drop={coverage_drop:.6f}",
                    target=f"drop<={args.max_coverage_drop:.6f}",
                )
            )

    overall_passed = all(result["passed"] for result in gate_results)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "overall_passed": overall_passed,
        "thresholds": {
            "min_routing_accuracy": args.min_routing_accuracy,
            "min_keyword_coverage": args.min_keyword_coverage,
            "max_p95_latency_ms": args.max_p95_latency_ms,
            "min_per_agent_accuracy": args.min_per_agent_accuracy,
            "max_accuracy_drop": args.max_accuracy_drop,
            "max_coverage_drop": args.max_coverage_drop,
        },
        "gates": gate_results,
        "baseline_file": str(args.baseline_file),
        "benchmark_output": str(args.benchmark_output),
        "benchmark_summary": {
            "total_cases": benchmark_summary["total_cases"],
            "correct": benchmark_summary["correct"],
            "accuracy": benchmark_summary["accuracy"],
            "coverage": benchmark_summary["coverage"],
            "p95_latency_ms": benchmark_summary["latency_ms"]["p95"],
        },
        "baseline_summary": {
            "accuracy": baseline_accuracy,
            "coverage": baseline_coverage,
            "accuracy_drop": accuracy_drop,
            "coverage_drop": coverage_drop,
        },
    }

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Quality Gate Summary")
    for item in gate_results:
        print(
            f"- {item['name']}: passed={item['passed']} actual={item['actual']} target={item['target']}"
        )
    print(f"- overall_passed: {overall_passed}")
    print(f"- report: {args.report}")
    print(f"- benchmark_output: {args.benchmark_output}")

    return 0 if overall_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

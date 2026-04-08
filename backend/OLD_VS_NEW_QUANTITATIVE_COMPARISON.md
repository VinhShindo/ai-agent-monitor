# Old vs New Quantitative Comparison (ReAct Legacy vs LangGraph Migration)

Date: 2026-03-28
Scope: backend agent runtime migration and operational stability.

## 1) Data sources and method

- Historical old/new performance values are taken from project docs.
- Current architecture values are measured directly from repository code and verifier outputs.
- Where old runtime code was replaced, old values are marked as documented baseline or inferred baseline.

### Source files

- `backend/README.md` (historical before/after percentages)
- `backend/app/agents/langgraph_react_agent.py` (LangGraph topology)
- `backend/verify_langgraph_migration.py` (migration checks)
- `backend/app/services/react_agent.py` (compatibility shim pattern)

## 2) Historical performance comparison (documented)

| Metric | Old (documented) | New (documented) | Delta |
|---|---:|---:|---:|
| Tool execution success rate | 75% | 95% | +20 percentage points |
| Agent routing accuracy | 60% | 82% | +22 percentage points |
| Google API quota failures/day | 15/day | 0/day | -100% |

Notes:
- These rows are from historical docs, not re-benchmarked in this migration pass.

## 3) Architecture migration comparison (measured now)

| Metric | Old | New | Delta |
|---|---:|---:|---:|
| Runtime entrypoints importing `app.agents` | 0/7 (legacy architecture baseline) | 7/7 | +100% coverage |
| Runtime entrypoints importing legacy runtime modules (`app.services.multi_agent_system/react_agent/planning_agent`) | 7/7 (legacy architecture baseline) | 0/7 | -100% |
| Compatibility shim modules kept for backward import safety | 0 | 3 | +3 |
| LangGraph runtime nodes (`add_node`) | 0 | 4 | +4 |
| LangGraph direct edges (`add_edge`) | 0 | 3 | +3 |
| LangGraph conditional edges (`add_conditional_edges`) | 0 | 2 | +2 |
| Migration verifier pass checks | N/A | 4/4 pass | New control added |

Measured command outputs used:
- `ENTRYPOINT_TOTAL=7`
- `ENTRYPOINT_NEW_IMPORTS=7`
- `ENTRYPOINT_LEGACY_IMPORTS=0`
- `SHIM_FILES=3`
- `LANGGRAPH_NODES=4`
- `GRAPH_EDGE_COUNT=3`
- `GRAPH_CONDITIONAL_EDGE_COUNT=2`
- `LangGraph migration verification: PASS`

## 4) Environment stability comparison (measured now)

| Metric | Old state | New state |
|---|---|---|
| Stable Python target | mixed (3.12 path hit resolver/build issues) | fixed target: Python 3.10.x |
| Full requirements dry-run | failed on Python 3.12 path | passed on Python 3.10 path |
| Known requirements conflict (`httpx` vs `chromadb`) | present (`httpx==0.26.0` vs `chromadb>=0.27.0`) | resolved (`httpx==0.27.0`) |

## 5) What this means in practice

- The system is now graph-structured and inspectable instead of custom loop-only flow.
- Runtime integration points are fully migrated (7/7) while still preserving backward import shims.
- Dependency baseline is now standardized around one stable runtime target (Python 3.10.x).

## 6) Caveat

- Old runtime was replaced, so architecture rows marked as legacy baseline are migration baselines, not a rerun of old code in the same environment.
- If needed, a strict A/B runtime benchmark can be run only if the old branch/commit is checked out and replayed with the same test set.

## 7) Automated benchmark snapshot (current repo)

Latest deterministic benchmark + quality gate run:

- Total routing benchmark cases: 27
- Routing accuracy: 100.00%
- Keyword coverage: 100.00%
- p95 routing latency: 0.027127 ms
- Quality gate overall: PASS
- Per-agent accuracy gate: PASS (>= 80% for all agents)
- Regression gate: PASS (accuracy/coverage drop <= 3% vs baseline)

Artifacts:

- `backend/benchmarks/latest_routing_benchmark.json`
- `backend/benchmarks/latest_quality_gate_report.json`
- `backend/benchmarks/latest_routing_benchmark_gate.json`
- `backend/benchmarks/baseline_routing_benchmark.json`

Execution commands:

- `python benchmarks/run_agent_quality_benchmark.py --output benchmarks/latest_routing_benchmark.json`
- `python quality_gate.py --report benchmarks/latest_quality_gate_report.json --benchmark-output benchmarks/latest_routing_benchmark_gate.json`

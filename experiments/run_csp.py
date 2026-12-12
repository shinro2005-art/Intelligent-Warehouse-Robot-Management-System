"""Experiment 2: compare the scheduling methods on identical instances.

    python -m experiments.run_csp

The routes are computed once per instance by the path planner. All methods
then receive the same domains and constraints. Times cover the CSP search
only. MAC is optional in the brief and is included as a fourth method.
"""

from __future__ import annotations

import json
from statistics import median
from typing import Any

from warehouse.csp import METHODS, Status, solve
from warehouse.planner import make_plan
from warehouse.scenario import Scenario
from warehouse.scheduler import build_csp

from .common import RESULTS_DIR, environment, markdown_table, write_csv
from .instances import CSP_FILE

TIME_LIMIT = 5.0  # seconds per solve
REPEATS = 5
REPEAT_BELOW_MS = 200  # slower solves are timed once


def run(
    instances: list[dict[str, Any]],
    time_limit: float = TIME_LIMIT,
    repeats: int = REPEATS,
) -> list[dict]:
    solved: dict[str, list[dict]] = {}
    rows = []
    for item in instances:
        if item["id"] not in solved:  # the base setting is in every series
            solved[item["id"]] = _solve_all(item, time_limit, repeats)
        for outcome in solved[item["id"]]:
            rows.append(
                {
                    "series": item["series"],
                    "value": item["value"],
                    "instance": item["id"],
                    "expected": item["expected"],
                    **outcome,
                }
            )
    return rows


def _solve_all(item: dict[str, Any], time_limit: float, repeats: int) -> list[dict]:
    scenario = Scenario.from_dict(item["scenario"])
    domains = make_plan(scenario).schedule.domains
    outcomes = []
    for method in METHODS:
        results = [solve(build_csp(scenario, domains), method, time_limit)]
        if results[0].runtime_ms < REPEAT_BELOW_MS:
            results += [
                solve(build_csp(scenario, domains), method, time_limit)
                for _ in range(repeats - 1)
            ]
        first = results[0]
        if first.status not in (Status(item["expected"]), Status.TIMEOUT):
            raise AssertionError(f"{item['id']}: {method} says {first.status}")
        outcomes.append(
            {
                "method": method,
                "status": first.status.value,
                "calls": first.calls,
                "backtracks": first.backtracks,
                "checks": first.checks,
                "time_ms": round(median(r.runtime_ms for r in results), 4),
            }
        )
    return outcomes


def summarize(rows: list[dict]) -> str:
    parts = [
        "# Experiment 2 - CSP solving",
        f"Medians over the instances of each setting; time limit "
        f"{TIME_LIMIT:g} s. Values of runs that hit the limit are lower bounds "
        f"and are included as such. {environment()}.",
    ]
    header = (
        "Setting",
        "Method",
        "Status",
        "Calls",
        "Backtracks",
        "Checks",
        "Time (ms)",
    )
    titles = {
        "tasks": "Number of tasks (3 robots, medium constraints)",
        "robots": "Number of robots (10 tasks, medium constraints)",
        "level": "Constraint level (10 tasks, 3 robots)",
        "crowded": "One task more than robot-slot pairs (1 instance per size)",
    }
    for series, title in titles.items():
        mine = [r for r in rows if r["series"] == series]
        for expected in (Status.FEASIBLE, Status.INFEASIBLE):
            if not any(r["expected"] == expected.value for r in mine):
                continue
            body = []
            for value in dict.fromkeys(r["value"] for r in mine):
                for method in METHODS:
                    group = [
                        r
                        for r in mine
                        if r["value"] == value
                        and r["method"] == method
                        and r["expected"] == expected.value
                    ]
                    timeouts = sum(r["status"] == "TIMEOUT" for r in group)
                    status = f"{len(group) - timeouts} {expected.value.lower()}"
                    if timeouts:
                        status += f", {timeouts} timeout"
                    body.append(
                        (
                            value,
                            method,
                            status,
                            f"{median(r['calls'] for r in group):,.0f}",
                            f"{median(r['backtracks'] for r in group):,.0f}",
                            f"{median(r['checks'] for r in group):,.0f}",
                            f"{median(r['time_ms'] for r in group):,.2f}",
                        )
                    )
            parts += [
                f"## {title} - {expected.value.lower()} instances",
                markdown_table(header, body),
            ]
    return "\n\n".join(parts) + "\n"


if __name__ == "__main__":
    data = json.loads(CSP_FILE.read_text(encoding="utf-8"))
    results = run(data)
    write_csv(RESULTS_DIR / "csp_results.csv", results)
    summary = summarize(results)
    (RESULTS_DIR / "csp_summary.md").write_text(summary, encoding="utf-8")
    print(summary)

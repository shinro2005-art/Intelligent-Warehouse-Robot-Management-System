"""Experiment 1: compare the five classic search algorithms on identical instances.

    python -m experiments.run_search

Every algorithm gets the same maps, endpoints and costs. The reported time is
the median of several runs and covers the search only.
"""

from __future__ import annotations

import json
from statistics import mean, median
from typing import Any

from warehouse.grid import GridMap
from warehouse.search import find_route

from .common import RESULTS_DIR, environment, markdown_table, write_csv
from .instances import SEARCH_FILE

REPEATS = 7
#: The algorithms of the project brief. The Micromouse algorithms are
#: compared on mazes in Experiment 3 (run_maze.py).
ALGORITHMS = ("BFS", "DFS", "UCS", "Greedy", "A*")


def run(instances: list[dict[str, Any]], repeats: int = REPEATS) -> list[dict]:
    rows = []
    for item in instances:
        grid = GridMap(tuple(item["map"]))
        start, goal = tuple(item["start"]), tuple(item["goal"])
        runs = {
            name: [find_route(grid, start, goal, name) for _ in range(repeats)]
            for name in ALGORITHMS
        }
        best = runs["UCS"][0].cost
        for name, results in runs.items():
            first = results[0]
            rows.append(
                {
                    "instance": item["id"],
                    "size": item["size"],
                    "density": item["density"],
                    "costs": item["costs"],
                    "reachable": item["reachable"],
                    "algorithm": name,
                    "path_found": first.found,
                    "moves": first.moves,
                    "cost": first.cost,
                    "cost_ratio": first.cost / best if first.found else None,
                    "expanded": first.expanded,
                    "time_ms": round(median(r.runtime_ms for r in results), 4),
                }
            )
    return rows


def summarize(rows: list[dict]) -> str:
    parts = [
        "# Experiment 1 - search algorithms",
        f"Means over the maps of each setting. {environment()}.",
    ]
    settings = dict.fromkeys(
        (r["reachable"], r["size"], r["density"], r["costs"]) for r in rows
    )
    for setting in settings:
        reachable, size, density, costs = setting
        group = [
            r
            for r in rows
            if (r["reachable"], r["size"], r["density"], r["costs"]) == setting
        ]
        n_maps = len({r["instance"] for r in group})
        title = f"{size} x {size}, {density:.0%} obstacles, {costs} costs"
        if not reachable:
            title += ", goal unreachable"
        body = []
        for name in ALGORITHMS:
            mine = [r for r in group if r["algorithm"] == name]
            found = [r for r in mine if r["path_found"]]
            body.append(
                (
                    name,
                    f"{len(found)}/{len(mine)}",
                    f"{mean(r['moves'] for r in found):.1f}" if found else "-",
                    f"{mean(r['cost'] for r in found):.1f}" if found else "-",
                    f"{mean(r['cost_ratio'] for r in found):.2f}" if found else "-",
                    f"{mean(r['expanded'] for r in mine):.1f}",
                    f"{mean(r['time_ms'] for r in mine):.3f}",
                )
            )
        header = (
            "Algorithm",
            "Path found",
            "Moves",
            "Cost",
            "Cost / optimal",
            "Expanded",
            "Time (ms)",
        )
        parts += [f"## {title} ({n_maps} maps)", markdown_table(header, body)]
    return "\n\n".join(parts) + "\n"


if __name__ == "__main__":
    data = json.loads(SEARCH_FILE.read_text(encoding="utf-8"))
    results = run(data)
    write_csv(RESULTS_DIR / "search_results.csv", results)
    summary = summarize(results)
    (RESULTS_DIR / "search_summary.md").write_text(summary, encoding="utf-8")
    print(summary)

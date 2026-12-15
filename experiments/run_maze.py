"""Experiment 3: Micromouse mazes, attachments and the Red Comet effect.

    python -m experiments.run_maze

On the stored mazes (data/experiments/maze_instances.json), from the depot to
pickup A:

A. all seven algorithms, once with the brief's model (no attachment, four
   directions) and once with jet thrust and diagonal moves, where turning
   costs time and the heading becomes part of the state;
B. the fastest route of every attachment, with and without diagonal moves:
   which attachment wins in which environment, and what diagonals save;
C. shortest versus fastest route for every attachment: how often is the
   fastest route longer (the Red Comet effect)? This part uses a uniform
   floor (every weight 1), as in a real Micromouse maze, so that a longer
   route can only win through fewer turns or more diagonal moves. The basic
   attachment, which needs no time to turn, is the control.
"""

from __future__ import annotations

import json
from collections import Counter
from statistics import mean, median
from typing import Any

from warehouse.grid import GridMap
from warehouse.motion import ATTACHMENTS, BASIC, Movement
from warehouse.racing import race
from warehouse.scenario import Scenario
from warehouse.search import ALGORITHMS, find_route

from .common import RESULTS_DIR, environment, markdown_table, write_csv
from .instances import FLOORS, MAZE_FILE, OPENNESS

REPEATS = 3
SETTINGS = {
    "basic, 4 directions": Movement(BASIC, False),
    "jet, 8 directions": Movement(ATTACHMENTS["jet"], True),
}


def grid_of(item: dict[str, Any]):
    doc = {"maze": item["maze"], "weights": item["weights"], "slots": [1],
           "robots": [{"id": "R1"}], "tasks": []}  # fmt: skip
    return Scenario.from_dict(doc).grid


def run(instances: list[dict[str, Any]], repeats: int = REPEATS):
    algorithms, attachments, races = [], [], []
    for item in instances:
        grid = grid_of(item)
        start, goal = grid.depot, grid.pickups["A"]
        about = {k: item[k] for k in ("id", "size", "openness", "floor")}

        for setting, movement in SETTINGS.items():
            runs = {
                name: [find_route(grid, start, goal, name, movement) for _ in range(repeats)]
                for name in ALGORITHMS
            }
            best = runs["A*"][0].cost
            for name, results in runs.items():
                first = results[0]
                algorithms.append(
                    {
                        **about,
                        "setting": setting,
                        "algorithm": name,
                        "path_found": first.found,
                        "moves": first.moves,
                        "distance": round(first.distance, 4) if first.found else None,
                        "turns": first.turns,
                        "cost": round(first.cost, 4) if first.found else None,
                        "cost_ratio": round(first.cost / best, 4) if first.found else None,
                        "expanded": first.expanded,
                        "time_ms": round(median(r.runtime_ms for r in results), 4),
                    }
                )

        for kit in ATTACHMENTS.values():
            for diagonal in (False, True):
                result = find_route(grid, start, goal, "A*", Movement(kit, diagonal))
                attachments.append(
                    {
                        **about,
                        "attachment": kit.id,
                        "diagonal": diagonal,
                        "cost": round(result.cost, 4),
                        "distance": round(result.distance, 4),
                        "turns": result.turns,
                        "diagonals": result.diagonals,
                    }
                )

        uniform = GridMap(grid.rows, walls=grid.walls)
        for kit in ATTACHMENTS.values():
            outcome = race(uniform, start, goal, Movement(kit, True))
            s, f = outcome.shortest, outcome.fastest
            races.append(
                {
                    **about,
                    "attachment": kit.id,
                    "shortest_distance": round(s.distance, 4),
                    "shortest_turns": s.turns,
                    "shortest_cost": round(s.cost, 4),
                    "fastest_distance": round(f.distance, 4),
                    "fastest_turns": f.turns,
                    "fastest_diagonals": f.diagonals,
                    "fastest_cost": round(f.cost, 4),
                    "longer_but_faster": outcome.longer_but_faster,
                }
            )
    return algorithms, attachments, races


def summarize(algorithms, attachments, races) -> str:
    parts = [
        "# Experiment 3 - Micromouse mazes",
        f"{len({r['id'] for r in races})} mazes, depot to pickup A. {environment()}.",
    ]

    # A. algorithms
    for setting in SETTINGS:
        for size in sorted({r["size"] for r in algorithms}):
            group = [r for r in algorithms if r["setting"] == setting and r["size"] == size]
            body = []
            for name in ALGORITHMS:
                mine = [r for r in group if r["algorithm"] == name]
                body.append(
                    (
                        name,
                        f"{mean(r['moves'] for r in mine):.1f}",
                        f"{mean(r['cost'] for r in mine):.1f}",
                        f"{mean(r['cost_ratio'] for r in mine):.2f}",
                        f"{mean(r['expanded'] for r in mine):.0f}",
                        f"{mean(r['time_ms'] for r in mine):.2f}",
                    )
                )
            header = ("Algorithm", "Moves", "Cost (min)", "Cost / optimal",
                      "Expanded", "Time (ms)")  # fmt: skip
            n = len({r["id"] for r in group})
            parts += [
                f"## A. Algorithms: {size} x {size}, {setting} ({n} mazes)",
                markdown_table(header, body),
            ]

    # B. attachments
    floors = list(FLOORS)
    body = []
    for floor in floors:
        for openness in OPENNESS:
            group = [
                r for r in attachments
                if r["floor"] == floor and r["openness"] == openness and r["diagonal"]
            ]  # fmt: skip
            wins = Counter()
            for maze in {r["id"] for r in group}:
                mine = [r for r in group if r["id"] == maze]
                wins[min(mine, key=lambda r: r["cost"])["attachment"]] += 1
            times = [
                f"{mean(r['cost'] for r in group if r['attachment'] == k):.1f}"
                for k in ATTACHMENTS
            ]
            winner = ", ".join(f"{k} {n}" for k, n in wins.most_common())
            body.append((floor, f"{openness:.0%}", *times, winner))
    header = ("Floor", "Walls removed", *(f"{k} (min)" for k in ATTACHMENTS), "Fastest")
    parts += [
        "## B. Fastest route per attachment (diagonal moves on, mean minutes)",
        markdown_table(header, body),
    ]
    body = []
    for kit in ATTACHMENTS:
        pairs = {}
        for r in attachments:
            if r["attachment"] == kit:
                pairs.setdefault(r["id"], {})[r["diagonal"]] = r
        saving = [1 - p[True]["cost"] / p[False]["cost"] for p in pairs.values()]
        used = [p[True]["diagonals"] for p in pairs.values()]
        body.append((kit, f"{mean(saving):.1%}", f"{max(saving):.1%}", f"{mean(used):.1f}"))
    parts += [
        "## B. What diagonal moves save (fastest route, all mazes)",
        markdown_table(("Attachment", "Mean saving", "Largest saving",
                        "Diagonal moves used, mean"), body),  # fmt: skip
    ]

    # C. Red Comet
    body = []
    for kit in ATTACHMENTS.values():
        for openness in OPENNESS:
            group = [r for r in races if r["attachment"] == kit.id and r["openness"] == openness]
            hits = [r for r in group if r["longer_but_faster"]]
            extra = [r["fastest_distance"] / r["shortest_distance"] - 1 for r in hits]
            saved = [1 - r["fastest_cost"] / r["shortest_cost"] for r in hits]
            body.append(
                (
                    kit.id,
                    f"{openness:.0%}",
                    f"{len(hits)}/{len(group)}",
                    f"{mean(extra):.1%}" if hits else "-",
                    f"{mean(saved):.1%}" if hits else "-",
                    f"{mean(r['shortest_turns'] - r['fastest_turns'] for r in hits):.1f}"
                    if hits else "-",
                )
            )
    header = ("Attachment", "Walls removed", "Fastest route is longer",
              "Extra distance, mean", "Time saved, mean", "Fewer turns, mean")  # fmt: skip
    parts += [
        "## C. Red Comet effect (uniform floor, diagonal moves on)",
        markdown_table(header, body),
    ]
    return "\n\n".join(parts) + "\n"


if __name__ == "__main__":
    data = json.loads(MAZE_FILE.read_text(encoding="utf-8"))
    algorithms, attachments, races = run(data)
    write_csv(RESULTS_DIR / "maze_algorithms.csv", algorithms)
    write_csv(RESULTS_DIR / "maze_attachments.csv", attachments)
    write_csv(RESULTS_DIR / "maze_races.csv", races)
    summary = summarize(algorithms, attachments, races)
    (RESULTS_DIR / "maze_summary.md").write_text(summary, encoding="utf-8")
    print(summary)

"""Generate the test instances of both experiments from fixed seeds.

    python -m experiments.instances

writes data/experiments/search_instances.json and csp_instances.json. The
files are part of the project, so the experiments can be repeated on exactly
the same inputs without running this script.
"""

from __future__ import annotations

import json
import random
from collections import deque
from pathlib import Path
from typing import Any

from warehouse.csp import Status
from warehouse.grid import MOVES, NORMAL, OBSTACLE, SLOW, Cell
from warehouse.maze import random_maze
from warehouse.planner import make_plan
from warehouse.scenario import Scenario, compact_document

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "experiments"
SEARCH_FILE = DATA_DIR / "search_instances.json"
CSP_FILE = DATA_DIR / "csp_instances.json"
MAZE_FILE = DATA_DIR / "maze_instances.json"

# Experiment 3: Micromouse-style mazes
MAZE_SIZES = (16, 32)  # classic and half-size Micromouse
OPENNESS = (0.0, 0.15, 0.4)  # share of walls removed after carving
FLOORS = {"smooth": (1, 2), "mixed": (1, 9), "rough": (6, 9)}
MAZES_PER_SETTING = 3

# Experiment 1
SIZES = (10, 20, 50)
DENSITIES = (0.10, 0.30)
MAPS_PER_SETTING = 10
UNREACHABLE_DENSITY = 0.20
UNREACHABLE_MAPS = 5
SLOW_SHARE = 0.30

# Experiment 2: one factor varies, the others keep their base value.
BASE = {"tasks": 10, "robots": 3, "level": "medium"}
N_SLOTS = 5
SERIES: dict[str, tuple[Any, ...]] = {
    "tasks": (4, 6, 8, 10, 12),
    "robots": (2, 3, 4, 5),
    "level": ("low", "medium", "high"),
}
#: level -> (P[task restricted to some robots], P[task has a time window],
#: precedence rules per task, P[robot unavailable in a slot])
LEVELS = {
    "low": (0.2, 0.2, 0.2, 0.05),
    "medium": (0.4, 0.4, 0.4, 0.10),
    "high": (0.6, 0.6, 0.7, 0.15),
}
#: One robot, n - 1 slots and n interchangeable tasks: infeasible by counting.
#: The random infeasible instances mostly contradict a precedence chain, which
#: suits arc consistency; here pairwise propagation sees no conflict for long.
CROWDED = (6, 7, 8, 9)
LABELS = "ABCDEFGHIJKLMNOPQRTUVWXYZ"  # without S, the depot
PER_STATUS = 5  # feasible and infeasible instances per setting
MAX_SEEDS = 3000
REFERENCE_LIMIT = 10.0  # seconds, for classifying a candidate


def component(rows: list[str], start: Cell) -> set[Cell]:
    """All cells reachable from ``start`` (plain flood fill)."""
    seen = {start}
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        for dr, dc in MOVES.values():
            cell = r + dr, c + dc
            if (
                0 <= cell[0] < len(rows)
                and 0 <= cell[1] < len(rows[0])
                and rows[cell[0]][cell[1]] != OBSTACLE
                and cell not in seen
            ):
                seen.add(cell)
                queue.append(cell)
    return seen


def random_rows(rng: random.Random, size: int, density: float) -> list[str]:
    return [
        "".join(OBSTACLE if rng.random() < density else NORMAL for _ in range(size))
        for _ in range(size)
    ]


def with_slow_cells(rng: random.Random, rows: list[str], share: float) -> list[str]:
    return [
        "".join(
            SLOW if symbol == NORMAL and rng.random() < share else symbol
            for symbol in row
        )
        for row in rows
    ]


def put(rows: list[str], cell: Cell, symbol: str) -> None:
    r, c = cell
    rows[r] = rows[r][:c] + symbol + rows[r][c + 1 :]


# -- Experiment 1 --------------------------------------------------------------
def search_instances() -> list[dict[str, Any]]:
    settings = [(s, d, True, MAPS_PER_SETTING) for s in SIZES for d in DENSITIES]
    settings += [(s, UNREACHABLE_DENSITY, False, UNREACHABLE_MAPS) for s in SIZES]
    instances = []
    for size, density, reachable, n_maps in settings:
        for number in range(n_maps):
            kind = "open" if reachable else "closed"
            name = f"{size}x{size}-d{round(density * 100)}-{kind}-{number}"
            rng = random.Random(name)
            rows, start, goal = _search_map(rng, size, density, reachable)
            # The same obstacles and endpoints are used with both cost models.
            weighted = with_slow_cells(rng, rows, SLOW_SHARE)
            for costs, variant in (("uniform", rows), ("weighted", weighted)):
                variant = list(variant)
                put(variant, start, "S")
                put(variant, goal, "G")
                instances.append(
                    {
                        "id": f"{name}-{costs}",
                        "size": size,
                        "density": density,
                        "costs": costs,
                        "reachable": reachable,
                        "start": start,
                        "goal": goal,
                        "map": variant,
                    }
                )
    return instances


def _search_map(
    rng: random.Random, size: int, density: float, reachable: bool
) -> tuple[list[str], Cell, Cell]:
    """Random map with endpoints at least ``size`` moves apart."""
    while True:
        rows = random_rows(rng, size, density)
        start, goal = (
            (rng.randrange(size), rng.randrange(size)) for _ in range(2)
        )
        if abs(start[0] - goal[0]) + abs(start[1] - goal[1]) < size:
            continue
        if not reachable:  # wall the goal in
            for dr, dc in MOVES.values():
                r, c = goal[0] + dr, goal[1] + dc
                if 0 <= r < size and 0 <= c < size:
                    put(rows, (r, c), OBSTACLE)
        put(rows, start, NORMAL)
        put(rows, goal, NORMAL)
        area = component(rows, start)
        # A start in a tiny pocket would make the instance trivial.
        if (goal in area) == reachable and len(area) > size * size / 4:
            return rows, start, goal


# -- Experiment 2 --------------------------------------------------------------
def csp_instances() -> list[dict[str, Any]]:
    by_setting: dict[tuple, list[dict[str, Any]]] = {}
    instances = []
    for series, values in SERIES.items():
        for value in values:
            setting = {**BASE, series: value}
            key = tuple(setting.values())
            if key not in by_setting:  # the base setting is in every series
                by_setting[key] = _classified_scenarios(**setting)
            for item in by_setting[key]:
                instances.append({"series": series, "value": value, **item})
    for n_tasks in CROWDED:
        instances.append(
            {
                "series": "crowded",
                "value": n_tasks,
                "id": f"crowded-{n_tasks}",
                "expected": Status.INFEASIBLE.value,
                "scenario": crowded_scenario(n_tasks),
            }
        )
    return instances


def crowded_scenario(n_tasks: int) -> dict[str, Any]:
    labels = LABELS[:n_tasks]
    return {
        "name": f"crowded-{n_tasks}",
        "map": ["S" + labels],
        "slots": [2 * n_tasks] * (n_tasks - 1),
        "robots": [{"id": "R1"}],
        "tasks": [{"id": label, "pickup": label} for label in labels],
    }


def _classified_scenarios(
    tasks: int, robots: int, level: str
) -> list[dict[str, Any]]:
    """The first few feasible and infeasible scenarios over increasing seeds.

    Scenarios in which some task has no (robot, slot) pair at all are skipped:
    they are infeasible before any search starts and compare nothing.
    """
    wanted = {Status.FEASIBLE: [], Status.INFEASIBLE: []}
    for seed in range(MAX_SEEDS):
        name = f"t{tasks}-r{robots}-{level}-{seed}"
        doc = random_scenario(random.Random(name), name, tasks, robots, level)
        plan = make_plan(
            Scenario.from_dict(doc), method="BT+MRV+MAC", time_limit=REFERENCE_LIMIT
        )
        found = wanted.get(plan.status)
        if (
            found is None
            or len(found) == PER_STATUS
            or not all(plan.schedule.domains.values())
        ):
            continue
        found.append({"id": name, "expected": plan.status.value, "scenario": doc})
        if all(len(items) == PER_STATUS for items in wanted.values()):
            break
    print(f"tasks={tasks} robots={robots} level={level}: {seed + 1} seeds tried")
    return wanted[Status.FEASIBLE] + wanted[Status.INFEASIBLE]


def random_scenario(
    rng: random.Random, name: str, n_tasks: int, n_robots: int, level: str
) -> dict[str, Any]:
    p_robots, p_window, rules_per_task, p_unavailable = LEVELS[level]
    size = 12
    labels = list(LABELS[:n_tasks])
    while True:
        rows = with_slow_cells(rng, random_rows(rng, size, 0.15), 0.15)
        depot = (size // 2, 0)
        put(rows, depot, "S")
        cells = sorted(component(rows, depot) - {depot})
        if len(cells) >= size * size / 2:
            break
    for label, cell in zip(labels, rng.sample(cells, n_tasks)):
        put(rows, cell, label)

    slots = [rng.randrange(30, 61, 2) for _ in range(N_SLOTS)]
    robots = []
    for i in range(1, n_robots + 1):
        available = [
            s for s in range(1, N_SLOTS + 1) if rng.random() >= p_unavailable
        ]
        robots.append({"id": f"R{i}", "available_slots": available})

    tasks = []
    for i, label in enumerate(labels):
        task: dict[str, Any] = {"id": label, "pickup": label}
        if rng.random() < p_robots:
            chosen = rng.sample(range(1, n_robots + 1), max(1, n_robots // 2))
            task["eligible_robots"] = [f"R{k}" for k in sorted(chosen)]
        if rng.random() < p_window:
            if rng.random() < 0.5:
                task["latest_slot"] = rng.randint(2, N_SLOTS - 1)
            else:
                task["earliest_slot"] = rng.randint(2, N_SLOTS - 1)
        if i and rng.random() < rules_per_task:
            task["after"] = [rng.choice(labels[:i])]  # earlier label: no cycle
        tasks.append(task)
    return {
        "name": name,
        "map": rows,
        "slots": slots,
        "robots": robots,
        "tasks": tasks,
    }


# -- Experiment 3 --------------------------------------------------------------
def maze_instances() -> list[dict[str, Any]]:
    return [
        maze_instance(size, openness, floor, number)
        for size in MAZE_SIZES
        for openness in OPENNESS
        for floor in FLOORS
        for number in range(MAZES_PER_SETTING)
    ]


def maze_instance(size: int, openness: float, floor: str, number: int) -> dict[str, Any]:
    """A maze with the depot in a corner and one pickup at least ``size``
    moves away (Manhattan distance), so that no route is trivial."""
    name = f"maze{size}-open{round(openness * 100)}-{floor}-{number}"
    for attempt in range(100):
        doc = random_maze(
            size, seed=f"{name}-{attempt}", openness=openness, obstacles=0.03,
            weights=FLOORS[floor], pickups=1, robots=1, slots=1,
        )  # fmt: skip
        grid = Scenario.from_dict(doc).grid
        (r, c), (r0, c0) = grid.pickups["A"], grid.depot
        if abs(r - r0) + abs(c - c0) >= size:
            break
    compact = compact_document(doc)
    return {
        "id": name,
        "size": size,
        "openness": openness,
        "floor": floor,
        "maze": compact["maze"],
        "weights": compact["weights"],
    }


def write(path: Path, instances: list[dict[str, Any]]) -> None:
    """One instance per line keeps the file readable and small."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ",\n".join(json.dumps(i) for i in instances)
    path.write_text(f"[\n{lines}\n]\n", encoding="utf-8", newline="\n")
    print(f"{len(instances)} instances -> {path.name}")


if __name__ == "__main__":
    write(SEARCH_FILE, search_instances())
    write(CSP_FILE, csp_instances())
    write(MAZE_FILE, maze_instances())

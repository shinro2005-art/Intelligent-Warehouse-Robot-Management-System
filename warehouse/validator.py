"""Independent check of a finished plan.

Every rule is verified again from the scenario, the routes and the timetable.
Nothing is reused from the search or CSP code, so a bug there shows up here.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass

from .grid import Cell, GridMap
from .scenario import Scenario

Path = tuple[Cell, ...]


@dataclass(frozen=True)
class Check:
    name: str
    problems: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return not self.problems


def path_cost(grid: GridMap, path: Path) -> float:
    """Cost of entering every cell after the first one."""
    return sum(grid.cost(cell) for cell in path[1:])


def path_problem(grid: GridMap, path: Path, start: Cell, goal: Cell) -> str | None:
    if not path or path[0] != start or path[-1] != goal:
        return f"route does not lead from {start} to {goal}"
    for cell in path:
        if not grid.is_free(cell):
            return f"route enters blocked cell {cell}"
    for (r1, c1), (r2, c2) in zip(path, path[1:]):
        if abs(r1 - r2) + abs(c1 - c2) != 1:
            return f"route jumps from {(r1, c1)} to {(r2, c2)}"
    return None


def validate(
    scenario: Scenario,
    routes: Mapping[str, tuple[Path, Path]],
    assignment: Mapping[str, tuple[str, int]],
) -> list[Check]:
    grid = scenario.grid
    robots = {r.id: r for r in scenario.robots}
    expected = {t.id for t in scenario.tasks}

    missing = [f"{t} is not assigned" for t in sorted(expected - set(assignment))]
    unknown = [f"{t} is not a task" for t in sorted(set(assignment) - expected)]
    assigned = [t for t in scenario.tasks if t.id in assignment]

    double = [
        f"{robot} has {n} tasks in slot {slot}"
        for (robot, slot), n in Counter(assignment.values()).items()
        if n > 1
    ]

    robot_rules, windows, precedence, paths, durations = [], [], [], [], []
    for task in assigned:
        robot_id, slot = assignment[task.id]
        if robot_id not in task.eligible_robots:
            robot_rules.append(f"{task.id}: {robot_id} is not eligible")
        if robot_id not in robots or slot not in robots[robot_id].available_slots:
            robot_rules.append(
                f"{task.id}: {robot_id} is not available in slot {slot}"
            )
        if slot not in task.allowed_slots:
            windows.append(f"{task.id} may not run in slot {slot}")
        for before in task.after:
            if before in assignment and assignment[before][1] >= slot:
                precedence.append(f"{task.id} does not run after {before}")

        outward, back = routes[task.id]
        pickup = grid.pickups[task.pickup]
        found = [
            problem
            for problem in (
                path_problem(grid, outward, grid.depot, pickup),
                path_problem(grid, back, pickup, grid.depot),
            )
            if problem
        ]
        if found:
            paths.extend(f"{task.id}: {problem}" for problem in found)
            continue
        minutes = path_cost(grid, outward) + path_cost(grid, back)
        if slot not in scenario.slot_numbers or minutes > scenario.duration(slot):
            durations.append(f"{task.id} needs {minutes:g} min in slot {slot}")

    return [
        Check("All tasks assigned exactly once", tuple(missing + unknown)),
        Check("No robot assigned twice in a slot", tuple(double)),
        Check("Robots available and eligible", tuple(robot_rules)),
        Check("Time windows satisfied", tuple(windows)),
        Check("Precedence satisfied", tuple(precedence)),
        Check("Routes valid on the map", tuple(paths)),
        Check("Round trips fit within slot durations", tuple(durations)),
    ]

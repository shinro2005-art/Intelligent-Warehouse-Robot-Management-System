"""Independent check of a finished plan.

Every rule is verified again from the scenario, the routes and the timetable.
Nothing is reused from the search or CSP code, so a bug there shows up here.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass

import math

from .grid import Cell, GridMap
from .motion import BASIC, Attachment
from .scenario import Scenario

Path = tuple[Cell, ...]
#: Compass position of each move, in steps of 45 degrees (own copy).
COMPASS = {(-1, 0): 0, (-1, 1): 1, (0, 1): 2, (1, 1): 3,
           (1, 0): 4, (1, -1): 5, (0, -1): 6, (-1, -1): 7}  # fmt: skip


@dataclass(frozen=True)
class Check:
    name: str
    problems: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return not self.problems


def path_cost(grid: GridMap, path: Path, kit: Attachment = BASIC) -> float:
    """Minutes for the whole route: setup, turns and every cell entered."""
    minutes = kit.setup if len(path) > 1 else 0.0
    heading = None
    for (r1, c1), (r2, c2) in zip(path, path[1:]):
        move = (r2 - r1, c2 - c1)
        if heading is not None:
            angle = abs(COMPASS[move] - COMPASS[heading])
            minutes += kit.turn * min(angle, 8 - angle)
        length = math.sqrt(2) if move[0] and move[1] else 1.0
        minutes += length * grid.cost((r2, c2)) ** kit.floor / kit.speed
        heading = move
    return minutes


def path_problem(
    grid: GridMap, path: Path, start: Cell, goal: Cell, diagonal: bool = False
) -> str | None:
    if not path or path[0] != start or path[-1] != goal:
        return f"route does not lead from {start} to {goal}"
    for cell in path:
        if not grid.is_free(cell):
            return f"route enters blocked cell {cell}"
    for a, b in zip(path, path[1:]):
        (r1, c1), (r2, c2) = a, b
        dr, dc = abs(r1 - r2), abs(c1 - c2)
        if dr + dc == 1:
            if grid.has_wall(a, b):
                return f"route crosses the wall between {a} and {b}"
        elif dr == dc == 1 and diagonal:
            sides = ((r2, c1), (r1, c2))
            if not all(grid.is_free(x) for x in sides):
                return f"route cuts the corner of an obstacle from {a} to {b}"
            if any(grid.has_wall(a, x) or grid.has_wall(x, b) for x in sides):
                return f"route cuts the corner of a wall from {a} to {b}"
        else:
            return f"route jumps from {a} to {b}"
    return None


def validate(
    scenario: Scenario,
    routes: Mapping[str, tuple[Path, Path]],
    assignment: Mapping[str, tuple[str, int]],
    attachments: Mapping[str, Attachment] | None = None,
) -> list[Check]:
    """``attachments`` gives the attachment of each task (default: basic)."""
    grid = scenario.grid
    attachments = attachments or {}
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
                path_problem(grid, outward, grid.depot, pickup, scenario.diagonal),
                path_problem(grid, back, pickup, grid.depot, scenario.diagonal),
            )
            if problem
        ]
        if found:
            paths.extend(f"{task.id}: {problem}" for problem in found)
            continue
        kit = attachments.get(task.id, BASIC)
        minutes = path_cost(grid, outward, kit) + path_cost(grid, back, kit)
        if slot not in scenario.slot_numbers or minutes > scenario.duration(
            slot
        ) + 1e-9:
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

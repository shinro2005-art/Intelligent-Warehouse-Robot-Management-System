"""Planning input: map, slots, robots and tasks, stored as JSON.

``Scenario.from_dict`` checks everything the planner relies on, so the other
modules can assume a well-formed scenario. Contradictory requirements (for
example a task that fits no slot) are not input errors: the scheduler has to
report those as infeasible.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .grid import GridMap, MapError, draw_maze, parse_maze, wall
from .motion import ATTACHMENTS, AUTO

SCENARIO_DIR = Path(__file__).resolve().parent.parent / "data" / "scenarios"
DEFAULT_SCENARIO = SCENARIO_DIR / "example.json"


class ScenarioError(ValueError):
    """The scenario is malformed."""


@dataclass(frozen=True)
class Robot:
    id: str
    available_slots: frozenset[int]


@dataclass(frozen=True)
class Task:
    id: str
    pickup: str
    eligible_robots: frozenset[str]
    allowed_slots: frozenset[int]  # intersection of all time-window settings
    after: tuple[str, ...]  # tasks that must run in an earlier slot


@dataclass(frozen=True)
class Scenario:
    name: str
    grid: GridMap
    slots: tuple[float, ...]  # duration in minutes; slot k is slots[k - 1]
    robots: tuple[Robot, ...]
    tasks: tuple[Task, ...]
    diagonal: bool = False  # robots may move diagonally
    attachment: str = "basic"  # attachment id, or "auto" = fastest per trip

    @property
    def slot_numbers(self) -> range:
        return range(1, len(self.slots) + 1)

    def duration(self, slot: int) -> float:
        return self.slots[slot - 1]

    def task(self, task_id: str) -> Task:
        return next(t for t in self.tasks if t.id == task_id)

    @classmethod
    def load(cls, path: str | Path) -> Scenario:
        return cls.from_dict(load_document(path))

    @classmethod
    def from_dict(cls, doc: Any) -> Scenario:
        _check_keys(
            doc,
            "The scenario",
            required={"slots", "robots", "tasks"},
            optional={
                "name", "description", "costs", "map", "maze", "walls",
                "weights", "movement",
            },
        )  # fmt: skip
        costs = doc.get("costs", {})
        _check_keys(costs, "'costs'", optional={"normal", "slow"})
        rows, walls = _map_and_walls(doc)
        weights = _weights(doc.get("weights"))
        try:
            grid = GridMap(
                tuple(rows),
                normal_cost=_number(costs.get("normal", 1), "Normal cost"),
                slow_cost=_number(costs.get("slow", 5), "Slow cost"),
                weights=weights,
                walls=frozenset(walls),
            )
        except MapError as error:
            raise ScenarioError(f"Map: {error}") from error
        movement = doc.get("movement", {})
        _check_keys(movement, "'movement'", optional={"diagonal", "attachment"})
        diagonal = movement.get("diagonal", False)
        if not isinstance(diagonal, bool):
            raise ScenarioError("'movement.diagonal' must be true or false.")
        kit = movement.get("attachment", "basic")
        if kit != AUTO and kit not in ATTACHMENTS:
            raise ScenarioError(
                f"Unknown attachment {kit!r}; choose from "
                f"{', '.join([AUTO, *ATTACHMENTS])}."
            )
        if grid.depot is None:
            raise ScenarioError("Map: there is no depot ('S').")

        slots = tuple(
            _number(d, f"Duration of slot {i}")
            for i, d in enumerate(_list(doc["slots"], "'slots'"), 1)
        )
        if not slots:
            raise ScenarioError("At least one slot is needed.")
        robots = cls._parse_robots(doc["robots"], len(slots))
        tasks = cls._parse_tasks(doc["tasks"], grid, robots, len(slots))
        name = doc.get("name", "Unnamed scenario")
        return cls(str(name), grid, slots, robots, tasks, diagonal, kit)

    @staticmethod
    def _parse_robots(items: Any, n_slots: int) -> tuple[Robot, ...]:
        robots = []
        for item in _list(items, "'robots'"):
            _check_keys(
                item, "A robot", required={"id"}, optional={"available_slots"}
            )
            robot_id = _identifier(item["id"], "Robot id")
            where = f"Robot {robot_id}"
            available = _slot_set(item.get("available_slots"), n_slots, where)
            robots.append(Robot(robot_id, available))
        _check_unique((r.id for r in robots), "Robot")
        if not robots:
            raise ScenarioError("At least one robot is needed.")
        return tuple(robots)

    @staticmethod
    def _parse_tasks(
        items: Any, grid: GridMap, robots: tuple[Robot, ...], n_slots: int
    ) -> tuple[Task, ...]:
        robot_ids = {r.id for r in robots}
        tasks = []
        for item in _list(items, "'tasks'"):
            _check_keys(
                item,
                "A task",
                required={"id", "pickup"},
                optional={
                    "eligible_robots",
                    "allowed_slots",
                    "earliest_slot",
                    "latest_slot",
                    "after",
                },
            )
            task_id = _identifier(item["id"], "Task id")
            where = f"Task {task_id}"
            pickup = _identifier(item["pickup"], f"{where}: pickup")
            if pickup not in grid.pickups:
                raise ScenarioError(
                    f"{where}: pickup {pickup!r} is not on the map."
                )

            eligible = robot_ids
            if item.get("eligible_robots") is not None:
                eligible = set(
                    _names(item["eligible_robots"], f"{where}: eligible_robots")
                )
            unknown = eligible - robot_ids
            if unknown:
                raise ScenarioError(f"{where}: unknown robot {min(unknown)!r}.")

            slots = _slot_set(item.get("allowed_slots"), n_slots, where)
            earliest = item.get("earliest_slot")
            latest = item.get("latest_slot")
            if earliest is not None:
                first = _slot(earliest, n_slots, where)
                slots = frozenset(s for s in slots if s >= first)
            if latest is not None:
                last = _slot(latest, n_slots, where)
                slots = frozenset(s for s in slots if s <= last)

            after = _names(item.get("after") or [], f"{where}: after")
            tasks.append(
                Task(task_id, pickup, frozenset(eligible), slots, after)
            )

        _check_unique((t.id for t in tasks), "Task")
        task_ids = {t.id for t in tasks}
        for task in tasks:
            for other in task.after:
                if other == task.id:
                    raise ScenarioError(f"Task {task.id} cannot follow itself.")
                if other not in task_ids:
                    raise ScenarioError(
                        f"Task {task.id}: unknown predecessor {other!r}."
                    )
        return tuple(tasks)


def _map_and_walls(doc: dict[str, Any]) -> tuple[list[str], set]:
    """Cells and walls, from ``map`` (+ ``walls``) or from an ASCII ``maze``."""
    if ("map" in doc) == ("maze" in doc):
        raise ScenarioError("The scenario needs either 'map' or 'maze'.")
    if "maze" in doc:
        if "walls" in doc:
            raise ScenarioError("A 'maze' already contains its walls.")
        lines = doc["maze"]
        if not isinstance(lines, list) or not all(isinstance(x, str) for x in lines):
            raise ScenarioError("'maze' must be a list of strings.")
        try:
            return parse_maze(lines)
        except MapError as error:
            raise ScenarioError(f"Maze: {error}") from error
    rows = doc["map"]
    if not isinstance(rows, list) or not all(isinstance(row, str) for row in rows):
        raise ScenarioError("'map' must be a list of strings.")
    walls = set()
    for item in _list(doc.get("walls", []), "'walls'"):
        if (
            not isinstance(item, list)
            or len(item) != 4
            or not all(isinstance(v, int) and not isinstance(v, bool) for v in item)
        ):
            raise ScenarioError(
                f"Wall {item!r} must be [row, column, row, column] of two cells."
            )
        walls.add(wall(tuple(item[:2]), tuple(item[2:])))
    return rows, walls


def _weights(value: Any) -> tuple[tuple[Any, ...], ...] | None:
    if value is None:
        return None
    rows = _list(value, "'weights'")
    if not all(isinstance(row, list) for row in rows):
        raise ScenarioError("'weights' must be a list of rows (lists of numbers).")
    return tuple(tuple(row) for row in rows)


def compact_document(doc: dict[str, Any]) -> dict[str, Any]:
    """Store a map with walls as an ASCII maze, which is easier to read."""
    walls = doc.get("walls")
    if not walls or "map" not in doc:
        return doc
    maze = draw_maze(doc["map"], [(w[:2], w[2:]) for w in walls])
    return {
        ("maze" if key == "map" else key): (maze if key == "map" else value)
        for key, value in doc.items()
        if key != "walls"
    }


def expand_document(doc: dict[str, Any]) -> dict[str, Any]:
    """Inverse of ``compact_document``: ``map`` plus a ``walls`` list."""
    if "maze" not in doc:
        return doc
    rows, walls = _map_and_walls(doc)
    doc = {k: v for k, v in doc.items() if k != "maze"}
    doc["map"] = rows
    doc["walls"] = sorted([*a, *b] for a, b in (sorted(w) for w in walls))
    return doc


def to_json(value: Any, indent: str = "") -> str:
    """Readable JSON: short objects and rows of a matrix stay on one line."""
    flat = json.dumps(value, ensure_ascii=False)
    inner = indent + "  "
    if isinstance(value, dict) and value:
        if indent and len(flat) <= 72:
            return flat
        items = [f"{inner}{json.dumps(k)}: {to_json(v, inner)}" for k, v in value.items()]
        return "{\n" + ",\n".join(items) + f"\n{indent}}}"
    if isinstance(value, list) and value:
        if all(_scalar(v) for v in value):
            if len(flat) <= 72 or not all(isinstance(v, str) for v in value):
                return flat
            items = [json.dumps(v, ensure_ascii=False) for v in value]
        elif all(isinstance(v, list) and all(map(_scalar, v)) for v in value):
            items = [json.dumps(v, ensure_ascii=False) for v in value]
        else:
            items = [to_json(v, inner) for v in value]
        return "[\n" + ",\n".join(inner + item for item in items) + f"\n{indent}]"
    return flat


def _scalar(value: Any) -> bool:
    return not isinstance(value, (dict, list))


def load_document(path: str | Path) -> dict[str, Any]:
    try:
        with open(path, encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError as error:
        raise ScenarioError(f"{path} is not valid JSON: {error}") from error


def save_document(doc: dict[str, Any], path: str | Path) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        file.write(to_json(compact_document(doc)) + "\n")


# -- field checks ------------------------------------------------------------
def _check_keys(
    item: Any, what: str, required: set[str] = frozenset(),
    optional: set[str] = frozenset(),
) -> None:
    if not isinstance(item, dict):
        raise ScenarioError(f"{what} must be a JSON object.")
    missing = required - item.keys()
    if missing:
        raise ScenarioError(f"{what} has no '{min(missing)}'.")
    unknown = item.keys() - required - optional
    if unknown:
        raise ScenarioError(f"{what} has an unknown field '{min(unknown)}'.")


def _list(value: Any, what: str) -> list[Any]:
    if not isinstance(value, list):
        raise ScenarioError(f"{what} must be a list.")
    return value


def _names(value: Any, what: str) -> tuple[str, ...]:
    return tuple(_identifier(v, what) for v in _list(value, what))


def _number(value: Any, what: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not 0 < value < float("inf")
    ):
        raise ScenarioError(f"{what} must be a positive number, not {value!r}.")
    return value


def _identifier(value: Any, what: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ScenarioError(f"{what} must be a non-empty text.")
    return value


def _slot(value: Any, n_slots: int, where: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ScenarioError(f"{where}: slot {value!r} is not a whole number.")
    if not 1 <= value <= n_slots:
        raise ScenarioError(f"{where}: there is no slot {value}.")
    return value


def _slot_set(value: Any, n_slots: int, where: str) -> frozenset[int]:
    if value is None:
        return frozenset(range(1, n_slots + 1))
    return frozenset(
        _slot(s, n_slots, where) for s in _list(value, f"{where}: slots")
    )


def _check_unique(ids: Iterable[str], what: str) -> None:
    seen = set()
    for item in ids:
        if item in seen:
            raise ScenarioError(f"{what} id {item!r} is used twice.")
        seen.add(item)

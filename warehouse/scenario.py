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

from .grid import GridMap, MapError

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
            required={"map", "slots", "robots", "tasks"},
            optional={"name", "description", "costs"},
        )
        costs = doc.get("costs", {})
        _check_keys(costs, "'costs'", optional={"normal", "slow"})
        rows = doc["map"]
        if not isinstance(rows, list) or not all(
            isinstance(row, str) for row in rows
        ):
            raise ScenarioError("'map' must be a list of strings.")
        try:
            grid = GridMap(
                tuple(rows),
                normal_cost=_number(costs.get("normal", 1), "Normal cost"),
                slow_cost=_number(costs.get("slow", 5), "Slow cost"),
            )
        except MapError as error:
            raise ScenarioError(f"Map: {error}") from error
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
        return cls(str(name), grid, slots, robots, tasks)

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


def load_document(path: str | Path) -> dict[str, Any]:
    try:
        with open(path, encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError as error:
        raise ScenarioError(f"{path} is not valid JSON: {error}") from error


def save_document(doc: dict[str, Any], path: str | Path) -> None:
    with open(path, "w", encoding="utf-8") as file:
        json.dump(doc, file, indent=2, ensure_ascii=False)
        file.write("\n")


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

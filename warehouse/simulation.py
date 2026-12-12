"""Simulation of a timetable: where is every robot at a given minute?

Slots run one after the other. A robot leaves the depot when its slot starts,
moves without pauses (pickup and unloading take no time) and waits at the
depot after its return. Entering a cell of cost c takes c minutes. Robots do
not block each other: collision avoidance is outside the project's scope.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass

from .grid import Cell
from .planner import Plan


@dataclass(frozen=True)
class RobotState:
    robot: str
    position: tuple[float, float]  # (row, column), fractional while moving
    task: str | None  # None = idle at the depot
    phase: str  # "outward", "return" or "idle"


@dataclass(frozen=True)
class Trip:
    robot: str
    task: str
    slot: int
    start: float
    pickup_time: float
    end: float
    arrivals: tuple[float, ...]  # arrivals[i] = minute of reaching cells[i]
    cells: tuple[Cell, ...]

    def position(self, minute: float) -> tuple[float, float]:
        i = bisect_right(self.arrivals, minute) - 1
        if i >= len(self.cells) - 1:
            return self.cells[-1]
        (r1, c1), (r2, c2) = self.cells[i], self.cells[i + 1]
        share = (minute - self.arrivals[i]) / (
            self.arrivals[i + 1] - self.arrivals[i]
        )
        return r1 + (r2 - r1) * share, c1 + (c2 - c1) * share


class Simulation:
    def __init__(self, plan: Plan) -> None:
        assignment = plan.schedule.assignment
        if assignment is None:
            raise ValueError("Only a feasible plan can be simulated.")
        self.plan = plan
        scenario = plan.scenario
        self.slot_starts = [0.0]
        for duration in scenario.slots:
            self.slot_starts.append(self.slot_starts[-1] + duration)
        self.total = self.slot_starts[-1]

        self.trips: list[Trip] = []
        for task_id, (robot, slot) in assignment.items():
            trip = plan.trips[task_id]
            start = self.slot_starts[slot - 1]
            cells = trip.outward.path + trip.back.path[1:]
            arrivals = [start]
            for cell in cells[1:]:
                arrivals.append(arrivals[-1] + scenario.grid.cost(cell))
            self.trips.append(
                Trip(
                    robot=robot,
                    task=task_id,
                    slot=slot,
                    start=start,
                    pickup_time=arrivals[len(trip.outward.path) - 1],
                    end=arrivals[-1],
                    arrivals=tuple(arrivals),
                    cells=cells,
                )
            )
        self.trips.sort(key=lambda t: (t.start, t.robot))

    def slot_at(self, minute: float) -> int:
        """Slot number; a boundary belongs to the slot that starts there."""
        n_slots = len(self.slot_starts) - 1
        return min(max(bisect_right(self.slot_starts, minute), 1), n_slots)

    def state_at(self, minute: float) -> list[RobotState]:
        depot = self.plan.scenario.grid.depot
        states = []
        for robot in self.plan.scenario.robots:
            trip = next(
                (
                    t
                    for t in self.trips
                    if t.robot == robot.id and t.start <= minute < t.end
                ),
                None,
            )
            if trip is None:
                states.append(RobotState(robot.id, depot, None, "idle"))
            else:
                phase = "outward" if minute < trip.pickup_time else "return"
                states.append(
                    RobotState(robot.id, trip.position(minute), trip.task, phase)
                )
        return states

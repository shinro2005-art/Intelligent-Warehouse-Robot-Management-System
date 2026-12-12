"""Integration: the route costs found by Module 1 drive Module 2."""

from __future__ import annotations

from dataclasses import dataclass

from .csp import Status
from .scenario import Scenario
from .scheduler import ScheduleResult, feasible_slots, schedule
from .search import OPTIMAL_ALGORITHMS, SearchResult, find_route
from .validator import Check, validate


@dataclass(frozen=True)
class RoundTrip:
    outward: SearchResult
    back: SearchResult

    @property
    def cost(self) -> float | None:
        if self.outward.cost is None or self.back.cost is None:
            return None
        return self.outward.cost + self.back.cost


@dataclass(frozen=True)
class Plan:
    scenario: Scenario
    trips: dict[str, RoundTrip]  # by task id
    feasible_slots: dict[str, list[int]]
    schedule: ScheduleResult
    checks: list[Check]  # independent validation; empty without a timetable

    @property
    def status(self) -> Status:
        return self.schedule.status


def round_trip(scenario: Scenario, pickup: str, algorithm: str = "A*") -> RoundTrip:
    """Depot -> pickup -> depot. Each direction is searched separately."""
    grid = scenario.grid
    cell = grid.pickups[pickup]
    return RoundTrip(
        outward=find_route(grid, grid.depot, cell, algorithm),
        back=find_route(grid, cell, grid.depot, algorithm),
    )


def make_plan(
    scenario: Scenario,
    algorithm: str = "A*",
    method: str = "BT+MRV+FC",
    time_limit: float | None = None,
) -> Plan:
    """Compute all routes and the timetable from scratch.

    Only cost-optimal algorithms are accepted. With a longer route than
    necessary a task could seem too long for its slot, and "infeasible" would
    no longer be a proof.
    """
    if algorithm not in OPTIMAL_ALGORITHMS:
        raise ValueError(
            f"Scheduling needs minimum travel times: use one of "
            f"{', '.join(OPTIMAL_ALGORITHMS)}, not {algorithm}."
        )
    by_pickup = {
        pickup: round_trip(scenario, pickup, algorithm)
        for pickup in dict.fromkeys(t.pickup for t in scenario.tasks)
    }
    trips = {t.id: by_pickup[t.pickup] for t in scenario.tasks}
    costs = {task_id: trip.cost for task_id, trip in trips.items()}
    result = schedule(scenario, costs, method, time_limit)
    checks: list[Check] = []
    if result.assignment is not None:
        routes = {
            task_id: (trip.outward.path, trip.back.path)
            for task_id, trip in trips.items()
        }
        checks = validate(scenario, routes, result.assignment)
    return Plan(
        scenario, trips, feasible_slots(scenario, costs), result, checks
    )

"""Integration: the route costs found by Module 1 drive Module 2."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from .csp import Status
from .motion import ATTACHMENTS, AUTO, Attachment, Movement
from .scenario import Scenario
from .scheduler import ScheduleResult, feasible_slots, schedule
from .search import OPTIMAL_ALGORITHMS, SearchResult, find_route
from .validator import Check, validate


@dataclass(frozen=True)
class RoundTrip:
    outward: SearchResult
    back: SearchResult
    attachment: Attachment
    #: Round-trip minutes with every attachment that was tried (None = no
    #: path). With a fixed attachment only that one is tried.
    options: dict[str, float | None] = field(default_factory=dict)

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
    """Depot -> pickup -> depot. Each direction is searched separately.

    The robot keeps its attachment for the whole trip. With ``auto`` every
    attachment is tried and the fastest round trip wins (ties: catalogue
    order); attachments are changed at the depot between trips.
    """
    grid = scenario.grid
    cell = grid.pickups[pickup]
    kits = (
        list(ATTACHMENTS.values())
        if scenario.attachment == AUTO
        else [ATTACHMENTS[scenario.attachment]]
    )
    trips = []
    for kit in kits:
        movement = Movement(kit, scenario.diagonal)
        trips.append(
            RoundTrip(
                outward=find_route(grid, grid.depot, cell, algorithm, movement),
                back=find_route(grid, cell, grid.depot, algorithm, movement),
                attachment=kit,
            )
        )
    options = {trip.attachment.id: trip.cost for trip in trips}
    reachable = [trip for trip in trips if trip.cost is not None]
    best = min(reachable, key=lambda t: t.cost) if reachable else trips[0]
    return replace(best, options=options)


def make_plan(
    scenario: Scenario,
    algorithm: str = "A*",
    method: str = "BT+MRV+FC",
    time_limit: float | None = None,
    attachment: str | None = None,
    diagonal: bool | None = None,
) -> Plan:
    """Compute all routes and the timetable from scratch.

    Only cost-optimal algorithms are accepted. With a longer route than
    necessary a task could seem too long for its slot, and "infeasible" would
    no longer be a proof. ``attachment`` and ``diagonal`` override the
    scenario's movement settings.
    """
    if attachment is not None:
        if attachment != AUTO and attachment not in ATTACHMENTS:
            raise ValueError(
                f"Unknown attachment {attachment!r}; choose from "
                f"{', '.join([AUTO, *ATTACHMENTS])}."
            )
        scenario = replace(scenario, attachment=attachment)
    if diagonal is not None:
        scenario = replace(scenario, diagonal=diagonal)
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
        kits = {task_id: trip.attachment for task_id, trip in trips.items()}
        checks = validate(scenario, routes, result.assignment, kits)
    return Plan(
        scenario, trips, feasible_slots(scenario, costs), result, checks
    )

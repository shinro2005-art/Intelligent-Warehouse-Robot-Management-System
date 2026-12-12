"""Module 2: task scheduling formulated as a finite-domain CSP.

Variables    one per task
Domains      (robot, slot) pairs that pass all unary constraints: the robot is
             eligible and available, the slot is inside the task's time window
             and the round trip fits into the slot
Constraints  binary: two tasks never share a (robot, slot) pair, and a task
             runs in a later slot than each of its predecessors
"""

from __future__ import annotations

from dataclasses import dataclass

from .csp import CSP, CSPResult, Status, solve
from .scenario import Scenario, Task

Pair = tuple[str, int]  # (robot id, slot number)


@dataclass(frozen=True)
class ScheduleResult:
    csp: CSPResult
    domains: dict[str, list[Pair]]  # after the unary constraints
    reasons: list[str]  # why there is no schedule; empty unless infeasible

    @property
    def status(self) -> Status:
        return self.csp.status

    @property
    def assignment(self) -> dict[str, Pair] | None:
        return self.csp.assignment


def slot_problem(
    scenario: Scenario, task: Task, round_trip: float | None, slot: int
) -> str | None:
    """Why the task cannot use this slot with any robot, or None."""
    if round_trip is None:
        return "pickup is unreachable"
    if slot not in task.allowed_slots:
        return "outside the time window"
    if round_trip > scenario.duration(slot):
        return (
            f"needs {round_trip:g} min but the slot has "
            f"{scenario.duration(slot):g} min"
        )
    return None


def build_domains(
    scenario: Scenario, round_trips: dict[str, float | None]
) -> dict[str, list[Pair]]:
    """Apply the unary constraints (node consistency).

    Values are ordered by slot, then by robot, so earlier slots are tried
    first by every solving method.
    """
    return {
        task.id: [
            (robot.id, slot)
            for slot in scenario.slot_numbers
            if slot_problem(scenario, task, round_trips[task.id], slot) is None
            for robot in scenario.robots
            if robot.id in task.eligible_robots
            and slot in robot.available_slots
        ]
        for task in scenario.tasks
    }


def build_csp(scenario: Scenario, domains: dict[str, list[Pair]]) -> CSP:
    csp = CSP(domains)
    tasks = scenario.tasks
    for i, first in enumerate(tasks):
        for second in tasks[i + 1 :]:
            csp.add_constraint(first.id, second.id, lambda a, b: a != b)
    for task in tasks:
        for predecessor in task.after:
            csp.add_constraint(predecessor, task.id, lambda a, b: a[1] < b[1])
    return csp


def feasible_slots(
    scenario: Scenario, round_trips: dict[str, float | None]
) -> dict[str, list[int]]:
    """Slots left per task by duration, time window and precedence.

    For display only (the "Feasible slots" column of the brief). The solvers
    do not receive this extra pruning, so that their comparison stays fair.
    """
    slots = {
        task.id: {
            s
            for s in scenario.slot_numbers
            if slot_problem(scenario, task, round_trips[task.id], s) is None
        }
        for task in scenario.tasks
    }
    changed = True
    while changed:
        changed = False
        for task in scenario.tasks:
            for before in task.after:
                first, then = slots[before], slots[task.id]
                later = {s for s in then if first and s > min(first)}
                earlier = {s for s in first if later and s < max(later)}
                if later != then or earlier != first:
                    slots[task.id], slots[before] = later, earlier
                    changed = True
    return {task_id: sorted(s) for task_id, s in slots.items()}


def schedule(
    scenario: Scenario,
    round_trips: dict[str, float | None],
    method: str = "BT+MRV+FC",
    time_limit: float | None = None,
) -> ScheduleResult:
    """Assign every task to a (robot, slot) pair, given the travel times."""
    domains = build_domains(scenario, round_trips)
    result = solve(build_csp(scenario, domains), method, time_limit)
    reasons = []
    if result.status is Status.INFEASIBLE:
        reasons = explain(scenario, round_trips, domains)
    return ScheduleResult(result, domains, reasons)


def explain(
    scenario: Scenario,
    round_trips: dict[str, float | None],
    domains: dict[str, list[Pair]],
) -> list[str]:
    """Plain-language reasons for an infeasible scenario."""
    reasons = []
    for task in scenario.tasks:
        if domains[task.id]:
            continue
        round_trip = round_trips[task.id]
        if round_trip is None:
            reasons.append(
                f"Task {task.id}: pickup {task.pickup} cannot be reached."
            )
            continue
        details = []
        for slot in scenario.slot_numbers:
            problem = slot_problem(scenario, task, round_trip, slot)
            problem = problem or "no eligible robot is available"
            details.append(f"slot {slot}: {problem}")
        reasons.append(
            f"Task {task.id} (round trip {round_trip:g} min) fits no slot - "
            + "; ".join(details)
            + "."
        )
    if reasons:
        return reasons

    cycle = _precedence_cycle(scenario)
    if cycle:
        return [f"The precedence rules form a cycle: {' -> '.join(cycle)}."]
    return [
        "Every task has at least one possible (robot, slot) pair on its own, "
        "but the complete search found no combination that satisfies all "
        "tasks together."
    ]


def _precedence_cycle(scenario: Scenario) -> list[str] | None:
    """Return one cycle in execution order, e.g. [A, B, A], if any."""
    # Repeatedly discard tasks without remaining predecessors; what is left
    # (if anything) contains a cycle that walking backwards must find.
    waiting = {t.id: set(t.after) for t in scenario.tasks}
    while free := [t for t, before in waiting.items() if not before]:
        for task_id in free:
            del waiting[task_id]
        for before in waiting.values():
            before.difference_update(free)
    if not waiting:
        return None
    walk = [next(iter(waiting))]
    while True:
        previous = min(waiting[walk[-1]])
        if previous in walk:
            return [previous, *reversed(walk[walk.index(previous) :])]
        walk.append(previous)

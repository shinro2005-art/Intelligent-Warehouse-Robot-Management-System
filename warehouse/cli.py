"""Command line interface: ``python -m warehouse <command>``."""

from __future__ import annotations

import argparse
import copy
from collections.abc import Sequence

from .csp import METHODS, Status
from .grid import Cell, GridMap
from .planner import Plan, make_plan
from .scenario import DEFAULT_SCENARIO, Scenario, ScenarioError, load_document
from .search import ALGORITHMS, OPTIMAL_ALGORITHMS, SearchResult, find_route
from .simulation import Simulation

#: Exit code of ``plan`` per status, so that scripts can tell them apart.
EXIT_CODES = {Status.FEASIBLE: 0, Status.INFEASIBLE: 1, Status.TIMEOUT: 3}
INPUT_ERROR = 2


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m warehouse",
        description="Warehouse robot simulator: path planning and scheduling.",
    )
    commands = parser.add_subparsers(dest="command")

    gui = commands.add_parser("gui", help="open the simulator window (default)")
    _add_scenario(gui)

    route = commands.add_parser(
        "route", help="compare the search algorithms on one route"
    )
    _add_scenario(route)
    route.add_argument(
        "--start", type=_place, help="pickup label or row,col (default: depot)"
    )
    route.add_argument(
        "--goal", type=_place, required=True, help="pickup label or row,col"
    )
    route.add_argument(
        "--algorithm", choices=ALGORITHMS, help="run only this one and draw it"
    )

    plan = commands.add_parser("plan", help="compute routes and the timetable")
    _add_scenario(plan)
    plan.add_argument("--algorithm", choices=OPTIMAL_ALGORITHMS, default="A*")
    plan.add_argument("--method", choices=METHODS, default="BT+MRV+FC")
    plan.add_argument(
        "--time-limit", type=float, metavar="SECONDS", help="default: no limit"
    )
    plan.add_argument(
        "--trace", action="store_true", help="also list every robot movement"
    )

    commands.add_parser("demo", help="run the live demonstration sequence")

    args = parser.parse_args(argv)
    try:
        if args.command == "route":
            return _route(args)
        if args.command == "plan":
            return _plan(args)
        if args.command == "demo":
            return _demo()
        from .gui import run  # imported late: the CLI works without Tkinter

        run(getattr(args, "scenario", DEFAULT_SCENARIO))
        return 0
    except (ScenarioError, ValueError, OSError) as error:
        print(f"Input error: {error}")
        return INPUT_ERROR


def _add_scenario(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "scenario",
        nargs="?",
        default=DEFAULT_SCENARIO,
        help="scenario JSON file (default: the worked example)",
    )


def _place(text: str) -> str | Cell:
    """Parse ``A`` or ``2,4``."""
    if "," not in text:
        return text
    try:
        row, column = text.split(",")
        return int(row), int(column)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not row,col") from None


def _cell(grid: GridMap, place: str | Cell | None) -> Cell:
    if place is None or place == "S":
        return grid.depot
    if isinstance(place, tuple):
        return place
    if place not in grid.pickups:
        raise ValueError(f"There is no pickup '{place}' on the map.")
    return grid.pickups[place]


# -- commands ----------------------------------------------------------------
def _route(args: argparse.Namespace) -> int:
    grid = Scenario.load(args.scenario).grid
    start, goal = _cell(grid, args.start), _cell(grid, args.goal)
    names = [args.algorithm] if args.algorithm else list(ALGORITHMS)
    results = [find_route(grid, start, goal, name) for name in names]
    print(f"Route {start} -> {goal}")
    print(route_table(results))
    if args.algorithm:
        print()
        print(draw_route(grid, results[0]))
    return 0 if results[0].found else 1


def _plan(args: argparse.Namespace) -> int:
    scenario = Scenario.load(args.scenario)
    plan = make_plan(scenario, args.algorithm, args.method, args.time_limit)
    print(plan_report(plan))
    if args.trace and plan.status is Status.FEASIBLE:
        print()
        print(movement_trace(plan))
    return EXIT_CODES[plan.status]


def _demo() -> int:
    """The four steps of the brief, always on the worked example."""
    original = load_document(DEFAULT_SCENARIO)

    def show(title: str, doc: dict) -> Plan:
        print(f"\n{'=' * 72}\n{title}\n{'=' * 72}")
        plan = make_plan(Scenario.from_dict(doc))
        print(plan_report(plan))
        return plan

    plan = show("Steps 1-2. Example warehouse: routes and timetable", original)
    print(f"\n{movement_trace(plan)}")

    changed = copy.deepcopy(original)
    changed["slots"][0] = 15
    show("Step 3. Slot 1 shortened from 16 to 15 minutes", changed)

    changed = copy.deepcopy(original)
    changed["map"][3] = ".####"
    plan = show(
        "Step 4a. Slot 1 restored; obstacle added at 3,4: D returns another way",
        changed,
    )
    print(f"\n{movement_trace(plan)}")

    changed = copy.deepcopy(original)
    changed["map"][1] = "####."
    show("Step 4b. Obstacle added at 1,0 instead: long detours", changed)

    changed = copy.deepcopy(original)
    changed["robots"][1]["available_slots"] = [1, 3]
    show("Step 4c. Original map; robot R2 unavailable in slot 2", changed)
    return 0


# -- text output ---------------------------------------------------------------
def table(header: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    cells = [list(header)] + [[str(v) for v in row] for row in rows]
    widths = [max(len(row[i]) for row in cells) for i in range(len(header))]
    lines = [
        "  ".join(v.ljust(w) for v, w in zip(row, widths)).rstrip()
        for row in cells
    ]
    lines.insert(1, "  ".join("-" * w for w in widths))
    return "\n".join(lines)


def route_table(results: Sequence[SearchResult]) -> str:
    return table(
        ("Algorithm", "Path found", "Moves", "Cost", "Expanded", "Time (ms)"),
        [
            (
                r.algorithm,
                "yes" if r.found else "no path",
                r.moves if r.found else "-",
                f"{r.cost:g}" if r.found else "-",
                r.expanded,
                f"{r.runtime_ms:.3f}",
            )
            for r in results
        ],
    )


def draw_route(grid: GridMap, result: SearchResult) -> str:
    """The map with the route marked by ``*`` on unlabelled cells."""
    route = set(result.path or ())
    return "\n".join(
        " ".join(
            "*" if (r, c) in route and not symbol.isalpha() else symbol
            for c, symbol in enumerate(row)
        )
        for r, row in enumerate(grid.rows)
    )


def plan_report(plan: Plan) -> str:
    scenario = plan.scenario
    parts = [f"Scenario: {scenario.name}", "", "\n".join(scenario.grid.rows), ""]

    rows = []
    for task in scenario.tasks:
        trip = plan.trips[task.id]
        if trip.cost is None:
            costs = ("no path",) * 3
        else:
            costs = tuple(
                f"{v:g} min" for v in (trip.outward.cost, trip.back.cost, trip.cost)
            )
        slots = ", ".join(map(str, plan.feasible_slots[task.id])) or "none"
        rows.append((task.id, *costs, slots))
    header = ("Task", "Outward", "Return", "Round trip", "Feasible slots")
    parts += [table(header, rows), ""]

    stats = plan.schedule.csp
    parts.append(
        f"Status: {plan.status.value}   ({stats.method}: {stats.calls} calls, "
        f"{stats.backtracks} backtracks, {stats.runtime_ms:.3f} ms)"
    )
    if plan.status is Status.INFEASIBLE:
        parts.append("Proved: no assignment satisfies all constraints.")
        parts += [f"  - {reason}" for reason in plan.schedule.reasons]
    elif plan.status is Status.TIMEOUT:
        parts.append(
            "The time limit was reached. A timetable may or may not exist."
        )
    else:
        parts += ["", timetable(plan), ""]
        for check in plan.checks:
            mark = "OK  " if check.ok else "FAIL"
            parts.append(f"{mark} {check.name} {'; '.join(check.problems)}".rstrip())
    return "\n".join(parts)


def timetable(plan: Plan) -> str:
    scenario = plan.scenario
    task_at = {pair: t for t, pair in plan.schedule.assignment.items()}
    header = ["Robot"] + [
        f"Slot {s} ({scenario.duration(s):g} min)" for s in scenario.slot_numbers
    ]
    rows = []
    for robot in scenario.robots:
        row = [robot.id]
        for slot in scenario.slot_numbers:
            task = task_at.get((robot.id, slot))
            if task is not None:
                row.append(f"{task} ({plan.trips[task].cost:g} min)")
            elif slot in robot.available_slots:
                row.append("Idle")
            else:
                row.append("Unavailable")
        rows.append(row)
    return table(header, rows)


def movement_trace(plan: Plan) -> str:
    lines = ["Simulated trips (clock in minutes, cells as row,column):"]
    for trip in Simulation(plan).trips:
        lines.append(
            f"  Slot {trip.slot}  {trip.robot}  task {trip.task}: leaves at "
            f"{trip.start:g}, picks up at {trip.pickup_time:g}, back at {trip.end:g}"
        )
        stops = (
            f"{r},{c}@{minute:g}"
            for (r, c), minute in zip(trip.cells, trip.arrivals)
        )
        lines.append("    " + " ".join(stops))
    return "\n".join(lines)

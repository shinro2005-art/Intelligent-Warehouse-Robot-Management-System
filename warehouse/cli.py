"""Command line interface: ``python -m warehouse <command>``."""

from __future__ import annotations

import argparse
import copy
from collections.abc import Sequence

from .csp import METHODS, Status
from .grid import Cell, GridMap, draw_maze
from .maze import random_maze
from .motion import ATTACHMENTS, AUTO, Movement
from .planner import Plan, make_plan
from .racing import compare_attachments, race
from .scenario import (
    DEFAULT_SCENARIO,
    SCENARIO_DIR,
    Scenario,
    ScenarioError,
    load_document,
    save_document,
)
from .search import ALGORITHMS, OPTIMAL_ALGORITHMS, SearchResult, find_route
from .simulation import Simulation

RED_COMET = SCENARIO_DIR / "red_comet.json"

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
    _add_movement(route, auto=False)

    racing = commands.add_parser(
        "race", help="shortest versus fastest route, and the best attachment"
    )
    _add_scenario(racing)
    racing.add_argument(
        "--start", type=_place, help="pickup label or row,col (default: depot)"
    )
    racing.add_argument(
        "--goal", type=_place, required=True, help="pickup label or row,col"
    )
    _add_movement(racing, auto=True)

    maze = commands.add_parser("maze", help="generate a random maze scenario")
    maze.add_argument("--size", type=int, default=16, help="cells per side")
    maze.add_argument("--seed", default="1")
    maze.add_argument(
        "--open", type=float, default=0.15, help="share of walls removed"
    )
    maze.add_argument(
        "--obstacles", type=float, default=0.03, help="share of obstacle cells"
    )
    maze.add_argument(
        "--weights", type=_range, default=(1, 9), metavar="LOW-HIGH"
    )
    maze.add_argument(
        "--zones",
        action="store_true",
        help="smooth floor bottom left, rough floor top right",
    )
    maze.add_argument("--pickups", type=int, default=5)
    maze.add_argument("--robots", type=int, default=3)
    maze.add_argument("--slots", type=int, default=3)
    maze.add_argument("-o", "--output", help="save the scenario to this file")

    plan = commands.add_parser("plan", help="compute routes and the timetable")
    _add_scenario(plan)
    _add_movement(plan, auto=True)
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
        if args.command == "race":
            return _race(args)
        if args.command == "maze":
            return _maze(args)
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


def _add_movement(parser: argparse.ArgumentParser, auto: bool) -> None:
    kits = [AUTO, *ATTACHMENTS] if auto else list(ATTACHMENTS)
    parser.add_argument(
        "--attachment",
        choices=kits,
        help="default: the scenario's setting"
        + ("; auto = the fastest one per trip" if auto else ""),
    )
    parser.add_argument(
        "--diagonal",
        action=argparse.BooleanOptionalAction,
        help="allow diagonal moves (default: the scenario's setting)",
    )


def _movement(args: argparse.Namespace, scenario: Scenario) -> Movement:
    kit = args.attachment or scenario.attachment
    if kit == AUTO:
        kit = "basic"
    diagonal = scenario.diagonal if args.diagonal is None else args.diagonal
    return Movement(ATTACHMENTS[kit], diagonal)


def _range(text: str) -> tuple[int, int]:
    try:
        low, high = (int(x) for x in text.split("-"))
        return low, high
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not LOW-HIGH") from None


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
    scenario = Scenario.load(args.scenario)
    grid = scenario.grid
    movement = _movement(args, scenario)
    start, goal = _cell(grid, args.start), _cell(grid, args.goal)
    names = [args.algorithm] if args.algorithm else list(ALGORITHMS)
    results = [find_route(grid, start, goal, name, movement) for name in names]
    print(f"Route {start} -> {goal}  ({describe(movement)})")
    print(route_table(results))
    if args.algorithm:
        print()
        print(draw_route(grid, results[0]))
    return 0 if results[0].found else 1


def _race(args: argparse.Namespace) -> int:
    scenario = Scenario.load(args.scenario)
    grid = scenario.grid
    start, goal = _cell(grid, args.start), _cell(grid, args.goal)
    diagonal = scenario.diagonal if args.diagonal is None else args.diagonal
    kit = args.attachment or scenario.attachment
    ranking = compare_attachments(grid, start, goal, diagonal)
    print(f"Route {start} -> {goal}, diagonal moves {'on' if diagonal else 'off'}")
    print()
    print("Fastest route with every attachment:")
    print(attachment_table(ranking))
    if kit == AUTO:
        kit = next(iter(ranking))
    movement = Movement(ATTACHMENTS[kit], diagonal)
    result = race(grid, start, goal, movement)
    print()
    print(f"Shortest versus fastest route ({describe(movement)}):")
    print(route_table([result.shortest, result.fastest]))
    if not result.fastest.found:
        return 1
    if result.longer_but_faster:
        print(
            f"\nRed Comet effect: the fastest route is "
            f"{result.extra_distance:.2f} cells longer but "
            f"{result.time_saved:.2f} min faster."
        )
    else:
        print("\nThe fastest route is also a shortest one.")
    for title, route in (("Shortest", result.shortest), ("Fastest", result.fastest)):
        print(f"\n{title} route:")
        print(draw_route(grid, route))
    return 0


def _maze(args: argparse.Namespace) -> int:
    doc = random_maze(
        args.size,
        seed=args.seed,
        openness=args.open,
        obstacles=args.obstacles,
        weights=args.weights,
        pickups=args.pickups,
        robots=args.robots,
        slots=args.slots,
        zones=args.zones,
    )
    scenario = Scenario.from_dict(doc)
    print(doc["name"])
    print(draw_route(scenario.grid, None))
    if args.output:
        save_document(doc, args.output)
        print(f"\nSaved to {args.output}")
    return 0


def _plan(args: argparse.Namespace) -> int:
    scenario = Scenario.load(args.scenario)
    plan = make_plan(
        scenario,
        args.algorithm,
        args.method,
        args.time_limit,
        attachment=args.attachment,
        diagonal=args.diagonal,
    )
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

    print(f"\n{'=' * 72}\nStep 5. Micromouse maze: shortest versus fastest route\n{'=' * 72}")
    scenario = Scenario.load(RED_COMET)
    grid = scenario.grid
    movement = Movement(ATTACHMENTS["jet"], True)
    result = race(grid, grid.depot, grid.pickups["A"], movement)
    print(route_table([result.shortest, result.fastest]))
    print(
        f"Jet thrust: the fastest route is {result.extra_distance:.2f} cells "
        f"longer but {result.time_saved:.2f} min faster."
    )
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


def describe(movement: Movement) -> str:
    moves = "8 directions" if movement.diagonal else "4 directions"
    return f"{movement.attachment.name}, {moves}"


def minutes(value: float | None) -> str:
    return "-" if value is None else f"{value:.4g}"


def route_table(results: Sequence[SearchResult]) -> str:
    return table(
        ("Algorithm", "Path found", "Moves", "Distance", "Turns", "Cost (min)",
         "Expanded", "Time (ms)"),
        [
            (
                r.algorithm,
                "yes" if r.found else "no path",
                r.moves if r.found else "-",
                f"{r.distance:.2f}" if r.found else "-",
                r.turns if r.found else "-",
                minutes(r.cost),
                r.expanded,
                f"{r.runtime_ms:.3f}",
            )
            for r in results
        ],
    )  # fmt: skip


def attachment_table(results: dict[str, SearchResult]) -> str:
    rows = []
    for kit_id, r in results.items():
        kit = ATTACHMENTS[kit_id]
        rows.append(
            (
                kit.name,
                f"{kit.speed:g}",
                f"{kit.floor:g}",
                f"{kit.turn:g}",
                f"{kit.setup:g}",
                minutes(r.cost),
                f"{r.distance:.2f}" if r.found else "-",
                r.turns if r.found else "-",
            )
        )
    header = ("Attachment", "Speed", "Floor", "Turn/45", "Setup", "Time (min)",
              "Distance", "Turns")  # fmt: skip
    return table(header, rows)


def draw_route(grid: GridMap, result: SearchResult | None) -> str:
    """The map with the route marked by ``*`` on unlabelled cells.

    A map with walls is drawn as an ASCII maze, other maps as plain rows.
    """
    route = set(result.path or ()) if result is not None else set()
    marks = {
        (r, c): "*"
        for r, c in route
        if not grid.symbol((r, c)).isalpha()
    }
    if grid.walls:
        return "\n".join(draw_maze(grid.rows, grid.walls, marks))
    return "\n".join(
        " ".join(marks.get((r, c), symbol) for c, symbol in enumerate(row))
        for r, row in enumerate(grid.rows)
    )


def plan_report(plan: Plan) -> str:
    scenario = plan.scenario
    grid = scenario.grid
    drawing = draw_route(grid, None) if grid.walls else "\n".join(grid.rows)
    parts = [f"Scenario: {scenario.name}", "", drawing, ""]

    if scenario.diagonal or scenario.attachment != "basic":
        kit = "fastest per trip" if scenario.attachment == AUTO else (
            ATTACHMENTS[scenario.attachment].name
        )
        moves = "8 directions" if scenario.diagonal else "4 directions"
        parts += [f"Movement: {moves}, attachment: {kit}", ""]
    rows = []
    for task in scenario.tasks:
        trip = plan.trips[task.id]
        if trip.cost is None:
            costs = ("no path",) * 3
        else:
            costs = tuple(
                f"{v:.4g} min" for v in (trip.outward.cost, trip.back.cost, trip.cost)
            )
        slots = ", ".join(map(str, plan.feasible_slots[task.id])) or "none"
        rows.append((task.id, *costs, trip.attachment.id, slots))
    header = ("Task", "Outward", "Return", "Round trip", "Attachment",
              "Feasible slots")  # fmt: skip
    parts += [table(header, rows), ""]
    if scenario.attachment == AUTO:
        header = ("Task", *ATTACHMENTS)
        rows = [
            (task.id, *(minutes(plan.trips[task.id].options[k]) for k in ATTACHMENTS))
            for task in scenario.tasks
        ]
        parts += ["Round trip (min) with each attachment:", table(header, rows), ""]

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
                row.append(f"{task} ({plan.trips[task].cost:.4g} min)")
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
            f"{trip.start:g}, picks up at {trip.pickup_time:.4g}, "
            f"back at {trip.end:.4g}"
        )
        stops = (
            f"{r},{c}@{minute:.4g}"
            for (r, c), minute in zip(trip.cells, trip.arrivals)
        )
        lines.append("    " + " ".join(stops))
    return "\n".join(lines)

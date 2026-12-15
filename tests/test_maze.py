"""Mazes with walls and weights, diagonal moves, attachments, flood fill and
the shortest-versus-fastest comparison."""

import heapq
import json
import math
import random

import pytest

from experiments.instances import MAZE_FILE, maze_instance
from experiments.scenarios import sample_scenarios
from warehouse.cli import main
from warehouse.csp import Status
from warehouse.grid import GridMap, MapError, draw_maze, parse_maze, wall
from warehouse.maze import random_maze, reachable, red_comet_maze
from warehouse.motion import ATTACHMENTS, BASIC, Movement, leg_times, shape, turn_steps
from warehouse.planner import make_plan
from warehouse.racing import compare_attachments, race, shortest_route
from warehouse.scenario import (
    SCENARIO_DIR,
    Scenario,
    ScenarioError,
    compact_document,
    expand_document,
    load_document,
    save_document,
)
from warehouse.search import ALGORITHMS, RouteProblem, find_route
from warehouse.simulation import Simulation
from warehouse.validator import path_cost, path_problem, validate

COMPASS = {(-1, 0): 0, (-1, 1): 1, (0, 1): 2, (1, 1): 3,
           (1, 0): 4, (1, -1): 5, (0, -1): 6, (-1, -1): 7}  # fmt: skip
KITS = list(ATTACHMENTS.values())


def oracle(grid, start, goal, kit, diagonal, length_only=False):
    """Independent Dijkstra over (cell, last move) with its own move rules.

    ``length_only`` measures the distance instead of the time.
    """
    moves = [m for m in COMPASS if diagonal or 0 in m]

    def target(a, m):
        b = (a[0] + m[0], a[1] + m[1])
        if not grid.is_free(b):
            return None
        if m[0] and m[1]:
            s1, s2 = (a[0] + m[0], a[1]), (a[0], a[1] + m[1])
            if not (grid.is_free(s1) and grid.is_free(s2)):
                return None
            if any(grid.has_wall(x, y) for x, y in ((a, s1), (s1, b), (a, s2), (s2, b))):
                return None
        elif grid.has_wall(a, b):
            return None
        return b

    best = {(start, None): 0.0}
    heap = [(0.0, 0, start, None)]
    n = 0
    while heap:
        d, _, cell, last = heapq.heappop(heap)
        if d > best[(cell, last)]:
            continue
        if cell == goal:
            return d + (0 if cell == start or length_only else kit.setup)
        for m in moves:
            b = target(cell, m)
            if b is None:
                continue
            length = math.sqrt(2) if m[0] and m[1] else 1
            if length_only:
                step = length
            else:
                angle = 0 if last is None else abs(COMPASS[m] - COMPASS[last])
                step = kit.turn * min(angle, 8 - angle)
                step += length * grid.cost(b) ** kit.floor / kit.speed
            key = (b, m)
            if d + step < best.get(key, math.inf) - 1e-12:
                best[key] = d + step
                n += 1
                heapq.heappush(heap, (d + step, n, b, m))
    return math.inf


def random_world(seed):
    """A small random map with obstacles, walls and weights."""
    rng = random.Random(seed)
    h, w = rng.randint(3, 8), rng.randint(3, 8)
    rows = ["".join("#" if rng.random() < 0.15 else "." for _ in range(w)) for _ in range(h)]
    walls = set()
    for r in range(h):
        for c in range(w):
            for other in ((r + 1, c), (r, c + 1)):
                if other[0] < h and other[1] < w and rng.random() < 0.25:
                    walls.add(wall((r, c), other))
    weights = tuple(
        tuple(rng.choice((1, 2, 3, 5, 9, 0.5, 4.5)) for _ in range(w)) for _ in range(h)
    )
    grid = GridMap(tuple(rows), weights=weights, walls=frozenset(walls))
    free = [(r, c) for r in range(h) for c in range(w) if grid.is_free((r, c))]
    if len(free) < 2:
        return random_world(seed + 10_000)
    return grid, rng.choice(free), rng.choice(free)


# -- map ---------------------------------------------------------------------
MAZE = [
    "+---+---+---+",
    "| S     | A |",
    "+   +---+   +",
    "|     ~ | B |",
    "+---+---+---+",
]


def test_ascii_maze_round_trip():
    rows, walls = parse_maze(MAZE)
    assert rows == ["S.A", ".~B"]
    assert walls == {wall((0, 1), (0, 2)), wall((0, 1), (1, 1)), wall((1, 1), (1, 2))}
    assert draw_maze(rows, walls) == MAZE


def test_walls_block_moves_but_not_the_other_way_round():
    grid = GridMap(("..", ".."), walls=frozenset({wall((0, 0), (0, 1))}))
    assert grid.step((0, 0), (0, 1)) is None
    assert grid.step((0, 1), (0, -1)) is None
    assert grid.step((0, 0), (1, 0)) == (1, 0)
    # A diagonal move may not slip past the wall either.
    assert grid.step((0, 0), (1, 1)) is None
    assert GridMap(("..", "..")).step((0, 0), (1, 1)) == (1, 1)


def test_diagonal_moves_never_cut_a_corner():
    grid = GridMap((".#", ".."))
    assert grid.step((0, 0), (1, 1)) is None  # obstacle beside the move
    assert grid.step((1, 0), (-1, 1)) is None
    result = find_route(grid, (0, 0), (1, 1), "A*", Movement(BASIC, True))
    assert result.path == ((0, 0), (1, 0), (1, 1))
    open_grid = GridMap(("...", "...", "..."))
    result = find_route(open_grid, (0, 0), (2, 2), "A*", Movement(BASIC, True))
    assert result.path == ((0, 0), (1, 1), (2, 2))
    assert result.cost == pytest.approx(2 * math.sqrt(2))


@pytest.mark.parametrize(
    "walls, weights",
    [
        ({wall((0, 0), (1, 1))}, None),
        ({wall((0, 0), (5, 0))}, None),
        (set(), ((1, 2),)),
        (set(), ((1, 0), (1, 1))),
        (set(), ((1, True), (1, 1))),
    ],
)
def test_malformed_walls_and_weights(walls, weights):
    with pytest.raises(MapError):
        GridMap(("..", ".."), walls=frozenset(walls), weights=weights)


def test_weights_replace_the_symbol_costs():
    grid = GridMap(("S.~A",), weights=((None, 7, None, 3),))
    assert [grid.cost((0, c)) for c in range(4)] == [1, 7, 5, 3]


# -- motion ------------------------------------------------------------------
def test_turn_steps():
    up, down, right, up_right = 0, 1, 3, 5
    assert turn_steps(up, up) == 0
    assert turn_steps(up, up_right) == 1
    assert turn_steps(up, right) == 2
    assert turn_steps(up, down) == 4
    assert turn_steps(-1, down) == 0


def test_every_attachment_has_its_own_speed():
    assert len({kit.speed for kit in KITS if kit.id != "basic"}) == len(KITS) - 1
    assert BASIC.speed == BASIC.floor == 1 and BASIC.turn == BASIC.setup == 0


def test_shape_and_leg_times():
    grid = GridMap(("...", "...", "..."), weights=((1, 2, 3), (4, 5, 6), (7, 8, 9)))
    path = ((0, 0), (1, 1), (1, 2), (2, 2))
    geometry = shape(path)
    assert geometry.moves == 3 and geometry.diagonals == 1
    assert geometry.turns == 2 and geometry.turn_degrees == 135
    assert geometry.distance == pytest.approx(2 + math.sqrt(2))
    for kit in KITS:
        arrivals, departures = leg_times(grid, path, kit, start=10)
        assert arrivals[-1] - 10 == pytest.approx(path_cost(grid, path, kit))
        assert departures[0] == pytest.approx(10 + kit.setup)
        assert all(d >= a for a, d in zip(arrivals, departures))


# -- search ------------------------------------------------------------------
@pytest.mark.parametrize("seed", range(60))
def test_against_the_oracle_with_walls_turns_and_diagonals(seed):
    grid, start, goal = random_world(seed)
    kit = KITS[seed % len(KITS)]
    diagonal = seed % 2 == 0
    movement = Movement(kit, diagonal)
    best = oracle(grid, start, goal, kit, diagonal)
    results = {name: find_route(grid, start, goal, name, movement) for name in ALGORITHMS}
    for name, result in results.items():
        assert result.found == (best < math.inf), name
        if result.found:
            assert path_problem(grid, result.path, start, goal, diagonal) is None
            assert path_cost(grid, result.path, kit) == pytest.approx(result.cost)
    if best < math.inf:
        for name in ("UCS", "A*", "Flood Fill"):
            assert results[name].cost == pytest.approx(best), name
        assert results["Explore"].cost >= best - 1e-9
        shortest = shortest_route(grid, start, goal, movement)
        assert shortest.distance == pytest.approx(
            oracle(grid, start, goal, kit, diagonal, length_only=True)
        )
        assert shortest.cost >= best - 1e-9


@pytest.mark.parametrize("seed", range(20))
def test_heuristic_is_consistent_with_turns_and_diagonals(seed):
    grid, start, goal = random_world(seed)
    for kit in KITS:
        for diagonal in (False, True):
            problem = RouteProblem(grid, start, goal, Movement(kit, diagonal))
            states = [problem.initial] + [
                (cell, h)
                for cell in reachable(list(grid.rows), set(grid.walls), start)
                for h in problem.arrival_headings(cell)
            ]
            for state in states:
                for action in problem.actions(state):
                    after = problem.result(state, action)
                    step = problem.action_cost(state, action, after)
                    assert problem.h(state) <= step + problem.h(after) + 1e-12


def test_exploring_drives_into_dead_ends_the_flood_fill_avoids():
    rows, walls = parse_maze([
        "+---+---+---+---+---+",
        "| S               A |",
        "+   +---+---+---+   +",
        "|                   |",
        "+---+---+---+---+---+",
    ])  # fmt: skip
    grid = GridMap(tuple(rows), walls=frozenset(walls))
    known = find_route(grid, grid.depot, grid.pickups["A"], "Flood Fill")
    explored = find_route(grid, grid.depot, grid.pickups["A"], "Explore")
    assert known.cost == explored.cost == 4  # the open top row
    # Close the top row where the robot cannot see it from the depot.
    closed = GridMap(tuple(rows), walls=frozenset(walls | {wall((0, 3), (0, 4))}))
    explored = find_route(closed, closed.depot, closed.pickups["A"], "Explore")
    best = find_route(closed, closed.depot, closed.pickups["A"], "A*")
    assert best.cost == 6 and explored.cost == 10
    assert explored.path[:4] == ((0, 0), (0, 1), (0, 2), (0, 1))


# -- Red Comet ---------------------------------------------------------------
def test_red_comet_maze():
    grid = Scenario.from_dict(red_comet_maze()).grid
    goal = grid.pickups["A"]
    jet = race(grid, grid.depot, goal, Movement(ATTACHMENTS["jet"], True))
    assert jet.longer_but_faster
    assert jet.shortest.distance == 14 and jet.shortest.turns == 13
    assert jet.fastest.diagonals >= 5 and jet.fastest.turns <= 3
    assert jet.extra_distance > 0.5 * jet.shortest.distance
    basic = race(grid, grid.depot, goal, Movement(BASIC, True))
    assert not basic.longer_but_faster
    ranking = compare_attachments(grid, grid.depot, goal, True)
    assert next(iter(ranking)) == "jet"
    costs = [r.cost for r in ranking.values()]
    assert costs == sorted(costs)


def test_every_attachment_wins_somewhere():
    """Smooth twisty floors, rough twisty floors and open halls."""
    winners = set()
    for zones, openness, weights in (
        (False, 0.0, (1, 2)), (False, 0.0, (1, 9)), (False, 0.0, (7, 9)),
        (False, 0.5, (1, 9)), (False, 0.0, (9, 9)),
    ):  # fmt: skip
        for seed in range(4):
            doc = random_maze(10, seed=seed, openness=openness, weights=weights,
                              obstacles=0, pickups=3, zones=zones)  # fmt: skip
            grid = Scenario.from_dict(doc).grid
            for goal in grid.pickups.values():
                winners.add(next(iter(compare_attachments(grid, grid.depot, goal, True))))
    assert winners >= {"wheels", "tracks", "drone", "jet"}


# -- planning ----------------------------------------------------------------
def test_auto_picks_the_fastest_attachment_per_trip():
    scenario = Scenario.load(SCENARIO_DIR / "micromouse.json")
    plan = make_plan(scenario)
    assert plan.status is Status.FEASIBLE and all(c.ok for c in plan.checks)
    used = set()
    for trip in plan.trips.values():
        options = {k: v for k, v in trip.options.items() if v is not None}
        assert trip.cost == min(options.values())
        assert trip.attachment.id == min(options, key=options.get)
        used.add(trip.attachment.id)
    assert len(used) >= 3
    basic = make_plan(scenario, attachment="basic", diagonal=False)
    assert all(t.attachment.id == "basic" for t in basic.trips.values())
    assert basic.trips["A"].cost > plan.trips["A"].cost
    with pytest.raises(ValueError):
        make_plan(scenario, attachment="rocket")


def test_validator_checks_walls_corners_and_attachment_times():
    scenario = Scenario.from_dict(red_comet_maze())
    plan = make_plan(scenario)
    routes = {t: (p.outward.path, p.back.path) for t, p in plan.trips.items()}
    kits = {t: p.attachment for t, p in plan.trips.items()}
    assignment = plan.schedule.assignment
    assert all(c.ok for c in validate(scenario, routes, assignment, kits))
    grid = scenario.grid
    # Through the wall beside the staircase.
    assert "wall" in path_problem(grid, ((13, 1), (13, 0)), (13, 1), (13, 0))
    assert "corner" in path_problem(
        grid, ((15, 0), (14, 1)), (15, 0), (14, 1), diagonal=True
    )
    assert "jumps" in path_problem(grid, ((9, 8), (8, 9)), (9, 8), (8, 9))
    slow = {t: ATTACHMENTS["basic"] for t in kits}
    checks = {c.name: c for c in validate(scenario, routes, assignment, slow)}
    assert not checks["Round trips fit within slot durations"].ok


def test_simulation_waits_while_turning_and_taking_off():
    doc = random_maze(8, seed=3, pickups=2, attachment="drone")
    plan = make_plan(Scenario.from_dict(doc))
    trip = Simulation(plan).trips[0]
    depot = plan.scenario.grid.depot
    assert trip.position(trip.start + 5.9) == depot  # still taking off
    assert trip.position(trip.start + 6.5) != depot
    assert trip.end == pytest.approx(trip.start + plan.trips[trip.task].cost)


# -- scenarios and generator ---------------------------------------------------
def test_maze_form_and_wall_list_are_the_same_scenario(tmp_path):
    doc = red_comet_maze()
    compact = compact_document(doc)
    assert "maze" in compact and "walls" not in compact and "map" not in compact
    assert expand_document(compact) == doc
    assert Scenario.from_dict(compact) == Scenario.from_dict(doc)
    save_document(doc, tmp_path / "x.json")
    assert expand_document(load_document(tmp_path / "x.json")) == json.loads(
        json.dumps(doc)
    )


@pytest.mark.parametrize(
    "change, message",
    [
        (lambda d: d.update(map=["S"]), "either 'map' or 'maze'"),
        (lambda d: d.update(walls=[[0, 0, 0, 1]]), "already contains"),
        (lambda d: d.update(movement={"attachment": "rocket"}), "Unknown attachment"),
        (lambda d: d.update(movement={"diagonal": "yes"}), "true or false"),
        (lambda d: d.update(weights=[[1]]), "weights must form"),
        (lambda d: d["maze"].pop(), r"2 x rows \+ 1"),
    ],
)
def test_malformed_maze_scenarios(change, message):
    doc = compact_document(red_comet_maze())
    change(doc)
    with pytest.raises(ScenarioError, match=message):
        Scenario.from_dict(doc)


def test_generated_mazes():
    doc = random_maze(12, seed=5, openness=0.2, obstacles=0.05, weights=(2, 4), pickups=4)
    assert doc == random_maze(12, seed=5, openness=0.2, obstacles=0.05, weights=(2, 4), pickups=4)
    scenario = Scenario.from_dict(doc)
    grid = scenario.grid
    free = {(r, c) for r in range(12) for c in range(12) if grid.is_free((r, c))}
    assert reachable(list(grid.rows), set(grid.walls), grid.depot) == free
    assert len(grid.pickups) == 4 and grid.depot == (11, 0)
    assert 144 - len(free) == round(0.05 * 143)
    assert all(2 <= grid.cost(c) <= 4 for c in free if grid.symbol(c) == ".")
    assert make_plan(scenario).status is Status.FEASIBLE
    zoned = Scenario.from_dict(random_maze(12, seed=5, zones=True)).grid
    assert all(zoned.cost((r, c)) <= 2 for r in range(6, 12) for c in range(6)
               if zoned.symbol((r, c)) == ".")  # fmt: skip
    with pytest.raises(ValueError):
        random_maze(1)


def test_stored_sample_scenarios_are_reproducible():
    for name, doc in sample_scenarios().items():
        stored = load_document(SCENARIO_DIR / name)
        assert expand_document(stored) == json.loads(json.dumps(doc)), name


def test_stored_maze_instances_are_reproducible():
    """Regenerating every instance takes about 20 seconds; the first 16 x 16
    maze of each setting is enough to catch a change in the generator."""
    stored = json.loads(MAZE_FILE.read_text(encoding="utf-8"))
    sample = [i for i in stored if i["size"] == 16 and i["id"].endswith("-0")]
    assert len(stored) == 54 and len(sample) == 9
    for item in sample:
        fresh = maze_instance(16, item["openness"], item["floor"], 0)
        assert json.loads(json.dumps(fresh)) == item, item["id"]


def test_cli_race_and_maze(capsys, tmp_path):
    path = SCENARIO_DIR / "red_comet.json"
    assert main(["race", str(path), "--goal", "A"]) == 0
    out = capsys.readouterr().out
    assert "Red Comet effect" in out and "Jet thrust" in out
    assert main(["race", str(path), "--goal", "A", "--attachment", "basic"]) == 0
    assert "also a shortest one" in capsys.readouterr().out
    target = tmp_path / "m.json"
    assert main(["maze", "--size", "6", "--seed", "2", "-o", str(target)]) == 0
    assert "+---+" in capsys.readouterr().out
    assert main(["plan", str(target), "--attachment", "auto"]) == 0
    assert "Round trip (min) with each attachment" in capsys.readouterr().out
    assert main(["route", str(path), "--goal", "A", "--algorithm", "Flood Fill"]) == 0
    assert "Flood Fill" in capsys.readouterr().out

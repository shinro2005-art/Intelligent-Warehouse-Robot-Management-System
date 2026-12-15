"""Module 1: acceptance tests of the brief plus comparisons with oracles."""

import random

import pytest

from experiments.instances import component, random_rows, with_slow_cells
from warehouse.grid import GridMap, MapError
from warehouse.scenario import DEFAULT_SCENARIO, Scenario
from warehouse.search import ALGORITHMS, RouteProblem, find_route

CLASSIC = ("BFS", "DFS", "UCS", "Greedy", "A*")
from warehouse.validator import path_cost, path_problem

EXAMPLE = Scenario.load(DEFAULT_SCENARIO).grid


def exact_costs(grid, start, step_cost):
    """Oracle: shortest distances by repeated relaxation (Bellman-Ford)."""
    cells = [
        (r, c)
        for r in range(grid.height)
        for c in range(grid.width)
        if grid.is_free((r, c))
    ]
    best = dict.fromkeys(cells, float("inf"))
    best[start] = 0
    changed = True
    while changed:
        changed = False
        for r, c in cells:
            for cell in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if cell in best and best[r, c] + step_cost(cell) < best[cell]:
                    best[cell] = best[r, c] + step_cost(cell)
                    changed = True
    return best


def random_grid(seed):
    rng = random.Random(seed)
    size = rng.randint(3, 9)
    rows = with_slow_cells(rng, random_rows(rng, size, rng.choice((0.1, 0.35))), 0.4)
    grid = GridMap(tuple(rows))
    free = [(r, c) for r in range(size) for c in range(size) if grid.is_free((r, c))]
    return grid, rng.choice(free), rng.choice(free)


@pytest.mark.parametrize(
    "algorithm, moves, cost", [("BFS", 4, 12), ("UCS", 8, 8), ("A*", 8, 8)]
)
def test_worked_example(algorithm, moves, cost):
    result = find_route(EXAMPLE, EXAMPLE.depot, EXAMPLE.pickups["A"], algorithm)
    assert (result.moves, result.cost) == (moves, cost)


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_start_equals_goal(algorithm):
    result = find_route(EXAMPLE, (0, 0), (0, 0), algorithm)
    assert result.path == ((0, 0),)
    assert (result.moves, result.cost, result.expanded) == (0, 0, 0)


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_unreachable_goal(algorithm):
    grid = GridMap(("S.#A", "..##"))
    result = find_route(grid, (0, 0), (0, 3), algorithm)
    assert not result.found
    assert result.cost is None and result.moves is None
    if algorithm in CLASSIC:
        assert result.expanded == 4  # every reachable cell exactly once
    elif algorithm == "Flood Fill":
        assert result.expanded == 1  # the flood cannot leave the goal


@pytest.mark.parametrize("seed", range(150))
def test_against_oracles_on_random_maps(seed):
    grid, start, goal = random_grid(seed)
    results = {name: find_route(grid, start, goal, name) for name in ALGORITHMS}
    cheapest = exact_costs(grid, start, grid.cost)[goal]
    shortest = exact_costs(grid, start, lambda cell: 1)[goal]

    for name, result in results.items():
        assert result.found == (cheapest < float("inf"))
        # No algorithm expands a cell twice (the A* heuristic is consistent);
        # exploring floods the believed maze again and again.
        if name != "Explore":
            assert len(set(result.expanded_cells)) == result.expanded
        if result.found:
            assert path_problem(grid, result.path, start, goal) is None
            assert path_cost(grid, result.path) == result.cost
    if cheapest < float("inf"):
        assert results["UCS"].cost == results["A*"].cost == cheapest
        assert results["Flood Fill"].cost == cheapest
        assert results["Explore"].cost >= cheapest
        assert results["BFS"].moves == shortest
        # A* never expands a cell with f(n) > C* (Sec. 3.5.3).
        best = exact_costs(grid, start, grid.cost)
        h = RouteProblem(grid, start, goal).h
        assert all(best[c] + h(c) <= cheapest for c in results["A*"].expanded_cells)


@pytest.mark.parametrize("costs", [(1, 5), (2, 3), (3, 2), (0.5, 4)])
def test_heuristic_is_consistent(costs):
    """h(n) <= c(n, a, n') + h(n') on every edge, and h(goal) = 0."""
    grid = GridMap(("S.~~A", ".#~#.", "..~.B"), *costs)
    for goal in grid.pickups.values():
        problem = RouteProblem(grid, grid.depot, goal)
        assert problem.h(goal) == 0
        for cell in component(list(grid.rows), grid.depot):
            for action in problem.actions(cell):
                after = problem.result(cell, action)
                step = problem.action_cost(cell, action, after)
                assert problem.h(cell) <= step + problem.h(after)


def test_depot_and_pickups_cost_one_minute():
    grid = GridMap(("S.~A",), normal_cost=2, slow_cost=7)
    assert [grid.cost((0, c)) for c in range(4)] == [1, 2, 7, 1]


@pytest.mark.parametrize("cell", [(-1, 0), (0, 5), (1, 1)])
def test_invalid_endpoints(cell):
    with pytest.raises(ValueError):
        find_route(EXAMPLE, cell, (0, 0))
    with pytest.raises(ValueError):
        find_route(EXAMPLE, (0, 0), cell)


@pytest.mark.parametrize(
    "rows", [(), ("",), ("S.", "."), ("S.S",), ("SAA",), ("S?",), ("S1",)]
)
def test_malformed_maps(rows):
    with pytest.raises(MapError):
        GridMap(rows)

"""Module 2: the solver and the scheduling formulation."""

import itertools
import random

import pytest

from experiments.instances import random_scenario
from warehouse.csp import CSP, METHODS, Status, ac3, solve
from warehouse.planner import make_plan
from warehouse.scenario import Scenario
from warehouse.scheduler import build_csp, build_domains, feasible_slots, schedule

EXAMPLE_TRIPS = {"A": 16, "B": 12, "C": 8, "D": 16}


def map_coloring(colors):
    """Australia, Fig. 5.1 of the textbook."""
    csp = CSP({x: colors for x in ("WA", "NT", "Q", "NSW", "V", "SA", "T")})
    borders = "SA-WA SA-NT SA-Q SA-NSW SA-V WA-NT NT-Q Q-NSW NSW-V"
    for pair in borders.split():
        csp.add_constraint(*pair.split("-"), lambda a, b: a != b)
    return csp


@pytest.mark.parametrize("method", METHODS)
def test_map_coloring(method):
    result = solve(map_coloring("rgb"), method)
    assert result.status is Status.FEASIBLE
    assert result.assignment["SA"] not in {
        result.assignment[x] for x in ("WA", "NT", "Q", "NSW", "V")
    }
    assert solve(map_coloring("rg"), method).status is Status.INFEASIBLE


def test_ac3_textbook_example():
    """Y = X^2 over the digits (Sec. 5.2.2)."""
    csp = CSP({"X": range(10), "Y": range(10)})
    csp.add_constraint("X", "Y", lambda x, y: y == x * x)
    domains = {x: list(values) for x, values in csp.domains.items()}
    assert ac3(csp, domains)
    assert domains == {"X": [0, 1, 2, 3], "Y": [0, 1, 4, 9]}


def test_ac3_detects_inconsistency():
    csp = CSP({"X": [1], "Y": [1]})
    csp.add_constraint("X", "Y", lambda x, y: x < y)
    assert not ac3(csp, {"X": [1], "Y": [1]})


@pytest.mark.parametrize("method", METHODS)
def test_timeout_is_not_infeasible(method):
    result = solve(map_coloring("rg"), method, time_limit=0)
    assert result.status is Status.TIMEOUT
    assert result.assignment is None


def test_timeout_interrupts_a_long_search():
    csp = CSP({i: range(12) for i in range(13)})  # 13 pigeons, 12 holes
    for i, j in itertools.combinations(range(13), 2):
        csp.add_constraint(i, j, lambda a, b: a != b)
    result = solve(csp, "BT", time_limit=0.1)
    assert result.status is Status.TIMEOUT
    assert 100 <= result.runtime_ms < 1000


def test_counters_on_a_hand_traced_search():
    """X, Y in {1, 2}, X < Y: tries X=1, then Y=1 (rejected), then Y=2."""
    csp = CSP({"X": [1, 2], "Y": [1, 2]})
    csp.add_constraint("X", "Y", lambda x, y: x < y)
    result = solve(csp, "BT")
    assert (result.calls, result.backtracks, result.checks) == (3, 0, 2)

    # Y in {1}: X=1 and X=2 are both assigned and retracted.
    csp = CSP({"X": [1, 2], "Y": [1]})
    csp.add_constraint("X", "Y", lambda x, y: x < y)
    result = solve(csp, "BT")
    assert (result.calls, result.backtracks, result.checks) == (3, 2, 2)
    result = solve(csp, "BT+MRV+FC")  # Y=1 wipes out X during inference
    assert (result.calls, result.backtracks) == (1, 1)


def brute_force(scenario, domains):
    """Oracle: try every combination and test the rules directly."""
    ids = [t.id for t in scenario.tasks]
    for values in itertools.product(*(domains[i] for i in ids)):
        chosen = dict(zip(ids, values))
        if len(set(values)) == len(values) and all(
            chosen[before][1] < chosen[t.id][1]
            for t in scenario.tasks
            for before in t.after
        ):
            return True
    return False


@pytest.mark.parametrize("seed", range(120))
def test_all_methods_against_brute_force(seed):
    rng = random.Random(seed)
    doc = random_scenario(
        rng, "test", rng.randint(2, 4), rng.randint(1, 3),
        rng.choice(("low", "medium", "high")),
    )  # fmt: skip
    doc["slots"] = doc["slots"][: rng.randint(2, 4)]
    n = len(doc["slots"])
    for robot in doc["robots"]:
        robot["available_slots"] = [s for s in robot["available_slots"] if s <= n]
    for task in doc["tasks"]:
        for key in ("latest_slot", "earliest_slot"):
            if key in task:
                task[key] = min(task[key], n)
    scenario = Scenario.from_dict(doc)
    plans = {m: make_plan(scenario, method=m) for m in METHODS}
    domains = plans["BT"].schedule.domains
    expected = Status.FEASIBLE if brute_force(scenario, domains) else Status.INFEASIBLE
    for plan in plans.values():
        assert plan.status is expected
        if expected is Status.FEASIBLE:
            assert all(check.ok for check in plan.checks)
        else:
            assert plan.schedule.reasons
    # MRV looks at legal values, so it meets the same dead ends as MRV+FC.
    assert (
        plans["BT+MRV"].schedule.csp.backtracks
        == plans["BT+MRV+FC"].schedule.csp.backtracks
    )


def test_example_domains(example):
    domains = build_domains(Scenario.from_dict(example), EXAMPLE_TRIPS)
    assert domains["A"] == [("R1", 1), ("R2", 1)]
    assert domains["B"] == [(r, s) for s in (1, 2, 3) for r in ("R1", "R2")]
    assert domains["C"] == [("R2", 1), ("R2", 2), ("R2", 3)]
    assert domains["D"] == [("R1", 1), ("R2", 1)]


def test_example_feasible_slots(example):
    slots = feasible_slots(Scenario.from_dict(example), EXAMPLE_TRIPS)
    assert slots == {"A": [1], "B": [2, 3], "C": [1, 2, 3], "D": [1]}


def test_precedence_means_a_strictly_later_slot(example):
    scenario = Scenario.from_dict(example)
    csp = build_csp(scenario, build_domains(scenario, EXAMPLE_TRIPS))
    assert not csp.compatible("A", ("R1", 1), "B", ("R2", 1))
    assert csp.compatible("A", ("R1", 1), "B", ("R2", 2))
    assert not csp.compatible("B", ("R2", 1), "A", ("R1", 1))


def test_precedence_cycle_is_explained(example):
    example["tasks"] = [
        {"id": "A", "pickup": "A", "after": ["B"]},
        {"id": "B", "pickup": "B", "after": ["C"]},
        {"id": "C", "pickup": "C", "after": ["A"]},
    ]
    example["slots"] = [20, 20, 20, 20]
    result = schedule(Scenario.from_dict(example), {"A": 1, "B": 1, "C": 1})
    assert result.status is Status.INFEASIBLE
    assert "cycle: " in result.reasons[0]
    order = result.reasons[0].split("cycle: ")[1].rstrip(".").split(" -> ")
    assert order[0] == order[-1] and len(order) == 4
    allowed = {("B", "A"), ("C", "B"), ("A", "C")}  # (earlier, later)
    assert set(zip(order, order[1:])) == allowed

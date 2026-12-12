"""Scenario input, the complete pipeline, validation, simulation and CLI."""

import json
import os
import subprocess
import sys

import pytest

from experiments.instances import CSP_FILE, SEARCH_FILE, search_instances
from warehouse.cli import main
from warehouse.csp import METHODS, Status
from warehouse.planner import make_plan
from warehouse.scenario import SCENARIO_DIR, Scenario, ScenarioError
from warehouse.simulation import Simulation
from warehouse.validator import validate


def plan_of(doc, **options):
    return make_plan(Scenario.from_dict(doc), **options)


# -- worked demonstration ------------------------------------------------------
def test_example_costs_and_timetable(example):
    plan = plan_of(example)
    costs = {t: (p.outward.cost, p.back.cost, p.cost) for t, p in plan.trips.items()}
    assert costs == {"A": (8, 8, 16), "B": (6, 6, 12), "C": (4, 4, 8), "D": (8, 8, 16)}
    assert plan.schedule.assignment == {
        "A": ("R1", 1),
        "B": ("R1", 2),
        "C": ("R2", 2),
        "D": ("R2", 1),
    }
    assert len(plan.checks) == 7 and all(check.ok for check in plan.checks)


def test_shorter_slot_is_infeasible_and_explained(example):
    example["slots"][0] = 15
    plan = plan_of(example)
    assert plan.status is Status.INFEASIBLE
    assert "Task A" in plan.schedule.reasons[0]
    assert "needs 16 min but the slot has 15 min" in plan.schedule.reasons[0]


def test_changed_map_changes_the_plan(example):
    example["map"][1] = "####."  # forces A through the slow aisle
    plan = plan_of(example)
    assert plan.trips["A"].cost == 24
    assert plan.status is Status.INFEASIBLE


def test_changed_availability_changes_the_plan(example):
    example["robots"][1]["available_slots"] = [1, 3]
    assert plan_of(example).schedule.assignment["C"] == ("R2", 3)
    example["robots"][0]["available_slots"] = [2, 3]
    assert plan_of(example).status is Status.INFEASIBLE


def test_unreachable_pickup(example):
    example["map"][3:] = [".####", "C..#D"]
    plan = plan_of(example)
    assert plan.status is Status.INFEASIBLE
    assert plan.schedule.reasons == ["Task D: pickup D cannot be reached."]


def test_timeout_differs_from_infeasible(example):
    plan = plan_of(example, time_limit=0)
    assert plan.status is Status.TIMEOUT
    assert plan.schedule.reasons == [] and plan.checks == []


def test_no_tasks_is_trivially_feasible(example):
    example["tasks"] = []
    plan = plan_of(example)
    assert plan.status is Status.FEASIBLE and plan.schedule.assignment == {}


@pytest.mark.parametrize("algorithm", ["BFS", "DFS", "Greedy"])
def test_scheduling_rejects_non_optimal_routes(example, algorithm):
    with pytest.raises(ValueError, match="minimum travel times"):
        plan_of(example, algorithm=algorithm)


@pytest.mark.parametrize("path", SCENARIO_DIR.glob("*.json"), ids=lambda p: p.stem)
def test_sample_scenarios_have_the_status_in_their_name(path):
    plan = make_plan(Scenario.load(path), time_limit=0.5)
    prefix = path.stem.split("_")[0]
    expected = {"infeasible": Status.INFEASIBLE, "timeout": Status.TIMEOUT}
    assert plan.status is expected.get(prefix, Status.FEASIBLE)


# -- input checks --------------------------------------------------------------
@pytest.mark.parametrize(
    "change, message",
    [
        (lambda d: d.pop("slots"), "no 'slots'"),
        (lambda d: d.update(extra=1), "unknown field 'extra'"),
        (lambda d: d.update(slots=[]), "At least one slot"),
        (lambda d: d.update(slots=[16, -1]), "positive number"),
        (lambda d: d.update(slots=[16, "abc"]), "positive number"),
        (lambda d: d.update(slots=[True]), "positive number"),
        (lambda d: d.update(costs={"slow": 0}), "positive number"),
        (lambda d: d.update(robots=[]), "At least one robot"),
        (lambda d: d["robots"].append({"id": "R1"}), "used twice"),
        (lambda d: d["robots"][0].update(available_slots=[4]), "no slot 4"),
        (lambda d: d["map"].__setitem__(0, "..~~A"), "no depot"),
        (lambda d: d["map"].__setitem__(0, "S.~~"), "Row 1 has"),
        (lambda d: d.update(map="S"), "list of strings"),
        (lambda d: d["tasks"][0].update(pickup="Z"), "not on the map"),
        (lambda d: d["tasks"][0].update(pickup=["A"]), "non-empty text"),
        (lambda d: d["tasks"][0].update(after=["A"]), "cannot follow itself"),
        (lambda d: d["tasks"][0].update(after=["X"]), "unknown predecessor"),
        (lambda d: d["tasks"][0].update(after="B"), "must be a list"),
        (lambda d: d["tasks"][0].update(latest_slot=9), "no slot 9"),
        (lambda d: d["tasks"][0].update(eligible_robots=["R9"]), "unknown robot"),
        (lambda d: d["tasks"][0].update(latest="1"), "unknown field"),
    ],
)
def test_malformed_scenarios(example, change, message):
    change(example)
    with pytest.raises(ScenarioError, match=message):
        Scenario.from_dict(example)


def test_contradictory_window_is_infeasible_not_an_error(example):
    example["tasks"][3].update(earliest_slot=3, latest_slot=1)
    assert plan_of(example).status is Status.INFEASIBLE


# -- validator -----------------------------------------------------------------
@pytest.mark.parametrize(
    "change, failing",
    [
        ({"C": None}, "All tasks assigned exactly once"),
        ({"C": ("R2", 1)}, "No robot assigned twice in a slot"),
        ({"C": ("R1", 3)}, "Robots available and eligible"),
        ({"D": ("R2", 3)}, "Time windows satisfied"),
        ({"B": ("R1", 1), "A": ("R2", 1), "D": ("R1", 2)}, "Precedence satisfied"),
        ({"D": ("R1", 2)}, "Round trips fit within slot durations"),
    ],
)
def test_validator_finds_each_kind_of_error(example, change, failing):
    plan = plan_of(example)
    routes = {t: (p.outward.path, p.back.path) for t, p in plan.trips.items()}
    assignment = {**plan.schedule.assignment, **change}
    assignment = {t: pair for t, pair in assignment.items() if pair}
    checks = {c.name: c.ok for c in validate(plan.scenario, routes, assignment)}
    assert not checks[failing]


def test_validator_checks_routes(example):
    plan = plan_of(example)
    routes = {t: (p.outward.path, p.back.path) for t, p in plan.trips.items()}
    routes["A"] = (((0, 0), (0, 4)), routes["A"][1])
    checks = {
        c.name: c.ok for c in validate(plan.scenario, routes, plan.schedule.assignment)
    }
    assert not checks["Routes valid on the map"]


# -- simulation ----------------------------------------------------------------
def test_simulated_trips_match_the_timetable(example):
    plan = plan_of(example)
    simulation = Simulation(plan)
    assert simulation.total == 44
    times = {t.task: (t.start, t.pickup_time, t.end) for t in simulation.trips}
    assert times == {"A": (0, 8, 16), "D": (0, 8, 16), "B": (16, 22, 28),
                     "C": (16, 20, 24)}  # fmt: skip


def test_robot_positions(example):
    simulation = Simulation(plan_of(example))
    r1, r2 = simulation.state_at(5.5)
    assert (r1.task, r1.phase, r1.position) == ("A", "outward", (2, 3.5))
    assert simulation.state_at(8)[0].position == (0, 4)
    assert simulation.state_at(8)[0].phase == "return"
    assert simulation.state_at(16)[0].task == "B"  # the next slot begins
    idle = simulation.state_at(30)[0]
    assert (idle.task, idle.phase, idle.position) == (None, "idle", (0, 0))


def test_slow_cells_take_longer_to_cross():
    doc = {
        "map": ["S~A"],
        "slots": [20],
        "robots": [{"id": "R1"}],
        "tasks": [{"id": "A", "pickup": "A"}],
    }
    simulation = Simulation(plan_of(doc))
    assert simulation.trips[0].arrivals == (0, 5, 6, 11, 12)
    assert simulation.state_at(2.5)[0].position == (0, 0.5)


# -- command line and experiments ------------------------------------------------
def test_cli(capsys):
    assert main(["plan"]) == 0
    assert "R1     A (16 min)       B (12 min)       Idle" in capsys.readouterr().out
    assert main(["plan", str(SCENARIO_DIR / "infeasible_conflict.json")]) == 1
    assert main(["plan", "--time-limit", "0"]) == 3
    assert main(["plan", "missing.json"]) == 2
    assert main(["route", "--goal", "A"]) == 0
    assert main(["route", "--goal", "1,1"]) == 2
    assert main(["demo"]) == 0


def test_results_do_not_depend_on_the_process():
    """Python hashes text differently in every process; nothing may rely on it."""
    code = """
import json
from experiments.instances import CSP_FILE
from warehouse.csp import METHODS
from warehouse.planner import make_plan
from warehouse.scenario import Scenario
for item in json.loads(CSP_FILE.read_text())[:40]:
    for method in METHODS:
        csp = make_plan(Scenario.from_dict(item["scenario"]), method=method)
        csp = csp.schedule.csp
        print(csp.assignment, csp.calls, csp.backtracks, csp.checks)
"""
    outputs = {
        subprocess.run(
            [sys.executable, "-c", code],
            env={**os.environ, "PYTHONHASHSEED": seed},
            capture_output=True,
            text=True,
            check=True,
            cwd=SCENARIO_DIR.parent.parent,
        ).stdout
        for seed in ("1", "2", "3")
    }
    assert len(outputs) == 1 and len(outputs.pop().splitlines()) == 40 * len(METHODS)


def test_stored_search_instances_are_reproducible():
    stored = json.loads(SEARCH_FILE.read_text(encoding="utf-8"))
    assert json.loads(json.dumps(search_instances())) == stored


def test_stored_csp_instances_have_the_expected_status():
    stored = json.loads(CSP_FILE.read_text(encoding="utf-8"))
    for item in stored:
        plan = plan_of(item["scenario"], method="BT+MRV+MAC")
        assert plan.status.value == item["expected"]

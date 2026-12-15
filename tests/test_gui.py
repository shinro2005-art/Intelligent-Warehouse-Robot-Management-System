"""Smoke tests of the window; skipped where no display is available."""

import time
import tkinter as tk
from tkinter import messagebox

import pytest

from warehouse.csp import Status
from warehouse.gui import App
from warehouse.scenario import DEFAULT_SCENARIO


@pytest.fixture(scope="module")
def window():
    """One window for all tests: opening many in a row is unreliable in Tcl."""
    try:
        window = App()
    except tk.TclError as error:
        pytest.skip(f"no display: {error}")
    yield window
    window.destroy()


@pytest.fixture
def app(window, monkeypatch):
    def fail(title, message):
        raise AssertionError(f"{title}: {message}")

    monkeypatch.setattr(messagebox, "showerror", fail)
    wait(window)
    window.algorithm.set("A*")
    window.tool.set("off")
    window.load(DEFAULT_SCENARIO)
    wait(window)
    return window


def wait(app):
    end = time.monotonic() + 10
    app.update()
    while app.busy:
        assert time.monotonic() < end, "the planner did not finish"
        app.update()
        time.sleep(0.005)
    app.update()


def test_demonstration_sequence(app):
    assert app.plan.status is Status.FEASIBLE and not app.stale

    app.inputs.slot_texts[0].set("15")
    assert app.stale and app.simulation is None
    app.recompute()
    wait(app)
    assert app.plan.status is Status.INFEASIBLE and not app.stale

    app.inputs.slot_texts[0].set("16")
    app.inputs.availability["R2", 2].set(False)
    app.inputs._set_available(app.doc["robots"][1])
    app.recompute()
    wait(app)
    assert app.plan.schedule.assignment["C"] == ("R2", 3)


def test_map_editing(app):
    app.tool.set("#")
    app.paint((0, 0), dragging=False)  # the depot is protected
    app.paint((0, 4), dragging=True)  # so are labels while dragging
    assert app.doc["map"][0] == "S.~~A"
    app.paint((1, 0), dragging=False)
    assert app.doc["map"][1] == "####." and app.stale
    app.tool.set("S")
    app.paint((4, 2), dragging=False)
    assert app.doc["map"][0][0] == "." and app.doc["map"][4] == "C.S.D"
    app.tool.set("pickup")
    app.paint((0, 0), dragging=False)
    assert app.doc["map"][0][0] == "E"
    app.recompute()
    wait(app)
    assert app.plan.scenario.grid.depot == (4, 2)


def test_playback_and_route_view(app):
    app.show_minute(5.5)
    assert "R1: task A, outward" in app.route_text.cget("text")
    app.show_minute(1000)
    assert app.minute == app.simulation.total
    app.algorithm.set("BFS")
    app.view_route()
    assert "No attachment: 12 min one way" in app.route_text.cget("text")
    app.toggle_play()
    app.update()
    assert app.playing
    app.toggle_play()
    assert not app.playing


def test_task_form_and_resources(app):
    for key, value in {"id": "E", "pickup": "B", "eligible_robots": "R1, R2",
                       "earliest_slot": "2", "after": "A"}.items():  # fmt: skip
        app.inputs.fields[key].set(value)
    app.inputs.save_task()
    assert app.doc["tasks"][-1] == {
        "id": "E",
        "pickup": "B",
        "eligible_robots": ["R1", "R2"],
        "earliest_slot": 2,
        "after": ["A"],
    }
    app.inputs.delete_task()
    assert len(app.doc["tasks"]) == 4
    app.inputs.add_slot()
    app.inputs.add_robot()
    app.recompute()
    wait(app)
    assert len(app.plan.scenario.slots) == 4
    assert [r.id for r in app.plan.scenario.robots] == ["R1", "R2", "R3"]
    app.inputs.remove_slot()
    app.inputs.remove_robot()
    app.compare()
    wait(app)
    assert len(app.method_table.get_children()) == 4


def test_edit_during_planning_marks_the_result_as_outdated(app):
    app.recompute()
    app.inputs.slot_texts[0].set("15")
    wait(app)
    assert app.stale and app.simulation is None


def test_walls_weights_and_movement(app):
    app.tool.set("wall")
    app.paint((0, 0), dragging=False, offset=(0.5, 0.95))  # right edge of S
    assert app.doc["walls"] == [[0, 0, 0, 1]] and app.stale
    app.paint((0, 1), dragging=True, offset=(0.95, 0.5))  # dragging adds more
    assert app.doc["walls"] == [[0, 0, 0, 1], [0, 1, 1, 1]]
    app.paint((0, 0), dragging=False, offset=(0.5, 0.95))  # a click removes
    app.paint((0, 1), dragging=True, offset=(0.95, 0.5))  # and so does the drag
    assert "walls" not in app.doc
    app.paint((0, 0), dragging=False, offset=(0.05, 0.5))  # outer border
    assert "walls" not in app.doc

    app.tool.set("weight")
    app.weight.set("2.5")
    app.paint((1, 4), dragging=False)
    assert app.doc["weights"][1][4] == 2.5
    app.paint((1, 1), dragging=False)  # an obstacle keeps no weight
    assert app.doc["weights"][1][1] is None

    app.diagonal.set(True)
    app.kit_box.set("Jet thrust")
    app._set_movement()
    assert app.doc["movement"] == {"diagonal": True, "attachment": "jet"}
    app.recompute()
    wait(app)
    assert app.plan.scenario.attachment == "jet" and app.plan.scenario.diagonal
    assert app.route.attachment == "jet"
    assert len(app.route_table.get_children()) == 8  # 7 algorithms + shortest
    assert len(app.kit_table.get_children()) == 4


def test_random_maze_and_red_comet(app):
    app.new_maze(size=8, seed="3", pickups=3, zones=True)
    wait(app)
    assert app.doc["walls"] and app.plan.status is Status.FEASIBLE
    app.load(DEFAULT_SCENARIO.parent / "red_comet.json")
    wait(app)
    app.select_task("A")
    assert app.race.longer_but_faster
    assert "Red Comet" in app.route_text.cget("text")
    app.show_shortest.set(True)
    app.draw_overlay()

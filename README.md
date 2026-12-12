# Intelligent Warehouse Robot Management System

[Tiếng Việt](README.vi.md)

A Python simulator that plans routes for warehouse robots with AI search and
schedules their pickup tasks as a constraint satisfaction problem (CSP).

![Simulator window](docs/images/simulator.png)

- **Path planning:** BFS, DFS, UCS, Greedy Best-First Search and A* on a grid
  map with obstacles and slow cells.
- **Task scheduling:** Backtracking, Backtracking + MRV, Backtracking + MRV +
  Forward Checking, and the optional MAC with AC-3.
- **Integration:** the scheduler uses the round-trip times that the path
  planner computes. No travel time or timetable is hard-coded.
- **Three outcomes:** a feasible timetable, *proved* infeasibility with the
  reasons, or a timeout.
- **Simulation:** edit the map, slots, robots or tasks, recompute the plan and
  play back every round trip.

All search and CSP algorithms are implemented in this repository.

## Requirements

Python 3.10 or newer with Tkinter, which the standard Windows and macOS
installers include. On Debian or Ubuntu, install it with
`sudo apt install python3-tk`.

The application uses only the standard library. The tests need `pytest` and the
charts need `matplotlib`:

```
python -m pip install -r requirements.txt
```

## Quick start

Run these commands in the project folder.

| Command | Purpose |
| --- | --- |
| `python -m warehouse` | Open the simulator window |
| `python -m warehouse demo` | Run the live demonstration sequence as text |
| `python -m warehouse plan` | Plan the worked example |
| `python -m warehouse plan data/scenarios/warehouse_large.json` | Plan another scenario |
| `python -m warehouse route --goal A` | Compare the five algorithms on one route |
| `python -m pytest` | Run all tests |

Expected timetable of the worked example:

```
Robot  Slot 1 (16 min)  Slot 2 (12 min)  Slot 3 (16 min)
-----  ---------------  ---------------  ---------------
R1     A (16 min)       B (12 min)       Idle
R2     D (16 min)       C (8 min)        Idle
```

## Repeating the experiments

```
python -m experiments.run_search
python -m experiments.run_csp
python -m experiments.charts
```

The first command takes a few seconds and the second about a minute. They read
the stored inputs in `data/experiments/` and write to `results/`. Node, call and
backtrack counts are reproduced exactly, except for runs that hit the time
limit. Times depend on the computer.

`python -m experiments.instances` regenerates the stored inputs from fixed seeds.

## Project structure

```
warehouse/      the application
  grid.py         map, cell costs
  search.py       Module 1: the five search algorithms
  csp.py          generic CSP solver: backtracking, MRV, FC, MAC, AC-3
  scheduler.py    Module 2: scheduling formulated as a CSP
  planner.py      integration of both modules
  validator.py    independent check of every plan
  simulation.py   robot positions over time
  scenario.py     JSON input and its validation
  gui.py, gui_views.py, cli.py   user interfaces
experiments/    instance generator, both experiments, charts
data/           sample scenarios and stored experiment inputs
results/        measured results, summaries and charts
tests/          automated tests
docs/           documentation
```

## Documentation

| Document | English | Tiếng Việt |
| --- | --- | --- |
| Overview | README.md | [README.vi.md](README.vi.md) |
| Requirements specification | [SRS.md](docs/SRS.md) | [SRS.vi.md](docs/SRS.vi.md) |
| Design | [DESIGN.md](docs/DESIGN.md) | [DESIGN.vi.md](docs/DESIGN.vi.md) |
| Report: formulation, pseudocode, results, analysis | [REPORT.md](docs/REPORT.md) | [REPORT.vi.md](docs/REPORT.vi.md) |
| User guide and demonstration script | [USER_GUIDE.md](docs/USER_GUIDE.md) | [USER_GUIDE.vi.md](docs/USER_GUIDE.vi.md) |

## Scope

Pickup and unloading take no time, and movement times are deterministic.
Collision avoidance between robots, control of physical robots and globally
optimal schedules are outside the scope, as in the project brief.

## Reference

Russell, S. J., & Norvig, P. (2022). *Artificial Intelligence: A Modern
Approach* (4th ed., Global Edition). Pearson. Chapters 3 and 5.

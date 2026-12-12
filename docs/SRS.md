# Software Requirements Specification

[Tiếng Việt](SRS.vi.md)

## 1. Introduction

### 1.1 Purpose

This document states what the Intelligent Warehouse Robot Management System must
do. It is based on the course project brief "Intelligent Warehouse Robot
Management System: Path planning and task scheduling using AI search
algorithms". Each requirement has an identifier and a test.

### 1.2 Product scope

A logistics company uses mobile robots to collect goods. Each robot starts at a
central depot, travels to one pickup location and returns. The product is a
simulator that finds routes, calculates round-trip times, and assigns every
pickup task to a robot and a time slot, or reports that this is impossible.

Outside the scope: multi-robot collision avoidance, control of physical robots,
globally optimal schedules, and pickup or unloading times.

### 1.3 Definitions

| Term | Meaning |
| --- | --- |
| Cell | One square of the map, written as (row, column), counted from 0 |
| Depot | Start and end of every trip, shown as `S` |
| Pickup | Labelled location where goods are collected |
| Slow cell | Narrow or congested cell that takes longer to enter |
| Task | One round trip depot → pickup → depot |
| Slot | Work period with a fixed duration; slots run one after the other |
| Time window | The slots in which a task may run |
| Precedence | Rule that a task runs in a later slot than another task |
| Feasible | A timetable that satisfies all constraints exists and was found |
| Infeasible | Complete search proved that no such timetable exists |
| Timeout | The search was stopped early; nothing is proved |

### 1.4 Reference

Russell, S. J., & Norvig, P. (2022). *Artificial Intelligence: A Modern
Approach* (4th ed., Global Edition). Pearson. Chapters 3 and 5.

## 2. Overall description

### 2.1 Users

| User | Need |
| --- | --- |
| Warehouse manager | Enter the map, tasks and robots; see whether all tasks can be done; change the input and recalculate |
| Student or teacher | Compare the algorithms, repeat the experiments, follow the demonstration |

### 2.2 Information flow

```
Input                →  Path planner         →  CSP scheduler     →  Simulator
map, robots, tasks      A* round-trip costs     robot + time slot    routes + timetable
```

Routes and scheduling domains are recomputed when the input changes.

### 2.3 Assumptions

- Movement times are deterministic.
- Robots are equally fast, and any number of robots may use a cell at once.
- A robot performs at most one task per slot and waits at the depot afterwards.

## 3. Functional requirements

### 3.1 Input

| ID | Requirement |
| --- | --- |
| FR-01 | The system reads a scenario (map, costs, slots, robots, tasks) from a JSON file and can save it. |
| FR-02 | The system accepts rectangular maps of any size with normal cells, slow cells, obstacles, one depot and labelled pickups. |
| FR-03 | Entering a normal cell takes 1 minute and a slow cell 5 minutes by default. Both values can be changed. Depot and pickup cells always take 1 minute. |
| FR-04 | Each task can have eligible robots, allowed slots, an earliest slot, a latest slot and predecessors. Each robot has a list of slots in which it is available. |
| FR-05 | Malformed input is rejected with a message that names the problem. Contradictory requirements are not input errors; they lead to "infeasible". |

### 3.2 Path planning (Module 1)

| ID | Requirement |
| --- | --- |
| FR-06 | Robots move one cell up, down, left or right. They never enter obstacles or leave the map. |
| FR-07 | The system implements BFS, DFS, UCS, Greedy Best-First Search and A*. States, actions, successors, goal test and path cost are derived from the grid. |
| FR-08 | A* and Greedy use the Manhattan distance times the minimum cost per move. |
| FR-09 | The output is a route or "no path", the number of moves, the total travel time, the number of expanded nodes and the runtime. |
| FR-10 | All algorithms handle start = goal (0 moves, cost 0), unreachable goals and weighted terrain. |
| FR-11 | UCS and A* return the same, optimal cost. BFS returns a route with the fewest moves. |

### 3.3 Task scheduling (Module 2)

| ID | Requirement |
| --- | --- |
| FR-12 | Scheduling is formulated as a finite-domain CSP: one variable per task, with (robot, slot) pairs as values. |
| FR-13 | Unary constraints remove pairs in which the robot is not eligible or not available, the slot is outside the time window, or the round trip does not fit. |
| FR-14 | Binary constraints ensure that two tasks never share a (robot, slot) pair and that precedence holds. |
| FR-15 | The system implements Backtracking, Backtracking + MRV and Backtracking + MRV + Forward Checking. MAC with AC-3 is optional and is included. |
| FR-16 | The output contains the robot, slot and duration of every task. |
| FR-17 | The status is FEASIBLE, INFEASIBLE or TIMEOUT. INFEASIBLE is reported only after a complete search or an empty domain. |
| FR-18 | For INFEASIBLE, the system explains which tasks fit no slot and why, or states that the tasks conflict jointly. |
| FR-19 | The solver reports recursive calls, backtracks and runtime. |

### 3.4 Integration and simulation

| ID | Requirement |
| --- | --- |
| FR-20 | The scheduler uses the round-trip costs of the path planner. The outward and return trips are searched separately, with a cost-optimal algorithm. |
| FR-21 | Every timetable is checked by code that is independent of the solver. |
| FR-22 | The user can change the map, slots, robots and tasks in the window and recompute. Until then, the old timetable is marked as outdated. |
| FR-23 | The simulator shows each round trip on the map in its assigned slot, with playback and a time slider. |
| FR-24 | The window compares the five search algorithms on the selected route and the CSP methods on the current input. |
| FR-25 | Planning, route comparison and the demonstration are also available on the command line. |

### 3.5 Experiments

| ID | Requirement |
| --- | --- |
| FR-26 | Experiment 1 compares the five algorithms on identical 10 × 10, 20 × 20 and 50 × 50 maps with uniform and weighted costs, different obstacle densities and unreachable goals. |
| FR-27 | Experiment 2 compares the CSP methods on identical feasible and infeasible instances with increasing numbers of tasks, robots and constraints. |
| FR-28 | The inputs are stored in the project and can be regenerated from fixed seeds. |

## 4. Non-functional requirements

| ID | Requirement |
| --- | --- |
| NFR-01 | The application runs on Python 3.10 or newer without additional packages. |
| NFR-02 | The search and CSP algorithms are implemented in the project, not taken from a library. |
| NFR-03 | The window stays responsive while the scheduler runs. |
| NFR-04 | All algorithms use the same expansion-count and timing conventions. Drawing is not included in measured times. |
| NFR-05 | The same input always gives the same routes, timetable and counters, unless the time limit stops the search. |
| NFR-06 | Infeasible, timeout and feasible are distinguished by text, not only by color. |

## 5. Input format

```json
{
  "name": "Worked example",
  "map": ["S.~~A", ".###.", "....B", ".###.", "C...D"],
  "costs": {"normal": 1, "slow": 5},
  "slots": [16, 12, 16],
  "robots": [
    {"id": "R1", "available_slots": [1, 2, 3]},
    {"id": "R2"}
  ],
  "tasks": [
    {"id": "A", "pickup": "A", "allowed_slots": [1]},
    {"id": "B", "pickup": "B", "after": ["A"]},
    {"id": "C", "pickup": "C", "eligible_robots": ["R2"]},
    {"id": "D", "pickup": "D", "latest_slot": 2}
  ]
}
```

| Field | Meaning |
| --- | --- |
| `name`, `description` | Optional texts |
| `map` | Rows of equal length: `S` depot, `.` normal, `~` slow, `#` obstacle, any other letter (A-Z, a-z) = pickup |
| `costs` | Optional; minutes to enter a normal and a slow cell |
| `slots` | Duration of each slot in minutes; slots are numbered from 1 |
| `robots[].available_slots` | Optional; default: all slots |
| `tasks[].pickup` | Label on the map; several tasks may use the same pickup |
| `tasks[].eligible_robots` | Optional; default: all robots |
| `tasks[].allowed_slots`, `earliest_slot`, `latest_slot` | Optional; a slot must satisfy all that are given |
| `tasks[].after` | Optional; tasks that must run in an earlier slot |

## 6. Acceptance tests

| Test from the brief | Requirements | Automated test |
| --- | --- | --- |
| BFS reaches A in 4 moves and 12 minutes; A* in 8 moves and 8 minutes | FR-03, 06, 07, 09 | `test_search.py::test_worked_example` |
| start = goal | FR-10 | `test_search.py::test_start_equals_goal` |
| Unreachable destination | FR-10, 18 | `test_unreachable_goal`, `test_unreachable_pickup` |
| UCS and A* return the same optimal cost on many maps | FR-08, 11 | `test_against_oracles_on_random_maps`, `test_heuristic_is_consistent` |
| Costs and timetable of the worked demonstration | FR-12 to 16, 20 | `test_example_costs_and_timetable`, `test_example_feasible_slots` |
| All methods agree with exhaustive enumeration | FR-15, 17 | `test_csp.py::test_all_methods_against_brute_force` |
| Slot 1 cut to 15 minutes is infeasible because of Task A | FR-17, 18 | `test_shorter_slot_is_infeasible_and_explained` |
| Changed map or availability changes the plan | FR-22 | `test_changed_map_changes_the_plan`, `test_changed_availability_changes_the_plan`, `test_gui.py` |
| Timeout differs from infeasible | FR-17 | `test_timeout_is_not_infeasible`, `test_timeout_differs_from_infeasible` |
| Malformed input is rejected | FR-05 | `test_malformed_scenarios`, `test_malformed_maps` |
| The validator finds each kind of error | FR-21 | `test_validator_finds_each_kind_of_error` |
| Each trip is simulated in its slot | FR-23 | `test_simulated_trips_match_the_timetable`, `test_robot_positions` |
| Experiment inputs are reproducible | FR-28 | `test_stored_search_instances_are_reproducible`, `test_stored_csp_instances_have_the_expected_status` |

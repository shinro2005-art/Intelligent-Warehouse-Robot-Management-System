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
| Wall | Thin wall on the edge between two neighbouring cells, as in a Micromouse maze |
| Weight | Difficulty of a cell's floor: minutes the robot without attachment needs to enter it |
| Attachment | Equipment fitted to a robot (wheels, tracks, flight unit, jet) that changes its speed |
| Heading | Direction of the robot's last move; matters when turning takes time |
| Red Comet effect | The fastest route is longer than the shortest one (Micromouse contest 2017) |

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
| FR-06 | Robots move one cell up, down, left or right. They never enter obstacles, cross walls or leave the map. Diagonal moves: FR-32. |
| FR-07 | The system implements BFS, DFS, UCS, Greedy Best-First Search and A* (Flood Fill and Explore: FR-35, 36). States, actions, successors, goal test and path cost are derived from the grid. |
| FR-08 | A* and Greedy use the Manhattan distance (octile distance with diagonal moves) times the minimum cost per move. |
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
| FR-24 | The window compares the seven search algorithms on the selected route and the CSP methods on the current input. |
| FR-25 | Planning, route comparison and the demonstration are also available on the command line. |

### 3.5 Experiments

| ID | Requirement |
| --- | --- |
| FR-26 | Experiment 1 compares the five algorithms on identical 10 × 10, 20 × 20 and 50 × 50 maps with uniform and weighted costs, different obstacle densities and unreachable goals. |
| FR-27 | Experiment 2 compares the CSP methods on identical feasible and infeasible instances with increasing numbers of tasks, robots and constraints. |
| FR-28 | The inputs are stored in the project and can be regenerated from fixed seeds. |

### 3.6 Micromouse extension

| ID | Requirement |
| --- | --- |
| FR-29 | A map can have thin walls between neighbouring cells in addition to obstacle cells. Both can be switched on and off in the window. |
| FR-30 | Every cell can have its own positive weight instead of the fixed normal and slow costs. |
| FR-31 | Pickups can be placed on any free cell. A generator creates random mazes (size, seed, openness, obstacles, weight range, floor zones, pickups, robots, slots). |
| FR-32 | Robots can optionally move diagonally. A diagonal move is allowed only if it touches no wall and no obstacle (no corner cutting). |
| FR-33 | Five attachments are available: none, racing wheels, crawler tracks, flight unit and jet thrust. Each has its own speed, floor sensitivity, turning time and setup time. Without attachment the cost model of FR-03 holds exactly. |
| FR-34 | When turning takes time, the heading is part of the search state, and every optimal algorithm returns the fastest route including turns. |
| FR-35 | Flood Fill computes the cost-to-go of every state from the goal and follows it from the start. It is optimal. |
| FR-36 | Explore runs a flood fill in a maze whose walls and obstacles are unknown until the robot is next to them, and returns the walk it drove. |
| FR-37 | For any route, the system compares the shortest route (minimum distance) with the fastest one and reports whether the fastest is longer (Red Comet effect). |
| FR-38 | The planner can use one attachment for all trips or choose the fastest attachment for every trip, and reports the round trip with each attachment. |
| FR-39 | The validator also checks walls, the diagonal rule and the travel time of the chosen attachment. |
| FR-40 | Experiment 3 compares the seven algorithms, the attachments in different environments, the effect of diagonal moves and the frequency of the Red Comet effect on stored mazes. |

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
| `walls` | Optional; list of `[row, column, row, column]`, the two cells on either side of a wall |
| `maze` | Instead of `map` and `walls`: the map drawn as an ASCII maze (see below) |
| `weights` | Optional; one row of numbers per map row. `null` keeps the cost of the symbol; values at obstacles are ignored |
| `movement.diagonal` | Optional, default `false`; allow diagonal moves |
| `movement.attachment` | Optional, default `basic`; `auto` or one of `basic`, `wheels`, `tracks`, `drone`, `jet` |

An ASCII maze has 2 × rows + 1 lines of 4 × columns + 1 characters. Each cell
is three characters wide with its symbol in the middle (a blank is a normal
cell); `|` between two cells and `---` below a cell are walls:

```
+---+---+---+
| S     | A |
+   +---+   +
|     ~ | B |
+---+---+---+
```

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
| Walls, weights, ASCII mazes | FR-29, 30 | `test_maze.py::test_walls_block_moves_but_not_the_other_way_round`, `test_ascii_maze_round_trip`, `test_weights_replace_the_symbol_costs` |
| Generated mazes are connected and reproducible | FR-31 | `test_generated_mazes`, `test_stored_sample_scenarios_are_reproducible` |
| No corner cutting | FR-32 | `test_diagonal_moves_never_cut_a_corner` |
| Optimal with turns, diagonals and attachments | FR-33 to 35 | `test_against_the_oracle_with_walls_turns_and_diagonals`, `test_heuristic_is_consistent_with_turns_and_diagonals` |
| Exploring an unknown maze | FR-36 | `test_exploring_drives_into_dead_ends_the_flood_fill_avoids` |
| Red Comet maze | FR-37 | `test_red_comet_maze`, `test_cli_race_and_maze` |
| Fastest attachment per trip | FR-38 | `test_auto_picks_the_fastest_attachment_per_trip`, `test_every_attachment_wins_somewhere` |
| Validation of walls, corners and times | FR-39 | `test_validator_checks_walls_corners_and_attachment_times` |

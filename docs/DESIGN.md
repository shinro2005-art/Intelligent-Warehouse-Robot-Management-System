# Design

[Tiếng Việt](DESIGN.vi.md)

This document explains how the code is organized and why. The formulation and
the pseudocode of the algorithms are in the [report](REPORT.md).

## 1. Modules

Each module only uses modules above it in this table.

| Module | Responsibility |
| --- | --- |
| `grid.py` | `GridMap`: cells, weights, walls, depot, pickups, allowed moves; ASCII mazes. Rejects malformed maps. |
| `motion.py` | Attachments, turning and diagonal moves: the time of every move |
| `search.py` | `RouteProblem` (the search problem), the five algorithms, Flood Fill, Explore, `find_route` |
| `racing.py` | Shortest versus fastest route, fastest attachment |
| `csp.py` | `CSP`, `solve`, `ac3`. Knows nothing about robots. |
| `scenario.py` | `Scenario`, `Robot`, `Task`; reads and checks JSON |
| `scheduler.py` | Builds domains and constraints, calls `solve`, explains infeasibility |
| `validator.py` | Checks a finished plan from scratch |
| `planner.py` | `make_plan`: routes → scheduling → validation |
| `simulation.py` | Robot positions at a given minute |
| `maze.py` | Random maze generator and the Red Comet maze |
| `cli.py`, `gui.py`, `gui_views.py` | User interfaces without planning logic |

```
JSON ─> Scenario ─> make_plan ──> find_route (A*, outward and return)
                        │               │ round-trip minutes
                        │               v
                        ├─────────> schedule ─> build_domains ─> build_csp ─> solve
                        │               │ timetable
                        │               v
                        ├─────────> validate
                        v
                      Plan ─> Simulation ─> window or text output
```

## 2. Main decisions

### Only optimal algorithms may feed the scheduler

`make_plan` accepts A*, UCS and Flood Fill only. With a BFS route, Task A would
take 24 minutes instead of 16 and the example would be reported as infeasible.
That would not be a proof, because a faster route exists. The other algorithms
are available in the route view and in Experiments 1 and 3. Explore is not
optimal either: it drives into dead ends it could not see.

### Outward and return trips are searched separately

The cost of a step depends on the cell that is entered, so a route and its
reverse differ in cost by `cost(depot) - cost(pickup)`. Both cells cost 1 minute
here and the two directions are always equal. The return trip is still computed,
so the result does not depend on this property.

### Walls are edges, obstacles are cells

A Micromouse maze has thin walls between cells, which a cell symbol cannot
express. `GridMap.walls` is a set of cell pairs, and `GridMap.step` is the only
place that decides whether a move is allowed. Obstacle cells remain, so both
kinds of blocking can be combined and switched on and off.

In JSON a map with walls can be given as a list (`"walls": [[r, c, r, c], ...]`)
or drawn as an ASCII maze (`"maze"`). Files are saved as ASCII mazes because
they can be read and edited in any text editor.

### Diagonal moves never cut a corner

A diagonal move is allowed only when both cells beside it are free and none of
the four edges around the shared corner is a wall. The robot then crosses an
open 2 × 2 block and cannot touch a wall or an obstacle. A real Micromouse also
runs diagonally through staircase corridors; that needs a geometry finer than
cells and is left out. The rule is checked again, independently, by the
validator.

### One cost model, many attachments

`motion.py` computes the time of a move as `turn time + length × weight ^ floor
/ speed`, plus a setup time once per route. The basic attachment (speed 1,
floor 1, no turn or setup time) gives exactly the cost model of the brief, so
the worked example and Experiments 1 and 2 are unchanged. The values of the
other attachments are assumptions chosen so that each of them wins in some
environment (Experiment 3).

### The heading is part of the state only when turning costs time

With a turning time, the cost of a move depends on the previous move, so the
state is (cell, heading). Without one, the heading is always "none" and the
state space is the cells again, with the same expansion counts as before. The
first move of a route is free: the robot is assumed to start facing it.

### Flood fill floods everything; Explore floods what it believes

Flood Fill computes the cost-to-go of every state, backwards from the goal,
with a uniform-cost search on the predecessors of each state. With unit costs
this is the classic Micromouse flood. It is optimal and its values answer any
start cell, but it expands the whole maze.

Explore assumes all unseen passages are open and knows the floor weights and
the positions of the stations. In every cell it senses the walls of the cell
and its four neighbours and the obstacles among its eight neighbours, which is
exactly what is needed to decide its own next move. It floods its belief again
only when something it sees makes a value outdated, and then moves to a
neighbour that is downhill, preferring the one that needs the least turning.
Optimism guarantees that it reaches the goal whenever the goal is reachable.

### The fastest attachment is chosen per trip

With `"attachment": "auto"` the planner computes the round trip with every
attachment and keeps the quickest one; the other times are kept for display.
A robot keeps its attachment for the whole round trip and changes it at the
depot, and there are enough attachments for all robots.

### Unary constraints are applied before the search

`build_domains` removes every (robot, slot) pair that violates a unary
constraint (node consistency, Sec. 5.2.1). All solving methods start from the
same domains. If a domain is empty, the problem is infeasible without any
search, and the solver reports 0 calls.

The "Feasible slots" column also takes precedence into account, as in the brief.
It is for display only. The solvers do not receive this extra pruning, because
it would hide the differences that Experiment 2 measures.

### Infeasible and timeout are different results

`solve` returns INFEASIBLE only when the recursion has returned from the root.
When the time limit passes, an internal exception leaves the recursion and the
status is TIMEOUT. The time is checked at every recursive call and every value.

### Independent validation

`validator.py` does not use the solver, the CSP constraints or the costs
reported by the search. It recomputes the cost of every route from the map and
checks every rule again. An error in the search or the solver would appear as a
failed check in the window.

### Same conventions for all search algorithms

- The goal test is applied when a node leaves the frontier. The textbook allows
  an earlier test for BFS (Fig. 3.9). It is not used here, so that expansion
  counts can be compared.
- A node counts as expanded when its successors are generated. The goal node is
  not counted.
- Successors are generated in the order up, down, left, right, then, with
  diagonal moves, up-left, up-right, down-left, down-right.
- Expansions count states. With a turning time a cell can be expanded once per
  heading, up to eight times.
- Equal priorities are resolved first in, first out. A* first prefers the
  smaller h.
- UCS and A* put a state on the frontier again when a cheaper path to it is
  found (Fig. 3.7). Greedy does not: a cheaper path does not change h, and
  reopening could expand a cell many times.

### Deterministic timetables

Tasks are taken in input order, and values are ordered by slot and then by
robot. MRV resolves ties in input order. The same input therefore always gives
the same timetable.

### Simulation time

Every move takes the time given by `motion.py`; with the basic attachment,
entering a cell of cost c takes c minutes. A robot stands still while it turns
or takes off; `leg_times` gives the minute it leaves and the minute it reaches
every cell. Each slot starts when the previous one
ends, and a robot that returns early waits at the depot.

## 3. The window

The window edits a JSON document. *Recompute plan* validates this document and
plans from scratch, so the window and the command line always give the same
result. Every edit increases a revision number and marks the timetable as
outdated. The planner runs in a background thread. If the input changes
meanwhile, the revision numbers differ and the result is shown as outdated.

The route view runs all seven algorithms and the shortest-route search
immediately after every change, because a single search takes only
milliseconds on mazes of the size used here. With *Auto* it first runs A* with
every attachment to choose the one the planner would use. While editing, walls
are kept as a list in the document; saving converts them into an ASCII maze.

## 4. Complexity

| Part | Worst case |
| --- | --- |
| BFS, DFS | O(V + E) time and O(V) memory on a grid, where E ≤ 4V |
| UCS, Greedy, A* | O(E log V) time with a binary heap; the A* heuristic is consistent, so no state is expanded twice |
| States | V = number of free cells, or up to 9 × that number with a turning time; E ≤ 8V with diagonal moves |
| Flood Fill | O(E log V): a full uniform-cost search, independent of the start |
| Explore | One flood per re-plan, at most one re-plan per new wall or obstacle seen |
| Backtracking | O(dⁿ) for n tasks with at most d (robot, slot) pairs |
| Forward checking | O(n · d) checks per assignment |
| AC-3 | O(c · d³) for c binary constraints |

## 5. Tests

| File | Content |
| --- | --- |
| `test_search.py` | Acceptance tests; comparison with an independent Bellman-Ford calculation on 150 random maps; consistency of the heuristic |
| `test_csp.py` | Textbook examples (map coloring, Y = X²); hand-traced counters; comparison with exhaustive enumeration on 120 random instances |
| `test_integration.py` | Worked demonstration, input errors, validator, simulation, command line, stored experiment inputs |
| `test_maze.py` | Walls, weights, diagonal rule, attachments; comparison with an independent Dijkstra over (cell, heading) on 60 random maps with walls; heuristic consistency with turns and diagonals; Explore; Red Comet maze; generator; ASCII format; commands |
| `test_gui.py` | The window: demonstration sequence, map editing, walls, weights, movement settings, random maze, playback, task form |

## 6. Extending the system

- **Another search algorithm:** write a function that takes a `RouteProblem` and
  the list of expanded cells, and add it to `ALGORITHMS`. The window, command
  line and experiment include it automatically.
- **Another attachment:** add an `Attachment` to `ATTACHMENTS` in `motion.py`.
  The planner's *auto* choice, the window and Experiment 3 use it at once.
- **Another constraint:** a rule about one task belongs in `slot_problem` or
  `build_domains`, a rule about two tasks in `build_csp`. Add the same rule to
  `validator.py`.

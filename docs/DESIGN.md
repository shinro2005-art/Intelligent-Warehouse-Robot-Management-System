# Design

[Tiếng Việt](DESIGN.vi.md)

This document explains how the code is organized and why. The formulation and
the pseudocode of the algorithms are in the [report](REPORT.md).

## 1. Modules

Each module only uses modules above it in this table.

| Module | Responsibility |
| --- | --- |
| `grid.py` | `GridMap`: cells, costs, depot, pickups. Rejects malformed maps. |
| `search.py` | `RouteProblem` (the search problem), the five algorithms, `find_route` |
| `csp.py` | `CSP`, `solve`, `ac3`. Knows nothing about robots. |
| `scenario.py` | `Scenario`, `Robot`, `Task`; reads and checks JSON |
| `scheduler.py` | Builds domains and constraints, calls `solve`, explains infeasibility |
| `validator.py` | Checks a finished plan from scratch |
| `planner.py` | `make_plan`: routes → scheduling → validation |
| `simulation.py` | Robot positions at a given minute |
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

`make_plan` accepts A* and UCS only. With a BFS route, Task A would take
24 minutes instead of 16 and the example would be reported as infeasible. That
would not be a proof, because a faster route exists. The other algorithms are
available in the route view and in Experiment 1.

### Outward and return trips are searched separately

The cost of a step depends on the cell that is entered, so a route and its
reverse differ in cost by `cost(depot) - cost(pickup)`. Both cells cost 1 minute
here and the two directions are always equal. The return trip is still computed,
so the result does not depend on this property.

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
- Successors are generated in the order up, down, left, right.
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

Entering a cell of cost c takes c minutes. A robot that enters a slow cell
therefore moves five times more slowly. Each slot starts when the previous one
ends, and a robot that returns early waits at the depot.

## 3. The window

The window edits a JSON document. *Recompute plan* validates this document and
plans from scratch, so the window and the command line always give the same
result. Every edit increases a revision number and marks the timetable as
outdated. The planner runs in a background thread. If the input changes
meanwhile, the revision numbers differ and the result is shown as outdated.

The route view runs all five algorithms immediately after every change, because
a single search takes only milliseconds.

## 4. Complexity

| Part | Worst case |
| --- | --- |
| BFS, DFS | O(V + E) time and O(V) memory on a grid, where E ≤ 4V |
| UCS, Greedy, A* | O(E log V) time with a binary heap; the A* heuristic is consistent, so no cell is expanded twice |
| Backtracking | O(dⁿ) for n tasks with at most d (robot, slot) pairs |
| Forward checking | O(n · d) checks per assignment |
| AC-3 | O(c · d³) for c binary constraints |

## 5. Tests

| File | Content |
| --- | --- |
| `test_search.py` | Acceptance tests; comparison with an independent Bellman-Ford calculation on 150 random maps; consistency of the heuristic |
| `test_csp.py` | Textbook examples (map coloring, Y = X²); hand-traced counters; comparison with exhaustive enumeration on 120 random instances |
| `test_integration.py` | Worked demonstration, input errors, validator, simulation, command line, stored experiment inputs |
| `test_gui.py` | The window: demonstration sequence, map editing, playback, task form |

## 6. Extending the system

- **Another search algorithm:** write a function that takes a `RouteProblem` and
  the list of expanded cells, and add it to `ALGORITHMS`. The window, command
  line and experiment include it automatically.
- **Another constraint:** a rule about one task belongs in `slot_problem` or
  `build_domains`, a rule about two tasks in `build_csp`. Add the same rule to
  `validator.py`.

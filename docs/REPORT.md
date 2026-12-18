# Project report

[Tiếng Việt](REPORT.vi.md)

**Intelligent Warehouse Robot Management System: path planning and task
scheduling using AI search algorithms**

Group 3 - Members: 

Dinh Nhat Minh - 1701704

Nguyen Quang Trung - 1701801

Nguyen Minh Viet - 1701809

Do Quoc Dat - 1701705

Do Tuan Phương - 1701727

Bui Xuan Thai - 1701731 

## 1. Introduction

A warehouse manager has a list of pickup tasks, several robots and a number of
time slots. Each task is a round trip from the depot to a pickup location. The
manager wants to know whether every task can be done, and by which robot and in
which slot.

The system answers this in two steps. It first finds the fastest routes on the
warehouse map (Chapter 3 of the textbook). It then uses the round-trip times to
solve the assignment as a constraint satisfaction problem (Chapter 5). Section
and figure numbers below refer to Russell and Norvig (2022).

## 2. Problem formulation

### 2.1 Path planning as a search problem

The formulation follows the definition of a search problem in Sec. 3.1.1.

| Component | Definition |
| --- | --- |
| State | The robot's cell (r, c) |
| Initial state, goal | Depot and pickup; swapped for the return trip |
| Actions(s) | Those of Up, Down, Left, Right that lead to a free cell inside the map |
| Result(s, a) | The neighboring cell |
| Action cost c(s, a, s′) | Cost of entering s′: normal 1, slow 5, depot and pickup 1 minute |
| Path cost | Sum of the action costs; the starting cell costs 0 |

The graph is not stored. Successors are derived from the map when a node is
expanded.

**Heuristic.** h(s) = (|r − r_goal| + |c − c_goal|) × c_min, where c_min is the
lowest cost of any free cell.

*Consistency.* One move changes the Manhattan distance by exactly 1, so
h(s) − h(s′) ≤ c_min ≤ c(s, a, s′). Therefore h(s) ≤ c(s, a, s′) + h(s′), the
triangle inequality of Sec. 3.5.2. A consistent heuristic is admissible, so A* is
cost-optimal and never expands a cell twice.

### 2.2 Scheduling as a CSP

| Component | Definition |
| --- | --- |
| Variables | One variable X_t for each task t |
| Domains | Pairs (robot, slot), ordered by slot and then by robot |
| Unary constraints | The robot is eligible and available; the slot is in the time window; round trip(t) ≤ duration(slot) |
| Binary: no conflict | X_t ≠ X_u for every two tasks t ≠ u |
| Binary: precedence | slot(X_t) < slot(X_u) if u must follow t |

"Every task exactly once" needs no constraint, because each variable receives
exactly one value. "At most one task per robot and slot" is an Alldiff
constraint, written as binary constraints between all pairs of tasks. The
constraint graph is therefore complete.

Unary constraints are applied before the search (node consistency, Sec. 5.2.1).
In the worked example this gives:

| Task | Round trip | Domain |
| --- | --- | --- |
| A | 16 | (R1,1) (R2,1) |
| B | 12 | (R1,1) (R2,1) (R1,2) (R2,2) (R1,3) (R2,3) |
| C | 8 | (R2,1) (R2,2) (R2,3) |
| D | 16 | (R1,1) (R2,1) |

The brief lists only slots 2 and 3 for B because it also counts "B after A". In
the CSP this is a binary constraint and is enforced during the search.

### 2.3 Integration

Both trips of every task are computed with A*. Their sum is the duration used in
the unary constraints. Only cost-optimal algorithms are allowed here: with a
longer route, "infeasible" would not be a proof.

### 2.4 Micromouse extension

In the Micromouse contest a small robot finds and then races the fastest way to
the centre of a 16 × 16 maze with thin walls between the cells. The extension
brings four of its ideas into the warehouse:

- **Walls and weights.** Walls lie on cell edges and block moves in both
  directions; obstacle cells remain. Every cell has a weight w > 0, the
  difficulty of its floor.
- **Diagonal moves** of length √2, allowed only through an open 2 × 2 block.
- **Attachments** that change how fast the robot moves:

  | Attachment | Speed v | Floor exponent k | Turn time τ per 45° | Setup s |
  | --- | --- | --- | --- | --- |
  | No attachment | 1 | 1 | 0 | 0 |
  | Racing wheels | 3.5 | 1.5 | 0.25 | 0 |
  | Crawler tracks | 1.4 | 0.25 | 0.1 | 0 |
  | Flight unit | 1 | 0 | 0.1 | 6 |
  | Jet thrust | 6 | 0.5 | 1 | 1 |

  These numbers are illustrative assumptions, not measurements. They encode
  plausible trade-offs: wheels are fast on a smooth floor and suffer on a rough
  one, tracks hardly notice the floor, a flight unit ignores it but needs to
  take off, and a jet is very fast but slow to change direction.
- **Turning.** Turning costs τ per 45°, so a route with fewer turns can win
  although it is longer. This is the *Red Comet effect*: at the All Japan
  Micromouse Contest 2017 the winning mouse, Red Comet, is reported to have
  taken a route about 5.5 m longer than the shortest one, with long diagonal
  runs instead of many turns, and to have reached the goal first (secondary
  sources: Micromouse Online, 2017; Veritasium, 2023).

The search problem of Sec. 2.1 changes as follows.

| Component | Definition |
| --- | --- |
| State | (r, c, heading); the heading is one of 8 directions or "none" at the start. It is kept only if τ > 0, otherwise the state is (r, c) as before. |
| Actions(s) | The 4 (or 8) directions whose move stays on the map, enters a free cell, crosses no wall and, if diagonal, cuts no corner |
| Action cost | τ × (45° steps between the old and new heading) + ℓ × w(s′)ᵏ / v, with ℓ = 1 or √2 |
| Path cost | Sum of the action costs, plus s if the route has at least one move |

With no attachment τ = s = 0, k = v = 1 and the cost is w(s′), the model of
Sec. 2.1, so all earlier results are unchanged.

**Heuristic.** h(s) = d(s) × t_min, where d is the Manhattan distance (octile
distance max + (√2 − 1) × min with diagonal moves) and t_min = w_minᵏ / v the
quickest time to cross one cell. One move changes d by at most its length ℓ
and costs at least ℓ × t_min, and a turn only adds cost, so h is still
consistent. The setup time is paid once and is left out of h.

**Shortest versus fastest.** The *shortest* route minimizes the distance and,
among equal distances, the time (a lexicographic uniform-cost search). The
*fastest* route is the A* route. When the fastest route has a larger distance,
the Red Comet effect occurs.

**Choosing an attachment.** With `"attachment": "auto"` every round trip is
planned with each attachment and the quickest is kept. The scheduler only
sees the resulting duration, so the CSP of Sec. 2.2 is unchanged.

## 3. Algorithms

### 3.1 Search

UCS, Greedy and A* are one procedure with different evaluation functions f
(Fig. 3.7).

```
function BEST-FIRST-SEARCH(problem, f)
    node ← NODE(problem.initial);  frontier ← priority queue ordered by f, with node
    reached ← {problem.initial: node}
    while frontier is not empty
        node ← POP(frontier)
        if reached[node.state] ≠ node then continue          // outdated entry
        if problem.IS-GOAL(node.state) then return node
        count node as expanded
        for each child in EXPAND(problem, node)
            if child.state not in reached
               or (reopen and child.cost < reached[child.state].cost)
                reached[child.state] ← child;  add child to frontier
    return no path
```

| Algorithm | f(n) | Reopens states | Frontier |
| --- | --- | --- | --- |
| UCS | g(n) | yes | priority queue |
| Greedy | h(n) | no | priority queue |
| A* | g(n) + h(n), ties by smaller h(n) | yes | priority queue |
| BFS | – | no | FIFO queue |
| DFS | – | no | LIFO stack |

BFS and DFS use the same loop without priorities. BFS marks a state when it is
generated. DFS marks it when it is expanded, so that it really follows the
deepest branch. DFS uses graph search, because the tree-like version can run in
circles on a grid.

| Algorithm | Complete on a finite map | Optimal cost |
| --- | --- | --- |
| BFS | yes | only if all cells cost the same |
| DFS | yes (graph search) | no |
| UCS | yes | yes |
| Greedy | yes (graph search) | no |
| A* | yes | yes, because h is consistent |

### 3.2 CSP solving

All methods are variants of BACKTRACKING-SEARCH (Fig. 5.5).

```
function BACKTRACK(assignment)
    calls ← calls + 1
    if time limit reached then stop with TIMEOUT
    if assignment is complete then return success
    X ← SELECT-VARIABLE(assignment)
    for each value v in DOMAIN(X)
        if v is consistent with assignment
            assign X = v
            if INFERENCE(X, v) ≠ failure and BACKTRACK(assignment) = success
                return success
            undo INFERENCE;  unassign X;  backtracks ← backtracks + 1
    return failure
```

| Method | SELECT-VARIABLE | INFERENCE |
| --- | --- | --- |
| BT | first unassigned task in input order | none |
| BT+MRV | task with the fewest legal values | none |
| BT+MRV+FC | same | forward checking |
| BT+MRV+MAC (optional) | same | forward checking, then AC-3 |

```
function FORWARD-CHECK(X, v)
    for each unassigned neighbor Y of X
        remove every w from DOMAIN(Y) that conflicts with X = v
        if DOMAIN(Y) is empty then return failure
    return success

function AC-3(queue of arcs)
    while queue is not empty
        (X, Y) ← POP(queue)
        remove every v from DOMAIN(X) that no value in DOMAIN(Y) supports
        if DOMAIN(X) is empty then return failure
        if DOMAIN(X) changed then add (Z, X) for each other neighbor Z of X
    return success
```

If BACKTRACK returns failure from the first call, all combinations have been
excluded and infeasibility is proved. TIMEOUT is a separate result.

### 3.3 Correctness

- On 150 random maps, the costs of UCS and A* and the moves of BFS match an
  independent Bellman-Ford calculation.
- On 120 random scheduling problems, all four methods give the same status as
  exhaustive enumeration.
- Every timetable is checked by separate code that recomputes the route costs.
- On 60 random maps with walls, every attachment and both movement settings,
  UCS, A* and Flood Fill match an independent Dijkstra calculation over
  (cell, heading) states, and Explore is never cheaper. The heuristic is
  consistent on every edge of these state spaces.

### 3.4 Flood Fill and Explore

The Micromouse *flood fill* gives every cell its distance to the goal and lets
the mouse always move to a lower neighbour. With costs and headings it is a
uniform-cost search backwards from the goal states, over the predecessors of
each state:

```
function FLOOD-FILL(problem)
    value ← {g: 0 for every goal state g};  frontier ← priority queue with the goal states
    while frontier is not empty
        s′ ← POP(frontier)                                    // smallest value first
        for each (s, a) with RESULT(s, a) = s′                // predecessors
            if s has no value or value[s′] + c(s, a, s′) < value[s]
                value[s] ← value[s′] + c(s, a, s′);  add s to frontier
    node ← start;  while node is not a goal
        node ← the successor s′ with value[s′] + c(node, a, s′) = value[node]
    return the path
```

It is optimal, like UCS, and its values answer every start cell, but it
expands the whole reachable maze (on the 16 × 16 mazes of Experiment 3, 248
states on average against 122 for A*).

**Explore** is the search run of a real mouse, an online search problem
(Sec. 4.5). The robot knows the floor weights but not the walls and obstacles.
It assumes that everything it has not seen is open (free-space assumption),
floods this belief and moves downhill. In each cell it senses the walls of the
cell and its four neighbours and the obstacles around it. If something new
makes a value inconsistent, it floods again. Because the belief is optimistic,
the robot reaches the goal whenever the goal is reachable, but the walk it
drives, detours included, is not optimal: 1.31 to 1.69 times the optimal cost
on the mazes of Experiment 3.

## 4. Experiments

**Setup.** Python 3.14.5 on Windows 11, Intel Core i7-13620H. All inputs are stored in `data/experiments/`, and all
individual results are in `results/`. Times cover the algorithm only, without
file access or drawing.

### 4.1 Experiment 1: search algorithms

There are 12 settings with a path: 3 map sizes × 2 obstacle densities × 2 cost
models, with 10 random maps each. In the weighted model, 30% of the free cells
are slow. The uniform and weighted versions have the same obstacles, start and
goal. Start and goal are at least n moves apart on an n × n map. In 15 more maps
per cost model (5 per size) the goal is walled in. Each time is the median of 7
runs. The tables show means.

**Conventions.** The goal test is applied when a node leaves the frontier. A node
is counted when its successors are generated.

Table 1. Largest and hardest setting: 50 × 50, 30% obstacles, weighted costs.

| Algorithm | Path found | Moves | Cost | Expanded | Time (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| BFS | 10/10 | 69.9 | 157.5 | 1,533.3 | 4.217 |
| DFS | 10/10 | 321.1 | 701.1 | 862.5 | 2.611 |
| UCS | 10/10 | 77.1 | 120.3 | 1,469.3 | 4.726 |
| Greedy | 10/10 | 82.3 | 182.7 | 127.6 | 0.451 |
| A* | 10/10 | 77.1 | 120.3 | 936.4 | 3.372 |

Table 2. Expanded nodes.

| Map (size, obstacles, costs) | BFS | DFS | UCS | Greedy | A* |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 × 10, 10%, uniform | 77.1 | 53.2 | 77.1 | 11.2 | 11.3 |
| 10 × 10, 10%, weighted | 77.1 | 53.2 | 70.8 | 11.2 | 25.0 |
| 10 × 10, 30%, uniform | 57.3 | 46.1 | 57.3 | 21.6 | 23.9 |
| 10 × 10, 30%, weighted | 57.3 | 46.1 | 53.1 | 21.6 | 36.2 |
| 20 × 20, 10%, uniform | 320.6 | 220.4 | 320.6 | 25.2 | 25.8 |
| 20 × 20, 10%, weighted | 320.6 | 220.4 | 284.4 | 25.2 | 73.6 |
| 20 × 20, 30%, uniform | 192.8 | 123.7 | 192.8 | 41.8 | 57.3 |
| 20 × 20, 30%, weighted | 192.8 | 123.7 | 186.1 | 41.8 | 128.5 |
| 50 × 50, 10%, uniform | 2,005.4 | 999.2 | 2,005.4 | 64.4 | 131.5 |
| 50 × 50, 10%, weighted | 2,005.4 | 999.2 | 1,966.0 | 64.4 | 545.5 |
| 50 × 50, 30%, uniform | 1,533.3 | 862.5 | 1,533.3 | 127.6 | 400.2 |
| 50 × 50, 30%, weighted | 1,533.3 | 862.5 | 1,469.3 | 127.6 | 936.4 |

![Expanded nodes by map size](../results/search_expanded.png)

Table 3. Route cost divided by the optimal cost, weighted maps.

| Map (size, obstacles, costs) | BFS | DFS | UCS | Greedy | A* |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 × 10, 10%, weighted | 1.64 | 4.92 | 1.00 | 1.62 | 1.00 |
| 10 × 10, 30%, weighted | 1.21 | 3.03 | 1.00 | 1.26 | 1.00 |
| 20 × 20, 10%, weighted | 1.73 | 12.02 | 1.00 | 1.77 | 1.00 |
| 20 × 20, 30%, weighted | 1.22 | 3.34 | 1.00 | 1.23 | 1.00 |
| 50 × 50, 10%, weighted | 1.85 | 21.01 | 1.00 | 1.98 | 1.00 |
| 50 × 50, 30%, weighted | 1.31 | 5.86 | 1.00 | 1.52 | 1.00 |

On uniform maps, BFS, UCS and A* always reach the optimum.

![Route cost compared with the optimum](../results/search_cost_ratio.png)

Table 4. Runtime in milliseconds.

| Map (size, obstacles, costs) | BFS | DFS | UCS | Greedy | A* |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 × 10, 10%, uniform | 0.213 | 0.159 | 0.241 | 0.044 | 0.044 |
| 10 × 10, 10%, weighted | 0.210 | 0.159 | 0.227 | 0.044 | 0.094 |
| 10 × 10, 30%, uniform | 0.145 | 0.126 | 0.164 | 0.070 | 0.080 |
| 10 × 10, 30%, weighted | 0.148 | 0.128 | 0.157 | 0.075 | 0.120 |
| 20 × 20, 10%, uniform | 0.906 | 0.673 | 1.032 | 0.102 | 0.104 |
| 20 × 20, 10%, weighted | 0.891 | 0.691 | 0.946 | 0.102 | 0.287 |
| 20 × 20, 30%, uniform | 0.505 | 0.352 | 0.582 | 0.143 | 0.195 |
| 20 × 20, 30%, weighted | 0.492 | 0.356 | 0.575 | 0.145 | 0.424 |
| 50 × 50, 10%, uniform | 5.874 | 3.280 | 6.903 | 0.270 | 0.547 |
| 50 × 50, 10%, weighted | 5.849 | 3.333 | 6.958 | 0.268 | 2.202 |
| 50 × 50, 30%, uniform | 4.118 | 2.583 | 4.869 | 0.445 | 1.448 |
| 50 × 50, 30%, weighted | 4.217 | 2.611 | 4.726 | 0.451 | 3.372 |

Table 5. Unreachable goals, weighted costs: expanded nodes (first) and runtime in
milliseconds (second). No algorithm found a path, as expected.

| Map (size, obstacles, costs) | BFS | DFS | UCS | Greedy | A* |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 × 10, 20%, weighted | 74.8 | 74.8 | 74.8 | 74.8 | 74.8 |
| 20 × 20, 20%, weighted | 312.6 | 312.6 | 312.6 | 312.6 | 312.6 |
| 50 × 50, 20%, weighted | 1,987.0 | 1,987.0 | 1,987.0 | 1,987.0 | 1,987.0 |

| Map (size, obstacles, costs) | BFS | DFS | UCS | Greedy | A* |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 × 10, 20%, weighted | 0.204 | 0.217 | 0.232 | 0.237 | 0.246 |
| 20 × 20, 20%, weighted | 0.853 | 0.981 | 1.003 | 1.028 | 1.104 |
| 50 × 50, 20%, weighted | 5.660 | 6.318 | 6.735 | 7.021 | 7.401 |

### 4.2 Experiment 2: CSP solving

Random scenarios were generated on 12 × 12 maps with 5 slots. The round-trip
times come from A*. One factor varies at a time: the number of tasks, robots or
constraints. The base setting has 10 tasks, 3 robots and medium constraints.
"Low", "medium" and "high" set how often robots are restricted, time windows and
precedence rules are added, and robots are unavailable. Each setting has 5
feasible and 5 infeasible instances, which gives 100 different instances.
Instances in which some domain is empty from the start were skipped, because
they need no search.

One additional series is infeasible by counting: n interchangeable tasks for
n − 1 places.

The time limit is 5 s. Each time is the median of 5 runs; solves longer than
200 ms ran once. The tables show medians. A run that hits the limit enters with
the values reached so far, which are lower bounds.

Table 6. All 100 random instances.

| Instances | Method | Median time (ms) | Maximum (ms) | Timeouts (of 50) | Median checks |
| --- | ---: | ---: | ---: | ---: | ---: |
| Feasible | BT | 0.09 | 527.2 | 0 | 132 |
| Feasible | BT+MRV | 1.31 | 107.1 | 0 | 1,978 |
| Feasible | BT+MRV+FC | 0.19 | 9.6 | 0 | 363 |
| Feasible | BT+MRV+MAC | 0.93 | 2.6 | 0 | 1,486 |
| Infeasible | BT | 2.91 | 5,000.0 | 5 | 3,836 |
| Infeasible | BT+MRV | 0.57 | 5,000.1 | 2 | 608 |
| Infeasible | BT+MRV+FC | 0.13 | 5,000.0 | 1 | 216 |
| Infeasible | BT+MRV+MAC | 0.19 | 20.4 | 0 | 322 |

![Solving time by number of tasks](../results/csp_time.png)

Table 7. Increasing number of tasks, infeasible instances.

| Tasks | Method | Status | Calls | Backtracks | Checks | Time (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | BT | 5 infeasible | 10 | 9 | 63 | 0.06 |
| 4 | BT+MRV | 5 infeasible | 6 | 5 | 200 | 0.19 |
| 4 | BT+MRV+FC | 5 infeasible | 1 | 5 | 34 | 0.03 |
| 4 | BT+MRV+MAC | 5 infeasible | 1 | 4 | 34 | 0.03 |
| 6 | BT | 5 infeasible | 64 | 63 | 345 | 0.29 |
| 6 | BT+MRV | 5 infeasible | 4 | 3 | 109 | 0.11 |
| 6 | BT+MRV+FC | 5 infeasible | 2 | 3 | 34 | 0.03 |
| 6 | BT+MRV+MAC | 5 infeasible | 1 | 1 | 34 | 0.03 |
| 8 | BT | 5 infeasible | 1,729 | 1,728 | 18,532 | 13.95 |
| 8 | BT+MRV | 5 infeasible | 8 | 7 | 503 | 0.45 |
| 8 | BT+MRV+FC | 5 infeasible | 3 | 7 | 220 | 0.13 |
| 8 | BT+MRV+MAC | 5 infeasible | 1 | 2 | 418 | 0.27 |
| 10 | BT | 5 infeasible | 24,783 | 24,782 | 470,128 | 365.38 |
| 10 | BT+MRV | 5 infeasible | 57 | 56 | 11,984 | 7.82 |
| 10 | BT+MRV+FC | 5 infeasible | 19 | 56 | 2,172 | 1.26 |
| 10 | BT+MRV+MAC | 5 infeasible | 1 | 4 | 921 | 0.58 |
| 12 | BT | 4 infeasible, 1 timeout | 2,539 | 2,538 | 52,066 | 32.90 |
| 12 | BT+MRV | 5 infeasible | 18 | 17 | 2,013 | 1.26 |
| 12 | BT+MRV+FC | 5 infeasible | 13 | 17 | 314 | 0.22 |
| 12 | BT+MRV+MAC | 5 infeasible | 1 | 2 | 773 | 0.60 |

Table 8. Increasing number of tasks, feasible instances.

| Tasks | Method | Status | Calls | Backtracks | Checks | Time (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | BT | 5 feasible | 5 | 0 | 9 | 0.01 |
| 4 | BT+MRV | 5 feasible | 5 | 0 | 129 | 0.11 |
| 4 | BT+MRV+FC | 5 feasible | 5 | 0 | 65 | 0.04 |
| 4 | BT+MRV+MAC | 5 feasible | 5 | 0 | 181 | 0.11 |
| 6 | BT | 5 feasible | 7 | 0 | 44 | 0.04 |
| 6 | BT+MRV | 5 feasible | 7 | 0 | 448 | 0.34 |
| 6 | BT+MRV+FC | 5 feasible | 7 | 0 | 148 | 0.08 |
| 6 | BT+MRV+MAC | 5 feasible | 7 | 0 | 400 | 0.27 |
| 8 | BT | 5 feasible | 9 | 0 | 54 | 0.04 |
| 8 | BT+MRV | 5 feasible | 9 | 0 | 926 | 0.64 |
| 8 | BT+MRV+FC | 5 feasible | 9 | 0 | 248 | 0.13 |
| 8 | BT+MRV+MAC | 5 feasible | 9 | 0 | 1,015 | 0.63 |
| 10 | BT | 5 feasible | 11 | 0 | 131 | 0.09 |
| 10 | BT+MRV | 5 feasible | 12 | 1 | 1,937 | 1.32 |
| 10 | BT+MRV+FC | 5 feasible | 11 | 1 | 357 | 0.19 |
| 10 | BT+MRV+MAC | 5 feasible | 11 | 0 | 1,503 | 0.95 |
| 12 | BT | 5 feasible | 13 | 0 | 287 | 0.18 |
| 12 | BT+MRV | 5 feasible | 13 | 0 | 2,942 | 1.81 |
| 12 | BT+MRV+FC | 5 feasible | 13 | 0 | 523 | 0.26 |
| 12 | BT+MRV+MAC | 5 feasible | 13 | 0 | 2,745 | 1.72 |

Table 9. Increasing number of robots, infeasible instances.

| Robots | Method | Status | Calls | Backtracks | Checks | Time (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | BT | 5 infeasible | 760 | 759 | 8,317 | 6.39 |
| 2 | BT+MRV | 5 infeasible | 24 | 23 | 2,681 | 1.83 |
| 2 | BT+MRV+FC | 5 infeasible | 14 | 23 | 354 | 0.27 |
| 2 | BT+MRV+MAC | 5 infeasible | 10 | 13 | 1,610 | 1.15 |
| 3 | BT | 5 infeasible | 24,783 | 24,782 | 470,128 | 365.38 |
| 3 | BT+MRV | 5 infeasible | 57 | 56 | 11,984 | 7.82 |
| 3 | BT+MRV+FC | 5 infeasible | 19 | 56 | 2,172 | 1.26 |
| 3 | BT+MRV+MAC | 5 infeasible | 1 | 4 | 921 | 0.58 |
| 4 | BT | 3 infeasible, 2 timeout | 61,545 | 61,544 | 1,104,874 | 724.93 |
| 4 | BT+MRV | 4 infeasible, 1 timeout | 85 | 84 | 18,148 | 12.22 |
| 4 | BT+MRV+FC | 5 infeasible | 27 | 84 | 2,628 | 1.55 |
| 4 | BT+MRV+MAC | 5 infeasible | 1 | 4 | 2,609 | 1.56 |
| 5 | BT | 4 infeasible, 1 timeout | 585 | 584 | 5,238 | 5.10 |
| 5 | BT+MRV | 4 infeasible, 1 timeout | 27 | 26 | 5,671 | 4.72 |
| 5 | BT+MRV+FC | 4 infeasible, 1 timeout | 5 | 26 | 850 | 0.49 |
| 5 | BT+MRV+MAC | 5 infeasible | 1 | 3 | 903 | 0.51 |

Table 10. Increasing constraint level, infeasible instances.

| Level | Method | Status | Calls | Backtracks | Checks | Time (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| low | BT | 4 infeasible, 1 timeout | 41,173 | 41,172 | 382,886 | 275.40 |
| low | BT+MRV | 5 infeasible | 4 | 3 | 318 | 0.37 |
| low | BT+MRV+FC | 5 infeasible | 1 | 3 | 309 | 0.16 |
| low | BT+MRV+MAC | 5 infeasible | 1 | 3 | 309 | 0.16 |
| medium | BT | 5 infeasible | 24,783 | 24,782 | 470,128 | 365.38 |
| medium | BT+MRV | 5 infeasible | 57 | 56 | 11,984 | 7.82 |
| medium | BT+MRV+FC | 5 infeasible | 19 | 56 | 2,172 | 1.26 |
| medium | BT+MRV+MAC | 5 infeasible | 1 | 4 | 921 | 0.58 |
| high | BT | 5 infeasible | 9 | 8 | 35 | 0.04 |
| high | BT+MRV | 5 infeasible | 2 | 1 | 45 | 0.08 |
| high | BT+MRV+FC | 5 infeasible | 1 | 1 | 16 | 0.02 |
| high | BT+MRV+MAC | 5 infeasible | 1 | 1 | 16 | 0.02 |

The feasible instances of the last two series are in
[results/csp_summary.md](../results/csp_summary.md).

Table 11. One task more than places (one instance per size).

| Tasks | Method | Status | Calls | Backtracks | Checks | Time (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | BT | 1 infeasible | 326 | 325 | 4,405 | 3.05 |
| 6 | BT+MRV | 1 infeasible | 326 | 325 | 12,570 | 8.23 |
| 6 | BT+MRV+FC | 1 infeasible | 206 | 325 | 1,585 | 1.49 |
| 6 | BT+MRV+MAC | 1 infeasible | 86 | 205 | 4,125 | 3.28 |
| 7 | BT | 1 infeasible | 1,957 | 1,956 | 38,166 | 24.71 |
| 7 | BT+MRV | 1 infeasible | 1,957 | 1,956 | 110,592 | 69.43 |
| 7 | BT+MRV+FC | 1 infeasible | 1,237 | 1,956 | 9,726 | 9.57 |
| 7 | BT+MRV+MAC | 1 infeasible | 517 | 1,236 | 26,046 | 21.59 |
| 8 | BT | 1 infeasible | 13,700 | 13,699 | 363,055 | 229.38 |
| 8 | BT+MRV | 1 infeasible | 13,700 | 13,699 | 1,061,774 | 636.81 |
| 8 | BT+MRV+FC | 1 infeasible | 8,660 | 13,699 | 68,425 | 67.72 |
| 8 | BT+MRV+MAC | 1 infeasible | 3,620 | 8,659 | 184,723 | 153.66 |
| 9 | BT | 1 infeasible | 109,601 | 109,600 | 3,781,240 | 2,314.10 |
| 9 | BT+MRV | 0 infeasible, 1 timeout | 83,444 | 83,438 | 8,469,592 | 5,000.03 |
| 9 | BT+MRV+FC | 1 infeasible | 69,281 | 109,600 | 547,912 | 559.16 |
| 9 | BT+MRV+MAC | 1 infeasible | 28,961 | 69,280 | 1,481,880 | 1,246.69 |

### 4.3 Experiment 3: Micromouse mazes

There are 54 stored mazes: 2 sizes (16 × 16 and 32 × 32) × 3 shares of walls
removed from a perfect maze (0%, 15%, 40%) × 3 floors (smooth, weights 1–2;
mixed, 1–9; rough, 6–9) × 3 mazes. About 3% of the cells are obstacles. The
depot is in the bottom-left corner and pickup A at least n moves away. With 0%
removed there is exactly one corridor between two cells; with 40% the maze is
open. Times are the median of 3 runs.

Table 12. The seven algorithms, mean of 27 mazes per row group. *Expanded*
counts states: (cell, heading) pairs for the jet. For Explore it counts every
state of every flood, and the cost is the walk the robot drove.

| Size, movement | Algorithm | Moves | Cost (min) | Cost / optimal | Expanded | Time (ms) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 16 × 16, basic, 4 directions | BFS | 47.1 | 206.1 | 1.03 | 155 | 0.85 |
| | DFS | 82.8 | 360.0 | 2.73 | 138 | 0.78 |
| | UCS | 47.1 | 203.6 | 1.00 | 148 | 0.86 |
| | Greedy | 49.3 | 213.4 | 1.11 | 61 | 0.36 |
| | A* | 47.1 | 203.6 | 1.00 | 122 | 0.76 |
| | Flood Fill | 47.1 | 203.6 | 1.00 | 248 | 1.75 |
| | Explore | 58.2 | 245.2 | 1.33 | 8,621 | 56.96 |
| 32 × 32, jet, 8 directions | BFS | 136.1 | 212.8 | 1.12 | 1,595 | 20.96 |
| | DFS | 559.1 | 1,025.2 | 20.68 | 1,365 | 18.19 |
| | UCS | 138.5 | 207.9 | 1.00 | 1,514 | 21.11 |
| | Greedy | 144.2 | 228.1 | 1.37 | 327 | 4.09 |
| | A* | 138.5 | 207.9 | 1.00 | 1,412 | 19.68 |
| | Flood Fill | 138.5 | 207.9 | 1.00 | 2,549 | 40.47 |
| | Explore | 159.1 | 254.2 | 1.65 | 119,492 | 1,910.87 |

The other two combinations are in
[results/maze_summary.md](../results/maze_summary.md).

Table 13. Fastest route of each attachment, diagonal moves on, mean minutes
over 6 mazes (both sizes). *Wins* counts the mazes in which each attachment was
the fastest.

| Floor | Walls removed | None | Wheels | Tracks | Flight | Jet | Wins |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| smooth | 0% | 312.8 | **178.9** | 189.2 | 240.8 | 302.7 | wheels 6 |
| smooth | 15% | 64.9 | **34.8** | 40.6 | 57.5 | 56.3 | wheels 6 |
| smooth | 40% | 38.8 | **18.6** | 23.3 | 35.5 | 21.4 | wheels 5, jet 1 |
| mixed | 0% | 967.8 | 744.2 | **228.2** | 228.8 | 328.7 | tracks 5, flight 1 |
| mixed | 15% | 197.0 | 149.1 | **46.3** | 51.4 | 60.5 | tracks 6 |
| mixed | 40% | 137.3 | 97.4 | 34.1 | 39.3 | **30.1** | jet 5, tracks 1 |
| rough | 0% | 1,400.8 | 1,163.4 | 245.7 | **218.6** | 328.6 | flight 6 |
| rough | 15% | 424.1 | 350.1 | 72.8 | **68.9** | 85.9 | tracks 3, flight 3 |
| rough | 40% | 207.7 | 166.2 | 35.8 | 37.1 | **28.0** | jet 6 |

![Fastest route per attachment](../results/maze_attachments.png)

Diagonal moves shorten the fastest route by 2.1% (no attachment) to 3.8% (jet)
on average, and by up to 28.0% (jet). Few are used, 1.2 to 1.7 per route,
because a diagonal move needs an open 2 × 2 block.

Table 14. Red Comet effect: shortest versus fastest route on the same mazes
with a uniform floor (all weights 1), diagonal moves on, 18 mazes per row. Only
turns and diagonal moves can then make a longer route faster.

| Attachment | Walls removed | Fastest route is longer | Extra distance | Time saved | Fewer turns |
| --- | --- | ---: | ---: | ---: | ---: |
| None, flight unit | all | 0/18 each | – | – | – |
| Wheels | 0% / 15% / 40% | 0 / 3 / 11 of 18 | – / 2.7% / 6.0% | – / 2.2% / 6.7% | – / 4.0 / 5.0 |
| Tracks | 0% / 15% / 40% | 0 / 0 / 1 of 18 | – / – / 0.7% | – / – / 0.1% | – / – / −1.0 |
| Jet | 0% / 15% / 40% | 0 / 6 / 11 of 18 | – / 8.2% / 10.7% | – / 4.2% / 22.2% | – / 2.8 / 5.4 |

![Share of mazes in which the fastest route is longer](../results/maze_red_comet.png)

In the hand-made `red_comet.json`, the jet's fastest route to A is 24.5 cells
long with 3 turns and 6 diagonal moves (10.65 min); the shortest one is 14
cells with 13 turns (30.03 min). It is 75% longer and 65% faster.

![Red Comet maze in the window](images/red_comet.png)

## 5. Analysis and discussion

### 5.1 Search algorithms

**Optimality.** A* and UCS returned the same cost on all 120 maps with a path.
BFS minimizes moves, not time. On weighted maps its routes cost 1.74 times the
optimum with 10% obstacles and 1.25 times with 30%. The gap is smaller on dense
maps, because there are fewer alternative routes around slow cells. DFS routes
are far longer, up to 40 times the optimum in one case.

**The heuristic pays off when it is accurate.** On open uniform 50 × 50 maps, A*
expands 15 times fewer nodes than UCS (131.5 and 2,005.4). With weighted costs
the factor falls to 3.6, and with weighted costs and 30% obstacles to 1.6. The
heuristic assumes 1 minute per move. With 30% slow cells the average cell costs
about 2.2 minutes, and obstacles force detours. The estimate is then much too
low, and A* behaves more like UCS.

**Greedy is fast but gives no guarantee.** It expands the fewest nodes on
average in every setting with a path. It found an optimal route on 30 of 60
uniform maps but on only 2 of 60 weighted maps, because it ignores the costs.

**Fewer expansions do not mean proportionally less time.** BFS and UCS expand the
same nodes on uniform maps, but UCS is slower because of the priority queue. A
single A* expansion is more expensive than a BFS expansion, because h must be
computed.

**Unreachable goals remove the advantage.** Every algorithm must expand all
reachable cells, so the counts are identical. BFS is then the fastest and A* the
slowest.

**Design finding.** In a first version, Greedy also reopened states when a
cheaper path was found. On unreachable 50 × 50 weighted maps it then expanded
about 30,900 nodes on average, 15 times the number of reachable cells. Reopening
cannot improve Greedy, because h does not depend on the path. It was removed,
which restores the O(|V|) bound given in Sec. 3.5.1.

### 5.2 CSP methods

**A heuristic does not always improve runtime.** On 41 of the 50 feasible random
instances, plain backtracking was the fastest of the three required methods. On
38 of them it needed no backtracking at all. MRV then has nothing to avoid, but
still counts the legal values of every unassigned task at each step: a median of
1,978 constraint checks compared with 132.

**The advantage appears when the search runs into dead ends.** Plain backtracking
has the worst extremes. One feasible instance with 12 tasks took about 530 ms,
compared with 0.2 ms with forward checking. On infeasible instances, BT+MRV+FC was the
fastest required method in 41 of 50 cases. There were 5 timeouts with BT, 2 with
BT+MRV, 1 with BT+MRV+FC and none with MAC.

**MRV and MRV+FC backtrack equally often.** In all 98 random instances that both
completed, the number of backtracks is identical. The reason is that this MRV
counts legal values against the current assignment. A task without legal values is
selected next and fails at once. Forward checking finds the same dead end one
call earlier and keeps the counts up to date instead of recomputing them. This is
the remark in Sec. 5.3.2 that forward checking computes the information MRV needs.
The gain is in calls, checks and time, not in backtracks.

**MRV can also choose badly.** In instance `t10-r4-medium-3`, plain backtracking
proved infeasibility in 0.7 s. BT+MRV reached the 5 s limit, and BT+MRV+FC needed
1.3 s. The contradiction lies in a chain of precedence rules, while MRV first
assigns tasks with small domains that are not part of it.

**MAC is strong on chains and weak on counting.** AC-3 alone refutes 46 of the 50
infeasible random instances, because they contradict a chain of precedence rules
and time windows. This sample therefore favors MAC. Table 11 shows the opposite
case. Each pair of tasks is compatible until few places are left, so arc
consistency cannot see that there is one place too few. MAC makes fewer calls
there, but takes about twice as long as forward checking.

**More robots do not make a proof easier.** They enlarge the domains. If the
contradiction lies in the slots, every additional robot only multiplies the
combinations that must be excluded. Six of the eight timeouts occurred in the
settings with 4 and 5 robots. The medians do not rise steadily, however: the
instances with 5 robots were mostly easier than those with 4.

**Constraints work in both directions.** Tight constraints shrink the search
tree: at the "high" level, infeasible instances are refuted after a few steps. At
the "low" and "medium" levels, plain backtracking needs tens of thousands of
calls, because conflicts appear late.

### 5.3 Mazes and attachments

**Algorithms.** The ranking of Experiment 1 holds in mazes: UCS, A* and Flood
Fill are optimal, A* expands the fewest states of the three, and Greedy is the
fastest but up to 37% too expensive. Corridors make the heuristic weak, so A*
saves only 7 to 18% of the expansions of UCS. DFS is far worse than on open
maps (up to 20.7 times the optimum), because it follows every long corridor
to its end. Flood Fill expands about twice as many states as A*. This is the
price of values for every start cell, which a real mouse uses to recover from
any position. Explore pays for not knowing the maze: 31 to 69% more time than
the optimal route, and many floods. Its result is the search run, after which
a real mouse knows the maze and races the optimal route.

**Attachments.** No attachment wins everywhere, so the choice is worth making
per trip. The floor decides first: wheels win on a smooth floor, tracks on a
mixed one, the flight unit on a rough one, because the floor exponent k matters
more than the speed when weights are large. Openness decides second: with 40%
of the walls removed, long straight and diagonal runs let the jet's speed pay
for its slow turns, and it wins on mixed and rough floors. In a perfect maze
(0%) the jet is never the fastest. The planner of `micromouse.json`, which has
three floor zones, uses wheels, tracks and the jet for different tasks.

**Red Comet effect.** The effect needs two things: time spent in turns and room
to avoid them. With no attachment or the flight unit (little turning time
compared with the flight) the shortest route was always also the fastest. In
perfect mazes there is only one route, so the effect cannot occur. In open
mazes the fastest route was longer in 61% of the mazes for both wheels and the
jet. The jet saved 22% of the time with 10.7% more distance and 5.4 fewer
turns, which is the trade-off reported for Red Comet: a longer route with
fewer turns and longer diagonals.

### 5.4 Recommendation

The simulator uses A* and BT+MRV+FC by default. A* is optimal and expanded no
more nodes than UCS on any of the 120 maps. BT+MRV+FC costs little on easy
instances and avoids most long searches. MAC is worth selecting when there are
many precedence rules. In mazes, the planner should choose the attachment
per trip (`auto`): the best one depends on the floor and the openness, and the
choice costs only one A* search per attachment.

### 5.5 Limitations

- The random instances are not data from a real warehouse. With 5 instances per
  setting, the medians show tendencies, not exact laws. The number of tasks and
  the runtime are not in a strict relationship: with 12 tasks, the infeasible
  instances happened to be easier than with 10.
- The instances were generated until enough infeasible ones were found, so the
  share of infeasible cases says nothing about real planning periods.
- The solver does not use symmetry. Exchangeable robots or tasks multiply the
  search effort, as in `timeout_hard.json`. Symmetry-breaking constraints
  (Sec. 5.5) or a counting check for Alldiff (Sec. 5.2.5) would help.
- The timetable is feasible but not optimized. Minimizing the last used slot or
  the total travel time would be a constrained optimization problem (Sec. 5.1.3).
- Robots may meet in the same cell, because collision avoidance is outside the
  scope. A real system would need time-dependent routes.
- The attachment values are assumptions chosen to show trade-offs, not
  measurements of real equipment. A robot is assumed to start every route
  facing its first move, and to keep one attachment for a whole round trip.
- Diagonal moves are only allowed across open 2 × 2 blocks. A real Micromouse
  also runs diagonally through staircase corridors, which needs a finer
  geometry than cells, and it accelerates and brakes instead of moving at a
  constant speed. The Red Comet figures come from secondary sources.

## 6. Conclusion

The project connects state-space search with constraint satisfaction. Route costs
computed by A* determine which (robot, slot) pairs are possible, and backtracking
search finds a timetable or proves that none exists. The experiments confirm the
theory on optimality. They also show that the benefit of a heuristic depends on
the instance: A* loses much of its advantage when the cost estimate is poor, and
MRV is only overhead when the search meets no dead ends. The Micromouse
extension shows that the same search machinery handles walls, turning and
diagonal moves once the heading is part of the state, and that the fastest
route can be clearly longer than the shortest one when turning is slow.

## Reference

Russell, S. J., & Norvig, P. (2022). *Artificial Intelligence: A Modern Approach*
(4th ed., Global Edition). Pearson. Chapters 3, 4 and 5.

Micromouse Online. (2017, November 26). *Japan Micromouse 2017*.
https://micromouseonline.com/2017/11/26/japan-micromouse-2017/

Veritasium. (2023). *The Fastest Maze-Solving Competition On Earth* [Video].
https://www.veritasium.com/videos/2023/6/6/the-fastest-maze-solving-competition-on-earth

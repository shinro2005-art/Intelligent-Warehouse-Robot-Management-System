"""Module 1: robot path planning as state-space search.

The five classic algorithms follow Russell & Norvig (4th ed., Global Edition),
Ch. 3: BEST-FIRST-SEARCH (Fig. 3.7) instantiated as UCS, Greedy and A*, plus
BFS with a FIFO queue (Fig. 3.9) and DFS with a LIFO stack (Sec. 3.4.3). Two
Micromouse algorithms are added: Flood Fill on a known maze, and Explore, the
flood fill of a robot that discovers the walls while driving.

Measuring conventions, identical for all algorithms:

* The goal test is applied when a node is removed from the frontier.
* A node counts as *expanded* when its successors are generated, so the goal
  node itself is not counted, and neither are outdated frontier entries. For
  the flood fills, a state counts when its value becomes final.
* Successors are generated in the order Up, Down, Left, Right, then the
  diagonals Up-Left, Up-Right, Down-Left, Down-Right when they are allowed.
* The clock covers the search only: no file access and no drawing.
"""

from __future__ import annotations

import heapq
import time
from collections import deque
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from itertools import count

from .grid import DIRECTION_INDEX, DIRECTIONS, SQRT2, Cell, GridMap, allowed_step
from .motion import NO_HEADING, Movement, move_time, shape

State = tuple[Cell, int]  # (cell, heading); see RouteProblem


class RouteProblem:
    """Search problem: travel from ``start`` to ``goal`` on a grid map.

    State: the robot's cell and its heading (the direction of its last move).
    The heading only matters when turning costs time; otherwise it is always
    ``NO_HEADING`` and the states are just the cells. Nothing is precomputed:
    the graph is implicit in ``actions`` and ``result``, which read the map.
    """

    def __init__(
        self, grid: GridMap, start: Cell, goal: Cell, movement: Movement = Movement()
    ) -> None:
        for name, cell in (("Start", start), ("Goal", goal)):
            if not grid.in_bounds(cell):
                raise ValueError(f"{name} {cell} is outside the map.")
            if not grid.is_free(cell):
                raise ValueError(f"{name} {cell} is an obstacle.")
        self.grid = grid
        self.movement = movement
        self.kit = movement.attachment
        self.initial: State = (start, NO_HEADING)
        self.goal = goal
        self._indices = [DIRECTION_INDEX[name] for name, _ in movement.directions]
        # The cheapest cell length on this map, for the heuristic.
        self._unit = self.kit.cell_time(grid.min_cost)

    @staticmethod
    def _state(state: State | Cell) -> State:
        """Accept a bare cell where a state without heading is meant."""
        return state if isinstance(state[0], tuple) else (state, NO_HEADING)

    def actions(self, state: State | Cell) -> list[str]:
        cell = self._state(state)[0]
        return [
            name
            for name, delta in self.movement.directions
            if self.grid.step(cell, delta) is not None
        ]

    def result(self, state: State | Cell, action: str) -> State:
        cell = self._state(state)[0]
        index = DIRECTION_INDEX[action]
        dr, dc = DIRECTIONS[index][1]
        heading = index if self.movement.tracks_heading else NO_HEADING
        return (cell[0] + dr, cell[1] + dc), heading

    def action_cost(self, state: State | Cell, action: str, successor: State) -> float:
        heading = self._state(state)[1]
        target = self._state(successor)[0]
        return move_time(self.grid, self.kit, heading, DIRECTION_INDEX[action], target)

    def is_goal(self, state: State | Cell) -> bool:
        return self._state(state)[0] == self.goal

    def h(self, state: State | Cell) -> float:
        """Straight-line moves to the goal times the cheapest cell length.

        Manhattan distance without diagonal moves, octile distance with them.
        Consistent (hence admissible): one move changes the distance by at
        most its own length, never costs less than that length times the
        cheapest cell, and turning only adds time.
        """
        (r, c) = self._state(state)[0]
        dr, dc = abs(r - self.goal[0]), abs(c - self.goal[1])
        if self.movement.diagonal:
            distance = max(dr, dc) + (SQRT2 - 1) * min(dr, dc)
        else:
            distance = dr + dc
        return distance * self._unit

    # -- used by flood fill, which works backwards from the goal -------------
    def arrival_headings(self, cell: Cell) -> list[int]:
        """Headings the robot can have in ``cell``."""
        if not self.movement.tracks_heading:
            return [NO_HEADING]
        headings = [
            i
            for i in self._indices
            if self._before(cell, i) is not None
        ]
        if cell == self.initial[0]:
            headings.append(NO_HEADING)
        return headings

    def _before(self, cell: Cell, index: int) -> Cell | None:
        """The cell from which a move in direction ``index`` reaches ``cell``."""
        dr, dc = DIRECTIONS[index][1]
        before = (cell[0] - dr, cell[1] - dc)
        if self.grid.is_free(before) and self.grid.step(before, (dr, dc)) == cell:
            return before
        return None

    def goal_states(self) -> list[State]:
        return [(self.goal, h) for h in self.arrival_headings(self.goal)]

    def predecessors(self, state: State) -> Iterator[tuple[State, float]]:
        """Every (state, cost) from which one move leads to ``state``."""
        cell, heading = state
        if self.movement.tracks_heading:
            if heading == NO_HEADING:
                return
            indices = [heading]
        else:
            indices = self._indices
        for index in indices:
            before = self._before(cell, index)
            if before is None:
                continue
            for h in self.arrival_headings(before):
                yield (before, h), move_time(self.grid, self.kit, h, index, cell)


@dataclass(slots=True, eq=False)
class Node:
    state: State
    parent: Node | None = None
    path_cost: float = 0


@dataclass(frozen=True)
class SearchResult:
    algorithm: str
    start: Cell
    goal: Cell
    path: tuple[Cell, ...] | None  # includes start and goal; None = no path
    cost: float | None  # minutes, including turns and the attachment's setup
    expanded_cells: tuple[Cell, ...]  # cell of every expanded state, in order
    runtime_ms: float
    attachment: str = "basic"
    diagonal: bool = False
    distance: float | None = None  # in cell lengths
    turns: int | None = None  # changes of heading
    diagonals: int | None = None  # diagonal moves

    @property
    def found(self) -> bool:
        return self.path is not None

    @property
    def moves(self) -> int | None:
        return None if self.path is None else len(self.path) - 1

    @property
    def expanded(self) -> int:
        return len(self.expanded_cells)


def expand(problem: RouteProblem, node: Node) -> Iterator[Node]:
    for action in problem.actions(node.state):
        successor = problem.result(node.state, action)
        step = problem.action_cost(node.state, action, successor)
        yield Node(successor, node, node.path_cost + step)


def best_first_search(
    problem: RouteProblem,
    priority: Callable[[Node], tuple[float, ...]],
    expanded: list[Cell],
    reopen: bool = True,
) -> Node | None:
    """Fig. 3.7. ``priority`` is the evaluation function f, with tie-breakers.

    With ``reopen``, a state is put on the frontier again whenever a cheaper
    path to it is found; its older entry is then outdated and is skipped.
    """
    root = Node(problem.initial)
    order = count()  # final tie-break: first in, first out
    frontier = [(priority(root), next(order), root)]
    reached = {root.state: root}
    while frontier:
        node = heapq.heappop(frontier)[-1]
        if reached[node.state] is not node:
            continue
        if problem.is_goal(node.state):
            return node
        expanded.append(node.state[0])
        for child in expand(problem, node):
            known = reached.get(child.state)
            if known is None or (reopen and child.path_cost < known.path_cost):
                reached[child.state] = child
                heapq.heappush(frontier, (priority(child), next(order), child))
    return None


def breadth_first_search(
    problem: RouteProblem, expanded: list[Cell]
) -> Node | None:
    root = Node(problem.initial)
    frontier = deque([root])
    reached = {root.state}
    while frontier:
        node = frontier.popleft()
        if problem.is_goal(node.state):
            return node
        expanded.append(node.state[0])
        for child in expand(problem, node):
            if child.state not in reached:
                reached.add(child.state)
                frontier.append(child)
    return None


def depth_first_search(
    problem: RouteProblem, expanded: list[Cell]
) -> Node | None:
    """Graph-search version: no state is expanded twice, so it terminates."""
    frontier = [Node(problem.initial)]
    visited: set[State] = set()
    while frontier:
        node = frontier.pop()
        if node.state in visited:
            continue
        if problem.is_goal(node.state):
            return node
        visited.add(node.state)
        expanded.append(node.state[0])
        # Reversed, so that the first action is on top of the stack.
        for child in reversed(list(expand(problem, node))):
            if child.state not in visited:
                frontier.append(child)
    return None


def uniform_cost_search(
    problem: RouteProblem, expanded: list[Cell]
) -> Node | None:
    """f(n) = g(n)"""
    return best_first_search(problem, lambda n: (n.path_cost,), expanded)


def greedy_best_first_search(
    problem: RouteProblem, expanded: list[Cell]
) -> Node | None:
    """f(n) = h(n)

    A cheaper path to a known state does not change h, so states are not
    reopened. This keeps the O(|V|) bound given in Sec. 3.5.1.
    """
    return best_first_search(
        problem, lambda n: (problem.h(n.state),), expanded, reopen=False
    )


def astar_search(problem: RouteProblem, expanded: list[Cell]) -> Node | None:
    """f(n) = g(n) + h(n); equal f is resolved in favour of the smaller h."""

    def priority(node: Node) -> tuple[float, ...]:
        h = problem.h(node.state)
        return node.path_cost + h, h

    return best_first_search(problem, priority, expanded)


# -- flood fill (Micromouse) ---------------------------------------------------
def flood(problem: RouteProblem, expanded: list[Cell]) -> dict[State, float]:
    """Cost-to-go of every state from which the goal can be reached.

    The Micromouse flood fill: the goal gets 0, and the values flow outwards
    through the open passages. With all costs 1 this is the classic counting
    flood (a breadth-first search from the goal); with weights, turns and
    diagonals it is a uniform-cost search run backwards from the goal. The
    whole reachable maze is flooded, so the values serve any start cell.
    """
    order = count()
    frontier = []
    best: dict[State, float] = {}
    for state in problem.goal_states():
        best[state] = 0.0
        frontier.append((0.0, next(order), state))
    values: dict[State, float] = {}
    while frontier:
        value, _, state = heapq.heappop(frontier)
        if state in values:
            continue
        values[state] = value
        expanded.append(state[0])
        for before, cost in problem.predecessors(state):
            new = value + cost
            if before not in values and new < best.get(before, float("inf")):
                best[before] = new
                heapq.heappush(frontier, (new, next(order), before))
    return values


def descend(
    problem: RouteProblem,
    node: Node,
    value: Callable[[State], float | None],
) -> Node | None:
    """Follow the flood values downhill from ``node`` to the goal.

    In every state the robot takes the move with the smallest move cost plus
    value of the next state; equal totals go to the first action in the fixed
    order. Returns None if no neighbour has a value (the goal is unreachable).
    """
    while not problem.is_goal(node.state):
        options = []
        for i, action in enumerate(problem.actions(node.state)):
            successor = problem.result(node.state, action)
            rest = value(successor)
            if rest is not None:
                step = problem.action_cost(node.state, action, successor)
                options.append((step + rest, i, successor, step))
        if not options:
            return None
        _, _, successor, step = min(options)
        node = Node(successor, node, node.path_cost + step)
    return node


def flood_fill(problem: RouteProblem, expanded: list[Cell]) -> Node | None:
    """Flood the known map from the goal, then run downhill from the start."""
    if problem.is_goal(problem.initial):
        return Node(problem.initial)
    values = flood(problem, expanded)
    return descend(problem, Node(problem.initial), values.get)


def flood_fill_explore(problem: RouteProblem, expanded: list[Cell]) -> Node | None:
    """Micromouse search run: walls and obstacles are unknown at the start.

    The robot knows the size of the maze, the floor weights and the positions
    of the stations, and assumes that every passage is open. In each cell its
    sensors see the walls around it and its eight neighbours. It floods its
    current belief, moves one cell downhill and floods again whenever what it
    has seen contradicts the values (the value of its cell is no longer the
    best move cost plus value of a neighbour). The returned path is the walk
    it actually drove, detours included.

    Turning is ignored while flooding (as in a real search run) but counted
    in the cost of the walk.
    """
    grid = problem.grid
    seen_walls: set[frozenset[Cell]] = set()
    blocked: set[Cell] = set()

    def is_free(cell: Cell) -> bool:
        return grid.in_bounds(cell) and cell not in blocked

    def has_wall(a: Cell, b: Cell) -> bool:
        return frozenset((a, b)) in seen_walls

    belief = _Belief(grid, problem.goal, problem.movement, is_free, has_wall)

    def sense(cell: Cell) -> set[Cell]:
        """Look around; return the cells whose moves may have changed."""
        r, c = cell
        around = [(r + dr, c + dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1)]
        changed: set[Cell] = set()
        for x in around:
            if grid.in_bounds(x) and not grid.is_free(x) and x not in blocked:
                blocked.add(x)
                changed.update((x[0] + dr, x[1] + dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1))
        for x in around[1::2] + [cell]:  # the cell and its 4 neighbours
            for _, delta in DIRECTIONS[:4]:
                y = (x[0] + delta[0], x[1] + delta[1])
                item = frozenset((x, y))
                if grid.in_bounds(x) and grid.has_wall(x, y) and item not in seen_walls:
                    seen_walls.add(item)
                    # Diagonal moves around both cells are affected too.
                    changed.update(
                        (z[0] + dr, z[1] + dc)
                        for z in (x, y)
                        for dr in (-1, 0, 1)
                        for dc in (-1, 0, 1)
                    )
        return changed

    node = Node(problem.initial)
    values: dict[Cell, float] = {}
    limit = 4 * grid.height * grid.width
    for _ in range(limit):
        if problem.is_goal(node.state):
            return node
        cell = node.state[0]
        changed = sense(cell) | {cell}
        if any(not belief.consistent(x, values) for x in changed):
            values = belief.flood(expanded)
            if cell not in values:
                return None  # unreachable even with every unseen passage open
        flat = dict(belief.moves(cell))  # neighbour -> move cost without turning
        best = belief.best(flat, values)
        # Only moves that go downhill on the flood; among them the quickest
        # one, turning included, so the robot prefers to keep its heading.
        options = []
        for i, action in enumerate(problem.actions(node.state)):
            successor = problem.result(node.state, action)
            target = successor[0]
            if target in values and flat[target] + values[target] <= best + 1e-9:
                step = problem.action_cost(node.state, action, successor)
                options.append((step, i, successor))
        step, _, successor = min(options)
        node = Node(successor, node, node.path_cost + step)
    raise RuntimeError("Exploration did not finish.")  # cannot happen


class _Belief:
    """The maze as the exploring robot believes it to be."""

    def __init__(self, grid, goal, movement, is_free, has_wall) -> None:
        self.grid, self.goal, self.kit = grid, goal, movement.attachment
        self.directions = [delta for _, delta in movement.directions]
        self.is_free, self.has_wall = is_free, has_wall

    def cell_time(self, cell: Cell) -> float:
        # An obstacle not seen yet is assumed to be the cheapest floor.
        grid = self.grid
        weight = grid.cost(cell) if grid.is_free(cell) else grid.min_cost
        return self.kit.cell_time(weight)

    def moves(self, cell: Cell) -> Iterator[tuple[Cell, float]]:
        for delta in self.directions:
            target = allowed_step(cell, delta, self.is_free, self.has_wall)
            if target is not None:
                length = SQRT2 if delta[0] and delta[1] else 1.0
                yield target, length * self.cell_time(target)

    @staticmethod
    def best(moves: dict[Cell, float], values: dict[Cell, float]) -> float | None:
        totals = [cost + values[t] for t, cost in moves.items() if t in values]
        return min(totals, default=None)

    def consistent(self, cell: Cell, values: dict[Cell, float]) -> bool:
        """Is the value of ``cell`` still the best move cost plus value?"""
        if not values:
            return False  # nothing flooded yet
        if cell == self.goal or cell not in values:
            return True  # unreachable cells cannot become reachable
        if not self.is_free(cell):
            return False  # it turned out to be an obstacle
        best = self.best(dict(self.moves(cell)), values)
        return best is not None and values[cell] >= best - 1e-9

    def flood(self, expanded: list[Cell]) -> dict[Cell, float]:
        """Uniform-cost flood from the goal; moves are symmetric here."""
        values: dict[Cell, float] = {}
        frontier = [(0.0, self.goal)]
        while frontier:
            value, cell = heapq.heappop(frontier)
            if cell in values:
                continue
            values[cell] = value
            expanded.append(cell)
            for before, _ in self.moves(cell):
                # Entering ``cell`` from ``before`` costs the same as the
                # reverse move except for the weight of the cell entered.
                length = SQRT2 if before[0] != cell[0] and before[1] != cell[1] else 1
                cost = length * self.cell_time(cell)
                if before not in values:
                    heapq.heappush(frontier, (value + cost, before))
        return values


ALGORITHMS: dict[str, Callable[[RouteProblem, list[Cell]], Node | None]] = {
    "BFS": breadth_first_search,
    "DFS": depth_first_search,
    "UCS": uniform_cost_search,
    "Greedy": greedy_best_first_search,
    "A*": astar_search,
    "Flood Fill": flood_fill,
    "Explore": flood_fill_explore,
}

#: Algorithms that always return a minimum-cost route.
OPTIMAL_ALGORITHMS = ("A*", "UCS", "Flood Fill")


def find_route(
    grid: GridMap,
    start: Cell,
    goal: Cell,
    algorithm: str = "A*",
    movement: Movement = Movement(),
) -> SearchResult:
    """Run one algorithm and report the route and its statistics."""
    if algorithm not in ALGORITHMS:
        raise ValueError(
            f"Unknown algorithm {algorithm!r}; choose from {list(ALGORITHMS)}."
        )
    problem = RouteProblem(grid, start, goal, movement)
    search = ALGORITHMS[algorithm]
    expanded: list[Cell] = []

    began = time.perf_counter()
    node = search(problem, expanded)
    runtime_ms = (time.perf_counter() - began) * 1000
    return make_result(algorithm, problem, node, expanded, runtime_ms)


def make_result(
    algorithm: str,
    problem: RouteProblem,
    node: Node | None,
    expanded: list[Cell],
    runtime_ms: float,
) -> SearchResult:
    path: tuple[Cell, ...] | None = None
    cost: float | None = None
    geometry = None
    if node is not None:
        cells = []
        step: Node | None = node
        while step is not None:
            cells.append(step.state[0])
            step = step.parent
        path = tuple(reversed(cells))
        geometry = shape(path)
        cost = node.path_cost + (problem.kit.setup if geometry.moves else 0)
    return SearchResult(
        algorithm,
        problem.initial[0],
        problem.goal,
        path,
        cost,
        tuple(expanded),
        runtime_ms,
        problem.kit.id,
        problem.movement.diagonal,
        None if geometry is None else geometry.distance,
        None if geometry is None else geometry.turns,
        None if geometry is None else geometry.diagonals,
    )

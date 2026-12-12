"""Module 1: robot path planning as state-space search.

The five algorithms follow Russell & Norvig (4th ed., Global Edition), Ch. 3:
BEST-FIRST-SEARCH (Fig. 3.7) instantiated as UCS, Greedy and A*, plus BFS with
a FIFO queue (Fig. 3.9) and DFS with a LIFO stack (Sec. 3.4.3).

Measuring conventions, identical for all five algorithms:

* The goal test is applied when a node is removed from the frontier.
* A node counts as *expanded* when its successors are generated, so the goal
  node itself is not counted, and neither are outdated frontier entries.
* Successors are generated in the order Up, Down, Left, Right.
* The clock covers the search only: no file access and no drawing.
"""

from __future__ import annotations

import heapq
import time
from collections import deque
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from itertools import count

from .grid import MOVES, Cell, GridMap


class RouteProblem:
    """Search problem: travel from ``start`` to ``goal`` on a grid map.

    State: the robot's cell. Nothing is precomputed: the graph is implicit in
    ``actions`` and ``result``, which read the map.
    """

    def __init__(self, grid: GridMap, start: Cell, goal: Cell) -> None:
        for name, cell in (("Start", start), ("Goal", goal)):
            if not grid.in_bounds(cell):
                raise ValueError(f"{name} {cell} is outside the map.")
            if not grid.is_free(cell):
                raise ValueError(f"{name} {cell} is an obstacle.")
        self.grid = grid
        self.initial = start
        self.goal = goal

    def actions(self, state: Cell) -> list[str]:
        return [
            action
            for action in MOVES
            if self.grid.is_free(self.result(state, action))
        ]

    def result(self, state: Cell, action: str) -> Cell:
        dr, dc = MOVES[action]
        return state[0] + dr, state[1] + dc

    def action_cost(self, state: Cell, action: str, successor: Cell) -> float:
        return self.grid.cost(successor)

    def is_goal(self, state: Cell) -> bool:
        return state == self.goal

    def h(self, state: Cell) -> float:
        """Manhattan distance times the cheapest cell cost on the map.

        Consistent (hence admissible): one move changes the distance by at
        most 1 and never costs less than ``min_cost``.
        """
        distance = abs(state[0] - self.goal[0]) + abs(state[1] - self.goal[1])
        return distance * self.grid.min_cost


@dataclass(slots=True, eq=False)
class Node:
    state: Cell
    parent: Node | None = None
    path_cost: float = 0


@dataclass(frozen=True)
class SearchResult:
    algorithm: str
    start: Cell
    goal: Cell
    path: tuple[Cell, ...] | None  # includes start and goal; None = no path
    cost: float | None
    expanded_cells: tuple[Cell, ...]  # in order of expansion
    runtime_ms: float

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
        expanded.append(node.state)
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
        expanded.append(node.state)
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
    visited: set[Cell] = set()
    while frontier:
        node = frontier.pop()
        if node.state in visited:
            continue
        if problem.is_goal(node.state):
            return node
        visited.add(node.state)
        expanded.append(node.state)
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


ALGORITHMS: dict[str, Callable[[RouteProblem, list[Cell]], Node | None]] = {
    "BFS": breadth_first_search,
    "DFS": depth_first_search,
    "UCS": uniform_cost_search,
    "Greedy": greedy_best_first_search,
    "A*": astar_search,
}

#: Algorithms that always return a minimum-cost route.
OPTIMAL_ALGORITHMS = ("A*", "UCS")


def find_route(
    grid: GridMap, start: Cell, goal: Cell, algorithm: str = "A*"
) -> SearchResult:
    """Run one algorithm and report the route and its statistics."""
    if algorithm not in ALGORITHMS:
        raise ValueError(
            f"Unknown algorithm {algorithm!r}; choose from {list(ALGORITHMS)}."
        )
    problem = RouteProblem(grid, start, goal)
    search = ALGORITHMS[algorithm]
    expanded: list[Cell] = []

    began = time.perf_counter()
    node = search(problem, expanded)
    runtime_ms = (time.perf_counter() - began) * 1000

    path: tuple[Cell, ...] | None = None
    cost: float | None = None
    if node is not None:
        cost = node.path_cost
        cells = []
        step: Node | None = node
        while step is not None:
            cells.append(step.state)
            step = step.parent
        path = tuple(reversed(cells))
    return SearchResult(
        algorithm, start, goal, path, cost, tuple(expanded), runtime_ms
    )

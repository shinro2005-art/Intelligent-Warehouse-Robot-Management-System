"""Speed optimisation: the fastest route is not always the shortest one.

At the All Japan Micromouse Contest 2017 the winner, Red Comet, did not run the
shortest path through the maze. Its route was about 5.5 m longer but had long
straights and diagonals and fewer slow turns, so it reached the goal first.

``race`` reproduces this comparison on any map: the *shortest* route (minimum
distance; among equally short routes the quickest one, as a rival that runs
the shortest path as fast as it can) against the *fastest* route (minimum
travel time, found by A*). ``compare_attachments`` finds the attachment that
makes a trip quickest.
"""

from __future__ import annotations

import heapq
import time
from dataclasses import dataclass
from itertools import count

from .grid import DIRECTION_INDEX, DIRECTIONS, Cell, GridMap, move_length
from .motion import ATTACHMENTS, Movement
from .search import Node, RouteProblem, SearchResult, find_route, make_result

EPSILON = 1e-9


def shortest_route(
    grid: GridMap, start: Cell, goal: Cell, movement: Movement = Movement()
) -> SearchResult:
    """Uniform-cost search on the pair (distance, time), compared in order."""
    problem = RouteProblem(grid, start, goal, movement)
    expanded: list[Cell] = []
    began = time.perf_counter()
    order = count()
    root = Node(problem.initial)
    keys = {root.state: (0.0, 0.0)}
    nodes = {root.state: root}
    frontier = [((0.0, 0.0), next(order), root)]
    found = None
    while frontier:
        key, _, node = heapq.heappop(frontier)
        if nodes[node.state] is not node:
            continue
        if problem.is_goal(node.state):
            found = node
            break
        expanded.append(node.state[0])
        for action in problem.actions(node.state):
            successor = problem.result(node.state, action)
            delta = DIRECTIONS[DIRECTION_INDEX[action]][1]
            new = (
                round(key[0] + move_length(delta), 9),  # exact ties stay ties
                key[1] + problem.action_cost(node.state, action, successor),
            )
            if successor not in keys or new < keys[successor]:
                keys[successor] = new
                child = Node(successor, node, new[1])
                nodes[successor] = child
                heapq.heappush(frontier, (new, next(order), child))
    runtime_ms = (time.perf_counter() - began) * 1000
    return make_result("Shortest", problem, found, expanded, runtime_ms)


@dataclass(frozen=True)
class Race:
    shortest: SearchResult
    fastest: SearchResult

    @property
    def longer_but_faster(self) -> bool:
        """The Red Comet effect: the quickest route is not a shortest one."""
        s, f = self.shortest, self.fastest
        return (
            s.found
            and f.distance > s.distance + EPSILON
            and f.cost < s.cost - EPSILON
        )

    @property
    def extra_distance(self) -> float:
        return self.fastest.distance - self.shortest.distance

    @property
    def time_saved(self) -> float:
        return self.shortest.cost - self.fastest.cost


def race(
    grid: GridMap, start: Cell, goal: Cell, movement: Movement = Movement()
) -> Race:
    return Race(
        shortest_route(grid, start, goal, movement),
        find_route(grid, start, goal, "A*", movement),
    )


def compare_attachments(
    grid: GridMap, start: Cell, goal: Cell, diagonal: bool = False
) -> dict[str, SearchResult]:
    """The fastest route with every attachment, quickest first."""
    results = {
        kit.id: find_route(grid, start, goal, "A*", Movement(kit, diagonal))
        for kit in ATTACHMENTS.values()
    }
    order = list(ATTACHMENTS)
    return dict(
        sorted(
            results.items(),
            key=lambda item: (
                item[1].cost if item[1].found else float("inf"),
                order.index(item[0]),
            ),
        )
    )

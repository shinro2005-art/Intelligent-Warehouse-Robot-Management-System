"""Random Micromouse-style mazes with weights, obstacles and pickups.

    python -m warehouse maze --size 16 --seed 7 -o data/scenarios/my_maze.json

1. A *perfect* maze is carved with a randomised depth-first search: every
   cell is reachable and there is exactly one route between two cells.
2. A share of the remaining walls (``openness``) is removed. This creates
   loops, so routes can be compared, and open 2 x 2 blocks for diagonal moves.
3. Some cells become obstacles (``obstacles``), but only where they do not
   cut off any part of the maze: every free cell stays reachable. Obstacles
   that close off pickups can then be added by hand in the simulator.
4. Every free cell gets a random integer weight from ``weights``; the depot
   and the pickups keep the station cost of 1 minute. With ``zones`` the maze
   has three environments instead: a smooth floor (weights 1-2) in the
   bottom-left quarter, a rough one (6-9) in the top-right quarter and the
   ``weights`` range elsewhere.
5. The depot is in the bottom-left corner, as the start of a Micromouse maze.
   Pickups go to random cells anywhere in the maze.
6. Slot durations are 25 % above the longest round trip, so the timetable is
   usually feasible and can be made infeasible by editing.
"""

from __future__ import annotations

import math
import random
from collections import deque
from string import ascii_uppercase
from typing import Any

from .grid import DEPOT, MOVES, NORMAL, OBSTACLE, Cell, wall
from .motion import AUTO

LABELS = [x for x in ascii_uppercase if x != DEPOT]


def carve(rng: random.Random, n_rows: int, n_columns: int) -> set[frozenset[Cell]]:
    """Walls of a perfect maze (randomised depth-first search)."""
    walls = set()
    for r in range(n_rows):
        for c in range(n_columns):
            if r + 1 < n_rows:
                walls.add(wall((r, c), (r + 1, c)))
            if c + 1 < n_columns:
                walls.add(wall((r, c), (r, c + 1)))
    start = (n_rows - 1, 0)
    seen = {start}
    stack = [start]
    while stack:
        r, c = stack[-1]
        options = [
            (r + dr, c + dc)
            for dr, dc in MOVES.values()
            if 0 <= r + dr < n_rows
            and 0 <= c + dc < n_columns
            and (r + dr, c + dc) not in seen
        ]
        if not options:
            stack.pop()
            continue
        nxt = rng.choice(options)
        walls.discard(wall((r, c), nxt))
        seen.add(nxt)
        stack.append(nxt)
    return walls


def reachable(rows: list[str], walls: set[frozenset[Cell]], start: Cell) -> set[Cell]:
    """Cells the depot can reach with orthogonal moves."""
    seen = {start}
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        for dr, dc in MOVES.values():
            cell = (r + dr, c + dc)
            if (
                0 <= cell[0] < len(rows)
                and 0 <= cell[1] < len(rows[0])
                and rows[cell[0]][cell[1]] != OBSTACLE
                and cell not in seen
                and wall((r, c), cell) not in walls
            ):
                seen.add(cell)
                queue.append(cell)
    return seen


def random_maze(
    size: int | tuple[int, int] = 16,
    seed: int | str | None = None,
    openness: float = 0.15,
    obstacles: float = 0.03,
    weights: tuple[int, int] = (1, 9),
    pickups: int = 5,
    robots: int = 3,
    slots: int = 3,
    diagonal: bool = True,
    attachment: str = AUTO,
    zones: bool = False,
) -> dict[str, Any]:
    """A complete scenario document; ``Scenario.from_dict`` reads it."""
    n_rows, n_columns = (size, size) if isinstance(size, int) else size
    if n_rows < 2 or n_columns < 2:
        raise ValueError("A maze needs at least 2 x 2 cells.")
    if not 0 <= openness <= 1 or not 0 <= obstacles < 1:
        raise ValueError("Openness and obstacle share must be between 0 and 1.")
    low, high = weights
    if not 1 <= low <= high:
        raise ValueError("Weights must satisfy 1 <= lowest <= highest.")
    if not 1 <= pickups <= len(LABELS):
        raise ValueError(f"Between 1 and {len(LABELS)} pickups are possible.")
    rng = random.Random(seed)

    walls = carve(rng, n_rows, n_columns)
    for item in sorted(walls, key=sorted):
        if rng.random() < openness:
            walls.discard(item)

    depot = (n_rows - 1, 0)
    grid = [[NORMAL] * n_columns for _ in range(n_rows)]
    grid[depot[0]][depot[1]] = DEPOT
    cells = [(r, c) for r in range(n_rows) for c in range(n_columns) if (r, c) != depot]
    wanted = round(obstacles * len(cells))
    free = len(cells) + 1
    for r, c in rng.sample(cells, len(cells)):
        if wanted == 0:
            break
        grid[r][c] = OBSTACLE
        if len(reachable(["".join(row) for row in grid], walls, depot)) == free - 1:
            free -= 1
            wanted -= 1
        else:  # it would cut something off
            grid[r][c] = NORMAL
    rows = ["".join(row) for row in grid]
    area = sorted(reachable(rows, walls, depot) - {depot})
    if len(area) < pickups:
        raise ValueError("Too few free cells for the pickups.")
    labels = LABELS[:pickups]
    for label, (r, c) in zip(labels, rng.sample(area, pickups)):
        grid[r][c] = label
    rows = ["".join(row) for row in grid]

    def floor(r: int, c: int) -> int:
        if zones and r >= n_rows // 2 and c < n_columns // 2:
            return rng.randint(1, 2)
        if zones and r < n_rows // 2 and c >= n_columns // 2:
            return rng.randint(6, 9)
        return rng.randint(low, high)

    weight_rows = [
        [floor(r, c) if symbol in (NORMAL, OBSTACLE) else None for c, symbol in enumerate(row)]
        for r, row in enumerate(rows)
    ]
    doc: dict[str, Any] = {
        "name": f"Random maze {n_rows} x {n_columns} (seed {seed})",
        "description": (
            f"Generated: openness {openness:g}, obstacles {obstacles:g}, "
            f"weights {low}-{high}{', zones' if zones else ''}, {pickups} pickups."
        ),
        "map": rows,
        "walls": sorted([*a, *b] for a, b in (sorted(w) for w in walls)),
        "weights": weight_rows,
        "movement": {"diagonal": diagonal, "attachment": attachment},
        "slots": [1] * slots,
        "robots": [{"id": f"R{i}"} for i in range(1, robots + 1)],
        "tasks": [{"id": label, "pickup": label} for label in labels],
    }
    doc["slots"] = [_slot_length(doc)] * slots
    return doc


def _slot_length(doc: dict[str, Any]) -> int:
    from .planner import round_trip  # late import: the planner needs scenario
    from .scenario import Scenario

    scenario = Scenario.from_dict(doc)
    longest = max(
        round_trip(scenario, task.pickup).cost or 0 for task in scenario.tasks
    )
    return max(math.ceil(longest * 1.25), 1)


def red_comet_maze(seed: int = 2017) -> dict[str, Any]:
    """A 16 x 16 maze in which the fastest route is not the shortest one.

    Inspired by Red Comet's winning run in 2017 (the maze itself is made up).
    From the depot in the bottom-left corner two routes lead to pickup A:

    * a *staircase* of 14 cells straight towards A. It is the shortest route,
      but it turns 90 degrees after every cell, and its walls rule out any
      diagonal move;
    * along the bottom corridor and then diagonally across an open hall:
      about 70 % longer, but with only two turns.

    The rest of the maze is a random perfect maze with pickups B, C and D,
    connected to the hall through a single gap.
    """
    rng = random.Random(seed)
    n = 16
    depot, goal = (15, 0), (8, 7)
    stair = [(14, 0)]
    for k in range(7):
        stair += [(14 - k, 1 + k), (13 - k, 1 + k)]
    stair = stair[:-1]  # ends at (8, 6), next to A
    corridor = [(15, c) for c in range(n)]
    hall = [(r, c) for r in range(8, 15) for c in range(7, n)]
    # Cells between the staircase and the corridor become shelves.
    shelves = [
        (r, c)
        for r in range(9, 15)
        for c in range(2, 7)
        if c > 14 - r and (r, c) not in stair
    ]
    region: dict[Cell, str] = {}
    for name, cells in (
        ("corridor", corridor), ("stair", stair), ("hall", hall), ("shelf", shelves)
    ):  # fmt: skip
        region.update(dict.fromkeys(cells, name))
    region[depot] = "start"
    region[goal] = "goal"
    rest = [(r, c) for r in range(n) for c in range(n) if (r, c) not in region]

    open_pairs = {
        ("start", "corridor"), ("start", "stair"), ("corridor", "corridor"),
        ("stair", "stair"), ("stair", "goal"), ("hall", "hall"), ("hall", "goal"),
    }  # fmt: skip
    walls = set()
    for r in range(n):
        for c in range(n):
            for other in ((r + 1, c), (r, c + 1)):
                if other[0] >= n or other[1] >= n:
                    continue
                kinds = (region.get((r, c), "rest"), region.get(other, "rest"))
                if kinds not in open_pairs and kinds[::-1] not in open_pairs:
                    walls.add(wall((r, c), other))
    # The corridor reaches the hall only at its right end.
    walls -= {wall((15, 14), (14, 14)), wall((15, 15), (14, 15))}

    # A random perfect maze in the rest, joined to the hall by one gap.
    seen = {rest[0]}
    stack = [rest[0]]
    inside = set(rest)
    while stack:
        r, c = stack[-1]
        options = [
            (r + dr, c + dc)
            for dr, dc in MOVES.values()
            if (r + dr, c + dc) in inside and (r + dr, c + dc) not in seen
        ]
        if not options:
            stack.pop()
            continue
        nxt = rng.choice(options)
        walls.discard(wall((r, c), nxt))
        seen.add(nxt)
        stack.append(nxt)
    walls.discard(wall((7, 15), (8, 15)))

    grid = [[NORMAL] * n for _ in range(n)]
    for r, c in shelves:
        grid[r][c] = OBSTACLE
    grid[depot[0]][depot[1]] = DEPOT
    grid[goal[0]][goal[1]] = "A"
    for label, (r, c) in zip("BCD", [(0, 0), (2, 12), (5, 3)]):
        grid[r][c] = label
    rows = ["".join(row) for row in grid]
    weight_rows = []
    for r, row in enumerate(rows):
        line = []
        for c, symbol in enumerate(row):
            if symbol not in (NORMAL, OBSTACLE):
                line.append(None)
            elif region.get((r, c), "rest") == "rest":
                line.append(rng.randint(1, 9))
            else:
                line.append(rng.randint(1, 3))  # the racing floor
        weight_rows.append(line)
    doc: dict[str, Any] = {
        "name": "Red Comet: the longer route is faster",
        "description": (
            "Pickup A can be reached by a short staircase with 13 turns or by "
            "a route about 70 % longer with long straights and diagonals. "
            "With jet thrust the longer route wins; without attachment the "
            "shorter one does. Try both in the race command or the simulator."
        ),
        "map": rows,
        "walls": sorted([*a, *b] for a, b in (sorted(w) for w in walls)),
        "weights": weight_rows,
        "movement": {"diagonal": True, "attachment": "jet"},
        "slots": [1, 1, 1],
        "robots": [{"id": "R1"}, {"id": "R2"}],
        "tasks": [{"id": x, "pickup": x} for x in "ABCD"],
    }
    doc["slots"] = [_slot_length(doc)] * 3
    return doc

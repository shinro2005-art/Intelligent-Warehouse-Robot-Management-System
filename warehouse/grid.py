"""Two-dimensional warehouse map, optionally a Micromouse-style maze.

Map symbols: ``S`` depot, ``.`` normal cell, ``~`` slow cell, ``#`` obstacle,
any other letter = pickup location with that label.

On top of the cells a map can have

* **walls**: thin walls on the edge between two neighbouring cells, as in a
  Micromouse maze. Obstacle cells still exist and block the whole cell.
* **weights**: an individual weight for any cell, instead of the two fixed
  costs of normal and slow cells. ``None`` keeps the cost given by the symbol.

A maze can be written as ASCII art (see ``parse_maze``)::

    +---+---+---+
    | S     | A |
    +   +---+   +
    | 3   ~     |
    +---+---+---+
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

Cell = tuple[int, int]  # (row, column), zero-based
Wall = frozenset[Cell]  # the two cells on either side of the wall

DEPOT = "S"
NORMAL = "."
SLOW = "~"
OBSTACLE = "#"

#: Depot and pickup cells take one minute to enter unless a weight is given.
STATION_COST = 1

#: All directions in the fixed order used by every algorithm. The index of a
#: direction in this tuple is the robot's *heading* after such a move.
DIRECTIONS: tuple[tuple[str, Cell], ...] = (
    ("Up", (-1, 0)),
    ("Down", (1, 0)),
    ("Left", (0, -1)),
    ("Right", (0, 1)),
    ("Up-Left", (-1, -1)),
    ("Up-Right", (-1, 1)),
    ("Down-Left", (1, -1)),
    ("Down-Right", (1, 1)),
)
#: Orthogonal moves only (the project brief).
MOVES: dict[str, Cell] = dict(DIRECTIONS[:4])
DIAGONAL_MOVES: dict[str, Cell] = dict(DIRECTIONS[4:])
DIRECTION_INDEX = {name: i for i, (name, _) in enumerate(DIRECTIONS)}
SQRT2 = math.sqrt(2)


class MapError(ValueError):
    """The map is malformed."""


def move_length(delta: Cell) -> float:
    """1 for an orthogonal move, sqrt(2) for a diagonal one."""
    return SQRT2 if delta[0] and delta[1] else 1.0


def wall(a: Cell, b: Cell) -> Wall:
    return frozenset((tuple(a), tuple(b)))


def allowed_step(
    cell: Cell,
    delta: Cell,
    is_free: Callable[[Cell], bool],
    has_wall: Callable[[Cell, Cell], bool],
) -> Cell | None:
    """The cell reached by ``delta``, or None if the move is not allowed.

    An orthogonal move needs a free target and no wall in between. A diagonal
    move must not cut a corner: both cells beside it must be free, and none of
    the four edges around the corner may carry a wall. The robot then crosses
    an open 2 x 2 block, so it never touches a wall or an obstacle.
    """
    r, c = cell
    dr, dc = delta
    target = (r + dr, c + dc)
    if not is_free(target):
        return None
    if dr and dc:
        side_a, side_b = (r + dr, c), (r, c + dc)
        if not (is_free(side_a) and is_free(side_b)):
            return None
        for x, y in ((cell, side_a), (side_a, target), (cell, side_b), (side_b, target)):
            if has_wall(x, y):
                return None
    elif has_wall(cell, target):
        return None
    return target


@dataclass(frozen=True)
class GridMap:
    rows: tuple[str, ...]
    normal_cost: float = 1
    slow_cost: float = 5
    weights: tuple[tuple[float | None, ...], ...] | None = None
    walls: frozenset[Wall] = frozenset()
    pickups: dict[str, Cell] = field(init=False, compare=False)
    depot: Cell | None = field(init=False, compare=False)
    min_cost: float = field(init=False, compare=False)

    def __post_init__(self) -> None:
        if not self.rows or not self.rows[0]:
            raise MapError("The map is empty.")
        if self.normal_cost <= 0 or self.slow_cost <= 0:
            raise MapError("Movement costs must be positive.")

        width = len(self.rows[0])
        depot: Cell | None = None
        pickups: dict[str, Cell] = {}
        for r, row in enumerate(self.rows):
            if len(row) != width:
                raise MapError(
                    f"Row {r} has {len(row)} cells but row 0 has {width}."
                )
            for c, symbol in enumerate(row):
                if symbol in (NORMAL, SLOW, OBSTACLE):
                    continue
                if symbol == DEPOT:
                    if depot is not None:
                        raise MapError(f"Two depots: {depot} and {(r, c)}.")
                    depot = (r, c)
                elif symbol.isascii() and symbol.isalpha():
                    if symbol in pickups:
                        raise MapError(f"Pickup '{symbol}' appears twice.")
                    pickups[symbol] = (r, c)
                else:
                    raise MapError(f"Unknown symbol {symbol!r} at {(r, c)}.")
        self._check_weights()
        self._check_walls()

        # Frozen dataclass: derived fields are filled in once, here.
        object.__setattr__(self, "depot", depot)
        object.__setattr__(self, "pickups", pickups)
        costs = [
            self.cost((r, c))
            for r in range(self.height)
            for c in range(width)
            if self.is_free((r, c))
        ]
        object.__setattr__(self, "min_cost", min(costs, default=STATION_COST))

    def _check_weights(self) -> None:
        if self.weights is None:
            return
        if len(self.weights) != self.height or any(
            len(row) != self.width for row in self.weights
        ):
            raise MapError(
                f"The weights must form {self.height} rows of {self.width} values."
            )
        for r, row in enumerate(self.weights):
            for c, value in enumerate(row):
                if value is None:
                    continue
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not 0 < value < float("inf")
                ):
                    raise MapError(
                        f"Weight {value!r} at {(r, c)} is not a positive number."
                    )

    def _check_walls(self) -> None:
        for item in self.walls:
            cells = sorted(item)
            if len(cells) != 2 or not all(self.in_bounds(x) for x in cells):
                raise MapError(f"Wall {cells} is not between two cells of the map.")
            (r1, c1), (r2, c2) = cells
            if abs(r1 - r2) + abs(c1 - c2) != 1:
                raise MapError(f"Wall {cells} does not separate neighbouring cells.")

    @property
    def height(self) -> int:
        return len(self.rows)

    @property
    def width(self) -> int:
        return len(self.rows[0])

    def symbol(self, cell: Cell) -> str:
        return self.rows[cell[0]][cell[1]]

    def in_bounds(self, cell: Cell) -> bool:
        return 0 <= cell[0] < self.height and 0 <= cell[1] < self.width

    def is_free(self, cell: Cell) -> bool:
        return self.in_bounds(cell) and self.symbol(cell) != OBSTACLE

    def has_wall(self, a: Cell, b: Cell) -> bool:
        return bool(self.walls) and wall(a, b) in self.walls

    def step(self, cell: Cell, delta: Cell) -> Cell | None:
        """Target of a move from ``cell``, or None if the move is not allowed."""
        return allowed_step(cell, delta, self.is_free, self.has_wall)

    def cost(self, cell: Cell) -> float:
        """Weight of ``cell``: minutes for the basic robot to enter it."""
        symbol = self.symbol(cell)
        if symbol == OBSTACLE:
            raise MapError(f"Cell {cell} is an obstacle.")
        if self.weights is not None:
            value = self.weights[cell[0]][cell[1]]
            if value is not None:
                return value
        if symbol == NORMAL:
            return self.normal_cost
        if symbol == SLOW:
            return self.slow_cost
        return STATION_COST


# -- ASCII mazes ---------------------------------------------------------------
def parse_maze(lines: Iterable[str]) -> tuple[list[str], set[Wall]]:
    """Read a maze drawn as ASCII art; return the map rows and the walls.

    Every cell is three characters wide with its symbol in the middle (a blank
    is a normal cell). ``|`` between two cells and ``---`` below a cell are
    walls. The outer border is always closed, so it is not read.
    """
    lines = [line.rstrip() for line in lines]
    if len(lines) < 3 or len(lines) % 2 == 0:
        raise MapError("A maze needs 2 x rows + 1 lines.")
    width = max(len(line) for line in lines)
    if width < 5 or (width - 1) % 4:
        raise MapError("Each maze line needs 4 x columns + 1 characters.")
    lines = [line.ljust(width) for line in lines]
    n_rows, n_columns = (len(lines) - 1) // 2, (width - 1) // 4
    rows: list[str] = []
    walls: set[Wall] = set()
    for r in range(n_rows):
        text, below = lines[2 * r + 1], lines[2 * r + 2]
        symbols = []
        for c in range(n_columns):
            symbol = text[4 * c + 2]
            symbols.append(NORMAL if symbol == " " else symbol)
            if c + 1 < n_columns and text[4 * c + 4] not in " ":
                walls.add(wall((r, c), (r, c + 1)))
            if r + 1 < n_rows and below[4 * c + 1 : 4 * c + 4].strip():
                walls.add(wall((r, c), (r + 1, c)))
        rows.append("".join(symbols))
    return rows, walls


def draw_maze(
    rows: Iterable[str],
    walls: Iterable[Iterable[Cell]],
    marks: dict[Cell, str] | None = None,
) -> list[str]:
    """Inverse of ``parse_maze``. ``marks`` replaces the symbol of some cells."""
    rows = list(rows)
    walls = {wall(*pair) for pair in walls}
    marks = marks or {}
    n_rows, n_columns = len(rows), len(rows[0])
    lines = ["+---" * n_columns + "+"]
    for r in range(n_rows):
        text = "|"
        below = "+"
        for c in range(n_columns):
            symbol = marks.get((r, c), rows[r][c])
            text += f" {' ' if symbol == NORMAL else symbol} "
            closed = c + 1 == n_columns or wall((r, c), (r, c + 1)) in walls
            text += "|" if closed else " "
            closed = r + 1 == n_rows or wall((r, c), (r + 1, c)) in walls
            below += ("---" if closed else "   ") + "+"
        lines += [text, below]
    return lines

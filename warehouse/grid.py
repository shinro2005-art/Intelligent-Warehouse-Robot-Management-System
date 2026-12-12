"""Two-dimensional warehouse map.

Map symbols: ``S`` depot, ``.`` normal cell, ``~`` slow cell, ``#`` obstacle,
any other letter = pickup location with that label.
"""

from __future__ import annotations

from dataclasses import dataclass, field

Cell = tuple[int, int]  # (row, column), zero-based

DEPOT = "S"
NORMAL = "."
SLOW = "~"
OBSTACLE = "#"

#: Depot and pickup cells always take one minute to enter (project brief).
STATION_COST = 1

#: Legal moves in the fixed order used by every algorithm.
MOVES: dict[str, Cell] = {
    "Up": (-1, 0),
    "Down": (1, 0),
    "Left": (0, -1),
    "Right": (0, 1),
}


class MapError(ValueError):
    """The map is malformed."""


@dataclass(frozen=True)
class GridMap:
    rows: tuple[str, ...]
    normal_cost: float = 1
    slow_cost: float = 5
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

    def cost(self, cell: Cell) -> float:
        """Minutes needed to enter ``cell``."""
        symbol = self.symbol(cell)
        if symbol == OBSTACLE:
            raise MapError(f"Cell {cell} is an obstacle.")
        if symbol == NORMAL:
            return self.normal_cost
        if symbol == SLOW:
            return self.slow_cost
        return STATION_COST

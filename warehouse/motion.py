"""How fast a robot moves: attachments, turning and diagonal moves.

Travel time of one move into cell ``b``::

    turn time + length x weight(b) ** floor / speed

* ``length`` is 1 for an orthogonal move and sqrt(2) for a diagonal one.
* ``weight(b)`` is the floor weight of the cell (1 = smooth, higher = harder).
* ``floor`` says how much the floor matters to the attachment: 0 = not at all
  (it flies), 1 = proportionally (the project brief), above 1 = more than
  proportionally (fast wheels slip on a rough floor).
* ``speed`` is in cells per minute on a floor of weight 1.
* ``turn time`` is ``turn`` minutes per 45 degrees of change in heading. The
  first move of a route is free: the robot starts facing the right way.

Every route additionally takes ``setup`` minutes, for example for take-off and
landing. The *basic* attachment (speed 1, floor 1, no turn or setup time)
reproduces the cost model of the project brief exactly: entering a cell of
weight ``w`` takes ``w`` minutes.

The values of the catalogue are illustrative assumptions, chosen so that every
attachment is the fastest one in some environment.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .grid import DIRECTIONS, Cell, GridMap, move_length

NO_HEADING = -1  # the robot has not moved yet, or heading does not matter
AUTO = "auto"  # choose the fastest attachment for every trip

#: Compass position of every direction, in steps of 45 degrees.
_COMPASS = {(-1, 0): 0, (-1, 1): 1, (0, 1): 2, (1, 1): 3,
            (1, 0): 4, (1, -1): 5, (0, -1): 6, (-1, -1): 7}  # fmt: skip


@dataclass(frozen=True)
class Attachment:
    id: str
    name: str
    speed: float  # cells per minute on a floor of weight 1
    floor: float  # exponent of the floor weight; 0 = the floor does not matter
    turn: float  # minutes per 45 degrees of turning
    setup: float  # minutes once per route
    note: str

    def cell_time(self, weight: float) -> float:
        """Minutes to cross one cell length of a floor with this weight."""
        return weight**self.floor / self.speed


ATTACHMENTS: dict[str, Attachment] = {
    a.id: a
    for a in (
        Attachment(
            "basic", "No attachment", 1.0, 1.0, 0.0, 0.0,
            "The project brief's model: a cell of weight w takes w minutes.",
        ),
        Attachment(
            "wheels", "Racing wheels", 3.5, 1.5, 0.25, 0.0,
            "Fast on a smooth floor, slips and slows down on a rough one.",
        ),
        Attachment(
            "tracks", "Crawler tracks", 1.4, 0.25, 0.1, 0.0,
            "Hardly slowed down by a rough floor; turns on the spot.",
        ),
        Attachment(
            "drone", "Flight unit", 1.0, 0.0, 0.1, 6.0,
            "Flies over any floor; take-off and landing cost 6 minutes.",
        ),
        Attachment(
            "jet", "Jet thrust", 6.0, 0.5, 1.0, 1.0,
            "Very fast on straight lines, but every 45 degrees of turning "
            "costs a minute.",
        ),
    )
}  # fmt: skip
BASIC = ATTACHMENTS["basic"]


def attachment(name: str) -> Attachment:
    if name not in ATTACHMENTS:
        raise ValueError(
            f"Unknown attachment {name!r}; choose from "
            f"{', '.join([AUTO, *ATTACHMENTS])}."
        )
    return ATTACHMENTS[name]


@dataclass(frozen=True)
class Movement:
    """What the robot may do: its attachment and whether it moves diagonally."""

    attachment: Attachment = BASIC
    diagonal: bool = False

    @property
    def directions(self) -> tuple[tuple[str, Cell], ...]:
        return DIRECTIONS if self.diagonal else DIRECTIONS[:4]

    @property
    def tracks_heading(self) -> bool:
        """The heading is only part of the state when turning costs time."""
        return self.attachment.turn > 0


def turn_steps(before: int, after: int) -> int:
    """Turn between two headings in steps of 45 degrees (0 to 4)."""
    if before == NO_HEADING:
        return 0
    a = _COMPASS[DIRECTIONS[before][1]]
    b = _COMPASS[DIRECTIONS[after][1]]
    return min((a - b) % 8, (b - a) % 8)


def move_time(
    grid: GridMap, kit: Attachment, heading: int, direction: int, target: Cell
) -> float:
    """Minutes for one move in ``direction`` into ``target``, turn included."""
    length = move_length(DIRECTIONS[direction][1])
    turning = kit.turn * turn_steps(heading, direction) if kit.turn else 0.0
    return turning + length * kit.cell_time(grid.cost(target))


def direction_of(a: Cell, b: Cell) -> int:
    delta = (b[0] - a[0], b[1] - a[1])
    for i, (_, d) in enumerate(DIRECTIONS):
        if d == delta:
            return i
    raise ValueError(f"{a} and {b} are not neighbours.")


@dataclass(frozen=True)
class Shape:
    """Geometry of a route."""

    moves: int
    distance: float  # in cell lengths
    diagonals: int  # number of diagonal moves
    turns: int  # number of changes of heading
    turn_degrees: int


def shape(path: Sequence[Cell]) -> Shape:
    headings = [direction_of(a, b) for a, b in zip(path, path[1:])]
    steps = [turn_steps(a, b) for a, b in zip(headings, headings[1:])]
    return Shape(
        moves=len(headings),
        distance=sum(move_length(DIRECTIONS[h][1]) for h in headings),
        diagonals=sum(h >= 4 for h in headings),
        turns=sum(s > 0 for s in steps),
        turn_degrees=45 * sum(steps),
    )


def leg_times(
    grid: GridMap, path: Sequence[Cell], kit: Attachment, start: float = 0.0
) -> tuple[list[float], list[float]]:
    """Departure and arrival minute of every move of one route.

    ``arrivals[i]`` is the minute the robot reaches ``path[i]`` and
    ``departures[i]`` the minute it leaves it, after any setup or turn time.
    """
    arrivals, departures = [start], []
    heading = NO_HEADING
    for i, (a, b) in enumerate(zip(path, path[1:])):
        direction = direction_of(a, b)
        wait = kit.setup if i == 0 else 0.0
        if kit.turn:
            wait += kit.turn * turn_steps(heading, direction)
        departures.append(arrivals[-1] + wait)
        length = move_length(DIRECTIONS[direction][1])
        arrivals.append(departures[-1] + length * kit.cell_time(grid.cost(b)))
        heading = direction
    departures.append(arrivals[-1])
    return arrivals, departures

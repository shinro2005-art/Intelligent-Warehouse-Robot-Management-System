"""Generic finite-domain binary CSP solver.

Follows Russell & Norvig (4th ed., Global Edition), Ch. 5: BACKTRACKING-SEARCH
(Fig. 5.5), minimum-remaining-values (Sec. 5.3.1), forward checking and MAC
(Sec. 5.3.2), and AC-3 (Fig. 5.3). This module knows nothing about warehouses.

Counting conventions, identical for all methods:

* ``calls``: invocations of the recursive procedure, including the first one.
* ``backtracks``: values that were assigned and then retracted, whether the
  failure was noticed by inference or by a deeper recursive call.
* ``checks``: evaluations of a binary constraint between two values.
"""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Callable, Hashable, Iterable
from dataclasses import dataclass, field
from enum import Enum

Variable = Hashable
Value = Hashable
Relation = Callable[[Value, Value], bool]


class Status(str, Enum):
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"  # proved: the whole search space was covered
    TIMEOUT = "TIMEOUT"  # stopped early: nothing is proved


class CSP:
    def __init__(self, domains: dict[Variable, Iterable[Value]]) -> None:
        self.domains: dict[Variable, list[Value]] = {
            x: list(values) for x, values in domains.items()
        }
        self._relations: dict[tuple[Variable, Variable], list[Relation]] = {}
        self.neighbors: dict[Variable, list[Variable]] = {
            x: [] for x in self.domains
        }
        self.checks = 0

    @property
    def variables(self) -> list[Variable]:
        return list(self.domains)

    def add_constraint(self, x: Variable, y: Variable, allowed: Relation) -> None:
        """Require ``allowed(value_of_x, value_of_y)``."""
        if x == y:
            raise ValueError("A binary constraint needs two variables.")
        if (x, y) not in self._relations:
            self._relations[x, y] = []
            self._relations[y, x] = []
            self.neighbors[x].append(y)
            self.neighbors[y].append(x)
        self._relations[x, y].append(allowed)
        self._relations[y, x].append(lambda b, a: allowed(a, b))

    def compatible(self, x: Variable, a: Value, y: Variable, b: Value) -> bool:
        """Do x=a and y=b satisfy every constraint between x and y?"""
        self.checks += 1
        return all(rel(a, b) for rel in self._relations.get((x, y), ()))


@dataclass(frozen=True)
class CSPResult:
    method: str
    status: Status
    assignment: dict[Variable, Value] | None
    calls: int
    backtracks: int
    checks: int
    runtime_ms: float


@dataclass(frozen=True)
class Method:
    mrv: bool
    inference: str | None  # None, "FC" or "MAC"


METHODS: dict[str, Method] = {
    "BT": Method(mrv=False, inference=None),
    "BT+MRV": Method(mrv=True, inference=None),
    "BT+MRV+FC": Method(mrv=True, inference="FC"),
    "BT+MRV+MAC": Method(mrv=True, inference="MAC"),  # optional in the brief
}
REQUIRED_METHODS = ("BT", "BT+MRV", "BT+MRV+FC")


class _Timeout(Exception):
    pass


Pruned = list[tuple[Variable, Value]]


@dataclass
class _Solver:
    csp: CSP
    method: Method
    deadline: float | None
    calls: int = 0
    backtracks: int = 0
    assignment: dict[Variable, Value] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Current domains, shrunk by inference and restored on backtracking.
        self.domains = {x: list(v) for x, v in self.csp.domains.items()}

    # -- Fig. 5.5 ----------------------------------------------------------
    def backtrack(self) -> bool:
        self.calls += 1
        self.check_time()
        if len(self.assignment) == len(self.csp.domains):
            return True
        x = self.select_variable()
        for a in list(self.domains[x]):
            self.check_time()
            if not self.consistent(x, a):
                continue
            self.assignment[x] = a
            pruned: Pruned = []
            if self.infer(x, a, pruned) and self.backtrack():
                return True
            for y, b in pruned:
                self.domains[y].append(b)
            if pruned:
                self.restore_order({y for y, _ in pruned})
            del self.assignment[x]
            self.backtracks += 1
        return False

    def check_time(self) -> None:
        if self.deadline is not None and time.perf_counter() >= self.deadline:
            raise _Timeout

    def consistent(self, x: Variable, a: Value) -> bool:
        if self.method.inference:
            return True  # inference already removed every conflicting value
        return all(
            self.csp.compatible(x, a, y, self.assignment[y])
            for y in self.csp.neighbors[x]
            if y in self.assignment
        )

    # -- variable ordering --------------------------------------------------
    def select_variable(self) -> Variable:
        unassigned = [x for x in self.csp.domains if x not in self.assignment]
        if not self.method.mrv:
            return unassigned[0]  # static order = input order
        # min() keeps the first minimum, so ties follow the input order.
        return min(unassigned, key=self.remaining_values)

    def remaining_values(self, x: Variable) -> int:
        if self.method.inference:
            return len(self.domains[x])
        return sum(self.consistent(x, a) for a in self.domains[x])

    # -- inference ----------------------------------------------------------
    def infer(self, x: Variable, a: Value, pruned: Pruned) -> bool:
        """Prune other domains after x=a. False means some domain is empty."""
        if self.method.inference is None:
            return True
        if not self.forward_check(x, a, pruned):
            return False
        if self.method.inference == "MAC":
            # Forward checking has made the neighbours of x consistent with
            # x=a; AC-3 propagates from the domains that shrank.
            changed = dict.fromkeys(y for y, _ in pruned)  # ordered set
            arcs = [(z, y) for y in changed for z in self.free_neighbors(y)]
            return ac3(self.csp, self.domains, arcs, pruned, self.free_neighbors)
        return True

    def free_neighbors(self, x: Variable) -> list[Variable]:
        return [y for y in self.csp.neighbors[x] if y not in self.assignment]

    def forward_check(self, x: Variable, a: Value, pruned: Pruned) -> bool:
        for y in self.free_neighbors(x):
            kept = []
            for b in self.domains[y]:
                if self.csp.compatible(x, a, y, b):
                    kept.append(b)
                else:
                    pruned.append((y, b))
            self.domains[y] = kept
            if not kept:
                return False
        return True

    def restore_order(self, variables: set[Variable]) -> None:
        for y in variables:
            current = set(self.domains[y])
            self.domains[y] = [b for b in self.csp.domains[y] if b in current]


def ac3(
    csp: CSP,
    domains: dict[Variable, list[Value]],
    arcs: Iterable[tuple[Variable, Variable]] | None = None,
    pruned: Pruned | None = None,
    neighbors: Callable[[Variable], list[Variable]] | None = None,
) -> bool:
    """AC-3 (Fig. 5.3). Shrinks ``domains`` in place.

    Returns False as soon as a domain becomes empty. ``arcs`` defaults to all
    arcs of the CSP; every removed value is appended to ``pruned``.
    """
    neighbors = neighbors or (lambda x: csp.neighbors[x])
    if arcs is None:
        arcs = [(x, y) for x in csp.domains for y in csp.neighbors[x]]
    queue = deque(arcs)
    while queue:
        x, y = queue.popleft()
        kept = [
            a
            for a in domains[x]
            if any(csp.compatible(x, a, y, b) for b in domains[y])
        ]
        if len(kept) == len(domains[x]):
            continue
        if pruned is not None:
            alive = set(kept)
            pruned.extend((x, a) for a in domains[x] if a not in alive)
        domains[x] = kept
        if not kept:
            return False
        queue.extend((z, x) for z in neighbors(x) if z != y)
    return True


def solve(
    csp: CSP, method: str = "BT+MRV+FC", time_limit: float | None = None
) -> CSPResult:
    """Solve by backtracking search. ``time_limit`` is in seconds.

    If a domain is empty from the start, the problem is infeasible without any
    search; this holds for every method, so ``calls`` is then 0.
    """
    if method not in METHODS:
        raise ValueError(
            f"Unknown method {method!r}; choose from {list(METHODS)}."
        )
    if time_limit is not None and time_limit < 0:
        raise ValueError("The time limit must not be negative.")

    csp.checks = 0
    began = time.perf_counter()
    deadline = None if time_limit is None else began + time_limit
    solver = _Solver(csp, METHODS[method], deadline)
    if any(not values for values in csp.domains.values()):
        status = Status.INFEASIBLE
    else:
        try:
            found = solver.backtrack()
            status = Status.FEASIBLE if found else Status.INFEASIBLE
        except _Timeout:
            status = Status.TIMEOUT
    runtime_ms = (time.perf_counter() - began) * 1000
    return CSPResult(
        method=method,
        status=status,
        assignment=(
            dict(solver.assignment) if status is Status.FEASIBLE else None
        ),
        calls=solver.calls,
        backtracks=solver.backtracks,
        checks=csp.checks,
        runtime_ms=runtime_ms,
    )

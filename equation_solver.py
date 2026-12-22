#!/usr/bin/env python3
"""
Equation Solver — completed single-file program.

Bridges the ideas from Equation-Solver-v2 with graph + matrix primitives
(first-graph / matriculation style). Self-contained: no external deps.

Features
--------
- Parse simple linear equations (e.g. "2x + 3y = 10", "x - y = 1")
- Build a variable↔equation dependency graph
- Assemble coefficient matrix and solve the linear system
- Residual check for verification
- CLI demo + unit-style smoke tests

Usage
-----
    python equation_solver.py              # run demo + tests
    python equation_solver.py "2x=10"      # solve one equation
    python equation_solver.py "2x+3y=7" "x-y=1"
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any


# ---------------------------------------------------------------------------
# Graph (first-graph style)
# ---------------------------------------------------------------------------

class Graph:
    """Simple directed graph: nodes hold attrs, edges are adjacency lists."""

    def __init__(self) -> None:
        self.nodes: dict[str, dict[str, Any]] = {}
        self.edges: dict[str, list[str]] = {}

    def add_node(self, key: str, **attrs: Any) -> None:
        self.nodes[key] = dict(attrs)

    def add_edge(self, src: str, dst: str, **_attrs: Any) -> None:
        self.edges.setdefault(src, []).append(dst)
        # ensure both endpoints exist as nodes
        self.nodes.setdefault(src, {})
        self.nodes.setdefault(dst, {})

    def neighbors(self, key: str) -> list[str]:
        return list(self.edges.get(key, []))

    def topological_sort(self) -> list[str]:
        """Kahn's algorithm. Returns nodes in dependency order."""
        in_degree: dict[str, int] = {n: 0 for n in self.nodes}
        for src, dsts in self.edges.items():
            for d in dsts:
                in_degree[d] = in_degree.get(d, 0) + 1

        queue = [n for n, deg in in_degree.items() if deg == 0]
        order: list[str] = []
        while queue:
            n = queue.pop(0)
            order.append(n)
            for d in self.neighbors(n):
                in_degree[d] -= 1
                if in_degree[d] == 0:
                    queue.append(d)
        if len(order) != len(self.nodes):
            # cycle — fall back to insertion order of equation nodes
            return [n for n in self.nodes if n.startswith("eq")]
        return order


# ---------------------------------------------------------------------------
# Matrix (matriculation style)
# ---------------------------------------------------------------------------

class Matrix:
    """Dense matrix with Gaussian elimination solver."""

    def __init__(self, rows: list[list[float]]) -> None:
        self.rows = [list(r) for r in rows]
        self.n = len(self.rows)
        self.m = len(self.rows[0]) if self.rows else 0

    @classmethod
    def from_coeffs(cls, rows: list[list[float]]) -> "Matrix":
        return cls(rows)

    def solve(self, rhs: list[float]) -> list[float]:
        """Solve Ax = b exactly (any shape). Raises unless the solution is unique."""
        if len(rhs) != self.n:
            raise ValueError(f"rhs length {len(rhs)} != matrix rows {self.n}")
        A = [[Fraction(v) for v in row] + [Fraction(b)] for row, b in zip(self.rows, rhs)]
        rank = 0
        for col in range(self.m):
            pivot = next((r for r in range(rank, self.n) if A[r][col]), None)
            if pivot is None:
                continue
            A[rank], A[pivot] = A[pivot], A[rank]
            A[rank] = [v / A[rank][col] for v in A[rank]]
            for r in range(self.n):
                if r != rank and A[r][col]:
                    f = A[r][col]
                    A[r] = [a - f * b for a, b in zip(A[r], A[rank])]
            rank += 1
        if any(row[-1] for row in A[rank:]):
            raise ValueError("No solution: the equations contradict each other")
        if rank < self.m:
            raise ValueError("No unique solution: infinitely many (need more independent equations)")
        return [float(A[i][-1]) for i in range(self.m)]


# ---------------------------------------------------------------------------
# Equation parsing
# ---------------------------------------------------------------------------

_NUM = r"(?:\d+(?:\.\d*)?|\.\d+)"
_TERM_RE = re.compile(
    rf"\s*(?P<sign>[+-])?\s*(?:(?P<coef>{_NUM})(?:\s*\*?\s*(?P<var>[a-zA-Z]\w*))?|(?P<bare>[a-zA-Z]\w*))\s*"
)


@dataclass
class Equation:
    lhs: str
    rhs: str
    variables: tuple[str, ...] = field(default_factory=tuple)
    _coeffs: dict[str, float] = field(default_factory=dict, repr=False)
    _const: Fraction = Fraction(0)

    @classmethod
    def parse(cls, text: str) -> "Equation":
        if text.count("=") != 1:
            raise ValueError(f"Need exactly one '=': {text!r}")
        lhs, rhs = (part.strip() for part in text.split("="))
        if not lhs or not rhs:
            raise ValueError(f"Empty side in equation: {text!r}")
        eq = cls(lhs=lhs, rhs=rhs)
        eq._parse_side(lhs, sign=+1)
        eq._parse_side(rhs, sign=-1)
        eq.variables = tuple(sorted(eq._coeffs))
        return eq

    def _parse_side(self, side: str, sign: int) -> None:
        pos = 0
        while pos < len(side):
            m = _TERM_RE.match(side, pos)
            # every term after the first needs its own + or -
            if not m or (pos and not m["sign"]):
                raise ValueError(f"Cannot parse term at {side[pos:]!r}")
            sgn = sign * (-1 if m["sign"] == "-" else 1)
            var = m["var"] or m["bare"]
            if m["var"] and re.fullmatch(r"[eE]\d+\w*", var):
                raise ValueError(f"Scientific notation is not supported: {side!r}")
            value = sgn * Fraction(m["coef"] or 1)
            if var:
                self._coeffs[var] = self._coeffs.get(var, 0) + value
            else:
                self._const += value
            pos = m.end()

    def as_coeffs(self, var_order: list[str] | None = None) -> tuple[list[float], float]:
        """Return (coefficient row aligned to var_order, constant).

        Equation is treated as  Σ a_i x_i  =  c
        where c = -_const  (because we moved rhs to lhs during parse).
        """
        order = var_order if var_order is not None else list(self.variables)
        row = [self._coeffs.get(v, 0.0) for v in order]
        # After moving everything to LHS:  Σ a x + _const = 0  ⇒  Σ a x = -_const
        return row, -self._const


# ---------------------------------------------------------------------------
# Solver
# ---------------------------------------------------------------------------

class EquationGraphSolver:
    """
    Uses a Graph to model equation/variable dependencies and a Matrix
    to solve the resulting linear system.
    """

    def __init__(self, graph: Graph | None = None, matrix_cls: type[Matrix] = Matrix):
        self.g = graph or Graph()
        self.M = matrix_cls
        self._equations: dict[str, Equation] = {}
        self._var_order: list[str] = []

    def ingest(self, equations: list[Equation]) -> None:
        for i, eq in enumerate(equations):
            node = f"eq{i}"
            self.g.add_node(node, lhs=eq.lhs, rhs=eq.rhs)
            self._equations[node] = eq
            for v in eq.variables:
                self.g.add_node(v)
                self.g.add_edge(v, node)   # variable → equation that uses it
        # stable global variable order
        all_vars = sorted({v for e in self._equations.values() for v in e.variables})
        self._var_order = all_vars

    def solve_order(self) -> list[str]:
        """Return equation nodes in a sensible order (topo if acyclic)."""
        full = self.g.topological_sort()
        return [n for n in full if n.startswith("eq")] or list(self._equations)

    def solve(self) -> dict[str, float]:
        order = self.solve_order()
        if not order:
            return {}
        coeffs: list[list[float]] = []
        rhs: list[float] = []
        for node in order:
            row, const = self._equations[node].as_coeffs(self._var_order)
            coeffs.append(row)
            rhs.append(const)
        M = self.M.from_coeffs(coeffs)
        x = M.solve(rhs)
        return dict(zip(self._var_order, x))

    def residual(self, solution: dict[str, float]) -> float:
        total = 0.0
        for eq in self._equations.values():
            row, const = eq.as_coeffs(self._var_order)
            pred = sum(c * solution.get(v, 0.0) for c, v in zip(row, self._var_order))
            total += abs(pred - const)
        return float(total)


# ---------------------------------------------------------------------------
# Public API helpers
# ---------------------------------------------------------------------------

def solve_equations(*texts: str) -> dict[str, float]:
    """Parse and solve one or more linear equation strings."""
    eqs = [Equation.parse(t) for t in texts]
    solver = EquationGraphSolver()
    solver.ingest(eqs)
    return solver.solve()


def solve_and_check(*texts: str) -> tuple[dict[str, float], float]:
    eqs = [Equation.parse(t) for t in texts]
    solver = EquationGraphSolver()
    solver.ingest(eqs)
    sol = solver.solve()
    return sol, solver.residual(sol)


# ---------------------------------------------------------------------------
# Demo + tests
# ---------------------------------------------------------------------------

def _demo() -> None:
    print("=== Equation Solver Demo ===\n")

    cases = [
        (["2x = 10"], "Single linear"),
        (["2x + 3y = 7", "x - y = 1"], "2×2 system"),
        (["x + y + z = 6", "2x - y = 3", "y + 2z = 7"], "3×3 system"),
        (["3a - 2b = 4", "a + b = 5"], "Named variables a,b"),
    ]

    for texts, label in cases:
        print(f"--- {label} ---")
        for t in texts:
            print(f"  {t}")
        sol, res = solve_and_check(*texts)
        print(f"  → { {k: round(v, 6) for k, v in sol.items()} }")
        print(f"  residual = {res:.2e}\n")


def _run_tests() -> None:
    print("=== Smoke tests ===")

    # 1. Single equation
    sol = solve_equations("2x=10")
    assert abs(sol["x"] - 5.0) < 1e-9, sol
    print("  ✓ 2x = 10  →  x = 5")

    # 2. Two variables
    sol = solve_equations("2x+3y=7", "x-y=1")
    # 2x+3y=7, x-y=1 → x=2, y=1
    assert abs(sol["x"] - 2.0) < 1e-9 and abs(sol["y"] - 1.0) < 1e-9, sol
    print("  ✓ 2x+3y=7, x-y=1  →  x=2, y=1")

    # 3. Residual zero
    sol, res = solve_and_check("x+y=5", "x-y=1")
    assert res < 1e-9
    print(f"  ✓ residual check ({res:.2e})")

    # 4. Graph + matrix directly
    g = Graph()
    s = EquationGraphSolver(g)
    eq = Equation.parse("3x=9")
    s.ingest([eq])
    assert abs(s.solve()["x"] - 3.0) < 1e-9
    print("  ✓ direct EquationGraphSolver path")

    # 5. Constants on both sides
    sol = solve_equations("2x+4=10")
    assert abs(sol["x"] - 3.0) < 1e-9, sol
    print("  ✓ 2x+4=10  →  x=3")

    print("\nAll tests passed.")


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if argv:
        try:
            sol, res = solve_and_check(*argv)
            for k, v in sorted(sol.items()):
                print(f"{k} = {v}")
            print(f"# residual = {res:.3e}")
            return 0
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1
    _demo()
    _run_tests()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

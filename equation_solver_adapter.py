"""
Bridge Equation-Solver-v2 to first-graph + matriculation.
Replace the solver's hand-rolled parsing/heuristics with graph + matrix primitives.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Protocol

# --- Protocols so the adapter doesn't hard-depend on exact signatures ---
class Graph(Protocol):
    def add_node(self, key: str, **attrs: Any) -> None: ...
    def add_edge(self, src: str, dst: str, **attrs: Any) -> None: ...
    def neighbors(self, key: str) -> list[str]: ...

class Matrix(Protocol):
    def solve(self, rhs: list[float]) -> list[float]: ...
    @classmethod
    def from_coeffs(cls, rows: list[list[float]]) -> "Matrix": ...


@dataclass
class Equation:
    lhs: str
    rhs: str
    variables: tuple[str, ...]

    def as_coeffs(self) -> tuple[list[float], float]:
        """Parse into (coefficient row, constant). Hook matriculation here."""
        raise NotImplementedError  # replace regex heuristic with real parser


class EquationGraphSolver:
    """
    Uses first-graph to model equation dependencies and
    matriculation to solve linear systems / constraint residuals.
    """

    def __init__(self, graph: Graph, matrix_cls: type[Matrix]):
        self.g = graph
        self.M = matrix_cls
        self._equations: dict[str, Equation] = {}

    # --- 1. Build dependency graph (replaces ad-hoc operator heuristics) ---
    def ingest(self, equations: list[Equation]) -> None:
        for i, eq in enumerate(equations):
            node = f"eq{i}"
            self.g.add_node(node, lhs=eq.lhs, rhs=eq.rhs)
            self._equations[node] = eq
            for v in eq.variables:
                self.g.add_edge(v, node)  # variable -> equation it appears in

    # --- 2. Topological solve order (first-graph traversal) ---
    def solve_order(self) -> list[str]:
        return [n for n in self.g.neighbors  # noqa: B018 — real impl uses topo sort
                ] if False else self._topo_sort()

    def _topo_sort(self) -> list[str]:
        # first-graph should provide this; fallback stub:
        return list(self._equations)

    # --- 3. Solve via matriculation ---
    def solve(self) -> dict[str, float]:
        order = self._topo_sort()
        coeffs, rhs = [], []
        for node in order:
            row, const = self._equations[node].as_coeffs()
            coeffs.append(row)
            rhs.append(const)
        M = self.M.from_coeffs(coeffs)
        x = M.solve(rhs)
        vars_ = sorted({v for e in self._equations.values() for v in e.variables})
        return dict(zip(vars_, x))

    # --- 4. Residual check (replaces hardcoded "known answer" matching) ---
    def residual(self, solution: dict[str, float]) -> float:
        total = 0.0
        all_vars = sorted({v for e in self._equations.values() for v in e.variables})
        for eq in self._equations.values():
            row, const = eq.as_coeffs()
            total += abs(sum(c * solution[v] for c, v in zip(row, all_vars)) - const)
        return total

#!/usr/bin/env python3
"""Exact, dependency-free solver for systems of linear equations.

Expressions support decimal/scientific constants, identifiers, parentheses,
unary signs, implicit multiplication (2x, 2(x+1)), and division by a
non-zero scalar. Products of two variable-bearing expressions are rejected.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Iterable


class EquationError(ValueError):
    """Base class for invalid equations and unsolvable systems."""


class ParseError(EquationError):
    """An equation is outside the supported linear-expression grammar."""


class NoSolutionError(EquationError):
    """The system is inconsistent."""


class InfiniteSolutionsError(EquationError):
    """The system is consistent but does not have a unique solution."""


@dataclass(frozen=True)
class LinearExpression:
    coefficients: dict[str, Fraction] = field(default_factory=dict)
    constant: Fraction = Fraction(0)

    def __post_init__(self) -> None:
        object.__setattr__(self, "coefficients", {
            k: Fraction(v) for k, v in self.coefficients.items() if v
        })

    def __add__(self, other: "LinearExpression") -> "LinearExpression":
        values = dict(self.coefficients)
        for key, value in other.coefficients.items():
            values[key] = values.get(key, Fraction(0)) + value
        return LinearExpression(values, self.constant + other.constant)

    def __neg__(self) -> "LinearExpression":
        return LinearExpression({k: -v for k, v in self.coefficients.items()}, -self.constant)

    def __sub__(self, other: "LinearExpression") -> "LinearExpression":
        return self + (-other)

    def scale(self, scalar: Fraction) -> "LinearExpression":
        return LinearExpression({k: v * scalar for k, v in self.coefficients.items()},
                                self.constant * scalar)

    def multiply(self, other: "LinearExpression") -> "LinearExpression":
        if self.coefficients and other.coefficients:
            raise ParseError("Nonlinear multiplication is not supported")
        if self.coefficients:
            return self.scale(other.constant)
        if other.coefficients:
            return other.scale(self.constant)
        return LinearExpression({}, self.constant * other.constant)

    def divide(self, other: "LinearExpression") -> "LinearExpression":
        if other.coefficients:
            raise ParseError("Division by a variable expression is not supported")
        if not other.constant:
            raise ParseError("Division by zero")
        return self.scale(1 / other.constant)


_TOKEN = re.compile(r"\s*(?:(?P<number>(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)|(?P<name>[A-Za-z_]\w*)|(?P<op>[^\s]))")


class _ExpressionParser:
    def __init__(self, text: str):
        self.tokens: list[tuple[str, str]] = []
        pos = 0
        while pos < len(text):
            match = _TOKEN.match(text, pos)
            if not match:
                if text[pos:].strip() == "":
                    pos = len(text)
                    break
                raise ParseError(f"Unexpected input at {text[pos:]!r}")
            kind = "number" if match.group("number") else "name" if match.group("name") else "op"
            self.tokens.append((kind, match.group(kind)))
            pos = match.end()
        self.index = 0

    def peek(self) -> tuple[str, str] | None:
        return self.tokens[self.index] if self.index < len(self.tokens) else None

    def take(self) -> tuple[str, str]:
        token = self.peek()
        if token is None:
            raise ParseError("Unexpected end of expression")
        self.index += 1
        return token

    def parse(self) -> LinearExpression:
        result = self.expression()
        if self.peek() is not None:
            raise ParseError(f"Unexpected token {self.peek()[1]!r}")
        return result

    def expression(self) -> LinearExpression:
        result = self.product()
        while self.peek() and self.peek()[1] in ("+", "-"):
            op = self.take()[1]
            rhs = self.product()
            result = result + rhs if op == "+" else result - rhs
        return result

    def _starts_primary(self) -> bool:
        token = self.peek()
        return token is not None and (token[0] in ("number", "name") or token[1] == "(")

    def product(self) -> LinearExpression:
        result = self.unary()
        while self.peek():
            token = self.peek()
            if token[1] == "*":
                self.take()
                result = result.multiply(self.unary())
            elif token[1] == "/":
                self.take()
                result = result.divide(self.unary())
            elif self._starts_primary():
                # Juxtaposition is multiplication: 2x, 2(x+1), (x+1)(x-1).
                result = result.multiply(self.unary())
            else:
                break
        return result

    def unary(self) -> LinearExpression:
        if self.peek() and self.peek()[1] in ("+", "-"):
            op = self.take()[1]
            value = self.unary()
            return value if op == "+" else -value
        return self.primary()

    def primary(self) -> LinearExpression:
        token = self.take()
        if token[0] == "number":
            try:
                return LinearExpression({}, Fraction(token[1]))
            except (ValueError, ZeroDivisionError) as exc:
                raise ParseError(f"Invalid number {token[1]!r}") from exc
        if token[0] == "name":
            return LinearExpression({token[1]: Fraction(1)})
        if token[1] == "(":
            value = self.expression()
            if not self.peek() or self.take()[1] != ")":
                raise ParseError("Missing closing parenthesis")
            return value
        raise ParseError(f"Expected a number, variable, or '(', got {token[1]!r}")


@dataclass(frozen=True)
class Equation:
    text: str
    expression: LinearExpression

    @classmethod
    def parse(cls, text: str) -> "Equation":
        if text.count("=") != 1:
            raise ParseError("Each equation must contain exactly one '='")
        lhs, rhs = text.split("=", 1)
        if not lhs.strip() or not rhs.strip():
            raise ParseError("Both sides of an equation must be non-empty")
        left = _ExpressionParser(lhs).parse()
        right = _ExpressionParser(rhs).parse()
        return cls(text, left - right)

    @property
    def variables(self) -> tuple[str, ...]:
        return tuple(sorted(self.expression.coefficients))

    def as_coeffs(self, var_order: list[str] | None = None) -> tuple[list[Fraction], Fraction]:
        order = var_order if var_order is not None else list(self.variables)
        return ([self.expression.coefficients.get(v, Fraction(0)) for v in order],
                -self.expression.constant)


@dataclass(frozen=True)
class LinearSystemResult:
    solution: dict[str, Fraction]
    rank: int
    variable_count: int
    equation_count: int
    residual: Fraction


class Matrix:
    """Exact reduced-row-echelon solver for rectangular rational matrices."""
    def __init__(self, rows: list[list[Fraction]]):
        self.rows = [[Fraction(v) for v in row] for row in rows]
        widths = {len(row) for row in self.rows}
        if len(widths) > 1:
            raise ValueError("Matrix rows must have equal lengths")
        self.n = len(self.rows)
        self.m = next(iter(widths), 0)

    @classmethod
    def from_coeffs(cls, rows: list[list[Fraction]]) -> "Matrix":
        return cls(rows)

    def solve_detailed(self, rhs: list[Fraction]) -> tuple[list[Fraction], int]:
        if len(rhs) != self.n:
            raise ValueError(f"rhs length {len(rhs)} != matrix rows {self.n}")
        if self.m == 0:
            if any(Fraction(v) for v in rhs):
                raise NoSolutionError("No solution: contradictory constant equation")
            if self.n:
                raise InfiniteSolutionsError("Identity-only system: no variable is constrained")
            return [], 0
        augmented = [row[:] + [Fraction(b)] for row, b in zip(self.rows, rhs)]
        pivot_columns: list[int] = []
        pivot_row = 0
        for col in range(self.m):
            pivot = next((r for r in range(pivot_row, self.n) if augmented[r][col]), None)
            if pivot is None:
                continue
            augmented[pivot_row], augmented[pivot] = augmented[pivot], augmented[pivot_row]
            divisor = augmented[pivot_row][col]
            augmented[pivot_row] = [v / divisor for v in augmented[pivot_row]]
            for row in range(self.n):
                if row == pivot_row:
                    continue
                factor = augmented[row][col]
                if factor:
                    augmented[row] = [a - factor * b for a, b in zip(augmented[row], augmented[pivot_row])]
            pivot_columns.append(col)
            pivot_row += 1
            if pivot_row == self.n:
                break
        rank = len(pivot_columns)
        if any(not any(row[:self.m]) and row[self.m] for row in augmented):
            raise NoSolutionError("No solution: the equations contradict each other")
        if rank < self.m:
            raise InfiniteSolutionsError(
                f"No unique solution: rank {rank} for {self.m} variables; infinitely many solutions"
            )
        values = [Fraction(0) for _ in range(self.m)]
        for row, col in enumerate(pivot_columns):
            values[col] = augmented[row][self.m]
        return values, rank

    def solve(self, rhs: list[Fraction]) -> list[float]:
        values, _ = self.solve_detailed(rhs)
        return [float(v) for v in values]


class Graph:
    """Bipartite equation/variable incidence graph (descriptive, not a solve order)."""
    def __init__(self):
        self.nodes: dict[str, dict] = {}
        self.edges: dict[str, list[str]] = {}

    def add_node(self, key: str, **attrs) -> None:
        self.nodes[key] = dict(attrs)

    def add_edge(self, src: str, dst: str, **_attrs) -> None:
        self.nodes.setdefault(src, {})
        self.nodes.setdefault(dst, {})
        self.edges.setdefault(src, []).append(dst)

    def neighbors(self, key: str) -> list[str]:
        return list(self.edges.get(key, []))


class EquationGraphSolver:
    def __init__(self, graph: Graph | None = None, matrix_cls: type[Matrix] = Matrix):
        self.g = graph or Graph()
        self.M = matrix_cls
        self._equations: list[Equation] = []
        self._var_order: list[str] = []

    def ingest(self, equations: Iterable[Equation]) -> None:
        self._equations = list(equations)
        self._var_order = sorted({v for eq in self._equations for v in eq.variables})
        self.g = Graph()
        for index, equation in enumerate(self._equations):
            eq_node = f"eq{index}"
            self.g.add_node(eq_node, text=equation.text)
            for variable in equation.variables:
                self.g.add_node(variable, kind="variable")
                self.g.add_edge(variable, eq_node)

    def solve_detailed(self) -> LinearSystemResult:
        rows, rhs = [], []
        for equation in self._equations:
            row, value = equation.as_coeffs(self._var_order)
            rows.append(row)
            rhs.append(value)
        matrix = self.M.from_coeffs(rows)
        values, rank = matrix.solve_detailed(rhs)
        solution = dict(zip(self._var_order, values))
        residual = sum((abs(sum((c * solution[v] for c, v in zip(row, self._var_order)), Fraction(0)) - b)
                        for row, b in zip(rows, rhs)), Fraction(0))
        return LinearSystemResult(solution, rank, len(self._var_order), len(rows), residual)

    def solve(self) -> dict[str, float]:
        return {key: float(value) for key, value in self.solve_detailed().solution.items()}

    def residual(self, solution: dict[str, float | Fraction]) -> float:
        total = Fraction(0)
        for equation in self._equations:
            expression = equation.expression
            value = expression.constant + sum(
                (coefficient * Fraction(solution.get(variable, 0))
                 for variable, coefficient in expression.coefficients.items()), Fraction(0)
            )
            total += abs(value)
        return float(total)


def solve_detailed(*texts: str) -> LinearSystemResult:
    solver = EquationGraphSolver()
    solver.ingest(Equation.parse(text) for text in texts)
    return solver.solve_detailed()


def solve_equations(*texts: str) -> dict[str, float]:
    """Backward-compatible API: return a mapping of variable names to floats."""
    result = solve_detailed(*texts)
    return {key: float(value) for key, value in result.solution.items()}


def solve_and_check(*texts: str) -> tuple[dict[str, float], float]:
    result = solve_detailed(*texts)
    return ({key: float(value) for key, value in result.solution.items()}, float(result.residual))


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args:
        print('Usage: python equation_solver.py "2x=10" ["x+y=3"]')
        return 0
    try:
        result = solve_detailed(*args)
        for name, value in sorted(result.solution.items()):
            print(f"{name} = {float(value):.12g}")
        print(f"# rank = {result.rank}/{result.variable_count}")
        print(f"# residual = {float(result.residual):.3e}")
        return 0
    except EquationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

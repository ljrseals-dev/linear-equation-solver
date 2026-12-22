# Linear Equation Solver

A dependency-free Python solver for systems of **linear** equations. It uses
exact rational arithmetic internally and converts to floats only at the
backward-compatible convenience API / CLI boundary.

## Run

```bash
python equation_solver.py "2x=10"
python equation_solver.py "2x+3y=7" "x-y=1"
python -m unittest discover -v
```

## Supported expression syntax

- Variables such as `x`, `rate`, and `_value2`
- Integer, decimal, and scientific-notation constants (`0.125`, `1e-3`)
- Unary signs, parentheses, addition and subtraction
- Explicit and implicit multiplication: `2*x`, `2x`, `2(x+1)`
- Division by a non-zero scalar expression: `(x+1)/2`

Multiplication of two variable-bearing expressions, division by a variable
expression, powers, and other nonlinear operations are rejected.

## Python API

```python
from equation_solver import solve_equations, solve_detailed

solution = solve_equations("2x+3y=7", "x-y=1")
details = solve_detailed("2x+3y=7", "x-y=1")
print(solution)          # {'x': 2.0, 'y': 1.0}
print(details.rank)      # coefficient-matrix rank
print(details.residual)  # exact Fraction residual
```

The detailed API distinguishes a unique solution from an inconsistent system
(`NoSolutionError`) and a consistent underdetermined system
(`InfiniteSolutionsError`). A constant identity (`0=0`) has infinitely many
solutions; a false constant equation (`0=5`) has none.

The graph is an equation/variable incidence view for inspection. It does not
claim to derive a topological solving order; the matrix solver performs the
actual system solution.

The regression suite runs on Python 3.10, 3.11, 3.12, and 3.13 in GitHub Actions.

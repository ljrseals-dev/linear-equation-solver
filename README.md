# Equation Solver (completed)

Single-file linear equation solver that combines:

- **Graph** dependency model (first-graph style)
- **Matrix** Gaussian-elimination solver (matriculation style)
- A real parser for equations like `2x+3y=7`
- Residual verification

No external dependencies.

## Run

```bash
python equation_solver.py                 # demo + tests
python equation_solver.py "2x=10"
python equation_solver.py "2x+3y=7" "x-y=1"
```

## What it does

1. Parses each equation string into coefficients + constant.
2. Builds a variable → equation dependency graph.
3. Assembles the coefficient matrix and solves `Ax = b`.
4. Reports the solution and a residual (should be ~0).

## Files

| File | Role |
|------|------|
| `equation_solver.py` | **The completed program** (graph + matrix + parser + CLI) |
| `equation_solver_adapter.py` | Original protocol scaffold (kept for reference) |
| `test_adapter.py` | Original minimal fake test |
| `AUDIT_PROMPT.md` | Prompt for auditing the three upstream repos |

## Related repos

- [Equation-Solver-v2](https://github.com/ljrseals-dev/Equation-Solver-v2)
- [first-graph](https://github.com/ljrseals-dev/first-graph)
- [matriculation](https://github.com/ljrseals-dev/matriculation)

## Limits

Linear equations only: no parentheses, division, powers or scientific notation.
A system must have exactly one solution; otherwise an error says why.

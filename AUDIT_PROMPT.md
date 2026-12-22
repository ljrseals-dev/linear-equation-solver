# Audit Prompt (paste into an agent with repo access)

You are auditing three repos under github.com/ljrseals-dev:
  - Equation-Solver-v2   (target: needs implementation improvements)
  - first-graph          (candidate: graph representation / traversal layer)
  - matriculation        (candidate: matrix / linear-algebra layer)

Task:
1. Clone/inspect all three. For each, report: language, entry points,
   public API surface, dependencies, and test coverage.
2. Map how first-graph and matriculation could supply primitives that
   Equation-Solver-v2 currently hand-rolls (e.g. regex pattern matching,
   hardcoded operator heuristics, ad-hoc equation parsing).
3. Identify concrete implementation improvements to Equation-Solver-v2,
   ranked by impact/effort. For each: file, symbol, current behavior,
   proposed change, and the primitive from first-graph or matriculation
   that enables it.
4. Produce a patch plan: which files to add/modify, new interfaces,
   and a minimal test that proves the improvement.
5. Flag anything that blocks reuse (license mismatch, incompatible
   types, missing abstractions) and propose the smallest adapter.

Constraints: don't rewrite from scratch; prefer adapters over forks.
Output as a table plus a diff-ready file list.

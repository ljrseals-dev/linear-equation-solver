"""Compatibility imports for the original adapter scaffold.

The implementation now lives in equation_solver.py. This module remains so
existing imports continue to work while callers migrate.
"""
from equation_solver import Equation, EquationGraphSolver, Graph, Matrix

__all__ = ["Equation", "EquationGraphSolver", "Graph", "Matrix"]

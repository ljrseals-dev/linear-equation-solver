import unittest
from fractions import Fraction

from equation_solver import (
    EquationError, InfiniteSolutionsError, NoSolutionError, ParseError,
    solve_detailed, solve_equations,
)


class SolverTests(unittest.TestCase):
    def test_single_and_system(self):
        self.assertEqual(solve_equations("2x=10"), {"x": 5.0})
        self.assertEqual(solve_equations("2x+3y=7", "x-y=1"), {"x": 2.0, "y": 1.0})

    def test_exact_decimals(self):
        result = solve_detailed("0.1x=0.3")
        self.assertEqual(result.solution["x"], Fraction(3))
        self.assertEqual(result.residual, 0)

    def test_parentheses_and_implicit_multiplication(self):
        self.assertEqual(solve_equations("2(x+1)=6"), {"x": 2.0})
        self.assertEqual(solve_equations("(x+1)/2=3"), {"x": 5.0})
        self.assertEqual(solve_equations("2x + 3(x-1)=12"), {"x": 3.0})

    def test_unary_and_scientific_notation(self):
        self.assertEqual(solve_equations("-x+3=1"), {"x": 2.0})
        self.assertEqual(solve_equations("1e2x=300"), {"x": 3.0})

    def test_redundant_equations_and_rank(self):
        result = solve_detailed("x=2", "2x=4")
        self.assertEqual(result.rank, 1)
        self.assertEqual(result.equation_count, 2)
        self.assertEqual(result.residual, 0)

    def test_constant_equations(self):
        with self.assertRaises(InfiniteSolutionsError):
            solve_equations("0=0")
        with self.assertRaises(NoSolutionError):
            solve_equations("0=5")

    def test_infinite_and_inconsistent_systems(self):
        with self.assertRaises(InfiniteSolutionsError):
            solve_equations("x+y=1")
        with self.assertRaises(NoSolutionError):
            solve_equations("x+y=1", "x+y=2")

    def test_nonlinear_and_invalid_syntax_rejected(self):
        for equation in ("x*x=4", "x/2x=1", "x^2=4", "2(x+)=4",
                         "x=1=2", "x=", "=2", "2x trailing"):
            with self.subTest(equation=equation):
                with self.assertRaises(EquationError):
                    solve_equations(equation)

    def test_zero_division_and_missing_parenthesis(self):
        for equation in ("x/0=1", "(x+1=2"):
            with self.subTest(equation=equation):
                with self.assertRaises(ParseError):
                    solve_equations(equation)


if __name__ == "__main__":
    unittest.main()

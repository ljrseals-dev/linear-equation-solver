import unittest

from equation_solver_adapter import Equation, EquationGraphSolver, Graph, Matrix


class AdapterCompatibilityTests(unittest.TestCase):
    def test_adapter_reexports_real_implementation(self):
        equation = Equation.parse("2x=10")
        solver = EquationGraphSolver(Graph(), Matrix)
        solver.ingest([equation])
        self.assertEqual(solver.solve(), {"x": 5.0})
        self.assertEqual(solver.residual({"x": 5.0}), 0.0)


if __name__ == "__main__":
    unittest.main()

# test_adapter.py
from equation_solver_adapter import Equation, EquationGraphSolver

class FakeGraph:
    def __init__(self):
        self.n, self.e = {}, {}
    def add_node(self, k, **a):
        self.n[k] = a
    def add_edge(self, s, d, **a):
        self.e.setdefault(s, []).append(d)
    def neighbors(self, k):
        return self.e.get(k, [])

class FakeMatrix:
    def __init__(self, rows):
        self.rows = rows
    @classmethod
    def from_coeffs(cls, rows):
        return cls(rows)
    def solve(self, rhs):
        # trivial 1x1 for the test
        return [rhs[0] / self.rows[0][0]]

def test_solves_linear_equation():
    g = FakeGraph()
    s = EquationGraphSolver(g, FakeMatrix)
    eq = Equation(lhs="2x", rhs="10", variables=("x",))
    eq.as_coeffs = lambda: ([2.0], 10.0)  # stub the parser
    s.ingest([eq])
    assert s.solve() == {"x": 5.0}
    assert s.residual({"x": 5.0}) == 0.0
    print("test_solves_linear_equation passed")

if __name__ == "__main__":
    test_solves_linear_equation()

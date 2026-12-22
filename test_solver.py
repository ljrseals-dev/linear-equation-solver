from equation_solver import solve_equations

def fails(*eqs):
    try:
        solve_equations(*eqs)
    except ValueError:
        return True
    return False

def test_solutions():
    assert solve_equations("2x=10", "4x=20") == {"x": 5.0}
    assert solve_equations("x=1", "x=1") == {"x": 1.0}
    assert solve_equations("0.0000000000001x=1") == {"x": 1e13}
    assert solve_equations("2 * x + 4 = 10") == {"x": 3.0}

def test_rejected():
    for eqs in [("x+y=5",), ("x+y=2", "x+y=3"), ("3=4",), ("0x=5",), ("2x=",), ("=x",),
                ("2 3=x",), ("2x y=4",), ("1e3x=5",), ("x=1=2",), ("x^2=4",)]:
        assert fails(*eqs), eqs

if __name__ == "__main__":
    test_solutions(); test_rejected(); print("new tests passed")

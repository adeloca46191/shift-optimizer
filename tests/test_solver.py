import pytest

from shiftopt import Employee, Problem, Shift, SolverError, solve


def make_problem(**overrides) -> Problem:
    base = dict(
        num_days=3,
        shifts=[Shift(name="Comida"), Shift(name="Cena")],
        employees=[Employee(id="Ana"), Employee(id="Luis"), Employee(id="Marta")],
        demand={"Comida": [1, 2, 1], "Cena": [2, 1, 2]},
    )
    base.update(overrides)
    return Problem(**base)


def people_on(schedule, day, shift):
    return [e for (e, d, s) in schedule.assignments if d == day and s == shift]


def test_every_slot_gets_exactly_the_required_people():
    problem = make_problem()
    schedule = solve(problem)

    assert schedule.status == "optimal"
    for shift, per_day in problem.demand.items():
        for day, needed in enumerate(per_day):
            assert len(people_on(schedule, day, shift)) == needed


def test_objective_equals_total_demand():
    # Sin más reglas, lo óptimo es asignar justo los turnos necesarios, ni uno más.
    problem = make_problem()
    schedule = solve(problem)

    total_demand = sum(sum(v) for v in problem.demand.values())
    assert schedule.objective == total_demand
    assert len(schedule.assignments) == total_demand


def test_infeasible_demand_raises_error():
    # Piden 3 personas pero solo existe 1 empleado: no hay solución posible.
    problem = make_problem(
        num_days=1,
        shifts=[Shift(name="Dia")],
        employees=[Employee(id="Ana")],
        demand={"Dia": [3]},
    )
    with pytest.raises(SolverError):
        solve(problem)
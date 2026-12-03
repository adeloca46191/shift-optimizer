import pytest
from pydantic import ValidationError

from shiftopt import Employee, Problem, Shift, Slot


def make_problem(**overrides) -> Problem:
    base = dict(
        num_days=3,
        shifts=[Shift(name="Comida"), Shift(name="Cena")],
        employees=[Employee(id="Ana"), Employee(id="Luis")],
        demand={"Comida": [1, 1, 1], "Cena": [2, 2, 2]},
    )
    base.update(overrides)
    return Problem(**base)


def test_valid_problem_is_accepted():
    problem = make_problem()
    assert problem.num_days == 3
    assert [e.id for e in problem.employees] == ["Ana", "Luis"]


def test_demand_for_returns_zero_for_shift_without_demand():
    problem = make_problem(demand={"Comida": [1, 2, 3]})
    assert problem.demand_for("Comida", 2) == 3
    assert problem.demand_for("Cena", 0) == 0


def test_label_uses_day_labels_or_falls_back():
    assert make_problem().label(0) == "D1"
    assert make_problem(day_labels=["L", "M", "X"]).label(2) == "X"


def test_problem_can_be_loaded_from_json():
    raw = """
    {
      "num_days": 2,
      "shifts": [{"name": "Dia"}],
      "demand": {"Dia": [1, 1]},
      "employees": [
        {"id": "Ana", "max_shifts": 2,
         "unavailable": [{"day": 1, "shift": "Dia"}]}
      ]
    }
    """
    problem = Problem.model_validate_json(raw)
    assert problem.employees[0].unavailable == [Slot(day=1, shift="Dia")]


@pytest.mark.parametrize(
    "overrides",
    [
        {"demand": {"Inexistente": [1, 1, 1]}},          # turno desconocido
        {"demand": {"Comida": [1, 1]}},                  # longitud incorrecta
        {"demand": {"Comida": [1, 1, -1]}},              # demanda negativa
        {"employees": [Employee(id="Ana"), Employee(id="Ana")]},  # id repetido
        {"employees": []},                               # sin empleados
        {"shifts": [Shift(name="X"), Shift(name="X")]},  # turno repetido
        {"employees": [Employee(id="Ana", unavailable_days=[9])]},  # día fuera de rango
        {"employees": [Employee(id="Ana", unavailable=[Slot(day=0, shift="Noche")])]},
        {"num_days": 0, "demand": {}},                   # horizonte vacío
    ],
)
def test_invalid_problems_are_rejected(overrides):
    with pytest.raises(ValidationError):
        make_problem(**overrides)
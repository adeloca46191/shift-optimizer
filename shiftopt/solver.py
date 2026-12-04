"""Núcleo de optimización: MILP resuelto con HiGHS (scipy.optimize.milp)."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

from .models import Problem


class SolverError(RuntimeError):
    """El solver no devolvió ninguna solución utilizable."""


@dataclass
class Schedule:
    problem: Problem
    status: str  # "optimal" o "time_limit"
    objective: float
    # Lista de (id_empleado, día, nombre_turno)
    assignments: list[tuple[str, int, str]] = field(default_factory=list)


class _Rows:
    """Acumula restricciones del tipo  lb <= (combinación lineal de x) <= ub."""

    def __init__(self) -> None:
        self._r: list[int] = []
        self._c: list[int] = []
        self._v: list[float] = []
        self.lb: list[float] = []
        self.ub: list[float] = []
        self.count = 0

    def add(self, coeffs: dict[int, float], lb: float = -np.inf, ub: float = np.inf):
        for col, val in coeffs.items():
            self._r.append(self.count)
            self._c.append(col)
            self._v.append(val)
        self.lb.append(lb)
        self.ub.append(ub)
        self.count += 1

    def matrix(self, ncols: int):
        return coo_matrix(
            (self._v, (self._r, self._c)), shape=(self.count, ncols)
        ).tocsr()


def solve(problem: Problem, time_limit: float = 30.0) -> Schedule:
    p = problem
    E, D, S = len(p.employees), p.num_days, len(p.shifts)

    def x(e: int, d: int, s: int) -> int:
        """Índice de la variable x[empleado e, día d, turno s]."""
        return (e * D + d) * S + s

    n = E * D * S  # número total de variables

    # Restricción de cobertura: cada (día, turno) necesita al menos `demanda` personas.
    rows = _Rows()
    for d in range(D):
        for s, shift in enumerate(p.shifts):
            rows.add(
                {x(e, d, s): 1.0 for e in range(E)},
                lb=p.demand_for(shift.name, d),
            )

    res = milp(
        c=np.ones(n),  # objetivo: minimizar el número total de turnos asignados
        constraints=LinearConstraint(rows.matrix(n), rows.lb, rows.ub),
        integrality=np.ones(n),  # todas las variables son enteras...
        bounds=Bounds(0, 1),  # ...entre 0 y 1: es decir, binarias
        options={"time_limit": time_limit},
    )
    if res.x is None:
        raise SolverError(f"Sin solución: {res.message}")

    sol = np.rint(res.x).astype(int)
    assignments = [
        (emp.id, d, shift.name)
        for e, emp in enumerate(p.employees)
        for d in range(D)
        for s, shift in enumerate(p.shifts)
        if sol[x(e, d, s)] == 1
    ]
    return Schedule(
        problem=p,
        status="optimal" if res.status == 0 else "time_limit",
        objective=float(res.fun),
        assignments=assignments,
    )
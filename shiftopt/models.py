""" Modelo de datos del problema de turnos """

from __future__ import annotations
from pydantic import BaseModel, Field, model_validator

class Shift(BaseModel):
    """Tipo de turno"""

    name: str
    start: str = ""
    end: str = ""

class Slot(BaseModel):
    """Par dia y turno"""

    day: int
    shift: str

class Employee(BaseModel):
    """Un empleado"""

    id: str
    # Dias completos que NO puede trabajar
    unavailable_days: list[int] = Field(default_factory=list)
    # Turnos completos que NO puede trabajar
    unavailable: list[Slot] = Field(default_factory=list)
    # Maximos turnos
    max_shifts: int | None = Field(default=None, ge=0)

class Problem(BaseModel):
    """Problema de turnos"""

    num_days: int = Field(gt=0)
    day_labels: list[str] | None = None
    shifts: list[Shift]
    employees: list[Employee]
    #demand[nobre_turno][dia] = empleados requeridos
    demand: dict[str, list[int]]

    def label(self, day: int) -> str:
        """Devuelve la etiqueta del dia"""
        if self.day_labels:
            return self.day_labels[day]
        return f"D{day + 1}"
    
    def demand_for(self, shift: str, day: int) -> int:
        """Devuelve la demanda de un turno en un dia"""
        return self.demand.get(shift, [0] * self.num_days)[day]

    @model_validator(mode="after")
    def _validate(self) -> Problem:
        names = [s.name for s in self.shifts]
        if not names:
            raise ValueError("Hace falta al menos un turno")
        if len(set(names)) != len(names):
            raise ValueError("Los nombres de turno deben ser únicos")

        ids = [e.id for e in self.employees]
        if not ids:
            raise ValueError("Hace falta al menos un empleado")
        if len(set(ids)) != len(ids):
            raise ValueError("Los ids de empleado deben ser únicos")

        if self.day_labels is not None and len(self.day_labels) != self.num_days:
            raise ValueError("day_labels debe tener num_days elementos")

        for shift, per_day in self.demand.items():
            if shift not in names:
                raise ValueError(f"Demanda para un turno desconocido: {shift!r}")
            if len(per_day) != self.num_days:
                raise ValueError(
                    f"La demanda de {shift!r} debe tener {self.num_days} valores"
                )
            if any(v < 0 for v in per_day):
                raise ValueError(f"La demanda de {shift!r} no puede ser negativa")

        for e in self.employees:
            for d in e.unavailable_days:
                if not 0 <= d < self.num_days:
                    raise ValueError(f"{e.id}: día fuera de rango ({d})")
            for slot in e.unavailable:
                if not 0 <= slot.day < self.num_days:
                    raise ValueError(f"{e.id}: día fuera de rango ({slot.day})")
                if slot.shift not in names:
                    raise ValueError(f"{e.id}: turno desconocido {slot.shift!r}")
        return self
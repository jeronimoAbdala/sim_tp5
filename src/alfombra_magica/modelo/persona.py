"""Objeto temporal: una persona que llega a deslizarse."""

from __future__ import annotations

from dataclasses import dataclass

from .estados import BAJANDO, EN_COLA, FINALIZO


@dataclass
class Persona:
    id: int
    llegada: float
    inicio: float | None = None
    fin: float | None = None

    def estado(self, reloj: float) -> str:
        if self.inicio is None or self.inicio > reloj + 1e-12:
            return EN_COLA
        if self.fin is not None and self.fin <= reloj + 1e-12:
            return FINALIZO
        return BAJANDO

    @property
    def espera(self) -> float | None:
        return None if self.inicio is None else self.inicio - self.llegada

    def espera_hasta(self, reloj: float) -> float:
        """Espera en cola hasta `reloj` (si todavía no subió, sigue sumando)."""
        hasta = self.inicio if self.inicio is not None and self.inicio <= reloj else reloj
        return hasta - self.llegada

    def tiempo_en_sistema(self, reloj: float) -> float:
        hasta = min(self.fin, reloj) if self.fin is not None else reloj
        return hasta - self.llegada

    def foto(self, reloj: float) -> dict:
        """Cómo se ve la persona en el vector de estado en el instante `reloj`."""
        return {
            "Nº": self.id,
            "Estado": self.estado(reloj),
            "Hora de llegada (min)": self.llegada,
            "Tiempo en el sistema (min)": self.tiempo_en_sistema(reloj),
            "Espera acumulada (min)": self.espera_hasta(reloj),
        }

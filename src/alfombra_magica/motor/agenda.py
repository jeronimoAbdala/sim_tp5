"""Agenda de eventos futuros: siempre sale el de menor tiempo (heapq)."""

from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass

from ..modelo.eventos import PRIORIDAD


@dataclass(frozen=True)
class EventoAgendado:
    tiempo: float
    nombre: str
    persona_id: int | None = None


class Agenda:
    def __init__(self) -> None:
        self._heap: list[tuple[float, int, int, EventoAgendado]] = []
        self._orden = itertools.count()
        self.agendados = 0

    def agendar(self, tiempo: float, nombre: str, persona_id: int | None = None) -> None:
        evento = EventoAgendado(tiempo, nombre, persona_id)
        heapq.heappush(self._heap, (tiempo, PRIORIDAD[nombre], next(self._orden), evento))
        self.agendados += 1

    def proximo(self) -> EventoAgendado:
        return heapq.heappop(self._heap)[-1]

    def __bool__(self) -> bool:
        return bool(self._heap)

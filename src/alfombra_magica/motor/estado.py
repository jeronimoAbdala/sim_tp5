"""Todo lo que cambia durante una corrida (reloj, objetos, agenda y registros)."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..aleatorios.generador import GeneradorRND
from ..modelo import Alfombra, Cola, Contadores, Persona
from ..parametros import Parametros
from .agenda import Agenda
from .vector_estado import FilaVector


@dataclass
class EstadoSimulacion:
    p: Parametros
    rnd: GeneradorRND
    tiempo_deslizamiento: float
    reloj: float = 0.0
    proxima_llegada: float = 0.0
    proximo_corte: float = 0.0
    proxima_limpieza: float = 0.0
    agenda: Agenda = field(default_factory=Agenda)
    cola: Cola = field(default_factory=Cola)
    alfombra: Alfombra = field(default_factory=Alfombra)
    contadores: Contadores = field(default_factory=Contadores)
    personas: list[Persona] = field(default_factory=list)
    # registros
    vector: list[FilaVector] = field(default_factory=list)
    traza_cola: list[tuple[float, int]] = field(default_factory=lambda: [(0.0, 0)])
    intervalos_limpieza: list[tuple[float, float]] = field(default_factory=list)
    intervalos_corte: list[tuple[float, float]] = field(default_factory=list)
    inicio_corte: float = 0.0
    corte_actual_ya_bloqueo: bool = False

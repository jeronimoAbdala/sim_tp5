"""Fila del vector de estado: una por evento."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from ..modelo.persona import Persona

if TYPE_CHECKING:
    from .estado import EstadoSimulacion


@dataclass
class Efecto:
    """Lo que devuelve cada evento para armar su fila."""
    detalle: str
    rnd: float | None = None
    tel: float | None = None
    persona: Persona | None = None
    subieron: list[Persona] = field(default_factory=list)


@dataclass
class FilaVector:
    fila: int
    evento: str
    reloj: float
    detalle: str
    # llegada
    rnd_llegada: float | None
    tel: float | None
    proxima_llegada: float
    # deslizamiento
    tiempo_deslizamiento: float | None
    fin_deslizamiento: float | None
    # suspensiones
    proximo_corte: float
    proxima_limpieza: float
    fin_limpieza: float | None
    # alfombra (servidor) y cola
    estado_alfombra: str
    cola: int
    # contadores
    atendidas: int
    espera_acumulada: float
    cola_maxima: int
    espera_maxima: float
    tiempo_ocupada: float
    # persona del evento (objeto temporal)
    persona_n: int | None
    persona_estado: str | None
    persona_llegada: float | None
    persona_tiempo_sistema: float | None
    persona_espera: float | None
    # todas las personas en el sistema en este instante
    personas_en_sistema: list[dict] = field(default_factory=list, repr=False)


def armar_fila(est: EstadoSimulacion, evento: str, efecto: Efecto) -> FilaVector:
    presentes = est.cola.personas() + est.alfombra.bajando
    if efecto.persona is not None and efecto.persona not in presentes:
        presentes = [efecto.persona] + presentes
    presentes.sort(key=lambda x: x.id)
    foto = efecto.persona.foto(est.reloj) if efecto.persona is not None else {}
    c = est.contadores
    return FilaVector(
        fila=len(est.vector),
        evento=evento,
        reloj=est.reloj,
        detalle=efecto.detalle,
        rnd_llegada=efecto.rnd,
        tel=efecto.tel,
        proxima_llegada=est.proxima_llegada,
        tiempo_deslizamiento=est.tiempo_deslizamiento if efecto.subieron else None,
        fin_deslizamiento=est.alfombra.proximo_fin(),
        proximo_corte=est.proximo_corte,
        proxima_limpieza=est.proxima_limpieza,
        fin_limpieza=est.alfombra.fin_limpieza,
        estado_alfombra=est.alfombra.estado(),
        cola=len(est.cola),
        atendidas=c.atendidas,
        espera_acumulada=c.espera_acumulada,
        cola_maxima=c.cola_maxima,
        espera_maxima=c.espera_maxima,
        tiempo_ocupada=c.tiempo_ocupada,
        persona_n=foto.get("Nº"),
        persona_estado=foto.get("Estado"),
        persona_llegada=foto.get("Hora de llegada (min)"),
        persona_tiempo_sistema=foto.get("Tiempo en el sistema (min)"),
        persona_espera=foto.get("Espera acumulada (min)"),
        personas_en_sistema=[x.foto(est.reloj) for x in presentes],
    )

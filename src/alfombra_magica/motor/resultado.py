"""Lo que devuelve una corrida: contadores, personas, vector de estado y trazas."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..aleatorios.congruencial import PasoCongruencial
from ..modelo.contadores import Contadores
from ..modelo.persona import Persona
from ..parametros import Parametros
from .vector_estado import FilaVector


def minutos_a_mmss(minutos: float) -> str:
    total = round(minutos * 60, 2)
    m = int(total // 60)
    s = total - 60 * m
    return f"{m}' {s:05.2f}\""


@dataclass
class Resultado:
    parametros: Parametros
    semilla: int
    tiempo_deslizamiento: float
    contadores: Contadores
    personas: list[Persona] = field(repr=False, default_factory=list)
    vector_estado: list[FilaVector] = field(repr=False, default_factory=list)
    traza_cola: list[tuple[float, int]] = field(repr=False, default_factory=list)
    rnds: list[float] = field(repr=False, default_factory=list)
    pasos_rnd: list[PasoCongruencial] = field(repr=False, default_factory=list)   # sólo con el congruencial
    intervalos_limpieza: list[tuple[float, float]] = field(repr=False, default_factory=list)
    intervalos_corte: list[tuple[float, float]] = field(repr=False, default_factory=list)
    en_cola_al_final: int = 0
    en_alfombra_al_final: int = 0
    espera_max_parcial_al_final: float = 0.0
    eventos_procesados: int = 0

    # atajos de lectura
    @property
    def cola_maxima(self) -> int:
        return self.contadores.cola_maxima

    @property
    def reloj_cola_maxima(self) -> float:
        return self.contadores.reloj_cola_maxima

    @property
    def espera_maxima(self) -> float:
        return self.contadores.espera_maxima

    @property
    def persona_espera_maxima(self) -> int | None:
        return self.contadores.persona_espera_maxima

    @property
    def espera_promedio(self) -> float:
        return self.contadores.espera_promedio

    @property
    def personas_llegadas(self) -> int:
        return self.contadores.llegadas

    @property
    def personas_atendidas(self) -> int:
        return self.contadores.atendidas

    @property
    def limpiezas_realizadas(self) -> int:
        return self.contadores.limpiezas

    @property
    def cortes_45(self) -> int:
        return self.contadores.cortes_45

    @property
    def cortes_45_que_bloquearon(self) -> int:
        return self.contadores.cortes_45_que_bloquearon

    @property
    def cola_promedio_tiempo(self) -> float:
        return self.contadores.area_cola / self.parametros.tiempo_fin

    @property
    def ocupacion(self) -> float:
        """Fracción del tiempo con alguien bajando (uso del servidor)."""
        return self.contadores.tiempo_ocupada / self.parametros.tiempo_fin

    def resumen(self) -> dict:
        c = self.contadores
        return {
            "semilla": self.semilla,
            "tiempo_deslizamiento_min": round(self.tiempo_deslizamiento, 6),
            "cola_maxima": c.cola_maxima,
            "reloj_cola_maxima_min": round(c.reloj_cola_maxima, 4),
            "espera_maxima_min": round(c.espera_maxima, 4),
            "espera_maxima_mmss": minutos_a_mmss(c.espera_maxima),
            "persona_espera_maxima": c.persona_espera_maxima,
            "espera_promedio_min": round(c.espera_promedio, 4),
            "personas_llegadas": c.llegadas,
            "personas_iniciadas": c.iniciadas,
            "personas_atendidas": c.atendidas,
            "cola_promedio_en_el_tiempo": round(self.cola_promedio_tiempo, 5),
            "ocupacion_alfombra": round(self.ocupacion, 5),
            "porcentaje_esperaron": round(c.porcentaje_esperaron, 5),
            "tiempo_promedio_en_sistema_min": round(c.tiempo_promedio_en_sistema, 4),
            "generador": self.parametros.generador,
            "limpiezas_realizadas": c.limpiezas,
            "cortes_45": c.cortes_45,
            "cortes_45_con_alguien_bajando": c.cortes_45_activos,
            "cortes_45_que_demoraron_a_alguien": c.cortes_45_que_bloquearon,
            "en_cola_al_final": self.en_cola_al_final,
            "en_alfombra_al_final": self.en_alfombra_al_final,
            "eventos_procesados": self.eventos_procesados,
        }

"""Simulación por eventos discretos de la alfombra mágica (vector de estado).

Eventos del modelo
------------------
* LLEGADA            : llega una persona (próxima llegada = reloj + U(2'55", 3'05")).
* FIN_DESLIZAMIENTO  : una persona termina de bajar los 120 m.
* CORTE_45           : cada 45' se suspenden las tiradas hasta que no haya nadie bajando.
* SUSPENSION_LIMPIEZA: cada 4 hs se suspenden las tiradas; la limpieza (15') empieza
                       cuando deja de haber personas bajando.
* FIN_LIMPIEZA       : termina la limpieza y se reanudan las tiradas.

Ante eventos simultáneos se procesa en este orden (prioridad):
FIN_LIMPIEZA < FIN_DESLIZAMIENTO < SUSPENSION_LIMPIEZA < CORTE_45 < LLEGADA.
"""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass, field

from .integracion import tiempo_deslizamiento
from .parametros import Parametros

LLEGADA = "Llegada"
FIN_DESLIZAMIENTO = "Fin deslizamiento"
CORTE_45 = "Corte 45'"
SUSPENSION_LIMPIEZA = "Suspensión limpieza"
FIN_LIMPIEZA = "Fin limpieza"
INICIO = "Inicialización"

_PRIORIDAD = {
    FIN_LIMPIEZA: 0,
    FIN_DESLIZAMIENTO: 1,
    SUSPENSION_LIMPIEZA: 2,
    CORTE_45: 3,
    LLEGADA: 4,
}


class GeneradorRND:
    """Números pseudoaleatorios U[0,1) redondeados a 4 decimales (como en la cátedra).

    Se puede inyectar una lista fija de RND para reproducir exactamente una corrida
    (por ejemplo, la misma que usa la planilla Excel).
    """

    def __init__(self, semilla: int | None = None, fijos: list[float] | None = None, decimales: int = 4):
        self._rng = random.Random(semilla)
        self._fijos = list(fijos) if fijos is not None else None
        self._decimales = decimales
        self.usados: list[float] = []

    def siguiente(self) -> float:
        if self._fijos is not None:
            if not self._fijos:
                raise RuntimeError("Se agotaron los RND fijos")
            valor = self._fijos.pop(0)
        else:
            valor = round(self._rng.random(), self._decimales)
            if valor >= 1.0:  # el redondeo podría dar 1.0
                valor = 0.9999
        self.usados.append(valor)
        return valor


@dataclass
class RegistroPersona:
    id: int
    llegada: float
    inicio: float | None = None
    fin: float | None = None

    @property
    def espera(self) -> float | None:
        return None if self.inicio is None else self.inicio - self.llegada


@dataclass
class Resultado:
    parametros: Parametros
    tiempo_deslizamiento: float
    cola_maxima: int
    reloj_cola_maxima: float
    espera_maxima: float
    persona_espera_maxima: int | None
    espera_promedio: float
    personas_llegadas: int
    personas_atendidas: int
    cola_promedio_tiempo: float
    limpiezas_realizadas: int
    cortes_45: int
    cortes_45_que_bloquearon: int
    en_cola_al_final: int
    espera_max_parcial_al_final: float
    personas: list[RegistroPersona] = field(repr=False, default_factory=list)
    vector_estado: list[dict] = field(repr=False, default_factory=list)
    traza_cola: list[tuple[float, int]] = field(repr=False, default_factory=list)
    rnds: list[float] = field(repr=False, default_factory=list)
    intervalos_limpieza: list[tuple[float, float]] = field(repr=False, default_factory=list)

    def resumen(self) -> dict:
        return {
            "tiempo_deslizamiento_min": round(self.tiempo_deslizamiento, 6),
            "cola_maxima": self.cola_maxima,
            "reloj_cola_maxima_min": round(self.reloj_cola_maxima, 4),
            "espera_maxima_min": round(self.espera_maxima, 4),
            "espera_maxima_mmss": minutos_a_mmss(self.espera_maxima),
            "persona_espera_maxima": self.persona_espera_maxima,
            "espera_promedio_min": round(self.espera_promedio, 4),
            "personas_llegadas": self.personas_llegadas,
            "personas_atendidas": self.personas_atendidas,
            "cola_promedio_en_el_tiempo": round(self.cola_promedio_tiempo, 5),
            "limpiezas_realizadas": self.limpiezas_realizadas,
            "cortes_45": self.cortes_45,
            "cortes_45_que_bloquearon_a_alguien": self.cortes_45_que_bloquearon,
            "en_cola_al_final": self.en_cola_al_final,
        }


def minutos_a_mmss(minutos: float) -> str:
    total = round(minutos * 60, 2)
    m = int(total // 60)
    s = total - 60 * m
    return f"{m}' {s:05.2f}\""


def simular(
    p: Parametros = Parametros(),
    semilla: int | None = 2026,
    rnds_fijos: list[float] | None = None,
    guardar_vector: bool = True,
) -> Resultado:
    """Ejecuta una corrida de 40 hs y devuelve las estadísticas."""
    t_desl = tiempo_deslizamiento(p.metodo_integracion, p.largo_alfombra, p.paso_h)
    gen = GeneradorRND(semilla, rnds_fijos)

    # ------------------------------------------------------------------ estado
    reloj = 0.0
    rnd = gen.siguiente()
    tel = p.llegada_min + rnd * (p.llegada_max - p.llegada_min)
    prox_llegada = reloj + tel
    prox_corte = p.periodo_corte
    prox_limpieza = p.periodo_limpieza
    fin_limpieza: float | None = None

    bajando: list[tuple[int, float]] = []    # (id persona, hora fin)
    cola: deque[RegistroPersona] = deque()
    suspendida_45 = False
    limpieza_pendiente = False

    personas: list[RegistroPersona] = []
    vector: list[dict] = []
    traza: list[tuple[float, int]] = [(0.0, 0)]

    cola_max, reloj_cola_max = 0, 0.0
    espera_max, persona_espera_max = 0.0, None
    acum_espera, atendidos = 0.0, 0
    area_cola, reloj_anterior = 0.0, 0.0
    limpiezas, cortes, cortes_bloqueo = 0, 0, 0
    intervalos_limpieza: list[tuple[float, float]] = []

    def estado_alfombra() -> str:
        if fin_limpieza is not None:
            return "En limpieza"
        if limpieza_pendiente:
            return "Suspendida (espera vaciado p/ limpieza)"
        if suspendida_45:
            return "Suspendida (corte 45')"
        return "Ocupada" if bajando else "Libre"

    def suspendida() -> bool:
        return suspendida_45 or limpieza_pendiente or fin_limpieza is not None

    def intentar_lanzar() -> list[tuple[int, float]]:
        nonlocal espera_max, persona_espera_max, acum_espera, atendidos
        lanzados = []
        while cola and not suspendida() and (p.modo == "simultaneo" or not bajando):
            per = cola.popleft()
            per.inicio = reloj
            per.fin = reloj + t_desl
            bajando.append((per.id, per.fin))
            espera = per.inicio - per.llegada
            acum_espera += espera
            atendidos += 1
            if espera > espera_max + 1e-12:
                espera_max, persona_espera_max = espera, per.id
            lanzados.append((per.id, espera))
        return lanzados

    def registrar(evento: str, detalle: str, rnd_ev=None, tel_ev=None, lanzados=()):
        if not guardar_vector:
            return
        vector.append({
            "N°": len(vector),
            "Evento": evento,
            "Detalle": detalle,
            "Reloj (min)": round(reloj, 6),
            "RND llegada": rnd_ev,
            "Tiempo entre llegadas": None if tel_ev is None else round(tel_ev, 6),
            "Próxima llegada": round(prox_llegada, 6),
            "Tiempo deslizamiento": round(t_desl, 6),
            "Fin deslizamiento": round(min(f for _, f in bajando), 6) if bajando else None,
            "Próximo corte 45'": prox_corte,
            "Próxima suspensión limpieza": prox_limpieza,
            "Fin limpieza": None if fin_limpieza is None else round(fin_limpieza, 6),
            "Estado alfombra": estado_alfombra(),
            "Personas bajando": len(bajando),
            "Cola": len(cola),
            "Espera de quien inicia": ", ".join(f"P{i}: {e:.4f}" for i, e in lanzados) or None,
            "Cola máxima": cola_max,
            "Espera máxima": round(espera_max, 6),
            "Acum. espera": round(acum_espera, 6),
            "Atendidos": atendidos,
        })

    registrar(INICIO, "Se genera la primera llegada", rnd, tel)

    # ------------------------------------------------------------ bucle de eventos
    while True:
        candidatos = [(prox_llegada, LLEGADA), (prox_corte, CORTE_45), (prox_limpieza, SUSPENSION_LIMPIEZA)]
        if bajando:
            candidatos.append((min(f for _, f in bajando), FIN_DESLIZAMIENTO))
        if fin_limpieza is not None:
            candidatos.append((fin_limpieza, FIN_LIMPIEZA))
        t_ev, evento = min(candidatos, key=lambda c: (round(c[0], 9), _PRIORIDAD[c[1]]))
        if t_ev > p.tiempo_fin + 1e-9:
            break

        area_cola += len(cola) * (t_ev - reloj_anterior)
        reloj = reloj_anterior = t_ev
        rnd_ev = tel_ev = None
        lanzados: list = []

        if evento == LLEGADA:
            per = RegistroPersona(id=len(personas) + 1, llegada=reloj)
            personas.append(per)
            cola.append(per)
            rnd_ev = gen.siguiente()
            tel_ev = p.llegada_min + rnd_ev * (p.llegada_max - p.llegada_min)
            prox_llegada = reloj + tel_ev
            lanzados = intentar_lanzar()
            detalle = f"Llega P{per.id}"

        elif evento == FIN_DESLIZAMIENTO:
            idx = min(range(len(bajando)), key=lambda k: bajando[k][1])
            pid, _ = bajando.pop(idx)
            detalle = f"P{pid} termina de bajar"
            if not bajando:
                if suspendida_45:
                    suspendida_45 = False
                    detalle += "; se levanta el corte de 45'"
                if limpieza_pendiente:
                    limpieza_pendiente = False
                    fin_limpieza = reloj + p.duracion_limpieza
                    limpiezas += 1
                    intervalos_limpieza.append((reloj, fin_limpieza))
                    detalle += "; comienza la limpieza"
            lanzados = intentar_lanzar()

        elif evento == CORTE_45:
            cortes += 1
            prox_corte += p.periodo_corte
            if bajando:
                suspendida_45 = True
                detalle = "Se suspenden las tiradas hasta que no haya nadie bajando"
            else:
                detalle = "Nadie bajando: el corte no produce efecto"

        elif evento == SUSPENSION_LIMPIEZA:
            prox_limpieza += p.periodo_limpieza
            if bajando:
                limpieza_pendiente = True
                detalle = "Se suspenden las tiradas; se espera que terminen de bajar"
            else:
                fin_limpieza = reloj + p.duracion_limpieza
                limpiezas += 1
                intervalos_limpieza.append((reloj, fin_limpieza))
                detalle = "Nadie bajando: comienza la limpieza"

        else:  # FIN_LIMPIEZA
            fin_limpieza = None
            detalle = "Termina la limpieza; se reanudan las tiradas"
            lanzados = intentar_lanzar()

        # ¿el corte de 45' frenó a alguien que, sin él, hubiera podido bajar?
        if suspendida_45 and cola and not limpieza_pendiente and fin_limpieza is None \
                and (p.modo == "simultaneo" or not bajando):
            cortes_bloqueo += 1

        if len(cola) > cola_max:
            cola_max, reloj_cola_max = len(cola), reloj
        traza.append((reloj, len(cola)))
        registrar(evento, detalle, rnd_ev, tel_ev, lanzados)

    area_cola += len(cola) * (p.tiempo_fin - reloj_anterior)
    traza.append((p.tiempo_fin, len(cola)))
    espera_parcial = max((p.tiempo_fin - per.llegada for per in cola), default=0.0)

    return Resultado(
        parametros=p,
        tiempo_deslizamiento=t_desl,
        cola_maxima=cola_max,
        reloj_cola_maxima=reloj_cola_max,
        espera_maxima=espera_max,
        persona_espera_maxima=persona_espera_max,
        espera_promedio=acum_espera / atendidos if atendidos else 0.0,
        personas_llegadas=len(personas),
        personas_atendidas=atendidos,
        cola_promedio_tiempo=area_cola / p.tiempo_fin,
        limpiezas_realizadas=limpiezas,
        cortes_45=cortes,
        cortes_45_que_bloquearon=cortes_bloqueo,
        en_cola_al_final=len(cola),
        espera_max_parcial_al_final=espera_parcial,
        personas=personas,
        vector_estado=vector,
        traza_cola=traza,
        rnds=gen.usados,
        intervalos_limpieza=intervalos_limpieza,
    )

"""Motor de simulación por eventos discretos de la alfombra mágica.

Mecánica (la misma que en el vector de estado de la cátedra):

    1. Se tira un RND.
    2. Se calcula el tiempo con su distribución (TEL = a + RND·(b − a)).
    3. Ese tiempo se SUMA al reloj y se agenda el evento (próxima llegada = reloj + TEL).
    4. El próximo evento es siempre el de menor tiempo de la agenda (heapq).

Eventos
-------
Inicio · Llegada persona · Fin deslizamiento · Corte 45 min · Fin corte 45 min ·
Suspensión limpieza · Inicio limpieza · Fin limpieza · Fin simulación.

* Corte 45 min: en 45, 90, 135… si alguien está bajando se suspenden las tiradas;
  cuando termina de bajar ocurre "Fin corte 45 min" y se reanudan.
* Suspensión limpieza: en 240, 480… se suspenden las tiradas. Si nadie baja, en ese
  mismo instante ocurre "Inicio limpieza"; si alguien baja, la limpieza empieza cuando
  termina. "Fin limpieza" ocurre 15 min después del inicio.

Empates: se procesan según `modelos.PRIORIDAD` (Fin limpieza primero, Fin simulación último).
"""

from __future__ import annotations

import heapq
import itertools
from collections import deque
from dataclasses import dataclass, field

from .distribuciones import GeneradorRND, uniforme
from .integracion import tiempo_deslizamiento
from .modelos import (
    CORTE_45, EN_LIMPIEZA, FIN_CORTE_45, FIN_DESLIZAMIENTO, FIN_LIMPIEZA, FIN_SIMULACION,
    INICIO, INICIO_LIMPIEZA, LIBRE, LLEGADA, OCUPADA, PRIORIDAD, SUSPENDIDA_CORTE,
    SUSPENDIDA_LIMPIEZA, SUSPENSION_LIMPIEZA, FilaVector, Metricas, Persona,
)
from .parametros import Parametros


@dataclass
class Resultado:
    parametros: Parametros
    semilla: int
    tiempo_deslizamiento: float
    metricas: Metricas
    personas: list[Persona] = field(repr=False, default_factory=list)
    vector_estado: list[FilaVector] = field(repr=False, default_factory=list)
    traza_cola: list[tuple[float, int]] = field(repr=False, default_factory=list)
    rnds: list[float] = field(repr=False, default_factory=list)
    intervalos_limpieza: list[tuple[float, float]] = field(repr=False, default_factory=list)
    intervalos_corte: list[tuple[float, float]] = field(repr=False, default_factory=list)
    en_cola_al_final: int = 0
    en_alfombra_al_final: int = 0
    espera_max_parcial_al_final: float = 0.0
    eventos_procesados: int = 0

    # --- atajos con los nombres que usan simular.py, el Excel y los tests ---
    @property
    def cola_maxima(self) -> int:
        return self.metricas.cola_maxima

    @property
    def reloj_cola_maxima(self) -> float:
        return self.metricas.reloj_cola_maxima

    @property
    def espera_maxima(self) -> float:
        return self.metricas.espera_maxima

    @property
    def persona_espera_maxima(self) -> int | None:
        return self.metricas.persona_espera_maxima

    @property
    def espera_promedio(self) -> float:
        return self.metricas.espera_promedio

    @property
    def personas_llegadas(self) -> int:
        return self.metricas.llegadas

    @property
    def personas_atendidas(self) -> int:
        return self.metricas.atendidas

    @property
    def personas_iniciadas(self) -> int:
        return self.metricas.iniciadas

    @property
    def limpiezas_realizadas(self) -> int:
        return self.metricas.limpiezas

    @property
    def cortes_45(self) -> int:
        return self.metricas.cortes_45

    @property
    def cortes_45_que_bloquearon(self) -> int:
        return self.metricas.cortes_45_que_bloquearon

    @property
    def cola_promedio_tiempo(self) -> float:
        return self.metricas.area_cola / self.parametros.tiempo_fin

    def resumen(self) -> dict:
        m = self.metricas
        return {
            "semilla": self.semilla,
            "tiempo_deslizamiento_min": round(self.tiempo_deslizamiento, 6),
            "cola_maxima": m.cola_maxima,
            "reloj_cola_maxima_min": round(m.reloj_cola_maxima, 4),
            "espera_maxima_min": round(m.espera_maxima, 4),
            "espera_maxima_mmss": minutos_a_mmss(m.espera_maxima),
            "persona_espera_maxima": m.persona_espera_maxima,
            "espera_promedio_min": round(m.espera_promedio, 4),
            "personas_llegadas": m.llegadas,
            "personas_iniciadas": m.iniciadas,
            "personas_atendidas": m.atendidas,
            "cola_promedio_en_el_tiempo": round(self.cola_promedio_tiempo, 5),
            "limpiezas_realizadas": m.limpiezas,
            "cortes_45": m.cortes_45,
            "cortes_45_con_alguien_bajando": m.cortes_45_activos,
            "cortes_45_que_demoraron_a_alguien": m.cortes_45_que_bloquearon,
            "en_cola_al_final": self.en_cola_al_final,
            "en_alfombra_al_final": self.en_alfombra_al_final,
            "eventos_procesados": self.eventos_procesados,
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
    """Ejecuta una corrida completa (por defecto 40 hs = 2400 min).

    semilla = 0 o None -> semilla aleatoria (queda registrada en `Resultado.semilla`).
    """
    t_desl = tiempo_deslizamiento(p.metodo_integracion, p.largo_alfombra, p.paso_h, p.coeficientes)
    gen = GeneradorRND(semilla, rnds_fijos)
    m = Metricas()

    # ------------------------------------------------------------- agenda (heapq)
    agenda: list[tuple[float, int, int, str, int | None]] = []
    secuencia = itertools.count()

    def agendar(t: float, evento: str, dato: int | None = None) -> None:
        heapq.heappush(agenda, (t, PRIORIDAD[evento], next(secuencia), evento, dato))

    # ------------------------------------------------------------- estado
    reloj = 0.0
    prox_corte = p.periodo_corte
    prox_limpieza = p.periodo_limpieza
    fin_limpieza: float | None = None
    suspendida_45 = False
    limpieza_pendiente = False
    corte_actual_bloqueo = False   # el corte vigente ya demoró a alguien
    inicio_corte = 0.0

    personas: list[Persona] = []
    cola: deque[Persona] = deque()
    bajando: list[Persona] = []
    vector: list[FilaVector] = []
    traza: list[tuple[float, int]] = [(0.0, 0)]
    intervalos_limpieza: list[tuple[float, float]] = []
    intervalos_corte: list[tuple[float, float]] = []

    def suspendida() -> bool:
        return suspendida_45 or limpieza_pendiente or fin_limpieza is not None

    def estado_alfombra() -> str:
        if fin_limpieza is not None:
            return EN_LIMPIEZA
        if limpieza_pendiente:
            return SUSPENDIDA_LIMPIEZA
        if suspendida_45:
            return SUSPENDIDA_CORTE
        return OCUPADA if bajando else LIBRE

    def intentar_lanzar() -> list[Persona]:
        """Si la alfombra lo permite, sube el primero de la cola (FIFO)."""
        lanzadas = []
        while cola and not suspendida() and (p.modo == "simultaneo" or not bajando):
            per = cola.popleft()
            per.inicio = reloj
            per.fin = reloj + t_desl          # tiempo de deslizamiento SUMADO al reloj
            bajando.append(per)
            agendar(per.fin, FIN_DESLIZAMIENTO, per.id)
            espera = per.inicio - per.llegada
            m.espera_acumulada += espera
            m.iniciadas += 1
            if espera > m.espera_maxima + 1e-12:
                m.espera_maxima, m.persona_espera_maxima = espera, per.id
            lanzadas.append(per)
        return lanzadas

    def registrar(evento, detalle, rnd=None, tel=None, persona: Persona | None = None, lanzadas=()):
        if not guardar_vector:
            return
        presentes = list(cola) + bajando
        if persona is not None and persona not in presentes:
            presentes = [persona] + presentes
        presentes.sort(key=lambda x: x.id)
        foto = persona.foto(reloj) if persona is not None else None
        vector.append(FilaVector(
            fila=len(vector),
            evento=evento,
            reloj=reloj,
            detalle=detalle,
            rnd_llegada=rnd,
            tel=tel,
            proxima_llegada=prox_llegada,
            tiempo_deslizamiento=t_desl if lanzadas else None,
            fin_deslizamiento=min(x.fin for x in bajando) if bajando else None,
            proximo_corte=prox_corte,
            proxima_limpieza=prox_limpieza,
            fin_limpieza=fin_limpieza,
            estado_alfombra=estado_alfombra(),
            cola=len(cola),
            atendidas=m.atendidas,
            espera_acumulada=m.espera_acumulada,
            cola_maxima=m.cola_maxima,
            espera_maxima=m.espera_maxima,
            persona_n=foto["Nº"] if foto else None,
            persona_estado=foto["Estado"] if foto else None,
            persona_llegada=foto["Hora de llegada (min)"] if foto else None,
            persona_tiempo_sistema=foto["Tiempo en el sistema (min)"] if foto else None,
            persona_espera=foto["Espera acumulada (min)"] if foto else None,
            personas_en_sistema=[x.foto(reloj) for x in presentes],
        ))

    def texto_lanzadas(lanzadas) -> str:
        return "; ".join(f"P{x.id} sube a la alfombra (esperó {x.espera:.4f} min)" for x in lanzadas)

    # ------------------------------------------------------------- Inicio (t = 0)
    rnd = gen.siguiente()
    tel = uniforme(rnd, p.llegada_min, p.llegada_max)
    prox_llegada = reloj + tel
    agendar(prox_llegada, LLEGADA)
    agendar(prox_corte, CORTE_45)
    agendar(prox_limpieza, SUSPENSION_LIMPIEZA)
    agendar(p.tiempo_fin, FIN_SIMULACION)
    registrar(INICIO, f"Se genera la primera llegada: 0 + {tel:.4f} = {prox_llegada:.4f} min", rnd, tel)

    # ------------------------------------------------------------- bucle de eventos
    while agenda:
        t_ev, _, _, evento, dato = heapq.heappop(agenda)
        if t_ev > p.tiempo_fin + 1e-9:
            break
        m.area_cola += len(cola) * (t_ev - reloj)
        reloj = t_ev
        rnd = tel = None
        persona: Persona | None = None
        lanzadas: list[Persona] = []

        if evento == LLEGADA:
            persona = Persona(id=len(personas) + 1, llegada=reloj)
            personas.append(persona)
            m.llegadas += 1
            cola.append(persona)
            rnd = gen.siguiente()
            tel = uniforme(rnd, p.llegada_min, p.llegada_max)
            prox_llegada = reloj + tel
            agendar(prox_llegada, LLEGADA)
            lanzadas = intentar_lanzar()
            if persona.inicio is not None:
                detalle = f"Llega P{persona.id} y sube enseguida"
            else:
                detalle = f"Llega P{persona.id} y hace cola ({estado_alfombra().lower()})"
                # ¿el único motivo para no subir es el corte de 45'?
                if suspendida_45 and not limpieza_pendiente and fin_limpieza is None \
                        and (p.modo == "simultaneo" or not bajando) and not corte_actual_bloqueo:
                    corte_actual_bloqueo = True
                    m.cortes_45_que_bloquearon += 1
            detalle += f". Próxima llegada: {reloj:.4f} + {tel:.4f} = {prox_llegada:.4f}"

        elif evento == FIN_DESLIZAMIENTO:
            persona = next(x for x in bajando if x.id == dato)
            bajando.remove(persona)
            m.atendidas += 1
            detalle = f"P{persona.id} termina de bajar"
            if not bajando:
                if limpieza_pendiente:
                    agendar(reloj, INICIO_LIMPIEZA)
                    detalle += "; la alfombra queda vacía y puede empezar la limpieza"
                if suspendida_45:
                    agendar(reloj, FIN_CORTE_45)
                    detalle += "; nadie baja: se levanta el corte de 45 min"
            lanzadas = intentar_lanzar()
            if lanzadas:
                detalle += "; " + texto_lanzadas(lanzadas)

        elif evento == CORTE_45:
            m.cortes_45 += 1
            prox_corte = reloj + p.periodo_corte
            agendar(prox_corte, CORTE_45)
            if bajando:
                suspendida_45, corte_actual_bloqueo, inicio_corte = True, False, reloj
                m.cortes_45_activos += 1
                detalle = "Se suspenden las tiradas hasta que nadie esté bajando"
            else:
                detalle = "Nadie está bajando: el corte no tiene efecto"

        elif evento == FIN_CORTE_45:
            suspendida_45 = False
            intervalos_corte.append((inicio_corte, reloj))
            detalle = "Se reanudan las tiradas"
            lanzadas = intentar_lanzar()
            if lanzadas:
                persona = lanzadas[0]
                detalle += "; " + texto_lanzadas(lanzadas)

        elif evento == SUSPENSION_LIMPIEZA:
            prox_limpieza = reloj + p.periodo_limpieza
            agendar(prox_limpieza, SUSPENSION_LIMPIEZA)
            if fin_limpieza is not None or limpieza_pendiente:
                detalle = "Ya hay una limpieza en curso o pendiente"
            elif bajando:
                limpieza_pendiente = True
                detalle = "Se suspenden las tiradas; la limpieza empieza cuando termine de bajar quien está en la alfombra"
            else:
                limpieza_pendiente = True
                agendar(reloj, INICIO_LIMPIEZA)
                detalle = "Se suspenden las tiradas; nadie baja, la limpieza empieza ya"

        elif evento == INICIO_LIMPIEZA:
            limpieza_pendiente = False
            fin_limpieza = reloj + p.duracion_limpieza
            agendar(fin_limpieza, FIN_LIMPIEZA)
            m.limpiezas += 1
            intervalos_limpieza.append((reloj, fin_limpieza))
            detalle = f"Empieza la limpieza: termina en {reloj:.4f} + {p.duracion_limpieza:g} = {fin_limpieza:.4f}"

        elif evento == FIN_LIMPIEZA:
            fin_limpieza = None
            detalle = "Termina la limpieza; se reanudan las tiradas"
            lanzadas = intentar_lanzar()
            if lanzadas:
                persona = lanzadas[0]
                detalle += "; " + texto_lanzadas(lanzadas)

        else:  # FIN_SIMULACION
            detalle = f"Fin de la simulación ({p.tiempo_fin:g} min)"

        if len(cola) > m.cola_maxima:
            m.cola_maxima, m.reloj_cola_maxima = len(cola), reloj
        traza.append((reloj, len(cola)))
        registrar(evento, detalle, rnd, tel, persona, lanzadas)
        if evento == FIN_SIMULACION:
            break

    m.area_cola += len(cola) * (p.tiempo_fin - reloj)
    return Resultado(
        parametros=p,
        semilla=gen.semilla,
        tiempo_deslizamiento=t_desl,
        metricas=m,
        personas=personas,
        vector_estado=vector,
        traza_cola=traza,
        rnds=gen.usados,
        intervalos_limpieza=intervalos_limpieza,
        intervalos_corte=intervalos_corte,
        en_cola_al_final=len(cola),
        en_alfombra_al_final=len(bajando),
        espera_max_parcial_al_final=max((p.tiempo_fin - x.llegada for x in cola), default=0.0),
        eventos_procesados=next(secuencia),
    )

"""Resolución alternativa "fila por persona" (la misma lógica que usa la planilla Excel).

Como baja una persona por vez, el inicio del deslizamiento de la persona i es:

    candidato_i = max(llegada_i, fin_{i-1})                         (recursión de Lindley)

y luego se lo corrige por las suspensiones:

  * Corte de 45': si en la marca M = 45·k ≤ candidato_i la persona i-1 estaba bajando,
    las tiradas se liberan en fin_{i-1}. Como candidato_i ≥ fin_{i-1}, nunca corre el
    inicio (se deja la columna para mostrar que la regla se respetó).
  * Limpieza: sea L = 240·k la última marca ≤ candidato_i. La limpieza empieza en
    fin_{i-1} si la persona i-1 estaba bajando en L, o en L si no; dura 15'. Si el
    candidato cae dentro de [L, fin_limpieza) se lo corre al fin de la limpieza.

Esta función sirve para validar de forma independiente la simulación por eventos.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..deslizamiento.integracion import tiempo_deslizamiento
from ..parametros import Parametros


@dataclass
class FilaPersona:
    n: int
    rnd: float
    tel: float
    llegada: float
    candidato: float
    marca_45: float
    libera_45: float
    marca_limpieza: float
    inicio_limpieza: float | None
    fin_limpieza: float | None
    inicio: float
    fin: float
    espera: float
    cola_delante: int
    cola_tras_llegada: int


def simular_por_persona(rnds: list[float], p: Parametros = Parametros()) -> list[FilaPersona]:
    t_desl = tiempo_deslizamiento(p.metodo_integracion, p.largo_alfombra, p.paso_h, p.coeficientes)
    filas: list[FilaPersona] = []
    llegada_prev, inicio_prev, fin_prev = 0.0, -math.inf, 0.0
    for n, rnd in enumerate(rnds, start=1):
        tel = p.llegada_min + rnd * (p.llegada_max - p.llegada_min)
        llegada = llegada_prev + tel
        if llegada > p.tiempo_fin:
            break
        cand = max(llegada, fin_prev)

        m45 = math.floor(cand / p.periodo_corte + 1e-12) * p.periodo_corte
        libera45 = fin_prev if (m45 > 0 and inicio_prev < m45 < fin_prev) else m45
        cand = max(cand, libera45)

        ml = math.floor(cand / p.periodo_limpieza + 1e-12) * p.periodo_limpieza
        if ml > 0:
            if filas and filas[-1].marca_limpieza == ml:      # misma limpieza que la persona anterior
                ini_l = filas[-1].inicio_limpieza
            else:
                ini_l = fin_prev if inicio_prev < ml < fin_prev else ml
            fin_l = ini_l + p.duracion_limpieza
            inicio = fin_l if ml <= cand < fin_l else cand
        else:
            ini_l = fin_l = None
            inicio = cand

        fin = inicio + t_desl
        # personas que siguen esperando (todavía no empezaron a bajar) al llegar la persona n
        delante = sum(1 for f in filas if f.inicio > llegada + 1e-12)
        tras = delante + (1 if inicio > llegada + 1e-12 else 0)
        filas.append(FilaPersona(n, rnd, tel, llegada, max(llegada, fin_prev), m45, libera45, ml,
                                 ini_l, fin_l, inicio, fin, inicio - llegada, delante, tras))
        llegada_prev, inicio_prev, fin_prev = llegada, inicio, fin
    return filas


def resumen_por_persona(filas: list[FilaPersona], p: Parametros = Parametros()) -> dict:
    validas = [f for f in filas if f.inicio <= p.tiempo_fin + 1e-9]
    cola_max = max(f.cola_tras_llegada for f in filas)
    esp = max(validas, key=lambda f: f.espera)
    return {"cola_maxima": cola_max, "espera_maxima": esp.espera, "persona_espera_maxima": esp.n}

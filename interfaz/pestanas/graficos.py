"""Pestaña Gráficos: cola en el tiempo, detalle de la limpieza pico y espera por persona."""

from __future__ import annotations

import streamlit as st

from alfombra_magica import Resultado
from alfombra_magica.analisis import graficos

from ..formato import mostrar_figura, num
from ..resumen import limpieza_de_la_cola_maxima


def mostrar(res: Resultado) -> None:
    p = res.parametros
    mostrar_figura(graficos.fig_uso_servidor(res.contadores.tiempo_por_estado, p.tiempo_fin))
    st.caption("Ocupación = tiempo con alguien bajando (Ocupada + Suspendida por corte + Suspendida esperando "
               f"vaciado) = {num(100 * res.ocupacion, 2)} % del horizonte.")
    mostrar_figura(graficos.fig_cola(res.traza_cola, res.intervalos_limpieza, p.tiempo_fin))
    pico = limpieza_de_la_cola_maxima(res)
    if pico:
        mostrar_figura(graficos.fig_cola(
            res.traza_cola, [pico], p.tiempo_fin, ventana=(pico[0] - 8, pico[1] + 8),
            titulo=f"Detalle: limpieza de {num(pico[0], 2)} a {num(pico[1], 2)} min, donde se alcanzó la cola máxima"))
    subieron = [x for x in res.personas if x.inicio is not None]
    if subieron:
        mostrar_figura(graficos.fig_espera([x.id for x in subieron], [x.espera for x in subieron],
                                           res.contadores.persona_espera_maxima))

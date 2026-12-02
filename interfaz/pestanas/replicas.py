"""Pestaña Réplicas: muchas corridas para ver cuánto varían la cola y la espera máximas."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from alfombra_magica import Resultado
from alfombra_magica.analisis import graficos
from alfombra_magica.analisis.montecarlo import replicar

from ..formato import mostrar_figura, num


def mostrar(res: Resultado, n_replicas: int) -> None:
    st.markdown(f"Corre **{n_replicas} simulaciones independientes** con los parámetros de la última corrida "
                f"y semillas {res.semilla}, {res.semilla + 1}, … para ver cuánto varían la cola máxima y la "
                "espera máxima.")
    if st.button("Ejecutar réplicas", key="btn_replicas"):
        barra = st.progress(0.0, text="Réplicas…")

        def avance(i, n):
            if i % 25 == 0 or i == n:
                barra.progress(i / n, text=f"Réplica {i} de {n}")

        st.session_state["replicas"] = replicar(res.parametros, n_replicas, semilla_base=res.semilla,
                                                progreso=avance)
        barra.empty()

    rep = st.session_state.get("replicas")
    if rep is None:
        return
    t = rep.tabla()
    mostrar_figura(graficos.fig_replicas(rep.colas_maximas, rep.esperas_maximas))
    r1, r2 = st.columns(2)
    with r1:
        st.dataframe(pd.DataFrame({
            "Cola máxima (personas)": list(t["cola_maxima_frecuencias"]),
            "Réplicas": list(t["cola_maxima_frecuencias"].values()),
            "Frecuencia relativa": [f"{v / t['replicas']:.1%}".replace(".", ",")
                                    for v in t["cola_maxima_frecuencias"].values()],
        }), hide_index=True, width="stretch")
    with r2:
        st.dataframe(pd.DataFrame({
            "Espera máxima": ["Media (min)", "Desvío (min)", "IC 95 % de la media (min)", "Mínimo / máximo (min)"],
            "Valor": [num(t["espera_maxima_media_min"]), num(t["espera_maxima_desvio_min"]),
                      f"[{num(t['espera_maxima_IC95_min'][0])}; {num(t['espera_maxima_IC95_min'][1])}]",
                      f"{num(t['espera_maxima_min_observada'])} / {num(t['espera_maxima_max_observada'])}"],
        }), hide_index=True, width="stretch")

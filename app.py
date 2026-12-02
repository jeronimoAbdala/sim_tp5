"""Alfombra mágica (Ejercicio 230) – aplicación Streamlit.

Ejecutar con:   python -m streamlit run app.py

Este archivo sólo arma la página; cada sección vive en interfaz/ y la simulación en src/alfombra_magica/.
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
for ruta in (RAIZ, RAIZ / "src"):
    if str(ruta) not in sys.path:
        sys.path.insert(0, str(ruta))

import streamlit as st  # noqa: E402

from alfombra_magica import simular  # noqa: E402
from alfombra_magica.aleatorios import muestras_tel  # noqa: E402
from alfombra_magica.analisis.tablas import vector_dataframe  # noqa: E402
from interfaz import barra_lateral, muestras, resumen  # noqa: E402
from interfaz.pestanas import (  # noqa: E402
    deslizamiento, graficos, numeros_aleatorios, planilla, replicas, vector_estado,
)

st.set_page_config(page_title="Alfombra mágica · Simulación", page_icon="🎢", layout="wide")
st.title("Alfombra mágica · Simulación por eventos")
st.caption("Ejercicio 230 · Simulación · UTN FRC. Personas que llegan a deslizarse por una alfombra "
           "de 120 m, con cortes cada 45 min y limpiezas cada 4 hs.")

params, opciones = barra_lateral.leer_parametros()
config = barra_lateral.configuracion(params, opciones)

c1, c2, _ = st.columns([1, 1, 3])
ejecutar = c1.button("Ejecutar simulación", type="primary", width="stretch")
generar = c2.button("Generar muestras", width="stretch")

if params.llegada_min <= 0:
    st.error("El desvío no puede ser mayor o igual que la media: los tiempos entre llegadas serían ≤ 0.")
    st.stop()

if ejecutar:
    try:
        with st.spinner("Simulando…"):
            res = simular(params, semilla=opciones.semilla)
        st.session_state["res"] = res
        st.session_state["res_config"] = config
        st.session_state["vector_df"] = vector_dataframe(res)
        st.session_state.pop("replicas", None)
    except ValueError as e:
        st.error(f"No se pudo simular: {e}")

if generar:
    try:
        _, tels = muestras_tel(opciones.n_muestras, params, opciones.semilla or None)
    except ValueError as e:
        st.error(f"No se pudieron generar las muestras: {e}")
        st.stop()
    st.session_state["muestras"] = {"tels": tels, "a": params.llegada_min, "b": params.llegada_max,
                                    "k": opciones.k_intervalos}

res = st.session_state.get("res")
if res is not None and st.session_state.get("res_config") != config:
    st.warning("Resultados desactualizados: cambiaste parámetros después de simular. "
               "Presioná «Ejecutar simulación» para recalcular.", icon="⚠️")

muestras.mostrar(st.session_state.get("muestras"))

if res is None:
    st.info("Configurá los parámetros en la barra lateral y presioná **Ejecutar simulación**. "
            "Con los valores por defecto (semilla 2026) se reproduce la solución del Excel.")
    st.stop()

resumen.mostrar(res)

tab_vec, tab_rnd, tab_graf, tab_desl, tab_rep, tab_xls = st.tabs(
    ["Vector de estado", "Números aleatorios", "Gráficos", "Deslizamiento (Euler / RK4)", "Réplicas",
     "Planilla (Excel)"])
with tab_vec:
    vector_estado.mostrar(res, st.session_state["vector_df"])
with tab_rnd:
    numeros_aleatorios.mostrar(res, opciones.n_muestras, opciones.k_intervalos)
with tab_graf:
    graficos.mostrar(res)
with tab_desl:
    deslizamiento.mostrar(res.parametros)
with tab_rep:
    replicas.mostrar(res, opciones.n_replicas)
with tab_xls:
    planilla.mostrar(res)

"""Pestaña Vector de estado: tabla paginada, filtro por evento, CSV y objetos temporales."""

from __future__ import annotations

import math

import pandas as pd
import streamlit as st

from alfombra_magica import Resultado
from alfombra_magica.analisis.tablas import csv_libreoffice

from ..formato import columnas_numericas, num
from ..vector_html import leyenda_html, vector_html

FILAS_POR_PAGINA = 300


def mostrar(res: Resultado, df: pd.DataFrame) -> None:
    eventos = list(dict.fromkeys(df["Evento"]))

    filtro = st.multiselect("Mostrar sólo estos eventos (vacío = todos)", eventos, key="filtro_eventos",
                            placeholder="Todos los eventos")
    
    vista = df[df["Evento"].isin(filtro)] if filtro else df

    paginas = max(1, math.ceil(len(vista) / FILAS_POR_PAGINA))
    opciones = [f"{i + 1} · filas {i * FILAS_POR_PAGINA + 1}–{min((i + 1) * FILAS_POR_PAGINA, len(vista))}"
                for i in range(paginas)]
    cpag, cdesc = st.columns([2, 1])
    pagina = opciones.index(cpag.selectbox(f"Página ({paginas} en total, {FILAS_POR_PAGINA} filas por página)",
                                           opciones, key="pagina"))
    cdesc.download_button("Descargar CSV", data=csv_libreoffice(df), file_name="alfombra_magica.csv",
                          mime="text/csv", width="stretch",
                          help="Vector de estado completo, listo para LibreOffice Calc (separador ; y coma decimal).")

    tramo = vista.iloc[pagina * FILAS_POR_PAGINA:(pagina + 1) * FILAS_POR_PAGINA]
    vista_tabla = st.radio("Vista", ["Agrupada por la teoría", "Tabla interactiva (ordenar y buscar)"],
                           horizontal=True, key="vista_vector", label_visibility="collapsed")
    if vista_tabla == "Agrupada por la teoría":
        st.html(vector_html(tramo))
        st.html(leyenda_html())
        st.caption("Pasá el mouse por el título de cada grupo para ver su definición.")
    else:
        st.dataframe(tramo, hide_index=True, width="stretch", height=560, column_config=columnas_numericas(tramo))

    st.subheader("Objetos temporales en una fila")
    ultima = len(res.vector_estado) - 1
    fila = st.number_input("Fila del vector de estado", min_value=0, max_value=ultima, value=min(170, ultima),
                           step=1, key="fila_sel")
    fv = res.vector_estado[int(fila)]
    st.markdown(f"**{fv.evento}** · reloj {num(fv.reloj)} min · alfombra: {fv.estado_alfombra.lower()} — {fv.detalle}")
    if fv.personas_en_sistema:
        personas = pd.DataFrame(fv.personas_en_sistema)
        st.dataframe(personas, hide_index=True, width="stretch", column_config=columnas_numericas(personas))
    else:
        st.caption("No hay personas en el sistema en este instante.")

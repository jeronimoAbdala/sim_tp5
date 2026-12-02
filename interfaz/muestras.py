"""Muestras del tiempo entre llegadas contra la uniforme teórica (histograma y χ²)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from alfombra_magica.aleatorios import prueba_chi2_uniforme
from alfombra_magica.analisis import graficos

from .formato import mostrar_figura, num


def mostrar(muestras: dict | None) -> None:
    if muestras is None:
        return
    tels, a, b, k = muestras["tels"], muestras["a"], muestras["b"], muestras["k"]
    prueba = prueba_chi2_uniforme(tels, a, b, k)
    media = sum(tels) / len(tels)
    varianza = sum((x - media) ** 2 for x in tels) / (len(tels) - 1)
    with st.expander("Muestras del tiempo entre llegadas (TEL)", expanded=True):
        g1, g2 = st.columns([3, 2])
        with g1:
            mostrar_figura(graficos.fig_tel(tels, a, b, k))
        with g2:
            st.markdown(f"**{len(tels)} TEL** generados con TEL = a + RND·(b − a), a = {num(a)} y b = {num(b)} min.")
            st.dataframe(pd.DataFrame({
                "": ["Media (min)", "Varianza (min²)"],
                "Muestra": [num(media, 5), num(varianza, 6)],
                "Teórica": [num((a + b) / 2, 5), num((b - a) ** 2 / 12, 6)],
            }), hide_index=True, width="stretch")
            veredicto = "se acepta" if prueba.acepta else "se rechaza"
            st.markdown(f"**Prueba χ²** con {k} intervalos: χ² = {num(prueba.chi2, 3)}, "
                        f"crítico (α = 0,05; {prueba.grados_libertad} gl) = {num(prueba.chi2_critico, 3)} → "
                        f"**{veredicto}** que los TEL siguen la U(a; b).")
        st.dataframe(pd.DataFrame({
            "Intervalo (min)": [f"[{num(lo)}; {num(hi)})" for lo, hi in prueba.intervalos],
            "Frec. observada": prueba.observadas,
            "Frec. esperada": [num(e, 1) for e in prueba.esperadas],
            "(fo − fe)² / fe": [num((o - e) ** 2 / e, 4) for o, e in zip(prueba.observadas, prueba.esperadas)],
        }), hide_index=True, width="stretch")

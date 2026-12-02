"""Formato de números y piezas visuales reutilizables."""

from __future__ import annotations

import math

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from alfombra_magica.analisis.tablas import COLUMNAS_ENTERAS, COLUMNAS_TEXTO


def num(x: float | None, dec: int = 4) -> str:
    """Formato argentino: 1.234,5678."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    s = f"{x:,.{dec}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def horas_min(minutos: float) -> str:
    h, m = divmod(minutos, 60)
    return f"{int(h)} h {m:04.1f} min".replace(".", ",")


def tarjeta(titulo: str, valor: str, explicacion: str) -> None:
    with st.container(border=True):
        st.metric(titulo, valor)
        st.caption(explicacion)


def mostrar_figura(fig) -> None:
    st.pyplot(fig, clear_figure=True)
    plt.close(fig)


def columnas_numericas(df: pd.DataFrame, decimales: int = 4) -> dict:
    """Formato de las columnas numéricas para la tabla estándar de Streamlit."""
    cfg = {}
    for c in df.columns:
        if c in COLUMNAS_TEXTO or not pd.api.types.is_numeric_dtype(df[c]):
            continue
        entera = c in COLUMNAS_ENTERAS or pd.api.types.is_integer_dtype(df[c]) or c == "Nº"
        cfg[c] = st.column_config.NumberColumn(c, format="%d" if entera else f"%.{decimales}f")
    return cfg

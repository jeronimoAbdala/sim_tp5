"""Vector de estado como tabla HTML con encabezados agrupados según la teoría de la materia."""

from __future__ import annotations

import html
import math

import pandas as pd
import streamlit as st

from alfombra_magica.analisis.tablas import COLUMNAS_ENTERAS, COLUMNAS_TEXTO, GRUPOS_VECTOR

# Tinte suave por tipo de objeto; sirve en tema claro y oscuro.
TINTE = {
    "permanente": "rgba(59, 130, 246, 0.22)",   # objeto permanente (servidor)
    "temporal": "rgba(249, 115, 22, 0.22)",     # objeto temporal (cliente)
    None: "rgba(128, 128, 128, 0.12)",
}


def _tema_oscuro() -> bool:
    try:
        return st.context.theme.type == "dark"
    except Exception:  # noqa: BLE001 - versiones sin st.context.theme
        return False


def _celda(valor, columna: str) -> str:
    if valor is None or (isinstance(valor, float) and math.isnan(valor)) or valor is pd.NA:
        return ""
    if columna in COLUMNAS_TEXTO:
        return html.escape(str(valor))
    if columna in COLUMNAS_ENTERAS:
        return f"{int(valor)}"
    return f"{float(valor):.4f}"


def _corto(columna: str) -> str:
    return columna.split(" · ", 1)[1] if " · " in columna else columna


def vector_html(df: pd.DataFrame, alto: int = 560) -> str:
    oscuro = _tema_oscuro()
    fondo = "#0e1117" if oscuro else "#ffffff"
    texto = "#fafafa" if oscuro else "#31333f"
    borde = "rgba(250,250,250,0.12)" if oscuro else "rgba(49,51,63,0.12)"

    def fondo_encabezado(tipo):
        return f"background: linear-gradient({TINTE[tipo]}, {TINTE[tipo]}), {fondo};"

    fila_grupos, fila_columnas, columnas = [], [], []
    for titulo, tipo, cols, explicacion in GRUPOS_VECTOR:
        fila_grupos.append(
            f'<th colspan="{len(cols)}" title="{html.escape(explicacion)}" style="{fondo_encabezado(tipo)}">'
            f'{html.escape(titulo)}</th>')
        for c in cols:
            fila_columnas.append(f'<th style="{fondo_encabezado(tipo)}">{html.escape(_corto(c))}</th>')
            columnas.append(c)

    cuerpo = []
    for registro in df[columnas].itertuples(index=False, name=None):
        celdas = []
        for c, v in zip(columnas, registro):
            clase = "t" if c in COLUMNAS_TEXTO else "n"
            celdas.append(f'<td class="{clase}">{_celda(v, c)}</td>')
        cuerpo.append("<tr>" + "".join(celdas) + "</tr>")

    return f"""
<style>
.ve-caja {{ max-height: {alto}px; overflow: auto; border: 1px solid {borde}; border-radius: 0.5rem; }}
.ve {{ border-collapse: separate; border-spacing: 0; font-size: 13px; color: {texto}; width: max-content; }}
.ve th, .ve td {{ border-right: 1px solid {borde}; border-bottom: 1px solid {borde}; padding: 4px 8px; }}
.ve thead th {{ position: sticky; font-weight: 600; text-align: center; white-space: normal; }}
.ve thead tr.g th {{ top: 0; height: 44px; max-width: 260px; font-size: 12px; cursor: help; }}
.ve thead tr.c th {{ top: 44px; font-weight: 500; font-size: 12px; max-width: 130px; }}
.ve td {{ background: {fondo}; white-space: nowrap; }}
.ve td.n {{ text-align: right; font-variant-numeric: tabular-nums; }}
.ve tbody tr:hover td {{ background: linear-gradient(rgba(128,128,128,0.10), rgba(128,128,128,0.10)), {fondo}; }}
</style>
<div class="ve-caja"><table class="ve">
<thead><tr class="g">{''.join(fila_grupos)}</tr><tr class="c">{''.join(fila_columnas)}</tr></thead>
<tbody>{''.join(cuerpo)}</tbody>
</table></div>
"""


def leyenda_html() -> str:
    chips = [
        ("permanente", "Objeto permanente (servidor): existe toda la corrida"),
        ("temporal", "Objeto temporal (cliente): entra al llegar y sale al terminar"),
        (None, "Evento, reloj, variables aleatorias, eventos temporizados y acumuladores"),
    ]
    partes = [f'<span style="background:{TINTE[t]};padding:2px 8px;border-radius:4px;margin-right:8px;'
              f'font-size:12px;display:inline-block;margin-top:4px">{html.escape(txt)}</span>' for t, txt in chips]
    return "<div>" + "".join(partes) + "</div>"

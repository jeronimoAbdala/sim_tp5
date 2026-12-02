"""Pestaña Números aleatorios: de dónde sale cada RND, en qué fila se usa y pruebas del generador."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from alfombra_magica import Resultado
from alfombra_magica.aleatorios import muestras_rnd, prueba_chi2_uniforme, prueba_ks_uniforme
from alfombra_magica.aleatorios.congruencial import (
    MIXTO, PYTHON, condiciones_mixto, condiciones_multiplicativo, periodo_teorico,
)
from alfombra_magica.analisis import graficos
from alfombra_magica.analisis.tablas import rnd_dataframe

from ..formato import mostrar_figura, num


def _explicar_generador(res: Resultado) -> None:
    p = res.parametros
    if p.generador == PYTHON:
        st.markdown(f"**Generador:** el de Python, `random.Random({res.semilla})` (Mersenne Twister), "
                    "redondeado a 4 decimales. Elegí un generador congruencial en la barra lateral para ver "
                    "la fórmula de cada RND.")
        return
    c = p.gcl_c if p.generador == MIXTO else 0
    nombre = "mixto" if p.generador == MIXTO else "multiplicativo (c = 0)"
    st.markdown(f"**Generador congruencial {nombre}** con a = {p.gcl_a}, c = {c}, m = {p.gcl_m} y "
                f"X0 = semilla = {res.semilla}.")
    st.latex(r"X_{i+1} = (a \cdot X_i + c) \bmod m \qquad RND_{i+1} = \frac{X_{i+1}}{m}")
    conds = condiciones_mixto(p.gcl_a, c, p.gcl_m) if p.generador == MIXTO else \
        condiciones_multiplicativo(p.gcl_a, p.gcl_m, res.semilla)
    st.dataframe(pd.DataFrame({"Condición": [x.descripcion for x in conds],
                               "¿Se cumple?": ["Sí" if x.cumple else "NO" for x in conds]}),
                 hide_index=True, width="stretch")
    periodo = periodo_teorico(p.generador, p.gcl_a, c, p.gcl_m, res.semilla)
    if periodo:
        st.caption(f"Se cumplen las condiciones: el período es {periodo:,} números "
                   f"({'m' if p.generador == MIXTO else 'm/4'}). La corrida usa {len(res.rnds)}.".replace(",", "."))
    else:
        st.warning("No se cumplen todas las condiciones: el período puede ser corto y los RND repetirse.")


def _un_rnd(res: Resultado, df: pd.DataFrame) -> None:
    k = st.number_input("Seguir un RND (Nº)", min_value=1, max_value=len(df), value=min(85, len(df)), step=1,
                        key="rnd_seguido")
    f = df.iloc[int(k) - 1]
    p = res.parametros
    pasos = []
    if "X(i)" in df.columns:
        pasos.append(f"X = ({p.gcl_a} · {int(f['X(i)'])} + {p.gcl_c if p.generador == MIXTO else 0}) mod {p.gcl_m} "
                     f"= {int(f['a·X(i) + c'])} mod {p.gcl_m} = **{int(f['X(i+1) = (a·X(i) + c) mod m'])}**")
        pasos.append(f"RND = {int(f['X(i+1) = (a·X(i) + c) mod m'])} / {p.gcl_m} = **{f['RND']:.4f}**")
    else:
        pasos.append(f"RND = **{f['RND']:.4f}** (random.Random({res.semilla}), el Nº {int(k)} de la serie)")
    if pd.notna(f.get("Fila del vector")):
        pasos.append(f"TEL = {num(p.llegada_min)} + {f['RND']:.4f} · ({num(p.llegada_max)} − {num(p.llegada_min)}) "
                     f"= **{num(f['TEL (min)'])} min**")
        pasos.append(f"Próxima llegada = {num(f['Reloj (min)'])} + {num(f['TEL (min)'])} = "
                     f"**{num(f['Próxima llegada (min)'])} min** → fila {int(f['Fila del vector'])} "
                     f"({f['Evento']}), {f['Para qué']}")
    st.markdown("\n".join(f"{i}. {x}" for i, x in enumerate(pasos, start=1)))


def mostrar(res: Resultado, n_muestras: int, k_intervalos: int) -> None:
    _explicar_generador(res)

    st.subheader("Cada RND de la corrida y dónde se usa")
    df = rnd_dataframe(res)
    st.caption("Los RND se usan sólo para el tiempo entre llegadas: uno en Inicio y uno en cada Llegada persona "
               "(motor/eventos.py → generar_proxima_llegada). El último cae después del fin de la simulación.")
    st.dataframe(df, hide_index=True, width="stretch", height=320,
                 column_config={"RND": st.column_config.NumberColumn(format="%.4f"),
                                "Reloj (min)": st.column_config.NumberColumn(format="%.4f"),
                                "TEL (min)": st.column_config.NumberColumn(format="%.4f"),
                                "Próxima llegada (min)": st.column_config.NumberColumn(format="%.4f"),
                                "Fila del vector": st.column_config.NumberColumn(format="%d")})
    _un_rnd(res, df)

    st.subheader("Pruebas del generador")
    st.caption(f"{n_muestras} RND del mismo generador y la misma semilla, contra la U(0; 1).")
    if st.button("Probar el generador", key="btn_probar_generador"):
        valores = muestras_rnd(n_muestras, res.parametros, res.semilla)
        st.session_state["prueba_generador"] = (valores, k_intervalos)
    prueba = st.session_state.get("prueba_generador")
    if prueba is None:
        return
    valores, k = prueba
    chi2 = prueba_chi2_uniforme(valores, 0.0, 1.0, k)
    ks = prueba_ks_uniforme(valores)
    g1, g2 = st.columns([3, 2])
    with g1:
        mostrar_figura(graficos.fig_tel(valores, 0.0, 1.0, k, titulo=f"{len(valores)} RND contra la U(0; 1)"))
    with g2:
        media = sum(valores) / len(valores)
        st.dataframe(pd.DataFrame({
            "Prueba": ["Media (teórica 0,5)", "χ² (bondad de ajuste)", "Kolmogorov-Smirnov"],
            "Valor": [num(media, 4), num(chi2.chi2, 3), num(ks.d, 4)],
            "Crítico (α = 0,05)": ["—", f"{num(chi2.chi2_critico, 3)} ({chi2.grados_libertad} gl)", num(ks.d_critico, 4)],
            "Resultado": ["—", "Se acepta" if chi2.acepta else "Se rechaza", "Se acepta" if ks.acepta else "Se rechaza"],
        }), hide_index=True, width="stretch")

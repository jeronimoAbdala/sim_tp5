"""Pestaña Deslizamiento: tabla de Euler (y de RK4) para el tiempo que tarda en bajar."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from alfombra_magica import Parametros
from alfombra_magica.analisis import graficos
from alfombra_magica.analisis.tablas import integracion_dataframe
from alfombra_magica.deslizamiento import euler, rk4

from ..formato import columnas_numericas, mostrar_figura, num
from ..resumen import tiempos_deslizamiento


def mostrar(p: Parametros) -> None:
    t_eu, t_rk, t_ex = tiempos_deslizamiento(p)
    txt_exacto = f"exacto {num(t_ex)}" if t_ex is not None else "exacto: no aplica"
    st.markdown(f"Integración de **dX/dt = {num(p.coef_a)}·X² + ({num(p.coef_b)})·X + {num(p.coef_c)}** desde "
                f"X = 0 hasta X ≥ {num(p.largo_alfombra, 0)} m con h = {num(p.paso_h)}: "
                f"**Euler {num(t_eu)} min**, RK4 {num(t_rk)} min, {txt_exacto} min.")

    _, tabla_eu = euler(p.largo_alfombra, p.paso_h, p.coeficientes)
    st.subheader("Tabla de Euler: X(t + h) = X(t) + h · dX/dt")
    df_eu = integracion_dataframe(tabla_eu, p.largo_alfombra)
    st.dataframe(df_eu, hide_index=True, width="stretch", height=360, column_config=columnas_numericas(df_eu))
    paso = max(1, len(tabla_eu) // 400)
    mostrar_figura(graficos.fig_integracion([0.0] + [f.t_sig for f in tabla_eu[::paso]],
                                            [0.0] + [f.x_sig for f in tabla_eu[::paso]],
                                            p.largo_alfombra, "Posición X(t) por Euler"))

    if p.metodo_integracion == "rk4":
        _, tabla_rk = rk4(p.largo_alfombra, p.paso_h, p.coeficientes)
        st.subheader("Tabla de Runge-Kutta 4")
        df_rk = pd.DataFrame([{"t": f.t, "X (m)": f.x, "k1": f.dxdt, "k2": f.k2, "k3": f.k3, "k4": f.k4,
                               "X(t + h) (m)": f.x_sig} for f in tabla_rk])
        st.dataframe(df_rk, hide_index=True, width="stretch", height=360, column_config=columnas_numericas(df_rk))

"""Barra lateral: lee los parámetros y arma el objeto Parametros."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import streamlit as st

from alfombra_magica import Parametros
from alfombra_magica.aleatorios.congruencial import (
    A_DEFECTO, C_DEFECTO, M_DEFECTO, MIXTO, MULTIPLICATIVO, PYTHON,
)

from .formato import num

METODOS = {"Euler": "euler", "Runge-Kutta 4": "rk4"}
GENERADORES = {"Python (Mersenne Twister)": PYTHON, "Congruencial mixto": MIXTO,
               "Congruencial multiplicativo": MULTIPLICATIVO}


@dataclass
class Opciones:
    semilla: int
    n_muestras: int
    k_intervalos: int
    n_replicas: int


def leer_parametros() -> tuple[Parametros, Opciones]:
    with st.sidebar:
        st.header("Parámetros")
        st.subheader("Llegadas: U(media ± desvío)")
        media = st.number_input("Media entre llegadas (min)", min_value=0.01, value=3.0, step=0.1,
                                format="%.4f", key="media")
        desvio_seg = st.number_input("Desvío ± (seg)", min_value=0.0, value=5.0, step=1.0, format="%.2f",
                                     key="desvio_seg")
        st.caption(f"TEL ~ U({num(media - desvio_seg / 60)}; {num(media + desvio_seg / 60)}) min")

        st.subheader("Alfombra y deslizamiento")
        largo = st.number_input("Largo de la alfombra (m)", min_value=1.0, value=120.0, step=10.0, key="largo")
        st.caption("dX/dt = a·X² + b·X + c   (t = 1 ≡ 1 min)")
        coef_a = st.number_input("a (coeficiente de X²)", value=0.6, step=0.05, format="%.4f", key="coef_a")
        coef_b = st.number_input("b (coeficiente de X)", value=-0.15, step=0.05, format="%.4f", key="coef_b")
        coef_c = st.number_input("c (término independiente)", value=8.0, step=0.5, format="%.4f", key="coef_c")
        metodo = st.selectbox("Método de integración", list(METODOS), key="metodo")
        paso_h = st.number_input("Paso h", min_value=0.0001, max_value=1.0, value=0.01, step=0.001,
                                 format="%.4f", key="paso_h")

        st.subheader("Suspensiones")
        periodo_corte = st.number_input("Intervalo del corte (min)", min_value=1.0, value=45.0, step=5.0,
                                        key="periodo_corte")
        periodo_limpieza = st.number_input("Intervalo de la limpieza (min)", min_value=1.0, value=240.0,
                                           step=10.0, key="periodo_limpieza")
        duracion_limpieza = st.number_input("Duración de la limpieza (min)", min_value=0.0, value=15.0,
                                            step=1.0, key="duracion_limpieza")

        st.subheader("Corrida")
        horizonte_h = st.number_input("Horizonte (horas)", min_value=0.5, value=40.0, step=1.0, key="horizonte_h")
        semilla = st.number_input("Semilla / X0 (0 = aleatoria)", min_value=0, value=2026, step=1, key="semilla")

        st.subheader("Números aleatorios (RND)")
        generador = GENERADORES[st.selectbox("Generador", list(GENERADORES), key="generador")]
        gcl_a, gcl_c, gcl_m = A_DEFECTO, C_DEFECTO, M_DEFECTO
        if generador == PYTHON:
            st.caption("random.Random(semilla), redondeado a 4 decimales.")
        else:
            st.caption("X(i+1) = (a·X(i) + c) mod m · RND = X(i+1) / m · X0 = semilla")
            gcl_a = st.number_input("a", min_value=1, value=A_DEFECTO, step=4, key="gcl_a")
            if generador == MIXTO:
                gcl_c = st.number_input("c", min_value=0, value=C_DEFECTO, step=2, key="gcl_c")
            gcl_m = st.number_input("m", min_value=2, value=M_DEFECTO, step=1, key="gcl_m")
            if generador == MULTIPLICATIVO and semilla % 2 == 0:
                st.warning("El multiplicativo necesita una semilla X0 impar.")

        st.subheader("Muestras y réplicas")
        n_muestras = st.number_input("Muestras de TEL", min_value=100, max_value=200_000, value=10_000,
                                     step=1000, key="n_muestras")
        k_intervalos = st.number_input("Intervalos para χ²", min_value=2, max_value=50, value=10, step=1,
                                       key="k_intervalos")
        n_replicas = st.number_input("Cantidad de réplicas", min_value=2, max_value=10_000, value=1000,
                                     step=100, key="n_replicas")

    params = Parametros(
        llegada_media=media, llegada_desvio=desvio_seg / 60, periodo_corte=periodo_corte,
        periodo_limpieza=periodo_limpieza, duracion_limpieza=duracion_limpieza, largo_alfombra=largo,
        coef_a=coef_a, coef_b=coef_b, coef_c=coef_c, metodo_integracion=METODOS[metodo], paso_h=paso_h,
        tiempo_fin=horizonte_h * 60, generador=generador, gcl_a=int(gcl_a), gcl_c=int(gcl_c), gcl_m=int(gcl_m),
    )
    return params, Opciones(int(semilla), int(n_muestras), int(k_intervalos), int(n_replicas))


def configuracion(params: Parametros, opciones: Opciones) -> dict:
    """Lo que define una corrida: si cambia después de simular, los resultados quedan desactualizados."""
    return {**asdict(params), "semilla": opciones.semilla}

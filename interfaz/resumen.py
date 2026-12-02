"""Resumen general: tarjetas con las respuestas del ejercicio."""

from __future__ import annotations

import streamlit as st

from alfombra_magica import Resultado, minutos_a_mmss
from alfombra_magica.deslizamiento import analitico, euler, rk4

from .formato import horas_min, num, tarjeta


def limpieza_de_la_cola_maxima(res: Resultado) -> tuple[float, float] | None:
    """La limpieza durante la cual se alcanzó la cola máxima (si fue durante una)."""
    t = res.contadores.reloj_cola_maxima
    return next(((i, f) for i, f in res.intervalos_limpieza if i - 1e-9 <= t <= f + 1e-9), None)


def tiempos_deslizamiento(p) -> tuple[float, float, float | None]:
    t_eu = euler(p.largo_alfombra, p.paso_h, p.coeficientes)[0]
    t_rk = rk4(p.largo_alfombra, p.paso_h, p.coeficientes)[0]
    try:
        t_ex = analitico(p.largo_alfombra, p.coeficientes)
    except ValueError:
        t_ex = None
    return t_eu, t_rk, t_ex


def mostrar(res: Resultado) -> None:
    p, c = res.parametros, res.contadores
    st.header("Resumen general")
    generador = {"python": "Python", "congruencial_mixto": "congruencial mixto",
                 "congruencial_multiplicativo": "congruencial multiplicativo"}[p.generador]
    st.caption(f"Horizonte: {num(p.tiempo_fin / 60, 1)} hs = {num(p.tiempo_fin, 0)} min · RND: {generador}, "
               f"semilla {res.semilla} · "
               f"{len(res.vector_estado)} filas en el vector de estado. Cada persona baja en "
               f"{num(res.tiempo_deslizamiento)} min y llegan cada ~{num(p.llegada_media, 2)} min, así que la cola "
               "se forma durante las limpiezas, cuando las tiradas están suspendidas.")

    t_eu, t_rk, t_ex = tiempos_deslizamiento(p)
    txt_exacto = f"exacto {num(t_ex)}" if t_ex is not None else "exacto: no aplica"
    pico = limpieza_de_la_cola_maxima(res)
    txt_pico = f" (durante la limpieza de {num(pico[0], 2)} a {num(pico[1], 2)} min)" if pico else ""

    fila1, fila2 = st.columns(3), st.columns(3)
    with fila1[0]:
        tarjeta("Cola máxima", f"{c.cola_maxima} personas",
                f"Se alcanzó a los {num(c.reloj_cola_maxima, 2)} min = {horas_min(c.reloj_cola_maxima)}{txt_pico}.")
    with fila1[1]:
        tarjeta("Espera máxima en cola", f"{num(c.espera_maxima)} min",
                f"= {minutos_a_mmss(c.espera_maxima).replace('.', ',')} · persona Nº {c.persona_espera_maxima}. "
                f"Espera promedio: {num(c.espera_promedio)} min.")
    with fila1[2]:
        tarjeta("Personas llegadas / atendidas", f"{c.llegadas} / {c.atendidas}",
                f"Atendidas = terminaron de bajar. Al cierre: {res.en_cola_al_final} en cola y "
                f"{res.en_alfombra_al_final} en la alfombra.")
    with fila2[0]:
        tarjeta("Limpiezas realizadas", f"{c.limpiezas}",
                f"Una cada {num(p.periodo_limpieza, 0)} min; duran {num(p.duracion_limpieza, 0)} min desde que "
                "nadie está bajando.")
    with fila2[1]:
        tarjeta("Cortes de 45 min", f"{c.cortes_45}",
                f"{c.cortes_45_activos} encontraron a alguien bajando; {c.cortes_45_que_bloquearon} demoraron a "
                "alguien (con un solo carril igual había que esperar a que termine).")
    with fila2[2]:
        tarjeta("Tiempo de deslizamiento", f"{num(res.tiempo_deslizamiento)} min",
                f"Euler {num(t_eu)} · RK4 {num(t_rk)} · {txt_exacto} (h = {num(p.paso_h)}). "
                f"La simulación usa {'Euler' if p.metodo_integracion == 'euler' else 'Runge-Kutta 4'}.")

    st.subheader("Uso del servidor y otras métricas")
    fila3 = st.columns(4)
    with fila3[0]:
        tarjeta("Ocupación de la alfombra", f"{num(100 * res.ocupacion, 2)} %",
                f"Tiempo con alguien bajando: {num(c.tiempo_ocupada, 2)} de {num(p.tiempo_fin, 0)} min.")
    with fila3[1]:
        tarjeta("Cola promedio en el tiempo (personas)", f"{num(res.cola_promedio_tiempo)}",
                "Área bajo la curva de la cola (∑ cola × tiempo) dividida por el horizonte.")
    with fila3[2]:
        tarjeta("Personas que esperaron", f"{num(100 * c.porcentaje_esperaron, 2)} %",
                f"{c.esperaron} de {c.iniciadas}; esperaron en promedio {num(c.espera_promedio_de_los_que_esperaron)} min.")
    with fila3[3]:
        tarjeta("Tiempo promedio en el sistema", f"{num(c.tiempo_promedio_en_sistema)} min",
                "Espera en cola + deslizamiento, de las personas que terminaron de bajar.")

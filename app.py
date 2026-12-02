"""Alfombra mágica (Ejercicio 230) – aplicación Streamlit.

Ejecutar con:   streamlit run app.py
"""

from __future__ import annotations

import math
import sys
from dataclasses import asdict
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parent
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from alfombra_magica import graficos  # noqa: E402
from alfombra_magica.distribuciones import muestras_tel, prueba_chi2_uniforme  # noqa: E402
from alfombra_magica.integracion import analitico, euler, rk4  # noqa: E402
from alfombra_magica.montecarlo import replicar  # noqa: E402
from alfombra_magica.motor import minutos_a_mmss, simular  # noqa: E402
from alfombra_magica.parametros import Parametros  # noqa: E402
from alfombra_magica.tablas import (  # noqa: E402
    COLUMNAS_ENTERAS, COLUMNAS_TEXTO, csv_libreoffice, integracion_dataframe, vector_dataframe,
)

FILAS_POR_PAGINA = 300
METODOS = {"Euler": "euler", "Runge-Kutta 4": "rk4"}
COLORES_EVENTO = {
    "Inicio": "#e8e8e8", "Fin simulación": "#e8e8e8",
    "Llegada persona": "#dbeafe", "Fin deslizamiento": "#dcfce7",
    "Corte 45 min": "#fef3c7", "Fin corte 45 min": "#fef3c7",
    "Suspensión limpieza": "#ede9fe", "Inicio limpieza": "#ede9fe", "Fin limpieza": "#ede9fe",
}
COLORES_ESTADO = {
    "Libre": "#dcfce7", "Ocupada": "#dbeafe", "Suspendida por corte": "#fef3c7",
    "Suspendida (espera vaciado para limpiar)": "#fde68a", "En limpieza": "#ede9fe",
    "En cola": "#fee2e2", "Bajando": "#dbeafe", "Finalizó": "#dcfce7",
}


# ============================================================================ utilidades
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


def estilo_vector(tramo: pd.DataFrame):
    """Colorea TODA la página: gradiente RdYlGn_r por columna numérica (verde = menor, rojo = mayor)
    y un color por categoría en Evento y estados. Los números se muestran con coma decimal y las
    celdas vacías quedan en blanco."""
    numericas = [c for c in tramo.columns if c not in COLUMNAS_TEXTO]
    valores = tramo[numericas].astype("float64")
    texto = tramo.copy().astype(object)
    for c in numericas:
        dec = 0 if c in COLUMNAS_ENTERAS else 4
        texto[c] = [("" if pd.isna(v) else num(v, dec)) for v in valores[c]]
    texto = texto.fillna("")
    estilo = texto.style
    for c in numericas:  # gradiente por columna, con los valores numéricos (gmap) de esta página
        if valores[c].notna().any():
            estilo = estilo.background_gradient(cmap="RdYlGn_r", subset=[c], gmap=valores[c].to_numpy(), axis=0)
    return (
        estilo
        .map(lambda v: "background-color: #ffffff" if v == "" else "", subset=numericas)
        .map(lambda v: f"background-color: {COLORES_EVENTO.get(v, '#ffffff')}", subset=["Evento"])
        .map(lambda v: f"background-color: {COLORES_ESTADO.get(v, '#ffffff')}",
             subset=["Alfombra · Estado", "Persona · Estado"])
    )


def mostrar(fig) -> None:
    st.pyplot(fig, clear_figure=True)
    plt.close(fig)


# ============================================================================ página
st.set_page_config(page_title="Alfombra mágica · Simulación", page_icon="🎢", layout="wide")
st.title("Alfombra mágica · Simulación por eventos")
st.caption("Ejercicio 230 · Simulación · UTN FRC. Personas que llegan a deslizarse por una alfombra "
           "de 120 m, con cortes cada 45 min y limpiezas cada 4 hs.")

# ---------------------------------------------------------------------------- barra lateral
with st.sidebar:
    st.header("Parámetros")
    st.subheader("Llegadas: U(media ± desvío)")
    media = st.number_input("Media entre llegadas (min)", min_value=0.01, value=3.0, step=0.1, format="%.4f",
                            key="media")
    desvio_seg = st.number_input("Desvío ± (seg)", min_value=0.0, value=5.0, step=1.0, format="%.2f",
                                 key="desvio_seg")
    st.caption(f"TEL ~ U({num(media - desvio_seg / 60)}; {num(media + desvio_seg / 60)}) min")

    st.subheader("Alfombra y deslizamiento")
    largo = st.number_input("Largo de la alfombra (m)", min_value=1.0, value=120.0, step=10.0, key="largo")
    st.caption("dX/dt = a·X² + b·X + c   (t = 1 ≡ 1 min)")
    coef_a = st.number_input("a (coeficiente de X²)", value=0.6, step=0.05, format="%.4f", key="coef_a")
    coef_b = st.number_input("b (coeficiente de X)", value=-0.15, step=0.05, format="%.4f", key="coef_b")
    coef_c = st.number_input("c (término independiente)", value=8.0, step=0.5, format="%.4f", key="coef_c")
    metodo_txt = st.selectbox("Método de integración", list(METODOS), key="metodo")
    paso_h = st.number_input("Paso h", min_value=0.0001, max_value=1.0, value=0.01, step=0.001, format="%.4f",
                             key="paso_h")

    st.subheader("Suspensiones")
    periodo_corte = st.number_input("Intervalo del corte (min)", min_value=1.0, value=45.0, step=5.0,
                                    key="periodo_corte")
    periodo_limpieza = st.number_input("Intervalo de la limpieza (min)", min_value=1.0, value=240.0, step=10.0,
                                       key="periodo_limpieza")
    duracion_limpieza = st.number_input("Duración de la limpieza (min)", min_value=0.0, value=15.0, step=1.0,
                                        key="duracion_limpieza")

    st.subheader("Corrida")
    horizonte_h = st.number_input("Horizonte (horas)", min_value=0.5, value=40.0, step=1.0, key="horizonte_h")
    semilla = st.number_input("Semilla (0 = aleatoria)", min_value=0, value=2026, step=1, key="semilla")

    st.subheader("Muestras y réplicas")
    n_muestras = st.number_input("Muestras de TEL", min_value=100, max_value=200_000, value=10_000, step=1000,
                                 key="n_muestras")
    k_intervalos = st.number_input("Intervalos para χ²", min_value=2, max_value=50, value=10, step=1,
                                   key="k_intervalos")
    n_replicas = st.number_input("Cantidad de réplicas", min_value=2, max_value=10_000, value=1000, step=100,
                                 key="n_replicas")

params = Parametros(
    llegada_media=media, llegada_desvio=desvio_seg / 60, periodo_corte=periodo_corte,
    periodo_limpieza=periodo_limpieza, duracion_limpieza=duracion_limpieza, largo_alfombra=largo,
    coef_a=coef_a, coef_b=coef_b, coef_c=coef_c, metodo_integracion=METODOS[metodo_txt], paso_h=paso_h,
    tiempo_fin=horizonte_h * 60,
)
config_actual = {**asdict(params), "semilla": int(semilla)}

# ---------------------------------------------------------------------------- botones
c1, c2, _ = st.columns([1, 1, 3])
ejecutar = c1.button("Ejecutar simulación", type="primary", width="stretch")
generar = c2.button("Generar muestras", width="stretch")

if params.llegada_min <= 0:
    st.error("El desvío no puede ser mayor o igual que la media: los tiempos entre llegadas serían ≤ 0.")
    st.stop()

if ejecutar:
    try:
        with st.spinner("Simulando…"):
            res = simular(params, semilla=int(semilla))
        st.session_state["res"] = res
        st.session_state["res_config"] = config_actual
        st.session_state["vector_df"] = vector_dataframe(res)
        st.session_state.pop("replicas", None)
    except ValueError as e:
        st.error(f"No se pudo simular: {e}")

if generar:
    rnds, tels = muestras_tel(int(n_muestras), params.llegada_min, params.llegada_max, int(semilla) or None)
    st.session_state["muestras"] = {"tels": tels, "a": params.llegada_min, "b": params.llegada_max,
                                    "k": int(k_intervalos), "config": config_actual}

res = st.session_state.get("res")
if res is not None and st.session_state.get("res_config") != config_actual:
    st.warning("Resultados desactualizados: cambiaste parámetros después de simular. "
               "Presioná «Ejecutar simulación» para recalcular.", icon="⚠️")

# ---------------------------------------------------------------------------- muestras
muestras = st.session_state.get("muestras")
if muestras is not None:
    with st.expander("Muestras del tiempo entre llegadas (TEL)", expanded=True):
        tels, a, b, k = muestras["tels"], muestras["a"], muestras["b"], muestras["k"]
        prueba = prueba_chi2_uniforme(tels, a, b, k)
        media_m = sum(tels) / len(tels)
        var_m = sum((x - media_m) ** 2 for x in tels) / (len(tels) - 1)
        g1, g2 = st.columns([3, 2])
        with g1:
            mostrar(graficos.fig_tel(tels, a, b, k))
        with g2:
            st.markdown(f"**{len(tels)} TEL** generados con TEL = a + RND·(b − a), "
                        f"a = {num(a)} y b = {num(b)} min.")
            st.dataframe(pd.DataFrame({
                "": ["Media (min)", "Varianza (min²)"],
                "Muestra": [num(media_m, 5), num(var_m, 6)],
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

if res is None:
    st.info("Configurá los parámetros en la barra lateral y presioná **Ejecutar simulación**. "
            "Con los valores por defecto (semilla 2026) se reproduce la solución del Excel.")
    st.stop()

p = res.parametros
m = res.metricas

# ---------------------------------------------------------------------------- resumen
st.header("Resumen general")
st.caption(f"Horizonte: {num(p.tiempo_fin / 60, 1)} hs = {num(p.tiempo_fin, 0)} min · semilla {res.semilla} · "
           f"{len(res.vector_estado)} filas en el vector de estado. Cada persona baja en "
           f"{num(res.tiempo_deslizamiento)} min y llegan cada ~{num(p.llegada_media, 2)} min, así que la cola "
           "se forma durante las limpiezas, cuando las tiradas están suspendidas.")

try:
    t_exacto = analitico(p.largo_alfombra, p.coeficientes)
    txt_exacto = f"exacto {num(t_exacto)}"
except ValueError:
    t_exacto, txt_exacto = None, "exacto: no aplica"
t_eu = euler(p.largo_alfombra, p.paso_h, p.coeficientes)[0]
t_rk = rk4(p.largo_alfombra, p.paso_h, p.coeficientes)[0]

limpieza_pico = next(((i, f) for i, f in res.intervalos_limpieza if i - 1e-9 <= m.reloj_cola_maxima <= f + 1e-9), None)
txt_pico = (f" (durante la limpieza de {num(limpieza_pico[0], 2)} a {num(limpieza_pico[1], 2)} min)"
            if limpieza_pico else "")

fila1 = st.columns(3)
fila2 = st.columns(3)
with fila1[0]:
    tarjeta("Cola máxima", f"{m.cola_maxima} personas",
            f"Se alcanzó a los {num(m.reloj_cola_maxima, 2)} min = {horas_min(m.reloj_cola_maxima)}{txt_pico}.")
with fila1[1]:
    tarjeta("Espera máxima en cola", f"{num(m.espera_maxima)} min",
            f"= {minutos_a_mmss(m.espera_maxima).replace('.', ',')} · persona Nº {m.persona_espera_maxima}. "
            f"Espera promedio: {num(m.espera_promedio)} min.")
with fila1[2]:
    tarjeta("Personas llegadas / atendidas", f"{m.llegadas} / {m.atendidas}",
            f"Atendidas = terminaron de bajar. Al cierre: {res.en_cola_al_final} en cola y "
            f"{res.en_alfombra_al_final} en la alfombra.")
with fila2[0]:
    tarjeta("Limpiezas realizadas", f"{m.limpiezas}",
            f"Una cada {num(p.periodo_limpieza, 0)} min; duran {num(p.duracion_limpieza, 0)} min desde que "
            "nadie está bajando.")
with fila2[1]:
    tarjeta("Cortes de 45 min", f"{m.cortes_45}",
            f"{m.cortes_45_activos} encontraron a alguien bajando; {m.cortes_45_que_bloquearon} demoraron a alguien "
            "(con un solo carril igual había que esperar a que termine).")
with fila2[2]:
    tarjeta("Tiempo de deslizamiento", f"{num(res.tiempo_deslizamiento)} min",
            f"Euler {num(t_eu)} · RK4 {num(t_rk)} · {txt_exacto} (h = {num(p.paso_h)}). "
            f"La simulación usa {'Euler' if p.metodo_integracion == 'euler' else 'Runge-Kutta 4'}.")

# ---------------------------------------------------------------------------- pestañas
tab_vec, tab_graf, tab_int, tab_rep = st.tabs(
    ["Vector de estado", "Gráficos", "Deslizamiento (Euler / RK4)", "Réplicas"])

# ------------------------------------------------------------------ vector de estado
with tab_vec:
    df = st.session_state["vector_df"]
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
    st.dataframe(estilo_vector(tramo), hide_index=True, width="stretch", height=560)
    st.caption("Colores por columna dentro de la página visible: verde = menor valor, rojo = mayor. "
               "Evento y estados tienen un color por categoría.")

    st.subheader("Objetos temporales en una fila")
    fila_sel = st.number_input("Fila del vector de estado", min_value=0, max_value=len(res.vector_estado) - 1,
                               value=min(170, len(res.vector_estado) - 1), step=1, key="fila_sel")
    fv = res.vector_estado[int(fila_sel)]
    st.markdown(f"**{fv.evento}** · reloj {num(fv.reloj)} min · alfombra: {fv.estado_alfombra.lower()} — {fv.detalle}")
    if fv.personas_en_sistema:
        st.dataframe(pd.DataFrame(fv.personas_en_sistema).style.format(
            {"Hora de llegada (min)": "{:.4f}", "Tiempo en el sistema (min)": "{:.4f}",
             "Espera acumulada (min)": "{:.4f}"}, decimal=","), hide_index=True, width="stretch")
    else:
        st.caption("No hay personas en el sistema en este instante.")

# ------------------------------------------------------------------ gráficos
with tab_graf:
    mostrar(graficos.fig_cola(res.traza_cola, res.intervalos_limpieza, p.tiempo_fin))
    if limpieza_pico:
        mostrar(graficos.fig_cola(res.traza_cola, [limpieza_pico], p.tiempo_fin,
                                  ventana=(limpieza_pico[0] - 8, limpieza_pico[1] + 8),
                                  titulo=f"Detalle: limpieza de {num(limpieza_pico[0], 2)} a "
                                         f"{num(limpieza_pico[1], 2)} min, donde se alcanzó la cola máxima"))
    atendidas = [x for x in res.personas if x.inicio is not None]
    if atendidas:
        mostrar(graficos.fig_espera([x.id for x in atendidas], [x.espera for x in atendidas],
                                    m.persona_espera_maxima))

# ------------------------------------------------------------------ integración
with tab_int:
    st.markdown(f"Integración de **dX/dt = {num(p.coef_a)}·X² + ({num(p.coef_b)})·X + {num(p.coef_c)}** desde "
                f"X = 0 hasta X ≥ {num(p.largo_alfombra, 0)} m con h = {num(p.paso_h)}: "
                f"**Euler {num(t_eu)} min**, RK4 {num(t_rk)} min, {txt_exacto} min.")
    _, tabla_eu = euler(p.largo_alfombra, p.paso_h, p.coeficientes)
    st.subheader("Tabla de Euler: X(t + h) = X(t) + h · dX/dt")
    df_eu = integracion_dataframe(tabla_eu, p.largo_alfombra)
    st.dataframe(df_eu.style.format({"t": "{:.4f}", "t + h": "{:.4f}", "X (m)": "{:.4f}", "dX/dt (m/min)": "{:.4f}",
                                     "X(t + h) (m)": "{:.4f}"}, decimal=","),
                 hide_index=True, width="stretch", height=360)
    paso = max(1, len(tabla_eu) // 400)
    mostrar(graficos.fig_integracion([0.0] + [f.t_sig for f in tabla_eu[::paso]],
                                     [0.0] + [f.x_sig for f in tabla_eu[::paso]], p.largo_alfombra,
                                     "Posición X(t) por Euler"))
    if p.metodo_integracion == "rk4":
        _, tabla_rk = rk4(p.largo_alfombra, p.paso_h, p.coeficientes)
        st.subheader("Tabla de Runge-Kutta 4")
        st.dataframe(pd.DataFrame([{"t": f.t, "X (m)": f.x, "k1": f.dxdt, "k2": f.k2, "k3": f.k3, "k4": f.k4,
                                    "X(t + h) (m)": f.x_sig} for f in tabla_rk]).style.format("{:.4f}", decimal=","),
                     hide_index=True, width="stretch", height=360)

# ------------------------------------------------------------------ réplicas
with tab_rep:
    st.markdown(f"Corre **{int(n_replicas)} simulaciones independientes** con los parámetros de la última corrida "
                f"y semillas {res.semilla}, {res.semilla + 1}, … para ver cuánto varían la cola máxima y la "
                "espera máxima.")
    if st.button("Ejecutar réplicas", key="btn_replicas"):
        barra = st.progress(0.0, text="Réplicas…")
        rep = replicar(p, int(n_replicas), semilla_base=res.semilla,
                       progreso=lambda i, n: barra.progress(i / n, text=f"Réplica {i} de {n}") if i % 25 == 0 or i == n else None)
        barra.empty()
        st.session_state["replicas"] = rep
    rep = st.session_state.get("replicas")
    if rep is not None:
        t = rep.tabla()
        mostrar(graficos.fig_replicas(rep.colas_maximas, rep.esperas_maximas))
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

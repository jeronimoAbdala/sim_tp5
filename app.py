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
from alfombra_magica.excel import planilla_bytes  # noqa: E402
from alfombra_magica.planilla import comparar, comparar_resultados, ejemplo_persona, leer_planilla  # noqa: E402
from alfombra_magica.tablas import (  # noqa: E402
    COLUMNAS_ENTERAS, COLUMNAS_TEXTO, csv_libreoffice, integracion_dataframe, vector_dataframe,
)

PLANILLA_REF = RAIZ / "excel" / "alfombra_magica.xlsx"
SEMILLA_REF = 2026

FILAS_POR_PAGINA = 300
METODOS = {"Euler": "euler", "Runge-Kutta 4": "rk4"}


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


def columnas_numericas(df: pd.DataFrame, decimales: int = 4) -> dict:
    """Formato de las columnas numéricas para la tabla estándar de Streamlit (sin colores)."""
    cfg = {}
    for c in df.columns:
        if c in COLUMNAS_TEXTO or not pd.api.types.is_numeric_dtype(df[c]):
            continue
        entera = c in COLUMNAS_ENTERAS or pd.api.types.is_integer_dtype(df[c]) or c == "Nº"
        fmt = "%d" if entera else f"%.{decimales}f"
        cfg[c] = st.column_config.NumberColumn(c, format=fmt)
    return cfg


@st.cache_data(show_spinner=False)
def datos_planilla(ruta: str, modificada: float):
    """Lee la planilla de referencia (se vuelve a leer sólo si el archivo cambió)."""
    return leer_planilla(ruta)


@st.cache_data(show_spinner=False)
def corrida_referencia():
    return simular(Parametros(), semilla=SEMILLA_REF)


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
tab_vec, tab_graf, tab_int, tab_rep, tab_xls = st.tabs(
    ["Vector de estado", "Gráficos", "Deslizamiento (Euler / RK4)", "Réplicas", "Planilla (Excel)"])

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
    st.dataframe(tramo, hide_index=True, width="stretch", height=560, column_config=columnas_numericas(tramo))

    st.subheader("Objetos temporales en una fila")
    fila_sel = st.number_input("Fila del vector de estado", min_value=0, max_value=len(res.vector_estado) - 1,
                               value=min(170, len(res.vector_estado) - 1), step=1, key="fila_sel")
    fv = res.vector_estado[int(fila_sel)]
    st.markdown(f"**{fv.evento}** · reloj {num(fv.reloj)} min · alfombra: {fv.estado_alfombra.lower()} — {fv.detalle}")
    if fv.personas_en_sistema:
        temp = pd.DataFrame(fv.personas_en_sistema)
        st.dataframe(temp, hide_index=True, width="stretch", column_config=columnas_numericas(temp))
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
    st.dataframe(df_eu, hide_index=True, width="stretch", height=360, column_config=columnas_numericas(df_eu))
    paso = max(1, len(tabla_eu) // 400)
    mostrar(graficos.fig_integracion([0.0] + [f.t_sig for f in tabla_eu[::paso]],
                                     [0.0] + [f.x_sig for f in tabla_eu[::paso]], p.largo_alfombra,
                                     "Posición X(t) por Euler"))
    if p.metodo_integracion == "rk4":
        _, tabla_rk = rk4(p.largo_alfombra, p.paso_h, p.coeficientes)
        st.subheader("Tabla de Runge-Kutta 4")
        df_rk = pd.DataFrame([{"t": f.t, "X (m)": f.x, "k1": f.dxdt, "k2": f.k2, "k3": f.k3, "k4": f.k4,
                               "X(t + h) (m)": f.x_sig} for f in tabla_rk])
        st.dataframe(df_rk, hide_index=True, width="stretch", height=360, column_config=columnas_numericas(df_rk))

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

# ------------------------------------------------------------------ planilla Excel / LibreOffice
with tab_xls:
    st.markdown("La planilla resuelve el mismo problema **sólo con fórmulas**, una fila por persona "
                "(hoja *Simulacion*). Usa los mismos RND que la simulación, así que tiene que dar exactamente "
                "lo mismo. Se abre en Excel, LibreOffice Calc o Google Sheets.")
    d1, d2 = st.columns(2)
    with d1:
        if PLANILLA_REF.exists():
            st.download_button("Descargar Excel de referencia", data=PLANILLA_REF.read_bytes(),
                               file_name="alfombra_magica.xlsx", width="stretch",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                               help="Parámetros del enunciado, semilla 2026. Es la que se compara abajo.")
    with d2:
        if st.button("Preparar Excel de esta corrida", width="stretch", key="btn_excel_corrida",
                     help="Arma la planilla con los parámetros y la semilla de la última simulación."):
            with st.spinner("Armando la planilla…"):
                rep = st.session_state.get("replicas")
                mc = None
                if rep is not None:
                    mc = [(res.semilla + i, c, e) for i, (c, e) in enumerate(zip(rep.colas_maximas, rep.esperas_maximas))]
                st.session_state["excel_corrida"] = (planilla_bytes(p, res.semilla, mc), res.semilla)
        if "excel_corrida" in st.session_state:
            datos_x, sem_x = st.session_state["excel_corrida"]
            st.download_button(f"Descargar Excel de esta corrida (semilla {sem_x})", data=datos_x,
                               file_name=f"alfombra_magica_semilla_{sem_x}.xlsx", width="stretch",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                               key="dl_excel_corrida")
            st.caption("Las fórmulas se calculan al abrirla en Excel o LibreOffice. "
                       + ("La planilla integra por Euler: con RK4 el tiempo de deslizamiento puede diferir."
                          if p.metodo_integracion != "euler" else ""))

    if not PLANILLA_REF.exists():
        st.warning("No se encontró excel/alfombra_magica.xlsx. Generala con `python generar_excel.py`.")
    else:
        datos = datos_planilla(str(PLANILLA_REF), PLANILLA_REF.stat().st_mtime)
        if not datos.con_valores:
            st.warning("La planilla de referencia no tiene valores calculados. Abrila con Excel o LibreOffice, "
                       "guardala y volvé a esta pestaña.")
        else:
            ref = corrida_referencia()
            st.subheader("1 · Resultados: planilla contra simulación")
            st.caption("Planilla de referencia (parámetros del enunciado, semilla 2026) contra la simulación por "
                       "eventos con los mismos parámetros y la misma semilla.")
            df_res = comparar_resultados(datos, ref)
            for c in ("Planilla", "Simulación"):   # enteros sin decimales, el resto con 4
                df_res[c] = [f"{v:.0f}" if float(v).is_integer() else f"{v:.4f}" for v in df_res[c]]
            st.dataframe(df_res, hide_index=True, width="stretch")

            st.subheader("2 · Fila por fila (hoja Simulacion)")
            df_cmp, resumen = comparar(datos, ref)
            ok = resumen["coinciden"] == resumen["filas"] == resumen["personas_simulacion"]
            (st.success if ok else st.error)(
                f"{resumen['coinciden']} de {resumen['filas']} personas coinciden en llegada, inicio del "
                f"deslizamiento, espera y cola al llegar (la simulación tiene {resumen['personas_simulacion']}). "
                f"Diferencia máxima en el inicio: {resumen['diferencia_maxima_min']:.1e} min.")
            solo = st.toggle("Mostrar sólo las personas que esperaron", value=True, key="solo_esperaron")
            vista_cmp = df_cmp[df_cmp["Espera · planilla"] > 1e-6] if solo else df_cmp
            st.dataframe(vista_cmp, hide_index=True, width="stretch", height=380,
                         column_config=columnas_numericas(vista_cmp))

            st.subheader("3 · Las fórmulas de una fila, con la cuenta")
            ids = df_cmp["Nº"].tolist()
            defecto = ref.persona_espera_maxima if ref.persona_espera_maxima in ids else ids[0]
            persona = st.selectbox("Persona", ids, index=ids.index(defecto), key="persona_formulas",
                                   format_func=lambda n: f"P{n}" + (" (espera máxima)" if n == ref.persona_espera_maxima else ""))
            st.dataframe(ejemplo_persona(datos, int(persona)), hide_index=True, width="stretch",
                         column_config={"Celda": st.column_config.TextColumn(width="small"),
                                        "Valor en la planilla": st.column_config.NumberColumn(format="%.4f", width="small"),
                                        "Fórmula": st.column_config.TextColumn(width="medium"),
                                        "Cuenta": st.column_config.TextColumn(width="large")})
            st.caption("LMIN, LMAX, T45, TL, DL y TDESL son nombres definidos en la hoja Parametros "
                       "(TDESL sale de la hoja Euler).")

            with st.expander("Hoja Euler: primeras filas y la fila donde se llega a los 120 m"):
                st.dataframe(pd.DataFrame(datos.euler), hide_index=True, width="stretch",
                             column_config={"Valor": st.column_config.NumberColumn(format="%.4f")})
            with st.expander("Hoja Parametros"):
                st.dataframe(pd.DataFrame(datos.parametros_tabla).astype({"Fórmula o dato": str, "Valor": str}),
                             hide_index=True, width="stretch")

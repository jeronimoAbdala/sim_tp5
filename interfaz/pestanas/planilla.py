"""Pestaña Planilla (Excel): descargas y comparación de la planilla con la simulación."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from alfombra_magica import Parametros, Resultado, simular
from alfombra_magica.planilla.comparar import comparar, comparar_resultados, ejemplo_persona, leer_planilla
from alfombra_magica.planilla.generar import planilla_bytes

from ..formato import columnas_numericas

PLANILLA_REF = Path(__file__).resolve().parents[2] / "excel" / "alfombra_magica.xlsx"
SEMILLA_REF = 2026
TIPO_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@st.cache_data(show_spinner=False)
def datos_planilla(ruta: str, modificada: float):
    """Se vuelve a leer sólo si el archivo cambió."""
    return leer_planilla(ruta)


@st.cache_data(show_spinner=False)
def corrida_referencia():
    return simular(Parametros(), semilla=SEMILLA_REF)


def _descargas(res: Resultado) -> None:
    d1, d2 = st.columns(2)
    with d1:
        if PLANILLA_REF.exists():
            st.download_button("Descargar Excel de referencia", data=PLANILLA_REF.read_bytes(),
                               file_name="alfombra_magica.xlsx", width="stretch", mime=TIPO_XLSX,
                               help="Parámetros del enunciado, semilla 2026. Es la que se compara abajo.")
    with d2:
        if st.button("Preparar Excel de esta corrida", width="stretch", key="btn_excel_corrida",
                     help="Arma la planilla con los parámetros y la semilla de la última simulación."):
            with st.spinner("Armando la planilla…"):
                rep = st.session_state.get("replicas")
                mc = None
                if rep is not None:
                    mc = [(res.semilla + i, c, e)
                          for i, (c, e) in enumerate(zip(rep.colas_maximas, rep.esperas_maximas))]
                st.session_state["excel_corrida"] = (planilla_bytes(res.parametros, res.semilla, mc), res.semilla)
        if "excel_corrida" in st.session_state:
            datos, semilla = st.session_state["excel_corrida"]
            st.download_button(f"Descargar Excel de esta corrida (semilla {semilla})", data=datos,
                               file_name=f"alfombra_magica_semilla_{semilla}.xlsx", width="stretch",
                               mime=TIPO_XLSX, key="dl_excel_corrida")
            st.caption("Las fórmulas se calculan al abrirla en Excel o LibreOffice. "
                       + ("La planilla integra por Euler: con RK4 el tiempo de deslizamiento puede diferir."
                          if res.parametros.metodo_integracion != "euler" else ""))


def mostrar(res: Resultado) -> None:
    st.markdown("La planilla resuelve el mismo problema **sólo con fórmulas**, una fila por persona "
                "(hoja *Simulacion*). Usa los mismos RND que la simulación, así que tiene que dar exactamente "
                "lo mismo. Se abre en Excel, LibreOffice Calc o Google Sheets.")
    _descargas(res)

    if not PLANILLA_REF.exists():
        st.warning("No se encontró excel/alfombra_magica.xlsx. Generala con `python generar_excel.py`.")
        return
    datos = datos_planilla(str(PLANILLA_REF), PLANILLA_REF.stat().st_mtime)
    if not datos.con_valores:
        st.warning("La planilla de referencia no tiene valores calculados. Abrila con Excel o LibreOffice, "
                   "guardala y volvé a esta pestaña.")
        return
    ref = corrida_referencia()

    st.subheader("1 · Resultados: planilla contra simulación")
    st.caption("Planilla de referencia (parámetros del enunciado, semilla 2026) contra la simulación por "
               "eventos con los mismos parámetros y la misma semilla.")
    df_res = comparar_resultados(datos, ref)
    for c in ("Planilla", "Simulación"):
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
    vista = df_cmp[df_cmp["Espera · planilla"] > 1e-6] if solo else df_cmp
    st.dataframe(vista, hide_index=True, width="stretch", height=380, column_config=columnas_numericas(vista))

    st.subheader("3 · Las fórmulas de una fila, con la cuenta")
    ids = df_cmp["Nº"].tolist()
    maxima = ref.persona_espera_maxima
    persona = st.selectbox("Persona", ids, index=ids.index(maxima if maxima in ids else ids[0]),
                           key="persona_formulas",
                           format_func=lambda n: f"P{n}" + (" (espera máxima)" if n == maxima else ""))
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

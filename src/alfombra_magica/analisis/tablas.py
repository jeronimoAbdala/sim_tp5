"""Conversión de resultados a tablas (pandas) y CSV para LibreOffice Calc."""

from __future__ import annotations

import pandas as pd

from ..aleatorios.congruencial import PYTHON
from ..deslizamiento.integracion import FilaIntegracion
from ..modelo.eventos import INICIO, LLEGADA
from ..motor import Resultado

# (atributo de FilaVector, encabezado legible). El orden es el de la tabla.
COLUMNAS_VECTOR: list[tuple[str, str]] = [
    ("fila", "Fila"),
    ("evento", "Evento"),
    ("reloj", "Reloj (min)"),
    ("rnd_llegada", "Llegada · RND"),
    ("tel", "Llegada · Tiempo entre llegadas (min)"),
    ("proxima_llegada", "Llegada · Próxima llegada (min)"),
    ("tiempo_deslizamiento", "Deslizamiento · Tiempo (min)"),
    ("fin_deslizamiento", "Deslizamiento · Fin deslizamiento (min)"),
    ("proximo_corte", "Próximo corte 45' (min)"),
    ("proxima_limpieza", "Próxima limpieza (min)"),
    ("fin_limpieza", "Fin limpieza (min)"),
    ("estado_alfombra", "Alfombra · Estado"),
    ("cola", "Alfombra · Cola (personas)"),
    ("atendidas", "Acum. · Personas atendidas"),
    ("espera_acumulada", "Acum. · Espera acumulada (min)"),
    ("cola_maxima", "Acum. · Cola máxima (personas)"),
    ("espera_maxima", "Acum. · Espera máxima (min)"),
    ("tiempo_ocupada", "Acum. · Tiempo alfombra ocupada (min)"),
    ("persona_n", "Persona · Nº"),
    ("persona_estado", "Persona · Estado"),
    ("persona_llegada", "Persona · Hora de llegada (min)"),
    ("persona_tiempo_sistema", "Persona · Tiempo en el sistema (min)"),
    ("persona_espera", "Persona · Espera acumulada (min)"),
    ("detalle", "Detalle"),
]

# Grupos del vector de estado con los términos de la teoría: (título, tipo, columnas, explicación).
# tipo: "permanente" (servidor), "temporal" (cliente) o None.
GRUPOS_VECTOR: list[tuple[str, str | None, list[str], str]] = [
    ("Evento y reloj", None, ["Fila", "Evento", "Reloj (min)"],
     "Evento: lo que cambia el estado del sistema. Reloj: el instante en que ocurre (el menor de la agenda)."),
    ("Evento Llegada persona · RND → TEL = a + RND·(b − a) → próxima = reloj + TEL", None,
     ["Llegada · RND", "Llegada · Tiempo entre llegadas (min)", "Llegada · Próxima llegada (min)"],
     "Variable aleatoria: se tira un RND, la transformada inversa de la uniforme da el TEL y se suma al reloj."),
    ("Evento Fin deslizamiento · tiempo por Euler (EDO)", None,
     ["Deslizamiento · Tiempo (min)", "Deslizamiento · Fin deslizamiento (min)"],
     "Tiempo de atención del servidor: sale de integrar dX/dt por Euler. Fin = reloj + tiempo."),
    ("Eventos temporizados (agenda)", None,
     ["Próximo corte 45' (min)", "Próxima limpieza (min)", "Fin limpieza (min)"],
     "Eventos que no dependen de un RND: ocurren en marcas fijas del reloj."),
    ("Objeto permanente · Alfombra (servidor) y su cola", "permanente",
     ["Alfombra · Estado", "Alfombra · Cola (personas)"],
     "Objeto permanente: existe toda la simulación. Estado del servidor y cola FIFO de clientes esperando."),
    ("Acumuladores y contadores (estadísticas)", None,
     ["Acum. · Personas atendidas", "Acum. · Espera acumulada (min)", "Acum. · Cola máxima (personas)",
      "Acum. · Espera máxima (min)", "Acum. · Tiempo alfombra ocupada (min)"],
     "Acumuladores: suman o guardan máximos a lo largo de la corrida; de acá salen las respuestas."),
    ("Objeto temporal · Persona (cliente) del evento", "temporal",
     ["Persona · Nº", "Persona · Estado", "Persona · Hora de llegada (min)",
      "Persona · Tiempo en el sistema (min)", "Persona · Espera acumulada (min)"],
     "Objeto temporal: entra al sistema al llegar y sale al terminar de bajar."),
    ("Detalle", None, ["Detalle"], "Qué pasó en el evento, con las cuentas."),
]

COLUMNAS_TEXTO = ["Evento", "Alfombra · Estado", "Persona · Estado", "Detalle"]
COLUMNAS_ENTERAS = ["Fila", "Alfombra · Cola (personas)", "Acum. · Personas atendidas",
                    "Acum. · Cola máxima (personas)", "Persona · Nº"]


def vector_a_registros(res: Resultado) -> list[dict]:
    return [{titulo: getattr(f, attr) for attr, titulo in COLUMNAS_VECTOR} for f in res.vector_estado]


def vector_dataframe(res: Resultado) -> pd.DataFrame:
    df = pd.DataFrame(vector_a_registros(res), columns=[t for _, t in COLUMNAS_VECTOR])
    for c in COLUMNAS_ENTERAS:
        df[c] = df[c].astype("Int64")
    return df


def personas_dataframe(res: Resultado) -> pd.DataFrame:
    filas = []
    for x in res.personas:
        filas.append({
            "Nº": x.id,
            "Hora de llegada (min)": x.llegada,
            "Inicio deslizamiento (min)": x.inicio,
            "Fin deslizamiento (min)": x.fin,
            "Espera en cola (min)": x.espera,
            "Tiempo en el sistema (min)": None if x.fin is None else x.fin - x.llegada,
        })
    return pd.DataFrame(filas)


def integracion_dataframe(tabla: list[FilaIntegracion], largo: float) -> pd.DataFrame:
    df = pd.DataFrame([{
        "i": f.i, "t": f.t, "X (m)": f.x, "dX/dt (m/min)": f.dxdt,
        "t + h": f.t_sig, "X(t + h) (m)": f.x_sig,
    } for f in tabla])
    df["¿Llega a los %g m?" % largo] = (df["X(t + h) (m)"] >= largo).map({True: "Sí", False: ""})
    return df


def csv_libreoffice(df: pd.DataFrame) -> bytes:
    """CSV para LibreOffice Calc / Excel en español: separador ';', decimal ',', BOM UTF-8."""
    texto = df.to_csv(sep=";", decimal=",", index=False, lineterminator="\r\n")
    return ("﻿" + texto).encode("utf-8")


def rnd_dataframe(res: Resultado) -> pd.DataFrame:
    """Cada RND de la corrida: cómo se generó y en qué fila del vector de estado se usó."""
    usos = [f for f in res.vector_estado if f.evento in (INICIO, LLEGADA)]
    llegadas = {x.id: x.llegada for x in res.personas}
    p = res.parametros
    filas = []
    for k, rnd in enumerate(res.rnds, start=1):
        fila = {"Nº RND": k}
        if p.generador != PYTHON and k <= len(res.pasos_rnd):
            paso = res.pasos_rnd[k - 1]
            fila.update({"X(i)": paso.x, "a·X(i) + c": paso.ax_mas_c, "X(i+1) = (a·X(i) + c) mod m": paso.x_sig})
        fila["RND"] = rnd
        uso = usos[k - 1] if k <= len(usos) else None
        if uso is not None:
            quien = f"P{k}" if k in llegadas else f"P{k} (cae después del fin)"
            fila.update({"Fila del vector": uso.fila, "Evento": uso.evento, "Reloj (min)": uso.reloj,
                         "Para qué": f"TEL hasta la llegada de {quien}",
                         "TEL (min)": uso.tel, "Próxima llegada (min)": uso.proxima_llegada})
        filas.append(fila)
    return pd.DataFrame(filas)

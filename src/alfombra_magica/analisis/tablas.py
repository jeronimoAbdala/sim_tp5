"""Conversión de resultados a tablas (pandas) y CSV para LibreOffice Calc."""

from __future__ import annotations

import pandas as pd

from ..deslizamiento.integracion import FilaIntegracion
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
    ("persona_n", "Persona · Nº"),
    ("persona_estado", "Persona · Estado"),
    ("persona_llegada", "Persona · Hora de llegada (min)"),
    ("persona_tiempo_sistema", "Persona · Tiempo en el sistema (min)"),
    ("persona_espera", "Persona · Espera acumulada (min)"),
    ("detalle", "Detalle"),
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

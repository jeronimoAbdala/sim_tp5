"""Lectura de la planilla Excel / LibreOffice y comparación con la simulación.

La planilla guarda, para cada celda con fórmula, la fórmula y el último valor calculado por Excel o
LibreOffice. Se leen las dos cosas (dos pasadas de openpyxl) para:

  * comparar fila por fila la hoja Simulacion con la simulación por eventos;
  * mostrar las fórmulas de una fila con sus valores y la cuenta hecha a mano.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from ..modelo.eventos import LLEGADA
from ..motor import Resultado
from .generar import COLS_SIM, PRIMERA_FILA_SIM

LETRAS = [letra for letra, _, _ in COLS_SIM]
CONCEPTO = {letra: titulo.replace("\n", " ") for letra, titulo, _ in COLS_SIM}


@dataclass
class DatosPlanilla:
    con_valores: bool                                   # False si nunca se abrió/guardó en Excel o LibreOffice
    parametros: dict[str, object] = field(default_factory=dict)        # nombre definido -> valor
    parametros_tabla: list[dict] = field(default_factory=list)
    simulacion: pd.DataFrame = field(default_factory=pd.DataFrame)     # valores, columnas A..T + "Fila"
    formulas: dict[int, dict[str, object]] = field(default_factory=dict)  # fila -> letra -> fórmula o dato
    resultados: list[dict] = field(default_factory=list)
    euler: list[dict] = field(default_factory=list)
    tiempo_euler: float | None = None


def leer_planilla(ruta: str | Path) -> DatosPlanilla:
    wb_f = load_workbook(ruta)                    # fórmulas
    wb_v = load_workbook(ruta, data_only=True)    # últimos valores calculados

    # --- parámetros (nombres definidos que apuntan a Parametros!$B$n)
    fila_a_nombre = {}
    for nombre, dn in wb_f.defined_names.items():
        ref = dn.attr_text
        if ref.startswith("Parametros!$B$"):
            fila_a_nombre[int(ref.rsplit("$", 1)[1])] = nombre
    pf, pv = wb_f["Parametros"], wb_v["Parametros"]
    parametros, tabla_p = {}, []
    for r in range(4, pf.max_row + 1):
        texto = pf.cell(r, 1).value
        if not texto or r not in fila_a_nombre:
            continue
        nom = fila_a_nombre[r]
        parametros[nom] = pv.cell(r, 2).value
        tabla_p.append({"Celda": f"B{r}", "Nombre": nom, "Parámetro": texto,
                        "Fórmula o dato": pf.cell(r, 2).value, "Valor": pv.cell(r, 2).value})

    # --- hoja Simulacion
    sf, sv = wb_f["Simulacion"], wb_v["Simulacion"]
    filas, formulas = [], {}
    for r in range(PRIMERA_FILA_SIM - 1, sf.max_row + 1):
        if sf.cell(r, 1).value is None:
            break
        formulas[r] = {letra: sf.cell(r, j).value for j, letra in enumerate(LETRAS, start=1)}
        fila = {"Fila": r}
        fila.update({letra: sv.cell(r, j).value for j, letra in enumerate(LETRAS, start=1)})
        filas.append(fila)
    df = pd.DataFrame(filas)
    con_valores = bool(len(df) > 1 and df.loc[1, "E"] is not None)

    # --- hoja Resultados (indicadores principales)
    rf, rv = wb_f["Resultados"], wb_v["Resultados"]
    resultados = []
    for r in range(4, 16):
        if rf.cell(r, 1).value:
            resultados.append({"Celda": f"B{r}", "Indicador": rf.cell(r, 1).value,
                               "Fórmula": rf.cell(r, 2).value, "Valor": rv.cell(r, 2).value})

    # --- hoja Euler: primeras filas y la fila donde se llega al largo
    ef, ev = wb_f["Euler"], wb_v["Euler"]
    filas_e = [5, 6, 7]
    for r in range(5, ef.max_row + 1):
        g = ev.cell(r, 7).value
        if g not in (None, ""):
            filas_e.append(r)
            break
    euler_tabla = []
    for r in filas_e:
        for j, nombre in zip(range(2, 8), ["t", "X(t)", "dX/dt", "t + h", "X(t+h)", "¿Llega al largo?"]):
            valor = ev.cell(r, j).value
            euler_tabla.append({"Celda": f"{'ABCDEFG'[j - 1]}{r}", "Concepto": f"{nombre} (i = {ef.cell(r, 1).value})",
                                "Fórmula o dato": str(ef.cell(r, j).value),
                                "Valor": valor if isinstance(valor, (int, float)) else None})
    return DatosPlanilla(con_valores, parametros, tabla_p, df, formulas, resultados, euler_tabla,
                         ev["J4"].value)


# ============================================================================ comparación
def comparar(datos: DatosPlanilla, res: Resultado, tol: float = 1e-6) -> tuple[pd.DataFrame, dict]:
    """Compara la hoja Simulacion (valores calculados) con la simulación por eventos, persona por persona."""
    if not datos.con_valores:
        raise ValueError("La planilla no tiene valores calculados: abrila y guardala con Excel o LibreOffice.")
    cola_sim = {f.persona_n: f.cola for f in res.vector_estado if f.evento == LLEGADA}
    personas = {x.id: x for x in res.personas}
    tfin = res.parametros.tiempo_fin
    filas = []
    for _, fila in datos.simulacion.iloc[1:].iterrows():
        n = int(fila["A"])
        if fila["R"] != 1:            # llega después del horizonte
            continue
        x = personas.get(n)
        llegada_ok = x is not None and abs(fila["E"] - x.llegada) < tol
        if x is not None and x.inicio is not None:
            inicio_sim, espera_sim = x.inicio, x.espera
            inicio_ok = abs(fila["M"] - x.inicio) < tol and abs(fila["O"] - x.espera) < tol
        else:                         # no llegó a subir dentro del horizonte: la planilla lo tiene después
            inicio_sim = espera_sim = None
            inicio_ok = fila["M"] > tfin
        cola_ok = cola_sim.get(n) == fila["Q"]
        filas.append({
            "Nº": n,
            "Llegada · planilla": fila["E"], "Llegada · simulación": None if x is None else x.llegada,
            "Inicio · planilla": fila["M"], "Inicio · simulación": inicio_sim,
            "Espera · planilla": fila["O"], "Espera · simulación": espera_sim,
            "Cola · planilla": int(fila["Q"]), "Cola · simulación": cola_sim.get(n),
            "¿Coincide?": "Sí" if (llegada_ok and inicio_ok and cola_ok) else "NO",
        })
    df = pd.DataFrame(filas)
    difs = [abs(a - b) for a, b in zip(df["Inicio · planilla"], df["Inicio · simulación"]) if b is not None]
    resumen = {
        "filas": len(df),
        "coinciden": int((df["¿Coincide?"] == "Sí").sum()),
        "personas_simulacion": res.personas_llegadas,
        "diferencia_maxima_min": max(difs) if difs else 0.0,
    }
    return df, resumen


def comparar_resultados(datos: DatosPlanilla, res: Resultado) -> pd.DataFrame:
    """Indicadores de la hoja Resultados contra la simulación."""
    m = res.contadores
    sim = {
        "B4": m.cola_maxima, "B5": m.reloj_cola_maxima, "B6": m.espera_maxima, "B8": m.persona_espera_maxima,
        "B9": m.llegadas, "B11": m.espera_promedio, "B12": res.tiempo_deslizamiento,
        "B13": res.ocupacion, "B14": m.porcentaje_esperaron, "B15": m.tiempo_promedio_en_sistema,
    }
    filas = []
    for r in datos.resultados:
        if r["Celda"] not in sim:
            continue
        v, s = r["Valor"], sim[r["Celda"]]
        ok = isinstance(v, (int, float)) and abs(v - s) < 1e-4
        filas.append({"Indicador": r["Indicador"], "Celda": f"Resultados!{r['Celda']}", "Fórmula": r["Fórmula"],
                      "Planilla": v, "Simulación": s, "¿Coincide?": "Sí" if ok else "NO"})
    return pd.DataFrame(filas)


# ============================================================================ fórmulas de una fila
def _n(v, dec: int = 4) -> str:
    if v is None or v == "":
        return "—"
    if isinstance(v, (int, float)):
        s = f"{v:,.{dec}f}" if not float(v).is_integer() or dec else f"{v:,.0f}"
        return s.replace(",", "§").replace(".", ",").replace("§", ".")
    return str(v)


def ejemplo_persona(datos: DatosPlanilla, n: int) -> pd.DataFrame:
    """Fórmulas de la fila de la persona n, con el valor que calculó la planilla y la cuenta a mano."""
    r = PRIMERA_FILA_SIM - 1 + n
    if r not in datos.formulas:
        raise ValueError(f"La planilla no tiene la persona {n}")
    v = datos.simulacion.set_index("Fila").loc[r].to_dict()
    a = datos.simulacion.set_index("Fila").loc[r - 1].to_dict()
    p = datos.parametros
    lmin, lmax, t45, tl, dl, tdesl = (p.get(k) for k in ("LMIN", "LMAX", "T45", "TL", "DL", "TDESL"))

    def igual(x, y):
        return isinstance(x, (int, float)) and isinstance(y, (int, float)) and abs(x - y) < 1e-9

    if v["J"] in (0, None):
        cuenta_k = "todavía no hubo ninguna marca de limpieza"
    elif igual(a["J"], v["J"]):
        cuenta_k = f"misma limpieza que la fila anterior → {_n(v['K'])}"
    elif igual(v["K"], a["N"]) and not igual(v["K"], v["J"]):
        cuenta_k = f"el anterior bajaba en la marca {_n(v['J'], 0)} → empieza cuando termina: {_n(v['K'])}"
    else:
        cuenta_k = f"nadie bajaba en la marca → empieza en {_n(v['J'], 0)}"
    en_limpieza = v["J"] not in (0, None) and igual(v["M"], v["L"]) and not igual(v["M"], v["I"])
    cuentas = {
        "B": (f"viene de la hoja RND: {datos.formulas[r]['B'][1:]} (generador congruencial)"
              if str(datos.formulas[r]["B"]).startswith("=RND") else "RND generado por Python con la semilla de la simulación"),
        "C": f"FIJOS = 1 → se usa el RND fijo {_n(v['B'])}",
        "D": f"{_n(lmin)} + {_n(v['C'])} · ({_n(lmax)} − {_n(lmin)}) = {_n(v['D'])}",
        "E": f"{_n(a['E'])} + {_n(v['D'])} = {_n(v['E'])}",
        "F": f"máx({_n(v['E'])}; {_n(a['N'])}) = {_n(v['F'])}",
        "G": f"ENTERO({_n(v['F'])} / {_n(t45, 0)}) · {_n(t45, 0)} = {_n(v['G'], 0)}",
        "H": (f"el anterior no bajaba en la marca → {_n(v['H'])}" if igual(v["H"], v["G"])
              else f"el anterior bajaba en la marca → se libera en {_n(v['H'])}"),
        "I": f"máx({_n(v['F'])}; {_n(v['H'])}) = {_n(v['I'])}",
        "J": f"ENTERO({_n(v['I'])} / {_n(tl, 0)}) · {_n(tl, 0)} = {_n(v['J'], 0)}",
        "K": cuenta_k,
        "L": "—" if v["L"] in ("", None) else f"{_n(v['K'])} + {_n(dl, 0)} = {_n(v['L'])}",
        "M": (f"{_n(v['I'])} cae en [{_n(v['J'], 0)}; {_n(v['L'])}) → espera al fin de la limpieza: {_n(v['M'])}"
              if en_limpieza else f"{_n(v['I'])} no cae dentro de una limpieza → {_n(v['M'])}"),
        "N": f"{_n(v['M'])} + {_n(tdesl)} = {_n(v['N'])}",
        "O": f"{_n(v['M'])} − {_n(v['E'])} = {_n(v['O'])}",
        "P": f"personas anteriores que a las {_n(v['E'])} todavía no subieron: {_n(v['P'], 0)}",
        "Q": f"{_n(v['P'], 0)} + ({_n(v['M'])} > {_n(v['E'])} ? 1 : 0) = {_n(v['Q'], 0)}",
        "R": f"{_n(v['E'])} ≤ TFIN → {_n(v['R'], 0)}",
        "S": f"cola que cuenta para el máximo: {_n(v['S'], 0)}",
        "T": f"espera que cuenta para el máximo: {_n(v['T'])}",
        "U": (f"mín({_n(v['N'])}; TFIN) − {_n(v['M'])} = {_n(v['U'])}" if isinstance(v["U"], (int, float)) and v["U"]
              else "no baja dentro del horizonte → 0"),
        "V": (f"{_n(v['N'])} − {_n(v['E'])} = {_n(v['V'])}" if isinstance(v["V"], (int, float))
              else "no terminó dentro del horizonte"),
    }
    filas = []
    for letra in LETRAS[1:]:
        f = datos.formulas[r][letra]
        filas.append({"Celda": f"{letra}{r}", "Concepto": CONCEPTO[letra],
                      "Fórmula": f if isinstance(f, str) and f.startswith("=") else f"(dato) {f}",
                      "Valor en la planilla": v[letra] if isinstance(v[letra], (int, float)) else None,
                      "Cuenta": cuentas[letra]})
    return pd.DataFrame(filas)

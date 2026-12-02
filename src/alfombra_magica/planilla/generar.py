"""Construcción de la planilla Excel / LibreOffice con fórmulas vivas.

Hojas:
  Enunciado · Parametros · Resultados · Euler · Simulacion · Vector_estado · (Montecarlo)

`construir_planilla(p, semilla)` arma la planilla para cualquier juego de parámetros: la hoja
Simulacion usa los mismos RND que la simulación con esa semilla, así que al abrirla en Excel o
LibreOffice da exactamente los mismos resultados (la integración de la planilla es por Euler).
"""

from __future__ import annotations

import io
import math

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference, ScatterChart, Series
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName

from ..aleatorios.congruencial import MIXTO, PYTHON
from ..aleatorios.generador import crear_generador
from ..analisis.tablas import GRUPOS_VECTOR, vector_a_registros
from ..deslizamiento.integracion import analitico, euler, rk4
from ..motor import simular
from ..parametros import Parametros

FUENTE = "Arial"
F_NORMAL = Font(name=FUENTE, size=10)
F_BOLD = Font(name=FUENTE, size=10, bold=True)
F_TITULO = Font(name=FUENTE, size=14, bold=True)
F_SUB = Font(name=FUENTE, size=11, bold=True, color="1F3864")
F_INPUT = Font(name=FUENTE, size=10, color="0000FF")
F_LINK = Font(name=FUENTE, size=10, color="008000")
F_NOTA = Font(name=FUENTE, size=9, italic=True, color="666666")
F_HEADER = Font(name=FUENTE, size=10, bold=True, color="FFFFFF")
FILL_HEADER = PatternFill("solid", fgColor="1F3864")
FILL_INPUT = PatternFill("solid", fgColor="FFFF00")
FILL_RES = PatternFill("solid", fgColor="E2EFDA")
FILL_GRIS = PatternFill("solid", fgColor="F2F2F2")
FILL_ESPERA = PatternFill("solid", fgColor="FCE4D6")
FILL_LIMP = PatternFill("solid", fgColor="DDEBF7")
FILL_PERMANENTE = PatternFill("solid", fgColor="D6E4F5")
FILL_TEMPORAL = PatternFill("solid", fgColor="FBE3CF")
FILL_GRUPO = PatternFill("solid", fgColor="E7E9EE")
F_GRUPO = Font(name=FUENTE, size=9, bold=True, color="1F2937")
BORDE = Border(*(Side(style="thin", color="BFBFBF"),) * 4)
CENTRO = Alignment(horizontal="center", vertical="center", wrap_text=True)
WRAP = Alignment(wrap_text=True, vertical="top")

# Columnas de la hoja Simulacion (letra -> encabezado). La planilla y planilla.py las comparten.
COLS_SIM = [
    ("A", "N°", 6), ("B", "RND fijo", 10), ("C", "RND usado", 9), ("D", "Tiempo entre llegadas", 11),
    ("E", "Hora de llegada", 11), ("F", "Candidato\nmáx(llegada; fin anterior)", 13), ("G", "Marca corte 45'", 9),
    ("H", "Liberación corte 45'", 11), ("I", "Candidato tras corte 45'", 11), ("J", "Marca limpieza (4 hs)", 10),
    ("K", "Inicio limpieza", 11), ("L", "Fin limpieza", 11), ("M", "Inicio deslizamiento", 12),
    ("N", "Fin deslizamiento", 12), ("O", "Espera en cola", 10), ("P", "Cola delante al llegar", 10),
    ("Q", "Cola tras la llegada", 10), ("R", "Llega dentro del horizonte", 9), ("S", "Cola válida", 9),
    ("T", "Espera válida (inicia ≤ fin)", 11), ("U", "Tiempo bajando dentro del horizonte", 11),
    ("V", "Tiempo en el sistema (si terminó)", 11),
]
FILA_PRIMER_RND = 10          # hoja RND: primera fila de la tabla
FILA_ENCABEZADO_SIM = 4
PRIMERA_FILA_SIM = 6          # fila 5 = estado inicial


def _encabezado(ws, fila: int, titulos: list[str], anchos: list[float] | None = None):
    for j, t in enumerate(titulos, start=1):
        c = ws.cell(fila, j, t)
        c.font, c.fill, c.alignment, c.border = F_HEADER, FILL_HEADER, CENTRO, BORDE
        if anchos:
            ws.column_dimensions[get_column_letter(j)].width = anchos[j - 1]
    ws.row_dimensions[fila].height = 42


def _nombre(wb, n: str, ref: str):
    wb.defined_names[n] = DefinedName(n, attr_text=ref)


def _horas(p: Parametros) -> str:
    return f"{p.tiempo_fin / 60:g} hs".replace(".", ",")


def filas_personas(p: Parametros) -> int:
    """Filas necesarias para que la última llegada quede fuera del horizonte."""
    return math.ceil(p.tiempo_fin / p.llegada_min) + 3


# ============================================================================ hojas
def _hoja_enunciado(wb, p: Parametros, semilla: int):
    ws = wb.active
    ws.title = "Enunciado"
    ws.column_dimensions["A"].width = 3
    ws.column_dimensions["B"].width = 120
    lineas = [
        ("Simulación - Ejercicio 230: Alfombra mágica", F_TITULO),
        ("", None),
        ("Enunciado", F_SUB),
        ("Personas llegan para deslizarse por una alfombra mágica cada 3' ± 5\" (uniforme). Cada 45' se suspenden las "
         "tiradas hasta que no haya nadie bajando. Cada 4 horas se suspenden las tiradas para hacer una limpieza, durante "
         "15' a contar desde el instante que deja de haber personas bajando.", F_NORMAL),
        ("La velocidad con que se desplaza una persona que se está deslizando está dada por dX/dt = 0,6·X² − 0,15·X + 8. "
         "La alfombra mide 120 metros y las personas demoran un tiempo t en cubrir esa distancia.", F_NORMAL),
        ("Determinar la cola máxima al cabo de 40 hs y cuál es la espera máxima en cola (t = 1 ≡ 1 min).", F_NORMAL),
        ("", None),
        ("Esta planilla", F_SUB),
        (f"Parámetros: llegadas U({p.llegada_min:.4f}; {p.llegada_max:.4f}) min · alfombra {p.largo_alfombra:g} m · "
         f"dX/dt = {p.coef_a:g}·X² + ({p.coef_b:g})·X + {p.coef_c:g} · h = {p.paso_h:g} · corte cada {p.periodo_corte:g} min · "
         f"limpieza cada {p.periodo_limpieza:g} min durante {p.duracion_limpieza:g} min · horizonte {_horas(p)} · "
         f"semilla {semilla}.", F_NORMAL),
        ("", None),
        ("Supuestos de modelado", F_SUB),
        ("1. Unidad de tiempo: minutos. TEL = a + RND·(b − a). La primera persona llega en t = 0 + TEL.", F_NORMAL),
        ("2. Baja una persona por vez (la alfombra es un servidor único), cola FIFO.", F_NORMAL),
        ("3. El tiempo de deslizamiento se obtiene integrando la ecuación por Euler (hoja Euler) desde X = 0 hasta "
         "X ≥ largo. Es igual para todos (no depende de ninguna variable aleatoria).", F_NORMAL),
        ("4. Los cortes y las suspensiones de limpieza ocurren en marcas fijas de reloj. Si a una marca de limpieza hay "
         "alguien bajando, la limpieza empieza cuando termina de bajar.", F_NORMAL),
        ("5. Como baja una persona por vez, el corte nunca demora a nadie: igual había que esperar a que la alfombra se "
         "vaciara. La hoja Simulacion lo calcula de todas formas (columnas G-I).", F_NORMAL),
        ("6. Cola = personas esperando (sin contar a quien está bajando).", F_NORMAL),
        ("", None),
        ("Cómo usar esta planilla", F_SUB),
        ("• Celdas con texto azul y fondo amarillo (hoja Parametros) son datos editables; todo lo demás son fórmulas.", F_NORMAL),
        (f"• Con 'Usar RND fijos' = 1 se usan los mismos números aleatorios que la simulación (semilla {semilla}) y los "
         "resultados coinciden exactamente. Con 0 se usa ALEATORIO(): cada F9 es una corrida nueva.", F_NORMAL),
        ("• Si se cambia h en Parametros, la hoja Euler recalcula el tiempo de deslizamiento y la simulación lo usa.", F_NORMAL),
        ("• Resultados resume todo; Vector_estado muestra la simulación por eventos con los mismos RND.", F_NORMAL),
    ]
    for i, (txt, fuente) in enumerate(lineas, start=2):
        c = ws.cell(i, 2, txt)
        c.font = fuente or F_NORMAL
        c.alignment = WRAP
        if fuente is F_NORMAL and len(txt) > 120:
            ws.row_dimensions[i].height = 28


def _hoja_parametros(wb, p: Parametros, semilla: int):
    ws = wb.create_sheet("Parametros")
    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 12
    ws.column_dimensions["D"].width = 60
    ws["A1"] = "Parámetros del modelo"
    ws["A1"].font = F_TITULO
    _encabezado(ws, 3, ["Parámetro", "Valor", "Unidad", "Nota"])
    ws.row_dimensions[3].height = 20
    filas = [
        # (texto, valor/fórmula, unidad, nota, nombre, es_input, formato)
        ("Media entre llegadas", p.llegada_media, "min", "Dato: cada 3'", "MEDIA_LLEG", True, "0.0000"),
        ("Desvío (±)", p.llegada_desvio * 60, "seg", "Dato: ± 5\"", "DESV_SEG", True, "0.00"),
        ("Mínimo entre llegadas  a", "=MEDIA_LLEG-DESV_SEG/60", "min", "media − desvío", "LMIN", False, "0.0000"),
        ("Máximo entre llegadas  b", "=MEDIA_LLEG+DESV_SEG/60", "min", "media + desvío", "LMAX", False, "0.0000"),
        ("Período de corte de tiradas", p.periodo_corte, "min", "Dato: cada 45'", "T45", True, "0.00"),
        ("Período de limpieza", p.periodo_limpieza, "min", "Dato: cada 4 hs", "TL", True, "0.00"),
        ("Duración de la limpieza", p.duracion_limpieza, "min", "Dato: 15' desde que deja de haber personas bajando",
         "DL", True, "0.00"),
        ("Largo de la alfombra", p.largo_alfombra, "m", "Dato", "LARGO", True, "0.00"),
        ("Coeficiente de X²  (a)", p.coef_a, "", "dX/dt = a·X² + b·X + c", "COEF_A", True, "0.0000"),
        ("Coeficiente de X  (b)", p.coef_b, "", "", "COEF_B", True, "0.0000"),
        ("Término independiente  (c)", p.coef_c, "", "", "COEF_C", True, "0.0000"),
        ("Paso de integración  h", p.paso_h, "t (1 ≡ 1 min)", "Euler. Probar 0,1 / 0,01 / 0,001", "H", True, "0.0000"),
        ("Tiempo a simular", p.tiempo_fin, "min", f"{_horas(p)} × 60", "TFIN", True, "0.00"),
        ("Usar RND fijos (1 = sí, 0 = ALEATORIO())", 1, "",
         f"1 reproduce la simulación (semilla {semilla})", "FIJOS", True, "0"),
        ("Tiempo de deslizamiento (Euler)", "=Euler!$J$4", "min", "Viene de la hoja Euler", "TDESL", False, "0.0000"),
        ("Tiempo de deslizamiento (Euler)", "=TDESL*60", "seg", "", None, False, "0.00"),
        ("Tiempo de deslizamiento (solución exacta)",
         "=IFERROR(2/SQRT(4*COEF_A*COEF_C-COEF_B^2)*(ATAN((2*COEF_A*LARGO+COEF_B)/SQRT(4*COEF_A*COEF_C-COEF_B^2))"
         "-ATAN(COEF_B/SQRT(4*COEF_A*COEF_C-COEF_B^2))),\"no aplica\")", "min",
         "∫ dX/(aX²+bX+c) de 0 al largo (discriminante < 0)", "TEXACTO", False, "0.0000"),
    ]
    for i, (txt, val, uni, nota, nom, es_in, fmt) in enumerate(filas, start=4):
        ws.cell(i, 1, txt).font = F_NORMAL
        c = ws.cell(i, 2, val)
        c.number_format = fmt
        if es_in:
            c.font, c.fill = F_INPUT, FILL_INPUT
        else:
            c.font = F_LINK if str(val).startswith("=Euler") else F_NORMAL
        ws.cell(i, 3, uni).font = F_NORMAL
        ws.cell(i, 4, nota).font = F_NOTA
        for j in range(1, 5):
            ws.cell(i, j).border = BORDE
        if nom:
            _nombre(wb, nom, f"Parametros!$B${i}")
    ws["A23"] = "Texto azul sobre amarillo = dato editable. Negro = fórmula. Verde = vínculo a otra hoja."
    ws["A23"].font = F_NOTA
    if p.metodo_integracion != "euler":
        ws["A24"] = (f"Atención: la simulación de la app usó {p.metodo_integracion.upper()}; esta planilla integra "
                     "por Euler, así que el tiempo de deslizamiento puede diferir.")
        ws["A24"].font = Font(name=FUENTE, size=9, bold=True, color="C00000")


def _hoja_euler(wb, p: Parametros):
    t_eu, tabla = euler(p.largo_alfombra, p.paso_h, p.coeficientes)
    n = len(tabla) + 5
    ws = wb.create_sheet("Euler")
    ws["A1"] = (f"Integración por Euler:  dX/dt = {p.coef_a:g}·X² + ({p.coef_b:g})·X + {p.coef_c:g}   "
                "(X0 = 0, t = 1 ≡ 1 min)").replace(".", ",")
    ws["A1"].font = F_TITULO
    ws["A2"] = ("X(t+h) = X(t) + h·dX/dt. Al alcanzar el largo la fila se 'congela' (dX/dt = 0) para que la tabla "
                "no desborde. Fila resaltada = primer paso con X(t+h) ≥ largo.")
    ws["A2"].font = F_NOTA
    _encabezado(ws, 4, ["i", "t", "X(t)", "dX/dt", "t + h", "X(t+h)", "¿Llega al largo?"],
                [7, 10, 14, 14, 10, 14, 14])
    for k in range(n):
        r = 5 + k
        ws.cell(r, 1, k)
        if k == 0:
            ws.cell(r, 2, 0)
            ws.cell(r, 3, 0)
        else:
            ws.cell(r, 2, f"=E{r - 1}")
            ws.cell(r, 3, f"=F{r - 1}")
        ws.cell(r, 4, f"=IF(C{r}>=LARGO,0,COEF_A*C{r}^2+COEF_B*C{r}+COEF_C)")
        ws.cell(r, 5, f"=B{r}+H")
        ws.cell(r, 6, f"=C{r}+H*D{r}")
        ws.cell(r, 7, f'=IF(AND(C{r}<LARGO,F{r}>=LARGO),E{r},"")')
        for j, fmt in zip(range(1, 8), ["0", "0.0000", "0.0000", "0.0000", "0.0000", "0.0000", "0.0000"]):
            c = ws.cell(r, j)
            c.number_format, c.font = fmt, F_NORMAL
    ws.conditional_formatting.add(
        f"A5:G{4 + n}",
        FormulaRule(formula=['$G5<>""'], fill=PatternFill("solid", fgColor="C6EFCE"), font=Font(bold=True)))
    ws.freeze_panes = "A5"
    ws.column_dimensions["I"].width = 36
    ws.column_dimensions["J"].width = 14
    ws["I3"] = "Resultado"
    ws["I3"].font = F_SUB
    res = [
        ("Tiempo de deslizamiento Euler (min)", f"=MIN(G5:G{4 + n})", "0.0000"),
        ("Tiempo de deslizamiento Euler (seg)", "=J4*60", "0.00"),
        ("Solución exacta (min)", "=TEXACTO", "0.0000"),
        ("Error de Euler (min)", '=IFERROR(J4-J6,"no aplica")', "0.0000"),
        ("Pasos de integración", f'=COUNTIF(C5:C{4 + n},"<"&LARGO)', "0"),
    ]
    for i, (t, f, fmt) in enumerate(res, start=4):
        ws.cell(i, 9, t).font = F_BOLD if i == 4 else F_NORMAL
        c = ws.cell(i, 10, f)
        c.number_format, c.font, c.border = fmt, F_BOLD if i == 4 else F_NORMAL, BORDE
        if i == 4:
            c.fill = FILL_RES
    ws["I11"] = "Sensibilidad al paso h (calculado en Python)"
    ws["I11"].font = F_SUB
    for j, t in enumerate(["h", "Euler (min)", "RK4 (min)", "Exacta (min)"]):
        c = ws.cell(12, 9 + j, t)
        c.font, c.fill, c.alignment = F_HEADER, FILL_HEADER, CENTRO
    try:
        t_ex = analitico(p.largo_alfombra, p.coeficientes)
    except ValueError:
        t_ex = None
    for i, h in enumerate((0.1, 0.05, 0.01, 0.005, 0.001), start=13):
        valores = [h, euler(p.largo_alfombra, h, p.coeficientes)[0], rk4(p.largo_alfombra, h, p.coeficientes)[0], t_ex]
        for j, v in enumerate(valores):
            c = ws.cell(i, 9 + j, v if v is not None else "no aplica")
            c.number_format, c.font, c.border = "0.0000", F_NORMAL, BORDE
    for col in "KL":
        ws.column_dimensions[col].width = 12

    ch = ScatterChart()
    ch.title = "X(t) por Euler"
    ch.style = 13
    ch.x_axis.title = "t (min)"
    ch.y_axis.title = "X (m)"
    xs = Reference(ws, min_col=5, min_row=5, max_row=4 + len(tabla))
    ys = Reference(ws, min_col=6, min_row=5, max_row=4 + len(tabla))
    s = Series(ys, xs, title="X(t+h)")
    s.marker.symbol = "none"
    s.graphicalProperties.line.solidFill = "257DE0"
    s.graphicalProperties.line.width = 22000
    ch.series.append(s)
    ch.x_axis.number_format = "0.00"
    ch.y_axis.number_format = "0"
    ch.y_axis.scaling.min = 0
    ch.y_axis.scaling.max = round(p.largo_alfombra * 1.6)
    ch.x_axis.scaling.min = 0
    ch.x_axis.scaling.max = round(t_eu * 1.05, 2)
    ch.roundedCorners = False
    ch.legend = None
    ch.title.overlay = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ch.width, ch.height = 16, 8
    ws.add_chart(ch, "I21")


def _hoja_rnd(wb, p: Parametros, x0: int, rnds: list[float]):
    """De dónde salen los RND: con el congruencial, cada uno con su fórmula MOD."""
    ws = wb.create_sheet("RND")
    ws["A1"] = "Números aleatorios (RND)"
    ws["A1"].font = F_TITULO
    ws.column_dimensions["A"].width = 16
    for col, w in zip("BCDE", (18, 22, 26, 12)):
        ws.column_dimensions[col].width = w
    if p.generador == PYTHON:
        ws["A2"] = (f"Generador de Python: random.Random({x0}) (Mersenne Twister), redondeado a 4 decimales. "
                    "No tiene una fórmula de planilla: los valores se copian en la hoja Simulacion (columna B).")
        ws["A2"].font = F_NOTA
        _encabezado(ws, FILA_PRIMER_RND - 1, ["Nº RND", "RND"])
        for k, v in enumerate(rnds):
            ws.cell(FILA_PRIMER_RND + k, 1, k + 1).font = F_NORMAL
            c = ws.cell(FILA_PRIMER_RND + k, 2, v)
            c.number_format, c.font = "0.0000", F_INPUT
        return
    tipo = "mixto" if p.generador == MIXTO else "multiplicativo (c = 0)"
    ws["A2"] = (f"Generador congruencial {tipo}:  X(i+1) = (a·X(i) + c) mod m   ·   RND = X(i+1) / m "
                "(redondeado a 4 decimales). La hoja Simulacion toma la columna E.")
    ws["A2"].font = F_NOTA
    params = [("a", p.gcl_a, "GCL_A"), ("c", p.gcl_c if p.generador == MIXTO else 0, "GCL_C"),
              ("m", p.gcl_m, "GCL_M"), ("X0 (semilla)", x0, "GCL_X0")]
    for i, (txt, val, nom) in enumerate(params, start=4):
        ws.cell(i, 1, txt).font = F_BOLD
        c = ws.cell(i, 2, val)
        c.number_format, c.font, c.fill, c.border = "0", F_INPUT, FILL_INPUT, BORDE
        _nombre(wb, nom, f"RND!$B${i}")
    _encabezado(ws, FILA_PRIMER_RND - 1, ["i", "X(i)", "a·X(i) + c", "X(i+1) = MOD(a·X(i) + c; m)", "RND"])
    for k in range(len(rnds)):
        r = FILA_PRIMER_RND + k
        ws.cell(r, 1, k)
        ws.cell(r, 2, "=GCL_X0" if k == 0 else f"=D{r - 1}")
        ws.cell(r, 3, f"=GCL_A*B{r}+GCL_C")
        ws.cell(r, 4, f"=MOD(C{r},GCL_M)")
        ws.cell(r, 5, f"=MIN(ROUND(D{r}/GCL_M,4),0.9999)")
        for j, fmt in zip(range(1, 6), ["0", "0", "0", "0", "0.0000"]):
            c = ws.cell(r, j)
            c.number_format, c.font = fmt, F_NORMAL
    ws.freeze_panes = f"A{FILA_PRIMER_RND}"


def _hoja_simulacion(wb, p: Parametros, rnds: list[float], semilla: int):
    congruencial = p.generador != PYTHON
    n = len(rnds)
    ws = wb.create_sheet("Simulacion")
    ws["A1"] = f"Simulación fila por persona ({_horas(p)})"
    ws["A1"].font = F_TITULO
    ws["A2"] = ("Inicio = máx(llegada; fin de la persona anterior), corregido por el corte y por la limpieza. "
                "Fila 5 = estado inicial. Filas naranjas = personas que esperaron; azul = esperaron por limpieza.")
    ws["A2"].font = F_NOTA
    ws["A3"] = "Todos los tiempos en minutos."
    ws["A3"].font = F_NOTA
    titulos = [t if letra != "B" else f"RND fijo\n(semilla {semilla})" for letra, t, _ in COLS_SIM]
    _encabezado(ws, FILA_ENCABEZADO_SIM, titulos, [w for _, _, w in COLS_SIM])
    ws.row_dimensions[FILA_ENCABEZADO_SIM].height = 58
    for j, v in {1: "Inicial", 5: 0, 10: 0, 13: 0, 14: 0}.items():
        ws.cell(5, j, v).font = F_NOTA
    for j in range(1, len(COLS_SIM) + 1):
        ws.cell(5, j).fill = FILL_GRIS
    ult = PRIMERA_FILA_SIM - 1 + n
    for k in range(n):
        r = PRIMERA_FILA_SIM + k
        a = r - 1
        f = {
            1: k + 1,
            2: f"=RND!E{FILA_PRIMER_RND + k}" if congruencial else rnds[k],
            3: f"=IF(FIJOS=1,B{r},ROUND(RAND(),4))",
            4: f"=LMIN+C{r}*(LMAX-LMIN)",
            5: f"=E{a}+D{r}",
            6: f"=MAX(E{r},N{a})",
            7: f"=INT(F{r}/T45+0.000000001)*T45",
            8: f"=IF(AND(G{r}>0,M{a}<G{r},N{a}>G{r}),N{a},G{r})",
            9: f"=MAX(F{r},H{r})",
            10: f"=INT(I{r}/TL+0.000000001)*TL",
            11: f'=IF(J{r}=0,"",IF(J{a}=J{r},K{a},IF(AND(M{a}<J{r},N{a}>J{r}),N{a},J{r})))',
            12: f'=IF(J{r}=0,"",K{r}+DL)',
            13: f"=IF(J{r}=0,I{r},IF(AND(I{r}>=J{r},I{r}<L{r}),L{r},I{r}))",
            14: f"=M{r}+TDESL",
            15: f"=M{r}-E{r}",
            16: 0 if k == 0 else f'=COUNTIF(M${PRIMERA_FILA_SIM}:M{a},">"&E{r})',
            17: f"=P{r}+IF(M{r}>E{r},1,0)",
            18: f"=IF(E{r}<=TFIN,1,0)",
            19: f"=IF(R{r}=1,Q{r},0)",
            20: f"=IF(AND(R{r}=1,M{r}<=TFIN),O{r},0)",
            21: f"=IF(AND(R{r}=1,M{r}<TFIN),MIN(N{r},TFIN)-M{r},0)",
            22: f'=IF(AND(R{r}=1,N{r}<=TFIN),N{r}-E{r},"")',
        }
        for j, v in f.items():
            c = ws.cell(r, j, v)
            c.font = F_INPUT if j == 2 and not congruencial else (F_LINK if j == 2 else F_NORMAL)
            c.number_format = {1: "0", 2: "0.0000", 3: "0.0000", 16: "0", 17: "0", 18: "0", 19: "0"}.get(j, "0.0000")
    rango = f"A{PRIMERA_FILA_SIM}:V{ult}"
    ws.conditional_formatting.add(rango, FormulaRule(formula=["AND($O6>0.000001,$J6>0,$M6=$L6)"], fill=FILL_LIMP))
    ws.conditional_formatting.add(rango, FormulaRule(formula=["$O6>0.000001"], fill=FILL_ESPERA))
    ws.freeze_panes = "B6"
    for nom, col in [("S_LLEGADA", "E"), ("S_INICIO", "M"), ("S_ESPERA", "O"), ("S_MARCA_L", "J"),
                     ("S_INI_L", "K"), ("S_FIN_L", "L"), ("S_COLA", "S"), ("S_ESPERA_V", "T"),
                     ("S_DENTRO", "R"), ("S_N", "A"), ("S_OCUP", "U"), ("S_TSIS", "V")]:
        _nombre(wb, nom, f"Simulacion!${col}${PRIMERA_FILA_SIM}:${col}${ult}")
    origen = ("vienen de la hoja RND (generador congruencial)" if congruencial
              else f"generados por Python (random.Random({semilla}), 4 decimales)")
    ws["B4"].comment = Comment(f"RND {origen}. Son los mismos que usa la simulación, por eso los resultados "
                               "coinciden.", "alfombra_magica")


def _hoja_resultados(wb, p: Parametros, ref: dict, n_personas: int):
    ws = wb.create_sheet("Resultados")
    ws["A1"] = f"Resultados al cabo de {_horas(p)}"
    ws["A1"].font = F_TITULO
    ws.column_dimensions["A"].width = 46
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 14
    for j, t in enumerate(["Indicador", "Planilla (fórmulas)", "Simulación (Python)", "¿Coincide?"], start=1):
        c = ws.cell(3, j, t)
        c.font, c.fill, c.alignment = F_HEADER, FILL_HEADER, CENTRO
    filas = [
        ("COLA MÁXIMA (personas)", "=MAX(S_COLA)", ref["cola_maxima"], "0"),
        ("Hora en que se alcanza la cola máxima (min)", "=INDEX(S_LLEGADA,MATCH(B4,S_COLA,0))",
         ref["reloj_cola_maxima_min"], "0.00"),
        ("ESPERA MÁXIMA EN COLA (min)", "=MAX(S_ESPERA_V)", ref["espera_maxima_min"], "0.0000"),
        ("Espera máxima (minutos y segundos)", '=INT(B6)&"\' "&FIXED(MOD(B6*60,60),2)&""""', ref["espera_maxima_mmss"], "@"),
        ("Persona con la espera máxima", "=INDEX(S_N,MATCH(B6,S_ESPERA_V,0))", ref["persona_espera_maxima"], "0"),
        ("Personas que llegaron", "=SUM(S_DENTRO)", ref["personas_llegadas"], "0"),
        ("Personas que tuvieron que esperar", '=COUNTIFS(S_ESPERA_V,">0.000001",S_DENTRO,1)', None, "0"),
        ("Espera promedio (min)", '=SUMPRODUCT(S_ESPERA_V,S_DENTRO)/B9', ref["espera_promedio_min"], "0.0000"),
        ("Tiempo de deslizamiento usado (min)", "=TDESL", ref["tiempo_deslizamiento_min"], "0.0000"),
        ("Ocupación de la alfombra (tiempo con alguien bajando)", "=SUM(S_OCUP)/TFIN", ref["ocupacion_alfombra"], "0.00%"),
        ("Personas que esperaron (%)", '=B10/COUNTIFS(S_DENTRO,1,S_INICIO,"<="&TFIN)', ref["porcentaje_esperaron"], "0.00%"),
        ("Tiempo promedio en el sistema (min)", "=AVERAGE(S_TSIS)", ref["tiempo_promedio_en_sistema_min"], "0.0000"),
    ]
    for i, (t, f, py, fmt) in enumerate(filas, start=4):
        ws.cell(i, 1, t).font = F_BOLD if t.startswith(("COLA", "ESPERA")) else F_NORMAL
        c = ws.cell(i, 2, f)
        c.number_format, c.font = fmt, F_BOLD
        c.alignment = Alignment(horizontal="right")
        c.fill = FILL_RES if t.startswith(("COLA", "ESPERA")) else PatternFill()
        cp = ws.cell(i, 3, py)
        cp.number_format, cp.font = fmt, F_NORMAL
        cp.alignment = Alignment(horizontal="right")
        if py is not None and fmt != "@":
            ws.cell(i, 4, f'=IF(FIJOS<>1,"(RND nuevos)",IF(ABS(B{i}-C{i})<0.0001,"Sí","NO"))')
        elif py is not None:
            ws.cell(i, 4, "(ver fila 6)")
        for j in range(1, 5):
            ws.cell(i, j).border = BORDE
        ws.cell(i, 4).font = F_NORMAL
        ws.cell(i, 4).alignment = CENTRO
    ws.cell(16, 1, "Columna C: resultado de la simulación por eventos con la misma semilla. "
                   "La comparación vale con 'Usar RND fijos' = 1.").font = F_NOTA

    n_limp = max(1, int(p.tiempo_fin / p.periodo_limpieza + 1e-9))
    ws["A18"] = "Detalle de cada limpieza (la cola sólo se forma durante las limpiezas)"
    ws["A18"].font = F_SUB
    tit = ["Limpieza N°", "Marca (min)", "Inicio limpieza", "Fin limpieza", "Personas que esperaron",
           "Cola máxima", "Espera máxima (min)"]
    for j, t in enumerate(tit, start=1):
        c = ws.cell(19, j, t)
        c.font, c.fill, c.alignment = F_HEADER, FILL_HEADER, CENTRO
    ws.row_dimensions[19].height = 32
    for col, w in zip("EFG", (14, 12, 14)):
        ws.column_dimensions[col].width = w
    for k in range(1, n_limp + 1):
        r = 19 + k
        ws.cell(r, 1, k)
        ws.cell(r, 2, f"=TL*A{r}")
        ws.cell(r, 3, f'=IF(COUNTIF(S_MARCA_L,B{r})=0,"(fuera de horizonte)",_xlfn.MINIFS(S_INI_L,S_MARCA_L,B{r}))')
        ws.cell(r, 4, f'=IF(ISNUMBER(C{r}),C{r}+DL,"")')
        ws.cell(r, 5, f'=COUNTIFS(S_MARCA_L,B{r},S_ESPERA_V,">0.000001")')
        ws.cell(r, 6, f"=_xlfn.MAXIFS(S_COLA,S_MARCA_L,B{r})")
        ws.cell(r, 7, f"=_xlfn.MAXIFS(S_ESPERA_V,S_MARCA_L,B{r})")
        for j, fmt in zip(range(1, 8), ["0", "0", "0.0000", "0.0000", "0", "0", "0.0000"]):
            c = ws.cell(r, j)
            c.number_format, c.font, c.border = fmt, F_NORMAL, BORDE
            c.alignment = Alignment(horizontal="center")
    u = 19 + n_limp
    ws.conditional_formatting.add(f"F20:F{u}", FormulaRule(formula=["F20=$B$4"], fill=FILL_RES, font=Font(bold=True)))
    ws.conditional_formatting.add(f"G20:G{u}", FormulaRule(formula=["G20=$B$6"], fill=FILL_RES, font=Font(bold=True)))
    if abs(n_limp * p.periodo_limpieza - p.tiempo_fin) < 1e-9:
        ws.cell(u + 1, 1, f"La limpieza N° {n_limp} coincide con el final ({p.tiempo_fin:g} min): no llega a afectar "
                          "a nadie dentro del horizonte.").font = F_NOTA

    sim = wb["Simulacion"]
    ch = ScatterChart()
    ch.title = "Cola que encuentra cada persona al llegar"
    ch.style = 13
    ch.x_axis.title = "Hora de llegada (min)"
    ch.y_axis.title = "Personas en cola"
    xs = Reference(sim, min_col=5, min_row=PRIMERA_FILA_SIM, max_row=PRIMERA_FILA_SIM - 1 + n_personas)
    ys = Reference(sim, min_col=17, min_row=PRIMERA_FILA_SIM, max_row=PRIMERA_FILA_SIM - 1 + n_personas)
    s = Series(ys, xs, title="Cola tras la llegada")
    s.marker.symbol = "circle"
    s.marker.size = 4
    s.marker.graphicalProperties.solidFill = "257DE0"
    s.marker.graphicalProperties.line.solidFill = "257DE0"
    s.graphicalProperties.line.noFill = True
    ch.series.append(s)
    ch.x_axis.scaling.min = 0
    ch.x_axis.scaling.max = p.tiempo_fin
    ch.x_axis.majorUnit = p.periodo_limpieza
    ch.x_axis.number_format = "0"
    ch.y_axis.number_format = "0"
    ch.y_axis.scaling.min = 0
    ch.y_axis.majorUnit = 1
    ch.roundedCorners = False
    ch.legend = None
    ch.title.overlay = False
    ch.x_axis.title.overlay = False
    ch.y_axis.title.overlay = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ch.width, ch.height = 24, 9
    ws.add_chart(ch, f"A{u + 4}")


def _hoja_vector(wb, registros: list[dict], semilla: int):
    ws = wb.create_sheet("Vector_estado")
    ws["A1"] = f"Vector de estado - simulación por eventos discretos (Python, semilla {semilla}, mismos RND)"
    ws["A1"].font = F_TITULO
    ws["A2"] = ("Una fila por evento: llegada, fin de deslizamiento, corte de 45 min y su fin, suspensión, inicio y "
                "fin de limpieza. Valores (no fórmulas).")
    ws["A2"].font = F_NOTA
    cols = list(registros[0].keys())
    anchos = {"Evento": 18, "Detalle": 60, "Alfombra · Estado": 26}
    _encabezado(ws, 4, cols, [anchos.get(c, 11) for c in cols])
    relleno = {"permanente": FILL_PERMANENTE, "temporal": FILL_TEMPORAL}
    for titulo, tipo, columnas, explicacion in GRUPOS_VECTOR:
        desde, hasta = cols.index(columnas[0]) + 1, cols.index(columnas[-1]) + 1
        c = ws.cell(3, desde, titulo)
        c.font, c.alignment, c.fill = F_GRUPO, CENTRO, relleno.get(tipo, FILL_GRUPO)
        c.comment = Comment(explicacion, "teoría")
        for j in range(desde, hasta + 1):
            ws.cell(3, j).fill = relleno.get(tipo, FILL_GRUPO)
            ws.cell(3, j).border = BORDE
            if tipo:
                ws.cell(4, j).fill = PatternFill("solid", fgColor="2F5597" if tipo == "permanente" else "C55A11")
        if hasta > desde:
            ws.merge_cells(start_row=3, start_column=desde, end_row=3, end_column=hasta)
    ws.row_dimensions[3].height = 30
    fill_ev = {"Suspensión limpieza": FILL_LIMP, "Inicio limpieza": FILL_LIMP, "Fin limpieza": FILL_LIMP,
               "Corte 45 min": FILL_GRIS, "Fin corte 45 min": FILL_GRIS}
    for i, fila in enumerate(registros, start=5):
        for j, cname in enumerate(cols, start=1):
            v = fila[cname]
            c = ws.cell(i, j, round(v, 6) if isinstance(v, float) else v)
            c.font = F_NORMAL
            if isinstance(v, float):
                c.number_format = "0.0000"
        f = fill_ev.get(fila["Evento"])
        if f:
            for j in range(1, len(cols) + 1):
                ws.cell(i, j).fill = f
    ws.freeze_panes = "E5"
    ws.auto_filter.ref = f"A4:{get_column_letter(len(cols))}{4 + len(registros)}"


def _hoja_montecarlo(wb, filas: list[tuple[int, int, float]]):
    """filas = [(semilla, cola máxima, espera máxima), ...]"""
    ws = wb.create_sheet("Montecarlo")
    ws["A1"] = f"{len(filas)} réplicas independientes (Python)"
    ws["A1"].font = F_TITULO
    ws["A2"] = "Cada fila es una simulación completa con otra semilla. Las estadísticas de la derecha son fórmulas."
    ws["A2"].font = F_NOTA
    _encabezado(ws, 4, ["Réplica", "Semilla", "Cola máxima", "Espera máxima (min)"], [9, 9, 11, 14])
    for i, (sem, cola, esp) in enumerate(filas, start=5):
        ws.cell(i, 1, i - 4)
        ws.cell(i, 2, sem)
        ws.cell(i, 3, cola)
        c = ws.cell(i, 4, esp)
        c.number_format = "0.0000"
        for j in range(1, 5):
            ws.cell(i, j).font = F_NORMAL
    u = 4 + len(filas)
    ws.column_dimensions["F"].width = 40
    ws.column_dimensions["G"].width = 14
    ws.column_dimensions["H"].width = 14
    ws["F4"] = "Estadístico"
    ws["G4"] = "Valor"
    for c in (ws["F4"], ws["G4"]):
        c.font, c.fill, c.alignment = F_HEADER, FILL_HEADER, CENTRO
    est = [
        ("Réplicas", f"=COUNT(C5:C{u})", "0"),
        ("Cola máxima: valor más frecuente (moda)", f"=MODE(C5:C{u})", "0"),
        ("Cola máxima: promedio", f"=AVERAGE(C5:C{u})", "0.000"),
        ("Cola máxima: mayor valor observado", f"=MAX(C5:C{u})", "0"),
        ("Réplicas con cola máxima = 5", f"=COUNTIF(C5:C{u},5)", "0"),
        ("Réplicas con cola máxima = 6", f"=COUNTIF(C5:C{u},6)", "0"),
        ("Espera máxima: promedio (min)", f"=AVERAGE(D5:D{u})", "0.0000"),
        ("Espera máxima: desvío estándar (min)", f"=STDEV(D5:D{u})", "0.0000"),
        ("IC 95 % de la media: límite inferior", "=G11-1.96*G12/SQRT(G5)", "0.0000"),
        ("IC 95 % de la media: límite superior", "=G11+1.96*G12/SQRT(G5)", "0.0000"),
        ("Espera máxima: menor valor observado", f"=MIN(D5:D{u})", "0.0000"),
        ("Espera máxima: mayor valor observado", f"=MAX(D5:D{u})", "0.0000"),
        ("Cota teórica de la espera máxima (min)", "=DL", "0.0000"),
    ]
    for i, (t, f, fmt) in enumerate(est, start=5):
        ws.cell(i, 6, t).font = F_NORMAL
        c = ws.cell(i, 7, f)
        c.number_format, c.font, c.border = fmt, F_BOLD, BORDE
        ws.cell(i, 6).border = BORDE
    ws["H9"] = "=G9/G5"
    ws["H10"] = "=G10/G5"
    for c in ("H9", "H10"):
        ws[c].number_format = "0.0%"
        ws[c].font = F_NORMAL
    ws["F20"] = "Cola máxima"
    ws["G20"] = "Réplicas"
    for c in (ws["F20"], ws["G20"]):
        c.font, c.fill = F_HEADER, FILL_HEADER
    for i, v in enumerate((4, 5, 6, 7), start=21):
        ws.cell(i, 6, str(v)).font = F_NORMAL
        ws.cell(i, 7, f"=COUNTIF(C5:C{u},{v})").font = F_NORMAL
    ch = BarChart()
    ch.type = "col"
    ch.title = f"Cola máxima en {len(filas)} réplicas"
    ch.y_axis.title = "Réplicas"
    ch.x_axis.title = "Personas"
    ch.add_data(Reference(ws, min_col=7, min_row=20, max_row=24), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=6, min_row=21, max_row=24))
    ch.series[0].graphicalProperties.solidFill = "257DE0"
    ch.roundedCorners = False
    ch.legend = None
    ch.title.overlay = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ch.width, ch.height = 14, 8
    ws.add_chart(ch, "F27")


# ============================================================================ API
def construir_planilla(p: Parametros = Parametros(), semilla: int = 2026,
                       montecarlo: list[tuple[int, int, float]] | None = None) -> Workbook:
    """Arma la planilla completa para estos parámetros y esta semilla (semilla > 0)."""
    if not semilla:
        raise ValueError("La planilla necesita una semilla concreta (no 0)")
    corrida = simular(p, semilla=semilla)
    n = filas_personas(p)
    gen = crear_generador(p, semilla)
    rnds = [gen.siguiente() for _ in range(n)]
    assert rnds[: len(corrida.rnds)] == corrida.rnds, "los RND de la planilla deben coincidir con los de la simulación"

    wb = Workbook()
    _hoja_enunciado(wb, p, semilla)
    _hoja_parametros(wb, p, semilla)
    _hoja_euler(wb, p)
    _hoja_rnd(wb, p, gen.semilla, rnds)
    _hoja_simulacion(wb, p, rnds, semilla)
    _hoja_resultados(wb, p, corrida.resumen(), n)
    _hoja_vector(wb, vector_a_registros(corrida), semilla)
    if montecarlo:
        _hoja_montecarlo(wb, montecarlo)
    wb.move_sheet("Resultados", offset=-4)       # Enunciado, Resultados, Parametros, Euler, RND, Simulacion…
    wb.calculation.fullCalcOnLoad = True          # Excel / LibreOffice recalculan todo al abrir
    return wb


def planilla_bytes(p: Parametros = Parametros(), semilla: int = 2026,
                   montecarlo: list[tuple[int, int, float]] | None = None) -> bytes:
    buf = io.BytesIO()
    construir_planilla(p, semilla, montecarlo).save(buf)
    return buf.getvalue()

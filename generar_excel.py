#!/usr/bin/env python3
"""Genera excel/alfombra_magica.xlsx: la solución completa en Excel, con fórmulas vivas.

Hojas:
  1. Enunciado      - enunciado, supuestos y guía de uso.
  2. Parametros     - datos del problema (celdas azules = editables) con nombres definidos.
  3. Euler          - integración de dX/dt = 0,6X² − 0,15X + 8 hasta X = 120 m.
  4. Simulacion     - una fila por persona: llegada, suspensiones, inicio, fin, espera, cola.
  5. Resultados     - cola máxima, espera máxima y análisis por limpieza (todo con fórmulas).
  6. Vector_estado  - vector de estado por eventos generado por Python con los mismos RND.
  7. Montecarlo     - 1000 réplicas de Python y sus estadísticas (fórmulas sobre los datos).

Correr primero `python simular.py` (genera los CSV que se copian en las hojas 6 y 7).
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference, ScatterChart, Series
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))
from alfombra_magica import Parametros, simular  # noqa: E402
from alfombra_magica.simulacion import GeneradorRND  # noqa: E402

SEMILLA = 2026
FILAS_PERSONAS = 840          # alcanza de sobra para 40 hs (≈ 800 llegadas)
FILAS_EULER = 1200            # alcanza para h = 0,001
P = Parametros()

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
BORDE = Border(*(Side(style="thin", color="BFBFBF"),) * 4)
CENTRO = Alignment(horizontal="center", vertical="center", wrap_text=True)
WRAP = Alignment(wrap_text=True, vertical="top")


def encabezado(ws, fila: int, titulos: list[str], anchos: list[float] | None = None):
    for j, t in enumerate(titulos, start=1):
        c = ws.cell(fila, j, t)
        c.font, c.fill, c.alignment, c.border = F_HEADER, FILL_HEADER, CENTRO, BORDE
        if anchos:
            ws.column_dimensions[get_column_letter(j)].width = anchos[j - 1]
    ws.row_dimensions[fila].height = 42


def nombre(wb, n: str, ref: str):
    wb.defined_names[n] = DefinedName(n, attr_text=ref)


def leer_csv(ruta: Path) -> list[dict]:
    with ruta.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(v):
    if v in ("", None):
        return None
    try:
        return float(v) if any(ch in v for ch in ".eE") else int(v)
    except ValueError:
        return v


# ============================================================================ hojas
def hoja_enunciado(wb):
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
        ("Supuestos de modelado", F_SUB),
        ("1. Unidad de tiempo: minutos. Las llegadas siguen una U(2'55\"; 3'05\") = U(2,9167; 3,0833) min. "
         "La primera persona llega en t = 0 + U.", F_NORMAL),
        ("2. Baja una persona por vez (la alfombra es un servidor único). Se verificó en Python que permitir varias "
         "personas a la vez da exactamente los mismos resultados.", F_NORMAL),
        ("3. El tiempo de deslizamiento se obtiene integrando la ecuación por Euler con h = 0,01 (t = 1 ≡ 1 min) desde "
         "X = 0 hasta X ≥ 120 m. Es igual para todos (no depende de ninguna variable aleatoria): 0,76 min = 45,6 s.", F_NORMAL),
        ("4. Los cortes de 45' y las suspensiones de 4 hs ocurren en marcas fijas de reloj (45, 90, 135… y 240, 480…). "
         "Si a una marca de 4 hs hay alguien bajando, la limpieza empieza cuando termina de bajar; dura 15'.", F_NORMAL),
        ("5. Como baja una persona por vez, el corte de 45' nunca demora a nadie: igual había que esperar a que la "
         "alfombra se vaciara. La hoja Simulacion lo calcula de todas formas (columnas G-I).", F_NORMAL),
        ("6. Cola = personas esperando (sin contar a quien está bajando). Horizonte: 40 hs = 2400 min.", F_NORMAL),
        ("", None),
        ("Cómo usar esta planilla", F_SUB),
        ("• Celdas con texto azul y fondo amarillo (hoja Parametros) son datos editables; todo lo demás son fórmulas.", F_NORMAL),
        ("• Con 'Usar RND fijos' = 1 se usan los mismos números aleatorios que la corrida de Python (semilla 2026), y "
         "los resultados coinciden exactamente. Con 0 se usa ALEATORIO(): cada F9 es una corrida nueva de 40 hs.", F_NORMAL),
        ("• Si se cambia h en Parametros, la hoja Euler recalcula el tiempo de deslizamiento y la simulación lo usa.", F_NORMAL),
        ("• Resultados resume todo; Vector_estado muestra la simulación por eventos (generada por Python con los "
         "mismos RND); Montecarlo resume 1000 réplicas.", F_NORMAL),
    ]
    for i, (txt, fuente) in enumerate(lineas, start=2):
        c = ws.cell(i, 2, txt)
        c.font = fuente or F_NORMAL
        c.alignment = WRAP
        if fuente is F_NORMAL and len(txt) > 120:
            ws.row_dimensions[i].height = 28


def hoja_parametros(wb):
    ws = wb.create_sheet("Parametros")
    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 12
    ws.column_dimensions["D"].width = 60
    ws["A1"] = "Parámetros del modelo"
    ws["A1"].font = F_TITULO
    encabezado(ws, 3, ["Parámetro", "Valor", "Unidad", "Nota"])
    ws.row_dimensions[3].height = 20
    filas = [
        # (texto, valor/fórmula, unidad, nota, nombre, es_input)
        ("Media entre llegadas", 3, "min", "Dato: cada 3'", "MEDIA_LLEG", True),
        ("Desvío (±)", 5, "seg", "Dato: ± 5\"", "DESV_SEG", True),
        ("Mínimo entre llegadas  a", "=MEDIA_LLEG-DESV_SEG/60", "min", "3' − 5\" = 2,9167 min", "LMIN", False),
        ("Máximo entre llegadas  b", "=MEDIA_LLEG+DESV_SEG/60", "min", "3' + 5\" = 3,0833 min", "LMAX", False),
        ("Período de corte de tiradas", 45, "min", "Dato: cada 45'", "T45", True),
        ("Período de limpieza", 240, "min", "Dato: cada 4 hs", "TL", True),
        ("Duración de la limpieza", 15, "min", "Dato: 15' desde que deja de haber personas bajando", "DL", True),
        ("Largo de la alfombra", 120, "m", "Dato", "LARGO", True),
        ("Coeficiente de X²  (a)", 0.6, "", "dX/dt = a·X² + b·X + c", "COEF_A", True),
        ("Coeficiente de X  (b)", -0.15, "", "", "COEF_B", True),
        ("Término independiente  (c)", 8, "", "", "COEF_C", True),
        ("Paso de integración  h", 0.01, "t (1 ≡ 1 min)", "Euler. Probar 0,1 / 0,01 / 0,001", "H", True),
        ("Tiempo a simular", 2400, "min", "40 hs × 60", "TFIN", True),
        ("Usar RND fijos (1 = sí, 0 = ALEATORIO())", 1, "", "1 reproduce la corrida de Python (semilla 2026)", "FIJOS", True),
        ("Tiempo de deslizamiento (Euler)", "=Euler!$J$4", "min", "Viene de la hoja Euler", "TDESL", False),
        ("Tiempo de deslizamiento (Euler)", "=TDESL*60", "seg", "", None, False),
        ("Tiempo de deslizamiento (solución exacta)",
         "=2/SQRT(4*COEF_A*COEF_C-COEF_B^2)*(ATAN((2*COEF_A*LARGO+COEF_B)/SQRT(4*COEF_A*COEF_C-COEF_B^2))"
         "-ATAN(COEF_B/SQRT(4*COEF_A*COEF_C-COEF_B^2)))", "min",
         "∫ dX/(aX²+bX+c) de 0 a 120 (discriminante < 0)", "TEXACTO", False),
    ]
    for i, (txt, val, uni, nota, nom, es_in) in enumerate(filas, start=4):
        ws.cell(i, 1, txt).font = F_NORMAL
        c = ws.cell(i, 2, val)
        c.number_format = "0.0000" if isinstance(val, str) or isinstance(val, float) else "0"
        if es_in:
            c.font, c.fill = F_INPUT, FILL_INPUT
        else:
            c.font = F_LINK if str(val).startswith("=Euler") else F_NORMAL
        ws.cell(i, 3, uni).font = F_NORMAL
        ws.cell(i, 4, nota).font = F_NOTA
        for j in range(1, 5):
            ws.cell(i, j).border = BORDE
        if nom:
            nombre(wb, nom, f"Parametros!$B${i}")
    ws["B9"].number_format = "0.00"
    ws["B12"].number_format = "0.00"
    ws["B13"].number_format = "0.00"
    ws["B14"].number_format = "0.00"
    ws["B15"].number_format = "0.000"
    ws["A23"] = "Texto azul sobre amarillo = dato editable. Negro = fórmula. Verde = vínculo a otra hoja."
    ws["A23"].font = F_NOTA


def hoja_euler(wb):
    ws = wb.create_sheet("Euler")
    ws["A1"] = "Integración por Euler:  dX/dt = 0,6·X² − 0,15·X + 8   (X0 = 0, t = 1 ≡ 1 min)"
    ws["A1"].font = F_TITULO
    ws["A2"] = ("X(t+h) = X(t) + h·dX/dt. Al alcanzar 120 m la fila se 'congela' (dX/dt = 0) para que la tabla "
                "no desborde. Fila resaltada = primer paso con X(t+h) ≥ 120.")
    ws["A2"].font = F_NOTA
    encabezado(ws, 4, ["i", "t", "X(t)", "dX/dt", "t + h", "X(t+h)", "¿Cruza 120 m?"],
               [7, 10, 14, 14, 10, 14, 14])
    for k in range(FILAS_EULER):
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
        for j, fmt in zip(range(1, 8), ["0", "0.000", "0.0000", "0.0000", "0.000", "0.0000", "0.000"]):
            c = ws.cell(r, j)
            c.number_format, c.font = fmt, F_NORMAL
    ws.conditional_formatting.add(
        f"A5:G{4 + FILAS_EULER}",
        FormulaRule(formula=[f'$G5<>""'], fill=PatternFill("solid", fgColor="C6EFCE"), font=Font(bold=True)))
    ws.freeze_panes = "A5"
    # resultados
    ws.column_dimensions["I"].width = 36
    ws.column_dimensions["J"].width = 14
    ws["I3"] = "Resultado"
    ws["I3"].font = F_SUB
    res = [
        ("Tiempo de deslizamiento Euler (min)", f"=MIN(G5:G{4 + FILAS_EULER})", "0.0000"),
        ("Tiempo de deslizamiento Euler (seg)", "=J4*60", "0.00"),
        ("Solución exacta (min)", "=TEXACTO", "0.0000"),
        ("Error de Euler (min)", "=J4-J6", "0.0000"),
        ("Pasos de integración", f'=COUNTIF(C5:C{4 + FILAS_EULER},"<"&LARGO)', "0"),
    ]
    for i, (t, f, fmt) in enumerate(res, start=4):
        ws.cell(i, 9, t).font = F_BOLD if i == 4 else F_NORMAL
        c = ws.cell(i, 10, f)
        c.number_format, c.font, c.border = fmt, F_BOLD if i == 4 else F_NORMAL, BORDE
        if i == 4:
            c.fill = FILL_RES
    # comparación de pasos (valores de Python)
    ws["I11"] = "Sensibilidad al paso h (calculado en Python)"
    ws["I11"].font = F_SUB
    comp = leer_csv(RAIZ / "resultados" / "integracion_comparacion.csv")
    for j, t in enumerate(["h", "Euler (min)", "RK4 (min)", "Exacta (min)"]):
        c = ws.cell(12, 9 + j, t)
        c.font, c.fill, c.alignment = F_HEADER, FILL_HEADER, CENTRO
    for i, fila in enumerate(comp, start=13):
        for j, k in enumerate(["h", "euler_min", "rk4_min", "exacto_min"]):
            c = ws.cell(i, 9 + j, float(fila[k]))
            c.number_format, c.font, c.border = "0.0000", F_NORMAL, BORDE
    for col in "KL":
        ws.column_dimensions[col].width = 12
    ws.cell(18, 9, "Fuente: resultados/integracion_comparacion.csv (python simular.py)").font = F_NOTA

    # gráfico X(t)
    ch = ScatterChart()
    ch.title = "X(t) por Euler"
    ch.style = 13
    ch.x_axis.title = "t (min)"
    ch.y_axis.title = "X (m)"
    xs = Reference(ws, min_col=5, min_row=5, max_row=80)
    ys = Reference(ws, min_col=6, min_row=5, max_row=80)
    s = Series(ys, xs, title="X(t+h)")
    s.marker.symbol = "none"
    s.graphicalProperties.line.solidFill = "257DE0"
    s.graphicalProperties.line.width = 22000
    ch.series.append(s)
    ch.x_axis.number_format = "0.0"
    ch.y_axis.number_format = "0"
    ch.y_axis.scaling.max = 200
    ch.y_axis.scaling.min = 0
    ch.x_axis.scaling.min = 0
    ch.x_axis.scaling.max = 0.8
    ch.roundedCorners = False
    ch.legend = None
    ch.title.overlay = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ch.width, ch.height = 16, 8
    ws.add_chart(ch, "I21")


COLS_SIM = [
    ("N°", 6), ("RND fijo\n(semilla 2026)", 10), ("RND usado", 9), ("Tiempo entre llegadas", 11),
    ("Hora de llegada", 11), ("Candidato\nmáx(llegada; fin anterior)", 13), ("Marca corte 45'", 9),
    ("Liberación corte 45'", 11), ("Candidato tras corte 45'", 11), ("Marca limpieza (4 hs)", 10),
    ("Inicio limpieza", 11), ("Fin limpieza", 11), ("Inicio deslizamiento", 12), ("Fin deslizamiento", 12),
    ("Espera en cola", 10), ("Cola delante al llegar", 10), ("Cola tras la llegada", 10),
    ("Llega dentro de 40 hs", 9), ("Cola válida (40 hs)", 9), ("Espera válida (inicia ≤ 40 hs)", 11),
]


def hoja_simulacion(wb, rnds: list[float]):
    ws = wb.create_sheet("Simulacion")
    ws["A1"] = "Simulación fila por persona (40 hs)"
    ws["A1"].font = F_TITULO
    ws["A2"] = ("Inicio = máx(llegada; fin de la persona anterior), corregido por el corte de 45' y por la limpieza "
                "de 4 hs. Fila 5 = estado inicial. Filas naranjas = personas que esperaron; azul = esperaron por limpieza.")
    ws["A2"].font = F_NOTA
    ws["A3"] = "Todos los tiempos en minutos."
    ws["A3"].font = F_NOTA
    encabezado(ws, 4, [c for c, _ in COLS_SIM], [w for _, w in COLS_SIM])
    ws.row_dimensions[4].height = 58
    # fila 5: estado inicial
    for j, v in {1: "Inicial", 5: 0, 10: 0, 13: 0, 14: 0}.items():
        ws.cell(5, j, v).font = F_NOTA
    for j in range(1, 21):
        ws.cell(5, j).fill = FILL_GRIS
    ult = 5 + FILAS_PERSONAS
    for k in range(FILAS_PERSONAS):
        r = 6 + k
        a = r - 1
        f = {
            1: k + 1,
            2: rnds[k],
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
            16: 0 if k == 0 else f'=COUNTIF(M$6:M{a},">"&E{r})',
            17: f"=P{r}+IF(M{r}>E{r},1,0)",
            18: f"=IF(E{r}<=TFIN,1,0)",
            19: f"=IF(R{r}=1,Q{r},0)",
            20: f"=IF(M{r}<=TFIN,O{r},0)",
        }
        for j, v in f.items():
            c = ws.cell(r, j, v)
            c.font = F_INPUT if j == 2 else F_NORMAL
            c.number_format = {1: "0", 2: "0.0000", 3: "0.0000", 16: "0", 17: "0", 18: "0", 19: "0"}.get(j, "0.0000")
    rango = f"A6:T{ult}"
    ws.conditional_formatting.add(rango, FormulaRule(formula=["AND($O6>0.000001,$J6>0,$M6=$L6)"], fill=FILL_LIMP))
    ws.conditional_formatting.add(rango, FormulaRule(formula=["$O6>0.000001"], fill=FILL_ESPERA))
    ws.freeze_panes = "B6"
    for n, col in [("S_LLEGADA", "E"), ("S_INICIO", "M"), ("S_ESPERA", "O"), ("S_MARCA_L", "J"),
                   ("S_INI_L", "K"), ("S_FIN_L", "L"), ("S_COLA", "S"), ("S_ESPERA_V", "T"),
                   ("S_DENTRO", "R"), ("S_N", "A")]:
        nombre(wb, n, f"Simulacion!${col}$6:${col}${ult}")
    ws["B2"].comment = None
    ws["B4"].comment = Comment("RND generados por Python (random.Random(2026), 4 decimales). Son los mismos "
                               "que usa simular.py, por eso los resultados coinciden.", "simular.py")


def hoja_resultados(wb, ref_py: dict):
    ws = wb.create_sheet("Resultados")
    ws["A1"] = "Resultados al cabo de 40 hs"
    ws["A1"].font = F_TITULO
    ws.column_dimensions["A"].width = 46
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 14
    for j, t in enumerate(["Indicador", "Excel (fórmulas)", "Python (simular.py)", "¿Coincide?"], start=1):
        c = ws.cell(3, j, t)
        c.font, c.fill, c.alignment = F_HEADER, FILL_HEADER, CENTRO
    filas = [
        ("COLA MÁXIMA (personas)", "=MAX(S_COLA)", ref_py["cola_maxima"], "0"),
        ("Hora en que se alcanza la cola máxima (min)", "=INDEX(S_LLEGADA,MATCH(B4,S_COLA,0))",
         ref_py["reloj_cola_maxima_min"], "0.00"),
        ("ESPERA MÁXIMA EN COLA (min)", "=MAX(S_ESPERA_V)", ref_py["espera_maxima_min"], "0.0000"),
        ("Espera máxima (minutos y segundos)", '=INT(B6)&"\' "&FIXED(MOD(B6*60,60),2)&""""', ref_py["espera_maxima_mmss"], "@"),
        ("Persona con la espera máxima", "=INDEX(S_N,MATCH(B6,S_ESPERA_V,0))", ref_py["persona_espera_maxima"], "0"),
        ("Personas que llegaron en 40 hs", "=SUM(S_DENTRO)", ref_py["personas_llegadas"], "0"),
        ("Personas que tuvieron que esperar", '=COUNTIFS(S_ESPERA_V,">0.000001",S_DENTRO,1)', None, "0"),
        ("Espera promedio (min)", '=SUMPRODUCT(S_ESPERA_V,S_DENTRO)/B9', ref_py["espera_promedio_min"], "0.0000"),
        ("Tiempo de deslizamiento usado (min)", "=TDESL", ref_py["tiempo_deslizamiento_min"], "0.0000"),
    ]
    for i, (t, f, py, fmt) in enumerate(filas, start=4):
        ws.cell(i, 1, t).font = F_BOLD if t.isupper() or t.startswith(("COLA", "ESPERA")) else F_NORMAL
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
    ws.cell(13, 1, "Columna C: valores de resultados/resumen.json (semilla 2026). La comparación vale con 'Usar RND fijos' = 1."
            ).font = F_NOTA

    # análisis por limpieza
    ws["A15"] = "Detalle de cada limpieza (la cola sólo se forma durante las limpiezas)"
    ws["A15"].font = F_SUB
    tit = ["Limpieza N°", "Marca (min)", "Inicio limpieza", "Fin limpieza", "Personas que esperaron",
           "Cola máxima", "Espera máxima (min)"]
    for j, t in enumerate(tit, start=1):
        c = ws.cell(16, j, t)
        c.font, c.fill, c.alignment = F_HEADER, FILL_HEADER, CENTRO
    ws.row_dimensions[16].height = 32
    for col, w in zip("EFG", (14, 12, 14)):
        ws.column_dimensions[col].width = w
    for k in range(1, 11):
        r = 16 + k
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
    ws.conditional_formatting.add("F17:F26", FormulaRule(formula=["F17=$B$4"], fill=FILL_RES, font=Font(bold=True)))
    ws.conditional_formatting.add("G17:G26", FormulaRule(formula=["G17=$B$6"], fill=FILL_RES, font=Font(bold=True)))
    ws.cell(27, 1, "La limpieza N° 10 coincide con el final (2400 min): no llega a afectar a nadie dentro de las 40 hs."
            ).font = F_NOTA

    # gráfico de cola
    sim = wb["Simulacion"]
    ch = ScatterChart()
    ch.title = "Cola que encuentra cada persona al llegar"
    ch.style = 13
    ch.x_axis.title = "Hora de llegada (min)"
    ch.y_axis.title = "Personas en cola"
    xs = Reference(sim, min_col=5, min_row=6, max_row=5 + FILAS_PERSONAS)
    ys = Reference(sim, min_col=17, min_row=6, max_row=5 + FILAS_PERSONAS)
    s = Series(ys, xs, title="Cola tras la llegada")
    s.marker.symbol = "circle"
    s.marker.size = 4
    s.marker.graphicalProperties.solidFill = "257DE0"
    s.marker.graphicalProperties.line.solidFill = "257DE0"
    s.graphicalProperties.line.noFill = True
    ch.series.append(s)
    ch.x_axis.scaling.min = 0
    ch.x_axis.scaling.max = 2400
    ch.x_axis.majorUnit = 240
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
    ws.add_chart(ch, "A30")


def hoja_vector(wb):
    ws = wb.create_sheet("Vector_estado")
    filas = leer_csv(RAIZ / "resultados" / "vector_estado.csv")
    ws["A1"] = "Vector de estado - simulación por eventos discretos (Python, semilla 2026, mismos RND)"
    ws["A1"].font = F_TITULO
    ws["A2"] = ("Generado por simular.py -> resultados/vector_estado.csv. Una fila por evento: llegada, fin de "
                "deslizamiento, corte de 45 min y su fin, suspensión, inicio y fin de limpieza. Valores (no fórmulas).")
    ws["A2"].font = F_NOTA
    cols = list(filas[0].keys())
    texto = ("Evento", "Detalle", "Alfombra · Estado", "Persona · Estado")
    anchos = {"Evento": 18, "Detalle": 60, "Alfombra · Estado": 26}
    encabezado(ws, 4, cols, [anchos.get(c, 11) for c in cols])
    fill_ev = {"Suspensión limpieza": FILL_LIMP, "Inicio limpieza": FILL_LIMP, "Fin limpieza": FILL_LIMP,
               "Corte 45 min": FILL_GRIS, "Fin corte 45 min": FILL_GRIS}
    for i, fila in enumerate(filas, start=5):
        for j, cname in enumerate(cols, start=1):
            v = fila[cname]
            c = ws.cell(i, j, num(v) if cname not in texto else (v or None))
            c.font = F_NORMAL
            if isinstance(c.value, float):
                c.number_format = "0.0000"
        f = fill_ev.get(fila["Evento"])
        if f:
            for j in range(1, len(cols) + 1):
                ws.cell(i, j).fill = f
    ws.freeze_panes = "E5"
    ws.auto_filter.ref = f"A4:{get_column_letter(len(cols))}{4 + len(filas)}"


def hoja_montecarlo(wb):
    ws = wb.create_sheet("Montecarlo")
    filas = leer_csv(RAIZ / "resultados" / "montecarlo.csv")
    ws["A1"] = "1000 réplicas independientes de 40 hs (Python)"
    ws["A1"].font = F_TITULO
    ws["A2"] = "Datos: resultados/montecarlo.csv (semillas 1…1000). Las estadísticas de la derecha son fórmulas."
    ws["A2"].font = F_NOTA
    encabezado(ws, 4, ["Réplica", "Semilla", "Cola máxima", "Espera máxima (min)"], [9, 9, 11, 14])
    n = len(filas)
    for i, fila in enumerate(filas, start=5):
        ws.cell(i, 1, int(fila["replica"]))
        ws.cell(i, 2, int(fila["semilla"]))
        ws.cell(i, 3, int(fila["cola_maxima"]))
        c = ws.cell(i, 4, float(fila["espera_maxima_min"]))
        c.number_format = "0.0000"
        for j in range(1, 5):
            ws.cell(i, j).font = F_NORMAL
    u = 4 + n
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
    ws["G9"].number_format = "0"
    ws["H9"] = "=G9/G5"
    ws["H10"] = "=G10/G5"
    for c in ("H9", "H10"):
        ws[c].number_format = "0.0%"
        ws[c].font = F_NORMAL

    # gráfico de frecuencias de cola máxima
    ws["F20"] = "Cola máxima"
    ws["G20"] = "Réplicas"
    for c in (ws["F20"], ws["G20"]):
        c.font, c.fill = F_HEADER, FILL_HEADER
    for i, v in enumerate((4, 5, 6, 7), start=21):
        ws.cell(i, 6, str(v)).font = F_NORMAL
        ws.cell(i, 7, f"=COUNTIF(C5:C{u},{v})").font = F_NORMAL
    ch = BarChart()
    ch.type = "col"
    ch.title = "Cola máxima en 1000 réplicas"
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


def main():
    corrida = simular(P, semilla=SEMILLA, guardar_vector=False)
    gen = GeneradorRND(SEMILLA)
    rnds = [gen.siguiente() for _ in range(FILAS_PERSONAS)]
    assert rnds[: len(corrida.rnds)] == corrida.rnds, "los RND del Excel deben coincidir con los de Python"

    wb = Workbook()
    hoja_enunciado(wb)
    hoja_parametros(wb)
    hoja_euler(wb)
    hoja_simulacion(wb, rnds)
    hoja_resultados(wb, corrida.resumen())
    hoja_vector(wb)
    hoja_montecarlo(wb)
    wb.move_sheet("Resultados", offset=-3)  # Enunciado, Parametros, Resultados, Euler, Simulacion...
    destino = RAIZ / "excel" / "alfombra_magica.xlsx"
    destino.parent.mkdir(exist_ok=True)
    wb.save(destino)
    print(f"Planilla generada: {destino.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()

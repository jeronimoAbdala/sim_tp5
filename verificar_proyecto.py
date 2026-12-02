#!/usr/bin/env python3
"""Suite de autocontrol del proyecto. Todo tiene que dar OK.

Uso:
    python verificar_proyecto.py            # todos los controles + prueba de punta a punta (AppTest)
    python verificar_proyecto.py --rapido   # sin AppTest ni pytest
"""

from __future__ import annotations

import argparse
import math
import py_compile
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))
try:  # consola de Windows: caracteres especiales sin depender de PYTHONIOENCODING
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

from alfombra_magica import Parametros  # noqa: E402
from alfombra_magica.analisis.por_persona import resumen_por_persona, simular_por_persona  # noqa: E402
from alfombra_magica.analisis.tablas import csv_libreoffice, vector_dataframe  # noqa: E402
from alfombra_magica.deslizamiento import analitico, euler, rk4  # noqa: E402
from alfombra_magica.modelo.eventos import FIN_DESLIZAMIENTO, INICIO, LLEGADA  # noqa: E402
from alfombra_magica.motor import simular  # noqa: E402

SEMILLA_REF = 2026
COLA_REF = 5
ESPERA_REF = 14.5597
RELOJ_COLA_REF = 252.28
SEMILLAS = [SEMILLA_REF, 1, 7, 42, 99, 123, 500, 777, 1001, 31415]

resultados: list[tuple[str, bool, str]] = []


def control(nombre: str):
    """Decorador: registra OK / FALLA con el detalle que devuelve la función."""
    def deco(f):
        def envoltura():
            t0 = time.perf_counter()
            try:
                detalle = f() or ""
                ok = True
            except AssertionError as e:
                ok, detalle = False, str(e) or "assert falló"
            except Exception as e:  # noqa: BLE001
                ok, detalle = False, f"{type(e).__name__}: {e}\n{traceback.format_exc(limit=3)}"
            resultados.append((nombre, ok, detalle))
            print(f"[{'OK' if ok else 'FALLA'}] {nombre} ({time.perf_counter() - t0:.1f} s)"
                  + (f"\n       {detalle}" if detalle else ""), flush=True)
        return envoltura
    return deco


# ============================================================================ controles
@control("Compilación sin errores")
def c_compilacion():
    archivos = [p for p in RAIZ.rglob("*.py") if ".git" not in p.parts and "__pycache__" not in p.parts]
    for p in archivos:
        py_compile.compile(str(p), doraise=True, cfile=None)
    return f"{len(archivos)} archivos .py"


@control("Determinismo: misma semilla -> mismos eventos y resultados")
def c_determinismo():
    a, b = simular(semilla=SEMILLA_REF), simular(semilla=SEMILLA_REF)
    assert len(a.vector_estado) == len(b.vector_estado), "distinta cantidad de eventos"
    assert a.resumen() == b.resumen(), "distinto resumen"
    assert [(f.evento, f.reloj) for f in a.vector_estado] == [(f.evento, f.reloj) for f in b.vector_estado]
    c = simular(semilla=0)                      # semilla aleatoria: queda registrada
    d = simular(semilla=c.semilla)
    assert c.resumen() == d.resumen(), "la semilla aleatoria registrada no reproduce la corrida"
    return f"{len(a.vector_estado)} filas en ambas corridas; semilla aleatoria {c.semilla} reproducida"


@control("Conservación: llegadas = atendidas + en cola + en la alfombra al cierre")
def c_conservacion():
    casos = 0
    for s in SEMILLAS:
        for fin in (2400.0, 241.0, 1234.567, 963.1):    # horizontes que cortan en plena limpieza
            r = simular(Parametros(tiempo_fin=fin), semilla=s, guardar_vector=False)
            total = r.personas_atendidas + r.en_cola_al_final + r.en_alfombra_al_final
            assert r.personas_llegadas == total, (s, fin, r.personas_llegadas, total)
            casos += 1
    r = simular(Parametros(tiempo_fin=241.0), semilla=SEMILLA_REF, guardar_vector=False)
    return f"{casos} corridas; p. ej. 241 min: {r.personas_llegadas} = {r.personas_atendidas} + " \
           f"{r.en_cola_al_final} + {r.en_alfombra_al_final}"


@control("Cola máxima y espera máxima iguales a la solución de Excel (semilla 2026)")
def c_excel():
    r = simular(semilla=SEMILLA_REF)
    assert r.cola_maxima == COLA_REF, f"cola máxima {r.cola_maxima} ≠ {COLA_REF}"
    assert round(r.espera_maxima, 4) == ESPERA_REF, f"espera máxima {r.espera_maxima:.4f} ≠ {ESPERA_REF}"
    assert round(r.reloj_cola_maxima, 2) == RELOJ_COLA_REF, f"hora de la cola máxima {r.reloj_cola_maxima:.2f}"
    # 1) valores calculados por la planilla (caché de la última vez que se recalculó)
    fuente = "planilla"
    xlsx = RAIZ / "excel" / "alfombra_magica.xlsx"
    cola_x = espera_x = None
    if xlsx.exists():
        from openpyxl import load_workbook
        ws = load_workbook(xlsx, data_only=True, read_only=True)["Resultados"]
        cola_x, espera_x = ws["B4"].value, ws["B6"].value
    # 2) si la planilla nunca se recalculó (sin valores en caché), la misma lógica fila por persona
    if cola_x is None or espera_x is None:
        fuente = "lógica fila-por-persona del Excel (planilla sin valores en caché)"
        res = resumen_por_persona(simular_por_persona(r.rnds))
        cola_x, espera_x = res["cola_maxima"], res["espera_maxima"]
    assert cola_x == r.cola_maxima, f"Excel cola {cola_x} ≠ app {r.cola_maxima}"
    assert abs(espera_x - r.espera_maxima) < 1e-6, f"Excel espera {espera_x} ≠ app {r.espera_maxima}"
    return (f"cola {r.cola_maxima} personas a los {r.reloj_cola_maxima:.2f} min · espera {r.espera_maxima:.4f} min "
            f"(P{r.persona_espera_maxima}) · comparado con: {fuente}")


@control("Planilla Excel fila por fila contra la simulación (hoja Simulacion y hoja Resultados)")
def c_planilla_filas():
    from alfombra_magica.planilla.comparar import comparar, comparar_resultados, ejemplo_persona, leer_planilla
    xlsx = RAIZ / "excel" / "alfombra_magica.xlsx"
    assert xlsx.exists(), "falta excel/alfombra_magica.xlsx (python generar_excel.py)"
    datos = leer_planilla(xlsx)
    assert datos.con_valores, "la planilla no tiene valores calculados: abrila y guardala con Excel o LibreOffice"
    r = simular(semilla=SEMILLA_REF)
    _, res = comparar(datos, r)
    assert res["coinciden"] == res["filas"] == r.personas_llegadas, res
    rr = comparar_resultados(datos, r)
    assert (rr["¿Coincide?"] == "Sí").all(), rr[rr["¿Coincide?"] != "Sí"].to_string()
    assert abs(datos.tiempo_euler - 0.76) < 1e-9, datos.tiempo_euler
    ej = ejemplo_persona(datos, r.persona_espera_maxima)
    espera = ej.loc[ej["Celda"].str.startswith("O"), "Valor en la planilla"].iloc[0]
    assert abs(espera - r.espera_maxima) < 1e-6
    return (f"{res['coinciden']}/{res['filas']} personas (llegada, inicio, espera y cola) y "
            f"{len(rr)}/{len(rr)} indicadores; diferencia máxima {res['diferencia_maxima_min']:.1e} min")


@control("Generador congruencial: fórmula, redondeo y período (mixto m, multiplicativo m/4)")
def c_congruencial():
    from alfombra_magica.aleatorios.congruencial import (
        MIXTO, MULTIPLICATIVO, GeneradorCongruencial, periodo_medido, periodo_teorico,
    )
    from alfombra_magica.aleatorios.generador import crear_generador
    # fórmula paso a paso con los valores por defecto
    g = GeneradorCongruencial(1664525, 1013904223, 2**32, 2027)
    x = 2027
    for _ in range(1000):
        paso = g.siguiente()
        x_sig = (1664525 * x + 1013904223) % 2**32
        assert paso.x == x and paso.x_sig == x_sig
        assert paso.rnd == min(math.floor(x_sig / 2**32 * 10_000 + 0.5) / 10_000, 0.9999), (x_sig, paso.rnd)
        x = x_sig
    # período: Hull-Dobell (mixto) y m/4 (multiplicativo), medido con m chicos
    for a, c, m in ((21, 7, 64), (5, 3, 256), (1 + 4 * 37, 11, 2**12)):
        assert periodo_medido(a, c, m, 1) == m == periodo_teorico(MIXTO, a, c, m, 1), (a, c, m)
    for a, m in ((13, 64), (11, 256), (8 * 25 + 3, 2**12)):
        assert periodo_medido(a, 0, m, 1) == m // 4 == periodo_teorico(MULTIPLICATIVO, a, 0, m, 1), (a, m)
    # la simulación usa ese generador y la semilla es X0
    p = Parametros(generador=MIXTO)
    r = simular(p, semilla=2027)
    assert r.pasos_rnd[0].x == 2027 and r.rnds == [x.rnd for x in r.pasos_rnd]
    assert crear_generador(p, 2027).siguiente() == r.rnds[0]
    try:
        simular(Parametros(generador=MULTIPLICATIVO), semilla=2026)
        raise AssertionError("el multiplicativo tendría que rechazar una semilla par")
    except ValueError:
        pass
    return f"1000 pasos verificados; período m y m/4 medidos en 6 generadores; primer RND {r.rnds[0]:.4f}"


@control("Simulación con generador congruencial: cruzada con la lógica del Excel y conservación")
def c_congruencial_simulacion():
    from alfombra_magica.aleatorios.congruencial import MIXTO, MULTIPLICATIVO
    casos = 0
    for gen in (MIXTO, MULTIPLICATIVO):
        for s in (1, 2027, 4097, 123457):
            p = Parametros(generador=gen)
            r = simular(p, semilla=s, guardar_vector=False)
            res = resumen_por_persona(simular_por_persona(r.rnds, p), p)
            assert res["cola_maxima"] == r.cola_maxima and abs(res["espera_maxima"] - r.espera_maxima) < 1e-9, (gen, s)
            assert r.personas_llegadas == r.personas_atendidas + r.en_cola_al_final + r.en_alfombra_al_final
            casos += 1
    return f"{casos} corridas (mixto y multiplicativo)"


@control("Uso del servidor: los estados suman el horizonte y la ocupación es Σ tiempo bajando / T")
def c_uso_servidor():
    for s in SEMILLAS:
        for fin in (2400.0, 1234.567):
            p = Parametros(tiempo_fin=fin)
            r = simular(p, semilla=s, guardar_vector=False)
            c = r.contadores
            assert abs(sum(c.tiempo_por_estado.values()) - fin) < 1e-6, (s, fin)
            bajando = sum(min(x.fin, fin) - x.inicio for x in r.personas if x.inicio is not None and x.inicio < fin)
            assert abs(c.tiempo_ocupada - bajando) < 1e-6, (s, fin, c.tiempo_ocupada, bajando)
            esperaron = sum(1 for x in r.personas if x.inicio is not None and x.espera > 1e-9)
            assert c.esperaron == esperaron
            terminaron = [x for x in r.personas if x.fin is not None and x.fin <= fin + 1e-9]
            assert abs(c.tiempo_promedio_en_sistema - sum(x.fin - x.llegada for x in terminaron) / len(terminaron)) < 1e-9
    r = simular(semilla=SEMILLA_REF, guardar_vector=False)
    return (f"ocupación {100 * r.ocupacion:.2f} % · esperaron {100 * r.contadores.porcentaje_esperaron:.2f} % · "
            f"tiempo en el sistema {r.contadores.tiempo_promedio_en_sistema:.4f} min")


@control("Validación cruzada con la lógica del Excel en 40 semillas")
def c_cruzada():
    for s in range(1, 41):
        r = simular(semilla=s, guardar_vector=False)
        filas = simular_por_persona(r.rnds)
        res = resumen_por_persona(filas)
        assert res["cola_maxima"] == r.cola_maxima and abs(res["espera_maxima"] - r.espera_maxima) < 1e-9, s
        for per, fila in zip(r.personas, filas):
            assert per.inicio is None or abs(per.inicio - fila.inicio) < 1e-9, (s, per.id)
    return "inicio de cada persona idéntico en ambos algoritmos"


@control("Nunca empieza un deslizamiento durante una limpieza ni durante un corte activo")
def c_suspensiones():
    inicios = 0
    for s in SEMILLAS:
        r = simular(semilla=s)
        for x in r.personas:
            if x.inicio is None:
                continue
            inicios += 1
            for ini, fin in r.intervalos_limpieza:
                assert not (ini - 1e-9 <= x.inicio < fin - 1e-9), f"P{x.id} empieza en {x.inicio} (limpieza {ini}-{fin})"
            for ini, fin in r.intervalos_corte:
                # un corte sólo se activa si encuentra a alguien bajando: quien sube en el mismo
                # instante en que se activa subió ANTES (orden de eventos), por eso el intervalo es abierto
                assert not (ini + 1e-9 < x.inicio < fin - 1e-9), f"P{x.id} empieza en {x.inicio} (corte {ini}-{fin})"
        # mirando el vector de estado: cuando alguien sube, la alfombra no estaba en limpieza ni
        # suspendida por corte en la fila anterior, salvo que el evento sea el que levanta esa suspensión
        levanta = {"En limpieza": "Fin limpieza", "Suspendida por corte": "Fin corte 45 min"}
        for prev, fila in zip(r.vector_estado, r.vector_estado[1:]):
            if fila.tiempo_deslizamiento is not None and prev.estado_alfombra in levanta:
                assert fila.evento == levanta[prev.estado_alfombra], \
                    f"fila {fila.fila}: alguien sube con la alfombra «{prev.estado_alfombra}» ({fila.evento})"
        # un solo carril: nadie empieza antes de que termine el anterior
        en_orden = [x for x in r.personas if x.inicio is not None]
        for prev, sig in zip(en_orden, en_orden[1:]):
            assert sig.inicio >= prev.fin - 1e-9, f"P{sig.id} empieza antes de que termine P{prev.id}"
        # cada limpieza empieza en su marca o justo cuando termina alguien de bajar
        fines = {round(x.fin, 9) for x in r.personas if x.fin is not None}
        for ini, _ in r.intervalos_limpieza:
            marca = abs(ini / 240 - round(ini / 240)) < 1e-12
            assert marca or round(ini, 9) in fines, f"limpieza que empieza en {ini} sin motivo"
    return f"{inicios} inicios revisados en {len(SEMILLAS)} semillas"


@control("Tiempo de deslizamiento: Euler h = 0,01 -> 0,76 min; exacto -> 0,7191 min")
def c_deslizamiento():
    t_eu = euler(120, 0.01)[0]
    t_ex = analitico(120)
    t_rk = rk4(120, 0.001)[0]
    assert abs(t_eu - 0.76) < 1e-9, t_eu
    assert round(t_ex, 4) == 0.7191, t_ex
    assert abs(t_rk - t_ex) < 1e-3, t_rk
    assert simular(semilla=SEMILLA_REF, guardar_vector=False).tiempo_deslizamiento == t_eu
    return f"Euler {t_eu:.4f} · exacto {t_ex:.6f} · RK4 (h = 0,001) {t_rk:.4f}"


@control("Sin eventos duplicados y reloj que nunca retrocede")
def c_duplicados():
    for s in SEMILLAS:
        r = simular(semilla=s)
        claves = [(f.evento, round(f.reloj, 9), f.persona_n) for f in r.vector_estado]
        assert len(claves) == len(set(claves)), f"semilla {s}: hay eventos repetidos"
        relojes = [f.reloj for f in r.vector_estado]
        assert all(b >= a for a, b in zip(relojes, relojes[1:])), f"semilla {s}: el reloj retrocede"
        llegadas = [f.persona_n for f in r.vector_estado if f.evento == LLEGADA]
        fines = [f.persona_n for f in r.vector_estado if f.evento == FIN_DESLIZAMIENTO]
        assert len(llegadas) == len(set(llegadas)) == r.personas_llegadas, f"semilla {s}: llegadas repetidas"
        assert len(fines) == len(set(fines)) == r.personas_atendidas, f"semilla {s}: fines repetidos"
        assert r.vector_estado[-1].evento == "Fin simulación"
    return f"{len(SEMILLAS)} semillas revisadas"


@control("Fila Inicio (t = 0) con el RND y el tiempo de la primera llegada; TEL = a + RND·(b − a)")
def c_inicio():
    r = simular(semilla=SEMILLA_REF)
    f0 = r.vector_estado[0]
    p = r.parametros
    assert f0.evento == INICIO and f0.reloj == 0.0
    assert f0.rnd_llegada is not None and f0.tel is not None
    assert math.isclose(f0.tel, p.llegada_min + f0.rnd_llegada * (p.llegada_max - p.llegada_min))
    assert math.isclose(f0.proxima_llegada, 0.0 + f0.tel)
    for f in r.vector_estado:
        if f.evento == LLEGADA:   # el TEL se SUMA al reloj
            assert math.isclose(f.proxima_llegada, f.reloj + f.tel), f.fila
            assert p.llegada_min <= f.tel <= p.llegada_max
    return f"RND {f0.rnd_llegada:.4f} -> TEL {f0.tel:.4f} -> primera llegada {f0.proxima_llegada:.4f} min"


@control("CSV compatible con LibreOffice (BOM, ';' y coma decimal)")
def c_csv():
    datos = csv_libreoffice(vector_dataframe(simular(semilla=SEMILLA_REF)))
    texto = datos.decode("utf-8")
    assert texto.startswith("﻿"), "falta el BOM"
    encabezado, primera = texto[1:].split("\r\n")[:2]
    assert encabezado.split(";")[:3] == ["Fila", "Evento", "Reloj (min)"], encabezado[:60]
    assert ";0,1191;" in primera, primera
    return f"{len(texto.splitlines()) - 1} filas"


@control("Pruebas unitarias (pytest)")
def c_pytest():
    if shutil.which("pytest") is None and subprocess.run([sys.executable, "-m", "pytest", "--version"],
                                                         capture_output=True).returncode != 0:
        return "pytest no está instalado: se omite"
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                       cwd=RAIZ, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-400:]
    return r.stdout.strip().splitlines()[-1]


@control("Prueba de punta a punta con Streamlit AppTest (0 excepciones)")
def c_apptest():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=300)

    def boton(texto):
        coincidencias = [b for b in at.button if b.label == texto]
        assert coincidencias, f"no hay botón «{texto}»"
        return coincidencias[0]

    def sin_excepciones(paso):
        assert not at.exception, f"{paso}: {[e.value for e in at.exception]}"

    at.run()
    sin_excepciones("carga")
    boton("Ejecutar simulación").click().run()
    sin_excepciones("simulación")
    tarjetas = {m.label: m.value for m in at.metric}
    assert tarjetas.get("Cola máxima") == "5 personas", tarjetas
    assert tarjetas.get("Espera máxima en cola") == "14,5597 min", tarjetas
    assert tarjetas.get("Tiempo de deslizamiento") == "0,7600 min", tarjetas
    assert not at.warning, "aviso de desactualizado sin haber cambiado nada"

    boton("Generar muestras").click().run()
    sin_excepciones("muestras")
    assert any("Prueba χ²" in m.value for m in at.markdown), "no aparece la prueba χ²"

    at.number_input(key="semilla").set_value(7).run()
    sin_excepciones("cambio de parámetro")
    assert any("desactualizados" in w.value for w in at.warning), "falta el aviso de resultados desactualizados"
    at.number_input(key="semilla").set_value(SEMILLA_REF).run()
    assert not at.warning, "el aviso sigue con los parámetros originales"

    at.selectbox(key="pagina").set_value(at.selectbox(key="pagina").options[-1]).run()
    sin_excepciones("paginación")
    at.multiselect(key="filtro_eventos").set_value(["Inicio limpieza", "Fin limpieza"]).run()
    sin_excepciones("filtro de eventos")
    at.number_input(key="n_replicas").set_value(30).run()
    boton("Ejecutar réplicas").click().run()
    sin_excepciones("réplicas")

    assert any("personas coinciden" in x.value for x in at.success), "la pestaña Planilla no muestra la comparación"
    boton("Preparar Excel de esta corrida").click().run()
    sin_excepciones("Excel de la corrida")
    at.selectbox(key="persona_formulas").set_value(1).run()
    sin_excepciones("fórmulas de otra persona")

    boton("Probar el generador").click().run()
    sin_excepciones("pruebas del generador")
    at.radio(key="vista_vector").set_value("Tabla interactiva (ordenar y buscar)").run()
    sin_excepciones("vista interactiva")
    at.radio(key="vista_vector").set_value("Agrupada por la teoría").run()
    for generador, semilla in (("Congruencial mixto", 2027), ("Congruencial multiplicativo", 2027)):
        at.selectbox(key="generador").set_value(generador).run()
        at.number_input(key="semilla").set_value(semilla).run()
        boton("Ejecutar simulación").click().run()
        sin_excepciones(generador)
        boton("Probar el generador").click().run()
        sin_excepciones(f"{generador}: pruebas")
    at.selectbox(key="generador").set_value("Python (Mersenne Twister)").run()
    at.number_input(key="semilla").set_value(SEMILLA_REF).run()

    at.selectbox(key="metodo").set_value("Runge-Kutta 4").run()
    boton("Ejecutar simulación").click().run()
    sin_excepciones("RK4")
    tarjetas = {m.label: m.value for m in at.metric}
    assert tarjetas.get("Cola máxima") == "5 personas", tarjetas
    return ("carga, simulación, muestras, aviso de desactualizado, paginación, filtro, vistas del vector, "
            "réplicas, planilla, generadores congruenciales y RK4")


def limpiar_pycache() -> int:
    n = 0
    for d in RAIZ.rglob("__pycache__"):
        if ".git" not in d.parts:
            shutil.rmtree(d, ignore_errors=True)
            n += 1
    for d in (RAIZ / ".pytest_cache",):
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
    return n


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rapido", action="store_true", help="omitir pytest y AppTest")
    a = ap.parse_args(argv)

    print("=" * 70)
    print(" Verificación del proyecto · Alfombra mágica")
    print("=" * 70)
    for c in (c_compilacion, c_determinismo, c_conservacion, c_excel, c_planilla_filas, c_congruencial,
              c_congruencial_simulacion, c_uso_servidor, c_cruzada, c_suspensiones,
              c_deslizamiento, c_duplicados, c_inicio, c_csv):
        c()
    if not a.rapido:
        c_pytest()
        c_apptest()

    borrados = limpiar_pycache()
    fallas = [n for n, ok, _ in resultados if not ok]
    print("-" * 70)
    print(f" {len(resultados) - len(fallas)}/{len(resultados)} controles OK · __pycache__ borrados: {borrados}")
    if fallas:
        print(" FALLARON: " + "; ".join(fallas))
        return 1
    print(" TODO OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

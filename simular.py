#!/usr/bin/env python3
"""Punto de entrada: corre la simulación de la alfombra mágica y genera todos los resultados.

Uso:
    python simular.py                       # corrida principal + 1000 réplicas + gráficos
    python simular.py --semilla 7           # otra corrida
    python simular.py --metodo analitico    # tiempo de deslizamiento exacto
    python simular.py --modo simultaneo     # varias personas pueden bajar a la vez
    python simular.py --replicas 0          # sólo la corrida principal
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))

from alfombra_magica import Parametros, minutos_a_mmss, simular  # noqa: E402
from alfombra_magica.analisis import graficos  # noqa: E402
from alfombra_magica.analisis.montecarlo import replicar  # noqa: E402
from alfombra_magica.analisis.por_persona import resumen_por_persona, simular_por_persona  # noqa: E402
from alfombra_magica.analisis.tablas import vector_a_registros  # noqa: E402
from alfombra_magica.deslizamiento import analitico, euler, rk4  # noqa: E402

RES = RAIZ / "resultados"
GRAF = RES / "graficos"


def _csv(ruta: Path, filas: list[dict]):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--semilla", type=int, default=2026)
    ap.add_argument("--replicas", type=int, default=1000)
    ap.add_argument("--metodo", choices=["euler", "rk4", "analitico"], default="euler")
    ap.add_argument("--h", type=float, default=0.01)
    ap.add_argument("--modo", choices=["un_pasajero", "simultaneo"], default="un_pasajero")
    ap.add_argument("--sin-sensibilidad", action="store_true", help="no correr el análisis de sensibilidad")
    a = ap.parse_args(argv)

    p = Parametros(metodo_integracion=a.metodo, paso_h=a.h, modo=a.modo)
    GRAF.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------- 1. integración
    t_eu, tabla_eu = euler(p.largo_alfombra, p.paso_h)
    t_rk, _ = rk4(p.largo_alfombra, p.paso_h)
    t_ex = analitico(p.largo_alfombra)
    _csv(RES / "integracion_euler.csv", [
        {"i": f.i, "t": round(f.t, 4), "X": f.x, "dX/dt": f.dxdt, "t+h": round(f.t_sig, 4), "X(t+h)": f.x_sig}
        for f in tabla_eu])
    comparacion_int = []
    for h in (0.1, 0.05, 0.01, 0.005, 0.001):
        comparacion_int.append({"h": h, "euler_min": euler(p.largo_alfombra, h)[0],
                                "rk4_min": rk4(p.largo_alfombra, h)[0], "exacto_min": t_ex})
    _csv(RES / "integracion_comparacion.csv", comparacion_int)
    graficos.grafico_integracion(GRAF / "integracion_euler_vs_exacta.png", p.paso_h, p.largo_alfombra)

    # ---------------------------------------------------------------- 2. corrida principal
    r = simular(p, semilla=a.semilla)
    _csv(RES / "vector_estado.csv", [{k: (round(v, 6) if isinstance(v, float) else v) for k, v in fila.items()}
                                     for fila in vector_a_registros(r)])
    _csv(RES / "personas.csv", [
        {"persona": x.id, "llegada": round(x.llegada, 6), "inicio": None if x.inicio is None else round(x.inicio, 6),
         "fin": None if x.fin is None else round(x.fin, 6),
         "espera": None if x.espera is None else round(x.espera, 6)} for x in r.personas])
    (RES / "rnd_corrida_principal.txt").write_text("\n".join(f"{v:.4f}" for v in r.rnds), encoding="utf-8")

    # validación cruzada con la resolución "fila por persona" (la del Excel)
    filas = simular_por_persona(r.rnds, p) if p.modo == "un_pasajero" else None
    validacion = resumen_por_persona(filas, p) if filas else None

    graficos.grafico_cola(GRAF / "cola_40hs.png", r.traza_cola, r.intervalos_limpieza, p.tiempo_fin)
    ini, fin = r.intervalos_limpieza[0]
    pico = max(r.intervalos_limpieza, key=lambda iv: max(
        (q for t, q in r.traza_cola if iv[0] - 1 <= t <= iv[1] + 6), default=0))
    graficos.grafico_cola(GRAF / "cola_zoom_limpieza.png", r.traza_cola, [pico], p.tiempo_fin,
                          ventana=(pico[0] - 8, pico[1] + 8),
                          titulo=f"Detalle de la limpieza que empieza en {pico[0]:.2f} min (franja gris)")

    # ---------------------------------------------------------------- 3. réplicas
    mc = None
    if a.replicas > 0:
        rep = replicar(p, a.replicas)
        mc = rep.tabla()
        _csv(RES / "montecarlo.csv", [{"replica": i + 1, "semilla": i + 1, "cola_maxima": c, "espera_maxima_min": round(e, 6)}
                                      for i, (c, e) in enumerate(zip(rep.colas_maximas, rep.esperas_maximas))])
        graficos.grafico_montecarlo(GRAF / "montecarlo.png", rep.colas_maximas, rep.esperas_maximas)

    # ---------------------------------------------------------------- 4. sensibilidad
    sens = []
    if not a.sin_sensibilidad:
        variantes = [("euler", 0.1), ("euler", 0.01), ("euler", 0.001), ("rk4", 0.01), ("analitico", 0.01)]
        for modo in ("un_pasajero", "simultaneo"):
            for met, h in variantes:
                q = replace(p, metodo_integracion=met, paso_h=h, modo=modo)
                rr = simular(q, semilla=a.semilla, guardar_vector=False)
                mm = replicar(q, 300).tabla()
                sens.append({
                    "modo": modo, "metodo": met, "h": h if met != "analitico" else "-",
                    "t_deslizamiento_min": round(rr.tiempo_deslizamiento, 4),
                    "cola_max_corrida": rr.cola_maxima, "espera_max_corrida_min": round(rr.espera_maxima, 4),
                    "cola_max_moda_300rep": mm["cola_maxima_moda"],
                    "cola_max_absoluta_300rep": mm["cola_maxima_absoluta"],
                    "espera_max_media_300rep": mm["espera_maxima_media_min"],
                    "espera_max_maxima_300rep": mm["espera_maxima_max_observada"],
                })
        _csv(RES / "sensibilidad.csv", sens)

    resumen = {
        "parametros": p.como_dict(),
        "semilla": a.semilla,
        "tiempo_deslizamiento": {"euler_min": t_eu, "rk4_min": t_rk, "exacto_min": t_ex,
                                 "usado_min": r.tiempo_deslizamiento,
                                 "usado_seg": round(r.tiempo_deslizamiento * 60, 3)},
        "corrida_principal": r.resumen(),
        "validacion_fila_por_persona": validacion,
        "replicas": mc,
        "sensibilidad": sens,
    }
    (RES / "resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")

    # ---------------------------------------------------------------- informe en consola
    s = r.resumen()
    print("=" * 66)
    print(" ALFOMBRA MÁGICA - simulación de 40 hs")
    print("=" * 66)
    print(f" Tiempo de deslizamiento ({p.metodo_integracion}, h={p.paso_h}): {r.tiempo_deslizamiento:.4f} min"
          f"  ({r.tiempo_deslizamiento * 60:.1f} s)   [exacto: {t_ex:.4f} min]")
    print(f" Personas llegadas / atendidas : {s['personas_llegadas']} / {s['personas_atendidas']}")
    print(f" Limpiezas realizadas          : {s['limpiezas_realizadas']}   Cortes de 45': {s['cortes_45']}"
          f" (demoraron a alguien: {s['cortes_45_que_demoraron_a_alguien']})")
    print("-" * 66)
    print(f" COLA MÁXIMA                   : {s['cola_maxima']} personas (reloj {s['reloj_cola_maxima_min']:.2f} min)")
    print(f" ESPERA MÁXIMA EN COLA         : {s['espera_maxima_min']:.4f} min = {minutos_a_mmss(r.espera_maxima)}"
          f" (persona {s['persona_espera_maxima']})")
    print("-" * 66)
    if validacion:
        ok = validacion["cola_maxima"] == r.cola_maxima and abs(validacion["espera_maxima"] - r.espera_maxima) < 1e-9
        print(f" Validación fila-por-persona (lógica del Excel): {'OK' if ok else 'DIFERENCIA'}")
    if mc:
        print(f" {mc['replicas']} réplicas -> cola máxima: {mc['cola_maxima_frecuencias']}  |  espera máxima media "
              f"{mc['espera_maxima_media_min']:.3f} min (máx. observada {mc['espera_maxima_max_observada']:.3f})")
    print(f" Resultados en: {RES.relative_to(RAIZ)}/")


if __name__ == "__main__":
    main()

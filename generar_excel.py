#!/usr/bin/env python3
"""Genera excel/alfombra_magica.xlsx (parámetros del enunciado, semilla 2026).

La lógica de la planilla vive en src/alfombra_magica/planilla/generar.py (la app la usa para armar la planilla
de cualquier corrida). Si existe resultados/montecarlo.csv (python simular.py), se agrega la hoja
Montecarlo con esas réplicas.

Los valores de las fórmulas se calculan al abrir la planilla en Excel o LibreOffice. Para guardar
también los valores calculados (los usa la pestaña "Planilla" de la app y verificar_proyecto.py),
abrila y guardala con Excel / LibreOffice.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))
from alfombra_magica import Parametros  # noqa: E402
from alfombra_magica.planilla.generar import construir_planilla  # noqa: E402

SEMILLA = 2026


def main():
    mc = RAIZ / "resultados" / "montecarlo.csv"
    montecarlo = None
    if mc.exists():
        with mc.open(encoding="utf-8") as f:
            montecarlo = [(int(r["semilla"]), int(r["cola_maxima"]), float(r["espera_maxima_min"]))
                          for r in csv.DictReader(f)]
    wb = construir_planilla(Parametros(), SEMILLA, montecarlo)
    destino = RAIZ / "excel" / "alfombra_magica.xlsx"
    destino.parent.mkdir(exist_ok=True)
    wb.save(destino)
    print(f"Planilla generada: {destino.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()

"""Réplicas independientes de 40 hs para estudiar la variabilidad de los resultados."""

from __future__ import annotations

import statistics
from collections import Counter
from dataclasses import dataclass

from .parametros import Parametros
from .simulacion import simular


@dataclass
class ResumenReplicas:
    replicas: int
    colas_maximas: list[int]
    esperas_maximas: list[float]

    def tabla(self) -> dict:
        em = self.esperas_maximas
        n = len(em)
        media = statistics.fmean(em)
        desv = statistics.stdev(em) if n > 1 else 0.0
        return {
            "replicas": n,
            "cola_maxima_frecuencias": dict(sorted(Counter(self.colas_maximas).items())),
            "cola_maxima_moda": Counter(self.colas_maximas).most_common(1)[0][0],
            "cola_maxima_media": round(statistics.fmean(self.colas_maximas), 4),
            "cola_maxima_absoluta": max(self.colas_maximas),
            "espera_maxima_media_min": round(media, 4),
            "espera_maxima_desvio_min": round(desv, 4),
            "espera_maxima_IC95_min": [round(media - 1.96 * desv / n ** 0.5, 4),
                                       round(media + 1.96 * desv / n ** 0.5, 4)],
            "espera_maxima_min_observada": round(min(em), 4),
            "espera_maxima_max_observada": round(max(em), 4),
        }


def replicar(p: Parametros = Parametros(), replicas: int = 1000, semilla_base: int = 1,
             progreso=None) -> ResumenReplicas:
    """Corre `replicas` simulaciones con semillas semilla_base, semilla_base + 1, …

    `progreso(i, total)` (opcional) se llama después de cada réplica.
    """
    colas, esperas = [], []
    for r in range(replicas):
        res = simular(p, semilla=semilla_base + r, guardar_vector=False)
        colas.append(res.cola_maxima)
        esperas.append(res.espera_maxima)
        if progreso is not None:
            progreso(r + 1, replicas)
    return ResumenReplicas(replicas, colas, esperas)

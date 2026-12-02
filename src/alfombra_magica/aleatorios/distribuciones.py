"""Distribuciones: TEL uniforme (transformada inversa), muestras y prueba χ²."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .generador import GeneradorRND


def uniforme(rnd: float, a: float, b: float) -> float:
    """Transformada inversa de la U(a; b):  x = a + RND·(b − a)."""
    return a + rnd * (b - a)


# ---------------------------------------------------------------------- muestras
@dataclass
class PruebaChi2:
    intervalos: list[tuple[float, float]]
    observadas: list[int]
    esperadas: list[float]
    chi2: float
    grados_libertad: int
    chi2_critico: float

    @property
    def acepta(self) -> bool:
        return self.chi2 <= self.chi2_critico


def chi2_critico_95(gl: int) -> float:
    """Valor crítico de χ² con α = 0,05 (aproximación de Wilson-Hilferty, error < 0,5 %)."""
    z = 1.6448536269514722
    k = 2 / (9 * gl)
    return gl * (1 - k + z * math.sqrt(k)) ** 3


def muestras_tel(n: int, a: float, b: float, semilla: int | None = 2026) -> tuple[list[float], list[float]]:
    """Genera n tiempos entre llegadas U(a; b). Devuelve (rnds, tiempos)."""
    gen = GeneradorRND(semilla)
    rnds = [gen.siguiente() for _ in range(n)]
    return rnds, [uniforme(r, a, b) for r in rnds]


def prueba_chi2_uniforme(valores: list[float], a: float, b: float, k: int = 10) -> PruebaChi2:
    """Bondad de ajuste χ² de la muestra contra la U(a; b) con k intervalos iguales."""
    n = len(valores)
    ancho = (b - a) / k
    obs = [0] * k
    for v in valores:
        idx = min(int((v - a) / ancho), k - 1)
        obs[max(idx, 0)] += 1
    esp = [n / k] * k
    chi2 = sum((o - e) ** 2 / e for o, e in zip(obs, esp))
    gl = k - 1  # la uniforme no estima parámetros de la muestra
    lims = [(a + i * ancho, a + (i + 1) * ancho) for i in range(k)]
    return PruebaChi2(lims, obs, esp, chi2, gl, chi2_critico_95(gl))

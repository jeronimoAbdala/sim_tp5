"""Distribuciones: TEL uniforme (transformada inversa), muestras y pruebas χ² y Kolmogorov-Smirnov."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .generador import crear_generador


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


def muestras_rnd(n: int, p, semilla: int | None = 2026) -> list[float]:
    """n RND del generador que piden los parámetros (el mismo que usa la simulación)."""
    gen = crear_generador(p, semilla)
    return [gen.siguiente() for _ in range(n)]


def muestras_tel(n: int, p, semilla: int | None = 2026) -> tuple[list[float], list[float]]:
    """Genera n tiempos entre llegadas U(a; b). Devuelve (rnds, tiempos)."""
    rnds = muestras_rnd(n, p, semilla)
    return rnds, [uniforme(r, p.llegada_min, p.llegada_max) for r in rnds]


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


@dataclass
class PruebaKS:
    d: float
    d_critico: float
    n: int

    @property
    def acepta(self) -> bool:
        return self.d <= self.d_critico


def prueba_ks_uniforme(valores: list[float], a: float = 0.0, b: float = 1.0) -> PruebaKS:
    """Kolmogorov-Smirnov contra la U(a; b): D = máx |F empírica − F teórica|; crítico 1,36/√n (α = 0,05)."""
    xs = sorted(valores)
    n = len(xs)
    d = 0.0
    for i, x in enumerate(xs, start=1):
        f = min(max((x - a) / (b - a), 0.0), 1.0)
        d = max(d, i / n - f, f - (i - 1) / n)
    return PruebaKS(d, 1.36 / math.sqrt(n), n)

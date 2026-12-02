"""Generador congruencial: X(i+1) = (a·X(i) + c) mod m  y  RND = X(i+1) / m."""

from __future__ import annotations

import math
from dataclasses import dataclass

PYTHON = "python"
MIXTO = "congruencial_mixto"
MULTIPLICATIVO = "congruencial_multiplicativo"

# Valores por defecto (Numerical Recipes): a = 1 + 4k, c impar, m = 2^32 -> período completo.
# a·m < 2^53, así la planilla calcula MOD sin perder precisión.
A_DEFECTO = 1664525
C_DEFECTO = 1013904223
M_DEFECTO = 2 ** 32


@dataclass(frozen=True)
class PasoCongruencial:
    i: int
    x: int            # X(i)
    ax_mas_c: int     # a·X(i) + c
    x_sig: int        # X(i+1) = (a·X(i) + c) mod m
    rnd: float        # X(i+1) / m redondeado a 4 decimales


@dataclass(frozen=True)
class Condicion:
    descripcion: str
    cumple: bool


class GeneradorCongruencial:
    def __init__(self, a: int, c: int, m: int, x0: int, decimales: int = 4):
        if m < 2 or a < 1:
            raise ValueError("El generador congruencial necesita m ≥ 2 y a ≥ 1")
        if not 0 <= x0 < m:
            raise ValueError(f"La semilla X0 tiene que estar entre 0 y m − 1 = {m - 1}")
        if c == 0 and x0 == 0:
            raise ValueError("Con c = 0 la semilla X0 no puede ser 0 (el generador quedaría en 0)")
        self.a, self.c, self.m = a, c, m
        self.x = x0
        self.decimales = decimales
        self.i = 0

    def siguiente(self) -> PasoCongruencial:
        ax_mas_c = self.a * self.x + self.c
        x_sig = ax_mas_c % self.m
        escala = 10 ** self.decimales
        rnd = (2 * x_sig * escala + self.m) // (2 * self.m) / escala   # redondeo hacia arriba en .5, como ROUND
        paso = PasoCongruencial(self.i, self.x, ax_mas_c, x_sig, min(rnd, 1 - 1 / escala))
        self.x, self.i = x_sig, self.i + 1
        return paso


# ============================================================================ condiciones
def _factores_primos(n: int) -> set[int]:
    f, d = set(), 2
    while d * d <= n:
        while n % d == 0:
            f.add(d)
            n //= d
        d += 1
    if n > 1:
        f.add(n)
    return f


def _es_potencia_de_2(n: int) -> bool:
    return n > 0 and n & (n - 1) == 0


def condiciones_mixto(a: int, c: int, m: int) -> list[Condicion]:
    """Hull-Dobell: período completo m."""
    conds = [Condicion(f"c y m primos entre sí (mcd({c}; {m}) = {math.gcd(c, m)})", math.gcd(c, m) == 1)]
    for p in sorted(_factores_primos(m)):
        conds.append(Condicion(f"a − 1 divisible por {p} (primo que divide a m)", (a - 1) % p == 0))
    if m % 4 == 0:
        conds.append(Condicion("m múltiplo de 4 → a − 1 divisible por 4 (a = 1 + 4k)", (a - 1) % 4 == 0))
    return conds


def condiciones_multiplicativo(a: int, m: int, x0: int) -> list[Condicion]:
    """m = 2^g, a = 8t ± 3 y X0 impar: período m/4."""
    return [
        Condicion("m = 2^g", _es_potencia_de_2(m)),
        Condicion(f"a = 8t ± 3 (a mod 8 = {a % 8})", a % 8 in (3, 5)),
        Condicion(f"X0 impar (X0 = {x0})", x0 % 2 == 1),
    ]


def periodo_teorico(tipo: str, a: int, c: int, m: int, x0: int) -> int | None:
    if tipo == MIXTO and all(x.cumple for x in condiciones_mixto(a, c, m)):
        return m
    if tipo == MULTIPLICATIVO and all(x.cumple for x in condiciones_multiplicativo(a, m, x0)):
        return m // 4
    return None


def periodo_medido(a: int, c: int, m: int, x0: int, limite: int = 2_000_000) -> int | None:
    """Cuenta pasos hasta que se repite X0 (sólo para m chicos)."""
    x = x0
    for n in range(1, limite + 1):
        x = (a * x + c) % m
        if x == x0:
            return n
    return None

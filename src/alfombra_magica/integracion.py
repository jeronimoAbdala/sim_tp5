"""Integración numérica de la ecuación de velocidad del deslizamiento.

    dX/dt = a·X² + b·X + c        con X(0) = 0,   t = 1 ≡ 1 minuto
    (enunciado: a = 0,6 · b = −0,15 · c = 8)

Se busca el tiempo t en que X alcanza el largo de la alfombra (120 m).

  * Euler (método de la cátedra; es el que replica la planilla Excel).
  * Runge-Kutta de orden 4 (más preciso con el mismo paso).
  * Solución analítica cerrada (para validar los métodos numéricos).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

A = 0.6
B = -0.15
C = 8.0
COEFS = (A, B, C)
MAX_PASOS = 2_000_000


def derivada(x: float, coefs: tuple[float, float, float] = COEFS) -> float:
    a, b, c = coefs
    return a * x * x + b * x + c


@dataclass
class FilaIntegracion:
    i: int
    t: float
    x: float
    dxdt: float
    t_sig: float
    x_sig: float
    k2: float | None = None
    k3: float | None = None
    k4: float | None = None


def _validar(h: float, coefs) -> None:
    if h <= 0:
        raise ValueError("El paso h tiene que ser mayor que 0")
    if derivada(0.0, coefs) <= 0:
        raise ValueError("Con esos coeficientes la persona no arranca a deslizarse (dX/dt ≤ 0 en X = 0)")


def euler(largo: float = 120.0, h: float = 0.01, coefs=COEFS) -> tuple[float, list[FilaIntegracion]]:
    """Integra por Euler hasta que X >= largo. Devuelve (tiempo en minutos, tabla).

    Criterio de corte (el de la cátedra): el tiempo es el primer t_{i+1} con X_{i+1} >= largo.
    """
    _validar(h, coefs)
    tabla: list[FilaIntegracion] = []
    t, x, i = 0.0, 0.0, 0
    while x < largo:
        d = derivada(x, coefs)
        if d <= 0 or i > MAX_PASOS:
            raise ValueError("La persona nunca llega al final de la alfombra con esos coeficientes")
        x_sig = x + h * d
        t_sig = round(t + h, 10)
        tabla.append(FilaIntegracion(i, t, x, d, t_sig, x_sig))
        t, x, i = t_sig, x_sig, i + 1
    return t, tabla


def rk4(largo: float = 120.0, h: float = 0.01, coefs=COEFS) -> tuple[float, list[FilaIntegracion]]:
    """Runge-Kutta 4 con el mismo criterio de corte que Euler."""
    _validar(h, coefs)
    tabla: list[FilaIntegracion] = []
    t, x, i = 0.0, 0.0, 0
    while x < largo:
        k1 = derivada(x, coefs)
        k2 = derivada(x + h / 2 * k1, coefs)
        k3 = derivada(x + h / 2 * k2, coefs)
        k4 = derivada(x + h * k3, coefs)
        if k1 <= 0 or i > MAX_PASOS:
            raise ValueError("La persona nunca llega al final de la alfombra con esos coeficientes")
        x_sig = x + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        t_sig = round(t + h, 10)
        tabla.append(FilaIntegracion(i, t, x, k1, t_sig, x_sig, k2, k3, k4))
        t, x, i = t_sig, x_sig, i + 1
    return t, tabla


def analitico(largo: float = 120.0, coefs=COEFS) -> float:
    """Solución exacta por separación de variables (requiere discriminante b² − 4ac < 0).

    ∫ dX / (aX² + bX + c) = 2/√(4ac − b²) · atan((2aX + b)/√(4ac − b²))
    """
    a, b, c = coefs
    disc = 4 * a * c - b * b
    if a <= 0 or disc <= 0:
        raise ValueError("La fórmula cerrada sólo vale con a > 0 y discriminante negativo")
    raiz = math.sqrt(disc)
    prim = lambda x: (2 / raiz) * math.atan((2 * a * x + b) / raiz)  # noqa: E731
    return prim(largo) - prim(0.0)


def tiempo_deslizamiento(metodo: str = "euler", largo: float = 120.0, h: float = 0.01, coefs=COEFS) -> float:
    if metodo == "euler":
        return euler(largo, h, coefs)[0]
    if metodo == "rk4":
        return rk4(largo, h, coefs)[0]
    if metodo == "analitico":
        return analitico(largo, coefs)
    raise ValueError(f"Método de integración desconocido: {metodo!r}")

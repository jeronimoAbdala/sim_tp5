"""Integración numérica de la ecuación de velocidad del deslizamiento.

    dX/dt = 0,6·X² − 0,15·X + 8          con X(0) = 0,   t = 1 ≡ 1 minuto

Se busca el tiempo t en que X alcanza 120 metros (largo de la alfombra).

Se ofrecen tres formas de obtenerlo:
  * Euler (método visto en la cátedra; es el que replica la planilla Excel).
  * Runge-Kutta de orden 4 (más preciso con el mismo paso).
  * Solución analítica cerrada (para validar los métodos numéricos).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

A = 0.6
B = -0.15
C = 8.0


def derivada(x: float) -> float:
    """dX/dt = 0,6·X² − 0,15·X + 8."""
    return A * x * x + B * x + C


@dataclass
class FilaIntegracion:
    i: int
    t: float
    x: float
    dxdt: float
    t_sig: float
    x_sig: float


def euler(largo: float = 120.0, h: float = 0.01) -> tuple[float, list[FilaIntegracion]]:
    """Integra por Euler hasta que X >= largo.

    Devuelve (tiempo_en_minutos, tabla). El criterio de corte es el de la cátedra:
    el tiempo de deslizamiento es el primer t_{i+1} en que X_{i+1} >= largo.
    """
    tabla: list[FilaIntegracion] = []
    t, x, i = 0.0, 0.0, 0
    while x < largo:
        d = derivada(x)
        x_sig = x + h * d
        t_sig = round(t + h, 10)
        tabla.append(FilaIntegracion(i, t, x, d, t_sig, x_sig))
        t, x, i = t_sig, x_sig, i + 1
    return t, tabla


def rk4(largo: float = 120.0, h: float = 0.01) -> tuple[float, list[FilaIntegracion]]:
    """Runge-Kutta 4 con el mismo criterio de corte que Euler."""
    tabla: list[FilaIntegracion] = []
    t, x, i = 0.0, 0.0, 0
    while x < largo:
        k1 = derivada(x)
        k2 = derivada(x + h / 2 * k1)
        k3 = derivada(x + h / 2 * k2)
        k4 = derivada(x + h * k3)
        x_sig = x + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        t_sig = round(t + h, 10)
        tabla.append(FilaIntegracion(i, t, x, k1, t_sig, x_sig))
        t, x, i = t_sig, x_sig, i + 1
    return t, tabla


def analitico(largo: float = 120.0) -> float:
    """Solución exacta por separación de variables.

    ∫ dX / (aX² + bX + c) con discriminante negativo:
        t = 2/√(4ac − b²) · [atan((2aX + b)/√(4ac − b²))]  evaluado de 0 a largo
    """
    raiz = math.sqrt(4 * A * C - B * B)
    prim = lambda x: (2 / raiz) * math.atan((2 * A * x + B) / raiz)
    return prim(largo) - prim(0.0)


def tiempo_deslizamiento(metodo: str = "euler", largo: float = 120.0, h: float = 0.01) -> float:
    if metodo == "euler":
        return euler(largo, h)[0]
    if metodo == "rk4":
        return rk4(largo, h)[0]
    if metodo == "analitico":
        return analitico(largo)
    raise ValueError(f"Método de integración desconocido: {metodo!r}")

"""Tiempo de deslizamiento: integración de dX/dt = a·X² + b·X + c."""

from .integracion import analitico, euler, rk4, tiempo_deslizamiento

__all__ = ["euler", "rk4", "analitico", "tiempo_deslizamiento"]

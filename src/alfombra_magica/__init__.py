"""Simulación de la alfombra mágica (Ejercicio 230 – Simulación)."""

from .parametros import Parametros
from .integracion import euler, rk4, analitico, tiempo_deslizamiento
from .simulacion import simular, minutos_a_mmss
from .por_persona import simular_por_persona, resumen_por_persona
from .montecarlo import replicar

__all__ = [
    "Parametros", "euler", "rk4", "analitico", "tiempo_deslizamiento",
    "simular", "minutos_a_mmss", "simular_por_persona", "resumen_por_persona", "replicar",
]

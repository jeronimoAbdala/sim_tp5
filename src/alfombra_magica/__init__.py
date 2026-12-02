"""Simulación de la alfombra mágica (Ejercicio 230 – Simulación, UTN FRC)."""

from .parametros import Parametros
from .integracion import euler, rk4, analitico, tiempo_deslizamiento
from .distribuciones import GeneradorRND, uniforme, muestras_tel, prueba_chi2_uniforme
from .modelos import Persona, FilaVector, Metricas
from .motor import Resultado, simular, minutos_a_mmss
from .por_persona import simular_por_persona, resumen_por_persona
from .montecarlo import replicar

__all__ = [
    "Parametros", "euler", "rk4", "analitico", "tiempo_deslizamiento",
    "GeneradorRND", "uniforme", "muestras_tel", "prueba_chi2_uniforme",
    "Persona", "FilaVector", "Metricas", "Resultado", "simular", "minutos_a_mmss",
    "simular_por_persona", "resumen_por_persona", "replicar",
]

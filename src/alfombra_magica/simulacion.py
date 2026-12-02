"""Fachada de compatibilidad: la simulación vive en `motor.py` (agenda con heapq)."""

from .distribuciones import GeneradorRND
from .modelos import Persona as RegistroPersona
from .motor import Resultado, minutos_a_mmss, simular

__all__ = ["simular", "Resultado", "minutos_a_mmss", "GeneradorRND", "RegistroPersona"]

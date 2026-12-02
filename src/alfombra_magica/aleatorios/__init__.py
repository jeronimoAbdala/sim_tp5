"""Números aleatorios y distribuciones."""

from .distribuciones import muestras_tel, prueba_chi2_uniforme, uniforme
from .generador import GeneradorRND

__all__ = ["GeneradorRND", "uniforme", "muestras_tel", "prueba_chi2_uniforme"]

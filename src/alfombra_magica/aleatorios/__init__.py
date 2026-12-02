"""Números aleatorios: de dónde salen (generador.py, congruencial.py) y cómo se usan (distribuciones.py)."""

from .congruencial import MIXTO, MULTIPLICATIVO, PYTHON, GeneradorCongruencial
from .distribuciones import muestras_rnd, muestras_tel, prueba_chi2_uniforme, prueba_ks_uniforme, uniforme
from .generador import GeneradorRND, crear_generador

__all__ = ["GeneradorRND", "GeneradorCongruencial", "crear_generador", "PYTHON", "MIXTO", "MULTIPLICATIVO",
           "uniforme", "muestras_rnd", "muestras_tel", "prueba_chi2_uniforme", "prueba_ks_uniforme"]

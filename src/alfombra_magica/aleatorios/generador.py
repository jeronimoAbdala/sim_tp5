"""De dónde salen los RND: Python (Mersenne Twister) o un generador congruencial."""

from __future__ import annotations

import random

from .congruencial import MIXTO, MULTIPLICATIVO, PYTHON, GeneradorCongruencial, PasoCongruencial


class GeneradorRND:
    """Números pseudoaleatorios U[0,1) redondeados a 4 decimales (como en la cátedra).

    * semilla = 0 o None  -> semilla aleatoria (se guarda en `self.semilla` para poder repetirla).
    * fijos = [...]       -> usa esa lista de RND (por ejemplo, los de la planilla Excel).
    * congruencial        -> usa X(i+1) = (a·X(i) + c) mod m; la semilla es X0.
    """

    def __init__(self, semilla: int | None = None, fijos: list[float] | None = None, decimales: int = 4,
                 congruencial: GeneradorCongruencial | None = None):
        if not semilla:
            semilla = random.SystemRandom().randint(1, 2**31 - 1)
        self.semilla = semilla
        self._rng = random.Random(semilla)
        self._fijos = list(fijos) if fijos is not None else None
        self._decimales = decimales
        self.congruencial = congruencial
        self.usados: list[float] = []
        self.pasos: list[PasoCongruencial] = []   # sólo con el congruencial

    def siguiente(self) -> float:
        if self._fijos is not None:
            if not self._fijos:
                raise RuntimeError("Se agotaron los RND fijos")
            valor = self._fijos.pop(0)
        elif self.congruencial is not None:
            paso = self.congruencial.siguiente()
            self.pasos.append(paso)
            valor = paso.rnd
        else:
            valor = round(self._rng.random(), self._decimales)
            if valor >= 1.0:  # el redondeo podría dar 1.0
                valor = 0.9999
        self.usados.append(valor)
        return valor


def crear_generador(p, semilla: int | None, fijos: list[float] | None = None) -> GeneradorRND:
    """El generador que piden los parámetros (p.generador). Con el congruencial, la semilla es X0."""
    if p.generador == PYTHON:
        return GeneradorRND(semilla, fijos)
    if p.generador not in (MIXTO, MULTIPLICATIVO):
        raise ValueError(f"Generador desconocido: {p.generador!r}")
    c = p.gcl_c if p.generador == MIXTO else 0
    if not semilla:
        semilla = random.SystemRandom().randrange(1, p.gcl_m)
        if p.generador == MULTIPLICATIVO and semilla % 2 == 0:
            semilla += 1
    if p.generador == MULTIPLICATIVO and semilla % 2 == 0:
        raise ValueError("Con el congruencial multiplicativo la semilla X0 tiene que ser impar")
    return GeneradorRND(semilla, fijos, congruencial=GeneradorCongruencial(p.gcl_a, c, p.gcl_m, semilla))

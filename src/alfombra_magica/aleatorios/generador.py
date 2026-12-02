"""Generador de números pseudoaleatorios U[0, 1) con semilla."""

from __future__ import annotations

import random


class GeneradorRND:
    """Números pseudoaleatorios U[0,1) redondeados a 4 decimales (como en la cátedra).

    * semilla = 0 o None  -> semilla aleatoria (se guarda en `self.semilla` para poder repetirla).
    * fijos = [...]       -> usa esa lista de RND (por ejemplo, los de la planilla Excel).
    """

    def __init__(self, semilla: int | None = None, fijos: list[float] | None = None, decimales: int = 4):
        if not semilla:
            semilla = random.SystemRandom().randint(1, 2**31 - 1)
        self.semilla = semilla
        self._rng = random.Random(semilla)
        self._fijos = list(fijos) if fijos is not None else None
        self._decimales = decimales
        self.usados: list[float] = []

    def siguiente(self) -> float:
        if self._fijos is not None:
            if not self._fijos:
                raise RuntimeError("Se agotaron los RND fijos")
            valor = self._fijos.pop(0)
        else:
            valor = round(self._rng.random(), self._decimales)
            if valor >= 1.0:  # el redondeo podría dar 1.0
                valor = 0.9999
        self.usados.append(valor)
        return valor

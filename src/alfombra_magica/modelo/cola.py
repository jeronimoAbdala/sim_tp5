"""Cola FIFO de personas esperando para subir a la alfombra."""

from __future__ import annotations

from collections import deque

from .persona import Persona


class Cola:
    def __init__(self) -> None:
        self._personas: deque[Persona] = deque()

    def entrar(self, persona: Persona) -> None:
        self._personas.append(persona)

    def sacar_primero(self) -> Persona:
        return self._personas.popleft()

    def esta_vacia(self) -> bool:
        return not self._personas

    def __len__(self) -> int:
        return len(self._personas)

    def personas(self) -> list[Persona]:
        return list(self._personas)

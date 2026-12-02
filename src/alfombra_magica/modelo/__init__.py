"""Objetos de la simulación: persona (temporal), alfombra (permanente), cola y contadores."""

from .alfombra import Alfombra
from .cola import Cola
from .contadores import Contadores
from .persona import Persona

__all__ = ["Alfombra", "Cola", "Contadores", "Persona"]

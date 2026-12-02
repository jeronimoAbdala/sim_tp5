"""Objeto permanente: la alfombra (el servidor) y sus suspensiones."""

from __future__ import annotations

from .estados import EN_LIMPIEZA, LIBRE, OCUPADA, SUSPENDIDA_CORTE, SUSPENDIDA_LIMPIEZA
from .persona import Persona


class Alfombra:
    def __init__(self, un_solo_carril: bool = True) -> None:
        self.un_solo_carril = un_solo_carril
        self.bajando: list[Persona] = []
        self.suspendida_por_corte = False
        self.limpieza_pendiente = False
        self.fin_limpieza: float | None = None

    # ------------------------------------------------------------------ consultas
    def esta_vacia(self) -> bool:
        return not self.bajando

    def en_limpieza(self) -> bool:
        return self.fin_limpieza is not None

    def esta_suspendida(self) -> bool:
        return self.suspendida_por_corte or self.limpieza_pendiente or self.en_limpieza()

    def puede_subir_alguien(self) -> bool:
        return not self.esta_suspendida() and (not self.un_solo_carril or self.esta_vacia())

    def proximo_fin(self) -> float | None:
        return min(x.fin for x in self.bajando) if self.bajando else None

    def estado(self) -> str:
        if self.en_limpieza():
            return EN_LIMPIEZA
        if self.limpieza_pendiente:
            return SUSPENDIDA_LIMPIEZA
        if self.suspendida_por_corte:
            return SUSPENDIDA_CORTE
        return OCUPADA if self.bajando else LIBRE

    # ------------------------------------------------------------------ personas
    def subir(self, persona: Persona, reloj: float, tiempo_deslizamiento: float) -> None:
        persona.inicio = reloj
        persona.fin = reloj + tiempo_deslizamiento
        self.bajando.append(persona)

    def bajar(self, persona_id: int) -> Persona:
        persona = next(x for x in self.bajando if x.id == persona_id)
        self.bajando.remove(persona)
        return persona

    # ------------------------------------------------------------------ suspensiones
    def suspender_por_corte(self) -> None:
        self.suspendida_por_corte = True

    def levantar_corte(self) -> None:
        self.suspendida_por_corte = False

    def pedir_limpieza(self) -> None:
        self.limpieza_pendiente = True

    def empezar_limpieza(self, reloj: float, duracion: float) -> float:
        self.limpieza_pendiente = False
        self.fin_limpieza = reloj + duracion
        return self.fin_limpieza

    def terminar_limpieza(self) -> None:
        self.fin_limpieza = None

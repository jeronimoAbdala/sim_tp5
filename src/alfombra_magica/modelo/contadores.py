"""Contadores y acumuladores de la simulación (de acá salen las respuestas)."""

from __future__ import annotations

from dataclasses import dataclass, field

from .persona import Persona


@dataclass
class Contadores:
    llegadas: int = 0
    iniciadas: int = 0           # personas que subieron a la alfombra
    atendidas: int = 0           # personas que terminaron de bajar
    espera_acumulada: float = 0.0
    espera_maxima: float = 0.0
    persona_espera_maxima: int | None = None
    cola_maxima: int = 0
    reloj_cola_maxima: float = 0.0
    area_cola: float = 0.0       # ∫ cola dt, para la cola promedio en el tiempo
    limpiezas: int = 0
    cortes_45: int = 0
    cortes_45_activos: int = 0          # cortes que encontraron a alguien bajando
    cortes_45_que_bloquearon: int = 0   # cortes que demoraron a alguien que podía subir
    esperaron: int = 0                  # personas que subieron con espera > 0
    tiempo_en_sistema_acumulado: float = 0.0   # de las que terminaron de bajar
    tiempo_ocupada: float = 0.0         # tiempo con alguien bajando (uso del servidor)
    tiempo_por_estado: dict[str, float] = field(default_factory=dict)   # estado de la alfombra -> minutos

    @property
    def espera_promedio(self) -> float:
        return self.espera_acumulada / self.iniciadas if self.iniciadas else 0.0

    @property
    def espera_promedio_de_los_que_esperaron(self) -> float:
        return self.espera_acumulada / self.esperaron if self.esperaron else 0.0

    @property
    def porcentaje_esperaron(self) -> float:
        return self.esperaron / self.iniciadas if self.iniciadas else 0.0

    @property
    def tiempo_promedio_en_sistema(self) -> float:
        return self.tiempo_en_sistema_acumulado / self.atendidas if self.atendidas else 0.0

    def contar_llegada(self) -> None:
        self.llegadas += 1

    def contar_inicio(self, persona: Persona) -> None:
        """Al subir: se acumula la espera y se actualiza la espera máxima."""
        espera = persona.inicio - persona.llegada
        self.espera_acumulada += espera
        self.iniciadas += 1
        if espera > 1e-9:
            self.esperaron += 1
        if espera > self.espera_maxima + 1e-12:
            self.espera_maxima = espera
            self.persona_espera_maxima = persona.id

    def contar_fin(self, persona: Persona) -> None:
        self.atendidas += 1
        self.tiempo_en_sistema_acumulado += persona.fin - persona.llegada

    def acumular_area_cola(self, largo_cola: int, intervalo: float) -> None:
        self.area_cola += largo_cola * intervalo

    def acumular_tiempo_alfombra(self, estado: str, alguien_bajando: bool, intervalo: float) -> None:
        """Uso del servidor: cuánto tiempo estuvo la alfombra en cada estado y con alguien bajando."""
        self.tiempo_por_estado[estado] = self.tiempo_por_estado.get(estado, 0.0) + intervalo
        if alguien_bajando:
            self.tiempo_ocupada += intervalo

    def actualizar_cola_maxima(self, largo_cola: int, reloj: float) -> None:
        if largo_cola > self.cola_maxima:
            self.cola_maxima = largo_cola
            self.reloj_cola_maxima = reloj

    def contar_limpieza(self) -> None:
        self.limpiezas += 1

    def contar_corte(self, alguien_bajando: bool) -> None:
        self.cortes_45 += 1
        if alguien_bajando:
            self.cortes_45_activos += 1

    def contar_corte_que_bloqueo(self) -> None:
        self.cortes_45_que_bloquearon += 1

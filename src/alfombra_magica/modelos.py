"""Clases del modelo: objetos temporales (Persona), filas del vector de estado y métricas."""

from __future__ import annotations

from dataclasses import dataclass, field

# ---------------------------------------------------------------- nombres de eventos
INICIO = "Inicio"
LLEGADA = "Llegada persona"
FIN_DESLIZAMIENTO = "Fin deslizamiento"
CORTE_45 = "Corte 45 min"
FIN_CORTE_45 = "Fin corte 45 min"
SUSPENSION_LIMPIEZA = "Suspensión limpieza"
INICIO_LIMPIEZA = "Inicio limpieza"
FIN_LIMPIEZA = "Fin limpieza"
FIN_SIMULACION = "Fin simulación"

# Orden de procesamiento cuando dos eventos caen en el mismo instante (menor = primero).
PRIORIDAD = {
    FIN_LIMPIEZA: 0,
    FIN_DESLIZAMIENTO: 1,
    INICIO_LIMPIEZA: 2,
    FIN_CORTE_45: 3,
    SUSPENSION_LIMPIEZA: 4,
    CORTE_45: 5,
    LLEGADA: 6,
    FIN_SIMULACION: 7,
}

# ---------------------------------------------------------------- estados
LIBRE = "Libre"
OCUPADA = "Ocupada"
SUSPENDIDA_CORTE = "Suspendida por corte"
SUSPENDIDA_LIMPIEZA = "Suspendida (espera vaciado para limpiar)"
EN_LIMPIEZA = "En limpieza"

P_EN_COLA = "En cola"
P_BAJANDO = "Bajando"
P_FINALIZO = "Finalizó"


@dataclass
class Persona:
    """Objeto temporal: una persona que llega a deslizarse."""
    id: int
    llegada: float
    inicio: float | None = None
    fin: float | None = None

    def estado(self, reloj: float) -> str:
        if self.inicio is None or self.inicio > reloj + 1e-12:
            return P_EN_COLA
        if self.fin is not None and self.fin <= reloj + 1e-12:
            return P_FINALIZO
        return P_BAJANDO

    @property
    def espera(self) -> float | None:
        return None if self.inicio is None else self.inicio - self.llegada

    def espera_hasta(self, reloj: float) -> float:
        """Espera en cola acumulada hasta `reloj` (si todavía no subió, sigue sumando)."""
        return (self.inicio if self.inicio is not None and self.inicio <= reloj else reloj) - self.llegada

    def foto(self, reloj: float) -> dict:
        return {
            "Nº": self.id,
            "Estado": self.estado(reloj),
            "Hora de llegada (min)": self.llegada,
            "Tiempo en el sistema (min)": (min(self.fin, reloj) if self.fin is not None else reloj) - self.llegada,
            "Espera acumulada (min)": self.espera_hasta(reloj),
        }


@dataclass
class FilaVector:
    """Una fila del vector de estado (una por evento)."""
    fila: int
    evento: str
    reloj: float
    detalle: str
    # llegada
    rnd_llegada: float | None
    tel: float | None
    proxima_llegada: float
    # deslizamiento
    tiempo_deslizamiento: float | None
    fin_deslizamiento: float | None
    # suspensiones
    proximo_corte: float
    proxima_limpieza: float
    fin_limpieza: float | None
    # alfombra
    estado_alfombra: str
    cola: int
    # acumuladores
    atendidas: int
    espera_acumulada: float
    cola_maxima: int
    espera_maxima: float
    # persona del evento
    persona_n: int | None
    persona_estado: str | None
    persona_llegada: float | None
    persona_tiempo_sistema: float | None
    persona_espera: float | None
    # objetos temporales presentes en el sistema en este instante
    personas_en_sistema: list[dict] = field(default_factory=list, repr=False)


@dataclass
class Metricas:
    cola_maxima: int = 0
    reloj_cola_maxima: float = 0.0
    espera_maxima: float = 0.0
    persona_espera_maxima: int | None = None
    espera_acumulada: float = 0.0
    iniciadas: int = 0           # personas que subieron a la alfombra
    atendidas: int = 0           # personas que terminaron de bajar
    llegadas: int = 0
    limpiezas: int = 0
    cortes_45: int = 0
    cortes_45_activos: int = 0   # cortes que encontraron a alguien bajando
    cortes_45_que_bloquearon: int = 0  # cortes que demoraron a alguien que podía bajar
    area_cola: float = 0.0       # ∫ cola dt (para la cola promedio en el tiempo)

    @property
    def espera_promedio(self) -> float:
        return self.espera_acumulada / self.iniciadas if self.iniciadas else 0.0

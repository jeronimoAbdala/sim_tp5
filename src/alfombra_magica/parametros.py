"""Parámetros del modelo. Todas las unidades de tiempo están en MINUTOS."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Parametros:
    # --- Llegadas: cada 3' ± 5" (distribución uniforme) ---
    llegada_media: float = 3.0           # minutos
    llegada_desvio: float = 5.0 / 60.0   # 5 segundos expresados en minutos

    # --- Suspensiones ---
    periodo_corte: float = 45.0          # cada 45' se suspenden las tiradas
    periodo_limpieza: float = 240.0      # cada 4 hs se suspenden para limpiar
    duracion_limpieza: float = 15.0      # la limpieza dura 15'

    # --- Deslizamiento: dX/dt = coef_a·X² + coef_b·X + coef_c ---
    largo_alfombra: float = 120.0        # metros
    coef_a: float = 0.6
    coef_b: float = -0.15
    coef_c: float = 8.0
    metodo_integracion: str = "euler"    # "euler" | "rk4" | "analitico"
    paso_h: float = 0.01                 # paso de integración (t = 1 ≡ 1 minuto)

    # --- Números aleatorios: "python" | "congruencial_mixto" | "congruencial_multiplicativo" ---
    generador: str = "python"
    gcl_a: int = 1664525          # X(i+1) = (a·X(i) + c) mod m
    gcl_c: int = 1013904223
    gcl_m: int = 2 ** 32

    # --- Horizonte ---
    tiempo_fin: float = 40 * 60.0        # 40 horas = 2400 minutos

    # --- Interpretación de la alfombra ---
    # "un_pasajero": baja una persona por vez (servidor único) -> MODELO PRINCIPAL
    # "simultaneo" : pueden bajar varias personas a la vez -> sólo análisis de sensibilidad
    modo: str = "un_pasajero"

    @property
    def llegada_min(self) -> float:
        return self.llegada_media - self.llegada_desvio

    @property
    def llegada_max(self) -> float:
        return self.llegada_media + self.llegada_desvio

    @property
    def coeficientes(self) -> tuple[float, float, float]:
        return (self.coef_a, self.coef_b, self.coef_c)

    def como_dict(self) -> dict:
        d = asdict(self)
        d["llegada_min"] = self.llegada_min
        d["llegada_max"] = self.llegada_max
        return d

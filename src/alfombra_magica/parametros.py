"""Parámetros del modelo. Todas las unidades de tiempo están en MINUTOS."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict


@dataclass(frozen=True)
class Parametros:
    # --- Llegadas: cada 3' ± 5" (distribución uniforme) ---
    llegada_media: float = 3.0           # minutos
    llegada_desvio: float = 5.0 / 60.0   # 5 segundos expresados en minutos

    # --- Suspensiones ---
    periodo_corte: float = 45.0          # cada 45' se suspenden las tiradas
    periodo_limpieza: float = 240.0      # cada 4 hs se suspenden para limpiar
    duracion_limpieza: float = 15.0      # la limpieza dura 15'

    # --- Deslizamiento ---
    largo_alfombra: float = 120.0        # metros
    metodo_integracion: str = "euler"    # "euler" | "rk4" | "analitico"
    paso_h: float = 0.01                 # paso de integración (t = 1 ≡ 1 minuto)

    # --- Horizonte ---
    tiempo_fin: float = 40 * 60.0        # 40 horas = 2400 minutos

    # --- Interpretación de la alfombra ---
    # "un_pasajero": baja una persona por vez (servidor único) -> MODELO PRINCIPAL
    # "simultaneo" : pueden bajar varias personas a la vez (las tiradas sólo se
    #                frenan durante las suspensiones) -> ANÁLISIS DE SENSIBILIDAD
    modo: str = "un_pasajero"

    @property
    def llegada_min(self) -> float:
        return self.llegada_media - self.llegada_desvio

    @property
    def llegada_max(self) -> float:
        return self.llegada_media + self.llegada_desvio

    def como_dict(self) -> dict:
        d = asdict(self)
        d["llegada_min"] = self.llegada_min
        d["llegada_max"] = self.llegada_max
        return d

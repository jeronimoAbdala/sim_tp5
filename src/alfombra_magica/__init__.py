"""Simulación de la alfombra mágica (Ejercicio 230 – Simulación, UTN FRC).

Mapa del paquete (ver docs/ARQUITECTURA.md):
    parametros.py   datos del problema
    aleatorios/     RND y distribuciones
    deslizamiento/  Euler, RK4 y solución exacta
    modelo/         persona, cola, alfombra (servidor), contadores, eventos y estados
    motor/          agenda (heapq), qué hace cada evento, vector de estado y bucle principal
    analisis/       réplicas, fila por persona, tablas y gráficos
    planilla/       generar el Excel y compararlo con la simulación
"""

from .motor import Resultado, minutos_a_mmss, simular
from .parametros import Parametros

__all__ = ["Parametros", "simular", "Resultado", "minutos_a_mmss"]

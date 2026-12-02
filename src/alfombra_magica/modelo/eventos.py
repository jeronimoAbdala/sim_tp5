"""Nombres de los eventos y orden de procesamiento cuando caen en el mismo instante."""

INICIO = "Inicio"
LLEGADA = "Llegada persona"
FIN_DESLIZAMIENTO = "Fin deslizamiento"
CORTE_45 = "Corte 45 min"
FIN_CORTE_45 = "Fin corte 45 min"
SUSPENSION_LIMPIEZA = "Suspensión limpieza"
INICIO_LIMPIEZA = "Inicio limpieza"
FIN_LIMPIEZA = "Fin limpieza"
FIN_SIMULACION = "Fin simulación"

# Menor número = se procesa primero.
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

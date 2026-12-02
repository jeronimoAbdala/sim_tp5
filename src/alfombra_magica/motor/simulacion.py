"""Bucle principal de la simulación por eventos."""

from __future__ import annotations

from ..aleatorios.generador import crear_generador
from ..deslizamiento.integracion import tiempo_deslizamiento
from ..modelo import Alfombra
from ..modelo.eventos import FIN_SIMULACION, INICIO
from ..parametros import Parametros
from .estado import EstadoSimulacion
from .eventos import QUE_HACER, inicio
from .resultado import Resultado
from .vector_estado import armar_fila


def simular(p: Parametros = Parametros(), semilla: int | None = 2026,
            rnds_fijos: list[float] | None = None, guardar_vector: bool = True) -> Resultado:
    """Corre todo el horizonte. semilla = 0 o None -> aleatoria (queda en Resultado.semilla)."""
    est = EstadoSimulacion(
        p=p,
        rnd=crear_generador(p, semilla, rnds_fijos),
        tiempo_deslizamiento=tiempo_deslizamiento(p.metodo_integracion, p.largo_alfombra, p.paso_h, p.coeficientes),
        alfombra=Alfombra(un_solo_carril=p.modo != "simultaneo"),
    )

    efecto = inicio(est)
    if guardar_vector:
        est.vector.append(armar_fila(est, INICIO, efecto))

    while est.agenda:
        evento = est.agenda.proximo()
        if evento.tiempo > p.tiempo_fin + 1e-9:
            break
        transcurrido = evento.tiempo - est.reloj
        est.contadores.acumular_area_cola(len(est.cola), transcurrido)
        est.contadores.acumular_tiempo_alfombra(est.alfombra.estado(), not est.alfombra.esta_vacia(), transcurrido)
        est.reloj = evento.tiempo

        efecto = QUE_HACER[evento.nombre](est, evento)

        est.contadores.actualizar_cola_maxima(len(est.cola), est.reloj)
        est.traza_cola.append((est.reloj, len(est.cola)))
        if guardar_vector:
            est.vector.append(armar_fila(est, evento.nombre, efecto))
        if evento.nombre == FIN_SIMULACION:
            break

    resto = p.tiempo_fin - est.reloj
    est.contadores.acumular_area_cola(len(est.cola), resto)
    est.contadores.acumular_tiempo_alfombra(est.alfombra.estado(), not est.alfombra.esta_vacia(), resto)
    en_cola = est.cola.personas()
    return Resultado(
        parametros=p,
        semilla=est.rnd.semilla,
        tiempo_deslizamiento=est.tiempo_deslizamiento,
        contadores=est.contadores,
        personas=est.personas,
        vector_estado=est.vector,
        traza_cola=est.traza_cola,
        rnds=est.rnd.usados,
        pasos_rnd=est.rnd.pasos,
        intervalos_limpieza=est.intervalos_limpieza,
        intervalos_corte=est.intervalos_corte,
        en_cola_al_final=len(en_cola),
        en_alfombra_al_final=len(est.alfombra.bajando),
        espera_max_parcial_al_final=max((p.tiempo_fin - x.llegada for x in en_cola), default=0.0),
        eventos_procesados=est.agenda.agendados,
    )

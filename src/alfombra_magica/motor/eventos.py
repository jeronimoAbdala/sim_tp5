"""Qué hace cada evento. Una función por evento; todas reciben el estado y devuelven un Efecto."""

from __future__ import annotations

from ..aleatorios.distribuciones import uniforme
from ..modelo.eventos import (
    CORTE_45, FIN_CORTE_45, FIN_DESLIZAMIENTO, FIN_LIMPIEZA, FIN_SIMULACION, INICIO_LIMPIEZA,
    LLEGADA, SUSPENSION_LIMPIEZA,
)
from ..modelo.persona import Persona
from .agenda import EventoAgendado
from .estado import EstadoSimulacion
from .vector_estado import Efecto


# ============================================================================ auxiliares
def generar_proxima_llegada(est: EstadoSimulacion) -> tuple[float, float]:
    """RND -> TEL = a + RND·(b − a) -> próxima llegada = reloj + TEL."""
    rnd = est.rnd.siguiente()
    tel = uniforme(rnd, est.p.llegada_min, est.p.llegada_max)
    est.proxima_llegada = est.reloj + tel
    est.agenda.agendar(est.proxima_llegada, LLEGADA)
    return rnd, tel


def subir_siguientes(est: EstadoSimulacion) -> list[Persona]:
    """Mientras la alfombra lo permita, sube el primero de la cola (FIFO)."""
    subieron = []
    while not est.cola.esta_vacia() and est.alfombra.puede_subir_alguien():
        persona = est.cola.sacar_primero()
        est.alfombra.subir(persona, est.reloj, est.tiempo_deslizamiento)
        est.agenda.agendar(persona.fin, FIN_DESLIZAMIENTO, persona.id)
        est.contadores.contar_inicio(persona)
        subieron.append(persona)
    return subieron


def describir(subieron: list[Persona]) -> str:
    return "; ".join(f"P{x.id} sube a la alfombra (esperó {x.espera:.4f} min)" for x in subieron)


# ============================================================================ eventos
def inicio(est: EstadoSimulacion) -> Efecto:
    est.proximo_corte = est.p.periodo_corte
    est.proxima_limpieza = est.p.periodo_limpieza
    rnd, tel = generar_proxima_llegada(est)
    est.agenda.agendar(est.proximo_corte, CORTE_45)
    est.agenda.agendar(est.proxima_limpieza, SUSPENSION_LIMPIEZA)
    est.agenda.agendar(est.p.tiempo_fin, FIN_SIMULACION)
    return Efecto(f"Se genera la primera llegada: 0 + {tel:.4f} = {est.proxima_llegada:.4f} min", rnd, tel)


def llegada_persona(est: EstadoSimulacion, ev: EventoAgendado) -> Efecto:
    persona = Persona(id=len(est.personas) + 1, llegada=est.reloj)
    est.personas.append(persona)
    est.contadores.contar_llegada()
    est.cola.entrar(persona)
    rnd, tel = generar_proxima_llegada(est)
    subieron = subir_siguientes(est)

    if persona.inicio is not None:
        detalle = f"Llega P{persona.id} y sube enseguida"
    else:
        detalle = f"Llega P{persona.id} y hace cola ({est.alfombra.estado().lower()})"
        alfombra = est.alfombra
        solo_por_el_corte = (alfombra.suspendida_por_corte and not alfombra.limpieza_pendiente
                             and not alfombra.en_limpieza()
                             and (not alfombra.un_solo_carril or alfombra.esta_vacia()))
        if solo_por_el_corte and not est.corte_actual_ya_bloqueo:
            est.corte_actual_ya_bloqueo = True
            est.contadores.contar_corte_que_bloqueo()
    detalle += f". Próxima llegada: {est.reloj:.4f} + {tel:.4f} = {est.proxima_llegada:.4f}"
    return Efecto(detalle, rnd, tel, persona, subieron)


def fin_deslizamiento(est: EstadoSimulacion, ev: EventoAgendado) -> Efecto:
    persona = est.alfombra.bajar(ev.persona_id)
    est.contadores.contar_fin(persona)
    detalle = f"P{persona.id} termina de bajar"
    if est.alfombra.esta_vacia():
        if est.alfombra.limpieza_pendiente:
            est.agenda.agendar(est.reloj, INICIO_LIMPIEZA)
            detalle += "; la alfombra queda vacía y puede empezar la limpieza"
        if est.alfombra.suspendida_por_corte:
            est.agenda.agendar(est.reloj, FIN_CORTE_45)
            detalle += "; nadie baja: se levanta el corte de 45 min"
    subieron = subir_siguientes(est)
    if subieron:
        detalle += "; " + describir(subieron)
    return Efecto(detalle, persona=persona, subieron=subieron)


def corte_45(est: EstadoSimulacion, ev: EventoAgendado) -> Efecto:
    alguien_bajando = not est.alfombra.esta_vacia()
    est.contadores.contar_corte(alguien_bajando)
    est.proximo_corte = est.reloj + est.p.periodo_corte
    est.agenda.agendar(est.proximo_corte, CORTE_45)
    if alguien_bajando:
        est.alfombra.suspender_por_corte()
        est.corte_actual_ya_bloqueo = False
        est.inicio_corte = est.reloj
        return Efecto("Se suspenden las tiradas hasta que nadie esté bajando")
    return Efecto("Nadie está bajando: el corte no tiene efecto")


def fin_corte_45(est: EstadoSimulacion, ev: EventoAgendado) -> Efecto:
    est.alfombra.levantar_corte()
    est.intervalos_corte.append((est.inicio_corte, est.reloj))
    subieron = subir_siguientes(est)
    detalle = "Se reanudan las tiradas" + ("; " + describir(subieron) if subieron else "")
    return Efecto(detalle, persona=subieron[0] if subieron else None, subieron=subieron)


def suspension_limpieza(est: EstadoSimulacion, ev: EventoAgendado) -> Efecto:
    est.proxima_limpieza = est.reloj + est.p.periodo_limpieza
    est.agenda.agendar(est.proxima_limpieza, SUSPENSION_LIMPIEZA)
    alfombra = est.alfombra
    if alfombra.en_limpieza() or alfombra.limpieza_pendiente:
        return Efecto("Ya hay una limpieza en curso o pendiente")
    alfombra.pedir_limpieza()
    if not alfombra.esta_vacia():
        return Efecto("Se suspenden las tiradas; la limpieza empieza cuando termine de bajar quien está en la alfombra")
    est.agenda.agendar(est.reloj, INICIO_LIMPIEZA)
    return Efecto("Se suspenden las tiradas; nadie baja, la limpieza empieza ya")


def inicio_limpieza(est: EstadoSimulacion, ev: EventoAgendado) -> Efecto:
    fin = est.alfombra.empezar_limpieza(est.reloj, est.p.duracion_limpieza)
    est.agenda.agendar(fin, FIN_LIMPIEZA)
    est.contadores.contar_limpieza()
    est.intervalos_limpieza.append((est.reloj, fin))
    return Efecto(f"Empieza la limpieza: termina en {est.reloj:.4f} + {est.p.duracion_limpieza:g} = {fin:.4f}")


def fin_limpieza(est: EstadoSimulacion, ev: EventoAgendado) -> Efecto:
    est.alfombra.terminar_limpieza()
    subieron = subir_siguientes(est)
    detalle = "Termina la limpieza; se reanudan las tiradas" + ("; " + describir(subieron) if subieron else "")
    return Efecto(detalle, persona=subieron[0] if subieron else None, subieron=subieron)


def fin_simulacion(est: EstadoSimulacion, ev: EventoAgendado) -> Efecto:
    return Efecto(f"Fin de la simulación ({est.p.tiempo_fin:g} min)")


QUE_HACER = {
    LLEGADA: llegada_persona,
    FIN_DESLIZAMIENTO: fin_deslizamiento,
    CORTE_45: corte_45,
    FIN_CORTE_45: fin_corte_45,
    SUSPENSION_LIMPIEZA: suspension_limpieza,
    INICIO_LIMPIEZA: inicio_limpieza,
    FIN_LIMPIEZA: fin_limpieza,
    FIN_SIMULACION: fin_simulacion,
}

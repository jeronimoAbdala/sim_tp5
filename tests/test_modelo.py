"""Pruebas automáticas del modelo. Ejecutar con:  python -m pytest -q"""

import math
import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from alfombra_magica import Parametros, simular  # noqa: E402
from alfombra_magica.analisis.por_persona import resumen_por_persona, simular_por_persona  # noqa: E402
from alfombra_magica.deslizamiento.integracion import analitico, derivada, euler, rk4  # noqa: E402

P = Parametros()


# ----------------------------------------------------------------------- integración
def test_derivada_siempre_positiva():
    # discriminante 0,15² − 4·0,6·8 < 0  ->  la velocidad nunca se anula
    assert 0.15 ** 2 - 4 * 0.6 * 8 < 0
    assert all(derivada(x / 10) > 0 for x in range(0, 2000))


def test_analitico_contra_integral_numerica():
    n = 200_000
    h = 120 / n
    integral = sum(h / derivada((k + 0.5) * h) for k in range(n))  # regla del punto medio
    assert analitico() == pytest.approx(integral, rel=1e-6)


def test_euler_converge_a_la_exacta():
    exacta = analitico()
    errores = [abs(euler(h=h)[0] - exacta) for h in (0.01, 0.001)]
    assert errores[1] < errores[0]
    assert euler(h=0.01)[0] == pytest.approx(0.76, abs=1e-9)
    assert rk4(h=0.001)[0] == pytest.approx(exacta, abs=1e-3)


# ----------------------------------------------------------------------- simulación
@pytest.fixture(scope="module")
def corrida():
    return simular(P, semilla=2026)


def test_resultado_corrida_principal(corrida):
    assert corrida.cola_maxima == 5
    assert corrida.espera_maxima == pytest.approx(14.5597, abs=1e-4)
    assert corrida.limpiezas_realizadas == 10


def test_invariantes(corrida):
    for per in corrida.personas:
        assert per.inicio >= per.llegada - 1e-12
        assert per.fin == pytest.approx(per.inicio + corrida.tiempo_deslizamiento)
    # baja una persona por vez
    for a, b in zip(corrida.personas, corrida.personas[1:]):
        assert b.inicio >= a.fin - 1e-9
    # nadie empieza a bajar durante una limpieza
    for ini, fin in corrida.intervalos_limpieza:
        assert not any(ini - 1e-9 < per.inicio < fin - 1e-9 for per in corrida.personas)
        # la limpieza empieza en la marca de 4 hs o cuando termina de bajar quien estaba
        marca = round(ini / 240) * 240 if abs(ini - round(ini / 240) * 240) < 1e-9 else None
        assert marca is not None or any(abs(per.fin - ini) < 1e-9 for per in corrida.personas)


def test_corte_45_no_bloquea_en_modo_un_pasajero(corrida):
    assert corrida.cortes_45 == 53
    assert corrida.cortes_45_que_bloquearon == 0


def test_validacion_cruzada_con_logica_excel():
    for semilla in range(1, 41):
        r = simular(P, semilla=semilla, guardar_vector=False)
        filas = simular_por_persona(r.rnds, P)
        res = resumen_por_persona(filas, P)
        assert res["cola_maxima"] == r.cola_maxima
        assert res["espera_maxima"] == pytest.approx(r.espera_maxima, abs=1e-9)
        for per, fila in zip(r.personas, filas):
            assert per.inicio == pytest.approx(fila.inicio, abs=1e-9)


def test_cotas_teoricas():
    # La espera máxima nunca supera 15' y la cola máxima nunca supera 6 personas
    for semilla in range(100, 160):
        r = simular(P, semilla=semilla, guardar_vector=False)
        assert r.espera_maxima < 15.0 + 1e-9
        assert r.cola_maxima in (5, 6)


def test_modo_simultaneo_da_mismas_cotas():
    q = replace(P, modo="simultaneo")
    r = simular(q, semilla=2026)
    assert r.cola_maxima == 5
    assert r.espera_maxima == pytest.approx(14.5597, abs=1e-4)


def test_rnds_fijos_reproducen_la_corrida(corrida):
    r2 = simular(P, rnds_fijos=corrida.rnds)
    assert r2.cola_maxima == corrida.cola_maxima
    assert r2.espera_maxima == corrida.espera_maxima


# ----------------------------------------------------------------------- generador congruencial
def test_congruencial_mixto_periodo_completo():
    from alfombra_magica.aleatorios.congruencial import periodo_medido
    assert periodo_medido(21, 7, 64, 1) == 64


def test_congruencial_multiplicativo_periodo_m_sobre_4():
    from alfombra_magica.aleatorios.congruencial import periodo_medido
    assert periodo_medido(13, 0, 64, 1) == 16


def test_simulacion_con_congruencial_es_reproducible():
    p = replace(P, generador="congruencial_mixto")
    a, b = simular(p, semilla=2027), simular(p, semilla=2027)
    assert a.resumen() == b.resumen()
    assert a.pasos_rnd[0].x_sig == (1664525 * 2027 + 1013904223) % 2**32


def test_estados_de_la_alfombra_suman_el_horizonte(corrida):
    assert sum(corrida.contadores.tiempo_por_estado.values()) == pytest.approx(P.tiempo_fin)
    assert corrida.ocupacion == pytest.approx(799 * 0.76 / 2400)

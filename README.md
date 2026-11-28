# Alfombra mágica – Simulación (Ejercicio 230)

Resolución completa del ejercicio de Simulación de la alfombra mágica: **programa en Python**
(simulación por eventos discretos + integración numérica), **planilla Excel con fórmulas** y
**documentación explicada paso a paso**.

> Personas llegan cada 3' ± 5" (uniforme) a deslizarse por una alfombra de 120 m. Cada 45' se
> suspenden las tiradas hasta que no haya nadie bajando; cada 4 hs se limpia durante 15' desde que
> deja de haber gente bajando. La velocidad es **dX/dt = 0,6·X² − 0,15·X + 8** (t = 1 ≡ 1 min).
> **¿Cuál es la cola máxima al cabo de 40 hs y la espera máxima en cola?**

## Respuesta

| | Corrida de referencia (semilla 2026) | 1000 réplicas de 40 hs |
|---|---|---|
| Tiempo de deslizamiento | 0,76 min = 45,6 s (Euler, h = 0,01) · exacto 0,7191 min | – |
| **Cola máxima** | **5 personas** (a los 252,28 min) | 5 en el 82,7 % · 6 en el 17,3 % · nunca > 6 |
| **Espera máxima en cola** | **14,5597 min ≈ 14' 33,6"** | media 14,60 min · siempre < 15 min |

La cola sólo se forma durante las limpiezas de 4 hs; el corte de cada 45' no llega a demorar a
nadie. La explicación completa (supuestos, modelo, vector de estado, análisis teórico, validación
y cómo se resolvió) está en **[docs/SOLUCION.md](docs/SOLUCION.md)**.

![Cola durante 40 hs](resultados/graficos/cola_40hs.png)

## Contenido del repositorio

```
├── README.md
├── docs/SOLUCION.md              ← explicación detallada de la solución
├── enunciado/                    ← enunciado original (PDF + imagen)
├── src/alfombra_magica/          ← paquete Python
│   ├── parametros.py             datos del problema
│   ├── integracion.py            Euler, Runge-Kutta 4 y solución exacta
│   ├── simulacion.py             simulación por eventos (vector de estado)
│   ├── por_persona.py            resolución fila-por-persona (misma lógica que el Excel)
│   ├── montecarlo.py             réplicas independientes
│   └── graficos.py               gráficos
├── simular.py                    ← corre todo y genera resultados/
├── generar_excel.py              ← construye excel/alfombra_magica.xlsx
├── excel/alfombra_magica.xlsx    ← solución en Excel (fórmulas vivas)
├── resultados/                   ← CSV, JSON y gráficos generados
└── tests/test_modelo.py          ← pruebas automáticas (pytest)
```

## Cómo ejecutarlo

Requiere Python 3.10 o superior.

```bash
pip install -r requirements.txt

python simular.py                    # corrida principal + 1000 réplicas + sensibilidad + gráficos
python simular.py --semilla 7        # otra corrida
python simular.py --metodo analitico # usar el tiempo de deslizamiento exacto
python simular.py --modo simultaneo  # permitir que bajen varias personas a la vez
python simular.py --replicas 0 --sin-sensibilidad   # sólo la corrida principal (rápido)

python generar_excel.py              # regenera la planilla con los resultados actuales
python -m pytest -q                  # corre los tests
```

Salida en consola:

```
 Tiempo de deslizamiento (euler, h=0.01): 0.7600 min  (45.6 s)   [exacto: 0.7191 min]
 Personas llegadas / atendidas : 799 / 799
 Limpiezas realizadas          : 10   Cortes de 45': 53 (bloquearon a alguien: 0)
 COLA MÁXIMA                   : 5 personas (reloj 252.28 min)
 ESPERA MÁXIMA EN COLA         : 14.5597 min = 14' 33.58" (persona 80)
 Validación fila-por-persona (lógica del Excel): OK
 1000 réplicas -> cola máxima: {5: 827, 6: 173}  |  espera máxima media 14.601 min (máx. observada 15.000)
```

## La planilla Excel

`excel/alfombra_magica.xlsx` resuelve el ejercicio **sólo con fórmulas** (22.422, sin errores):

* **Parametros**: datos editables (azul sobre amarillo) con nombres definidos.
* **Euler**: integración de la ecuación hasta los 120 m (cambiá `h` y se recalcula todo).
* **Simulacion**: una fila por persona: llegada, corte de 45', limpieza, inicio, fin, espera y cola.
* **Resultados**: cola máxima, espera máxima, detalle por limpieza y gráfico, con un chequeo
  automático contra Python.
* **Vector_estado** y **Montecarlo**: el vector de estado por eventos y las 1000 réplicas de Python.

Con `Usar RND fijos = 1` usa los mismos números aleatorios que Python (resultados idénticos);
con `0` usa `ALEATORIO()` y cada **F9** es una corrida nueva de 40 hs.

## Archivos de resultados

| Archivo | Contenido |
|---------|-----------|
| `resultados/resumen.json` | Todos los resultados (corrida, réplicas, sensibilidad) |
| `resultados/vector_estado.csv` | Vector de estado completo (1671 eventos) |
| `resultados/personas.csv` | Llegada, inicio, fin y espera de cada persona |
| `resultados/integracion_euler.csv` | Tabla de Euler paso a paso |
| `resultados/integracion_comparacion.csv` | Euler vs RK4 vs exacta para varios h |
| `resultados/montecarlo.csv` | Cola y espera máximas de cada réplica |
| `resultados/sensibilidad.csv` | Resultados por método de integración e interpretación |
| `resultados/rnd_corrida_principal.txt` | RND usados en la corrida de referencia |

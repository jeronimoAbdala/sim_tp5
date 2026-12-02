# Alfombra mágica – Simulación (Ejercicio 230)

Resolución completa del ejercicio de Simulación (UTN FRC) de la alfombra mágica:

* **Aplicación** con frontend en **Streamlit** y backend en Python puro (motor por eventos con agenda `heapq`).
* **Planilla Excel** con fórmulas vivas.
* **Documentación** paso a paso en [docs/SOLUCION.md](docs/SOLUCION.md).

> Personas llegan cada 3' ± 5" (uniforme) a deslizarse por una alfombra de 120 m. Cada 45' se
> suspenden las tiradas hasta que no haya nadie bajando; cada 4 hs se limpia durante 15' desde que
> deja de haber gente bajando. La velocidad es **dX/dt = 0,6·X² − 0,15·X + 8** (t = 1 ≡ 1 min).
> **¿Cuál es la cola máxima al cabo de 40 hs y la espera máxima en cola?**

## Respuesta

| | Corrida de referencia (semilla 2026) | 1000 réplicas de 40 hs |
|---|---|---|
| Tiempo de deslizamiento | 0,76 min = 45,6 s (Euler, h = 0,01) · exacto 0,7191 min | – |
| **Cola máxima** | **5 personas** (a los 252,28 min) | 5 en el 82,7 % · 6 en el 17,3 % · nunca > 6 |
| **Espera máxima en cola** | **14,5597 min ≈ 14' 33,6"** (persona 80) | media 14,60 min · siempre < 15 min |

La cola sólo se forma durante las limpiezas de 4 hs; el corte de cada 45' no llega a demorar a
nadie. La explicación completa está en **[docs/SOLUCION.md](docs/SOLUCION.md)**.

![Cola durante 40 hs](resultados/graficos/cola_40hs.png)

## Instalar y correr

Requiere Python 3.10 o superior (probado con 3.13; pensado para 3.14 en Windows).

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Se usa `python -m ...` porque en Windows pip suele instalar los comandos `streamlit` y `pytest` en
una carpeta que no está en el PATH (`...\Python314\Scripts`), y entonces PowerShell no los
encuentra.

En Windows (PowerShell), si vas a correr scripts que imprimen caracteres especiales:

```powershell
$env:PYTHONIOENCODING='utf-8'
python verificar_proyecto.py
```

## La aplicación

* **Barra lateral**: llegadas (media ± desvío), largo de la alfombra, coeficientes de la ecuación,
  método (Euler o RK4) y paso h, intervalo del corte, intervalo y duración de la limpieza,
  horizonte y semilla (0 = aleatoria). Si cambiás algo después de simular, avisa que los
  resultados están desactualizados.
* **Ejecutar simulación** y **Generar muestras** (histograma de los TEL contra la U teórica, con prueba χ²).
* **Resumen general**: tarjetas con cola máxima, espera máxima, llegadas/atendidas, limpiezas,
  cortes de 45' y tiempo de deslizamiento (Euler, RK4 y exacto).
* **Vector de estado**: una fila por evento, paginado de a 300, con los encabezados agrupados por la
  teoría (objeto permanente en azul, objeto temporal en naranja) o como tabla interactiva, filtro
  por evento, objetos temporales por fila y **Descargar CSV** (`alfombra_magica.csv`, listo para
  LibreOffice Calc).
* **Números aleatorios**: generador de Python o congruencial (mixto o multiplicativo, con a, c, m y
  X0 = semilla); cada RND de la corrida con la fila del vector donde se usa; pruebas χ² y KS.
* **Uso del servidor**: ocupación de la alfombra, tiempo en cada estado, cola promedio, porcentaje
  que esperó y tiempo promedio en el sistema.
* **Gráficos**, **tabla de Euler / RK4** y **réplicas** (frecuencia de la cola máxima y
  distribución de la espera máxima).
* **Planilla (Excel)**: descarga la planilla de referencia o una armada con los parámetros de la
  corrida, y compara la planilla con la simulación: indicadores, las 799 personas fila por fila y
  las fórmulas de una fila con la cuenta hecha a mano.

Eventos del vector: Inicio · Llegada persona · Fin deslizamiento · Corte 45 min · Fin corte 45 min ·
Suspensión limpieza · Inicio limpieza · Fin limpieza · Fin simulación.

## Verificación

```bash
python verificar_proyecto.py          # 16 controles, incluida una prueba de punta a punta con AppTest
python verificar_proyecto.py --rapido # sin pytest ni AppTest
```

Controla compilación, determinismo, conservación (llegadas = atendidas + en cola + en la alfombra),
igualdad con la solución de Excel (5 personas y 14,5597 min con semilla 2026), la planilla fila por
fila (799 de 799 personas), que nadie suba
durante una limpieza o un corte activo, el tiempo de deslizamiento (0,76 por Euler, 0,7191 exacto),
que no haya eventos duplicados y el formato del CSV. Al final borra `__pycache__`.

## Contenido del repositorio

El código está separado por concepto (servidor, cola, persona, contadores, eventos, agenda…). El
mapa completo, con dónde se actualiza cada contador y el recorrido de un evento, está en
**[docs/ARQUITECTURA.md](docs/ARQUITECTURA.md)**.

```
app.py                         ← arma la página (sólo llama a interfaz/)
interfaz/                      ← FRONTEND: barra lateral, resumen, muestras y una pestaña por archivo
src/alfombra_magica/           ← BACKEND
├── parametros.py              datos del problema
├── aleatorios/                RND y distribución de las llegadas
├── deslizamiento/             Euler, RK4 y solución exacta
├── modelo/                    persona, cola, alfombra (servidor), contadores, eventos, estados
├── motor/                     agenda (heapq), qué hace cada evento, vector de estado, bucle principal
├── analisis/                  réplicas, fila por persona, tablas, gráficos
└── planilla/                  generar el Excel y compararlo con la simulación
verificar_proyecto.py          ← suite de autocontrol
simular.py · generar_excel.py  ← línea de comandos
excel/ · docs/ · resultados/ · tests/ · enunciado/
```

## Línea de comandos (sin la app)

```bash
python simular.py                    # corrida principal + 1000 réplicas + sensibilidad + gráficos
python simular.py --semilla 7        # otra corrida
python simular.py --metodo analitico # tiempo de deslizamiento exacto
python simular.py --replicas 0 --sin-sensibilidad   # sólo la corrida principal
python generar_excel.py              # regenera la planilla
python -m pytest -q                  # pruebas unitarias
```

## La planilla Excel

`excel/alfombra_magica.xlsx` resuelve el ejercicio **sólo con fórmulas**: hojas Parametros, Euler,
Simulacion (una fila por persona), Resultados (con chequeo automático contra Python),
Vector_estado y Montecarlo. Con `Usar RND fijos = 1` usa los mismos números aleatorios que Python
(resultados idénticos); con `0` usa `ALEATORIO()` y cada **F9** es una corrida nueva.

## Archivos de resultados

| Archivo | Contenido |
|---------|-----------|
| `resultados/resumen.json` | Todos los resultados (corrida, réplicas, sensibilidad) |
| `resultados/vector_estado.csv` | Vector de estado completo (1685 filas) |
| `resultados/personas.csv` | Llegada, inicio, fin y espera de cada persona |
| `resultados/integracion_euler.csv` | Tabla de Euler paso a paso |
| `resultados/integracion_comparacion.csv` | Euler vs RK4 vs exacta para varios h |
| `resultados/montecarlo.csv` | Cola y espera máximas de cada réplica |
| `resultados/sensibilidad.csv` | Resultados por método de integración e interpretación |
| `resultados/rnd_corrida_principal.txt` | RND usados en la corrida de referencia |

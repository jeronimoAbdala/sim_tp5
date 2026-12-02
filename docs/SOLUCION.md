# Solución explicada – Ejercicio 230: Alfombra mágica

> **Respuesta corta.** Con la corrida principal (semilla 2026) la **cola máxima es de 5 personas**
> (se alcanza a los 252,28 min, durante la primera limpieza) y la **espera máxima en cola es de
> 14,5597 min ≈ 14' 33,6"** (persona N° 80). Repitiendo la simulación 1000 veces, la cola máxima es
> 5 en el 82,7 % de las corridas y 6 en el 17,3 %, nunca más; la espera máxima promedia 14,60 min y
> **nunca puede llegar a 15 min** (se demuestra en la sección 6).

---

## Índice

1. [Enunciado](#1-enunciado)
2. [Cómo leí el problema (supuestos)](#2-cómo-leí-el-problema-supuestos)
3. [Paso 1 – Tiempo de deslizamiento: la ecuación diferencial](#3-paso-1--tiempo-de-deslizamiento-la-ecuación-diferencial)
4. [Paso 2 – Modelo de simulación por eventos](#4-paso-2--modelo-de-simulación-por-eventos)
5. [Paso 3 – Resultados](#5-paso-3--resultados)
6. [Paso 4 – Por qué dan esos números (análisis teórico)](#6-paso-4--por-qué-dan-esos-números-análisis-teórico)
7. [Paso 5 – Validación](#7-paso-5--validación)
8. [La solución en Excel](#8-la-solución-en-excel)
9. [La solución en Python](#9-la-solución-en-python)
10. [Cómo resolví la actividad (proceso de trabajo)](#10-cómo-resolví-la-actividad-proceso-de-trabajo)
11. [Conclusiones](#11-conclusiones)
12. [La aplicación (frontend Streamlit + backend Python)](#12-la-aplicación-frontend-streamlit--backend-python)

---

## 1. Enunciado

> Personas llegan para deslizarse por una alfombra mágica cada 3' ± 5" (uniforme). Cada 45' se
> suspenden las tiradas hasta que no haya nadie bajando. Cada 4 horas se suspenden las tiradas para
> hacer una limpieza, durante 15' a contar desde el instante que deja de haber personas bajando.
>
> La velocidad con que se desplaza una persona que se está deslizando está dada por:
>
> **dX/dt = 0,6·X² − 0,15·X + 8**
>
> La alfombra mágica mide 120 metros, y las personas demoran un tiempo t en cubrir esa distancia.
> Determinar la cola máxima al cabo de 40 hs y cuál es la espera máxima en cola (t = 1 ≡ 1 min).

(Original en [`enunciado/Ejercicio230.pdf`](../enunciado/Ejercicio230.pdf).)

## 2. Cómo leí el problema (supuestos)

| # | Elemento | Interpretación adoptada |
|---|----------|-------------------------|
| 1 | Unidad de tiempo | **Minutos** en todo el modelo. El enunciado fija t = 1 ≡ 1 min para la ecuación. |
| 2 | Llegadas | Tiempo entre llegadas ~ **U(a; b)** con a = 3' − 5" = 2,9167 min y b = 3' + 5" = 3,0833 min. Fórmula: `TEL = a + RND·(b − a)`. La primera persona llega en `0 + TEL`. |
| 3 | La alfombra | **Servidor único:** baja una persona por vez; los demás hacen cola (FIFO). En la sección 6.4 muestro que si se permite bajar a varios a la vez los resultados son idénticos. |
| 4 | Tiempo de deslizamiento | Tiempo que tarda X en pasar de 0 a 120 m integrando la ecuación. **No depende de ninguna variable aleatoria**: es una constante que se calcula una sola vez. |
| 5 | Corte de 45' | En las marcas 45, 90, 135, … min se suspenden las tiradas **hasta que no haya nadie bajando**. Si a la marca nadie baja, el corte no tiene efecto. |
| 6 | Limpieza | En las marcas 240, 480, … min se suspenden las tiradas. La limpieza **empieza cuando deja de haber alguien bajando** (en la marca si la alfombra está libre, o al terminar quien estaba bajando) y **dura 15'**. Al terminar se reanudan las tiradas. |
| 7 | Cola | Personas **esperando** (no se cuenta a quien está bajando). |
| 8 | Espera en cola | `inicio del deslizamiento − hora de llegada`. Se mide para quienes empiezan a bajar dentro de las 40 hs. |
| 9 | Horizonte | 40 hs = **2400 min**. |
| 10 | Empates de eventos | Orden: fin de limpieza → fin de deslizamiento → suspensión de limpieza → corte de 45' → llegada. |
| 11 | Números aleatorios | RND ~ U[0;1) redondeados a 4 decimales (como en la cátedra). |

## 3. Paso 1 – Tiempo de deslizamiento: la ecuación diferencial

### 3.1 ¿Llega alguna vez a 120 m?

`f(X) = 0,6·X² − 0,15·X + 8` es una parábola con discriminante `0,15² − 4·0,6·8 = −19,18 < 0`,
así que **la velocidad es siempre positiva**: la persona nunca se detiene y X crece sin límite
(de hecho crece explosivamente, porque domina el término 0,6·X²). Por lo tanto siempre alcanza los
120 m en un tiempo finito.

### 3.2 Integración por Euler (método de la cátedra)

```
X(t + h) = X(t) + h · f(X(t))        con X(0) = 0,  h = 0,01  (t = 1 ≡ 1 min)
```

Se itera hasta que `X(t+h) ≥ 120`. Extracto de la tabla (completa en
[`resultados/integracion_euler.csv`](../resultados/integracion_euler.csv) y en la hoja *Euler* del Excel):

| i | t | X(t) | dX/dt | t + h | X(t+h) |
|--:|--:|-----:|------:|------:|-------:|
| 0 | 0,00 | 0,0000 | 8,0000 | 0,01 | 0,0800 |
| 1 | 0,01 | 0,0800 | 7,9918 | 0,02 | 0,1599 |
| … | … | … | … | … | … |
| 73 | 0,73 | 57,1123 | 1956,52 | 0,74 | 76,6774 |
| 74 | 0,74 | 76,6774 | 3524,16 | 0,75 | 111,9190 |
| **75** | **0,75** | **111,9190** | **7506,73** | **0,76** | **186,9863 ≥ 120** |

**Tiempo de deslizamiento = 0,76 min = 45,6 segundos** (76 pasos).

### 3.3 Verificación con la solución exacta

Separando variables y usando `∫ dX/(aX² + bX + c) = 2/√(4ac − b²) · atan((2aX + b)/√(4ac − b²))`:

```
t = 2/√19,1775 · [ atan((2·0,6·120 − 0,15)/√19,1775) − atan(−0,15/√19,1775) ]
  = 0,71913 min  ≈ 43,15 s
```

| h | Euler | RK4 | Exacta |
|---|------:|----:|-------:|
| 0,1 | 1,0000 | 0,8000 | 0,7191 |
| 0,05 | 0,9000 | 0,7500 | 0,7191 |
| **0,01** | **0,7600** | 0,7200 | 0,7191 |
| 0,005 | 0,7400 | 0,7200 | 0,7191 |
| 0,001 | 0,7230 | 0,7200 | 0,7191 |

Euler sobreestima el tiempo (la curva es convexa y explota cerca del final), pero converge a la
exacta al achicar h. **Lo importante: el resultado final del ejercicio no cambia** con ninguno de
estos valores (ver tabla de sensibilidad en 5.4), porque el deslizamiento dura mucho menos que el
tiempo entre llegadas.

![Integración](../resultados/graficos/integracion_euler_vs_exacta.png)

## 4. Paso 2 – Modelo de simulación por eventos

### 4.1 Objetos, estados y variables

| Objeto | Estados |
|--------|---------|
| Alfombra | Libre · Ocupada · Suspendida (corte 45') · Suspendida (espera vaciado p/ limpieza) · En limpieza |
| Persona | Esperando en cola · Bajando |

Variables de estado: reloj, cola, personas bajando, flags de suspensión, próximas marcas de corte y
de limpieza, fin de limpieza. Acumuladores: cola máxima, espera máxima, acumulado de espera,
atendidos.

### 4.2 Eventos

La agenda de eventos es una cola de prioridad (`heapq`): siempre se procesa el evento de menor
tiempo. Cada vez que se tira un RND, el tiempo que sale de la distribución **se suma al reloj** y
ese instante se agenda.

| Evento | Qué hace |
|--------|----------|
| **Inicio** (t = 0) | Tira el primer RND, calcula TEL = a + RND·(b − a) y agenda la primera llegada en 0 + TEL. Agenda el primer corte (45), la primera suspensión de limpieza (240) y el fin de la simulación (2400). |
| **Llegada persona** | Tira un RND y agenda la próxima llegada (`reloj + TEL`). La persona entra a la cola y, si la alfombra está libre y no hay suspensión, sube enseguida (espera 0) y se agenda su fin de deslizamiento (`reloj + 0,76`). |
| **Fin deslizamiento** | Libera la alfombra. Si había una limpieza pendiente agenda **Inicio limpieza** en ese mismo instante; si había un corte activo agenda **Fin corte 45 min**. Si no hay suspensión, sube el primero de la cola. |
| **Corte 45 min** | Agenda el próximo corte (+45). Si alguien está bajando, suspende las tiradas hasta que termine. Si nadie baja, no tiene efecto. |
| **Fin corte 45 min** | Levanta el corte y sube el primero de la cola. |
| **Suspensión limpieza** | Agenda la próxima (+240) y suspende las tiradas. Si nadie baja, agenda **Inicio limpieza** en ese mismo instante; si alguien baja, la limpieza queda pendiente. |
| **Inicio limpieza** | Agenda **Fin limpieza** en `reloj + 15`. |
| **Fin limpieza** | Reanuda las tiradas: sube el primero de la cola. |
| **Fin simulación** (2400) | Cierra la corrida. |

**Empates.** Si dos eventos caen en el mismo instante se procesan en este orden: Fin limpieza →
Fin deslizamiento → Inicio limpieza → Fin corte 45 min → Suspensión limpieza → Corte 45 min →
Llegada persona → Fin simulación. Un caso real: en 495 min termina una limpieza y cae un corte
(495 = 11 × 45). Primero sube P160 (fin de limpieza) y después el corte lo encuentra bajando y
suspende las tiradas hasta 495,76, cuando P160 termina. Con el orden inverso el corte no habría
tenido efecto (nadie bajaba) y P160 habría subido igual en 495: el resultado es el mismo.

### 4.3 Diagrama del ciclo de la alfombra

```
                 llegada (cola vacía)                     fin deslizamiento
   ┌────────┐ ─────────────────────────► ┌─────────┐ ──────────────────────────┐
   │ LIBRE  │                            │ OCUPADA │                           │
   └────────┘ ◄───────────────────────── └─────────┘ ◄── (hay cola: baja el    │
       │   fin deslizamiento, cola vacía      │            siguiente) ─────────┘
       │                                      │ marca de 4 hs
       │ marca de 4 hs                        ▼
       │                         ┌───────────────────────────┐
       │                         │ SUSPENDIDA (espera vaciado)│
       │                         └───────────────────────────┘
       │                                      │ fin deslizamiento
       ▼                                      ▼
   ┌─────────────────────────── EN LIMPIEZA (15') ───────────────────────────┐
   └──────────────► fin de limpieza: vuelve a LIBRE u OCUPADA (si hay cola) ─┘
```

### 4.4 Extracto del vector de estado

Primera limpieza de la corrida principal (vector completo: [`resultados/vector_estado.csv`](../resultados/vector_estado.csv),
1685 filas; también en la app, en la hoja *Vector_estado* del Excel y en el CSV que descarga la app):

| Fila | Evento | Reloj | Estado alfombra | Cola | Comentario |
|---:|--------|------:|-----------------|-----:|------------|
| 163 | Fin deslizamiento | 238,136 | Libre | 0 | P79 termina de bajar |
| 164 | Suspensión limpieza | 240,000 | Suspendida (espera vaciado) | 0 | nadie bajando → la limpieza empieza ya |
| 165 | Inicio limpieza | 240,000 | En limpieza | 0 | fin de limpieza = 240 + 15 = 255 |
| 166 | Llegada persona | 240,440 | En limpieza | 1 | P80 hace cola |
| 167 | Llegada persona | 243,429 | En limpieza | 2 | |
| 168 | Llegada persona | 246,395 | En limpieza | 3 | |
| 169 | Llegada persona | 249,356 | En limpieza | 4 | |
| 170 | Llegada persona | 252,279 | En limpieza | **5** | **cola máxima** |
| 171 | Fin limpieza | 255,000 | Ocupada | 4 | P80 sube: espera **14,5597** (máxima) |
| 172 | Llegada persona | 255,304 | Ocupada | 5 | |
| 173 | Fin deslizamiento | 255,760 | Ocupada | 4 | P80 termina; P81 sube (esperó 12,33) |
| … | … | … | … | … | la cola se vacía de a una persona cada 0,76 min |

Ejemplo de limpieza demorada (semilla 1): a los 240 min P80 está bajando; la suspensión queda
pendiente y **la limpieza empieza a los 240,594** (cuando P80 termina) y termina a los 255,594.

Ejemplo de corte de 45 min (corrida principal, filas 339–343):

| Fila | Evento | Reloj | Estado alfombra | Cola | Comentario |
|---:|--------|------:|-----------------|-----:|------------|
| 339 | Fin limpieza | 495,000 | Ocupada | 4 | P160 sube |
| 340 | Corte 45 min | 495,000 | Suspendida por corte | 4 | P160 está bajando: se suspenden las tiradas |
| 341 | Llegada persona | 495,640 | Suspendida por corte | 5 | P165 hace cola |
| 342 | Fin deslizamiento | 495,760 | Suspendida por corte | 5 | P160 termina: nadie baja |
| 343 | Fin corte 45 min | 495,760 | Ocupada | 4 | P161 sube (esperó 12,07) |

Las tiradas quedan suspendidas hasta 495,76, justo cuando P160 termina: lo mismo que habría pasado
sin el corte, porque con un solo carril P161 igual tenía que esperar.

## 5. Paso 3 – Resultados

### 5.1 Corrida principal (semilla 2026)

| Indicador | Valor |
|-----------|------:|
| Tiempo de deslizamiento (Euler, h = 0,01) | 0,76 min (45,6 s) |
| Personas que llegaron en 40 hs | 799 |
| Limpiezas realizadas | 10 (la última justo en 2400) |
| Cortes de 45' / cortes que demoraron a alguien | 53 / **0** |
| **COLA MÁXIMA** | **5 personas** (a los 252,28 min) |
| **ESPERA MÁXIMA EN COLA** | **14,5597 min = 14' 33,58"** (persona 80) |
| Espera promedio | 0,5835 min |
| Personas que tuvieron que esperar | 62 de 799 |

![Cola durante 40 hs](../resultados/graficos/cola_40hs.png)

La cola **sólo existe durante las limpiezas** (franjas grises). Fuera de ellas nadie espera.

![Detalle de una limpieza](../resultados/graficos/cola_zoom_limpieza.png)

### 5.2 Detalle por limpieza (corrida principal)

| Limpieza | Marca | Inicio | Fin | Esperaron | Cola máx. | Espera máx. |
|---------:|------:|-------:|----:|----------:|----------:|------------:|
| 1 | 240 | 240 | 255 | 7 | **5** | **14,5597** |
| 2 | 480 | 480 | 495 | 7 | 5 | 14,2810 |
| 3 | 720 | 720 | 735 | 7 | 5 | 14,2308 |
| 4 | 960 | 960 | 975 | 7 | 5 | 14,4150 |
| 5 | 1200 | 1200 | 1215 | 7 | 5 | 13,5444 |
| 6 | 1440 | 1440 | 1455 | 6 | 5 | 13,4674 |
| 7 | 1680 | 1680 | 1695 | 7 | 5 | 13,9237 |
| 8 | 1920 | 1920 | 1935 | 7 | 5 | 14,4974 |
| 9 | 2160 | 2160 | 2175 | 7 | 5 | 14,2864 |
| 10 | 2400 | 2400 | (fin de la simulación) | – | – | – |

### 5.3 Réplicas (Monte Carlo, 1000 corridas de 40 hs)

Una sola corrida es una muestra; para ver qué tan "típico" es el resultado repetí la simulación con
1000 semillas distintas:

| Estadístico | Valor |
|-------------|------:|
| Cola máxima = 5 | 827 corridas (82,7 %) |
| Cola máxima = 6 | 173 corridas (17,3 %) |
| Cola máxima > 6 | nunca |
| Espera máxima: media | 14,6006 min |
| Espera máxima: desvío | 0,5288 min |
| IC 95 % de la media | [14,568 ; 14,633] min |
| Espera máxima: rango observado | 12,79 – 15,00 min |

![Montecarlo](../resultados/graficos/montecarlo.png)

### 5.4 Sensibilidad (método de integración e interpretación)

Misma semilla 2026 + 300 réplicas por variante ([`resultados/sensibilidad.csv`](../resultados/sensibilidad.csv)):

| Alfombra | Método | t desliz. | Cola máx. | Espera máx. | Cola máx. (moda / máx. 300 rep.) | Espera máx. media |
|----------|--------|----------:|----------:|------------:|:------:|------:|
| un pasajero | Euler h=0,1 | 1,0000 | 5 | 14,5597 | 5 / 6 | 14,588 |
| un pasajero | **Euler h=0,01** | **0,7600** | **5** | **14,5597** | 5 / 6 | 14,582 |
| un pasajero | Euler h=0,001 | 0,7230 | 5 | 14,5597 | 5 / 6 | 14,581 |
| un pasajero | RK4 h=0,01 | 0,7200 | 5 | 14,5597 | 5 / 6 | 14,581 |
| un pasajero | Exacta | 0,7191 | 5 | 14,5597 | 5 / 6 | 14,581 |
| simultáneo | (todos) | – | 5 | 14,5597 | 5 / 6 | igual |

**Conclusión:** la respuesta es robusta. Ni el paso de integración ni la interpretación de "baja de
a uno / bajan varios" cambian la cola máxima ni la espera máxima.

## 6. Paso 4 – Por qué dan esos números (análisis teórico)

Esta parte no es obligatoria para el ejercicio, pero sirve para defender el resultado en un examen.

### 6.1 Sin limpiezas no hay cola

El deslizamiento dura 0,76 min y el tiempo mínimo entre llegadas es 2,9167 min. Cuando llega la
persona i, la persona i−1 (que llegó al menos 2,92 min antes) ya terminó de bajar hace rato.
**Nadie espera nunca fuera de las limpiezas** (ρ = 0,76/3 ≈ 0,25).

### 6.2 El corte de 45' no demora a nadie

El corte suspende las tiradas "hasta que no haya nadie bajando". Pero con un solo carril, mientras
alguien baja **nadie más puede empezar igual**. La suspensión termina exactamente cuando la alfombra
se libera, que es cuando la siguiente persona podía empezar de todos modos. La simulación lo
confirma: 53 cortes, 0 personas demoradas. (Aunque no tenga efecto, el modelo lo implementa.)

### 6.3 Cotas de la espera máxima y de la cola máxima

Sea M una marca de 4 hs y C el inicio de la limpieza (fin a C + 15).

* **Si nadie bajaba en M:** C = M. La primera persona que llega después de M (en M + δ, δ > 0)
  espera `M + 15 − (M + δ) = 15 − δ < 15`.
* **Si alguien bajaba en M:** esa persona llegó en `a ≥ M − 0,76` y C = a + 0,76. La siguiente llega
  en `a + TEL ≥ a + 2,9167` y espera `a + 0,76 + 15 − (a + TEL) ≤ 15,76 − 2,9167 = 12,84 < 15`.

⇒ **La espera máxima siempre es menor que 15 min.** El máximo se da cuando alguien llega
apenas después de una marca con la alfombra libre (por eso el histograma se amontona cerca de 15).

* **Cola máxima:** las personas que llegan durante la limpieza se acumulan; la ventana dura entre
  15 y 15,76 min y las llegadas están separadas al menos 2,9167 min, así que entran a lo sumo
  `⌊15,76/2,9167⌋ + 1 = 6` personas. Y como al terminar la limpieza la cola se vacía a razón de una
  persona cada 0,76 min mientras llega una cada ~3, la cola nunca vuelve a crecer por encima de
  ese valor. Normalmente entran 5 (15/3 = 5); 6 requiere que la primera llegue apenas pasada la
  marca y las siguientes vengan "rápidas", lo que en alguna de las 9 limpiezas de una corrida pasa
  en ≈ 17 % de los casos.

### 6.4 ¿Y si bajan varias personas a la vez?

Si la alfombra admitiera varias personas simultáneamente, al terminar la limpieza bajarían todos
juntos en lugar de uno cada 0,76 min. Pero la cola máxima se alcanza **antes** del fin de la
limpieza y la espera máxima la tiene **el primero de la cola**, que en ambos casos sale en el
instante en que termina la limpieza. Por eso los dos modelos dan exactamente lo mismo (sólo baja la
espera promedio: 0,4578 vs 0,5835 min).

## 7. Paso 5 – Validación

1. **Dos algoritmos independientes:** la simulación por eventos (vector de estado) y una resolución
   "fila por persona" (recursión de Lindley con corrección por suspensiones, la misma lógica del
   Excel). Con los mismos RND dan **los mismos inicios para las 799 personas** (40 semillas
   probadas en los tests).
2. **Excel vs Python:** la planilla, recalculada, coincide con Python en todas las filas (diferencia
   máxima ≈ 4·10⁻¹² min).
3. **Integración:** Euler converge a la solución analítica al achicar h; RK4 con h = 0,001 difiere
   menos de 0,001 min de la exacta; la integral analítica se verificó con la regla del punto medio.
4. **Invariantes (tests):** nadie empieza antes de llegar; baja una persona por vez; nadie empieza a
   bajar durante una limpieza; la limpieza empieza en la marca o justo cuando termina alguien; la
   espera máxima < 15 y la cola máxima ∈ {5, 6} en 60 semillas.

Los 10 tests están en [`tests/test_modelo.py`](../tests/test_modelo.py) (`python -m pytest -q`).

## 8. La solución en Excel

Archivo: [`excel/alfombra_magica.xlsx`](../excel/alfombra_magica.xlsx) — 22.422 fórmulas, sin errores.

| Hoja | Contenido |
|------|-----------|
| **Enunciado** | Enunciado, supuestos y guía de uso. |
| **Resultados** | Cola máxima, espera máxima, persona, hora, promedio; comparación automática con Python ("¿Coincide?"); detalle por limpieza; gráfico de la cola. |
| **Parametros** | Datos editables (azul sobre amarillo) con nombres definidos: `LMIN`, `LMAX`, `T45`, `TL`, `DL`, `LARGO`, `H`, `TFIN`, `FIJOS`, `TDESL`… |
| **Euler** | Tabla de integración con fórmulas; resalta el paso en que X cruza 120 m. Si se cambia `h`, todo se recalcula. |
| **Simulacion** | Una fila por persona (840 filas). |
| **Vector_estado** | El vector de estado por eventos que genera Python con los mismos RND (para comparar con la forma "clásica" de la cátedra). |
| **Montecarlo** | Las 1000 réplicas y sus estadísticas (con fórmulas). |

### Columnas de la hoja *Simulacion*

| Col. | Concepto | Fórmula (fila r, anterior a = r−1) |
|------|----------|-------------------------------------|
| C | RND usado | `=IF(FIJOS=1, B_r, ROUND(RAND(),4))` |
| D | Tiempo entre llegadas | `=LMIN + C_r·(LMAX − LMIN)` |
| E | Hora de llegada | `=E_a + D_r` |
| F | Candidato | `=MAX(E_r, N_a)` → no puede bajar antes de que termine el anterior |
| G | Marca corte 45' | `=INT(F_r/T45)·T45` |
| H | Liberación corte 45' | `=IF(AND(G>0, M_a<G, N_a>G), N_a, G)` (si el anterior bajaba en la marca, se libera cuando termina) |
| I | Candidato tras corte | `=MAX(F_r, H_r)` (siempre igual a F: el corte no demora) |
| J | Marca de limpieza | `=INT(I_r/TL)·TL` |
| K | Inicio limpieza | si es la misma marca que la fila anterior, copia; si no, `N_a` si el anterior bajaba en la marca, o la marca |
| L | Fin limpieza | `=K_r + DL` |
| M | **Inicio deslizamiento** | `=IF(AND(I ≥ J, I < L), L, I)` → si cae durante la limpieza, se corre al final |
| N | Fin deslizamiento | `=M_r + TDESL` |
| O | **Espera** | `=M_r − E_r` |
| P | Cola delante al llegar | `=COUNTIF(M$6:M_a, ">"&E_r)` (cuántos de los anteriores todavía no empezaron) |
| Q | **Cola tras la llegada** | `=P_r + IF(M_r > E_r, 1, 0)` |
| R–T | Filtros de horizonte | sólo cuentan llegadas ≤ 2400 y esperas de quienes inician ≤ 2400 |

La cola sólo puede crecer cuando llega alguien, así que **el máximo de la columna Q es la cola
máxima**, y el máximo de la columna O (válida) es la espera máxima.

**Para hacer otra corrida en Excel:** poner `Usar RND fijos = 0` en *Parametros* y presionar F9.

## 9. La solución en Python

El código está separado por concepto de la simulación. El mapa completo (qué hay en cada archivo,
dónde se actualiza cada contador, el recorrido de un evento y de dónde sale cada columna del
vector de estado) está en **[ARQUITECTURA.md](ARQUITECTURA.md)**.

```
src/alfombra_magica/
├── parametros.py      datos del problema
├── aleatorios/        generador.py (RND) · distribuciones.py (TEL uniforme, χ²)
├── deslizamiento/     integracion.py (Euler, RK4, exacta)
├── modelo/            persona.py · cola.py · alfombra.py (servidor) · contadores.py · eventos.py · estados.py
├── motor/             agenda.py (heapq) · eventos.py (qué hace cada evento) · vector_estado.py ·
│                      estado.py · simulacion.py (bucle) · resultado.py
├── analisis/          montecarlo.py · por_persona.py · tablas.py · graficos.py
└── planilla/          generar.py · comparar.py
interfaz/              frontend Streamlit: barra_lateral, resumen, muestras, pestanas/
app.py                 arma la página
```

El bucle de `motor/simulacion.py` saca de la agenda el evento de menor tiempo, avanza el reloj,
llama a la función de ese evento (`motor/eventos.py`), actualiza la cola máxima y registra la fila
del vector de estado.

## 10. Cómo resolví la actividad (proceso de trabajo)

1. **Lectura del enunciado.** El PDF se extrae mal como texto (la ecuación pierde los signos), así
   que lo rendericé como imagen para leer la ecuación exacta: `dX/dt = 0,6X² − 0,15X + 8`.
2. **Análisis de la ecuación antes de programar.** Verifiqué que el discriminante es negativo
   (velocidad siempre positiva) y calculé la solución exacta (0,7191 min) para tener contra qué
   comparar Euler.
3. **Primera estimación "a mano".** Con un deslizamiento de ~0,76 min contra llegadas cada ~3 min,
   anticipé que la cola sólo se forma en las limpiezas: ~15 min / 3 min ≈ 5 personas y una espera
   máxima apenas menor a 15 min. Esto sirvió para saber qué resultado esperar.
4. **Modelo por eventos en Python** con vector de estado completo, implementando literalmente las
   dos reglas de suspensión (incluso el corte de 45', aunque luego se ve que no influye).
5. **Segundo algoritmo independiente** (fila por persona) para validar el primero, y tests
   automáticos con invariantes del sistema.
6. **Réplicas Monte Carlo** porque una sola corrida es aleatoria: así se ve que la cola máxima puede
   ser 5 o 6 y que la espera máxima se concentra entre 14,5 y 15 min.
7. **Análisis de sensibilidad** sobre lo que el enunciado deja abierto: paso de integración y si
   bajan de a uno o varios. Ninguno cambia la respuesta.
8. **Planilla Excel** con fórmulas vivas, usando los mismos RND que Python, y comprobación de que da
   exactamente lo mismo fila por fila.
9. **Análisis teórico** (sección 6) para explicar los resultados y obtener las cotas (espera < 15,
   cola ≤ 6).
10. **Documentación** (este archivo y el README) y repositorio con git.
11. **Aplicación**: el motor pasó a una agenda con `heapq` y eventos con nombres en castellano, y se
    le sumó un frontend en Streamlit. Antes de seguir comprobé que el motor nuevo da, persona por
    persona, los mismos inicios que el anterior en 200 semillas (sección 12.7).

## 11. Conclusiones

* **Cola máxima al cabo de 40 hs: 5 personas** en la corrida de referencia (6 en ~17 % de las
  corridas; nunca más de 6).
* **Espera máxima en cola: ≈ 14,56 min (14' 33,6")** en la corrida de referencia; en promedio
  ≈ 14,6 min y siempre menor que 15 min.
* El tiempo de deslizamiento (0,76 min por Euler, 0,72 exacto) es muy chico frente a las llegadas
  cada 3', por lo que el sistema está casi siempre libre: **toda la cola es consecuencia de las
  limpiezas de 4 hs**. El corte de cada 45' no demora a nadie si la alfombra es de un solo carril.

## 12. La aplicación (frontend Streamlit + backend Python)

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

En Windows (PowerShell), antes de correr scripts que imprimen caracteres especiales:
`$env:PYTHONIOENCODING='utf-8'` (la verificación ya fuerza UTF-8 por su cuenta).

### 12.1 Barra lateral (parámetros)

| Grupo | Parámetros |
|-------|------------|
| Llegadas | media (min) y desvío ± (seg); debajo se muestra la U(a; b) que resulta |
| Alfombra y deslizamiento | largo (m), coeficientes a, b, c de dX/dt = a·X² + b·X + c, método (Euler o Runge-Kutta 4) y paso h |
| Suspensiones | intervalo del corte (45), intervalo de la limpieza (240) y duración (15) |
| Corrida | horizonte en horas (40 hs = 2400 min) y semilla (0 = aleatoria; la que se usó queda en el resumen) |
| Muestras y réplicas | cantidad de TEL a generar, intervalos de la prueba χ² y cantidad de réplicas |

Si cambiás un parámetro después de simular, aparece el aviso **«Resultados desactualizados»**
hasta que vuelvas a presionar *Ejecutar simulación*.

### 12.2 Botones

* **Ejecutar simulación**: corre una simulación de todo el horizonte con la semilla elegida.
* **Generar muestras**: genera N tiempos entre llegadas con la misma fórmula del modelo y los
  compara con la U(a; b) teórica: histograma con la densidad teórica, media y varianza de la
  muestra contra las teóricas ((a+b)/2 y (b−a)²/12) y prueba χ² con α = 0,05.
* **Ejecutar réplicas** (pestaña *Réplicas*): repite la simulación con semillas consecutivas.
* **Descargar CSV** (pestaña *Vector de estado*): `alfombra_magica.csv` con el vector completo,
  separador `;`, coma decimal y BOM UTF-8, para abrir directo en LibreOffice Calc.

### 12.3 Resumen general (tarjetas)

| Tarjeta | Cómo se calcula |
|---------|-----------------|
| Cola máxima (personas) | máximo de la columna *Cola* después de cada evento; se informa el reloj en que se alcanzó y en qué limpieza |
| Espera máxima en cola (min y min:seg) | máximo de `inicio del deslizamiento − hora de llegada`, entre quienes subieron; se informa la persona |
| Personas llegadas / atendidas | llegadas dentro del horizonte / personas que **terminaron** de bajar; al cierre se informa cuántas quedan en cola y en la alfombra |
| Limpiezas realizadas | cantidad de eventos *Inicio limpieza* |
| Cortes de 45 min | cantidad de cortes, cuántos encontraron a alguien bajando y cuántos **demoraron** a alguien (una persona que podía subir y no subió sólo por el corte) |
| Tiempo de deslizamiento | el que usa la simulación, más Euler, RK4 y la solución exacta con el h elegido |

Debajo de las tarjetas, un texto aclara el horizonte (40 hs = 2400 min) y que la cola se forma
durante las limpiezas.

### 12.4 Vector de estado (columnas)

Una fila por evento, paginada de a 300 filas, con la tabla estándar de Streamlit (sin colores; las
celdas vacías se ven como *None*). Se puede filtrar por tipo de evento.

| Columna | Significado |
|---------|-------------|
| Fila · Evento · Reloj (min) | número de fila, nombre del evento e instante en que ocurre |
| Llegada · RND | RND tirado en esta fila (sólo en *Inicio* y *Llegada persona*) |
| Llegada · Tiempo entre llegadas (min) | TEL = a + RND·(b − a) |
| Llegada · Próxima llegada (min) | reloj + TEL (se arrastra hasta la próxima llegada) |
| Deslizamiento · Tiempo (min) | tiempo de deslizamiento (0,76) cuando alguien sube en este evento |
| Deslizamiento · Fin deslizamiento (min) | reloj + tiempo de deslizamiento de quien está bajando |
| Próximo corte 45' (min) | próxima marca de corte (45, 90, 135…) |
| Próxima limpieza (min) | próxima marca de limpieza (240, 480…) |
| Fin limpieza (min) | inicio de la limpieza + 15, mientras dura |
| Alfombra · Estado | Libre · Ocupada · Suspendida por corte · Suspendida (espera vaciado para limpiar) · En limpieza |
| Alfombra · Cola (personas) | personas esperando (no cuenta a quien está bajando) |
| Acum. · Personas atendidas | personas que terminaron de bajar |
| Acum. · Espera acumulada (min) | suma de las esperas de quienes ya subieron |
| Acum. · Cola máxima (personas) | máximo de la cola hasta esta fila |
| Acum. · Espera máxima (min) | máxima espera hasta esta fila |
| Persona · Nº, Estado, Hora de llegada | la persona del evento: la que llega, la que termina de bajar o la que sube al terminar una suspensión |
| Persona · Tiempo en el sistema (min) | reloj − llegada (si ya terminó: fin − llegada) |
| Persona · Espera acumulada (min) | espera en cola de esa persona hasta este reloj |
| Detalle | qué pasó, con las cuentas (por ejemplo `240,4403 + 2,9888 = 243,4291`) |

Debajo, **Objetos temporales en una fila** muestra todas las personas que están en el sistema en
el instante de la fila elegida (Nº, estado, llegada, tiempo en el sistema y espera).

### 12.5 Otras pestañas

* **Gráficos**: cola en el tiempo con las limpiezas marcadas en gris, el detalle de la limpieza
  donde se alcanzó la cola máxima y la espera de cada persona (la máxima, destacada).
* **Deslizamiento (Euler / RK4)**: tabla de Euler (t, X, dX/dt, t + h, X(t + h)) con la fila en
  que se llega a 120 m, gráfico de X(t) y, si se eligió RK4, la tabla con k1…k4.
* **Réplicas**: frecuencia de la cola máxima y distribución de la espera máxima, con media, desvío,
  IC 95 % de la media y rango.
* **Planilla (Excel)**:
  * *Descargar Excel de referencia*: `excel/alfombra_magica.xlsx` (enunciado, semilla 2026).
  * *Preparar Excel de esta corrida*: arma la planilla con los parámetros y la semilla de la última
    simulación (y las réplicas, si se corrieron). Las fórmulas se calculan al abrirla.
  * **1 · Resultados**: cada indicador de la hoja *Resultados* (celda, fórmula y valor calculado)
    contra la simulación.
  * **2 · Fila por fila**: para cada persona, llegada, inicio, espera y cola al llegar de la hoja
    *Simulacion* contra la simulación por eventos.
  * **3 · Las fórmulas de una fila**: para la persona elegida (por defecto la de la espera
    máxima), cada celda con su fórmula, el valor que calculó la planilla y la cuenta hecha a mano,
    por ejemplo `O85 = M85 − E85 → 255,0000 − 240,4403 = 14,5597`. Debajo, las primeras filas de la
    hoja *Euler* y la fila donde se llega a 120 m, y la hoja *Parametros*.

### 12.6 Verificación (`python verificar_proyecto.py`)

| Control | Qué comprueba |
|---------|---------------|
| Compilación | todos los `.py` compilan |
| Determinismo | la misma semilla da la misma cantidad de eventos y el mismo resumen; una semilla aleatoria registrada se puede repetir |
| Conservación | llegadas = atendidas + en cola + en la alfombra al cierre (10 semillas × 4 horizontes, algunos que cortan en plena limpieza) |
| Solución de Excel | semilla 2026 → cola máxima 5 (a los 252,28 min) y espera máxima 14,5597, igual que la planilla |
| Planilla fila por fila | las 799 personas de la hoja *Simulacion* (llegada, inicio, espera, cola) y los 10 indicadores de *Resultados* coinciden con la simulación |
| Generador congruencial | la fórmula paso a paso, el redondeo y el período (m para el mixto, m/4 para el multiplicativo) medido en generadores chicos |
| Simulación con congruencial | cruzada con la lógica del Excel y conservación, con los dos tipos |
| Uso del servidor | los estados de la alfombra suman el horizonte y la ocupación es Σ tiempo bajando / T |
| Validación cruzada | inicios idénticos al algoritmo fila-por-persona del Excel en 40 semillas |
| Suspensiones | nadie sube durante una limpieza ni con un corte activo (por intervalos y por el vector de estado), un solo carril, la limpieza empieza en su marca o cuando alguien termina |
| Deslizamiento | Euler h = 0,01 → 0,76 min; exacto → 0,7191 min |
| Sin duplicados | sin eventos repetidos, reloj que nunca retrocede, una llegada y un fin por persona |
| Fila Inicio | registra el RND y el TEL de la primera llegada; en cada llegada próxima = reloj + TEL |
| CSV | BOM, `;` y coma decimal |
| pytest | las 10 pruebas de `tests/` |
| AppTest | prueba de punta a punta: botones seleccionados por su texto, simulación, muestras, aviso de desactualizado, paginación, filtro, réplicas, pestaña Planilla y RK4, con 0 excepciones |

Al final borra las carpetas `__pycache__`.

### 12.7 Qué cambió respecto de la versión anterior

Organización del código: el motor se separó por concepto (`modelo/` con persona, cola, alfombra y
contadores; `motor/` con agenda, eventos, vector de estado y bucle) y el frontend en `interfaz/`.
Se comprobó en 24 corridas (dos modos, seis semillas, dos juegos de parámetros) que el vector de
estado, el resumen y cada persona son idénticos a los de antes de reorganizar.


Nada en los resultados: semilla 2026 → cola máxima 5 personas (252,28 min), espera máxima
14,5597 min (P80), deslizamiento 0,76 min por Euler. El motor nuevo se comparó con el anterior en
200 semillas: los mismos inicios para cada persona. Cambió la presentación: el vector tiene más
filas (1685 en lugar de 1671) porque *Inicio limpieza* y *Fin corte 45 min* ahora son eventos
propios, y *Personas atendidas* cuenta a quienes terminaron de bajar (antes contaba a quienes
subían). En el modo de sensibilidad «varias personas a la vez», el contador de cortes que
demoraron a alguien ahora cuenta cortes distintos y no eventos.

### 12.8 Planilla contra simulación (comprobado)

| Planilla | Personas que coinciden | Indicadores de *Resultados* | Cola máx. | Espera máx. |
|----------|-----------------------:|----------------------------:|----------:|------------:|
| Referencia (enunciado, semilla 2026) | 799 / 799 | 7 / 7 | 5 | 14,5597 |
| Semilla 7, 30 hs, h = 0,001 | 600 / 600 | 7 / 7 | 5 | 13,7137 |
| Semilla 123, limpieza cada 200 min durante 20, corte cada 30 | 800 / 800 | 7 / 7 | 7 | 19,7357 |

Las dos últimas se armaron con *Preparar Excel de esta corrida*, se recalcularon con LibreOffice y
se compararon fila por fila (diferencia máxima ≈ 5·10⁻¹² min).

### 12.9 Números aleatorios, uso del servidor y encabezados con la teoría

**De dónde salen los RND.** La barra lateral permite elegir el generador:

| Generador | Fórmula | Condiciones | Período |
|-----------|---------|-------------|--------:|
| Python (por defecto) | Mersenne Twister, `random.Random(semilla)` | — | 2^19937 − 1 |
| Congruencial mixto | X(i+1) = (a·X(i) + c) mod m | c y m primos entre sí; a − 1 divisible por los primos de m; a = 1 + 4k si m es múltiplo de 4 | m |
| Congruencial multiplicativo | X(i+1) = a·X(i) mod m | m = 2^g, a = 8t ± 3, X0 impar | m/4 |

Valores por defecto del congruencial: a = 1.664.525, c = 1.013.904.223, m = 2^32 (cumplen las
condiciones; a·m < 2^53, así la planilla calcula `MOD` sin perder precisión). Con el congruencial
la semilla es X0 y RND = X(i+1)/m redondeado a 4 decimales. La pestaña **Números aleatorios**
muestra el generador, si cumple las condiciones, **cada RND de la corrida** (X(i), a·X(i) + c,
X(i+1), RND, la fila del vector de estado donde se usó y para qué) y las pruebas χ² y
Kolmogorov-Smirnov. La planilla generada con el congruencial tiene una hoja **RND** con la fórmula
`MOD` en cada fila, y la hoja Simulacion toma los RND de ahí.

**Uso del servidor y más métricas.** Antes de cada evento se acumula cuánto tiempo pasó la alfombra
en su estado actual (`acumular_tiempo_alfombra()`), igual que el área de la cola.

| Indicador | Python, semilla 2026 | Congruencial mixto, X0 = 2027 | Congruencial multiplicativo, X0 = 2027 |
|-----------|---------------------:|------------------------------:|---------------------------------------:|
| Cola máxima | 5 (252,28 min) | 5 (254,51 min) | 5 (254,89 min) |
| Espera máxima | 14,5597 min (P80) | 14,7072 min (P320) | 14,9828 min (P240) |
| Personas que llegaron | 799 | 800 | 800 |
| Ocupación de la alfombra | 25,30 % | 25,33 % | 25,32 % |
| Cola promedio en el tiempo | 0,1943 | 0,1753 | 0,1690 |
| Personas que esperaron | 7,76 % | 7,12 % | 6,88 % |
| Tiempo promedio en el sistema | 1,3435 min | 1,2859 min | 1,2678 min |

Con el generador de Python los resultados son los mismos de siempre. Con los congruenciales cambian
un poco porque es otra muestra de números aleatorios, pero la cola máxima sigue en 5 y la espera
máxima sigue por debajo de 15 min, como predice el análisis de la sección 6. La ocupación es
≈ 799 × 0,76 / 2400 ≈ 25,3 %.

**Encabezados con la teoría.** El vector de estado se muestra con dos filas de encabezado: la de
arriba nombra cada grupo con el término de la materia (evento y reloj, variable aleatoria, eventos
temporizados, **objeto permanente: alfombra (servidor)** en azul, acumuladores, **objeto temporal:
persona (cliente)** en naranja). Ver `docs/ARQUITECTURA.md`, secciones 7 y 8.

**Planilla.** Se comprobó con LibreOffice que la planilla coincide con la simulación con los tres
generadores: 799/799 personas (Python), 800/800 (mixto, X0 = 2027) y 500/500 (multiplicativo,
X0 = 12345, 25 hs), y los 10 indicadores de *Resultados* (se agregaron ocupación, porcentaje que
esperó y tiempo promedio en el sistema).

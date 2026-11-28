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

| Evento | Qué hace |
|--------|----------|
| **Llegada** | Agenda la próxima llegada (`reloj + TEL`). La persona entra a la cola y, si la alfombra está libre y no hay suspensión, empieza a bajar (espera 0). |
| **Fin de deslizamiento** | Libera la alfombra. Si había corte de 45' se levanta. Si había una limpieza pendiente, **empieza la limpieza** (fin = reloj + 15). Si no, baja el primero de la cola. |
| **Corte 45'** | Agenda el próximo corte (+45). Si hay alguien bajando, suspende las tiradas hasta que termine. |
| **Suspensión limpieza** | Agenda la próxima (+240). Si nadie baja, empieza la limpieza ya; si alguien baja, queda pendiente. |
| **Fin de limpieza** | Reanuda las tiradas: baja el primero de la cola. |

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
1671 eventos; también en la hoja *Vector_estado* del Excel):

| N° | Evento | Reloj | Estado alfombra | Cola | Comentario |
|---:|--------|------:|-----------------|-----:|------------|
| 163 | Fin deslizamiento | 238,136 | Libre | 0 | P79 termina de bajar |
| 164 | Suspensión limpieza | 240,000 | En limpieza | 0 | nadie bajando → limpia ya, fin 255,00 |
| 165 | Llegada | 240,440 | En limpieza | 1 | P80 espera |
| 166 | Llegada | 243,429 | En limpieza | 2 | |
| 167 | Llegada | 246,395 | En limpieza | 3 | |
| 168 | Llegada | 249,356 | En limpieza | 4 | |
| 169 | Llegada | 252,279 | En limpieza | **5** | **cola máxima** |
| 170 | Fin limpieza | 255,000 | Ocupada | 4 | P80 baja: espera **14,5597** (máxima) |
| 171 | Llegada | 255,304 | Ocupada | 5 | |
| 172 | Fin deslizamiento | 255,760 | Ocupada | 4 | P81 baja (esperó 12,33) |
| … | … | … | … | … | la cola se vacía de a una persona cada 0,76 min |

Ejemplo de limpieza demorada (semilla 1): a los 240 min P80 está bajando; la suspensión queda
pendiente y **la limpieza empieza a los 240,594** (cuando P80 termina) y termina a los 255,594.

Ejemplo de corte de 45' (corrida principal, 495 min): termina una limpieza y en el mismo instante
cae un corte con P160 bajando; las tiradas quedan suspendidas hasta 495,76, que es justo cuando
P160 termina… que es lo mismo que habría pasado sin el corte.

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

```
src/alfombra_magica/
├── parametros.py    # dataclass con todos los datos del problema
├── integracion.py   # Euler, RK4 y solución analítica
├── simulacion.py    # simulación por eventos discretos + vector de estado
├── por_persona.py   # resolución fila-por-persona (validación / lógica del Excel)
├── montecarlo.py    # réplicas independientes
└── graficos.py      # gráficos PNG
simular.py           # CLI: genera todo en resultados/
generar_excel.py     # construye excel/alfombra_magica.xlsx
```

El corazón es el bucle de eventos de `simulacion.py`: en cada iteración busca el próximo evento
(mínimo entre próxima llegada, fin de deslizamiento, próximo corte, próxima limpieza y fin de
limpieza), avanza el reloj, actualiza el estado y registra una fila del vector de estado.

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

## 11. Conclusiones

* **Cola máxima al cabo de 40 hs: 5 personas** en la corrida de referencia (6 en ~17 % de las
  corridas; nunca más de 6).
* **Espera máxima en cola: ≈ 14,56 min (14' 33,6")** en la corrida de referencia; en promedio
  ≈ 14,6 min y siempre menor que 15 min.
* El tiempo de deslizamiento (0,76 min por Euler, 0,72 exacto) es muy chico frente a las llegadas
  cada 3', por lo que el sistema está casi siempre libre: **toda la cola es consecuencia de las
  limpiezas de 4 hs**. El corte de cada 45' no demora a nadie si la alfombra es de un solo carril.

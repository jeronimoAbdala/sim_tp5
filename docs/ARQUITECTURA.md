# Mapa del código

Guía para recorrer el código y explicar de dónde sale cada cosa. El código está separado por
**concepto de la simulación**: un archivo para la alfombra (el servidor), otro para la cola, otro
para la persona, otro para los contadores, otro para cada evento, y así.

## 1. Estructura

```
app.py                         ← arma la página de Streamlit (sólo llama a interfaz/)
interfaz/                      ← FRONTEND
├── barra_lateral.py           parámetros de la barra lateral -> objeto Parametros
├── resumen.py                 tarjetas del "Resumen general" y del uso del servidor
├── muestras.py                histograma de los TEL y prueba χ²
├── vector_html.py             vector de estado con los encabezados agrupados por la teoría
├── formato.py                 formato de números, tarjetas, tablas
└── pestanas/                  una pestaña por archivo
    ├── vector_estado.py       tabla paginada (agrupada o interactiva), filtro, CSV, objetos temporales
    ├── numeros_aleatorios.py  el generador, cada RND con su fila del vector y las pruebas χ² y KS
    ├── graficos.py            uso del servidor, cola en el tiempo y espera por persona
    ├── deslizamiento.py       tabla de Euler / RK4
    ├── replicas.py            réplicas Monte Carlo
    └── planilla.py            descargar el Excel y compararlo con la simulación

src/alfombra_magica/           ← BACKEND (Python puro)
├── parametros.py              datos del problema (3' ± 5", 45, 240, 15, 120 m, coeficientes, h, 2400)
├── aleatorios/                DE DÓNDE SALEN LOS RND
│   ├── generador.py           GeneradorRND y crear_generador(): Python o congruencial, según los parámetros
│   ├── congruencial.py        X(i+1) = (a·X(i) + c) mod m, RND = X(i+1)/m; condiciones y período
│   └── distribuciones.py      uniforme: TEL = a + RND·(b − a); muestras, χ² y Kolmogorov-Smirnov
├── deslizamiento/
│   └── integracion.py         Euler, RK4 y solución exacta -> tiempo de deslizamiento
├── modelo/                    LOS OBJETOS DE LA SIMULACIÓN
│   ├── persona.py             objeto temporal (cliente): llegada, inicio, fin, estado
│   ├── cola.py                cola FIFO
│   ├── alfombra.py            objeto permanente (servidor): quién baja, corte, limpieza, estado
│   ├── contadores.py          acumuladores y máximos (de acá salen las respuestas)
│   ├── eventos.py             nombres de los eventos y orden de empates
│   └── estados.py             textos de los estados
├── motor/                     CÓMO AVANZA LA SIMULACIÓN
│   ├── agenda.py              eventos futuros en un heapq: siempre sale el de menor tiempo
│   ├── estado.py              todo lo que cambia en la corrida (reloj, objetos, agenda)
│   ├── eventos.py             qué hace cada evento (una función por evento)
│   ├── vector_estado.py       la fila del vector de estado de cada evento
│   ├── simulacion.py          el bucle principal: simular()
│   └── resultado.py           lo que devuelve una corrida
├── analisis/                  réplicas, resolución fila por persona, tablas y gráficos
└── planilla/                  generar el Excel (generar.py) y compararlo (comparar.py)

simular.py · generar_excel.py · verificar_proyecto.py · tests/   ← scripts y pruebas
```

## 2. ¿Dónde está…?

| Concepto de la materia | Archivo | Qué mirar |
|------------------------|---------|-----------|
| Datos del enunciado | `parametros.py` | `Parametros` (media 3, desvío 5", corte 45, limpieza 240/15, largo 120, h, 2400) |
| **RND: de dónde salen** | `aleatorios/generador.py` | `crear_generador()` elige el generador; `GeneradorRND.siguiente()` da el próximo |
| Generador congruencial | `aleatorios/congruencial.py` | `GeneradorCongruencial.siguiente()`: X(i+1) = (a·X(i) + c) mod m |
| Condiciones de período completo | `aleatorios/congruencial.py` | `condiciones_mixto()` (Hull-Dobell), `condiciones_multiplicativo()` (m/4) |
| Pruebas de los RND | `aleatorios/distribuciones.py` | `prueba_chi2_uniforme()`, `prueba_ks_uniforme()` |
| **Dónde se usan los RND** | `motor/eventos.py` | `generar_proxima_llegada()`: el único lugar que pide un RND |
| Distribución de las llegadas | `aleatorios/distribuciones.py` | `uniforme(rnd, a, b)` = a + RND·(b − a) |
| Tiempo de deslizamiento (EDO) | `deslizamiento/integracion.py` | `euler()`, `rk4()`, `analitico()` |
| **Servidor** (objeto permanente) | `modelo/alfombra.py` | `Alfombra`: `subir()`, `bajar()`, `puede_subir_alguien()`, `estado()` |
| Suspensión por corte de 45' | `modelo/alfombra.py` | `suspender_por_corte()`, `levantar_corte()` |
| Suspensión por limpieza | `modelo/alfombra.py` | `pedir_limpieza()`, `empezar_limpieza()`, `terminar_limpieza()` |
| **Cola** | `modelo/cola.py` | `Cola`: `entrar()`, `sacar_primero()` (FIFO) |
| **Cliente** (objeto temporal) | `modelo/persona.py` | `Persona`: llegada, inicio, fin, `estado()`, `espera` |
| **Contadores / acumuladores** | `modelo/contadores.py` | `Contadores` (ver sección 4) |
| Lista de eventos y empates | `modelo/eventos.py` | `PRIORIDAD` |
| **Agenda de eventos** | `motor/agenda.py` | `Agenda.agendar()` y `Agenda.proximo()` (heapq) |
| **Qué hace cada evento** | `motor/eventos.py` | `llegada_persona()`, `fin_deslizamiento()`, `corte_45()`, … |
| Subir al primero de la cola | `motor/eventos.py` | `subir_siguientes()` |
| Próxima llegada = reloj + TEL | `motor/eventos.py` | `generar_proxima_llegada()` |
| **Vector de estado** | `motor/vector_estado.py` | `FilaVector` (columnas) y `armar_fila()` |
| **Bucle de la simulación** | `motor/simulacion.py` | `simular()` |
| Respuestas (cola y espera máximas) | `motor/resultado.py` | `Resultado.resumen()` |
| Réplicas | `analisis/montecarlo.py` | `replicar()` |
| Lógica de la planilla en Python | `analisis/por_persona.py` | `simular_por_persona()` |

## 3. El recorrido de un evento

El bucle de `motor/simulacion.py` (`simular()`) hace siempre lo mismo:

```
1. evento = agenda.proximo()                     motor/agenda.py       (el de menor tiempo)
2. contadores.acumular_area_cola(...)            modelo/contadores.py
3. reloj = evento.tiempo
4. efecto = QUE_HACER[evento.nombre](est, ev)    motor/eventos.py      (la función de ese evento)
5. contadores.actualizar_cola_maxima(...)        modelo/contadores.py
6. vector.append(armar_fila(...))                motor/vector_estado.py
```

Ejemplo, **Llegada persona** (`llegada_persona()` en `motor/eventos.py`):

```
Persona(...)                        se crea el objeto temporal                    modelo/persona.py
contadores.contar_llegada()         llegadas + 1                                  modelo/contadores.py
cola.entrar(persona)                entra a la cola                               modelo/cola.py
generar_proxima_llegada()           RND -> TEL -> próxima llegada = reloj + TEL   aleatorios/ + motor/agenda.py
subir_siguientes()                  si la alfombra puede, sube el primero         modelo/alfombra.py
    alfombra.subir(...)             inicio = reloj, fin = reloj + 0,76
    agenda.agendar(fin, FIN_DESLIZAMIENTO)
    contadores.contar_inicio(...)   espera acumulada y espera máxima
```

**Fin deslizamiento** (`fin_deslizamiento()`): la alfombra baja a la persona, `contar_fin()`; si la
alfombra quedó vacía y había limpieza pendiente agenda *Inicio limpieza*, si había corte agenda
*Fin corte 45 min*; si no hay suspensión, sube el siguiente.

## 4. Los contadores (`modelo/contadores.py`)

| Contador | Se actualiza en | Cuándo |
|----------|-----------------|--------|
| `llegadas` | `contar_llegada()` | en cada Llegada persona |
| `iniciadas`, `espera_acumulada` | `contar_inicio()` | cuando una persona sube a la alfombra |
| `espera_maxima`, `persona_espera_maxima` | `contar_inicio()` | si la espera de quien sube supera el máximo |
| `atendidas` | `contar_fin()` | en cada Fin deslizamiento |
| `cola_maxima`, `reloj_cola_maxima` | `actualizar_cola_maxima()` | después de cada evento (bucle principal) |
| `area_cola` | `acumular_area_cola()` | antes de cada evento: cola × tiempo transcurrido |
| `limpiezas` | `contar_limpieza()` | en cada Inicio limpieza |
| `cortes_45`, `cortes_45_activos` | `contar_corte()` | en cada Corte 45 min |
| `cortes_45_que_bloquearon` | `contar_corte_que_bloqueo()` | si alguien no pudo subir sólo por el corte |
| `esperaron` | `contar_inicio()` | si la persona que sube esperó algo |
| `tiempo_en_sistema_acumulado` | `contar_fin()` | al terminar de bajar: fin − llegada |
| `tiempo_ocupada`, `tiempo_por_estado` | `acumular_tiempo_alfombra()` | antes de cada evento: estado de la alfombra × tiempo transcurrido (uso del servidor) |
| `espera_promedio` | propiedad | espera acumulada / iniciadas |
| `porcentaje_esperaron`, `tiempo_promedio_en_sistema` | propiedades | esperaron / iniciadas; tiempo en el sistema acumulado / atendidas |

## 5. Las columnas del vector de estado y de dónde salen

| Columna | Sale de |
|---------|---------|
| Evento · Reloj | `evento.nombre`, `est.reloj` (bucle principal) |
| Llegada · RND · TEL · Próxima llegada | `generar_proxima_llegada()` en `motor/eventos.py` |
| Deslizamiento · Tiempo · Fin | `est.tiempo_deslizamiento` (integración) y `alfombra.proximo_fin()` |
| Próximo corte · Próxima limpieza · Fin limpieza | `est.proximo_corte`, `est.proxima_limpieza`, `alfombra.fin_limpieza` |
| Alfombra · Estado | `alfombra.estado()` |
| Alfombra · Cola | `len(cola)` |
| Acum. · … | `Contadores` (incluye el tiempo con la alfombra ocupada) |
| Persona · … | `persona.foto(reloj)` de la persona del evento |
| Detalle | el texto que arma cada función de `motor/eventos.py` |

## 6. Frontend

`app.py` lee la barra lateral (`interfaz/barra_lateral.py`), ejecuta `simular()` cuando se aprieta
el botón, guarda el resultado en `st.session_state` y llama a `resumen.mostrar()` y a la
`mostrar()` de cada pestaña en `interfaz/pestanas/`. El frontend no calcula nada de la simulación:
sólo muestra lo que devuelve `simular()`.

## 7. Los encabezados del vector de estado y la teoría

La vista **Agrupada por la teoría** de la pestaña *Vector de estado* (y la hoja *Vector_estado* del
Excel) agrupa las columnas con los términos de la materia. Los grupos están definidos una sola vez
en `GRUPOS_VECTOR` (`analisis/tablas.py`):

| Grupo (encabezado) | Concepto de la materia | Color |
|--------------------|------------------------|-------|
| Evento y reloj | evento que cambia el estado; reloj = el menor tiempo de la agenda | gris |
| Evento Llegada persona · RND → TEL → próxima | variable aleatoria por transformada inversa; el tiempo se suma al reloj | gris |
| Evento Fin deslizamiento · tiempo por Euler | tiempo de atención del servidor, sale de la EDO | gris |
| Eventos temporizados (agenda) | eventos en marcas fijas, sin RND | gris |
| **Objeto permanente · Alfombra (servidor) y su cola** | servidor y cola FIFO | **azul** |
| Acumuladores y contadores | estadísticas que dan las respuestas | gris |
| **Objeto temporal · Persona (cliente) del evento** | cliente que entra y sale del sistema | **naranja** |

Pasando el mouse por cada título se ve su definición.

## 8. De dónde salen los RND (paso a paso)

1. Barra lateral → *Generador*: Python o congruencial (mixto o multiplicativo, con a, c, m).
   Con el congruencial, **la semilla es X0**.
2. `crear_generador()` (`aleatorios/generador.py`) arma el generador al empezar `simular()`.
3. El único lugar que pide un RND es `generar_proxima_llegada()` (`motor/eventos.py`): una vez en
   *Inicio* y una vez en cada *Llegada persona*.
4. Con el congruencial: X(i+1) = (a·X(i) + c) mod m y RND = X(i+1) / m redondeado a 4 decimales
   (`GeneradorCongruencial.siguiente()`).
5. TEL = a + RND·(b − a) (`uniforme()`), próxima llegada = reloj + TEL.
6. La pestaña *Números aleatorios* muestra cada RND con su X, la fila del vector donde se usó y
   para qué; y la hoja *RND* del Excel calcula cada uno con `MOD(a·X + c; m)`.

# Reto Integrador (Examen parcial #2): backend

Backend en **FastAPI** del producto del reto integrador: una aplicación web para que
usuarios no especializados (por ejemplo, estudiantes de nuevo ingreso) experimenten con
autómatas, optimización de rutas y complejidad algorítmica.

## Integrantes

| Nombre | No. de cuenta |
|---|---|
| Jonathan Hernández Lazcano | 200417 |
| Camila Rodriguez Rosas | 194100 |
| Daniel Peña Cruz | 200818 |

## Requerimientos del reto

![Reto Integrador (Examen parcial #2)](img/Reto%20Integrador%20%28Examen%20parcial%20%232%29.png)

La arquitectura del producto tiene tres capas. Este proyecto cubre dos:

- **Cómputo determinista (backend):** los endpoints de esta API.
- **Capa de interpretación y explicabilidad:** cada respuesta trae un campo
  `explicacion` con el proceso que se siguió con *esos* datos y la base teórica que lo
  sustenta. El texto lo genera **un modelo de Google Gemini en el momento** (`core/ia.py`) a
  partir de los datos del resultado y de la teoría de `core/explicaciones.py`. En los
  autómatas, además, cada cadena evaluada trae su propia `explicacion`, y en el benchmark,
  cada algoritmo. El campo `explicacion_ia` vale `true` si el texto vino de la IA y `false`
  si se usó la plantilla de respaldo (ver [Explicaciones con IA](#explicaciones-con-ia)).
- La **interfaz gráfica (frontend)** consume esta API y no forma parte de esta carpeta.

El backend parte del código de las actividades 3, 6, 11, 12 y 13. Las carpetas de esas
actividades no se modificaron.

## Módulos y endpoints

Todos son `POST` con JSON, salvo `GET /` (verificación de estado) y los de complejidad,
que reciben un archivo (`multipart/form-data`). En `/docs` aparecen agrupados por módulo y
cada endpoint trae ejemplos listos para probar.

### Módulo 1: traductor de lenguajes y verificador de reglas

| Endpoint | Qué hace | Origen |
|---|---|---|
| `/cadenas/concatenar`, `/cadenas/unir`, `/cadenas/potencia` | Operaciones con cadenas | Act. 3 |
| `/lenguajes/union`, `/interseccion`, `/diferencia`, `/concatenacion`, `/complemento`, `/clausura_kleene` | Operaciones con lenguajes | Act. 3 |
| `/afd/evaluar` | Pertenencia de cadenas en un AFD | Act. 6 |
| `/afnd/evaluar` | Pertenencia de cadenas en un AFND (con o sin λ) | Act. 6 |
| `/afnd-e/evaluar` | El mismo evaluador, bajo el nombre AFND-ε: acepta transiciones `λ`, `ε`, `lambda` o `""` | Nuevo |
| `/regex/convertir` | Expresión regular (`\|`, `*`, `+`, `?`, paréntesis, `ε`) → AFN-ε con la construcción de Thompson → AFD con la construcción de subconjuntos (con la tabla de pasos mover/clausura-ε). Evalúa cada cadena en el AFD, con su traza de configuraciones, y en el AFN-ε para comprobar que son equivalentes | Nuevo |

### Módulo 2: asistente de logística y optimización

El grafo se puede enviar como lista de adyacencia, matriz de adyacencia o vector de aristas.

| Endpoint | Qué hace | Origen |
|---|---|---|
| `/graph/bfs` | Búsqueda en anchura. Con `destino`: la ruta con menos aristas. Sin `destino`: **alcance máximo** (cada nodo alcanzable y a cuántos saltos está) | Nuevo |
| `/graph/dfs` | Búsqueda en profundidad. Con o sin `destino`, igual que BFS | Nuevo |
| `/graph/hill-climbing` | Ascenso de colinas con heurística euclidiana o por saltos. Reporta si se atoró en un óptimo local | Nuevo |
| `/graph/compare` | Corre los algoritmos elegidos (`bfs`, `dfs`, `hill-climbing`, `greedy`, `astar`, `dijkstra`) **con el mismo grafo** y devuelve una tabla comparativa: ruta, costo, nodos, tiempo y memoria; indica el de menor costo y el más rápido | Nuevo |
| `/search/greedy`, `/search/star` | Búsqueda voraz y A* | Act. 12 |
| `/graph/dijkstra` | Camino de menor costo (P) | Act. 13 |
| `/graph/tsp`, `/graph/tsp/greedy` | Agente viajero exacto (NP-difícil) y con heurística voraz | Act. 13 |
| `/graph/generate` | Generador de grafos sintéticos | Act. 13 |

### Módulo 3: auditoría de escalabilidad y benchmark de algoritmos

Catálogo de ordenamiento: `burbuja`, `seleccion`, `insercion` (O(n²)); `merge`, `quick`,
`heap` (O(n log n)); `counting` (O(n + k), solo enteros) y `permutaciones` (fuerza bruta
O(n · n!), como contraste exponencial).

| Endpoint | Qué hace | Origen |
|---|---|---|
| `/benchmark/ordenamiento` | Ordena **la misma lista** con al menos 2 algoritmos. Recibe una lista propia (`datos`) o una generada (`n`, `distribucion`: aleatoria, ordenada, inversa o casi_ordenada, y `semilla`). Devuelve la lista ordenada y, por algoritmo, tiempo, memoria, comparaciones, intercambios, complejidad (mejor, promedio y peor caso), espacio, clase y un ranking | Nuevo |
| `/benchmark/escalabilidad` | Mide cada algoritmo con varios tamaños de `n` y devuelve una serie por algoritmo, lista para la gráfica comparativa | Nuevo |
| `/complejidad/peor-caso`, `/complejidad/mejor-caso` | Anota la complejidad Big-O o Big-Ω de un programa en Python, línea por línea (auditoría estática de bucles anidados con `ast`) | Act. 11 |
| `/complejidad/tsp-empirico` | Prueba empírica P vs NP: para n = `n_min`…`n_max` (máx. 10) genera un grafo completo y resuelve el TSP por fuerza bruta O(n!) y con el vecino más cercano O(n²); devuelve tiempo, memoria, costos y el % de error del voraz | Nuevo |

### Módulo 4: programación dinámica

| Endpoint | Qué hace | Origen |
|---|---|---|
| `/varillas/resolver` | Corte de varillas: ingreso máximo por tabulación (bottom-up, O(n²), n ≤ 1000) con la reconstrucción exacta de los cortes (tablas r y s). Si n ≤ 22 también ejecuta la recursión ingenua O(2ⁿ) y compara llamadas, tiempo y memoria | Act. 15 |
| `/varillas/escalabilidad` | Tiempo de ambos métodos para n = 1…`n_max` (≤ 22) | Act. 15 |

### Módulo 5: algoritmos probabilísticos

| Endpoint | Qué hace | Origen |
|---|---|---|
| `/probabilistas/miller-rabin` | Miller-Rabin (Monte Carlo) con `k` rondas de bases aleatorias y la traza de cada ronda; lo compara con una verificación exacta y reporta la cota 4⁻ᵏ y, para n ≤ 20 000, la fracción exacta de bases mentirosas | Act. 17 |
| `/probabilistas/quicksort` | Quicksort aleatorizado (Las Vegas) con `repeticiones` corridas sobre la misma lista: todas correctas, tiempo y comparaciones variables. Lo contrasta con el quicksort de pivote fijo (O(n²) con datos ordenados, n ≤ 5000) | Nuevo |
| `/probabilistas/benchmark` | Error empírico de Miller-Rabin contra k (comparado con el teórico y con 4⁻ᵏ) sobre un compuesto difícil, y tiempo contra N de Miller-Rabin y del quicksort aleatorizado | Act. 17 |

Para que una petición no deje colgado al servidor hay límites: los algoritmos O(n²)
aceptan hasta 3 000 elementos, `permutaciones` hasta 8 y los demás hasta 50 000. Si se
pasa un límite, la API responde 422 con el motivo.

## Estructura

```
Backend-Unificado/
├── main.py            # Crea la app, el middleware X-Simular-Sin-IA y los routers de los 5 módulos
├── schemas.py         # Esquemas Pydantic de entrada y salida de todos los endpoints
├── core/              # Lógica pura (sin FastAPI)
│   ├── explicaciones.py   # Capa de explicabilidad (teoría + plantillas de respaldo)
│   ├── ia.py              # Cliente de Gemini que genera las explicaciones
│   ├── bfs.py, dfs.py, hill_climbing.py, comparador.py   # Nuevos (módulo 2)
│   ├── ordenamiento.py    # Nuevo (módulo 3)
│   ├── regex.py           # Thompson + subconjuntos (módulo 1)
│   ├── varillas.py        # Corte de varillas (módulo 4)
│   ├── probabilistas.py   # Miller-Rabin y quicksort aleatorizado (módulo 5)
│   ├── metricas.py        # perf_counter (ms) + tracemalloc (KB)
│   └── ...                # Código de las actividades 3, 6, 11, 12 y 13
├── routers/           # Endpoints HTTP (un router por tema)
├── img/               # Requerimientos del reto
├── .env.example       # Plantilla de variables de entorno (API Key de Gemini)
├── requirements.txt
└── README.md
```

## Cómo ejecutar

```bash
cd Backend-Unificado

python3 -m venv .venv
source .venv/bin/activate                     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# API Key de Gemini para las explicaciones (opcional, ver abajo)
cp .env.example .env                          # y edita GEMINI_API_KEY

# Documentación interactiva en http://127.0.0.1:8000/docs
uvicorn main:app --reload
```

## Explicaciones con IA

Las explicaciones de "¿Qué pasó y por qué?" las redacta un modelo de Google Gemini con los datos
concretos de cada operación. El cálculo sigue siendo determinista: la IA solo explica un
resultado que el backend ya calculó, y se le pide no inventar cifras.

Se configura con variables de entorno en `Backend-Unificado/.env` (se carga al arrancar
con `python-dotenv`; `.env` está en `.gitignore` y no se sube al repositorio):

| Variable | Valor por defecto | Para qué sirve |
|---|---|---|
| `GEMINI_API_KEY` | (vacía) | Tu API Key de Gemini ([Google AI Studio](https://aistudio.google.com/apikey), gratis). Sin ella no se llama a la API |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Modelo que redacta las explicaciones. Los Flash completos (`gemini-flash-latest`, `gemini-3.8-flash`) a veces responden 503 por alta demanda |
| `GEMINI_TIMEOUT` | `20` | Segundos máximos de espera por llamada |

`core/ia.py` usa el SDK `openai` contra el endpoint de Gemini compatible con OpenAI
(`https://generativelanguage.googleapis.com/v1beta/openai/`), por eso `openai` está en
`requirements.txt`.

Si no hay key o la llamada falla (sin red, cuota agotada, key inválida, timeout), la
respuesta usa la plantilla predefinida, `explicacion_ia` vale `false` y se registra un
aviso en la consola de `uvicorn`. Cada petición hace **una sola** llamada al modelo,
incluso cuando hay una explicación por cadena o por algoritmo, así que las respuestas
tardan uno o dos segundos más.

### Simular la desconexión del LLM

Para demostrar el respaldo sin quitar la key ni la red, cualquier petición puede mandar el
header `X-Simular-Sin-IA: 1`. El middleware de `main.py` lo detecta y, durante esa
petición, `core/ia.py` actúa como si la API no respondiera: todas las explicaciones salen
de las plantillas deterministas y `explicacion_ia` vale `false`. En el frontend lo activa
el interruptor **«Simular caída de la IA»** del encabezado.

```bash
curl -X POST localhost:8000/varillas/resolver -H 'content-type: application/json' \
     -H 'X-Simular-Sin-IA: 1' -d '{"precios": [1, 5, 8, 9], "n": 4}'
```

# Checkpoint 1. Integración de backend: Reto Integrador (Examen parcial #2)

Aplicación web para que usuarios no especializados (por ejemplo, estudiantes de nuevo
ingreso) experimenten con autómatas, optimización de rutas, complejidad algorítmica,
programación dinámica y algoritmos probabilísticos. Reúne en un solo producto el trabajo de
las actividades 3, 6, 11, 12, 13, 15 y 17.

## Integrantes

| Nombre | No. de cuenta |
|---|---|
| Jonathan Hernández Lazcano | 200417 |
| Camila Rodriguez Rosas | 194100 |
| Daniel Peña Cruz | 200818 |

## Arquitectura

El producto tiene tres capas, repartidas en dos proyectos:

| Capa | Dónde está | Qué hace |
|---|---|---|
| Cómputo determinista | [`Backend-Unificado/`](Backend-Unificado/README.md) (FastAPI) | Una sola API con los endpoints de todas las actividades, más BFS, DFS, Hill-Climbing, comparación de algoritmos y benchmark de ordenamiento |
| Interpretación y explicabilidad | `Backend-Unificado/core/explicaciones.py`, `core/ia.py` | Cada respuesta trae un campo `explicacion`: un LLM (Gemini) traduce la traza JSON del resultado; si no responde, se usa una plantilla determinista (`explicacion_ia: false`). El interruptor **«Simular caída de la IA»** del encabezado (header `X-Simular-Sin-IA: 1`) fuerza ese respaldo |
| Interfaz gráfica | [`Frontend/`](Frontend/README.md) (React + Vite) | Formularios, diagramas de autómatas, grafos con la ruta resaltada, tablas comparativas y gráficas de tiempo y error |

```
Navegador ──▶ Frontend (Vite, :5173) ──/api/*──▶ Backend-Unificado (FastAPI, :8000)
```

En desarrollo, Vite reenvía las peticiones `/api/*` al backend quitando el prefijo `/api`
(`Frontend/vite.config.js`).

## Módulos

| Módulo | Contenido | Endpoints principales |
|---|---|---|
| **1. Autómatas y lenguajes** | Regex → AFN-ε (Thompson) → AFD (subconjuntos) con traza de estados; evaluación de AFD, AFND y AFND-ε; operaciones con cadenas y lenguajes | `/regex/convertir`, `/afd/evaluar`, `/afnd/evaluar`, `/afnd-e/evaluar`, `/cadenas/*`, `/lenguajes/*` |
| **2. Asistente de logística y optimización** | BFS, DFS, Hill-Climbing, voraz, A*, Dijkstra, agente viajero (exacto y voraz), comparación sobre el mismo grafo y generador de grafos | `/graph/bfs`, `/graph/dfs`, `/graph/hill-climbing`, `/graph/compare`, `/search/greedy`, `/search/star`, `/graph/dijkstra`, `/graph/tsp`, `/graph/tsp/greedy`, `/graph/generate` |
| **3. Complejidad y P vs NP** | Auditoría estática (con `ast`) de bucles anidados de un programa en Python; prueba empírica del TSP exacto O(n!) contra el voraz O(n²); benchmark de ordenamientos | `/complejidad/peor-caso`, `/complejidad/mejor-caso`, `/complejidad/tsp-empirico`, `/benchmark/ordenamiento`, `/benchmark/escalabilidad` |
| **4. Programación dinámica** | Corte de varillas: tabulación O(n²) con reconstrucción exacta de cortes contra recursión O(2ⁿ) | `/varillas/resolver`, `/varillas/escalabilidad` |
| **5. Algoritmos probabilísticos** | Miller-Rabin (Monte Carlo, k rondas) contra Quicksort aleatorizado (Las Vegas); benchmark de error contra k y tiempo contra N | `/probabilistas/miller-rabin`, `/probabilistas/quicksort`, `/probabilistas/benchmark` |

El detalle de cada endpoint (origen, entradas y límites) está en el
[README del backend](Backend-Unificado/README.md); el de cada pantalla, en el
[README del frontend](Frontend/README.md).

## Estructura

```
Checkpoint1-Integración-De-Backend-Reto-Integrador/
├── Backend-Unificado/
│   ├── main.py            # Crea la app, el middleware de simulación de IA y los routers de los 5 módulos
│   ├── schemas.py         # Esquemas Pydantic de entrada y salida de los endpoints
│   ├── core/              # Lógica pura (algoritmos y explicaciones), sin FastAPI
│   ├── routers/           # Endpoints HTTP
│   ├── img/               # Requerimientos del reto
│   └── requirements.txt
├── Frontend/
│   ├── vite.config.js     # Proxy /api → backend
│   ├── package.json
│   └── src/               # App, módulos (Inicio, Modulo1…5) y componentes
└── README.md
```

## Cómo ejecutar

Se necesitan **Python 3.10+** y **Node.js 18+**, y dos terminales.

```bash
# Terminal 1: backend (http://127.0.0.1:8000, documentación en /docs)
cd Backend-Unificado
python3 -m venv .venv
source .venv/bin/activate                     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload

# Terminal 2: frontend (http://localhost:5173)
cd Frontend
npm install
npm run dev
```

Luego abrir http://localhost:5173. Para apuntar a otro backend:
`BACKEND_URL=http://host:puerto npm run dev`. Para producción, `npm run build` genera
`dist/` y `npm run preview` la sirve con el mismo proxy.

## Tecnologías

- **Backend:** Python, FastAPI, Uvicorn, Pydantic, python-multipart. Los algoritmos están
  escritos a mano con la biblioteca estándar (`heapq`, `ast`, `time`, `tracemalloc`,
  `random`). Cada medición usa `time.perf_counter` (ms) y `tracemalloc` (KB) en
  `core/metricas.py`.
- **Frontend:** React 18, Vite 5, Chart.js (`react-chartjs-2`) para las gráficas; los
  grafos y los autómatas se dibujan en SVG propio.

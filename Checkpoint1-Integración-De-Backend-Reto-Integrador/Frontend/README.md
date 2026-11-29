# Reto Integrador (Examen parcial #2): frontend

Interfaz gráfica (React + Vite) del producto del reto integrador: una aplicación web para
que usuarios no especializados experimenten con autómatas, optimización de rutas,
complejidad algorítmica, programación dinámica y algoritmos probabilísticos. Es la tercera
capa de la arquitectura; el cómputo y las explicaciones vienen de [`Backend-Unificado/`](../Backend-Unificado/README.md).

**Integrantes:** Jonathan Hernández Lazcano (200417) · Camila Rodriguez Rosas (194100) ·
Daniel Peña Cruz (200818)

## Cómo ejecutar

Se necesitan dos terminales: una para el backend y otra para el frontend.

```bash
# Terminal 1: backend (http://127.0.0.1:8000)
cd Backend-Unificado
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload

# Terminal 2: frontend (http://localhost:5173)
cd Frontend
npm install
npm run dev
```

En desarrollo, Vite reenvía las peticiones `/api/*` al backend en el puerto 8000
(`vite.config.js`). Para usar otro backend: `BACKEND_URL=http://host:puerto npm run dev`.
Para producción, `npm run build` genera `dist/`; `npm run preview` la sirve con el mismo
proxy.

## Qué hace cada módulo

Cada resultado incluye un panel **«¿Qué pasó y por qué?»** con la explicación del proceso
y su base teórica, generada por la capa de explicabilidad del backend.

| Módulo | Entradas | Resultados |
|---|---|---|
| **1. Autómatas y lenguajes** | Expresión regular y cadenas; editor de la tabla de transición (AFD, AFND o AFND-ε, con ejemplos precargados); lenguajes L y M | Diagrama del AFN-ε de Thompson y del AFD de subconjuntos con el recorrido de la cadena elegida resaltado; tabla de pasos de subconjuntos; tarjeta aceptada/rechazada por cadena con su traza de estados; diagrama del autómata capturado; operaciones con cadenas y lenguajes |
| **2. Asistente de logística y optimización** | Grafo como aristas, JSON (lista, matriz o aristas) o generado al azar; origen, destino, heurística y algoritmos (BFS, DFS, Hill-Climbing, voraz, A*, Dijkstra) | Grafo dibujado con la ruta resaltada y el orden de visita; tabla comparativa con camino, costo, tiempo y memoria; alcance máximo coloreado por nivel; agente viajero exacto contra heurístico |
| **3. Complejidad y P vs NP** | Al menos 2 algoritmos de ordenamiento; lista propia o generada (n, distribución, semilla); tamaños n; archivo `.py`; rango de ciudades del TSP | Código anotado con su complejidad; gráfica de tiempo del TSP exacto O(n!) contra el voraz O(n²) y del error del voraz; tablas y gráficas del benchmark de ordenamiento |
| **4. Corte de varillas** | Precios por longitud y longitud n; n máximo para la gráfica | Ingreso máximo, varilla dibujada con sus cortes, pasos de reconstrucción, tablas r y s, métricas de tabulación contra recursión; gráfica de tiempo contra n |
| **5. Probabilísticos** | Número n y rondas k; lista para el quicksort; parámetros del benchmark | Traza de cada ronda de Miller-Rabin y verificación exacta; corridas del quicksort aleatorizado contra el determinista; gráficas de error contra k (empírico, teórico y 4⁻ᵏ) y tiempo contra N |

El interruptor **«Simular caída de la IA»** del encabezado manda el header
`X-Simular-Sin-IA: 1` en todas las peticiones, así que las explicaciones salen de las
plantillas deterministas del backend (se recuerda en `localStorage`).

## Estructura

```
Frontend/
├── index.html
├── vite.config.js        # Proxy /api → backend
├── package.json
└── src/
    ├── main.jsx, App.jsx  # Encabezado, interruptor de IA, navegación por módulos (#inicio, #modulo1…5)
    ├── api.js             # post() y postArchivo(); header X-Simular-Sin-IA; errores 422 → mensajes
    ├── useLlamada.js      # Estado de carga, error y datos de cada llamada
    ├── datos.js           # Integrantes, ejemplos precargados, catálogos y colores
    ├── styles.css         # Estilos (modo claro/oscuro, responsive)
    ├── components/        # AutomataSVG, GraficaLinea, Explicacion, GrafoSVG, TablaTransiciones, ListaInput, …
    └── modulos/           # Inicio, Modulo1 … Modulo5
```

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

# GEMINI_API_KEY, GEMINI_MODEL y GEMINI_TIMEOUT se leen de Backend-Unificado/.env.
load_dotenv()

from core import ia
from routers import (
    afd,
    afnd,
    benchmark,
    busqueda,
    cadenas,
    complejidad,
    grafos,
    lenguajes,
    probabilistas,
    regex,
    varillas,
)

app = FastAPI(
    title="Reto Integrador (Examen parcial #2): backend",
    description="Backend del producto para experimentar con autómatas, optimización de "
    "rutas y complejidad algorítmica. Reúne las actividades 3, 6, 11, 12 y 13 de Lenguajes "
    "Computacionales y las organiza en tres módulos: (1) traductor de lenguajes y "
    "verificador de reglas, (2) asistente de logística y optimización y (3) auditoría de "
    "escalabilidad y benchmark. Cada respuesta incluye `explicacion`: el proceso y la base "
    "teórica del resultado, generados con un modelo de Google Gemini (o con una plantilla si la IA "
    "no está disponible; lo indica `explicacion_ia`).",
)

# El frontend (Frontend/, React + Vite) puede servirse desde otro origen.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def simular_caida_ia(request: Request, call_next):
    """Con el header `X-Simular-Sin-IA: 1` la petición se atiende como si el LLM
    estuviera caído: todas las explicaciones salen de las plantillas de respaldo."""
    activa = request.headers.get("x-simular-sin-ia", "").strip().lower() in ("1", "true", "si", "sí")
    with ia.simular_caida(activa):
        return await call_next(request)

# Módulo 1: lenguajes y autómatas
app.include_router(cadenas.router)
app.include_router(lenguajes.router)
app.include_router(afd.router)
app.include_router(afnd.router)
app.include_router(afnd.router_e)
app.include_router(regex.router)

# Módulo 2: logística y optimización
app.include_router(grafos.router)
app.include_router(busqueda.router)

# Módulo 3: escalabilidad y benchmark
app.include_router(benchmark.router)
app.include_router(complejidad.router)

# Módulo 4: programación dinámica (corte de varillas)
app.include_router(varillas.router)

# Módulo 5: algoritmos probabilísticos (Monte Carlo vs Las Vegas)
app.include_router(probabilistas.router)


@app.get("/")
def root() -> dict[str, str]:
    return {"status": "ok"}

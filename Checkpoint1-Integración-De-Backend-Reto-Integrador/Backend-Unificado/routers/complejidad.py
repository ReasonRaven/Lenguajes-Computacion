import math
from enum import Enum

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import PlainTextResponse

from core import complejidad as complejidad_ops
from core import explicaciones, generador, grafos, metricas, tsp
from schemas import ComplejidadResponse, TSPEmpiricoRequest, TSPEmpiricoResponse

router = APIRouter(prefix="/complejidad", tags=["Módulo 3 · Escalabilidad y benchmark"])


class Formato(str, Enum):
    archivo = "archivo"
    json = "json"


_RESPUESTAS = {
    200: {
        "description": "Archivo anotado (`formato=archivo`) o análisis en JSON (`formato=json`).",
        "model": ComplejidadResponse,
        "content": {"text/x-python": {}},
    },
    422: {"description": "El archivo no es UTF-8 o no es un programa de Python válido."},
}

_DESCRIPCION_ARCHIVO = "Programa en Python a analizar (.py)."
_DESCRIPCION_FORMATO = (
    "`archivo`: devuelve el programa con la complejidad comentada línea por línea y un "
    "bloque final de resumen. `json`: devuelve el análisis estructurado."
)


async def _analizar(archivo: UploadFile, caso: str, formato: Formato):
    contenido = await archivo.read()
    try:
        codigo = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=422, detail="El archivo debe estar codificado en UTF-8.")

    nombre = archivo.filename or "programa.py"
    try:
        resultado = complejidad_ops.analizar(codigo, caso, nombre)
    except complejidad_ops.ProgramaInvalido as error:
        raise HTTPException(status_code=422, detail=str(error))

    if formato is Formato.json:
        # La llamada a Gemini es bloqueante: se hace fuera del event loop.
        explicacion = await run_in_threadpool(explicaciones.complejidad, resultado)
        # Se valida la salida con su esquema (el endpoint también puede devolver texto).
        return ComplejidadResponse(**resultado, **explicacion)
    return PlainTextResponse(
        resultado["archivo_anotado"],
        media_type="text/x-python; charset=utf-8",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{complejidad_ops.nombre_salida(nombre, caso)}"'
            )
        },
    )


@router.post("/peor-caso", summary="Complejidad en el peor caso (Big-O)", responses=_RESPUESTAS)
async def peor_caso(
    archivo: UploadFile = File(..., description=_DESCRIPCION_ARCHIVO),
    formato: Formato = Query(Formato.archivo, description=_DESCRIPCION_FORMATO),
):
    """Analiza el programa tomando siempre el camino más costoso y anota cada línea
    con su complejidad en notación **Big-O**."""
    return await _analizar(archivo, complejidad_ops.PEOR, formato)


@router.post("/mejor-caso", summary="Complejidad en el mejor caso (Big-Ω)", responses=_RESPUESTAS)
async def mejor_caso(
    archivo: UploadFile = File(..., description=_DESCRIPCION_ARCHIVO),
    formato: Formato = Query(Formato.archivo, description=_DESCRIPCION_FORMATO),
):
    """Analiza el programa tomando el camino más barato (salidas tempranas de los
    ciclos, rama más económica de cada `if`) y anota cada línea con su complejidad
    en notación **Big-Omega (Ω)**."""
    return await _analizar(archivo, complejidad_ops.MEJOR, formato)


@router.post(
    "/tsp-empirico",
    summary="Prueba empírica P vs NP: TSP exacto O(n!) vs TSP voraz O(n²)",
    response_model=TSPEmpiricoResponse,
    responses={422: {"description": "Rango de n inválido (máximo 10 ciudades)."}},
)
def tsp_empirico(body: TSPEmpiricoRequest) -> dict:
    """Para cada n de `n_min` a `n_max` genera un grafo completo con pesos euclidianos
    (misma semilla), resuelve el TSP por fuerza bruta (todas las permutaciones, O(n!))
    y con el vecino más cercano (O(n²)) y mide tiempo (perf_counter) y memoria
    (tracemalloc) de cada uno, además de qué tanto se aleja el voraz del óptimo."""
    puntos = []
    for n in range(body.n_min, body.n_max + 1):
        semilla = None if body.semilla is None else body.semilla + n
        generado = generador.generar_grafo(n, densidad=1, pesos="euclidianos", semilla=semilla)
        grafo = grafos.construir_grafo(lista=generado["lista_adyacencia"], dirigido=False)
        origen = next(iter(grafo))
        exacto, bf_ms, bf_kb = metricas.medir(tsp.tsp_fuerza_bruta, grafo, origen)
        voraz, vz_ms, vz_kb = metricas.medir(tsp.tsp_voraz, grafo, origen)
        optimo = exacto["costo"]
        costo_voraz = voraz["costo"] if voraz["solucion"] else None
        puntos.append(
            {
                "n": n,
                "permutaciones": math.factorial(n - 1),
                "fuerza_bruta_ms": bf_ms,
                "fuerza_bruta_kb": bf_kb,
                "voraz_ms": vz_ms,
                "voraz_kb": vz_kb,
                "costo_optimo": optimo,
                "costo_voraz": costo_voraz,
                "error_voraz_pct": round((costo_voraz - optimo) / optimo * 100, 2)
                if costo_voraz is not None and optimo
                else 0.0,
                "ruta_optima": exacto["ruta"],
                "ruta_voraz": voraz["ruta"],
            }
        )
    return {
        "fuerza_bruta": tsp.FUERZA_BRUTA,
        "voraz": tsp.VORAZ,
        "puntos": puntos,
        **explicaciones.tsp_empirico(puntos),
    }

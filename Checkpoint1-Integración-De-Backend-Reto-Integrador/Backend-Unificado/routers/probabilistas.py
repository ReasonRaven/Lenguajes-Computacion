import math
import random
import statistics

from fastapi import APIRouter

from core import explicaciones, generador, metricas
from core import probabilistas as prob
from schemas import (
    BenchmarkProbRequest,
    BenchmarkProbResponse,
    MillerRabinRequest,
    MillerRabinResponse,
    QuicksortRequest,
    QuicksortResponse,
)

router = APIRouter(prefix="/probabilistas", tags=["Módulo 5 · Algoritmos probabilísticos"])


def _semilla(valor: int | None) -> int:
    """Una semilla concreta (si no se manda, una al azar) para que `metricas.medir`,
    que ejecuta el algoritmo dos veces, repita exactamente las mismas decisiones."""
    return random.randrange(2**32) if valor is None else valor


@router.post(
    "/miller-rabin",
    summary="Prueba de primalidad Miller-Rabin (Monte Carlo, k rondas)",
    response_model=MillerRabinResponse,
    responses={422: {"description": "n o k fuera de rango."}},
)
def miller_rabin(body: MillerRabinRequest) -> dict:
    """Ejecuta k rondas con bases aleatorias y devuelve la traza de cada una. El
    resultado se compara con una verificación exacta para mostrar si ocurrió el error
    de un solo lado (decir "probable primo" a un compuesto)."""
    semilla = _semilla(body.semilla)
    traza, tiempo_ms, memoria_kb = metricas.medir(
        lambda n, k: prob.miller_rabin_traza(n, k, random.Random(semilla)), body.n, body.k
    )
    real = prob.es_primo_exacto(body.n)
    resultado = {
        "n": body.n,
        "k": body.k,
        **prob.MILLER_RABIN,
        **traza,
        "es_primo_real": real,
        "correcto": traza["probable_primo"] == real,
        "cota_error": 4.0**-body.k,
        "fraccion_mentirosos": prob.fraccion_mentirosos(body.n),
        "tiempo_ms": tiempo_ms,
        "memoria_kb": memoria_kb,
    }
    return {**resultado, **explicaciones.miller_rabin(resultado)}


@router.post(
    "/quicksort",
    summary="Quicksort aleatorizado (Las Vegas) contra quicksort determinista",
    response_model=QuicksortResponse,
    responses={422: {"description": "Datos o parámetros fuera de rango."}},
)
def quicksort(body: QuicksortRequest) -> dict:
    """Ordena los mismos datos `repeticiones` veces con pivote aleatorio: todas las
    corridas son correctas, pero su tiempo y comparaciones varían. Para contrastar,
    también los ordena con pivote fijo (primer elemento) si n ≤ 5000."""
    semilla = _semilla(body.semilla)
    if body.datos is not None:
        datos, distribucion = body.datos, "personalizada"
    else:
        datos = generador.generar_lista(body.n, body.distribucion, semilla)
        distribucion = body.distribucion
    n = len(datos)
    esperado = sorted(datos)

    corridas = []
    particiones = []
    for i in range(1, body.repeticiones + 1):
        semilla_corrida = semilla + i
        (ordenada, comparaciones, profundidad, parts), tiempo_ms, memoria_kb = metricas.medir(
            lambda d: prob.quicksort_aleatorizado(d, random.Random(semilla_corrida)), datos
        )
        if i == 1:
            particiones = parts
        corridas.append(
            {
                "corrida": i,
                "tiempo_ms": tiempo_ms,
                "memoria_kb": memoria_kb,
                "comparaciones": comparaciones,
                "profundidad": profundidad,
                "correcto": ordenada == esperado,
            }
        )
    tiempos = [c["tiempo_ms"] for c in corridas]
    comps = [c["comparaciones"] for c in corridas]
    aleatorizado = {
        **prob.QUICKSORT_LV,
        "corridas": corridas,
        "tiempo_min_ms": min(tiempos),
        "tiempo_prom_ms": round(statistics.fmean(tiempos), 4),
        "tiempo_max_ms": max(tiempos),
        "comparaciones_min": min(comps),
        "comparaciones_prom": round(statistics.fmean(comps), 1),
        "comparaciones_max": max(comps),
        "todas_correctas": all(c["correcto"] for c in corridas),
        "particiones_primera_corrida": particiones,
    }

    determinista = None
    if n <= prob.MAX_N_DETERMINISTA:
        (ordenada, comparaciones, profundidad, parts), tiempo_ms, memoria_kb = metricas.medir(
            prob.quicksort_determinista, datos
        )
        determinista = {
            **prob.QUICKSORT_DET,
            "tiempo_ms": tiempo_ms,
            "memoria_kb": memoria_kb,
            "comparaciones": comparaciones,
            "profundidad": profundidad,
            "correcto": ordenada == esperado,
            "particiones": parts,
        }

    resultado = {
        "n": n,
        "distribucion": distribucion,
        "comparaciones_esperadas": round(1.39 * n * math.log2(n), 1) if n > 1 else 0.0,
        "aleatorizado": aleatorizado,
        "determinista": determinista,
    }
    return {**resultado, **explicaciones.quicksort_lv(resultado)}


@router.post(
    "/benchmark",
    summary="Benchmark Monte Carlo vs Las Vegas: error vs k y tiempo vs N",
    response_model=BenchmarkProbResponse,
    responses={422: {"description": "Parámetros fuera de rango o `compuesto` no es compuesto impar."}},
)
def benchmark(body: BenchmarkProbRequest) -> dict:
    """1. Error de Miller-Rabin contra k: para cada k se prueba `ensayos` veces el mismo
    compuesto y se cuenta cuántas veces dijo "probable primo"; se compara con el error
    teórico exacto (fracción de mentirosos)^k y con la cota 4⁻ᵏ.
    2. Tiempo contra N: Miller-Rabin sobre N impares aleatorios y quicksort aleatorizado
    de N elementos (5 corridas; mínimo, promedio y máximo)."""
    rng = random.Random(body.semilla)
    fraccion = prob.fraccion_mentirosos(body.compuesto)

    error_vs_k = []
    for k in range(1, body.k_max + 1):
        fallos = sum(prob.miller_rabin(body.compuesto, k, rng) for _ in range(body.ensayos))
        error_vs_k.append(
            {
                "k": k,
                "error_empirico": fallos / body.ensayos,
                "error_teorico": fraccion**k,
                "cota": 4.0**-k,
                "fallos": fallos,
            }
        )

    tiempo_vs_n = []
    for n in body.tamanos:
        numeros = [rng.randrange(10**6 + 1, 10**7, 2) for _ in range(n)]
        semilla_mr = rng.randrange(2**32)
        _, mr_ms, _ = metricas.medir(
            lambda nums: [prob.miller_rabin(x, body.k_tiempo, random.Random(semilla_mr + i)) for i, x in enumerate(nums)],
            numeros,
        )
        datos = generador.generar_lista(n, "aleatoria", rng.randrange(2**32))
        tiempos = []
        for _ in range(5):
            semilla_qs = rng.randrange(2**32)
            _, qs_ms, _ = metricas.medir(
                lambda d: prob.quicksort_aleatorizado(d, random.Random(semilla_qs)), datos
            )
            tiempos.append(qs_ms)
        tiempo_vs_n.append(
            {
                "n": n,
                "miller_rabin_ms": mr_ms,
                "quicksort_prom_ms": round(statistics.fmean(tiempos), 4),
                "quicksort_min_ms": min(tiempos),
                "quicksort_max_ms": max(tiempos),
            }
        )

    resultado = {
        "compuesto": body.compuesto,
        "fraccion_mentirosos": fraccion,
        "ensayos": body.ensayos,
        "error_vs_k": error_vs_k,
        "tiempo_vs_n": tiempo_vs_n,
    }
    return {**resultado, **explicaciones.probabilistas_benchmark(resultado)}

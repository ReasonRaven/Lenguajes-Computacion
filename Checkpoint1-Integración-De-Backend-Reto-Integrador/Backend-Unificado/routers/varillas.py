from fastapi import APIRouter

from core import explicaciones, metricas, varillas
from schemas import (
    VarillaEscalabilidadRequest,
    VarillaEscalabilidadResponse,
    VarillaRequest,
    VarillaResponse,
)

router = APIRouter(prefix="/varillas", tags=["Módulo 4 · Programación dinámica"])


@router.post(
    "/resolver",
    summary="Corte de varillas: tabulación O(n²) vs recursión O(2ⁿ)",
    response_model=VarillaResponse,
    responses={422: {"description": "Precios negativos o longitud fuera de rango."}},
)
def resolver(body: VarillaRequest) -> dict:
    """Calcula el ingreso máximo con tabulación (bottom-up) y reconstruye los cortes
    exactos con la tabla s. Si n ≤ 22 también ejecuta la recursión ingenua para
    comparar llamadas, tiempo y memoria."""
    (r, s, operaciones), tab_ms, tab_kb = metricas.medir(varillas.tabulado, body.precios, body.n)
    tabulado = {
        **varillas.TABULADO,
        "ejecutado": True,
        "ingreso": r[body.n],
        "operaciones": operaciones,
        "tiempo_ms": tab_ms,
        "memoria_kb": tab_kb,
    }
    if body.n <= varillas.MAX_N_RECURSIVO:
        (ingreso, llamadas), rec_ms, rec_kb = metricas.medir(
            varillas.recursivo, body.precios, body.n
        )
        recursivo = {
            **varillas.RECURSIVO,
            "ejecutado": True,
            "ingreso": ingreso,
            "llamadas": llamadas,
            "tiempo_ms": rec_ms,
            "memoria_kb": rec_kb,
        }
        coinciden = ingreso == r[body.n]
    else:
        recursivo = {
            **varillas.RECURSIVO,
            "ejecutado": False,
            "motivo": f"con n = {body.n} haría 2^{body.n} llamadas; solo se ejecuta para "
            f"n ≤ {varillas.MAX_N_RECURSIVO}.",
        }
        coinciden = None

    resultado = {
        "n": body.n,
        "precios": body.precios,
        "ingreso_maximo": r[body.n],
        "cortes": varillas.obtener_cortes(s, body.n),
        "reconstruccion": varillas.pasos_reconstruccion(s, body.n),
        "tabla_r": r,
        "tabla_s": s,
        "tabulado": tabulado,
        "recursivo": recursivo,
        "coinciden": coinciden,
    }
    return {**resultado, **explicaciones.varillas(resultado)}


@router.post(
    "/escalabilidad",
    summary="Tiempo de la recursión O(2ⁿ) y la tabulación O(n²) para n = 1..n_max",
    response_model=VarillaEscalabilidadResponse,
)
def escalabilidad(body: VarillaEscalabilidadRequest) -> dict:
    puntos = []
    for n in range(1, body.n_max + 1):
        (_, llamadas), rec_ms, _ = metricas.medir(varillas.recursivo, body.precios, n)
        (_, _, operaciones), tab_ms, _ = metricas.medir(varillas.tabulado, body.precios, n)
        puntos.append(
            {
                "n": n,
                "recursivo_ms": rec_ms,
                "llamadas": llamadas,
                "tabulado_ms": tab_ms,
                "operaciones": operaciones,
            }
        )
    return {"puntos": puntos, **explicaciones.varillas_escalabilidad(puntos)}

from fastapi import APIRouter, HTTPException

from core import explicaciones, metricas
from core import regex as regex_ops
from schemas import RegexRequest, RegexResponse

router = APIRouter(prefix="/regex", tags=["Módulo 1 · Lenguajes y autómatas"])


@router.post(
    "/convertir",
    summary="Expresión regular → AFN-ε (Thompson) → AFD (subconjuntos)",
    response_model=RegexResponse,
    responses={422: {"description": "La expresión regular no está bien formada."}},
)
def convertir(body: RegexRequest) -> dict:
    """Construye el AFN-ε con el algoritmo de Thompson, lo convierte en AFD con la
    construcción de subconjuntos y evalúa cada cadena en el AFD (con la traza de
    configuraciones) y en el AFN-ε (para comprobar que son equivalentes)."""
    try:
        resultado, tiempo_ms, memoria_kb = metricas.medir(
            regex_ops.convertir, body.regex, body.cadenas
        )
    except regex_ops.RegexInvalida as error:
        raise HTTPException(status_code=422, detail=str(error))
    return {
        **resultado,
        "tiempo_ms": tiempo_ms,
        "memoria_kb": memoria_kb,
        **explicaciones.regex(resultado),
    }

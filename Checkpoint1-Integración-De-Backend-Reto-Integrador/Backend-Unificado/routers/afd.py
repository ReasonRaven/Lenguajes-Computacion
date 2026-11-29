from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from core import afd as afd_ops
from core import explicaciones
from core.automatas import AutomataInvalido
from schemas import AutomataResponse

router = APIRouter(prefix="/afd", tags=["Módulo 1 · Lenguajes y autómatas"])


class EvaluarAFDRequest(BaseModel):
    tabla: dict[str, dict[str, str | list[str] | None]] = Field(
        ...,
        max_length=100,
        description="Tabla de transición: estado -> símbolo -> estado destino.",
        examples=[{"q0": {"a": "q1", "b": "q0"}, "q1": {"a": "q0", "b": "q1"}}],
    )
    estado_inicial: str = Field(..., examples=["q0"])
    estados_finales: list[str] = Field(..., max_length=100, examples=[["q0"]])
    cadenas: list[str] = Field(..., max_length=50, examples=[["", "aa", "aba"]])


@router.post("/evaluar", summary="Evaluar cadenas en un AFD", response_model=AutomataResponse)
def evaluar(body: EvaluarAFDRequest) -> dict:
    try:
        resultado = afd_ops.evaluar(
            body.tabla, body.estado_inicial, body.estados_finales, body.cadenas
        )
    except AutomataInvalido as error:
        raise HTTPException(status_code=422, detail=str(error))
    general, por_cadena = explicaciones.automata(
        resultado["tipo"], body.estado_inicial, body.estados_finales, resultado["resultados"]
    )
    for r, explicacion in zip(resultado["resultados"], por_cadena):
        r["explicacion"] = explicacion
    return {**resultado, **general}

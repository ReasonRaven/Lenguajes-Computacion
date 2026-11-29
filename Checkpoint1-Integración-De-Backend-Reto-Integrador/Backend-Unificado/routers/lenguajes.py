from fastapi import APIRouter
from core import explicaciones, lenguajes_ops
from schemas import (
    ClausuraKleeneRequest,
    ComplementoRequest,
    DosLenguajesRequest,
    LenguajeResponse,
)

router = APIRouter(prefix="/lenguajes", tags=["Módulo 1 · Lenguajes y autómatas"])



def _responder(operacion: str, resultado: list[str], **datos) -> dict:
    return {
        "resultado": resultado,
        **explicaciones.lenguaje(operacion, resultado, **datos),
    }


@router.post("/union", response_model=LenguajeResponse)
def union(body: DosLenguajesRequest) -> dict:
    resultado = lenguajes_ops.union(body.L, body.M)
    return _responder("union", resultado, L=body.L, M=body.M)


@router.post("/interseccion", response_model=LenguajeResponse)
def interseccion(body: DosLenguajesRequest) -> dict:
    resultado = lenguajes_ops.interseccion(body.L, body.M)
    return _responder("interseccion", resultado, L=body.L, M=body.M)


@router.post("/diferencia", response_model=LenguajeResponse)
def diferencia(body: DosLenguajesRequest) -> dict:
    resultado = lenguajes_ops.diferencia(body.L, body.M)
    return _responder("diferencia", resultado, L=body.L, M=body.M)


@router.post("/concatenacion", response_model=LenguajeResponse)
def concatenacion(body: DosLenguajesRequest) -> dict:
    resultado = lenguajes_ops.concatenacion(body.L, body.M)
    return _responder("concatenacion", resultado, L=body.L, M=body.M)


@router.post("/complemento", response_model=LenguajeResponse)
def complemento(body: ComplementoRequest) -> dict:
    resultado = lenguajes_ops.complemento(body.L, body.alfabeto, body.max_length)
    return _responder("complemento", resultado, L=body.L)


@router.post("/clausura_kleene", response_model=LenguajeResponse)
def clausura_kleene(body: ClausuraKleeneRequest) -> dict:
    resultado = lenguajes_ops.clausura_kleene(body.L, body.max_elementos)
    return _responder("clausura_kleene", resultado, L=body.L)

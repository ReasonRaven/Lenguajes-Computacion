from fastapi import APIRouter

from core import cadenas_ops, explicaciones
from schemas import CadenaResponse, ConcatenarRequest, PotenciaRequest, UnirRequest

router = APIRouter(prefix="/cadenas", tags=["Módulo 1 · Lenguajes y autómatas"])


@router.post("/concatenar", response_model=CadenaResponse)
def concatenar(body: ConcatenarRequest) -> dict:
    resultado = cadenas_ops.concatenar(body.a, body.b)
    return {
        "resultado": resultado,
        **explicaciones.cadena("concatenar", resultado, a=body.a, b=body.b),
    }


@router.post("/unir", response_model=CadenaResponse)
def unir(body: UnirRequest) -> dict:
    resultado = cadenas_ops.unir(body.cadenas)
    return {
        "resultado": resultado,
        **explicaciones.cadena("unir", resultado, cadenas=body.cadenas),
    }


@router.post("/potencia", response_model=CadenaResponse)
def potencia(body: PotenciaRequest) -> dict:
    resultado = cadenas_ops.potencia(body.cadena, body.n)
    return {
        "resultado": resultado,
        **explicaciones.cadena("potencia", resultado, cadena=body.cadena, n=body.n),
    }

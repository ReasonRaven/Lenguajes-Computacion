"""Corte de varillas (rod cutting): programación dinámica vs recursión ingenua.

Dada una varilla de longitud n y una tabla de precios p[i] (precio de un trozo de
longitud i), se busca la forma de cortarla que maximiza el ingreso:

    r(0) = 0
    r(n) = max_{1 ≤ i ≤ n} ( p[i] + r(n − i) )

- `recursivo`: aplica la recurrencia tal cual. Resuelve los mismos subproblemas
  una y otra vez: hace exactamente 2ⁿ llamadas, O(2ⁿ).
- `tabulado`: llena la tabla r[0..n] de abajo hacia arriba (bottom-up) y guarda
  en s[j] el tamaño del primer corte óptimo para cada longitud j. Son
  n(n + 1)/2 evaluaciones, O(n²) tiempo y O(n) memoria.
- `obtener_cortes`: reconstruye los cortes exactos siguiendo s: corta s[n],
  luego s[n − s[n]], ... hasta llegar a 0.

Los precios llegan como lista donde `precios[0]` es el precio de longitud 1
(como en la tabla clásica de CLRS). Las longitudes sin precio valen 0.
"""

import sys

# 2²² ≈ 4 millones de llamadas (~0.6 s; más con tracemalloc). Cada unidad extra
# duplica el tiempo, así que la recursión se limita a esta longitud.
MAX_N_RECURSIVO = 22
MAX_N_TABULADO = 1_000

PRECIOS_CLRS = [1, 5, 8, 9, 10, 17, 17, 20, 24, 30]

RECURSIVO = {
    "algoritmo": "Recursión ingenua (sin memoria)",
    "complejidad": "O(2ⁿ)",
}
TABULADO = {
    "algoritmo": "Programación dinámica por tabulación (bottom-up)",
    "complejidad": "O(n²) tiempo, O(n) memoria",
}


def _tabla_precios(precios: list[float]) -> list[float]:
    return [0, *precios]


def _precio(p: list[float], i: int) -> float:
    return p[i] if i < len(p) else 0


def recursivo(precios: list[float], n: int) -> tuple[float, int]:
    """Devuelve (ingreso máximo, número de llamadas recursivas)."""
    p = _tabla_precios(precios)
    llamadas = 0

    def cut_rod(m: int) -> float:
        nonlocal llamadas
        llamadas += 1
        if m == 0:
            return 0
        q = float("-inf")
        for i in range(1, m + 1):
            q = max(q, _precio(p, i) + cut_rod(m - i))
        return q

    limite = sys.getrecursionlimit()
    sys.setrecursionlimit(max(limite, n + 100))
    try:
        return cut_rod(n), llamadas
    finally:
        sys.setrecursionlimit(limite)


def tabulado(precios: list[float], n: int) -> tuple[list[float], list[int], int]:
    """Devuelve (tabla r, tabla s, operaciones). r[j] es el ingreso máximo para
    longitud j y s[j] el tamaño del primer corte óptimo."""
    p = _tabla_precios(precios)
    r: list[float] = [0] * (n + 1)
    s = [0] * (n + 1)
    operaciones = 0
    for j in range(1, n + 1):
        q = float("-inf")
        for i in range(1, j + 1):
            operaciones += 1
            candidato = _precio(p, i) + r[j - i]
            if candidato > q:
                q = candidato
                s[j] = i
        r[j] = q
    return r, s, operaciones


def obtener_cortes(s: list[int], n: int) -> list[int]:
    cortes = []
    while n > 0:
        cortes.append(s[n])
        n -= s[n]
    return cortes


def pasos_reconstruccion(s: list[int], n: int) -> list[str]:
    """Traza legible de la reconstrucción: 'longitud 10: s[10] = 2, quedan 8'."""
    pasos = []
    while n > 0:
        pasos.append(f"longitud {n}: s[{n}] = {s[n]} → se corta un trozo de {s[n]}, quedan {n - s[n]}")
        n -= s[n]
    return pasos

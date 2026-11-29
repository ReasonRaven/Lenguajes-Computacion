"""Algoritmos probabilísticos: Monte Carlo (Miller-Rabin) vs Las Vegas (Quicksort aleatorizado).

- **Monte Carlo** (Miller-Rabin): el tiempo está acotado (k rondas de
  exponenciación modular, O(k log³ n)), pero la respuesta *puede* ser incorrecta.
  El error es de un solo lado: si dice "compuesto" es seguro; si dice "probable
  primo" se equivoca con probabilidad ≤ 4⁻ᵏ (para cualquier compuesto impar, a lo
  más 1/4 de las bases son "mentirosas fuertes").
- **Las Vegas** (Quicksort con pivote aleatorio): la respuesta *siempre* es
  correcta; lo aleatorio es el tiempo. El número esperado de comparaciones es
  O(n log n) para cualquier entrada, porque ninguna entrada fija puede forzar
  malos pivotes; el peor caso O(n²) solo ocurre con mala suerte.

Para contrastar, `quicksort_determinista` usa siempre el primer elemento como
pivote: con datos ya ordenados cae en su peor caso O(n²).
"""

import random

# Compuestos impares con la mayor fracción de bases mentirosas fuertes que se
# encontraron por fuerza bruta entre los menores a 9000 (fracción de bases en
# [2, n − 2] que hacen que una ronda diga "probable primo"). 561, 1729 y 8911
# son números de Carmichael: engañan a la prueba de Fermat con casi todas las
# bases, pero Miller-Rabin los detecta en pocas rondas.
COMPUESTOS_DIFICILES = [1891, 703, 8911, 2701, 1729, 561, 91]

# Con estas 13 bases Miller-Rabin es determinista (sin error) para n < 3.3·10²⁴;
# se usa como verificación exacta del resultado.
_BASES_DETERMINISTAS = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)

MAX_N_MENTIROSOS = 20_000
MAX_N_DETERMINISTA = 5_000

MILLER_RABIN = {"algoritmo": "Miller-Rabin", "tipo": "Monte Carlo", "complejidad": "O(k · log³ n)"}
QUICKSORT_LV = {
    "algoritmo": "Quicksort aleatorizado",
    "tipo": "Las Vegas",
    "complejidad": "O(n log n) esperado, O(n²) peor caso improbable",
}
QUICKSORT_DET = {
    "algoritmo": "Quicksort determinista (pivote = primer elemento)",
    "tipo": "Determinista",
    "complejidad": "O(n²) con datos ordenados",
}


# ---------------------------------------------------------------------------
# Miller-Rabin (Monte Carlo)
# ---------------------------------------------------------------------------


def descomponer(n: int) -> tuple[int, int]:
    """n − 1 = d · 2ˢ con d impar."""
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    return d, s


def ronda(n: int, a: int, d: int, s: int) -> tuple[bool, list[int]]:
    """Una ronda con la base a. Devuelve (pasa, secuencia de x calculados).
    Si no pasa, a es testigo: n es compuesto con certeza."""
    x = pow(a, d, n)
    secuencia = [x]
    if x == 1 or x == n - 1:
        return True, secuencia
    for _ in range(s - 1):
        x = x * x % n
        secuencia.append(x)
        if x == n - 1:
            return True, secuencia
    return False, secuencia


def _casos_triviales(n: int) -> tuple[bool, str] | None:
    if n < 2:
        return False, f"{n} < 2: por definición no es primo."
    if n in (2, 3):
        return True, f"{n} es primo (caso base)."
    if n % 2 == 0:
        return False, f"{n} es par y mayor que 2: es compuesto (testigo trivial: 2 lo divide)."
    return None


def miller_rabin(n: int, k: int, rng: random.Random) -> bool:
    """Versión compacta (sin traza) para el benchmark."""
    trivial = _casos_triviales(n)
    if trivial is not None:
        return trivial[0]
    d, s = descomponer(n)
    for _ in range(k):
        if not ronda(n, rng.randrange(2, n - 1), d, s)[0]:
            return False
    return True


def miller_rabin_traza(n: int, k: int, rng: random.Random) -> dict:
    """Miller-Rabin con traza de cada ronda (base, secuencia x, ¿testigo?)."""
    trivial = _casos_triviales(n)
    if trivial is not None:
        return {"probable_primo": trivial[0], "d": None, "s": None, "rondas": [], "motivo": trivial[1]}

    d, s = descomponer(n)
    rondas = []
    for i in range(1, k + 1):
        a = rng.randrange(2, n - 1)
        pasa, secuencia = ronda(n, a, d, s)
        rondas.append({"ronda": i, "base": a, "secuencia": secuencia, "pasa": pasa})
        if not pasa:
            return {
                "probable_primo": False,
                "d": d,
                "s": s,
                "rondas": rondas,
                "motivo": f"La base {a} es testigo: la secuencia a^d, a^(2d), … no llegó a 1 "
                f"ni a n − 1 = {n - 1} donde debía. {n} es compuesto con certeza.",
            }
    return {
        "probable_primo": True,
        "d": d,
        "s": s,
        "rondas": rondas,
        "motivo": f"Las {k} bases aleatorias pasaron la prueba: {n} es probable primo. "
        f"Si fuera compuesto, la probabilidad de que las {k} rondas fallaran en detectarlo "
        f"es ≤ 4^−{k} ≈ {4.0 ** -k:.3g}.",
    }


def es_primo_exacto(n: int) -> bool:
    """Verificación sin error para n < 3.3·10²⁴ (Miller-Rabin con bases fijas)."""
    trivial = _casos_triviales(n)
    if trivial is not None:
        return trivial[0]
    if n in _BASES_DETERMINISTAS:
        return True
    d, s = descomponer(n)
    return all(ronda(n, a, d, s)[0] for a in _BASES_DETERMINISTAS if a < n - 1)


def fraccion_mentirosos(n: int) -> float | None:
    """Fracción exacta de bases a ∈ [2, n − 2] que pasan una ronda siendo n
    compuesto (probabilidad de error de UNA ronda). Solo para n pequeño."""
    if n < 5 or n % 2 == 0 or n > MAX_N_MENTIROSOS or es_primo_exacto(n):
        return None
    d, s = descomponer(n)
    mentirosos = sum(1 for a in range(2, n - 1) if ronda(n, a, d, s)[0])
    return mentirosos / (n - 3)


# ---------------------------------------------------------------------------
# Quicksort (Las Vegas vs determinista)
# ---------------------------------------------------------------------------


def _quicksort(datos: list, elegir_pivote) -> tuple[list, int, int, list[dict]]:
    """Partición de Lomuto, iterativo con pila explícita (así el peor caso no
    agota el límite de recursión). Devuelve (ordenada, comparaciones,
    profundidad máxima, primeras particiones)."""
    a = list(datos)
    comparaciones = 0
    profundidad_max = 0
    particiones: list[dict] = []
    pila = [(0, len(a) - 1, 1)]
    while pila:
        bajo, alto, nivel = pila.pop()
        if bajo >= alto:
            continue
        profundidad_max = max(profundidad_max, nivel)
        k = elegir_pivote(bajo, alto)
        a[k], a[alto] = a[alto], a[k]
        pivote = a[alto]
        i = bajo
        for j in range(bajo, alto):
            comparaciones += 1
            if a[j] < pivote:
                a[i], a[j] = a[j], a[i]
                i += 1
        a[i], a[alto] = a[alto], a[i]
        if len(particiones) < 8:
            particiones.append(
                {
                    "nivel": nivel,
                    "rango": [bajo, alto],
                    "pivote": pivote,
                    "izquierda": i - bajo,
                    "derecha": alto - i,
                }
            )
        pila.append((bajo, i - 1, nivel + 1))
        pila.append((i + 1, alto, nivel + 1))
    return a, comparaciones, profundidad_max, particiones


def quicksort_aleatorizado(datos: list, rng: random.Random):
    return _quicksort(datos, lambda bajo, alto: rng.randint(bajo, alto))


def quicksort_determinista(datos: list):
    return _quicksort(datos, lambda bajo, alto: bajo)

"""Esquemas de entrada y salida (Pydantic) de los endpoints de grafos y benchmark.

La entrada acepta el grafo en tres formatos (lista de adyacencia, matriz de
adyacencia o vector de aristas) y se valida por completo antes de llegar a los
algoritmos: si algo no cuadra, FastAPI responde 422 con el motivo.
"""

from typing import Annotated, Literal

from fastapi.openapi.models import Example
from pydantic import BaseModel, Field, PrivateAttr, model_validator

from core import comparador, generador, grafos, ordenamiento, tsp


class GrafoRequest(BaseModel):
    """Campos comunes a todos los endpoints: el grafo en cualquiera de sus tres
    formatos y si es dirigido."""

    lista_adyacencia: dict[str, list[tuple[str, float]]] | None = Field(
        None,
        description="Lista de adyacencia con pesos: nodo -> [[vecino, peso], ...]. "
        "Es el formato del archivo de la actividad.",
    )
    matriz_adyacencia: list[list[float | None]] | None = Field(
        None,
        description="Matriz de adyacencia con pesos; la celda [i][j] es el peso de la "
        "arista nodos[i] → nodos[j]. 0 o null significa que no hay arista.",
    )
    nodos: list[str] | None = Field(
        None, description="Nombre de cada fila/columna de `matriz_adyacencia`."
    )
    aristas: list[tuple[str, str, float]] | None = Field(
        None, description="Vector de aristas: [[origen, destino, peso], ...]."
    )
    dirigido: bool = Field(
        True, description="Con `false` cada arista se recorre en ambos sentidos."
    )

    _grafo: grafos.Grafo = PrivateAttr(default_factory=dict)

    @model_validator(mode="after")
    def validar_grafo(self) -> "GrafoRequest":
        self._grafo = grafos.construir_grafo(
            self.lista_adyacencia,
            self.matriz_adyacencia,
            self.nodos,
            self.aristas,
            self.dirigido,
        )
        return self

    @property
    def grafo(self) -> grafos.Grafo:
        """El grafo ya normalizado a lista de adyacencia."""
        return self._grafo

    def _validar_nodo(self, campo: str) -> None:
        nodo = getattr(self, campo)
        if nodo not in self._grafo:
            raise ValueError(f"El {campo} '{nodo}' no es un nodo del grafo.")


class ConHeuristicaRequest(GrafoRequest):
    """Grafo + origen/destino + la heurística h(n) que usan la búsqueda voraz, A*
    y Hill-Climbing. El destino es opcional solo en la comparación (BFS/DFS sin
    destino calculan el alcance máximo)."""

    origen: str = Field(..., description="Nodo de inicio.")
    destino: str | None = Field(..., description="Nodo a alcanzar.")
    coordenadas: dict[str, tuple[float, float]] | None = Field(
        None,
        description="Posición [x, y] de cada nodo, para la heurística euclidiana.",
    )
    heuristica: Literal["euclidiana", "saltos"] | None = Field(
        None,
        description="`euclidiana` (requiere `coordenadas`) o `saltos`. Por defecto, "
        "euclidiana si se envían coordenadas y por saltos si no.",
    )

    @model_validator(mode="after")
    def validar_heuristica(self) -> "ConHeuristicaRequest":
        self._validar_nodo("origen")
        if self.destino is not None:
            self._validar_nodo("destino")

        if self.heuristica is None:
            self.heuristica = "euclidiana" if self.coordenadas else "saltos"
        if self.heuristica == "euclidiana":
            grafos.validar_coordenadas(self.grafo, self.coordenadas)
        return self

    def calcular_heuristica(self) -> tuple[dict[str, float], dict]:
        return grafos.calcular_heuristica(
            self.grafo, self.heuristica, self.coordenadas, self.destino
        )


class BusquedaRequest(ConHeuristicaRequest):
    destino: str = Field(..., description="Nodo a alcanzar.")
    limite_nodos: int | None = Field(
        None,
        ge=1,
        description="Máximo de nodos a visitar (expandir). Por defecto, el 80 % del "
        "número total de nodos, redondeado hacia arriba.",
    )

    @model_validator(mode="after")
    def validar_limite(self) -> "BusquedaRequest":
        if self.limite_nodos is None:
            self.limite_nodos = grafos.limite_por_defecto(len(self.grafo))
        return self


class HillClimbingRequest(ConHeuristicaRequest):
    destino: str = Field(..., description="Nodo a alcanzar.")


class Heuristica(BaseModel):
    tipo: Literal["euclidiana", "saltos"]
    formula: str
    escala: float = Field(
        ...,
        description="Euclidiana: k = min(peso / distancia). Saltos: peso mínimo del grafo.",
    )


class ComplejidadTemporal(BaseModel):
    notacion: str = Field(..., description="O(b^m) en la voraz, O(b^d) en A*.")
    b: int = Field(..., description="Factor de ramificación máximo.")
    profundidad: int = Field(
        ..., description="m (voraz): profundidad máxima del espacio; d (A*): de la solución."
    )
    cota: int = Field(..., description="b^profundidad.")
    nodos_generados: int = Field(..., description="Inserciones en la frontera.")
    tiempo_ms: float = Field(..., description="Tiempo medido del ciclo de búsqueda.")


class ComplejidadEspacial(BaseModel):
    notacion: str
    b: int
    profundidad: int
    cota: int
    max_frontera: int = Field(..., description="Mayor tamaño que alcanzó la frontera.")
    max_nodos_en_memoria: int = Field(
        ..., description="Mayor número de nodos guardados a la vez (frontera + explorados)."
    )


class PasoTraza(BaseModel):
    nodo: str
    g: float
    h: float | None = Field(..., description="null = ∞: desde ese nodo no se llega al destino.")
    f: float | None


class BusquedaResponse(BaseModel):
    algoritmo: str
    criterio: str
    heuristica: Heuristica
    origen: str
    destino: str
    limite_nodos: int
    nodos_visitados: int = Field(..., description="No. total de nodos visitados (expandidos).")
    solucion: bool
    ruta: list[str] = Field(..., description="Ruta de solución; vacía si no se encontró.")
    costo: float | None
    motivo: str
    T_n: ComplejidadTemporal = Field(..., alias="T(n)")
    S_n: ComplejidadEspacial = Field(..., alias="S(n)")
    traza: list[PasoTraza] = Field(..., description="Nodos en el orden en que se visitaron.")
    explicacion: str = Field(..., description="Proceso y base teórica del resultado.")
    explicacion_ia: bool = Field(False, description="True si la explicación la generó Gemini.")


# ---------------------------------------------------------------------------
# Actividad 13: Dijkstra, TSP y generador de grafos
# ---------------------------------------------------------------------------


class DijkstraRequest(GrafoRequest):
    origen: str = Field(..., description="Nodo de inicio.")
    destino: str = Field(..., description="Nodo a alcanzar.")

    @model_validator(mode="after")
    def validar_extremos(self) -> "DijkstraRequest":
        self._validar_nodo("origen")
        self._validar_nodo("destino")
        return self


class TSPRequest(GrafoRequest):
    origen: str | None = Field(
        None,
        description="Nodo donde empieza y termina el ciclo. Por defecto, el primer nodo "
        "del grafo.",
    )

    @model_validator(mode="after")
    def validar_origen(self) -> "TSPRequest":
        if self.origen is None:
            self.origen = next(iter(self.grafo))
        self._validar_nodo("origen")
        return self


class TSPExactoRequest(TSPRequest):
    @model_validator(mode="after")
    def validar_tamano(self) -> "TSPExactoRequest":
        n = len(self.grafo)
        if n > tsp.MAX_NODOS_EXACTO:
            raise ValueError(
                f"El TSP exacto admite hasta {tsp.MAX_NODOS_EXACTO} nodos y el grafo tiene "
                f"{n}: su costo es O(n² · 2ⁿ). Usa /graph/tsp/greedy para grafos grandes."
            )
        return self


class AlgoritmoResponse(BaseModel):
    algoritmo: str
    clase: str = Field(..., description="P, NP-difícil o heurística.")
    complejidad: str = Field(..., description="Complejidad teórica del algoritmo.")
    origen: str
    destino: str | None = Field(
        ...,
        description="null en el TSP (el ciclo regresa al origen) y en BFS/DFS sin destino "
        "(alcance máximo).",
    )
    num_nodos: int = Field(..., description="Nodos del grafo.")
    solucion: bool
    ruta: list[str] = Field(..., description="Camino o ciclo encontrado; vacío si no hay.")
    costo: float | None = Field(..., description="Costo del camino encontrado.")
    nodos_recorridos: int = Field(
        ...,
        description="Dijkstra: nodos fijados. TSP exacto: estados (S, j) evaluados. "
        "TSP voraz: nodos visitados por el agente. BFS/DFS: nodos visitados. "
        "Hill-Climbing: nodos de la ruta recorrida.",
    )
    operaciones: int = Field(
        ...,
        description="Dijkstra: relajaciones. TSP exacto: transiciones evaluadas. "
        "TSP voraz, BFS y DFS: aristas examinadas. Hill-Climbing: vecinos examinados.",
    )
    orden_visita: list[str] | None = Field(
        None, description="BFS, DFS y Hill-Climbing: nodos en el orden en que se visitaron."
    )
    alcance: dict[str, int] | None = Field(
        None,
        description="BFS/DFS sin destino: cada nodo alcanzable con su nivel (BFS: saltos "
        "mínimos) o su profundidad en el árbol DFS.",
    )
    tiempo_ms: float = Field(..., description="Tiempo de ejecución del algoritmo (ms).")
    memoria_kb: float = Field(
        ..., description="Pico de memoria reservada durante la ejecución (KB, tracemalloc)."
    )
    motivo: str
    explicacion: str = Field(..., description="Proceso y base teórica del resultado.")
    explicacion_ia: bool = Field(False, description="True si la explicación la generó Gemini.")


class GenerarRequest(BaseModel):
    n: int = Field(..., ge=1, le=702, description="Número de nodos (A, B, ..., ZZ).")
    densidad: float = Field(
        0.5,
        ge=0,
        le=1,
        description="Probabilidad de arista entre cada par de nodos además del ciclo base; "
        "1 = grafo completo.",
    )
    peso_min: int = Field(1, ge=1, description="Peso mínimo (pesos aleatorios).")
    peso_max: int = Field(100, ge=1, description="Peso máximo (pesos aleatorios).")
    pesos: Literal["aleatorios", "euclidianos"] = Field(
        "aleatorios",
        description="`aleatorios`: entero en [peso_min, peso_max]. `euclidianos`: distancia "
        "redondeada entre las coordenadas de los extremos.",
    )
    dirigido: bool = False
    semilla: int | None = Field(None, description="Misma semilla, mismo grafo.")

    @model_validator(mode="after")
    def validar_pesos(self) -> "GenerarRequest":
        if self.peso_min > self.peso_max:
            raise ValueError("peso_min no puede ser mayor que peso_max.")
        return self


class GrafoGenerado(BaseModel):
    n: int
    num_aristas: int
    densidad_real: float = Field(..., description="Aristas / aristas posibles.")
    dirigido: bool
    semilla: int | None
    lista_adyacencia: dict[str, list[tuple[str, int]]]
    coordenadas: dict[str, tuple[int, int]]
    explicacion: str
    explicacion_ia: bool = Field(False, description="True si la explicación la generó Gemini.")


# ---------------------------------------------------------------------------
# Reto integrador, módulo 2: BFS, DFS, Hill-Climbing y comparación
# ---------------------------------------------------------------------------


class RecorridoRequest(GrafoRequest):
    origen: str = Field(..., description="Nodo de inicio.")
    destino: str | None = Field(
        None,
        description="Nodo a alcanzar. Sin destino se calcula el alcance máximo: todos los "
        "nodos alcanzables desde el origen.",
    )

    @model_validator(mode="after")
    def validar_extremos(self) -> "RecorridoRequest":
        self._validar_nodo("origen")
        if self.destino is not None:
            self._validar_nodo("destino")
        return self


AlgoritmoRuta = Literal["bfs", "dfs", "hill-climbing", "greedy", "astar", "dijkstra"]


class CompararRequest(ConHeuristicaRequest):
    destino: str | None = Field(
        None,
        description="Nodo a alcanzar. Sin destino solo se pueden comparar `bfs` y `dfs` "
        "(alcance máximo).",
    )
    algoritmos: list[AlgoritmoRuta] = Field(
        ...,
        min_length=1,
        description="Algoritmos a ejecutar con el mismo grafo.",
    )

    @model_validator(mode="after")
    def validar_algoritmos(self) -> "CompararRequest":
        if len(set(self.algoritmos)) != len(self.algoritmos):
            raise ValueError("La lista `algoritmos` tiene elementos repetidos.")
        if self.destino is None:
            requieren = [a for a in self.algoritmos if a in comparador.REQUIEREN_DESTINO]
            if requieren:
                raise ValueError(
                    f"{', '.join(requieren)} necesita(n) un `destino`; sin destino solo se "
                    "comparan bfs y dfs."
                )
        return self


class FilaComparacion(BaseModel):
    clave: str
    algoritmo: str
    clase: str
    complejidad: str
    solucion: bool
    ruta: list[str]
    costo: float | None
    nodos_recorridos: int
    operaciones: int
    orden_visita: list[str]
    tiempo_ms: float
    memoria_kb: float
    motivo: str


class CompararResponse(BaseModel):
    origen: str
    destino: str | None
    num_nodos: int
    heuristica: Heuristica | None = Field(
        ..., description="Solo si se comparó algún algoritmo que usa h(n)."
    )
    tabla: list[FilaComparacion]
    mejor: str | None = Field(..., description="Algoritmo con la ruta de menor costo.")
    mas_rapido: str
    explicacion: str
    explicacion_ia: bool = Field(False, description="True si la explicación la generó Gemini.")


# ---------------------------------------------------------------------------
# Reto integrador, módulo 3: benchmark de ordenamiento
# ---------------------------------------------------------------------------

AlgoritmoOrden = Literal[
    "burbuja", "seleccion", "insercion", "merge", "quick", "heap", "counting", "permutaciones"
]
Distribucion = Literal["aleatoria", "ordenada", "inversa", "casi_ordenada"]


def _validar_catalogo(algoritmos: list[str]) -> None:
    if len(set(algoritmos)) != len(algoritmos):
        raise ValueError("La lista `algoritmos` tiene elementos repetidos.")


class OrdenamientoRequest(BaseModel):
    algoritmos: list[AlgoritmoOrden] = Field(
        ..., min_length=2, description="Al menos 2 algoritmos del catálogo."
    )
    datos: list[int | float] | None = Field(
        None,
        max_length=ordenamiento.MAX_N,
        description="Lista a ordenar. Si no se envía, se genera con `n`, `distribucion` "
        "y `semilla`.",
    )
    n: int | None = Field(
        None, ge=1, le=ordenamiento.MAX_N, description="Tamaño de la lista generada."
    )
    distribucion: Distribucion = Field(
        "aleatoria",
        description="Orden de la lista generada: aleatoria (caso promedio), ordenada "
        "(mejor caso), inversa (peor caso) o casi_ordenada.",
    )
    semilla: int | None = Field(None, description="Misma semilla, misma lista.")

    _personalizada: bool = PrivateAttr(default=True)

    @property
    def origen_datos(self) -> str:
        """`personalizada` si el usuario envió la lista; si no, su distribución."""
        return "personalizada" if self._personalizada else self.distribucion

    @model_validator(mode="after")
    def validar_datos(self) -> "OrdenamientoRequest":
        _validar_catalogo(self.algoritmos)
        if self.datos is None:
            self._personalizada = False
            if self.n is None:
                raise ValueError("Envía `datos` (la lista a ordenar) o `n` para generarla.")
            self.datos = generador.generar_lista(self.n, self.distribucion, self.semilla)
        ordenamiento.validar(self.algoritmos, self.datos)
        return self


class ResultadoOrden(BaseModel):
    clave: str
    algoritmo: str
    complejidad: dict[str, str] = Field(..., description="Mejor, promedio y peor caso.")
    espacio: str
    estable: bool
    clase: str
    tiempo_ms: float
    memoria_kb: float = Field(..., description="Pico de memoria reservada (tracemalloc).")
    comparaciones: int
    intercambios: int = Field(
        ...,
        description="Intercambios o escrituras. En permutaciones: permutaciones probadas.",
    )
    correcto: bool = Field(..., description="La salida coincide con sorted().")
    explicacion: str


class OrdenamientoResponse(BaseModel):
    n: int
    distribucion: str = Field(..., description="`personalizada` si se enviaron `datos`.")
    datos_entrada: list[int | float]
    datos_ordenados: list[int | float]
    resultados: list[ResultadoOrden]
    ranking: list[str] = Field(..., description="Claves del más rápido al más lento.")
    explicacion: str
    explicacion_ia: bool = Field(False, description="True si la explicación la generó Gemini.")


class EscalabilidadRequest(BaseModel):
    algoritmos: list[AlgoritmoOrden] = Field(
        ..., min_length=2, description="Al menos 2 algoritmos del catálogo."
    )
    tamanos: list[int] = Field(
        ...,
        min_length=2,
        max_length=10,
        description="Tamaños n a medir (cada uno entre 1 y 50 000).",
    )
    distribucion: Distribucion = "aleatoria"
    semilla: int | None = 0

    @model_validator(mode="after")
    def validar_tamanos(self) -> "EscalabilidadRequest":
        _validar_catalogo(self.algoritmos)
        if any(not 1 <= n <= ordenamiento.MAX_N for n in self.tamanos):
            raise ValueError(f"Cada tamaño debe estar entre 1 y {ordenamiento.MAX_N}.")
        self.tamanos = sorted(set(self.tamanos))
        for clave in self.algoritmos:
            info = ordenamiento.CATALOGO[clave]
            if max(self.tamanos) > info["max_n"]:
                raise ValueError(
                    f"{info['nombre']} admite hasta {info['max_n']} elementos: su costo es "
                    f"{info['peor']}."
                )
        return self


class PuntoSerie(BaseModel):
    n: int
    tiempo_ms: float
    memoria_kb: float
    comparaciones: int


class EscalabilidadResponse(BaseModel):
    distribucion: str
    tamanos: list[int]
    algoritmos: list[dict] = Field(..., description="Metadatos teóricos de cada algoritmo.")
    series: dict[str, list[PuntoSerie]] = Field(
        ..., description="Por algoritmo, un punto por tamaño: listo para graficar."
    )
    explicacion: str
    explicacion_ia: bool = Field(False, description="True si la explicación la generó Gemini.")


# ---------------------------------------------------------------------------
# Ejemplos para Swagger (/docs), con el grafo de 10 nodos de la actividad
# ---------------------------------------------------------------------------

_GRAFO_10 = {
    "A": [["B", 15], ["C", 22], ["D", 10]],
    "B": [["E", 35], ["F", 18]],
    "C": [["E", 20], ["G", 45]],
    "D": [["F", 28], ["G", 30]],
    "E": [["H", 12], ["I", 25]],
    "F": [["H", 40], ["I", 15]],
    "G": [["I", 10], ["J", 50]],
    "H": [["J", 14]],
    "I": [["J", 8]],
    "J": [],
}

_COORDENADAS_10 = {
    "A": [1521, 193], "B": [1670, 546], "C": [566, 311], "D": [1814, 363], "E": [278, 801],
    "F": [1526, 986], "G": [1399, 1118], "H": [185, 1100], "I": [1032, 1225], "J": [721, 1295],
}

_NODOS_10 = list(_GRAFO_10)

EJEMPLOS = {
    "saltos": Example(
        summary="Grafo de 10 nodos, heurística por saltos",
        value={"lista_adyacencia": _GRAFO_10, "origen": "A", "destino": "J"},
    ),
    "euclidiana": Example(
        summary="Grafo de 10 nodos, heurística euclidiana",
        value={
            "lista_adyacencia": _GRAFO_10,
            "coordenadas": _COORDENADAS_10,
            "origen": "A",
            "destino": "J",
        },
    ),
    "matriz": Example(
        summary="Grafo de 10 nodos como matriz de adyacencia",
        value={
            "nodos": _NODOS_10,
            "matriz_adyacencia": [
                [dict(_GRAFO_10[u]).get(v, 0) for v in _NODOS_10] for u in _NODOS_10
            ],
            "origen": "A",
            "destino": "J",
        },
    ),
    "aristas": Example(
        summary="Vector de aristas con límite de nodos",
        value={
            "aristas": [[u, v, w] for u, vecinos in _GRAFO_10.items() for v, w in vecinos],
            "origen": "A",
            "destino": "J",
            "limite_nodos": 3,
        },
    ),
}


# Grafo de 5 nodos de las pruebas de la Actividad 13 (POST /graph/generate con
# n=5, densidad=0.7, semilla=5): sin dirección, cada arista aparece una vez.
_GRAFO_5 = {
    "A": [["B", 94], ["C", 28], ["D", 53]],
    "B": [["C", 36], ["D", 24], ["E", 99]],
    "C": [["D", 50], ["E", 21]],
    "D": [["E", 98]],
    "E": [],
}

EJEMPLOS_DIJKSTRA = {
    "grafo-5": Example(
        summary="Grafo de 5 nodos, A → E",
        value={"lista_adyacencia": _GRAFO_5, "dirigido": False, "origen": "A", "destino": "E"},
    ),
    "aristas": Example(
        summary="Vector de aristas dirigido",
        value={
            "aristas": [["A", "B", 4], ["A", "C", 1], ["C", "B", 2], ["B", "D", 5]],
            "origen": "A",
            "destino": "D",
        },
    ),
}

EJEMPLOS_TSP = {
    "grafo-5": Example(
        summary="Grafo de 5 nodos, ciclo desde A",
        value={"lista_adyacencia": _GRAFO_5, "dirigido": False, "origen": "A"},
    ),
}

EJEMPLOS_GENERAR = {
    "grafo-10": Example(
        summary="10 nodos, densidad 0.7 (el de las pruebas)",
        value={"n": 10, "densidad": 0.7, "semilla": 7},
    ),
    "completo-euclidiano": Example(
        summary="Grafo completo con pesos euclidianos",
        value={"n": 8, "densidad": 1, "pesos": "euclidianos", "semilla": 1},
    ),
}

EJEMPLOS_RECORRIDO = {
    "ruta": Example(
        summary="Grafo de 5 nodos, A → E",
        value={"lista_adyacencia": _GRAFO_5, "dirigido": False, "origen": "A", "destino": "E"},
    ),
    "alcance": Example(
        summary="Alcance máximo desde A (sin destino)",
        value={"lista_adyacencia": _GRAFO_10, "origen": "A"},
    ),
}

EJEMPLOS_HILL = {
    "saltos": Example(
        summary="Grafo de 10 nodos, heurística por saltos",
        value={"lista_adyacencia": _GRAFO_10, "origen": "A", "destino": "J"},
    ),
    "euclidiana": Example(
        summary="Grafo de 10 nodos, heurística euclidiana",
        value={
            "lista_adyacencia": _GRAFO_10,
            "coordenadas": _COORDENADAS_10,
            "origen": "A",
            "destino": "J",
        },
    ),
}

EJEMPLOS_COMPARAR = {
    "todos": Example(
        summary="Los 6 algoritmos sobre el grafo de 10 nodos",
        value={
            "lista_adyacencia": _GRAFO_10,
            "coordenadas": _COORDENADAS_10,
            "origen": "A",
            "destino": "J",
            "algoritmos": ["bfs", "dfs", "hill-climbing", "greedy", "astar", "dijkstra"],
        },
    ),
    "alcance": Example(
        summary="Alcance máximo con BFS y DFS",
        value={"lista_adyacencia": _GRAFO_10, "origen": "A", "algoritmos": ["bfs", "dfs"]},
    ),
}

EJEMPLOS_ORDENAMIENTO = {
    "generada": Example(
        summary="1000 elementos aleatorios, 4 algoritmos",
        value={
            "algoritmos": ["burbuja", "insercion", "merge", "quick"],
            "n": 1000,
            "distribucion": "aleatoria",
            "semilla": 1,
        },
    ),
    "propia": Example(
        summary="Lista propia, todo el catálogo",
        value={
            "algoritmos": [
                "burbuja", "seleccion", "insercion", "merge",
                "quick", "heap", "counting", "permutaciones",
            ],
            "datos": [5, 3, 8, 1, 9, 2, 7, 4],
        },
    ),
}

EJEMPLOS_ESCALABILIDAD = {
    "cuadraticos-vs-nlogn": Example(
        summary="O(n²) contra O(n log n)",
        value={
            "algoritmos": ["burbuja", "insercion", "merge", "quick", "heap"],
            "tamanos": [100, 500, 1000, 2000],
        },
    ),
}


# ---------------------------------------------------------------------------
# Módulo 1: expresión regular -> AFN-ε -> AFD
# ---------------------------------------------------------------------------

TablaTransicion = dict[str, dict[str, list[str]]]


class RegexRequest(BaseModel):
    regex: str = Field(
        ...,
        min_length=1,
        max_length=120,
        description="Expresión regular: literales, | * + ? ( ) y ε/λ para la cadena vacía. "
        "Con \\ se escapa un operador.",
        examples=["(a|b)*abb"],
    )
    cadenas: list[str] = Field(
        default_factory=list,
        max_length=50,
        description="Cadenas a probar en el AFD resultante (\"\" es λ).",
        examples=[["abb", "aabb", "ab", ""]],
    )

    @model_validator(mode="after")
    def validar_cadenas(self) -> "RegexRequest":
        if any(len(c) > 200 for c in self.cadenas):
            raise ValueError("Cada cadena puede tener a lo más 200 símbolos.")
        return self


class AFNEpsilon(BaseModel):
    infija: str = Field(..., description="La regex con la concatenación explícita (·).")
    postfija: str = Field(..., description="Notación postfija (shunting-yard).")
    tabla: TablaTransicion = Field(..., description="Transiciones; la columna λ son las ε.")
    estados: list[str]
    alfabeto: list[str]
    estado_inicial: str
    estados_finales: list[str]
    pasos: list[str] = Field(..., description="Fragmentos creados por Thompson, en orden.")


class PasoSubconjuntos(BaseModel):
    desde: str
    simbolo: str
    mover: str = Field(..., description="mover(D, a): estados alcanzados leyendo el símbolo.")
    clausura: str = Field(..., description="clausura-ε de mover(D, a).")
    hacia: str | None = Field(..., description="Estado del AFD destino; null si es ∅.")
    nuevo: bool = Field(..., description="True si ese conjunto se descubrió en este paso.")


class AFDConvertido(BaseModel):
    tabla: TablaTransicion
    estados: list[str]
    alfabeto: list[str]
    estado_inicial: str
    estados_finales: list[str]
    conjuntos: dict[str, list[str]] = Field(
        ..., description="Estado del AFD -> conjunto de estados del AFN-ε que representa."
    )
    pasos: list[PasoSubconjuntos]


class ResultadoRegex(BaseModel):
    cadena: str
    cadena_mostrada: str
    aceptada: bool
    coinciden: bool = Field(..., description="El AFN-ε y el AFD dieron la misma respuesta.")
    recorrido_afd: list[str] = Field(..., description="Estados del AFD visitados, en orden.")
    traza_afd: str = Field(..., description="Configuraciones (q, w) ⊢ (q', w') en el AFD.")
    transiciones_afd: list[str]
    traza_afn: str = Field(..., description="Conjuntos de estados del AFN-ε en cada paso.")
    camino_afn: str | None
    motivo: str


class RegexResponse(BaseModel):
    regex: str
    afn_e: AFNEpsilon
    afd: AFDConvertido
    resultados: list[ResultadoRegex]
    tiempo_ms: float = Field(..., description="Tiempo de la conversión completa (perf_counter).")
    memoria_kb: float = Field(..., description="Pico de memoria de la conversión (tracemalloc).")
    explicacion: str
    explicacion_ia: bool = False


# ---------------------------------------------------------------------------
# Módulo 3: prueba empírica del TSP (P vs NP)
# ---------------------------------------------------------------------------


class TSPEmpiricoRequest(BaseModel):
    n_min: int = Field(4, ge=3, le=10, description="Primer número de ciudades.")
    n_max: int = Field(9, ge=3, le=10, description="Último número de ciudades (máx. 10: O(n!)).")
    semilla: int | None = Field(0, description="Semilla para que los grafos sean reproducibles.")

    @model_validator(mode="after")
    def validar_rango(self) -> "TSPEmpiricoRequest":
        if self.n_min > self.n_max:
            raise ValueError("n_min no puede ser mayor que n_max.")
        return self


class PuntoTSP(BaseModel):
    n: int
    permutaciones: int = Field(..., description="Ciclos evaluados por la fuerza bruta: (n − 1)!.")
    fuerza_bruta_ms: float
    fuerza_bruta_kb: float
    voraz_ms: float
    voraz_kb: float
    costo_optimo: float
    costo_voraz: float | None
    error_voraz_pct: float = Field(..., description="(voraz − óptimo) / óptimo · 100.")
    ruta_optima: list[str]
    ruta_voraz: list[str]


class TSPEmpiricoResponse(BaseModel):
    fuerza_bruta: dict[str, str]
    voraz: dict[str, str]
    puntos: list[PuntoTSP]
    explicacion: str
    explicacion_ia: bool = False


# ---------------------------------------------------------------------------
# Módulo 4: corte de varillas
# ---------------------------------------------------------------------------


class VarillaRequest(BaseModel):
    precios: list[float] = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="precios[i] es el precio de un trozo de longitud i + 1. Longitudes sin "
        "precio valen 0.",
        examples=[[1, 5, 8, 9, 10, 17, 17, 20, 24, 30]],
    )
    n: int = Field(..., ge=0, le=1000, description="Longitud de la varilla.", examples=[10])

    @model_validator(mode="after")
    def validar_precios(self) -> "VarillaRequest":
        if any(p < 0 for p in self.precios):
            raise ValueError("Los precios no pueden ser negativos.")
        return self


class MetodoVarilla(BaseModel):
    algoritmo: str
    complejidad: str
    ejecutado: bool = True
    ingreso: float | None = None
    llamadas: int | None = Field(None, description="Llamadas recursivas (solo recursión).")
    operaciones: int | None = Field(None, description="Evaluaciones p[i] + r[j − i] (tabulación).")
    tiempo_ms: float | None = None
    memoria_kb: float | None = None
    motivo: str | None = None


class VarillaResponse(BaseModel):
    n: int
    precios: list[float]
    ingreso_maximo: float
    cortes: list[int] = Field(..., description="Tamaños de los trozos del corte óptimo.")
    reconstruccion: list[str] = Field(..., description="Pasos para reconstruir los cortes con s.")
    tabla_r: list[float] = Field(..., description="r[j]: ingreso máximo para longitud j.")
    tabla_s: list[int] = Field(..., description="s[j]: primer corte óptimo para longitud j.")
    tabulado: MetodoVarilla
    recursivo: MetodoVarilla
    coinciden: bool | None = Field(..., description="null si la recursión se omitió.")
    explicacion: str
    explicacion_ia: bool = False


class VarillaEscalabilidadRequest(BaseModel):
    precios: list[float] = Field(
        default_factory=lambda: [1, 5, 8, 9, 10, 17, 17, 20, 24, 30],
        min_length=1,
        max_length=1000,
    )
    n_max: int = Field(20, ge=2, le=22, description="Mayor longitud medida (la recursión es O(2ⁿ)).")

    @model_validator(mode="after")
    def validar_precios(self) -> "VarillaEscalabilidadRequest":
        if any(p < 0 for p in self.precios):
            raise ValueError("Los precios no pueden ser negativos.")
        return self


class PuntoVarilla(BaseModel):
    n: int
    recursivo_ms: float | None
    llamadas: int | None
    tabulado_ms: float
    operaciones: int


class VarillaEscalabilidadResponse(BaseModel):
    puntos: list[PuntoVarilla]
    explicacion: str
    explicacion_ia: bool = False


# ---------------------------------------------------------------------------
# Módulo 5: algoritmos probabilísticos
# ---------------------------------------------------------------------------

MAX_ENTERO_JS = 9_007_199_254_740_991  # 2⁵³ − 1: mayor entero exacto en JavaScript


class MillerRabinRequest(BaseModel):
    n: int = Field(..., ge=0, le=MAX_ENTERO_JS, description="Número a probar.", examples=[561])
    k: int = Field(5, ge=1, le=64, description="Rondas (bases aleatorias independientes).")
    semilla: int | None = Field(None, description="Semilla de las bases; null = aleatoria.")


class RondaMR(BaseModel):
    ronda: int
    base: int
    secuencia: list[int] = Field(..., description="a^d, a^(2d), … mod n calculados.")
    pasa: bool = Field(..., description="False: la base es testigo de que n es compuesto.")


class MillerRabinResponse(BaseModel):
    n: int
    k: int
    algoritmo: str
    tipo: str
    complejidad: str
    probable_primo: bool
    d: int | None
    s: int | None
    rondas: list[RondaMR]
    motivo: str
    es_primo_real: bool = Field(..., description="Verificación exacta (MR determinista).")
    correcto: bool | None
    cota_error: float = Field(..., description="4⁻ᵏ: cota de la probabilidad de error.")
    fraccion_mentirosos: float | None = Field(
        None, description="Fracción exacta de bases mentirosas (solo compuestos impares ≤ 20 000)."
    )
    tiempo_ms: float
    memoria_kb: float
    explicacion: str
    explicacion_ia: bool = False


class QuicksortRequest(BaseModel):
    datos: list[int | float] | None = Field(
        None, max_length=50_000, description="Datos a ordenar; si no vienen se generan con n."
    )
    n: int = Field(2000, ge=1, le=50_000)
    distribucion: Literal["aleatoria", "ordenada", "inversa", "casi_ordenada"] = "ordenada"
    repeticiones: int = Field(10, ge=2, le=30, description="Corridas del quicksort aleatorizado.")
    semilla: int | None = None


class CorridaLV(BaseModel):
    corrida: int
    tiempo_ms: float
    memoria_kb: float
    comparaciones: int
    profundidad: int
    correcto: bool


class ParticionQS(BaseModel):
    nivel: int
    rango: list[int]
    pivote: int | float
    izquierda: int
    derecha: int


class ResumenLV(BaseModel):
    algoritmo: str
    tipo: str
    complejidad: str
    corridas: list[CorridaLV]
    tiempo_min_ms: float
    tiempo_prom_ms: float
    tiempo_max_ms: float
    comparaciones_min: int
    comparaciones_prom: float
    comparaciones_max: int
    todas_correctas: bool
    particiones_primera_corrida: list[ParticionQS]


class ResultadoDeterminista(BaseModel):
    algoritmo: str
    tipo: str
    complejidad: str
    tiempo_ms: float
    memoria_kb: float
    comparaciones: int
    profundidad: int
    correcto: bool
    particiones: list[ParticionQS]


class QuicksortResponse(BaseModel):
    n: int
    distribucion: str
    comparaciones_esperadas: float = Field(..., description="≈ 1.39 · n · log₂ n.")
    aleatorizado: ResumenLV
    determinista: ResultadoDeterminista | None = Field(
        ..., description="null si n > 5000 (su O(n²) tardaría demasiado)."
    )
    explicacion: str
    explicacion_ia: bool = False


class BenchmarkProbRequest(BaseModel):
    compuesto: int = Field(
        1891, ge=9, le=20_000, description="Compuesto impar con el que se mide el error de Miller-Rabin."
    )
    k_max: int = Field(8, ge=1, le=20)
    ensayos: int = Field(20_000, ge=100, le=100_000, description="Pruebas de Miller-Rabin por cada k.")
    tamanos: list[int] = Field(
        default_factory=lambda: [1000, 5000, 10_000, 20_000],
        min_length=2,
        max_length=8,
        description="Tamaños N (cada uno ≤ 50 000) para medir el tiempo.",
    )
    k_tiempo: int = Field(10, ge=1, le=40, description="Rondas usadas en la medición de tiempo.")
    semilla: int | None = 0

    @model_validator(mode="after")
    def validar(self) -> "BenchmarkProbRequest":
        from core import probabilistas

        if self.compuesto % 2 == 0 or probabilistas.es_primo_exacto(self.compuesto):
            raise ValueError("`compuesto` debe ser un número compuesto impar.")
        if any(not 10 <= n <= 50_000 for n in self.tamanos):
            raise ValueError("Cada tamaño N debe estar entre 10 y 50 000.")
        self.tamanos = sorted(set(self.tamanos))
        return self


class PuntoErrorK(BaseModel):
    k: int
    error_empirico: float
    error_teorico: float = Field(..., description="(fracción de mentirosos)^k.")
    cota: float = Field(..., description="4⁻ᵏ.")
    fallos: int


class PuntoTiempoN(BaseModel):
    n: int
    miller_rabin_ms: float
    quicksort_prom_ms: float
    quicksort_min_ms: float
    quicksort_max_ms: float


class BenchmarkProbResponse(BaseModel):
    compuesto: int
    fraccion_mentirosos: float
    ensayos: int
    error_vs_k: list[PuntoErrorK]
    tiempo_vs_n: list[PuntoTiempoN]
    explicacion: str
    explicacion_ia: bool = False


# ---------------------------------------------------------------------------
# Módulo 1: cadenas, lenguajes y autómatas
# ---------------------------------------------------------------------------

MAX_LONGITUD_CADENA = 1_000
MAX_ELEMENTOS_LENGUAJE = 200
MAX_RESULTADO = 100_000

Cadena = Annotated[str, Field(max_length=MAX_LONGITUD_CADENA)]


class ConcatenarRequest(BaseModel):
    a: Cadena = Field(..., examples=["ab"])
    b: Cadena = Field(..., examples=["ba"])


class UnirRequest(BaseModel):
    cadenas: list[Cadena] = Field(..., max_length=MAX_ELEMENTOS_LENGUAJE, examples=[["ab", "c", "d"]])


class PotenciaRequest(BaseModel):
    cadena: Cadena = Field(..., examples=["ab"])
    n: int = Field(..., ge=0, le=10_000, examples=[3])

    @model_validator(mode="after")
    def validar_tamano(self) -> "PotenciaRequest":
        if len(self.cadena) * self.n > MAX_RESULTADO:
            raise ValueError(
                f"|w|·n = {len(self.cadena) * self.n} supera el máximo de {MAX_RESULTADO} símbolos."
            )
        return self


class CadenaResponse(BaseModel):
    resultado: str
    explicacion: str
    explicacion_ia: bool = False


Lenguaje = Annotated[list[Cadena], Field(max_length=MAX_ELEMENTOS_LENGUAJE)]


class DosLenguajesRequest(BaseModel):
    L: Lenguaje = Field(..., examples=[["a", "ab"]])
    M: Lenguaje = Field(..., examples=[["b", "ab"]])


class ComplementoRequest(BaseModel):
    L: Lenguaje = Field(..., examples=[["a", "ab"]])
    alfabeto: list[Annotated[str, Field(min_length=1, max_length=5)]] = Field(
        ..., min_length=1, max_length=10, examples=[["a", "b"]]
    )
    max_length: int = Field(..., ge=0, le=12, examples=[2])

    @model_validator(mode="after")
    def validar_universo(self) -> "ComplementoRequest":
        k = len(set(self.alfabeto))
        universo = sum(k**i for i in range(self.max_length + 1))
        if universo > MAX_RESULTADO:
            raise ValueError(
                f"Σ* acotado a longitud {self.max_length} tendría {universo} cadenas "
                f"(máximo {MAX_RESULTADO}); reduce max_length o el alfabeto."
            )
        return self


class ClausuraKleeneRequest(BaseModel):
    L: Lenguaje = Field(..., examples=[["a", "bb"]])
    max_elementos: int = Field(8, ge=1, le=500)


class LenguajeResponse(BaseModel):
    resultado: list[str]
    explicacion: str
    explicacion_ia: bool = False


class ResultadoCadenaAutomata(BaseModel):
    cadena: str
    cadena_mostrada: str
    aceptada: bool
    estado_final_alcanzado: str | None = Field(None, description="Solo AFD.")
    estados_alcanzados: list[str] | None = Field(None, description="Solo AFND.")
    estados_finales_alcanzados: list[str] | None = Field(None, description="Solo AFND.")
    notacion: str = Field(..., description="Traza de estados (configuraciones o conjuntos).")
    transiciones: list[str]
    camino_aceptacion: str | None = Field(None, description="Solo AFND: un camino que acepta.")
    motivo: str | None
    explicacion: str


class AutomataResponse(BaseModel):
    tipo: str = Field(..., description="AFD, AFND o AFND-λ.")
    estados: list[str]
    alfabeto: list[str]
    estado_inicial: str
    estados_finales: list[str]
    resultados: list[ResultadoCadenaAutomata]
    explicacion: str
    explicacion_ia: bool = False


# ---------------------------------------------------------------------------
# Módulo 3: análisis de complejidad (formato=json)
# ---------------------------------------------------------------------------


class LineaComplejidad(BaseModel):
    linea: int
    codigo: str
    complejidad: str
    cuenta: bool = Field(..., description="False si la línea no se considera en el caso analizado.")
    nota: str | None


class FuncionComplejidad(BaseModel):
    nombre: str
    linea: int | None
    lineas: list[LineaComplejidad]
    suma: str
    suma_agrupada: str
    recurrencia: str | None
    complejidad: str


class ProgramaComplejidad(BaseModel):
    suma: str
    suma_agrupada: str
    complejidad: str
    funciones_mayor_grado: list[str]


class ComplejidadResponse(BaseModel):
    archivo: str
    caso: str
    notacion: str
    funciones: list[FuncionComplejidad]
    programa: ProgramaComplejidad
    archivo_anotado: str
    explicacion: str
    explicacion_ia: bool = False

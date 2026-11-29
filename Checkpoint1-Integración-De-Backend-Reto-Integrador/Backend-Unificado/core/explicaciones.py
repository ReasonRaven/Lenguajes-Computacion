"""Capa de interpretación y explicabilidad.

Cada endpoint agrega a su respuesta un campo `explicacion`: un texto que
describe qué pasó con *esos* datos (el proceso) y la base teórica que lo
sustenta, para que un usuario no especializado entienda el resultado.

El texto lo genera un modelo de Google Gemini en el momento (`core/ia.py`) a partir de
los datos concretos y de `TEORIA`, la base teórica de cada operación o
algoritmo. Si la IA no está disponible (sin `GEMINI_API_KEY`, sin red, error
de la API), se usa una plantilla que combina `TEORIA` con los datos. El campo
`explicacion_ia` indica cuál de los dos se usó.
"""

from core import ia
from core.automatas import mostrar_cadena

TEORIA: dict[str, str] = {
    # Módulo 1: cadenas y lenguajes
    "concatenar": "La concatenación de dos cadenas w·v pone los símbolos de v después de "
    "los de w; |wv| = |w| + |v| y λ es su elemento neutro (wλ = w).",
    "unir": "Concatenar varias cadenas en orden es aplicar la concatenación de forma "
    "asociativa: (w₁w₂)w₃ = w₁(w₂w₃).",
    "potencia": "La potencia wⁿ es w concatenada consigo misma n veces; por definición "
    "w⁰ = λ (la cadena vacía) y |wⁿ| = n·|w|.",
    "union": "Un lenguaje es un conjunto de cadenas. L ∪ M contiene las cadenas que están "
    "en L, en M o en ambos.",
    "interseccion": "L ∩ M contiene solo las cadenas que pertenecen a ambos lenguajes.",
    "diferencia": "L − M contiene las cadenas de L que no están en M.",
    "concatenacion": "LM = {wv : w ∈ L, v ∈ M}: cada cadena de L seguida de cada cadena de "
    "M, por lo que |LM| ≤ |L|·|M|.",
    "complemento": "El complemento L̄ = Σ* − L son todas las cadenas sobre el alfabeto que "
    "no están en L. Σ* es infinito, así que se acota a una longitud máxima.",
    "clausura_kleene": "La clausura de Kleene L* = L⁰ ∪ L¹ ∪ L² ∪ … reúne todas las "
    "concatenaciones de cero o más cadenas de L; siempre contiene λ y es infinita si L "
    "tiene alguna cadena no vacía, por eso se listan solo los primeros elementos.",
    "AFD": "Un AFD M = (Q, Σ, δ, q₀, F) tiene exactamente un estado siguiente por símbolo. "
    "Una cadena w se acepta si la función de transición extendida δ*(q₀, w) termina en un "
    "estado de F.",
    "AFND": "En un AFND δ devuelve un conjunto de estados: el autómata 'está' en varios "
    "estados a la vez. Una cadena se acepta si el conjunto alcanzado contiene al menos un "
    "estado final.",
    "AFND-λ": "En un AFND-λ (AFND-ε) también hay transiciones λ, que se toman sin leer "
    "símbolos. Antes y después de cada símbolo se calcula la clausura-λ: todos los estados "
    "alcanzables solo con λ. Se acepta si el conjunto final contiene un estado de F.",
    # Módulo 2: grafos
    "bfs": "BFS es búsqueda no informada: explora por niveles con una cola FIFO. Es "
    "completa y encuentra la ruta con menos aristas, pero ignora los pesos. Costo "
    "O(V + E).",
    "dfs": "DFS es búsqueda no informada: avanza por una rama con una pila LIFO hasta el "
    "fondo y luego retrocede (backtracking). Usa poca memoria, pero la ruta que encuentra "
    "depende del orden de los vecinos y no es óptima. Costo O(V + E).",
    "hill-climbing": "Hill-Climbing es búsqueda local: solo guarda el nodo actual y se "
    "mueve al vecino con mejor heurística mientras mejore. Es muy barato, pero es "
    "incompleto: puede atorarse en óptimos locales o mesetas aunque exista camino.",
    "greedy": "La búsqueda voraz expande el nodo con menor h(n) (f(n) = h(n)): va hacia "
    "donde la heurística dice que está el destino. Es rápida pero no garantiza la ruta "
    "de menor costo. O(b^m) en el peor caso.",
    "astar": "A* expande el nodo con menor f(n) = g(n) + h(n): costo real acumulado más "
    "la estimación de lo que falta. Si h nunca sobreestima (admisible), la primera vez "
    "que llega al destino lo hace por la ruta de menor costo. O(b^d).",
    "dijkstra": "Dijkstra resuelve el camino de menor costo con pesos no negativos: fija "
    "siempre el nodo de la frontera con menor distancia acumulada y relaja sus aristas. "
    "Es un problema en P: O((V + E) log V) con cola de prioridad.",
    "tsp": "El agente viajero (TSP) busca el ciclo más barato que visita todos los nodos "
    "una vez. Es NP-difícil: Held-Karp da el óptimo con programación dinámica en "
    "O(n²·2ⁿ), tiempo exponencial.",
    "tsp-greedy": "La heurística del vecino más cercano resuelve el TSP de forma "
    "aproximada en O(n²): avanza siempre por la arista más barata a un nodo no visitado. "
    "Es polinomial, pero no garantiza el óptimo.",
    "generar": "El generador crea un ciclo que pasa por todos los nodos (garantiza que el "
    "grafo es conexo y que el TSP tiene solución) y agrega aristas al azar según la "
    "densidad. Con la misma semilla se obtiene el mismo grafo.",
    # Módulo 3: complejidad y benchmark
    "complejidad": "El análisis asintótico cuenta cuántas veces se ejecuta cada línea en "
    "función del tamaño n de la entrada. Big-O acota el peor caso por arriba y Big-Ω el "
    "mejor caso por abajo; en una suma domina el término de mayor grado.",
    "clases": "P son los problemas que se resuelven en tiempo polinomial; NP, los que se "
    "verifican en tiempo polinomial dado un certificado; NSPACE(f(n)), los que una máquina "
    "no determinista resuelve con f(n) de memoria. Ordenar está en P (O(n log n)) y en "
    "espacio O(n), así que también está en NP y en NSPACE(n). Verificar que una lista "
    "está ordenada toma O(n).",
    "tsp_empirico": "El TSP es NP-difícil: no se conoce un algoritmo polinomial exacto. La "
    "fuerza bruta prueba los (n − 1)! ciclos, así que pasar de n a n + 1 nodos multiplica el "
    "trabajo por n. El vecino más cercano es O(n²): escala bien, pero su ciclo puede ser más "
    "caro que el óptimo. Es el intercambio típico de P vs NP: exactitud contra tiempo.",
    # Módulo 1: expresiones regulares
    "regex": "Por el teorema de Kleene, toda expresión regular describe un lenguaje que "
    "reconoce un autómata finito. La construcción de Thompson arma un AFN-ε con fragmentos "
    "de dos estados por literal unidos con transiciones ε (concatenación, unión y cerradura). "
    "La construcción de subconjuntos lo convierte en un AFD equivalente: cada estado del AFD "
    "es un conjunto de estados del AFN-ε, D₀ = clausura-ε(q₀) y δ(D, a) = "
    "clausura-ε(mover(D, a)). Un estado del AFD es final si contiene un final del AFN-ε.",
    # Módulo 4: programación dinámica
    "varillas": "El corte de varillas tiene subestructura óptima: r(n) = max(p[i] + r(n − i)). "
    "La recursión ingenua recalcula los mismos subproblemas y hace 2ⁿ llamadas, O(2ⁿ). La "
    "programación dinámica por tabulación resuelve cada longitud una sola vez de menor a "
    "mayor: n(n + 1)/2 evaluaciones, O(n²). La tabla s guarda el primer corte óptimo de cada "
    "longitud y permite reconstruir los cortes exactos.",
    # Módulo 5: algoritmos probabilísticos
    "miller_rabin": "Miller-Rabin es un algoritmo Monte Carlo: su tiempo es fijo, O(k log³ n), "
    "pero puede equivocarse. Escribe n − 1 = d·2ˢ y para una base a revisa la secuencia a^d, "
    "a^(2d), …, a^(2ˢ⁻¹d) mod n. Si n es primo, esa secuencia empieza en 1 o pasa por n − 1. "
    "Si no lo hace, a es testigo y n es compuesto con certeza. Si n es compuesto, a lo más 1/4 "
    "de las bases mienten, así que con k rondas independientes el error es ≤ 4⁻ᵏ.",
    "quicksort_lv": "Quicksort aleatorizado es un algoritmo Las Vegas: su respuesta siempre es "
    "correcta y lo aleatorio es el tiempo. Al escoger el pivote al azar, ninguna entrada fija "
    "provoca su peor caso: el número esperado de comparaciones es ~1.39 n log₂ n, O(n log n). "
    "El quicksort determinista con el primer elemento como pivote cae en O(n²) con datos ya "
    "ordenados.",
}


def _cadena(w: str) -> str:
    return mostrar_cadena(w) if w == "" else f"'{w}'"


def _conjunto(elementos: list[str], maximo: int = 8) -> str:
    vistos = [_cadena(w) for w in elementos[:maximo]]
    if len(elementos) > maximo:
        vistos.append("…")
    return "{" + ", ".join(vistos) + "}"


def _explicar(respaldo: str, tarea: str, datos: dict, teoria: str) -> dict:
    """Pide la explicación a Gemini; si no está disponible, usa la plantilla."""
    texto = ia.generar(tarea, datos, teoria)
    return {"explicacion": texto or respaldo, "explicacion_ia": texto is not None}


# ---------------------------------------------------------------------------
# Módulo 1
# ---------------------------------------------------------------------------


def _respaldo_cadena(operacion: str, resultado: str, **datos) -> str:
    if operacion == "concatenar":
        proceso = (
            f"{_cadena(datos['a'])} · {_cadena(datos['b'])} = {_cadena(resultado)} "
            f"(longitud {len(datos['a'])} + {len(datos['b'])} = {len(resultado)})."
        )
    elif operacion == "unir":
        proceso = (
            f"Se concatenaron {len(datos['cadenas'])} cadenas en orden: "
            f"{' · '.join(_cadena(c) for c in datos['cadenas']) or 'λ'} = {_cadena(resultado)}."
        )
    else:
        proceso = (
            f"{_cadena(datos['cadena'])}^{datos['n']} = {_cadena(resultado)} "
            f"(longitud {datos['n']} · {len(datos['cadena'])} = {len(resultado)})."
        )
    return f"{proceso} {TEORIA[operacion]}"


def cadena(operacion: str, resultado: str, **datos) -> dict:
    return _explicar(
        _respaldo_cadena(operacion, resultado, **datos),
        f"Explica la operación con cadenas '{operacion}'. Una cadena vacía es λ.",
        {"entrada": datos, "resultado": resultado, "longitud_resultado": len(resultado)},
        TEORIA[operacion],
    )


def lenguaje(operacion: str, resultado: list[str], **datos) -> dict:
    L, M = datos.get("L", []), datos.get("M")
    entrada = f"L = {_conjunto(L)}" + (f" y M = {_conjunto(M)}" if M is not None else "")
    respaldo = (
        f"Con {entrada} se obtuvieron {len(resultado)} cadena(s): {_conjunto(resultado)}. "
        f"{TEORIA[operacion]}"
    )
    return _explicar(
        respaldo,
        f"Explica la operación con lenguajes '{operacion}'. La cadena vacía \"\" es λ.",
        {"entrada": datos, "resultado": resultado, "cantidad_resultado": len(resultado)},
        TEORIA[operacion],
    )


def _tipo_automata(tipo: str) -> str:
    return "AFND-λ" if "λ" in tipo else ("AFND" if tipo.startswith("AFND") else "AFD")


def _respaldo_automata_cadena(tipo: str, estado_inicial: str, r: dict) -> str:
    """Explicación de plantilla de una sola cadena evaluada."""
    w = _cadena(r["cadena"])
    if tipo == "AFD":
        if r["estado_final_alcanzado"] is None:
            return f"{w} se rechaza: {r['motivo']}"
        q = r["estado_final_alcanzado"]
        if r["aceptada"]:
            return f"{w} ∈ L(M) porque δ*({estado_inicial}, {w}) = {q} y {q} ∈ F."
        return f"{w} ∉ L(M) porque δ*({estado_inicial}, {w}) = {q} y {q} ∉ F."

    alcanzados = "{" + ", ".join(r["estados_alcanzados"]) + "}"
    if r["aceptada"]:
        return (
            f"{w} ∈ L(M): el conjunto alcanzado {alcanzados} contiene el/los estado(s) "
            f"final(es) {', '.join(r['estados_finales_alcanzados'])}."
        )
    return f"{w} ∉ L(M): {r['motivo']}"


def _respaldo_automata(tipo: str, resultados: list[dict]) -> str:
    aceptadas = [_cadena(r["cadena"]) for r in resultados if r["aceptada"]]
    rechazadas = [_cadena(r["cadena"]) for r in resultados if not r["aceptada"]]
    proceso = (
        f"Se evaluaron {len(resultados)} cadena(s) en un {tipo}: "
        f"aceptadas {', '.join(aceptadas) or 'ninguna'}; "
        f"rechazadas {', '.join(rechazadas) or 'ninguna'}."
    )
    return f"{proceso} {TEORIA[_tipo_automata(tipo)]}"


def automata(
    tipo: str, estado_inicial: str, estados_finales: list[str], resultados: list[dict]
) -> tuple[dict, list[str]]:
    """Explicación general y una por cadena, generadas en una sola llamada."""
    respuesta = ia.generar_json(
        f"Explica la evaluación de cadenas en un {tipo}. En 'general' resume cuáles se "
        "aceptaron y cuáles no y por qué; en 'cadenas' explica cada cadena (por qué se "
        "acepta o se rechaza, mencionando el estado o conjunto de estados alcanzado). "
        "La cadena vacía \"\" es λ.",
        {
            "tipo": tipo,
            "estado_inicial": estado_inicial,
            "estados_finales": estados_finales,
            "resultados": resultados,
        },
        TEORIA[_tipo_automata(tipo)],
        "cadenas",
        len(resultados),
    )
    if respuesta is not None:
        return {"explicacion": respuesta["general"], "explicacion_ia": True}, respuesta["cadenas"]
    return (
        {"explicacion": _respaldo_automata(tipo, resultados), "explicacion_ia": False},
        [_respaldo_automata_cadena(tipo, estado_inicial, r) for r in resultados],
    )


# ---------------------------------------------------------------------------
# Módulo 2
# ---------------------------------------------------------------------------


def algoritmo_grafo(clave: str, resultado: dict, heuristica: dict | None = None) -> dict:
    proceso = resultado["motivo"]
    if resultado.get("ruta"):
        proceso += f" Ruta: {' → '.join(resultado['ruta'])}."
    if heuristica is not None:
        proceso += f" Heurística usada: {heuristica['formula']}."
    datos = {"resultado": resultado}
    if heuristica is not None:
        datos["heuristica"] = heuristica
    return _explicar(
        f"{proceso} {TEORIA[clave]}",
        f"Explica el resultado del algoritmo '{clave}' sobre un grafo: qué ruta o recorrido "
        "encontró (o por qué no encontró solución), su costo y cómo lo explica la forma de "
        "trabajar del algoritmo.",
        datos,
        TEORIA[clave],
    )


def _respaldo_comparacion(resultado: dict) -> str:
    tabla = {fila["clave"]: fila for fila in resultado["tabla"]}
    partes = []
    if resultado["mejor"]:
        mejor = tabla[resultado["mejor"]]
        partes.append(
            f"La ruta más barata la dio {mejor['algoritmo']} (costo {mejor['costo']:g})."
        )
        caros = [
            f"{f['algoritmo']} ({f['costo']:g})"
            for f in resultado["tabla"]
            if f["costo"] is not None and f["costo"] > mejor["costo"]
        ]
        if caros:
            partes.append(f"Encontraron rutas más caras: {', '.join(caros)}.")
    sin_ruta = [f["algoritmo"] for f in resultado["tabla"] if not f["solucion"]]
    if sin_ruta:
        partes.append(f"No llegaron al destino: {', '.join(sin_ruta)}.")
    partes.append(f"El más rápido fue {tabla[resultado['mas_rapido']]['algoritmo']}.")
    partes.append(_TEORIA_COMPARACION)
    return " ".join(partes)


_TEORIA_COMPARACION = (
    "Todos se ejecutaron con el mismo grafo. Dijkstra y A* (con heurística admisible) "
    "garantizan el costo mínimo; BFS minimiza el número de aristas; DFS, la búsqueda "
    "voraz y Hill-Climbing son más baratos pero no garantizan el óptimo."
)


def comparacion(resultado: dict) -> dict:
    claves = [fila["clave"] for fila in resultado["tabla"]]
    return _explicar(
        _respaldo_comparacion(resultado),
        "Explica la comparación de algoritmos de ruta ejecutados sobre el mismo grafo, "
        "origen y destino: cuál dio la ruta más barata, cuál fue el más rápido, cuáles no "
        "llegaron y por qué se comportan así.",
        resultado,
        " ".join([_TEORIA_COMPARACION, *(TEORIA[c] for c in claves if c in TEORIA)]),
    )


def generar_grafo(grafo: dict) -> dict:
    return _explicar(
        TEORIA["generar"],
        "Explica el grafo sintético que se acaba de generar: cuántos nodos y aristas tiene, "
        "su densidad, si es dirigido y para qué sirve la semilla.",
        {k: v for k, v in grafo.items() if k not in ("lista_adyacencia", "coordenadas")},
        TEORIA["generar"],
    )


# ---------------------------------------------------------------------------
# Módulo 3
# ---------------------------------------------------------------------------


def complejidad(resultado: dict) -> dict:
    programa = resultado["programa"]
    caso = "peor" if resultado["caso"] == "peor" else "mejor"
    respaldo = (
        f"En el {caso} caso el programa es {programa['complejidad']}: lo determinan "
        f"{', '.join(programa['funciones_mayor_grado'])}. {TEORIA['complejidad']}"
    )
    return _explicar(
        respaldo,
        f"Explica el análisis de complejidad del programa en el {caso} caso: qué complejidad "
        "total tiene, qué funciones o líneas la determinan y por qué.",
        {
            clave: resultado[clave]
            for clave in ("archivo", "caso", "notacion", "programa", "funciones")
            if clave in resultado
        },
        TEORIA["complejidad"],
    )


def _respaldo_ordenamiento(n: int, resultados: list[dict], ranking: list[str]) -> str:
    por_clave = {r["clave"]: r for r in resultados}
    rapido, lento = por_clave[ranking[0]], por_clave[ranking[-1]]
    proceso = (
        f"Se ordenaron los mismos {n} elementos con {len(resultados)} algoritmos. "
        f"El más rápido fue {rapido['algoritmo']} ({rapido['tiempo_ms']:g} ms, "
        f"{rapido['complejidad']['promedio']}) y el más lento {lento['algoritmo']} "
        f"({lento['tiempo_ms']:g} ms, {lento['complejidad']['promedio']})."
    )
    return f"{proceso} {TEORIA['clases']}"


def ordenamiento(
    n: int, distribucion: str, resultados: list[dict], ranking: list[str]
) -> tuple[dict, list[str]]:
    """Explicación general y una por algoritmo, generadas en una sola llamada.

    Cada fila de `resultados` trae en `explicacion` la idea del algoritmo, que se usa
    como respaldo."""
    respuesta = ia.generar_json(
        f"Explica la comparación de algoritmos de ordenamiento sobre los mismos {n} "
        f"elementos (distribución: {distribucion}). En 'general' resume quién fue más rápido "
        "y más lento y por qué, relacionándolo con su complejidad; en 'algoritmos' explica "
        "el desempeño medido de cada algoritmo (tiempo, comparaciones, intercambios) según "
        "cómo trabaja.",
        {"n": n, "distribucion": distribucion, "ranking": ranking, "resultados": resultados},
        TEORIA["clases"],
        "algoritmos",
        len(resultados),
    )
    if respuesta is not None:
        return (
            {"explicacion": respuesta["general"], "explicacion_ia": True},
            respuesta["algoritmos"],
        )
    return (
        {"explicacion": _respaldo_ordenamiento(n, resultados, ranking), "explicacion_ia": False},
        [r["explicacion"] for r in resultados],
    )


def _respaldo_escalabilidad(series: dict[str, list[dict]], nombres: dict[str, str]) -> str:
    partes = []
    for clave, puntos in series.items():
        if len(puntos) >= 2 and puntos[0]["tiempo_ms"] > 0:
            factor_n = puntos[-1]["n"] / puntos[0]["n"]
            factor_t = puntos[-1]["tiempo_ms"] / puntos[0]["tiempo_ms"]
            partes.append(
                f"{nombres[clave]}: n creció ×{factor_n:g} y el tiempo ×{factor_t:.1f}"
            )
    proceso = (
        "Crecimiento observado: " + "; ".join(partes) + ". "
        if partes
        else ""
    )
    return f"{proceso}{_TEORIA_ESCALABILIDAD} {TEORIA['clases']}"


_TEORIA_ESCALABILIDAD = (
    "Si n se multiplica por c, un algoritmo O(n²) tarda ~c² veces más y uno "
    "O(n log n) un poco más de c veces: esa diferencia es la que muestra la gráfica."
)


def escalabilidad(
    series: dict[str, list[dict]], nombres: dict[str, str], distribucion: str
) -> dict:
    return _explicar(
        _respaldo_escalabilidad(series, nombres),
        "Explica cómo creció el tiempo de cada algoritmo de ordenamiento al aumentar n "
        f"(distribución: {distribucion}), comparando el crecimiento observado con el "
        "esperado por su complejidad.",
        {"distribucion": distribucion, "nombres": nombres, "series": series},
        f"{_TEORIA_ESCALABILIDAD} {TEORIA['clases']}",
    )


# ---------------------------------------------------------------------------
# Módulo 1: expresión regular -> AFN-ε -> AFD
# ---------------------------------------------------------------------------


def regex(resultado: dict) -> dict:
    afn, dfa = resultado["afn_e"], resultado["afd"]
    aceptadas = [_cadena(r["cadena"]) for r in resultado["resultados"] if r["aceptada"]]
    rechazadas = [_cadena(r["cadena"]) for r in resultado["resultados"] if not r["aceptada"]]
    respaldo = (
        f"La expresión {resultado['regex']} en notación postfija es {afn['postfija']}. "
        f"Thompson generó un AFN-ε de {len(afn['estados'])} estados y la construcción de "
        f"subconjuntos lo redujo a un AFD de {len(dfa['estados'])} estados "
        f"(finales: {', '.join(dfa['estados_finales']) or 'ninguno'}). "
    )
    if resultado["resultados"]:
        respaldo += (
            f"Aceptadas: {', '.join(aceptadas) or 'ninguna'}; "
            f"rechazadas: {', '.join(rechazadas) or 'ninguna'}. "
        )
    return _explicar(
        respaldo + TEORIA["regex"],
        "Explica cómo se convirtió la expresión regular en un AFN-ε (Thompson) y después en "
        "un AFD (subconjuntos), cuántos estados tiene cada uno y por qué cada cadena se "
        "aceptó o se rechazó según la traza de estados del AFD. La cadena vacía \"\" es λ.",
        {
            "regex": resultado["regex"],
            "postfija": afn["postfija"],
            "estados_afn_e": len(afn["estados"]),
            "estados_afd": len(dfa["estados"]),
            "conjuntos_afd": dfa["conjuntos"],
            "finales_afd": dfa["estados_finales"],
            "resultados": [
                {k: r[k] for k in ("cadena", "aceptada", "traza_afd", "motivo")}
                for r in resultado["resultados"]
            ],
        },
        TEORIA["regex"],
    )


# ---------------------------------------------------------------------------
# Módulo 3: TSP empírico
# ---------------------------------------------------------------------------


def tsp_empirico(puntos: list[dict]) -> dict:
    primero, ultimo = puntos[0], puntos[-1]
    peor = max(puntos, key=lambda p: p["error_voraz_pct"])
    factor = (
        ultimo["fuerza_bruta_ms"] / primero["fuerza_bruta_ms"]
        if primero["fuerza_bruta_ms"] > 0
        else None
    )
    respaldo = (
        f"De n = {primero['n']} a n = {ultimo['n']} el TSP por fuerza bruta pasó de "
        f"{primero['fuerza_bruta_ms']:g} ms a {ultimo['fuerza_bruta_ms']:g} ms"
        + (f" (×{factor:,.0f})" if factor else "")
        + f", mientras el voraz pasó de {primero['voraz_ms']:g} ms a {ultimo['voraz_ms']:g} ms. "
        f"El voraz se alejó del óptimo hasta un {peor['error_voraz_pct']:g} % (n = {peor['n']}). "
        + TEORIA["tsp_empirico"]
    )
    return _explicar(
        respaldo,
        "Explica la prueba empírica del TSP: cómo creció el tiempo de la fuerza bruta O(n!) "
        "frente al voraz O(n²) al aumentar n y cuánto se alejó el voraz del óptimo.",
        {"puntos": puntos},
        TEORIA["tsp_empirico"],
    )


# ---------------------------------------------------------------------------
# Módulo 4: corte de varillas
# ---------------------------------------------------------------------------


def varillas(resultado: dict) -> dict:
    tab, rec = resultado["tabulado"], resultado["recursivo"]
    respaldo = (
        f"Para una varilla de longitud {resultado['n']} el ingreso máximo es "
        f"{resultado['ingreso_maximo']:g}, cortándola en {resultado['cortes'] or '[]'}. "
        f"La tabulación hizo {tab['operaciones']} evaluaciones en {tab['tiempo_ms']:g} ms. "
    )
    if rec["ejecutado"]:
        respaldo += (
            f"La recursión ingenua hizo {rec['llamadas']} llamadas en {rec['tiempo_ms']:g} ms "
            f"y llegó al mismo ingreso. "
        )
    else:
        respaldo += f"La recursión ingenua se omitió: {rec['motivo']} "
    return _explicar(
        respaldo + TEORIA["varillas"],
        "Explica el resultado del corte de varillas: qué cortes dan el ingreso máximo, cómo "
        "se reconstruyeron con la tabla s y por qué la tabulación hace muchas menos "
        "operaciones que la recursión ingenua.",
        {
            "n": resultado["n"],
            "precios": resultado["precios"],
            "ingreso_maximo": resultado["ingreso_maximo"],
            "cortes": resultado["cortes"],
            "reconstruccion": resultado["reconstruccion"],
            "tabulado": {k: tab[k] for k in ("operaciones", "tiempo_ms", "memoria_kb")},
            "recursivo": rec,
        },
        TEORIA["varillas"],
    )


def varillas_escalabilidad(puntos: list[dict]) -> dict:
    con_rec = [p for p in puntos if p["recursivo_ms"] is not None]
    primero, ultimo = con_rec[0], con_rec[-1]
    respaldo = (
        f"De n = {primero['n']} a n = {ultimo['n']} la recursión pasó de "
        f"{primero['llamadas']} a {ultimo['llamadas']} llamadas ({primero['recursivo_ms']:g} → "
        f"{ultimo['recursivo_ms']:g} ms) y la tabulación de {primero['operaciones']} a "
        f"{ultimo['operaciones']} evaluaciones ({primero['tabulado_ms']:g} → "
        f"{ultimo['tabulado_ms']:g} ms). " + TEORIA["varillas"]
    )
    return _explicar(
        respaldo,
        "Explica cómo creció el tiempo de la recursión ingenua O(2ⁿ) frente a la tabulación "
        "O(n²) en el corte de varillas al aumentar n, usando las cifras medidas.",
        {"puntos": puntos},
        TEORIA["varillas"],
    )


# ---------------------------------------------------------------------------
# Módulo 5: algoritmos probabilísticos
# ---------------------------------------------------------------------------


def miller_rabin(resultado: dict) -> dict:
    respaldo = f"{resultado['motivo']} "
    if resultado["correcto"] is not None:
        respaldo += (
            "La verificación exacta coincide con la respuesta. "
            if resultado["correcto"]
            else "La verificación exacta indica que la respuesta es incorrecta: ocurrió el "
            "error de un solo lado de Monte Carlo (todas las bases fueron mentirosas). "
        )
    return _explicar(
        respaldo + TEORIA["miller_rabin"],
        "Explica la prueba de primalidad Miller-Rabin que se acaba de ejecutar: cómo se "
        "descompuso n − 1, qué pasó en cada ronda con su base aleatoria y qué tan confiable "
        "es la respuesta con ese número de rondas k.",
        resultado,
        TEORIA["miller_rabin"],
    )


def quicksort_lv(resultado: dict) -> dict:
    lv = resultado["aleatorizado"]
    respaldo = (
        f"Se ordenaron {resultado['n']} elementos ({resultado['distribucion']}) "
        f"{len(lv['corridas'])} veces con pivote aleatorio: todas las corridas dieron la "
        f"lista correcta, pero el tiempo varió entre {lv['tiempo_min_ms']:g} y "
        f"{lv['tiempo_max_ms']:g} ms y las comparaciones entre {lv['comparaciones_min']} y "
        f"{lv['comparaciones_max']}. "
    )
    det = resultado["determinista"]
    if det is not None:
        respaldo += (
            f"El quicksort determinista hizo {det['comparaciones']} comparaciones "
            f"({det['tiempo_ms']:g} ms) con profundidad {det['profundidad']}. "
        )
    return _explicar(
        respaldo + TEORIA["quicksort_lv"],
        "Explica por qué el quicksort aleatorizado es un algoritmo Las Vegas: todas las "
        "corridas son correctas, pero su tiempo y comparaciones varían; compáralo con el "
        "quicksort determinista con esos mismos datos.",
        resultado,
        TEORIA["quicksort_lv"],
    )


def probabilistas_benchmark(resultado: dict) -> dict:
    error = resultado["error_vs_k"]
    tiempos = resultado["tiempo_vs_n"]
    k1 = error[0]
    respaldo = (
        f"Con el compuesto {resultado['compuesto']} (fracción exacta de bases mentirosas "
        f"{resultado['fraccion_mentirosos']:.4f}) Miller-Rabin falló en "
        f"{k1['error_empirico']:.4f} de los ensayos con k = 1; el error teórico es "
        f"{k1['error_teorico']:.4g} y la cota 4⁻ᵏ = {k1['cota']:.4g}. Al subir k el error cae "
        f"exponencialmente. En tiempo, con N = {tiempos[-1]['n']} Miller-Rabin tardó "
        f"{tiempos[-1]['miller_rabin_ms']:g} ms y el quicksort Las Vegas "
        f"{tiempos[-1]['quicksort_prom_ms']:g} ms en promedio (siempre correcto). "
    )
    return _explicar(
        respaldo + TEORIA["miller_rabin"] + " " + TEORIA["quicksort_lv"],
        "Explica el benchmark Monte Carlo vs Las Vegas: cómo baja el error de Miller-Rabin "
        "al aumentar las rondas k comparado con la cota 4⁻ᵏ, y cómo crecen los tiempos de "
        "Miller-Rabin y del quicksort aleatorizado con N.",
        resultado,
        TEORIA["miller_rabin"] + " " + TEORIA["quicksort_lv"],
    )

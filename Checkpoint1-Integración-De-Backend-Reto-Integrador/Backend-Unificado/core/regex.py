"""Expresión regular -> AFN-ε (Thompson) -> AFD (construcción de subconjuntos).

Sintaxis aceptada:

- Literales: cualquier carácter que no sea operador (letras, dígitos, símbolos).
  Con `\\` se usa un operador como literal (`\\*`, `\\(`...).
- `ε` o `λ`: la cadena vacía.
- `|` unión, `*` cerradura de Kleene, `+` una o más, `?` cero o una.
- Paréntesis para agrupar; la concatenación es implícita (`ab` = a·b).
- Los espacios se ignoran.

Proceso:

1. `tokenizar` convierte el texto en tokens e inserta el operador explícito de
   concatenación `·`.
2. `a_postfija` (algoritmo shunting-yard de Dijkstra) respeta la precedencia
   `*`,`+`,`?`  >  `·`  >  `|`.
3. `thompson` arma el AFN-ε: cada literal es un fragmento de 2 estados y cada
   operador combina fragmentos con transiciones λ. El resultado tiene un único
   estado inicial y un único estado final, y a lo más 2·(tamaño de la regex) estados.
4. `subconjuntos` construye el AFD: cada estado del AFD es un conjunto de estados
   del AFN-ε, D₀ = clausura-λ({inicial}) y δ_D(D, a) = clausura-λ(mover(D, a)).
   El AFD es parcial: si el conjunto destino es ∅ no se agrega (estado muerto implícito).

Las tablas usan el mismo formato que el resto del Módulo 1
(estado -> símbolo -> [destinos], con la columna "λ"), así que las cadenas se
evalúan con los evaluadores existentes de `core/afd.py` y `core/afnd.py`.
"""

from dataclasses import dataclass

from core import afd, afnd, automatas
from core.automatas import LAMBDA

MAX_LONGITUD = 120
OPERADORES = set("|*+?()")
VACIA = {"ε", "λ"}
CONCAT = "·"
_PRECEDENCIA = {"|": 1, CONCAT: 2}
_UNARIOS = {"*", "+", "?"}


class RegexInvalida(ValueError):
    """La expresión regular no está bien formada."""


@dataclass(frozen=True)
class Token:
    tipo: str  # "lit", "eps", "op", "(", ")"
    valor: str


def tokenizar(regex: str) -> list[Token]:
    if not regex.strip():
        raise RegexInvalida("La expresión regular está vacía. Para la cadena vacía escribe ε.")
    if len(regex) > MAX_LONGITUD:
        raise RegexInvalida(f"La expresión regular tiene más de {MAX_LONGITUD} caracteres.")

    crudos: list[Token] = []
    i = 0
    while i < len(regex):
        c = regex[i]
        if c.isspace():
            i += 1
            continue
        if c == "\\":
            if i + 1 >= len(regex):
                raise RegexInvalida("La expresión termina con '\\' sin carácter que escapar.")
            crudos.append(Token("lit", regex[i + 1]))
            i += 2
            continue
        if c in VACIA:
            crudos.append(Token("eps", LAMBDA))
        elif c == "(":
            crudos.append(Token("(", c))
        elif c == ")":
            crudos.append(Token(")", c))
        elif c in OPERADORES:
            crudos.append(Token("op", c))
        else:
            crudos.append(Token("lit", c))
        i += 1

    # Validación de la estructura e inserción de la concatenación implícita.
    tokens: list[Token] = []
    profundidad = 0
    anterior: Token | None = None
    for t in crudos:
        if t.tipo == "op" and t.valor in _UNARIOS:
            if anterior is None or anterior.tipo in ("(",) or (anterior.tipo == "op" and anterior.valor == "|"):
                raise RegexInvalida(f"El operador '{t.valor}' no tiene a qué aplicarse.")
        if t.tipo == "op" and t.valor == "|":
            if anterior is None or anterior.tipo == "(" or (anterior.tipo == "op" and anterior.valor == "|"):
                raise RegexInvalida("A un lado de '|' falta una expresión.")
        if t.tipo == ")":
            if profundidad == 0:
                raise RegexInvalida("Hay un ')' sin '(' que lo abra.")
            if anterior is not None and (anterior.tipo == "(" ):
                raise RegexInvalida("Hay un par de paréntesis vacío '()'. Para la cadena vacía escribe ε.")
            if anterior is not None and anterior.tipo == "op" and anterior.valor == "|":
                raise RegexInvalida("A un lado de '|' falta una expresión.")
            profundidad -= 1
        if t.tipo == "(":
            profundidad += 1

        # Se concatena si el anterior "cierra" un operando y el actual "abre" uno.
        cierra = anterior is not None and (
            anterior.tipo in ("lit", "eps", ")") or (anterior.tipo == "op" and anterior.valor in _UNARIOS)
        )
        abre = t.tipo in ("lit", "eps", "(")
        if cierra and abre:
            tokens.append(Token("op", CONCAT))
        tokens.append(t)
        anterior = t

    if profundidad != 0:
        raise RegexInvalida("Falta cerrar un paréntesis ')'.")
    if anterior is not None and anterior.tipo == "op" and anterior.valor == "|":
        raise RegexInvalida("A un lado de '|' falta una expresión.")
    return tokens


def a_postfija(tokens: list[Token]) -> list[Token]:
    """Shunting-yard: notación infija -> postfija."""
    salida: list[Token] = []
    pila: list[Token] = []
    for t in tokens:
        if t.tipo in ("lit", "eps"):
            salida.append(t)
        elif t.tipo == "op" and t.valor in _UNARIOS:
            salida.append(t)  # posfijos de mayor precedencia: salen de inmediato
        elif t.tipo == "op":
            while pila and pila[-1].tipo == "op" and _PRECEDENCIA[pila[-1].valor] >= _PRECEDENCIA[t.valor]:
                salida.append(pila.pop())
            pila.append(t)
        elif t.tipo == "(":
            pila.append(t)
        else:  # ")"
            while pila[-1].tipo != "(":
                salida.append(pila.pop())
            pila.pop()
    while pila:
        salida.append(pila.pop())
    return salida


class _Constructor:
    """Construcción de Thompson. Cada fragmento es (inicio, fin)."""

    def __init__(self) -> None:
        self.tabla: dict[str, dict[str, list[str]]] = {}
        self.pasos: list[str] = []

    def nuevo(self) -> str:
        nombre = f"q{len(self.tabla)}"
        self.tabla[nombre] = {}
        return nombre

    def arista(self, u: str, simbolo: str, v: str) -> None:
        self.tabla[u].setdefault(simbolo, []).append(v)

    def construir(self, postfija: list[Token]) -> tuple[str, str]:
        pila: list[tuple[str, str]] = []
        for t in postfija:
            if t.tipo in ("lit", "eps"):
                i, f = self.nuevo(), self.nuevo()
                self.arista(i, t.valor, f)
                self.pasos.append(f"Literal {t.valor}: {i} --{t.valor}--> {f}")
                pila.append((i, f))
            elif t.valor == CONCAT:
                (i2, f2), (i1, f1) = pila.pop(), pila.pop()
                self.arista(f1, LAMBDA, i2)
                self.pasos.append(f"Concatenación: une el final {f1} con el inicio {i2} por λ")
                pila.append((i1, f2))
            elif t.valor == "|":
                (i2, f2), (i1, f1) = pila.pop(), pila.pop()
                i, f = self.nuevo(), self.nuevo()
                for destino in (i1, i2):
                    self.arista(i, LAMBDA, destino)
                for origen in (f1, f2):
                    self.arista(origen, LAMBDA, f)
                self.pasos.append(f"Unión: nuevo inicio {i} se ramifica por λ a {i1} y {i2}; ambos finales llegan a {f}")
                pila.append((i, f))
            else:  # *, +, ?
                i1, f1 = pila.pop()
                i, f = self.nuevo(), self.nuevo()
                self.arista(i, LAMBDA, i1)
                self.arista(f1, LAMBDA, f)
                if t.valor in ("*", "?"):
                    self.arista(i, LAMBDA, f)  # permite cero repeticiones
                if t.valor in ("*", "+"):
                    self.arista(f1, LAMBDA, i1)  # permite repetir
                nombre = {"*": "Cerradura de Kleene", "+": "Una o más", "?": "Opcional"}[t.valor]
                self.pasos.append(f"{nombre} ({t.valor}) sobre el fragmento {i1}…{f1}: nuevo inicio {i} y final {f}")
                pila.append((i, f))
        return pila.pop()


def thompson(regex: str) -> dict:
    tokens = tokenizar(regex)
    postfija = a_postfija(tokens)
    constructor = _Constructor()
    inicial, final = constructor.construir(postfija)
    alfabeto = sorted({t.valor for t in tokens if t.tipo == "lit"})
    return {
        "infija": "".join(t.valor for t in tokens),
        "postfija": " ".join(t.valor for t in postfija),
        "tabla": constructor.tabla,
        "estados": automatas.ordenar(constructor.tabla),
        "alfabeto": alfabeto,
        "estado_inicial": inicial,
        "estados_finales": [final],
        "pasos": constructor.pasos,
    }


def subconjuntos(afn: dict) -> dict:
    tabla = afn["tabla"]
    alfabeto = afn["alfabeto"]
    finales_afn = set(afn["estados_finales"])

    inicio = frozenset(afnd.clausura_lambda(tabla, {afn["estado_inicial"]}))
    nombres: dict[frozenset, str] = {inicio: "D0"}
    pendientes = [inicio]
    tabla_d: dict[str, dict[str, list[str]]] = {"D0": {}}
    pasos: list[dict] = []

    while pendientes:
        actual = pendientes.pop(0)
        for simbolo in alfabeto:
            movidos = afnd.mover(tabla, actual, simbolo)
            destino = frozenset(afnd.clausura_lambda(tabla, movidos))
            nuevo = False
            if destino and destino not in nombres:
                nombres[destino] = f"D{len(nombres)}"
                tabla_d[nombres[destino]] = {}
                pendientes.append(destino)
                nuevo = True
            if destino:
                tabla_d[nombres[actual]][simbolo] = [nombres[destino]]
            pasos.append(
                {
                    "desde": nombres[actual],
                    "simbolo": simbolo,
                    "mover": automatas.formato_conjunto(movidos),
                    "clausura": automatas.formato_conjunto(destino),
                    "hacia": nombres[destino] if destino else None,
                    "nuevo": nuevo,
                }
            )

    conjuntos = {nombre: automatas.ordenar(conj) for conj, nombre in nombres.items()}
    finales = automatas.ordenar(n for conj, n in nombres.items() if conj & finales_afn)
    return {
        "tabla": tabla_d,
        "estados": automatas.ordenar(tabla_d),
        "alfabeto": alfabeto,
        "estado_inicial": "D0",
        "estados_finales": finales,
        "conjuntos": conjuntos,
        "pasos": pasos,
    }


def convertir(regex: str, cadenas: list[str]) -> dict:
    """Pipeline completo. Lanza RegexInvalida si la expresión no es válida."""
    afn = thompson(regex)
    dfa = subconjuntos(afn)

    resultados = []
    for w in cadenas:
        r_afd = afd.evaluar_cadena(
            dfa["tabla"], dfa["estado_inicial"], dfa["estados_finales"], dfa["alfabeto"], w
        )
        r_afn = afnd.evaluar_cadena(
            afn["tabla"], afn["estado_inicial"], afn["estados_finales"], afn["alfabeto"], w
        )
        # Recorrido de estados en el AFD (para resaltarlo en el diagrama).
        recorrido = [dfa["estado_inicial"]]
        for t in r_afd["transiciones"]:
            destino = t.rsplit("= ", 1)[-1]
            if destino != "∅":
                recorrido.append(destino)
        resultados.append(
            {
                "cadena": w,
                "cadena_mostrada": automatas.mostrar_cadena(w),
                "aceptada": r_afd["aceptada"],
                "coinciden": r_afd["aceptada"] == r_afn["aceptada"],
                "recorrido_afd": recorrido,
                "traza_afd": r_afd["notacion"],
                "transiciones_afd": r_afd["transiciones"],
                "traza_afn": r_afn["notacion"],
                "camino_afn": r_afn["camino_aceptacion"],
                "motivo": r_afd["motivo"],
            }
        )

    return {"regex": regex, "afn_e": afn, "afd": dfa, "resultados": resultados}

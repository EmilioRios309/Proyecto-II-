"""Gramatica libre de contexto del subconjunto de C y tablas LL(1).

G = (V, Sigma, P, S). Los no terminales son los simbolos que aparecen a la
izquierda de '->'. Todo lo demas es terminal (entre comillas = lexema literal;
ID, ENTERO, REAL, CARACTER, CADENA, PREP = clases de token).

La gramatica no tiene recursion por la izquierda ni prefijos comunes: es LL(1),
por lo que un automata de pila determinista (con lookahead de 1 simbolo) la
reconoce. FIRST, FOLLOW y la tabla se calculan aqui, no se escriben a mano.
"""

EPS = "ε"
INICIAL = "Programa"

GRAMATICA_TXT = """
Programa   -> Directivas 'int' 'main' '(' ')' Bloque
Directivas -> PREP Directivas | ε
Bloque     -> '{' Sentencias '}'
Sentencias -> Sentencia Sentencias | ε
Sentencia  -> Tipo ListaDecl ';' | 'if' '(' Expr ')' Cuerpo SinoOpt | 'while' '(' Expr ')' Cuerpo | 'for' '(' ForInit ';' ForCond ';' ForPaso ')' Cuerpo | Bloque | SentSimple
SentSimple -> ID SentId ';' | 'printf' '(' CADENA ArgsPrintf ')' ';' | 'scanf' '(' CADENA ArgsScanf ')' ';' | 'return' Expr ';' | ';'
Cuerpo     -> Bloque | SentSimple
Tipo       -> 'int' | 'float' | 'char' | 'bool'
ListaDecl  -> Declarador ListaDeclR
ListaDeclR -> ',' Declarador ListaDeclR | ε
Declarador -> ID InicOpt
InicOpt    -> '=' Expr | ε
SinoOpt    -> 'else' Sentencia | ε
ForInit    -> Tipo ListaDecl | ID SentId | ε
ForCond    -> Expr | ε
ForPaso    -> ID SentId | ε
SentId     -> OpAsig Expr | '++' | '--'
OpAsig     -> '=' | '+=' | '-=' | '*=' | '/=' | '%='
ArgsPrintf -> ',' Expr ArgsPrintf | ε
ArgsScanf  -> ',' '&' ID ArgsScanf | ε
Expr       -> Conj ExprR
ExprR      -> '||' Conj ExprR | ε
Conj       -> Igual ConjR
ConjR      -> '&&' Igual ConjR | ε
Igual      -> Rel IgualR
IgualR     -> OpIgual Rel IgualR | ε
OpIgual    -> '==' | '!='
Rel        -> Suma RelR
RelR       -> OpRel Suma RelR | ε
OpRel      -> '<' | '>' | '<=' | '>='
Suma       -> Prod SumaR
SumaR      -> OpSuma Prod SumaR | ε
OpSuma     -> '+' | '-'
Prod       -> Unario ProdR
ProdR      -> OpProd Unario ProdR | ε
OpProd     -> '*' | '/' | '%'
Unario     -> '!' Unario | '-' Unario | Primario
Primario   -> ID | ENTERO | REAL | CARACTER | 'true' | 'false' | '(' Expr ')'
"""

# Version equivalente con recursion izquierda (asociatividad izquierda explicita),
# solo para la documentacion. El analizador usa la forma LL(1) de arriba.
JERARQUIA = [
    ("1 (menor)", "||", "izquierda", "Expr"),
    ("2", "&&", "izquierda", "Conj"),
    ("3", "== !=", "izquierda", "Igual"),
    ("4", "< > <= >=", "izquierda", "Rel"),
    ("5", "+ -", "izquierda", "Suma"),
    ("6", "* / %", "izquierda", "Prod"),
    ("7 (mayor)", "! - (unarios)", "derecha", "Unario"),
]

CLASES = {"ID", "ENTERO", "REAL", "CARACTER", "CADENA", "PREP"}


def _cargar():
    prods = []  # lista de (A, tuple(rhs))
    lineas = [l for l in GRAMATICA_TXT.strip().splitlines() if l.strip()]
    nts = []
    for l in lineas:
        izq, _ = l.split(" -> ", 1)
        nts.append(izq.strip())
    for l in lineas:
        izq, der = l.split(" -> ", 1)
        for alt in der.split(" | "):
            simbolos = []
            for s in alt.split():
                if s == EPS:
                    continue
                if s.startswith("'") and s.endswith("'"):
                    s = s[1:-1]
                simbolos.append(s)
            prods.append((izq.strip(), tuple(simbolos)))
    return nts, prods


NO_TERMINALES, PRODUCCIONES = _cargar()
_NTSET = set(NO_TERMINALES)
TERMINALES = []
for _a, _r in PRODUCCIONES:
    for _s in _r:
        if _s not in _NTSET and _s not in TERMINALES:
            TERMINALES.append(_s)
FIN = "$"


def es_nt(s):
    return s in _NTSET


def _first_seq(seq, first):
    res = set()
    for s in seq:
        if not es_nt(s):
            res.add(s)
            return res, False
        res |= first[s] - {EPS}
        if EPS not in first[s]:
            return res, False
    return res, True


def _calcular():
    first = {a: set() for a in NO_TERMINALES}
    cambio = True
    while cambio:
        cambio = False
        for a, r in PRODUCCIONES:
            f, nulo = _first_seq(r, first)
            if nulo:
                f = f | {EPS}
            if not f <= first[a]:
                first[a] |= f
                cambio = True
    follow = {a: set() for a in NO_TERMINALES}
    follow[INICIAL].add(FIN)
    cambio = True
    while cambio:
        cambio = False
        for a, r in PRODUCCIONES:
            for i, s in enumerate(r):
                if not es_nt(s):
                    continue
                f, nulo = _first_seq(r[i + 1:], first)
                nuevo = set(f)
                if nulo:
                    nuevo |= follow[a]
                if not nuevo <= follow[s]:
                    follow[s] |= nuevo
                    cambio = True
    tabla, conflictos, predict = {}, [], {}
    for idx, (a, r) in enumerate(PRODUCCIONES):
        f, nulo = _first_seq(r, first)
        pred = set(f) | (follow[a] if nulo else set())
        predict[idx] = pred
        for t in pred:
            if (a, t) in tabla:
                conflictos.append((a, t, f"conflicto entre producciones {tabla[(a, t)]} y {idx}"))
            else:
                tabla[(a, t)] = idx
    return first, follow, tabla, conflictos, predict


# Sin conflictos: los PREDICT de las producciones de cada no terminal son disjuntos,
# por lo que la gramatica es LL(1) y el APD es determinista sin reglas de desempate.
FIRST, FOLLOW, TABLA, CONFLICTOS, PREDICT = _calcular()
NULABLE = {a for a in NO_TERMINALES if EPS in FIRST[a]}
CONFLICTOS_REALES = CONFLICTOS


def texto_producciones():
    return [f"({i}) {a} -> {' '.join(r) if r else EPS}" for i, (a, r) in enumerate(PRODUCCIONES)]


if __name__ == "__main__":
    print(len(NO_TERMINALES), "no terminales;", len(TERMINALES), "terminales;", len(PRODUCCIONES), "producciones")
    print("Conflictos:", CONFLICTOS)

"""Fase 2: analizador sintactico = automata de pila determinista (LL(1)).

Modelo formal (ver documentacion, seccion 5). El siguiente token se codifica en
el estado: q_a significa "el simbolo de entrada que sigue es a".
  Sigma' = Sigma U {$}            ($ marca el fin de la entrada)
  Q = {q_ini, qf} U {q_a : a en Sigma'}      F = {qf}      Gamma = V U Sigma U {Z0}
  (1) delta(q_ini, a, Z0)   = (q_a, Programa Z0)          para todo a en Sigma'
  (2) delta(q_a, e, A)      = (q_a, alfa)   si A -> alfa y a en PREDICT(A -> alfa)
  (3) delta(q_a, b, a)      = (q_b, e)      a en Sigma, b en Sigma'  (empareja y lee el siguiente)
  (4) delta(q_$, e, Z0)     = (qf, Z0)                    acepta
La pila guarda Nodos del arbol: cada expansion (2) construye el arbol de derivacion.
"""
from gramatica import (TABLA, PRODUCCIONES, FIRST, NULABLE, CLASES, EPS, INICIAL, FIN, es_nt)
from lexer import Diag

MAX_ERRORES = 25
Z0 = "Z0"


class Nodo:
    __slots__ = ("sym", "hijos", "tok")

    def __init__(self, sym, tok=None):
        self.sym, self.hijos, self.tok = sym, [], tok


def vacio(n):
    return len(n.hijos) == 1 and n.hijos[0].sym == EPS


def simbolo(tok):
    return {"IDENTIFICADOR": "ID", "ENTERO": "ENTERO", "REAL": "REAL", "CARACTER": "CARACTER",
            "CADENA": "CADENA", "PREPROCESADOR": "PREP", "EOF": FIN}.get(tok.tipo, tok.lexema)


NOMBRES = {"ID": "un identificador", "ENTERO": "un número entero", "REAL": "un número real",
           "CARACTER": "un carácter", "CADENA": "una cadena", "PREP": "una directiva #include",
           FIN: "fin de archivo"}


def nombre(s):
    return NOMBRES.get(s, f"'{s}'")


def encontrado(tok):
    return "fin de archivo" if tok.tipo == "EOF" else f"'{tok.lexema}'"


def _lista(simbolos, maximo=8):
    s = sorted(simbolos, key=lambda x: (x in NOMBRES, x))
    txt = ", ".join(nombre(x) for x in s[:maximo])
    return txt + (", ..." if len(s) > maximo else "")


def analizar(tokens):
    """Devuelve (raiz|None, diags, traza)."""
    diags, traza = [], []
    raiz = Nodo(INICIAL)
    pila = [Nodo(Z0), raiz]
    pos = 0  # indice del simbolo de entrada que esta "dentro" del estado q_a

    def fmt_pila():
        return " ".join(n.sym for n in reversed(pila[-7:])) + (" ..." if len(pila) > 7 else "")

    def fmt_ent():
        resto = tokens[pos + 1:pos + 5]
        return " ".join(simbolo(t) for t in resto) + (" ..." if pos + 5 < len(tokens) else "")

    def cfg(accion):
        if len(traza) < 6000:
            traza.append(f"(q[{simbolo(tokens[pos])}], [{fmt_ent()}], {fmt_pila()})   -- {accion}")

    traza.append("(q_ini, [" + " ".join(simbolo(t) for t in tokens[:4]) + (" ..." if len(tokens) > 4 else "") + "], Z0)")
    cfg(f"δ(q_ini, {simbolo(tokens[0])}, Z0)")
    errores, ultimo_pos = 0, -1
    # Tokens de sincronizacion: inicio de sentencia, ';', '}' y fin de archivo.
    SINCRO = set(FIRST["Sentencia"]) | {";", "}", FIN}
    while True:
        top, tok = pila[-1], tokens[pos]
        a = simbolo(tok)
        if top.sym == Z0:
            if a == FIN:
                traza.append("(qf, [], Z0)   -- δ(q[$], ε, Z0): ACEPTA")
                break
            diags.append(Diag("sintáctico", "Error", tok.linea, tok.col,
                              f"se esperaba fin de archivo pero se encontró {encontrado(tok)} "
                              "(llave '}' de más o código fuera de main)"))
            errores += 1
            break
        error = None
        if not es_nt(top.sym):
            if top.sym == a:
                top.tok = tok
                pila.pop(); pos += 1
                cfg(f"δ(q[{a}], {simbolo(tokens[pos])}, {a}): emparejar {a}, desapilar y leer {simbolo(tokens[pos])}")
                continue
            error = f"se esperaba {nombre(top.sym)} pero se encontró {encontrado(tok)}"
        else:
            idx = TABLA.get((top.sym, a))
            if idx is None and top.sym == "Cuerpo" and a in ("if", "while", "for", "int", "float", "char", "bool"):
                error = (f"el cuerpo de un if/while/for sin llaves solo puede ser una sentencia simple; "
                         f"use '{{ }}' para anidar '{a}'" + (" o declarar variables" if a in ("int", "float", "char", "bool") else ""))
            elif idx is None:
                # Que se esperaba realmente: recorrer la pila saltando anulables.
                esperado, saltados, cierre = set(), False, None
                for n in reversed(pila):
                    if n.sym == Z0:
                        break
                    if not es_nt(n.sym):
                        esperado.add(n.sym); cierre = n.sym; break
                    esperado |= FIRST[n.sym] - {EPS}
                    if n.sym in NULABLE:
                        saltados = True
                        continue
                    break
                if saltados and cierre:
                    error = (f"se esperaba {nombre(cierre)} (o la continuación de la expresión/instrucción) "
                             f"pero se encontró {encontrado(tok)}")
                else:
                    error = f"se esperaba {_lista(esperado)} pero se encontró {encontrado(tok)}"
            else:
                _, rhs = PRODUCCIONES[idx]
                pila.pop()
                top.hijos = [Nodo(s) for s in rhs] if rhs else [Nodo(EPS)]
                for h in reversed(top.hijos):
                    if h.sym != EPS:
                        pila.append(h)
                cfg(f"δ(q[{a}], ε, {top.sym}): {top.sym} → {' '.join(rhs) if rhs else EPS}")
                continue
        # ---- error: informar y recuperar (modo panico hasta ';' / '}')
        diags.append(Diag("sintáctico", "Error", tok.linea, tok.col, error))
        errores += 1
        if errores >= MAX_ERRORES:
            break
        if pos == ultimo_pos:  # garantiza progreso
            pos += 1 if simbolo(tokens[pos]) != FIN else 0
        while simbolo(tokens[pos]) not in SINCRO:
            pos += 1
        if simbolo(tokens[pos]) == ";":
            pos += 1
        ultimo_pos = pos
        while pila[-1].sym not in ("Sentencias", Z0):
            pila.pop()
        if pila[-1].sym == Z0:
            break
        traza.append(f"   -- recuperación de errores: se descarta hasta {encontrado(tokens[pos])}")
    return (raiz if not diags else None), diags, traza

def hojas(n):
    if not n.hijos:
        if n.tok is not None:
            yield n.tok
        return
    for h in n.hijos:
        yield from hojas(h)


def texto(n):
    return " ".join(t.lexema for t in hojas(n))


def arbol_texto(n, prefijo="", ultimo=True, raiz=True, out=None):
    out = [] if out is None else out
    if n.sym == EPS:
        etiqueta = EPS
    elif n.tok is not None:
        etiqueta = f"{n.sym}  «{n.tok.lexema}»  (línea {n.tok.linea})" if n.sym in CLASES else f"'{n.sym}'"
    else:
        etiqueta = n.sym
    if raiz:
        out.append(etiqueta)
        nuevo = ""
    else:
        out.append(prefijo + ("└── " if ultimo else "├── ") + etiqueta)
        nuevo = prefijo + ("    " if ultimo else "│   ")
    for i, h in enumerate(n.hijos):
        arbol_texto(h, nuevo, i == len(n.hijos) - 1, False, out)
    return out


def compactar(n):
    """Arbol reducido para visualizar: sin epsilon y sin cadenas de un solo hijo."""
    if n.sym == EPS:
        return None
    if not n.hijos:
        return n
    hs = [c for c in (compactar(h) for h in n.hijos) if c is not None]
    if len(hs) == 1 and es_nt(n.sym):
        return hs[0]
    r = Nodo(n.sym, n.tok)
    r.hijos = hs
    return r


def arbol_dot(raiz):
    c = compactar(raiz)
    lineas = ["digraph arbol {", '  node [fontname="Consolas", fontsize=10];']
    cont = [0]

    def rec(n):
        i = cont[0]; cont[0] += 1
        if es_nt(n.sym):
            lineas.append(f'  n{i} [label="{n.sym}", shape=ellipse];')
        else:
            lex = n.tok.lexema.replace('"', '\\"') if n.tok else n.sym
            lineas.append(f'  n{i} [label="{lex}", shape=box, style=filled, fillcolor="#e8f0ff"];')
        for h in n.hijos:
            j = rec(h)
            lineas.append(f"  n{i} -> n{j};")
        return i

    rec(c)
    lineas.append("}")
    return "\n".join(lineas)


def dibujar_arbol(raiz, ruta, max_hojas=160):
    """PNG del arbol compacto con matplotlib. Devuelve False si es demasiado grande."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    c = compactar(raiz)
    pos, prof, cont = {}, {}, [0]

    def num_hojas(n):
        return 1 if not n.hijos else sum(num_hojas(h) for h in n.hijos)

    if num_hojas(c) > max_hojas:
        return False

    def rec(n, d):
        if not n.hijos:
            x = cont[0]; cont[0] += 1
        else:
            xs = [rec(h, d + 1) for h in n.hijos]
            x = sum(xs) / len(xs)
        pos[id(n)] = (x, -d); prof[id(n)] = d
        return x

    rec(c, 0)
    prof_max = max(prof.values())
    fig, ax = plt.subplots(figsize=(max(6, cont[0] * 0.75), max(3, (prof_max + 1) * 0.8)))
    ax.axis("off")

    def pintar(n):
        x, y = pos[id(n)]
        for h in n.hijos:
            hx, hy = pos[id(h)]
            ax.plot([x, hx], [y - 0.12, hy + 0.12], color="#888", lw=0.8, zorder=1)
            pintar(h)
        if es_nt(n.sym):
            ax.text(x, y, n.sym, ha="center", va="center", fontsize=8, zorder=2,
                    bbox=dict(boxstyle="round", fc="white", ec="black", lw=0.7))
        else:
            ax.text(x, y, n.tok.lexema if n.tok else n.sym, ha="center", va="center", fontsize=8, zorder=2,
                    bbox=dict(boxstyle="square", fc="#e8f0ff", ec="#335", lw=0.7))

    pintar(c)
    ax.set_xlim(-0.7, cont[0] - 0.3)
    ax.set_ylim(-prof_max - 0.5, 0.5)
    fig.savefig(ruta, dpi=110, bbox_inches="tight")
    plt.close(fig)
    return True


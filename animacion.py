"""Genera animacion_apd.html: simulacion animada del automata de pila (APD).
Uso: python animacion.py            (usa los ejemplos incluidos)
     python animacion.py a.c b.c    (agrega programas propios al selector)
Los movimientos se calculan con la misma gramatica y tabla LL(1) del proyecto.
"""
import json
import os
import sys

import lexer
from gramatica import TABLA, PRODUCCIONES, INICIAL, FIN, es_nt
from parser_apd import simbolo

PLANTILLA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plantilla_animacion.html")

EJEMPLOS = {
    "while (a) { ; } - ejemplo del documento": "int main() { while (a) { ; } }",
    "int x = 3 + 4 * 2; - precedencia": "int main() { int x = 3 + 4 * 2; }",
    "if / else": "int main() {\n  int a = 1;\n  if (a > 0) { a = 2; } else { a = 3; }\n}",
    "entrada.c - programa completo": None,
}


def simular(src):
    toks, diags = lexer.analizar(src)
    if diags:
        raise ValueError("el programa tiene errores lexicos: " + "; ".join(str(d) for d in diags))
    sims = [simbolo(t) for t in toks]  # el ultimo es '$'
    pila = [INICIAL, "Z0"]  # cima al inicio
    pos = 0
    pasos = [{"regla": 0, "estado": "q_ini", "pila": ["Z0"], "pos": -1,
              "delta": "Estado inicial: pila con Z0, ningún token leído.", "pop": None, "push": 0}]
    pasos.append({"regla": 1, "estado": f"q[{sims[0]}]", "pila": list(pila), "pos": 0,
                  "delta": f"δ(q_ini, {sims[0]}, Z0) = (q[{sims[0]}], Programa Z0)", "pop": "Z0", "push": 2})
    while True:
        top, a = pila[0], sims[pos]
        if top == "Z0":
            if a != FIN:
                raise ValueError("entrada con errores sintacticos")
            pasos.append({"regla": 4, "estado": "q_f", "pila": ["Z0"], "pos": pos,
                          "delta": "δ(q[$], ε, Z0) = (q_f, Z0)  → ACEPTA", "pop": None, "push": 0})
            break
        if es_nt(top):
            idx = TABLA.get((top, a))
            if idx is None:
                raise ValueError(f"error sintactico: no hay regla para ({top}, {a})")
            rhs = list(PRODUCCIONES[idx][1])
            pila = rhs + pila[1:]
            der = " ".join(rhs) if rhs else "ε"
            pasos.append({"regla": 2, "estado": f"q[{a}]", "pila": list(pila), "pos": pos,
                          "delta": f"δ(q[{a}], ε, {top}) = (q[{a}], {der})", "pop": top, "push": len(rhs),
                          "prod": f"{top} → {der}"})
        else:
            if top != a:
                raise ValueError(f"error sintactico: se esperaba {top} y llego {a}")
            pila = pila[1:]
            pos += 1
            b = sims[pos]
            pasos.append({"regla": 3, "estado": f"q[{b}]", "pila": list(pila), "pos": pos,
                          "delta": f"δ(q[{a}], {b}, {top}) = (q[{b}], ε)", "pop": top, "push": 0})
    return [s.lexema if s.tipo != "EOF" else "$" for s in toks], sims, pasos


def construir(extra):
    progs = dict(EJEMPLOS)
    with open("entrada.c", encoding="utf-8") as f:
        progs["entrada.c - programa completo"] = f.read()
    for ruta in extra:
        with open(ruta, encoding="utf-8") as f:
            progs[os.path.basename(ruta)] = f.read()
    datos = {}
    for nombre, src in progs.items():
        lex, sims, pasos = simular(src)
        datos[nombre] = {"src": src, "lexemas": lex, "simbolos": sims, "pasos": pasos}
    return datos


def main():
    datos = construir(sys.argv[1:])
    js = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    with open(PLANTILLA, encoding="utf-8") as f:
        html = f.read().replace("/*DATOS*/", js)
    with open("animacion_apd.html", "w", encoding="utf-8") as f:
        f.write(html)
    for n, d in datos.items():
        print(f"{n}: {len(d['pasos']) - 1} movimientos")
    print("Generado animacion_apd.html")


if __name__ == "__main__":
    main()

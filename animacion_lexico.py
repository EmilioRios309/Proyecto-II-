"""Genera animacion_lexico.html: simulacion paso a paso del analizador lexico.
Uso: python animacion_lexico.py            (usa los ejemplos incluidos)
     python animacion_lexico.py a.c b.c    (agrega programas propios al selector)
Los tokens y errores salen de lexer.analizar(), el mismo que usa main.py.
"""
import json
import os
import sys

import animacion
import lexer

BASE = os.path.dirname(os.path.abspath(__file__))
PLANTILLA = os.path.join(BASE, "plantilla_lexico.html")

EJEMPLO_CORTO = """#include <stdio.h>
int main() {
    // contador
    int total = 0;
    float pi = 3.14;
    if (total <= 10 && pi != 0.0) {
        printf("ok %d\\n", total);
    }
    return 0;
}
"""


def offsets(src):
    """Indice del primer caracter de cada linea (lineas contadas desde 1)."""
    ini = [0]
    for k, c in enumerate(src):
        if c == "\n":
            ini.append(k + 1)
    return ini


def simular(src):
    toks, diags = lexer.analizar(src)
    ini = offsets(src)
    pos = lambda lin, col: ini[lin - 1] + col - 1
    errores = sorted(((pos(d.linea, d.col), d) for d in diags), key=lambda x: x[0])
    pasos, cursor = [], 0

    def hueco(a, b):
        """Texto entre dos tokens: espacios, comentarios o lexemas con error."""
        dentro = [(p, d) for p, d in errores if a <= p < b]
        marcas = [p for p, _ in dentro]
        # comentario antes del primer error (o en todo el hueco)
        fin_com = marcas[0] if marcas else b
        trozo = src[a:fin_com]
        if trozo.strip():
            s = a + (len(trozo) - len(trozo.lstrip()))
            e = a + len(trozo.rstrip())
            pasos.append({"k": "com", "ini": s, "fin": e, "texto": src[s:e]})
        for n, (p, d) in enumerate(dentro):
            lim = marcas[n + 1] if n + 1 < len(marcas) else b
            seg = src[p:lim]
            # el lexema erroneo llega hasta el primer espacio o salto de linea
            corte = len(seg)
            for k, c in enumerate(seg):
                if c in " \t\r\n" and not seg.startswith('"'):
                    corte = k
                    break
                if c == "\n":
                    corte = k
                    break
            pasos.append({"k": "err", "ini": p, "fin": p + max(1, corte), "texto": seg[:max(1, corte)],
                          "msg": d.msg, "linea": d.linea, "col": d.col})

    grupos = movimientos_apd(src) if not diags else None
    for k, t in enumerate(toks):
        if t.tipo == "EOF":
            hueco(cursor, len(src))
            pasos.append({"k": "eof", "ini": len(src), "fin": len(src), "apd": grupos[k] if grupos else None})
            break
        p = pos(t.linea, t.col)
        hueco(cursor, p)
        pasos.append({"k": "tok", "ini": p, "fin": p + len(t.lexema), "tipo": t.tipo,
                      "lexema": t.lexema, "linea": t.linea, "col": t.col,
                      "apd": grupos[k] if grupos else None})
        cursor = p + len(t.lexema)
    return pasos


def movimientos_apd(src):
    """Agrupa los movimientos del automata de pila por el token que los provoca.
    Al token k le tocan: la transicion que lo lee (regla 1 para el primero, regla 3
    para los demas) y las expansiones (regla 2) hechas en el estado q[token k].
    Al ultimo ($) tambien le toca la aceptacion (regla 4)."""
    _, sims, apd = animacion.simular(src)
    grupos = [{"simbolo": s, "antes": None, "movs": []} for s in sims]
    previo = apd[0]
    for paso in apd[1:]:
        g = grupos[paso["pos"]]
        if g["antes"] is None:
            g["antes"] = {"estado": previo["estado"], "pila": previo["pila"]}
        g["movs"].append(paso)
        previo = paso
    return grupos


def construir(extra):
    progs = {"Ejemplo corto (tokens de todas las clases)": EJEMPLO_CORTO}
    with open(os.path.join(BASE, "ejemplos", "error_lexico.c"), encoding="utf-8") as f:
        progs["error_lexico.c - cinco errores lexicos"] = f.read()
    with open(os.path.join(BASE, "entrada.c"), encoding="utf-8") as f:
        progs["entrada.c - programa completo"] = f.read()
    for ruta in extra:
        with open(ruta, encoding="utf-8") as f:
            progs[os.path.basename(ruta)] = f.read()
    return {n: {"src": s, "pasos": simular(s)} for n, s in progs.items()}


def main():
    datos = construir(sys.argv[1:])
    js = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    with open(PLANTILLA, encoding="utf-8") as f:
        html = f.read().replace("/*DATOS*/", js)
    with open(os.path.join(BASE, "animacion_lexico.html"), "w", encoding="utf-8") as f:
        f.write(html)
    for n, d in datos.items():
        tk = sum(p["k"] == "tok" for p in d["pasos"])
        er = sum(p["k"] == "err" for p in d["pasos"])
        print(f"{n}: {tk} tokens, {er} errores, {len(d['pasos'])} pasos")
    print("Generado animacion_lexico.html")


if __name__ == "__main__":
    main()

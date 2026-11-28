"""Analizador lexico, sintactico y semantico para un subconjunto de C.

Uso: python main.py entrada.c [-o carpeta_salida]
Genera: tokens.txt, arbol.txt, arbol.dot, arbol.png, errores.txt,
        interpretacion.txt, traza_apd.txt
"""
import argparse
import os
import sys

import lexer
import parser_apd
import semantico


def ejecutar(ruta, salida=None, verbose=True):
    with open(ruta, encoding="utf-8") as f:
        src = f.read()
    nombre = os.path.splitext(os.path.basename(ruta))[0]
    salida = salida or os.path.join("salida", nombre)
    os.makedirs(salida, exist_ok=True)

    def w(archivo, texto):
        with open(os.path.join(salida, archivo), "w", encoding="utf-8") as f:
            f.write(texto if texto.endswith("\n") else texto + "\n")

    toks, d_lex = lexer.analizar(src)
    w("tokens.txt", lexer.tabla_tokens(toks))

    if d_lex:  # evita errores sintacticos falsos causados por los tokens descartados
        raiz, d_sin, traza = None, [], ["Análisis sintáctico omitido: corrija primero los errores léxicos."]
    else:
        raiz, d_sin, traza = parser_apd.analizar(toks)
    w("traza_apd.txt", "\n".join(traza))

    d_sem, interp = [], []
    arbol_ok = raiz is not None and not d_lex
    if arbol_ok:
        w("arbol.txt", "\n".join(parser_apd.arbol_texto(raiz)))
        w("arbol.dot", parser_apd.arbol_dot(raiz))
        parser_apd.dibujar_arbol(raiz, os.path.join(salida, "arbol.png"))
        sem = semantico.Semantico()
        d_sem = sem.programa(raiz)
        interp = sem.interp
    else:
        w("arbol.txt", "No se generó el árbol de derivación: el programa tiene errores "
                       + ("léxicos o sintácticos." if d_lex else "sintácticos."))
        for extra in ("arbol.dot", "arbol.png"):
            p = os.path.join(salida, extra)
            if os.path.exists(p):
                os.remove(p)

    w("interpretacion.txt", "\n".join(interp) if interp else
      "Sin interpretación: el análisis semántico solo se ejecuta si no hay errores léxicos ni sintácticos.")
    todos = d_lex + d_sin + d_sem
    n_err = sum(d.nivel == "Error" for d in todos)
    n_adv = len(todos) - n_err
    cuerpo = [str(d) for d in todos] or ["Sin errores ni advertencias."]
    cuerpo.append(f"\nResumen: {n_err} error(es), {n_adv} advertencia(s).")
    w("errores.txt", "\n".join(cuerpo))

    resumen = dict(tokens=len(toks) - 1, lexicos=len(d_lex), sintacticos=len(d_sin),
                   semanticos=sum(d.nivel == "Error" for d in d_sem),
                   advertencias=sum(d.nivel == "Advertencia" for d in d_sem),
                   arbol=arbol_ok, salida=salida, diags=todos, interp=interp)
    if verbose:
        print(f"== {ruta}: {resumen['tokens']} tokens, léxicos={resumen['lexicos']}, "
              f"sintácticos={resumen['sintacticos']}, semánticos={resumen['semanticos']}, "
              f"advertencias={resumen['advertencias']}, árbol={'sí' if arbol_ok else 'no'}")
        for d in todos:
            print("  ", d)
        print(f"   archivos en {salida}")
    return resumen


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada", nargs="?", default="entrada.c")
    ap.add_argument("-o", "--salida")
    a = ap.parse_args()
    r = ejecutar(a.entrada, a.salida)
    sys.exit(0 if r["lexicos"] + r["sintacticos"] + r["semanticos"] == 0 else 1)

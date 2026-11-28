import re
import unittest

import lexer
import parser_apd
import semantico
from gramatica import CONFLICTOS_REALES, TABLA
from main import ejecutar


def open_text(ruta):
    with open(ruta, encoding="utf-8") as f:
        return f.read()


def envolver(cuerpo):
    return "int main() {\n" + cuerpo + "\n}\n"


def pipeline(src):
    toks, dl = lexer.analizar(src)
    raiz, ds, _ = parser_apd.analizar(toks)
    dm = semantico.Semantico().programa(raiz) if raiz and not dl else []
    return dl, ds, dm, raiz


def errores(ds):
    return [d for d in ds if d.nivel == "Error"]


class Gramatica(unittest.TestCase):
    def test_ll1_sin_conflictos(self):
        self.assertEqual(CONFLICTOS_REALES, [])
        self.assertTrue(TABLA)


class Lexico(unittest.TestCase):
    def tipos(self, src):
        return [(t.tipo, t.lexema) for t in lexer.analizar(src)[0] if t.tipo != "EOF"]

    def test_clasificacion(self):
        t = self.tipos("int x = 3.5 + 'a'; printf(\"%d\", x);")
        self.assertIn(("PALABRA_RESERVADA", "int"), t)
        self.assertIn(("IDENTIFICADOR", "x"), t)
        self.assertIn(("REAL", "3.5"), t)
        self.assertIn(("CARACTER", "'a'"), t)
        self.assertIn(("CADENA", '"%d"'), t)
        self.assertIn(("PALABRA_RESERVADA", "printf"), t)

    def test_operadores_largos(self):
        t = [x[1] for x in self.tipos("a <= b == c && d += 1 ++")]
        self.assertEqual(t, ["a", "<=", "b", "==", "c", "&&", "d", "+=", "1", "++"])

    def test_posicion(self):
        toks, _ = lexer.analizar("int a;\n  float b;")
        f = [t for t in toks if t.lexema == "float"][0]
        self.assertEqual((f.linea, f.col), (2, 3))

    def test_comentarios(self):
        t = self.tipos("a // x\n/* b\n c */ d")
        self.assertEqual([x[1] for x in t], ["a", "d"])
        toks, _ = lexer.analizar("a /* x\n y */ b")
        self.assertEqual(toks[1].linea, 2)

    def test_errores(self):
        for src, frag in [("a @ b", "no reconocido"), ('"abc', "sin cerrar"), ("12ab", "mal formado"),
                          ("'ab'", "mal formado"), ("a | b", "solitario"), ("/* x", "sin cerrar"),
                          ("#define X 1", "no soportada")]:
            _, d = lexer.analizar(src)
            self.assertEqual(len(d), 1, src)
            self.assertIn(frag, d[0].msg)


class Sintactico(unittest.TestCase):
    def test_programa_valido(self):
        with open("entrada.c", encoding="utf-8") as f:
            dl, ds, dm, raiz = pipeline(f.read())
        self.assertEqual((dl, ds), ([], []))
        self.assertIsNotNone(raiz)

    def test_rechaza(self):
        for cuerpo in ["int a = ;", "int a = 3", "if (a > 1 { }", "while (1) ", "x = = 3;",
                       "int = 4;", "for (;;) }", "printf();", "a = (1 + 2;"]:
            _, ds, _, raiz = pipeline(envolver(cuerpo))
            self.assertTrue(ds, cuerpo)
            self.assertIsNone(raiz)

    def test_llaves_desbalanceadas(self):
        for src in ["int main() { int a;", "int main() { } }", "int main( { }"]:
            self.assertTrue(pipeline(src)[1], src)

    def test_precedencia(self):
        """3 + 4 * 2: la multiplicacion queda debajo de la suma."""
        _, ds, _, raiz = pipeline(envolver("int x = 3 + 4 * 2; return x;"))
        self.assertEqual(ds, [])
        suma = []

        def buscar(n):
            if n.sym == "SumaR" and not parser_apd.vacio(n):
                suma.append(n)
            for h in n.hijos:
                buscar(h)
        buscar(raiz)
        self.assertEqual(len(suma), 1)
        # el operando derecho de '+' es un Prod con ProdR no vacio ('*')
        prod = suma[0].hijos[1]
        self.assertEqual(prod.sym, "Prod")
        self.assertFalse(parser_apd.vacio(prod.hijos[1]))

    def buscar_ifs(self, raiz):
        ifs = []

        def buscar(n):
            if n.sym == "Sentencia" and n.hijos[0].sym == "if":
                ifs.append(n)
            for h in n.hijos:
                buscar(h)
        buscar(raiz)
        return ifs

    def test_else_sin_ambiguedad(self):
        """Sin llaves no se puede anidar un if: no existe el else colgante."""
        _, ds, _, raiz = pipeline(envolver("int a = 1; if (a > 0) if (a > 1) a = 2; else a = 3; return a;"))
        self.assertTrue(ds)
        self.assertIn("llaves", ds[0].msg)
        # con llaves el else queda ligado al if que el programador indica
        _, ds, _, raiz = pipeline(envolver("int a = 1; if (a > 0) { if (a > 1) a = 2; } else a = 3; return a;"))
        self.assertEqual(ds, [])
        externo = self.buscar_ifs(raiz)[0]
        self.assertFalse(parser_apd.vacio(externo.hijos[5]))
        _, ds, _, raiz = pipeline(envolver("int a = 1; if (a > 0) { if (a > 1) a = 2; else a = 3; } return a;"))
        self.assertEqual(ds, [])
        externo, interno = self.buscar_ifs(raiz)
        self.assertTrue(parser_apd.vacio(externo.hijos[5]))
        self.assertFalse(parser_apd.vacio(interno.hijos[5]))

    def test_else_if_encadenado(self):
        _, ds, _, _ = pipeline(envolver("int a = 1; if (a > 1) a = 2; else if (a > 0) a = 3; else a = 4; return a;"))
        self.assertEqual(ds, [])

    def test_else_huerfano(self):
        self.assertTrue(pipeline(envolver("int a = 1; a = 2; else a = 3;"))[1])

    def test_apd_formal(self):
        """La traza respeta la 7-tupla: fondo Z0, sin '$' en la pila, estados q[a] y aceptacion en qf."""
        toks, _ = lexer.analizar(open_text("entrada.c"))
        _, ds, traza = parser_apd.analizar(toks)
        self.assertEqual(ds, [])
        self.assertTrue(traza[0].startswith("(q_ini,"))
        self.assertTrue(traza[-1].startswith("(qf, [], Z0)"))
        for linea in traza[1:-1]:
            self.assertTrue(linea.startswith("(q["), linea)
            pila = re.search(r"\], \[[^\]]*\], (.*)\)   -- ", linea).group(1)
            self.assertNotIn("$", pila)
            self.assertTrue(pila.endswith("Z0") or pila.endswith("..."))
    def test_recuperacion_multiples_errores(self):
        _, ds, _, _ = pipeline(envolver("int a = ;\n int b = 2\n int c = 3;"))
        self.assertGreaterEqual(len(ds), 2)


class Semantico(unittest.TestCase):
    def msgs(self, cuerpo):
        dl, ds, dm, _ = pipeline(envolver(cuerpo))
        self.assertEqual((dl, ds), ([], []), cuerpo)
        return [d.msg for d in errores(dm)]

    def test_valido(self):
        self.assertEqual(self.msgs("int a = 1; float f = a + 2.5; char c = 'x'; bool b = a < 3;"
                                   " printf(\"%d %f %c\", a, f, c); scanf(\"%d\", &a); return 0;"), [])

    def test_no_declarada(self):
        self.assertTrue(any("sin declarar" in m for m in self.msgs("x = 1;")))

    def test_redeclaracion_y_ambitos(self):
        self.assertTrue(any("redeclaración" in m for m in self.msgs("int a; int a;")))
        self.assertEqual(self.msgs("int a = 1; { int a = 2; a = 3; } return a;"), [])
        self.assertTrue(any("sin declarar" in m for m in self.msgs("{ int a = 1; } a = 2;")))

    def test_tipos(self):
        self.assertTrue(any("incompatibles" in m for m in self.msgs("int a; float f = 1.5; a = f;")))
        self.assertTrue(any("'%'" in m for m in self.msgs("float f = 1.5; int a = 5 % f;")))
        self.assertTrue(any("bool" in m for m in self.msgs("bool b = true; int a = b + 1;")))
        self.assertTrue(any("cero" in m for m in self.msgs("int a = 4 / 0;")))

    def test_printf(self):
        self.assertTrue(any("argumento" in m for m in self.msgs('int a = 1; printf("%d %d", a);')))
        self.assertTrue(any("espera float" in m for m in self.msgs('int a = 1; printf("%f", a);')))
        self.assertEqual(self.msgs('printf("100%%\\n");'), [])

    def test_scanf(self):
        self.assertTrue(any("lee int" in m for m in self.msgs('float f; scanf("%d", &f);')))
        self.assertTrue(any("sin declarar" in m for m in self.msgs('scanf("%d", &q);')))

    def test_advertencias(self):
        _, ds, dm, _ = pipeline(envolver("int a; int b = a + 1; return b;"))
        self.assertTrue(any("inicializada" in d.msg for d in dm if d.nivel == "Advertencia"))


class Integracion(unittest.TestCase):
    def test_archivos_de_salida(self):
        import os, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            r = ejecutar("entrada.c", tmp, verbose=False)
            self.assertTrue(r["arbol"])
            for f in ("tokens.txt", "arbol.txt", "errores.txt", "interpretacion.txt", "arbol.dot"):
                self.assertTrue(os.path.exists(os.path.join(tmp, f)), f)
            for ej in ("error_lexico", "error_sintactico", "error_semantico"):
                r = ejecutar(f"ejemplos/{ej}.c", os.path.join(tmp, ej), verbose=False)
                self.assertGreater(r["lexicos"] + r["sintacticos"] + r["semanticos"], 0)


if __name__ == "__main__":
    unittest.main()



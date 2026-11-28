"""Fase 3: analizador semantico sobre el arbol de derivacion.

Comprueba: declaracion previa, redeclaracion, compatibilidad de tipos en
operaciones y asignaciones, y uso correcto de printf/scanf. Ademas interpreta
de forma simbolica las llamadas a E/S.
"""
import re
from lexer import Diag
from parser_apd import vacio, texto

NIVELES = {"Expr", "Conj", "Igual", "Rel", "Suma", "Prod"}
NUM = {"int", "char", "float"}
RE_SPEC = re.compile(r"%[-+ 0#]*\d*(?:\.\d+)?(?:l|h)?(.)")


class Simbolo:
    def __init__(self, tipo, tok, init):
        self.tipo, self.tok, self.init, self.usada = tipo, tok, init, False


class Semantico:
    def __init__(self):
        self.ambitos, self.diags, self.interp, self.nivel = [], [], [], 0
        self._avisados = set()

    # ------------------------------------------------------------ utilidades
    def error(self, tok, msg):
        self.diags.append(Diag("semántico", "Error", tok.linea, tok.col, msg))

    def aviso(self, tok, msg):
        self.diags.append(Diag("semántico", "Advertencia", tok.linea, tok.col, msg))

    def abrir(self):
        self.ambitos.append({})

    def cerrar(self):
        for nombre, s in self.ambitos.pop().items():
            if not s.usada:
                self.aviso(s.tok, f"la variable '{nombre}' se declara pero nunca se lee")

    def buscar(self, nombre):
        for a in reversed(self.ambitos):
            if nombre in a:
                return a[nombre]
        return None

    def declarar(self, tok, tipo, init):
        if tok.lexema in self.ambitos[-1]:
            previa = self.ambitos[-1][tok.lexema]
            self.error(tok, f"redeclaración de '{tok.lexema}' (ya declarada en la línea {previa.tok.linea})")
            return
        self.ambitos[-1][tok.lexema] = Simbolo(tipo, tok, init)

    def nota(self, linea, msg):
        self.interp.append(f"{'  ' * self.nivel}línea {linea}: {msg}")

    # ------------------------------------------------------------ tipos
    def compatible(self, dest, src, tok, ctx):
        if "error" in (dest, src) or dest == src:
            return
        if dest == "int" and src in ("char", "bool"):
            return
        if dest == "float" and src in ("int", "char", "bool"):
            return
        if dest == "char" and src == "int":
            self.aviso(tok, f"{ctx}: conversión de int a char puede truncar el valor")
        elif dest == "bool" and src in ("int", "char"):
            self.aviso(tok, f"{ctx}: conversión implícita de {src} a bool")
        else:
            self.error(tok, f"{ctx}: tipos incompatibles, no se puede asignar {src} a {dest}")

    def binop(self, tok, a, b, nodo_der):
        op = tok.lexema
        if "error" in (a, b):
            return "error"
        if op in ("+", "-", "*", "/"):
            if a not in NUM or b not in NUM:
                self.error(tok, f"operandos inválidos para '{op}': {a} y {b} (se requieren int, char o float)")
                return "error"
            if op == "/" and self.es_cero(nodo_der):
                self.error(tok, "división entre cero")
            return "float" if "float" in (a, b) else "int"
        if op == "%":
            if a not in ("int", "char") or b not in ("int", "char"):
                self.error(tok, f"'%' solo se aplica a enteros, no a {a} y {b}")
                return "error"
            if self.es_cero(nodo_der):
                self.error(tok, "módulo entre cero")
            return "int"
        if op in ("<", ">", "<=", ">="):
            if a not in NUM or b not in NUM:
                self.error(tok, f"no se puede comparar {a} con {b} usando '{op}'")
                return "error"
            return "bool"
        if op in ("==", "!="):
            if (a in NUM and b in NUM) or (a == b == "bool"):
                return "bool"
            self.error(tok, f"no se puede comparar {a} con {b} usando '{op}'")
            return "error"
        if op in ("&&", "||"):
            return "bool"
        return "error"

    def es_cero(self, n):
        while n.hijos:
            if n.sym in NIVELES and not vacio(n.hijos[1]):
                return False
            if n.sym == "Primario" and n.hijos[0].sym == "(":
                return False
            n = n.hijos[0]
        return n.tok is not None and n.sym in ("ENTERO", "REAL") and float(n.tok.lexema) == 0

    # ------------------------------------------------------------ expresiones
    def expr(self, n):
        s = n.sym
        if s in NIVELES:
            tipo = self.expr(n.hijos[0])
            resto = n.hijos[1]
            while not vacio(resto):
                op = resto.hijos[0]
                tok = op.tok or op.hijos[0].tok
                der = self.expr(resto.hijos[1])
                tipo = self.binop(tok, tipo, der, resto.hijos[1])
                resto = resto.hijos[2]
            return tipo
        if s == "Unario":
            h = n.hijos
            if len(h) == 1:
                return self.expr(h[0])
            t = self.expr(h[1])
            if t == "error":
                return t
            if h[0].sym == "!":
                return "bool"
            if t not in NUM:
                self.error(h[0].tok, f"el '-' unario no se aplica a {t}")
                return "error"
            return "float" if t == "float" else "int"
        # Primario
        h = n.hijos
        k = h[0].sym
        if k == "ID":
            tok = h[0].tok
            sim = self.buscar(tok.lexema)
            if sim is None:
                self.error(tok, f"variable '{tok.lexema}' usada sin declarar")
                return "error"
            sim.usada = True
            if not sim.init and tok.lexema not in self._avisados:
                self._avisados.add(tok.lexema)
                self.aviso(tok, f"la variable '{tok.lexema}' puede usarse sin haber sido inicializada")
            return sim.tipo
        if k == "(":
            return self.expr(h[1])
        return {"ENTERO": "int", "REAL": "float", "CARACTER": "char", "true": "bool", "false": "bool"}[k]

    # ------------------------------------------------------------ sentencias
    def programa(self, raiz):
        self.abrir()
        self.bloque(raiz.hijos[5])
        self.cerrar()
        return self.diags

    def bloque(self, n):
        self.abrir()
        self.sentencias(n.hijos[1])
        self.cerrar()

    def sentencias(self, n):
        while not vacio(n):
            self.sentencia(n.hijos[0])
            n = n.hijos[1]

    def cuerpo(self, n):
        self.nivel += 1
        self.abrir()
        self.sentencia(n)
        self.cerrar()
        self.nivel -= 1

    def sentencia(self, n):
        h = n.hijos
        k = h[0].sym
        if k == "Tipo":
            self.declaracion(h[0], h[1])
        elif k == "SentSimple":
            self.sentencia(h[0])
        elif k == "ID":
            self.asignacion(h[0].tok, h[1])
        elif k == "if":
            self.expr(h[2])
            self.nota(h[0].tok.linea, f"if ({texto(h[2])}): se evalúa la condición en tiempo de ejecución")
            self.cuerpo(h[4])
            if not vacio(h[5]):
                self.nota(h[5].hijos[0].tok.linea, "else: se ejecuta si la condición anterior es falsa")
                self.cuerpo(h[5].hijos[1])
        elif k == "while":
            self.expr(h[2])
            self.nota(h[0].tok.linea, f"while ({texto(h[2])}): el cuerpo se repite mientras la condición sea verdadera")
            self.cuerpo(h[4])
        elif k == "for":
            self.abrir()
            ini, cond, paso = h[2], h[4], h[6]
            if not vacio(ini):
                if ini.hijos[0].sym == "Tipo":
                    self.declaracion(ini.hijos[0], ini.hijos[1])
                else:
                    self.asignacion(ini.hijos[0].tok, ini.hijos[1])
            if not vacio(cond):
                self.expr(cond.hijos[0])
            if not vacio(paso):
                self.asignacion(paso.hijos[0].tok, paso.hijos[1])
            self.nota(h[0].tok.linea, f"for ({texto(ini)}; {texto(cond)}; {texto(paso)}): inicializa, "
                                      "evalúa la condición y aplica el paso en cada vuelta")
            self.cuerpo(h[8])
            self.cerrar()
        elif k == "Bloque":
            self.bloque(h[0])
        elif k == "printf":
            self.printf(h)
        elif k == "scanf":
            self.scanf(h)
        elif k == "return":
            t = self.expr(h[1])
            if t == "float":
                self.error(h[0].tok, "main devuelve int; no se puede retornar float")
            elif t == "error":
                pass
            self.nota(h[0].tok.linea, f"return {texto(h[1])}: termina main")

    def declaracion(self, tipo_n, lista):
        tipo = tipo_n.hijos[0].tok.lexema
        decl, resto = lista.hijos
        while True:
            idtok = decl.hijos[0].tok
            inic = decl.hijos[1]
            if not vacio(inic):
                te = self.expr(inic.hijos[1])
                self.compatible(tipo, te, idtok, f"inicialización de '{idtok.lexema}'")
            self.declarar(idtok, tipo, not vacio(inic))
            if vacio(resto):
                break
            decl, resto = resto.hijos[1], resto.hijos[2]

    def asignacion(self, idtok, sent):
        h = sent.hijos
        sim = self.buscar(idtok.lexema)
        if h[0].sym == "OpAsig":
            op = h[0].hijos[0].tok.lexema
            te = self.expr(h[1])
        else:
            op, te = h[0].sym, "int"
        if sim is None:
            self.error(idtok, f"variable '{idtok.lexema}' usada sin declarar")
            return
        if op == "=":
            self.compatible(sim.tipo, te, idtok, f"asignación a '{idtok.lexema}'")
            sim.init = True
            return
        # operaciones combinadas: x op= e  ==  x = x op e ; x++ ==  x += 1
        sim.usada = True
        if not sim.init and idtok.lexema not in self._avisados:
            self._avisados.add(idtok.lexema)
            self.aviso(idtok, f"la variable '{idtok.lexema}' puede usarse sin haber sido inicializada")
        base = {"++": "+", "--": "-"}.get(op, op[0])
        from lexer import Token
        res = self.binop(Token("OPERADOR", base, idtok.linea, idtok.col), sim.tipo, te,
                         h[1] if h[0].sym == "OpAsig" else sent)
        self.compatible(sim.tipo, res, idtok, f"operación '{op}' sobre '{idtok.lexema}'")

    # ------------------------------------------------------------ E/S
    @staticmethod
    def especificadores(fmt):
        specs, malos = [], []
        for m in RE_SPEC.finditer(fmt):
            c = m.group(1)
            if c == "%":
                continue
            (specs if c in "diufcs" else malos).append(c)
        return specs, malos

    def printf(self, h):
        tok_f = h[2].tok
        fmt = tok_f.lexema[1:-1]
        args, resto = [], h[3]
        while not vacio(resto):
            e = resto.hijos[1]
            args.append((e, self.expr(e)))
            resto = resto.hijos[2]
        specs, malos = self.especificadores(fmt)
        for c in malos:
            self.error(tok_f, f"especificador de formato '%{c}' no válido en printf")
        if len(specs) != len(args):
            self.error(tok_f, f"printf: el formato tiene {len(specs)} especificador(es) pero se pasan {len(args)} argumento(s)")
        for c, (e, t) in zip(specs, args):
            ok = {"d": ("int", "char", "bool"), "i": ("int", "char", "bool"), "c": ("char", "int"),
                  "f": ("float",), "u": ("int",), "s": ()}[c]
            if t == "error":
                continue
            if c == "s":
                self.error(tok_f, "'%s' no se admite: el subconjunto no tiene tipo cadena")
            elif t not in ok:
                self.error(tok_f, f"printf: '%{c}' espera {' o '.join(ok)} pero el argumento '{texto(e)}' es {t}")
        # interpretacion simbolica
        partes, ult, i = [], 0, 0
        for m in RE_SPEC.finditer(fmt):
            if m.group(1) == "%":
                continue
            partes.append(f'"{fmt[ult:m.start()]}"')
            if i < len(args):
                partes.append(f"⟨{texto(args[i][0])} : {args[i][1]}⟩")
            i += 1
            ult = m.end()
        partes.append(f'"{fmt[ult:]}"')
        self.nota(h[0].tok.linea, "printf → escribe en la salida estándar: " + " + ".join(p for p in partes if p != '""'))

    def scanf(self, h):
        tok_f = h[2].tok
        fmt = tok_f.lexema[1:-1]
        vars_, resto = [], h[3]
        while not vacio(resto):
            vars_.append(resto.hijos[2].tok)
            resto = resto.hijos[3]
        specs, malos = self.especificadores(fmt)
        for c in malos:
            self.error(tok_f, f"especificador de formato '%{c}' no válido en scanf")
        if len(specs) != len(vars_):
            self.error(tok_f, f"scanf: el formato tiene {len(specs)} especificador(es) pero se pasan {len(vars_)} variable(s)")
        esperado = {"d": "int", "i": "int", "f": "float", "c": "char"}
        for k, tok in enumerate(vars_):
            sim = self.buscar(tok.lexema)
            if sim is None:
                self.error(tok, f"variable '{tok.lexema}' usada sin declarar")
                continue
            sim.init = True
            if k < len(specs):
                c = specs[k]
                if c not in esperado:
                    self.error(tok_f, f"scanf no admite '%{c}' en este subconjunto")
                elif esperado[c] != sim.tipo:
                    self.error(tok, f"scanf: '%{c}' lee {esperado[c]} pero '{tok.lexema}' es {sim.tipo}")
        det = ", ".join(f"'{t.lexema}'" for t in vars_)
        tipos = ", ".join((self.buscar(t.lexema).tipo if self.buscar(t.lexema) else "?") for t in vars_)
        self.nota(h[0].tok.linea, f"scanf → lee de la entrada estándar ({tipos}) y lo guarda en {det}; "
                                  "esas variables quedan inicializadas")

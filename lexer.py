"""Fase 1: analizador lexico."""
import re
from dataclasses import dataclass

RESERVADAS = {"int", "float", "char", "bool", "if", "else", "while", "for",
              "scanf", "printf", "return", "main", "true", "false"}
OPS = ["<=", ">=", "==", "!=", "&&", "||", "++", "--", "+=", "-=", "*=", "/=", "%="]
OPS1 = set("+-*/%=<>!&")
DELIMS = set("(){};,")
LETRAS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_")
DIGITOS = set("0123456789")
RE_INCLUDE = re.compile(r'#\s*include\s*(<[^<>\s]+>|"[^"\s]+")')
RE_CHAR = re.compile(r"'(\\.|[^\\'\n])'")


@dataclass
class Token:
    tipo: str
    lexema: str
    linea: int
    col: int


@dataclass
class Diag:
    fase: str
    nivel: str  # Error | Advertencia
    linea: int
    col: int
    msg: str

    def __str__(self):
        return f"{self.nivel} {self.fase} [línea {self.linea}, columna {self.col}]: {self.msg}"


def analizar(src):
    toks, diags = [], []
    i, n, linea, ls = 0, len(src), 1, 0

    def error(col, lin, msg):
        diags.append(Diag("léxico", "Error", lin, col, msg))

    while i < n:
        c = src[i]
        if c == "\n":
            linea += 1; ls = i + 1; i += 1; continue
        if c in " \t\r\f\v":
            i += 1; continue
        col = i - ls + 1
        if c == "#":
            j = src.find("\n", i)
            j = n if j < 0 else j
            txt = src[i:j].rstrip()
            if RE_INCLUDE.fullmatch(txt):
                toks.append(Token("PREPROCESADOR", txt, linea, col))
            else:
                error(col, linea, f"directiva de preprocesador no soportada: '{txt}'")
            i = j; continue
        if src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j; continue
        if src.startswith("/*", i):
            k = src.find("*/", i + 2)
            if k < 0:
                error(col, linea, "comentario de bloque sin cerrar ('/*' sin '*/')")
                k = n - 2
            seg = src[i:k + 2]
            saltos = seg.count("\n")
            if saltos:
                linea += saltos; ls = i + seg.rfind("\n") + 1
            i = k + 2; continue
        if c in LETRAS:
            j = i
            while j < n and (src[j] in LETRAS or src[j] in DIGITOS):
                j += 1
            lex = src[i:j]
            toks.append(Token("PALABRA_RESERVADA" if lex in RESERVADAS else "IDENTIFICADOR", lex, linea, col))
            i = j; continue
        if c in DIGITOS:
            j = i
            while j < n and src[j] in DIGITOS:
                j += 1
            real = False
            if j + 1 < n and src[j] == "." and src[j + 1] in DIGITOS:
                real = True
                j += 1
                while j < n and src[j] in DIGITOS:
                    j += 1
            if j < n and (src[j] in LETRAS or src[j] == "."):
                while j < n and (src[j] in LETRAS or src[j] in DIGITOS or src[j] == "."):
                    j += 1
                error(col, linea, f"número mal formado '{src[i:j]}'")
            else:
                toks.append(Token("REAL" if real else "ENTERO", src[i:j], linea, col))
            i = j; continue
        if c == '"':
            j = i + 1
            while j < n and src[j] not in '"\n':
                j += 2 if src[j] == "\\" else 1
            if j >= n or src[j] != '"':
                error(col, linea, "cadena sin cerrar (falta '\"' antes del fin de línea)")
                i = min(j, n)
            else:
                toks.append(Token("CADENA", src[i:j + 1], linea, col))
                i = j + 1
            continue
        if c == "'":
            m = RE_CHAR.match(src, i)
            if m:
                toks.append(Token("CARACTER", m.group(0), linea, col))
                i = m.end()
            else:
                j = i + 1
                while j < n and src[j] not in "'\n":
                    j += 1
                error(col, linea, f"literal de carácter mal formado '{src[i:j + 1].rstrip()}'")
                i = j + 1 if j < n and src[j] == "'" else j
            continue
        op = next((o for o in OPS if src.startswith(o, i)), None)
        if op:
            toks.append(Token("OPERADOR", op, linea, col)); i += len(op); continue
        if c in OPS1:
            toks.append(Token("OPERADOR", c, linea, col)); i += 1; continue
        if c in DELIMS:
            toks.append(Token("DELIMITADOR", c, linea, col)); i += 1; continue
        if c == "|":
            error(col, linea, "'|' solitario no es válido (¿quiso escribir '||'?)")
        else:
            error(col, linea, f"carácter no reconocido '{c}'")
        i += 1
    toks.append(Token("EOF", "", linea, i - ls + 1))
    return toks, diags


def tabla_tokens(toks):
    filas = [f"{'Nº':>4}  {'TIPO':<18} {'LEXEMA':<24} {'LÍNEA':>5} {'COL':>4}",
             "-" * 60]
    for k, t in enumerate((t for t in toks if t.tipo != "EOF"), 1):
        filas.append(f"{k:>4}  {t.tipo:<18} {t.lexema:<24} {t.linea:>5} {t.col:>4}")
    filas.append(f"\nTotal de tokens: {len(toks) - 1}")
    return "\n".join(filas)

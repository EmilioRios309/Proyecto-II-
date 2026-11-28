"""Genera Documentacion_Analizador_C.pdf con reportlab.

Todo lo que depende del codigo (gramatica, tablas FIRST/FOLLOW, conteos de transiciones,
salidas de las corridas y resultado de las pruebas) se calcula aqui, no se escribe a mano.
Rellena las constantes de la portada (INTEGRANTES, PROFESOR, FECHA) antes de entregar.
"""
import contextlib
import textwrap
import datetime
import io
import os
import re
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, HRFlowable, Image, KeepTogether,
                                NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer, Table,
                                TableStyle, XPreformatted)
from reportlab.platypus.tableofcontents import TableOfContents

import lexer
import parser_apd
from gramatica import (NO_TERMINALES, TERMINALES, PRODUCCIONES, FIRST, FOLLOW, NULABLE, JERARQUIA, PREDICT,
                       GRAMATICA_TXT, CONFLICTOS, EPS)
from main import ejecutar

sys.stdout.reconfigure(encoding="utf-8")

# ----------------------------------------------------------------- datos de portada
INTEGRANTES = ""          # p. ej. "Nombre Apellido, Nombre Apellido"
MATERIA = "Lenguajes formales y autómatas"
PROFESOR = ""
FECHA = ""                # vacio = fecha de hoy

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
if not FECHA:
    hoy = datetime.date.today()
    FECHA = f"{hoy.day} de {MESES[hoy.month - 1]} de {hoy.year}"

os.makedirs("documentos", exist_ok=True)

# ----------------------------------------------------------------- fuentes
# El nombre interno 'Georgia' designa la familia serif del cuerpo (Palatino Linotype, con cifras alineadas).
FD = r"C:\Windows\Fonts"
MPL = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
for nombre, archivo in [("Georgia", "pala.ttf"), ("Georgia-B", "palab.ttf"), ("Georgia-I", "palai.ttf"),
                        ("Georgia-BI", "palabi.ttf"), ("Segoe", "segoeui.ttf"), ("SegoeSB", "seguisb.ttf"),
                        ("Consolas", "consola.ttf"), ("Consolas-B", "consolab.ttf"), ("SegoeSym", "seguisym.ttf")]:
    pdfmetrics.registerFont(TTFont(nombre, os.path.join(FD, archivo)))
pdfmetrics.registerFont(TTFont("DejaVu", os.path.join(MPL, "DejaVuSans.ttf")))
pdfmetrics.registerFontFamily("Georgia", normal="Georgia", bold="Georgia-B", italic="Georgia-I", boldItalic="Georgia-BI")
pdfmetrics.registerFontFamily("Consolas", normal="Consolas", bold="Consolas-B", italic="Consolas", boldItalic="Consolas-B")

_COBERTURA = {n: set(pdfmetrics.getFont(n).face.charToGlyph) for n in ("Georgia", "Consolas", "SegoeSB", "SegoeSym", "DejaVu")}


def esc(texto, base="Georgia"):
    """Escapa XML y envuelve en una fuente de respaldo los simbolos que la fuente base no tiene."""
    out = []
    for ch in texto:
        if ch == "&":
            out.append("&amp;")
        elif ch == "<":
            out.append("&lt;")
        elif ch == ">":
            out.append("&gt;")
        elif ord(ch) < 128 or ord(ch) in _COBERTURA[base]:
            out.append(ch)
        else:
            alt = next((f for f in ("SegoeSym", "DejaVu") if ord(ch) in _COBERTURA[f]), "DejaVu")
            out.append(f'<font name="{alt}">{ch}</font>')
    return "".join(out)


def md(texto, base="Georgia"):
    """Mini marcado: `codigo`, **negrita**, ~~cursiva~~, q_{sub}, x^{sup}."""
    partes = re.split(r"(`[^`]+`)", texto)
    res = []
    for i, p in enumerate(partes):
        if i % 2:
            res.append(f'<font name="Consolas" size="8.6" color="#1c3f6e">{esc(p[1:-1], "Consolas")}</font>')
        else:
            e = esc(p, base)
            e = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", e)
            e = re.sub(r"~~(.+?)~~", r"<i>\1</i>", e)
            e = re.sub(r"_\{(.+?)\}", r"<sub>\1</sub>", e)
            e = re.sub(r"\^\{(.+?)\}", r"<super>\1</super>", e)
            res.append(e)
    return "".join(res)


# ----------------------------------------------------------------- estilos
NAVY = colors.HexColor("#1f3a5f")
ACENTO = colors.HexColor("#2b6cb0")
GRIS = colors.HexColor("#5b6573")
LINEA = colors.HexColor("#d3dae3")
ZEBRA = colors.HexColor("#f4f7fb")

S = {}
S["body"] = ParagraphStyle("body", fontName="Georgia", fontSize=10.3, leading=14.8, spaceAfter=6.5, textColor=colors.HexColor("#1b1f24"))
S["H1"] = ParagraphStyle("H1", fontName="SegoeSB", fontSize=19, leading=23, textColor=NAVY, spaceBefore=0, spaceAfter=4)
S["H1x"] = ParagraphStyle("H1x", parent=S["H1"])
S["H2"] = ParagraphStyle("H2", fontName="SegoeSB", fontSize=12.5, leading=16, textColor=ACENTO, spaceBefore=12, spaceAfter=4, keepWithNext=1)
S["H3"] = ParagraphStyle("H3", fontName="SegoeSB", fontSize=10.3, leading=13, textColor=NAVY, spaceBefore=8, spaceAfter=2, keepWithNext=1)
S["cap"] = ParagraphStyle("cap", parent=S["body"], fontName="Georgia-I", fontSize=8.6, leading=11, textColor=GRIS, alignment=TA_CENTER, spaceAfter=10)
S["disp"] = ParagraphStyle("disp", parent=S["body"], alignment=TA_CENTER, leftIndent=20, rightIndent=20, spaceBefore=1, spaceAfter=5)
S["celda"] = ParagraphStyle("celda", fontName="Georgia", fontSize=8.8, leading=11.2)
S["celdaH"] = ParagraphStyle("celdaH", fontName="SegoeSB", fontSize=8.6, leading=11, textColor=colors.white)
S["celdaM"] = ParagraphStyle("celdaM", fontName="Consolas", fontSize=7.6, leading=9.6)
S["code"] = ParagraphStyle("code", fontName="Consolas", fontSize=7.8, leading=10, backColor=colors.HexColor("#f4f6f9"),
                           borderColor=LINEA, borderWidth=0.5, borderPadding=5, leftIndent=8, rightIndent=8,
                           spaceBefore=6, spaceAfter=10)
S["term"] = ParagraphStyle("term", parent=S["code"], textColor=colors.HexColor("#d6dde6"), backColor=colors.HexColor("#1e2430"),
                           borderColor=colors.HexColor("#1e2430"))
S["toc0"] = ParagraphStyle("toc0", fontName="SegoeSB", fontSize=11, leading=15, spaceBefore=9, textColor=NAVY)
S["toc1"] = ParagraphStyle("toc1", fontName="Georgia", fontSize=8.7, leading=9.9, leftIndent=16, textColor=colors.HexColor("#333b45"))

PAGE_W, PAGE_H = letter
MARGEN = 0.9 * inch
ANCHO = PAGE_W - 2 * MARGEN


def P(t, estilo="body"):
    return Paragraph(md(t), S[estilo])


def H1(t):
    return [PageBreak(), Paragraph(md(t, "SegoeSB"), S["H1"]), HRFlowable(width="100%", thickness=1.3, color=ACENTO, spaceAfter=10)]


def H2(t):
    return Paragraph(esc(t), S["H2"])


def H3(t):
    return Paragraph(esc(t), S["H3"])


def disp(t):
    return Paragraph(md(t), S["disp"])


def codigo(texto, estilo="code", ancho=102, sangria=6):
    salida = []
    for l in texto.rstrip("\n").split("\n"):
        salida += textwrap.wrap(l, ancho, subsequent_indent=" " * sangria, drop_whitespace=False,
                                break_long_words=True) or [""]
    return XPreformatted("\n".join(esc(l, "Consolas") for l in salida), S[estilo])


def gram_texto():
    from gramatica import CLASES
    lineas = []
    for A in NO_TERMINALES:
        alts = []
        for (a, r) in PRODUCCIONES:
            if a == A:
                alts.append(" ".join((s if (s in CLASES or s in NO_TERMINALES) else f"'{s}'") for s in r) if r else EPS)
        lineas.append(f"{A:<11}→ " + "  |  ".join(alts))
    return "\n".join(lineas)


def terminal(comando, salida):
    return codigo(f"PS C:\\LenguajeAutomatas> {comando}\n{salida}", "term")


def callout(titulo, texto, color="#2b6cb0", fondo="#eef4fb"):
    celda = [Paragraph(f'<font name="SegoeSB" color="{color}">{esc(titulo)}</font>', S["celda"]),
             Paragraph(md(texto), ParagraphStyle("c", parent=S["celda"], fontSize=9.2, leading=12.6, spaceBefore=2))]
    t = Table([[celda]], colWidths=[ANCHO])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(fondo)),
                           ("LINEBEFORE", (0, 0), (0, -1), 3, colors.HexColor(color)),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return [Spacer(1, 4), t, Spacer(1, 10)]


def tabla(filas, anchos, mono_cols=(), encabezado=True, centro=(), tam=None):
    """filas: lista de listas de str con marcado. anchos en fraccion del ancho de pagina."""
    datos = []
    for i, fila in enumerate(filas):
        r = []
        for j, c in enumerate(fila):
            if i == 0 and encabezado:
                r.append(Paragraph(md(c, "SegoeSB"), S["celdaH"]))
            elif j in mono_cols:
                r.append(Paragraph(esc(c, "Consolas"), S["celdaM"]))
            else:
                est = S["celda"]
                if j in centro:
                    est = ParagraphStyle("cc", parent=est, alignment=TA_CENTER)
                r.append(Paragraph(md(c), est))
        datos.append(r)
    t = Table(datos, colWidths=[a * ANCHO for a in anchos], repeatRows=1 if encabezado else 0)
    estilo = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), 0.4, LINEA),
              ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
              ("TOPPADDING", (0, 0), (-1, -1), 3.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.6),
              ("ROWBACKGROUNDS", (0, 1 if encabezado else 0), (-1, -1), [colors.white, ZEBRA])]
    if encabezado:
        estilo += [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, 0), "MIDDLE")]
    t.setStyle(TableStyle(estilo))
    return [t, Spacer(1, 10)]


def imagen(ruta, ancho, pie=None):
    w, h = ImageReader(ruta).getSize()
    elems = [Image(ruta, width=ancho, height=ancho * h / w)]
    if pie:
        elems.append(Paragraph(md(pie), S["cap"]))
    return [KeepTogether(elems)]


# ----------------------------------------------------------------- documento
class Doc(BaseDocTemplate):
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ("H1", "H2"):
            nivel = 0 if f.style.name == "H1" else 1
            texto = f.getPlainText()
            clave = f"sec{self.nsec}"
            self.nsec += 1
            self.canv.bookmarkPage(clave)
            self.canv.addOutlineEntry(texto, clave, nivel, closed=False)
            if nivel == 0:
                self.notify("TOCEntry", (nivel, texto, self.page))


def dibujar_portada(c, doc):
    w, h = letter
    c.saveState()
    c.setFillColor(NAVY)
    c.rect(0, h * 0.50, w, h * 0.50, stroke=0, fill=1)
    c.setFillColor(ACENTO)
    c.rect(0, h * 0.50 - 7, w, 7, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#9ec1e8"))
    c.setFont("SegoeSB", 10.5)
    c.drawString(62, h - 78, MATERIA.upper())
    c.setFillColor(colors.white)
    c.setFont("SegoeSB", 32)
    for i, linea in enumerate(["Analizador léxico,", "sintáctico y semántico", "de un subconjunto de C"]):
        c.drawString(62, h - 190 - i * 42, linea)
    c.setFont("Georgia-I", 13.5)
    c.setFillColor(colors.HexColor("#cfe0f4"))
    c.drawString(62, h * 0.50 + 46, "Gramática libre de contexto, autómata de pila y verificación de significado")
    # datos
    y = h * 0.50 - 80
    for etiqueta, valor in [("INTEGRANTES", INTEGRANTES), ("MATERIA", MATERIA), ("PROFESOR", PROFESOR), ("FECHA", FECHA)]:
        c.setFillColor(GRIS); c.setFont("SegoeSB", 8.5)
        c.drawString(62, y + 14, etiqueta)
        c.setFillColor(colors.HexColor("#1b1f24")); c.setFont("Georgia", 12)
        c.drawString(62, y - 2, valor)
        c.setStrokeColor(LINEA); c.setLineWidth(0.8)
        c.line(62, y - 7, w - 62, y - 7)
        y -= 52
    c.setFillColor(GRIS); c.setFont("Georgia-I", 9)
    c.drawString(62, 48, "Documento técnico del proyecto: documentación teórica, implementación y pruebas")
    c.restoreState()


def dibujar_pagina(c, doc):
    w, h = letter
    c.saveState()
    c.setFont("SegoeSB", 8)
    c.setFillColor(GRIS)
    c.drawString(MARGEN, h - 0.55 * inch, "Analizador léxico, sintáctico y semántico de un subconjunto de C")
    c.drawRightString(w - MARGEN, h - 0.55 * inch, MATERIA)
    c.setStrokeColor(LINEA); c.setLineWidth(0.6)
    c.line(MARGEN, h - 0.62 * inch, w - MARGEN, h - 0.62 * inch)
    c.line(MARGEN, 0.62 * inch, w - MARGEN, 0.62 * inch)
    c.setFont("Georgia", 9)
    c.drawCentredString(w / 2, 0.42 * inch, str(doc.page))
    c.restoreState()


# ----------------------------------------------------------------- figuras (matplotlib)
def figura_flujo(ruta):
    fig, ax = plt.subplots(figsize=(10.5, 2.6))
    ax.set_xlim(0, 21); ax.set_ylim(0, 5); ax.axis("off")
    cajas = [("entrada.c", 1.7, "#e8eef6"), ("Análisis\nléxico", 5.6, "#cfe0f4"), ("Análisis\nsintáctico", 10.5, "#cfe0f4"),
             ("Análisis\nsemántico", 15.4, "#cfe0f4"), ("Reportes", 19.5, "#e8eef6")]
    for t, x, col in cajas:
        ax.add_patch(FancyBboxPatch((x - 1.55, 1.7), 3.1, 1.9, boxstyle="round,pad=0.08", fc=col, ec="#1f3a5f", lw=1.2))
        ax.text(x, 2.65, t, ha="center", va="center", fontsize=10, color="#1f3a5f", weight="bold")
    etiquetas = ["tokens", "árbol de\nderivación", "errores e\ninterpretación"]
    for (x1, x2), et in zip([(3.4, 4.0), (7.3, 8.9), (12.2, 13.8)], etiquetas):
        ax.add_patch(FancyArrowPatch((x1 + 0.35, 2.65), (x2 + 0.1, 2.65), arrowstyle="-|>", mutation_scale=14, color="#1f3a5f"))
        ax.text((x1 + x2) / 2 + 0.2, 1.05, et, ha="center", va="center", fontsize=8.5, color="#5b6573")
    ax.add_patch(FancyArrowPatch((17.1, 2.65), (17.95, 2.65), arrowstyle="-|>", mutation_scale=14, color="#1f3a5f"))
    fig.savefig(ruta, dpi=200, bbox_inches="tight"); plt.close(fig)


def figura_apd(ruta):
    fig, ax = plt.subplots(figsize=(14, 5.4))
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(0, 30); ax.set_ylim(1, 12)
    nodos = {"q_ini": (2.5, 6), "q_a": (10, 6), "q_b": (17.5, 6), "q_$": (23, 6), "qf": (28, 6)}
    for n, (x, y) in nodos.items():
        ax.add_patch(Circle((x, y), 1.3, fc="#eef4fb", ec="#1f3a5f", lw=1.5))
        if n == "qf":
            ax.add_patch(Circle((x, y), 1.07, fc="none", ec="#1f3a5f", lw=1.5))
        ax.text(x, y, n, ha="center", va="center", fontsize=12, color="#1f3a5f")
    ax.annotate("", xy=(1.1, 6), xytext=(-0.8, 6), arrowprops=dict(arrowstyle="-|>", color="#1f3a5f", lw=1.4))

    def arco(p, q, txt, estilo="-"):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=15, shrinkA=20, shrinkB=20,
                                     linestyle=estilo, color="#1f3a5f", lw=1.4))
        ax.text((p[0] + q[0]) / 2, 6.8, txt, ha="center", fontsize=9.5, color="#333b45")

    arco((2.5, 6), (10, 6), "a, Z$_0$ / Programa Z$_0$")
    arco((10, 6), (17.5, 6), "b, a / ε")
    arco((17.5, 6), (23, 6), "…", "--")
    arco((23, 6), (28, 6), "ε, Z$_0$ / Z$_0$")
    for x in (10, 17.5):
        ax.add_patch(FancyArrowPatch((x - 0.8, 7.2), (x + 0.8, 7.2), connectionstyle="arc3,rad=-1.8",
                                     arrowstyle="-|>", mutation_scale=15, color="#1f3a5f", lw=1.4))
        ax.text(x, 9.7, "ε, A / α\nsi el símbolo del estado\n∈ PREDICT(A → α)", ha="center", fontsize=9, color="#333b45")
    fig.savefig(ruta, dpi=200, bbox_inches="tight"); plt.close(fig)


figura_flujo("documentos/flujo.png")
figura_apd("documentos/diagrama_apd.png")

EJ_ARBOL = "int main() { int x = 3 + 4 * 2; }\n"
raiz_ej, _, _ = parser_apd.analizar(lexer.analizar(EJ_ARBOL)[0])
parser_apd.dibujar_arbol(raiz_ej, "documentos/arbol_ejemplo.png")

EJ_TRAZA = "int main() { while (a) { ; } }\n"
_, _, traza_ej = parser_apd.analizar(lexer.analizar(EJ_TRAZA)[0])

# ----------------------------------------------------------------- ejecuciones y pruebas
def leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return f.read()


corridas, consolas = {}, {}
for nombre, ruta in [("entrada", "entrada.c"), ("error_lexico", "ejemplos/error_lexico.c"),
                     ("error_sintactico", "ejemplos/error_sintactico.c"), ("error_semantico", "ejemplos/error_semantico.c")]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        corridas[nombre] = ejecutar(ruta, os.path.join("salida", nombre), verbose=True)
    consolas[nombre] = buf.getvalue()

res = subprocess.run([sys.executable, "-m", "unittest", "-v", "test_compilador"], capture_output=True, text=True, encoding="utf-8")
salida_pruebas = res.stdout + res.stderr
por_clase = {}
vistos = set()
for m in re.finditer(r"\(test_compilador\.(\w+)\.(\w+)\)", salida_pruebas):
    if m.groups() not in vistos:
        vistos.add(m.groups())
        por_clase.setdefault(m.group(1), []).append("ok" if res.returncode == 0 else "?")
total_pruebas = sum(len(v) for v in por_clase.values())
ok_pruebas = total_pruebas if res.returncode == 0 else 0

# ----------------------------------------------------------------- numeros derivados
nT = len(TERMINALES)
n_exp = sum(len(PREDICT[i]) for i in range(len(PRODUCCIONES)))
n_match = nT * (nT + 1)
n_ini = nT + 1
n_tot = n_ini + n_exp + n_match + 1
n_Q = nT + 3

# ================================================================= CONTENIDO
E = []  # story

E += [NextPageTemplate("normal"), PageBreak()]
E += [Paragraph("Contenido", S["H1x"]), HRFlowable(width="100%", thickness=1.3, color=ACENTO, spaceAfter=10)]
toc = TableOfContents()
toc.levelStyles = [S["toc0"]]
toc.dotsMinLevel = 0
E += [toc]

# ---------------------------------------------------------------- 1
E += H1("1. Introducción")
E += [H2("1.1 Qué hace el proyecto")]
E += [P("Este documento describe el analizador que construimos para un subconjunto del lenguaje C. El programa lee un archivo con código fuente (`entrada.c`) y lo procesa en tres etapas. Primero separa el texto en tokens. Después comprueba que los tokens respeten una gramática libre de contexto y, si es así, construye el árbol de derivación. Por último revisa que el programa tenga sentido: que las variables estén declaradas, que los tipos sean compatibles y que `printf` y `scanf` se usen con los argumentos correctos."),
       P("Cada etapa usa un modelo distinto de la teoría. Los tokens se reconocen con expresiones regulares, que equivalen a un autómata finito. La estructura del programa se valida con una gramática libre de contexto y un autómata de pila determinista. El significado, que ninguno de los dos modelos anteriores puede expresar, se comprueba con una tabla de símbolos. La sección 5 explica con el lema del bombeo por qué hacen falta los tres niveles.")]
E += imagen("documentos/flujo.png", ANCHO, "Figura 1. Flujo general: cada fase consume la salida de la anterior.")

E += [H2("1.2 Subconjunto de C que se reconoce")]
E += tabla([
    ["Elemento", "Qué se acepta"],
    ["Programa", "Directivas `#include` seguidas de `int main() { ... }`."],
    ["Tipos", "`int`, `float`, `char` y `bool`."],
    ["Declaraciones", "Una o varias variables por línea, con inicialización opcional: `int a = 1, b;`."],
    ["Asignación", "`=`, `+=`, `-=`, `*=`, `/=`, `%=`, además de `++` y `--`."],
    ["Control", "`if` / `else`, `while`, `for`, bloques anidados y `return`."],
    ["Expresiones", "Aritméticas (`+ - * / %`), relacionales (`< > <= >=`), de igualdad (`== !=`), lógicas (`&& || !`), paréntesis y literales enteros, reales, de carácter y `true` / `false`."],
    ["Entrada y salida", "`printf` y `scanf` con `%d`, `%i`, `%u`, `%c`, `%f` y `%%`."],
    ["Fuera del alcance", "Funciones definidas por el usuario, arreglos, apuntadores (salvo `&variable` en `scanf`), cadenas como tipo de dato, `switch` y `do-while`."],
], [0.2, 0.8])
E += callout("Una restricción de diseño",
             "El cuerpo de un `if`, `while` o `for` que no lleva llaves solo puede ser una sentencia simple. Para anidar una estructura de control dentro de otra hay que usar `{ }`. Con esa restricción la gramática deja de ser ambigua y sigue siendo LL(1). La sección 3.4 explica el razonamiento.")

E += [H2("1.3 Herramientas y organización del código")]
E += [P("El equipo no tenía a mano un compilador de C ni Flex y Bison, así que el proyecto está escrito en Python 3. No se usó ningún generador de analizadores. El escáner se programó a mano y el analizador sintáctico es un reconocedor dirigido por tabla, es decir, la implementación directa del autómata de pila de la sección 4. La tabla se calcula sola a partir de la misma gramática que aparece en este documento, de modo que el código y la teoría no pueden diferir.")]
E += tabla([
    ["Archivo", "Función"],
    ["`lexer.py`", "Analizador léxico: tokens, posiciones y errores léxicos."],
    ["`gramatica.py`", "Gramática, cálculo de FIRST, FOLLOW y de la tabla LL(1)."],
    ["`parser_apd.py`", "Autómata de pila: reconocimiento, árbol de derivación, errores sintácticos y recuperación."],
    ["`semantico.py`", "Tabla de símbolos, verificación de tipos, revisión de `printf` y `scanf`, interpretación simbólica."],
    ["`main.py`", "Programa principal. Ejecuta las tres fases y escribe los archivos de salida."],
    ["`test_compilador.py`", f"{total_pruebas} pruebas automáticas."],
    ["`documentacion.py`", "Genera este PDF a partir del propio código."],
    ["`entrada.c`, `ejemplos/`", "Programa válido y tres programas con errores léxicos, sintácticos y semánticos."],
], [0.28, 0.72])
E += [P("Para analizar un archivo y generar todos los reportes:")]
E += [codigo("python main.py entrada.c            # escribe en salida/entrada/\npython main.py ejemplos/error_semantico.c -o mi_carpeta\npython -m unittest -v test_compilador")]
E += tabla([
    ["Archivo de salida", "Contenido"],
    ["`tokens.txt`", "Tabla de tokens con tipo, lexema, línea y columna."],
    ["`arbol.txt`, `arbol.dot`, `arbol.png`", "Árbol de derivación completo (texto), compacto para Graphviz y compacto como imagen (esta última solo si el árbol tiene hasta 160 hojas)."],
    ["`errores.txt`", "Errores léxicos, sintácticos y semánticos, más las advertencias."],
    ["`interpretacion.txt`", "Qué escribiría `printf` y qué leería `scanf`, de forma simbólica."],
    ["`traza_apd.txt`", "Configuraciones del autómata de pila paso a paso."],
], [0.34, 0.66])

# ---------------------------------------------------------------- 2
E += H1("2. Fase 1: análisis léxico")
E += [P("El analizador léxico recorre el archivo carácter por carácter y siempre toma el lexema más largo posible. Cada token queda registrado con su clase, su texto y la posición donde empieza (línea y columna, contando desde 1). Los espacios, los saltos de línea y los comentarios (`// ...` y `/* ... */`) se descartan, pero se cuentan para que las posiciones sean correctas.")]
E += [H2("2.1 Clases de token")]
E += tabla([
    ["Clase", "Expresión regular", "Ejemplos"],
    ["PALABRA_RESERVADA", "int float char bool if else while for scanf printf return main true false", "`int`, `while`, `printf`"],
    ["IDENTIFICADOR", "[A-Za-z_][A-Za-z0-9_]*", "`suma`, `_x1`"],
    ["ENTERO", "[0-9]+", "`0`, `42`"],
    ["REAL", "[0-9]+ . [0-9]+", "`3.14`"],
    ["CARACTER", "' ( \\\\. | [^\\\\'\\n] ) '", "`'a'`, `'\\n'`"],
    ["CADENA", "\" ( \\\\. | [^\\\\\"\\n] )* \"", "`\"x = %d\\n\"`"],
    ["OPERADOR", "<= >= == != && || ++ -- += -= *= /= %=  y  + - * / % = < > ! &", "`<=`, `&&`, `+=`"],
    ["DELIMITADOR", "( ) { } ; ,", "`;`, `{`"],
    ["PREPROCESADOR", "#include <archivo> | #include \"archivo\"", "`#include <stdio.h>`"],
], [0.22, 0.5, 0.28], mono_cols=(1,))
E += [P("Un identificador que coincide con una palabra reservada se clasifica como reservada. Esto es lo que hace el escáner al terminar de leer un identificador.")]
E += [H2("2.2 Errores léxicos")]
E += [P("Cuando aparece un error léxico se informa y se descarta el carácter o lexema problemático para seguir escaneando. Así se pueden reportar varios errores en una sola pasada.")]
E += tabla([
    ["Situación", "Ejemplo", "Mensaje"],
    ["Carácter fuera del lenguaje", "`3 @ 4`", "carácter no reconocido '@'"],
    ["`|` o `&` sueltos", "`a | b`", "'|' solitario no es válido (¿quiso escribir '||'?)"],
    ["Número mal formado", "`12ab`, `1.2.3`", "número mal formado '12ab'"],
    ["Carácter mal formado", "`'xy'`", "literal de carácter mal formado"],
    ["Cadena sin cerrar", "`\"hola`", "cadena sin cerrar"],
    ["Comentario sin cerrar", "`/* ...`", "comentario de bloque sin cerrar"],
    ["Directiva distinta de `#include`", "`#define X 1`", "directiva de preprocesador no soportada"],
], [0.28, 0.2, 0.52])
E += callout("Si hay errores léxicos no se analiza la sintaxis",
             "Los tokens descartados dejarían la secuencia incompleta y el analizador sintáctico reportaría errores que en realidad no existen. Por eso, con errores léxicos solo se informan esos y se pide corregirlos primero.", color="#b7791f", fondo="#fff8e8")
E += [H2("2.3 Ejemplo de salida")]
E += [P("Primeras filas de `tokens.txt` para el programa `entrada.c`:")]
filas_tok = [["Nº", "Tipo", "Lexema", "Línea", "Col"]]
cuerpo = [l for l in leer("salida/entrada/tokens.txt").splitlines()[2:] if l.strip() and l.strip()[0].isdigit()][:14]
for l in cuerpo:
    partes = l.split()
    filas_tok.append([partes[0], partes[1], partes[2], partes[3], partes[4]])
E += tabla(filas_tok, [0.08, 0.34, 0.3, 0.14, 0.14], mono_cols=(1, 2), centro=(0, 3, 4))

# ---------------------------------------------------------------- 3
E += H1("3. Gramática libre de contexto")
E += [H2("3.1 Definición formal")]
E += [P(f"La gramática es G = (V, Σ, P, S), con {len(NO_TERMINALES)} no terminales, {nT} terminales y {len(PRODUCCIONES)} producciones. El símbolo inicial es `Programa`.")]
E += tabla([
    ["Componente", "Contenido"],
    ["V (no terminales)", ", ".join(f"`{n}`" for n in NO_TERMINALES)],
    ["Σ (terminales)", ", ".join(f"`{t}`" for t in TERMINALES) + ".  `ID`, `ENTERO`, `REAL`, `CARACTER`, `CADENA` y `PREP` son clases de token que entrega el analizador léxico."],
    ["S", "`Programa`"],
    ["P", f"{len(PRODUCCIONES)} producciones, listadas a continuación agrupadas por no terminal y numeradas en el anexo A."],
], [0.2, 0.8])
E += [H2("3.2 Producciones")]
E += [P("Las barras separan alternativas del mismo no terminal y `ε` es la cadena vacía. Las comillas simples marcan terminales literales.")]
E += [codigo(gram_texto(), sangria=13)]

E += [H2("3.3 Jerarquía de operadores")]
E += [P("Cada nivel de prioridad es un no terminal distinto. Un operando de un nivel solo puede ser una expresión del nivel inmediatamente superior, así que un operador de baja prioridad nunca puede quedar debajo de uno de alta prioridad en el árbol. La tabla va de menor a mayor prioridad.")]
E += tabla([["Nivel", "Operadores", "Asociatividad", "No terminal"]] + [[a, f"`{b}`", c, f"`{d}`"] for a, b, c, d in JERARQUIA],
           [0.18, 0.3, 0.26, 0.26])
E += [P("Con esta estructura `3 + 4 * 2` se deriva como `3 + (4 * 2)`: el `*` se reconoce en `Prod`, que es un nivel más profundo que `Suma`. Del mismo modo `a < b + 1` agrupa primero la suma. Las relacionales quedan después de la aritmética y los operadores lógicos después de las relacionales.")]
E += imagen("documentos/arbol_ejemplo.png", ANCHO * 0.9,
            "Figura 2. Árbol de derivación compacto de `int x = 3 + 4 * 2;`. Los nodos ε y las cadenas de un solo hijo se omiten. La multiplicación cuelga de la suma.")

E += [H2("3.4 Eliminación de ambigüedad")]
E += [H3("Recursión por la izquierda")]
E += [P("La forma natural de escribir una suma es recursiva por la izquierda y expresa bien la asociatividad. Un reconocedor descendente, en cambio, entraría en un ciclo infinito con ella, así que se reescribe con un auxiliar:")]
E += [codigo("Suma  → Suma + Prod | Prod            (recursiva por la izquierda)\nSuma  → Prod SumaR\nSumaR → OpSuma Prod SumaR | ε              (equivalente, sin recursión izquierda)")]
E += [P("Las dos formas generan el mismo lenguaje. La asociatividad izquierda (`a - b - c` es `(a - b) - c`) se conserva porque el análisis semántico recorre la cadena `SumaR` de izquierda a derecha y aplica cada operador al resultado acumulado.")]
E += [H3("Factorización")]
E += [P("Los prefijos comunes se sacaron a no terminales auxiliares (`SentId`, `InicOpt`, `ListaDeclR`, `SinoOpt` y otros). Así cada producción se elige mirando un solo símbolo de entrada.")]
E += [H3("El else colgante")]
E += [P("El caso clásico de ambigüedad en C es el `else` colgante. Con la regla ingenua `Sentencia → if ( Expr ) Sentencia | if ( Expr ) Sentencia else Sentencia`, la cadena `if (a) if (b) x; else y;` tiene dos árboles, según el `else` pertenezca al `if` interno o al externo. C lo resuelve con una convención (el `else` se une al `if` más cercano) que no está escrita en la gramática. La solución de los libros, que separa sentencias cerradas y abiertas, sí es no ambigua, pero no es LL(1): para elegir entre las dos formas habría que mirar arbitrariamente lejos, algo que un autómata de pila determinista no puede hacer."),
       P("Para tener a la vez una gramática no ambigua y un autómata determinista sin reglas de desempate, cambiamos la gramática. El cuerpo de un `if`, `while` o `for` sin llaves solo puede ser un bloque o una sentencia simple:")]
E += [codigo("Cuerpo    → Bloque | SentSimple          SentSimple = asignación, printf, scanf, return o ;\nSentencia → if ( Expr ) Cuerpo SinoOpt | while ( Expr ) Cuerpo | for ( ... ) Cuerpo | ...\nSinoOpt   → else Sentencia | ε")]
E += [P("Como el cuerpo de un `if` no puede contener otro `if` sin llaves, un `else` solo puede unirse al `if` cuyo cuerpo acaba de terminar. La forma `else if` sigue disponible porque la rama `else` acepta cualquier sentencia. Para anidar estructuras de control se usan llaves, que es lo que recomiendan casi todas las guías de estilo."),
       P(f"El costo es que el subconjunto de C es un poco más estricto: `if (a) if (b) x;` sin llaves se rechaza con un mensaje que sugiere usarlas. A cambio la tabla LL(1) tiene {len(CONFLICTOS)} conflictos y los conjuntos PREDICT de las producciones de cada no terminal son disjuntos. Esa propiedad se comprueba en `test_compilador.py`.")]

E += [H2("3.5 Conjuntos FIRST y FOLLOW")]
E += [P("Se calculan automáticamente con el algoritmo de punto fijo. Son la base de la tabla LL(1). El símbolo `$` marca el fin de la entrada.")]
ff = [["No terminal", "FIRST", "FOLLOW"]]
for a in NO_TERMINALES:
    f = sorted(FIRST[a] - {EPS}) + ([EPS] if a in NULABLE else [])
    ff.append([a, "  ".join(f), "  ".join(sorted(FOLLOW[a]))])
E += tabla(ff, [0.16, 0.42, 0.42], mono_cols=(0, 1, 2))

# ---------------------------------------------------------------- 4
E += H1("4. Autómata de pila determinista")
E += [P("Como la gramática es LL(1), existe un autómata de pila determinista que reconoce exactamente las cadenas de L(G). Funciona construyendo una derivación por la izquierda: en la cima de la pila está lo que falta por derivar y, según el siguiente símbolo de entrada, decide qué producción aplicar o qué terminal emparejar."),
       P("El modelo estándar de autómata de pila solo permite que cada movimiento lea un símbolo de entrada o ε. Una expansión `A → α` depende además del siguiente símbolo sin consumirlo, así que ese símbolo se guarda en el estado: ~~q_{a} significa «el siguiente símbolo de entrada es a»~~. De esa manera δ cumple la definición sin necesitar lookahead aparte.")]
E += [H2("4.1 Definición formal")]
E += [disp("M = (Q, Σ', Γ, δ, q_{ini}, Z_{0}, F)")]
E += tabla([
    ["Componente", "Definición"],
    ["Σ'", f"Σ ∪ {{$}}. Los {nT} terminales de la gramática más el marcador de fin de entrada. La cadena de entrada es w$."],
    ["Q", f"{{q_{{ini}}, q_{{f}}}} ∪ {{q_{{a}} : a ∈ Σ'}}, con {n_Q} estados."],
    ["Γ", "V ∪ Σ ∪ {Z_{0}}: no terminales, terminales y el fondo de pila. El `$` no se apila."],
    ["q_{ini}", "Estado inicial."],
    ["Z_{0}", "Símbolo inicial de la pila."],
    ["F", "{q_{f}}. Se acepta por estado final."],
], [0.16, 0.84])
E += [H2("4.2 Función de transición")]
E += tabla([
    ["N.º", "Transición", "Se aplica cuando", "Cantidad"],
    ["(1)", "δ(q_{ini}, a, Z_{0}) = {(q_{a}, Programa Z_{0})}", "Para todo a ∈ Σ'. Lee el primer símbolo, lo guarda en el estado y apila el símbolo inicial.", str(n_ini)],
    ["(2)", "δ(q_{a}, ε, A) = {(q_{a}, α)}", "Para cada producción A → α tal que a ∈ PREDICT(A → α). Se apila α con su primer símbolo en la cima.", str(n_exp)],
    ["(3)", "δ(q_{a}, b, a) = {(q_{b}, ε)}", "Para a ∈ Σ y b ∈ Σ'. La cima es el terminal a, igual al símbolo guardado: se desapila y se lee el siguiente, b.", str(n_match)],
    ["(4)", "δ(q_{$}, ε, Z_{0}) = {(q_{f}, Z_{0})}", "La entrada se agotó (el $ ya se leyó) y en la pila solo queda Z_{0}. Acepta.", "1"],
], [0.07, 0.34, 0.49, 0.1], centro=(0, 3))
E += [P(f"En total son {n_tot} transiciones. Las de tipo (2) corresponden una a una a las celdas de la tabla LL(1).")]
E += [H2("4.3 Por qué es determinista")]
E += [P("En cualquier configuración hay a lo sumo un movimiento aplicable. En q_{ini} solo existe (1), que se elige por el símbolo leído. Si la cima es un no terminal A, solo puede aplicarse (2), y como la gramática es LL(1) los conjuntos PREDICT de las producciones de A son disjuntos, de modo que un símbolo a pertenece a lo sumo a uno de ellos. Si la cima es un terminal, solo puede aplicarse (3). Los movimientos (2) y (3) no compiten porque uno exige un no terminal y el otro un terminal en la cima, que es la condición habitual de un autómata de pila determinista: si hay movimiento ε para una cima, no hay otro que lea entrada con esa misma cima. Por último, (4) exige Z_{0} en la cima y ningún otro movimiento la usa."),
       P("Si ninguna transición es aplicable, el autómata se detiene y se informa un error sintáctico. No hay reglas externas de desempate, porque el conflicto del `else` se eliminó en la gramática.")]
E += imagen("documentos/diagrama_apd.png", ANCHO,
            f"Figura 3. Diagrama del autómata. Hay un estado q_{{a}} por cada a ∈ Σ' ({nT + 1} en total); todos tienen las transiciones (2) y (3), y q_{{$}} además tiene la de aceptación.")
E += [H2("4.4 Cómo se usa la pila")]
E += [P("Los delimitadores anidados se manejan con la propia estructura de la pila. Al ver `{` el autómata aplica `Bloque → { Sentencias }` y el `}` queda apilado debajo de `Sentencias`. Cada bloque interno apila su propio `}` encima, de modo que las llaves se desapilan en orden inverso al de apertura. Una llave de más o de menos deja la pila en un estado que no coincide con la entrada y se informa un error. Los paréntesis funcionan igual a través de `Primario → ( Expr )`."),
       P("Con `if`, `while` y `for` la producción apila `( Expr ) Cuerpo SinoOpt`. El cuerpo y el `else` pendiente quedan guardados en la pila mientras se analiza lo que hay dentro.")]
E += [H2("4.5 Ejemplo de ejecución")]
E += [P(f"Entrada: `{EJ_TRAZA.strip()}`. En cada fila se ve el estado, lo que falta por leer y el contenido de la pila con la cima a la izquierda. Observe cómo los dos `}}` esperan en la pila hasta que se terminan de analizar las sentencias que encierran.")]
E += [CondPageBreak(2.6 * inch)]
filas = [["Paso", "Estado", "Entrada", "Pila", "Movimiento"]]
rx = re.compile(r"^\((q\[.*?\]|q_ini|qf), \[(.*?)\], (.*?)\)(?:   -- (.*))?$")
paso = 0
for l in traza_ej:
    m = rx.match(l)
    if not m or m.group(1) == "q_ini":
        continue
    est, ent, pila, acc = m.groups()
    acc = acc or ""
    if "emparejar" in acc:
        t = re.search(r"emparejar (\S+),", acc).group(1)
        mov = f"Emparejar {t} y leer el siguiente"
    elif "→" in acc:
        mov = "Expandir " + acc.split("): ", 1)[1]
    elif "ACEPTA" in acc:
        mov = "Aceptar"
    else:
        mov = "Leer el primer símbolo y apilar Programa"
    filas.append([str(paso), est, ent or "(vacía)", pila, mov])
    paso += 1
E += tabla(filas, [0.06, 0.1, 0.2, 0.34, 0.3], mono_cols=(1, 2, 3, 4), centro=(0,))

# ---------------------------------------------------------------- 5
E += H1("5. Lema del bombeo")
E += [P("El lema del bombeo sirve para demostrar que un lenguaje **no** pertenece a una clase. Aquí lo usamos dos veces para justificar el diseño del analizador, y una tercera para mostrar que la gramática sí cumple la propiedad de bombeo de los lenguajes libres de contexto.")]
E += [H2("5.1 Los bloques anidados no son regulares")]
E += [P("Consideremos el patrón de llaves anidadas de un programa:"), disp("L = { {^{n} }^{n} : n ≥ 0 }"),
       P("Supongamos que L es regular, con longitud de bombeo p. La cadena s = {^{p} }^{p} está en L y tiene |s| ≥ p. El lema garantiza una descomposición s = xyz con |xy| ≤ p, |y| ≥ 1 y xy^{i}z ∈ L para todo i ≥ 0. Como |xy| ≤ p, la parte y está formada solo por llaves de apertura: y = {^{k} con k ≥ 1. Al bombear con i = 2 se obtiene"),
       disp("xy^{2}z = {^{p+k} }^{p}"),
       P("que tiene más llaves de apertura que de cierre y por tanto no pertenece a L. Esa contradicción muestra que L no es regular. Un autómata finito no puede contar llaves, y por eso el reconocimiento de la estructura necesita una pila. Lo mismo ocurre con los paréntesis. Es la razón por la que el análisis léxico (modelo regular) se separa del sintáctico (modelo libre de contexto).")]
E += [H2("5.2 La gramática cumple el bombeo de los lenguajes libres de contexto")]
E += [P("L sí es libre de contexto: lo genera, por ejemplo, la regla B → {B} | ε. Para ver el bombeo en la gramática del proyecto tomemos A = `Sentencia`. En G existen estas derivaciones:"),
       disp("A ⇒* if ( ID ) { A }"),
       P("pues `Sentencia ⇒ if ( Expr ) Cuerpo SinoOpt`, con `Expr ⇒* ID`, `Cuerpo ⇒ Bloque ⇒ { Sentencias }`, `Sentencias ⇒ Sentencia Sentencias` y las dos últimas ya en ε; y además"),
       disp("A ⇒ ;        Programa ⇒* int main ( ) { A }"),
       P("Con la cadena de tokens s = `int main ( ) { if ( ID ) { ; } }` tomamos la descomposición s = uvxyz con"),
       disp("u = int main ( ) {      v = if ( ID ) {      x = ;      y = }      z = }"),
       P("Se cumple |vy| = 6 ≥ 1 y |vxy| = 7. Como A ⇒* vAy y A ⇒* x, repetir i veces la primera derivación demuestra que uv^{i}xy^{i}z ∈ L(G) para todo i ≥ 0:")]
E += tabla([["i", "Cadena uv^{i}xy^{i}z", "¿En L(G)?"],
            ["0", "int main ( ) { ; }", "sí"],
            ["1", "int main ( ) { if ( ID ) { ; } }", "sí (es s)"],
            ["2", "int main ( ) { if ( ID ) { if ( ID ) { ; } } }", "sí"]],
           [0.08, 0.72, 0.2], mono_cols=(1,), centro=(0, 2))
E += [P("Es el bombeo de las estructuras anidadas: el no terminal `Sentencia` aparece repetido en una rama del árbol de derivación y el fragmento entre las dos apariciones puede repetirse tantas veces como se quiera.")]
E += [H2("5.3 «Declarar antes de usar» no es libre de contexto")]
E += [P("Esta propiedad se puede modelar con el lenguaje L_{2} = { wcw : w ∈ {a, b}* }, donde w es el nombre de una variable, c separa la declaración del uso y la segunda w es el uso. Probamos que L_{2} no es libre de contexto."),
       P("Supongamos que lo es, con longitud de bombeo p ≥ 1, y sea s = a^{p}b^{p}c a^{p}b^{p} ∈ L_{2}. El lema da s = uvxyz con |vxy| ≤ p, |vy| ≥ 1 y uv^{i}xy^{i}z ∈ L_{2} para todo i ≥ 0. Toda palabra de L_{2} tiene exactamente una `c` y las cadenas a ambos lados de ella son idénticas."),
       P("**Caso 1: vxy no contiene la c.** Entonces vxy cae por completo en la mitad izquierda o en la derecha. Con i = 2 solo esa mitad crece (porque |vy| ≥ 1), así que las longitudes a ambos lados de la `c` difieren y uv^{2}xy^{2}z ∉ L_{2}."),
       P("**Caso 2: vxy contiene la c.** Como |vxy| ≤ p, no puede llegar a las `a` de la izquierda (tendría que cubrir las p letras `b`, la `c` y al menos una `a`, es decir p + 2 símbolos) ni a las `b` de la derecha. Por tanto vxy ⊆ b^{k}ca^{m} con k, m ≤ p."),
       P("En el subcaso 2a, la `c` está en v o en y. Con i = 0 desaparece la `c` y uxz ∉ L_{2}. En el subcaso 2b, la `c` está en x; entonces v ⊆ b* e y ⊆ a*, con |v| + |y| ≥ 1, y con i = 0 queda"),
       disp("a^{p} b^{p-|v|} c a^{p-|y|} b^{p}"),
       P("Si |y| ≥ 1, la posición p - |y| + 1 a la derecha de la `c` contiene una `b`, mientras que la misma posición a la izquierda contiene una `a` (pues p - |y| + 1 ≤ p), de modo que las dos mitades difieren. Si |y| = 0, entonces |v| ≥ 1 y las mitades miden 2p - |v| y 2p. En todos los casos uxz ∉ L_{2}."),
       P("Todos los casos llevan a contradicción, así que L_{2} no es libre de contexto. La regla «toda variable debe declararse antes de usarse» no se puede expresar en la gramática. Por eso existe la fase semántica, con una tabla de símbolos, que comprueba lo que una gramática libre de contexto no alcanza a verificar.")]

# ---------------------------------------------------------------- 6
E += H1("6. Fase 2: análisis sintáctico")
E += [H2("6.1 Árbol de derivación")]
E += [P("El analizador sintáctico es el autómata de la sección 4. Cada token se traduce a un símbolo terminal (la clase para identificadores, números, cadenas y directivas; el propio lexema para palabras reservadas, operadores y delimitadores). Cada vez que el autómata expande un no terminal A → X_{1}...X_{n}, crea n nodos hijos y los apila. Al emparejar un terminal, guarda el token en su nodo. Cuando acepta, la raíz `Programa` contiene el árbol completo."),
       P("El árbol se escribe de tres formas: `arbol.txt` con todos los nodos (incluidos los ε), `arbol.dot` en versión compacta para Graphviz y `arbol.png` compacto, siempre que no pase de 160 hojas. Si la entrada tiene errores léxicos o sintácticos no se construye el árbol y `arbol.txt` contiene un aviso.")]
E += [P("Fragmento de `arbol.txt` para `entrada.c`:")]
E += [codigo("\n".join(leer("salida/entrada/arbol.txt").splitlines()[:26]))]
E += [H2("6.2 Errores sintácticos")]
E += [P("Se produce un error cuando el autómata no tiene transición para la cima de la pila y el símbolo de entrada actual. El mensaje indica la posición, lo que se esperaba y lo que se encontró. Cuando el programador olvida un `;`, el error se informa en el token siguiente, que es donde el analizador se da cuenta.")]
E += tabla([
    ["Situación", "Mensaje"],
    ["Falta un `;` antes de otra sentencia", "se esperaba ';' (o la continuación de la expresión/instrucción) pero se encontró 'int'"],
    ["Paréntesis sin cerrar", "se esperaba ')' pero se encontró ';'"],
    ["Falta el paréntesis de apertura", "se esperaba '(' pero se encontró 'a'"],
    ["Llave de más", "se esperaba fin de archivo pero se encontró '}' (llave '}' de más o código fuera de main)"],
    ["Estructura de control sin llaves dentro de otra", "el cuerpo de un if/while/for sin llaves solo puede ser una sentencia simple; use '{ }' para anidar 'if'"],
], [0.33, 0.67])
E += [H3("Recuperación")]
E += [P("Para no detenerse en el primer error se usa recuperación en modo pánico. El autómata descarta tokens hasta uno que pueda iniciar una sentencia (o hasta un `;` o un `}`), desapila hasta el siguiente `Sentencias` pendiente y continúa. Con esto se reportan varios errores por corrida. Si el proceso se desincroniza se detiene a los 25 errores.")]

# ---------------------------------------------------------------- 7
E += H1("7. Fase 3: análisis semántico")
E += [P("El análisis semántico recorre el árbol de derivación calculando el tipo de cada expresión (un atributo sintetizado) y consultando una tabla de símbolos. La tabla es una pila de diccionarios: cada bloque, cada cuerpo de `if`, `while` o `for` y la cabecera de un `for` abren un ámbito nuevo. Una variable puede ocultar a otra de un ámbito exterior, pero no puede declararse dos veces en el mismo ámbito.")]
E += [H2("7.1 Variables")]
E += tabla([
    ["Situación", "Resultado"],
    ["Uso de una variable no declarada", "Error"],
    ["Redeclaración en el mismo ámbito", "Error (se indica la línea de la primera declaración)"],
    ["Uso de una variable que puede no estar inicializada", "Advertencia"],
    ["Variable declarada que nunca se lee", "Advertencia"],
], [0.6, 0.4])
E += [H2("7.2 Tipos en las operaciones")]
E += tabla([
    ["Operadores", "Operandos permitidos", "Tipo del resultado"],
    ["`+ - * /`", "int, char o float", "float si algún operando es float; en otro caso int"],
    ["`%`", "int o char", "int"],
    ["`< > <= >=`", "int, char o float", "bool"],
    ["`== !=`", "numéricos entre sí, o bool con bool", "bool"],
    ["`&& || !`", "cualquier tipo", "bool"],
    ["`-` unario", "int, char o float", "int o float"],
], [0.22, 0.4, 0.38], mono_cols=())
E += [P("Dividir o sacar módulo entre la constante 0 es un error. Un operando `bool` en una operación aritmética también es un error.")]
E += [H2("7.3 Asignaciones e inicializaciones")]
E += [P("La tabla indica qué ocurre al asignar un valor del tipo de la columna a una variable del tipo de la fila.")]
OK, AV, ER = '<font color="#2f855a">sí</font>', '<font color="#b7791f">aviso</font>', '<font color="#c53030">error</font>'
matriz = [["Destino \\ Origen", "int", "char", "float", "bool"],
          ["int", "sí", "sí", "error", "sí"],
          ["char", "aviso", "sí", "error", "error"],
          ["float", "sí", "sí", "sí", "sí"],
          ["bool", "aviso", "aviso", "error", "sí"]]
datos = []
for i, fila in enumerate(matriz):
    r = []
    for j, c in enumerate(fila):
        if i == 0:
            r.append(Paragraph(esc(c, "SegoeSB"), ParagraphStyle("h", parent=S["celdaH"], alignment=TA_CENTER if j else TA_LEFT)))
        elif j == 0:
            r.append(Paragraph(f'<font name="Consolas">{c}</font>', S["celda"]))
        else:
            col = {"sí": "#2f855a", "aviso": "#b7791f", "error": "#c53030"}[c]
            r.append(Paragraph(f'<font color="{col}" name="SegoeSB">{c}</font>', ParagraphStyle("m", parent=S["celda"], alignment=TA_CENTER)))
    datos.append(r)
tm = Table(datos, colWidths=[0.28 * ANCHO] + [0.18 * ANCHO] * 4, hAlign="LEFT")
tm.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), 0.4, LINEA),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ZEBRA]), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
E += [tm, Spacer(1, 6)]
E += [P("Los avisos son `char ← int` (puede truncar el valor) y `bool ← int` o `char` (conversión implícita). Las operaciones combinadas se revisan como si estuvieran escritas completas: `x += e` equivale a `x = x + e` y `x++` a `x += 1`.")]
E += [H2("7.4 Entrada y salida")]
E += tabla([
    ["Especificador", "printf acepta un argumento de tipo", "scanf lee en una variable de tipo"],
    ["`%d`, `%i`", "int, char o bool", "int"],
    ["`%u`", "int", "no se admite"],
    ["`%c`", "char o int", "char"],
    ["`%f`", "float", "float"],
    ["`%s`", "error: no existe el tipo cadena", "no se admite"],
    ["`%%`", "imprime un `%` literal", "no aplica"],
], [0.2, 0.42, 0.38])
E += [P("Además se revisa que el número de especificadores coincida con el de argumentos, que los argumentos de `scanf` tengan la forma `&variable` con la variable ya declarada, y que `return` no devuelva un `float`, porque `main` devuelve `int`. Una variable que `scanf` lee queda marcada como inicializada.")]
E += [H2("7.5 Interpretación simbólica")]
E += [P("Para cada `printf` se muestra qué escribiría, con cada especificador sustituido por la expresión y su tipo. Para cada `scanf`, qué lee y en qué variable lo guarda. Las estructuras de control se describen con su condición y se sangran según el nivel de anidamiento. Esta es la salida (`interpretacion.txt`) del programa `entrada.c`:")]
E += [codigo("\n".join(leer("salida/entrada/interpretacion.txt").splitlines()))]

# ---------------------------------------------------------------- 8
E += H1("8. Pruebas y evidencias")
E += [H2("8.1 Resumen de las corridas")]
filas = [["Archivo", "Tokens", "Léxicos", "Sintácticos", "Semánticos", "Advertencias", "Árbol"]]
for nombre, ruta in [("entrada", "entrada.c"), ("error_lexico", "ejemplos/error_lexico.c"),
                     ("error_sintactico", "ejemplos/error_sintactico.c"), ("error_semantico", "ejemplos/error_semantico.c")]:
    r = corridas[nombre]
    filas.append([f"`{ruta}`", str(r["tokens"]), str(r["lexicos"]), str(r["sintacticos"]), str(r["semanticos"]),
                  str(r["advertencias"]), "sí" if r["arbol"] else "no"])
E += tabla(filas, [0.31, 0.1, 0.1, 0.13, 0.13, 0.13, 0.1], centro=(1, 2, 3, 4, 5, 6))
E += [P("En el programa con errores semánticos sí se genera el árbol, porque desde el punto de vista de la gramática el programa es válido: los errores aparecen después, al revisar su significado.")]

E += [H2("8.2 Programa válido")]
E += [P("El programa `entrada.c` pide un número `n`, lee `n` valores reales, calcula el promedio y hace algunas operaciones adicionales con un `while`:")]
E += [codigo(leer("entrada.c"))]
E += [terminal("python main.py entrada.c", consolas["entrada"].rstrip())]

E += [H2("8.3 Errores léxicos")]
E += [codigo(leer("ejemplos/error_lexico.c"))]
E += [terminal("python main.py ejemplos/error_lexico.c", consolas["error_lexico"].rstrip())]
E += [H2("8.4 Errores sintácticos")]
E += [codigo(leer("ejemplos/error_sintactico.c"))]
E += [terminal("python main.py ejemplos/error_sintactico.c", consolas["error_sintactico"].rstrip())]
E += [H2("8.5 Errores semánticos")]
E += [codigo(leer("ejemplos/error_semantico.c"))]
E += [terminal("python main.py ejemplos/error_semantico.c", consolas["error_semantico"].rstrip())]

E += [H2("8.6 Pruebas automáticas")]
E += [P(f"El archivo `test_compilador.py` tiene {total_pruebas} pruebas, de las cuales {ok_pruebas} pasan. Se agrupan así:")]
desc = {"Gramatica": "La tabla LL(1) no tiene conflictos.",
        "Lexico": "Clasificación de tokens, operadores de dos caracteres, posiciones, comentarios y los siete tipos de error léxico.",
        "Sintactico": "Programa válido, rechazo de entradas incorrectas, llaves desbalanceadas, precedencia de operadores, else sin ambigüedad, `else if`, `else` huérfano, forma del autómata (Z_{0}, estados q[a], aceptación en q_{f}) y recuperación con varios errores.",
        "Semantico": "Declaración previa, ámbitos, tipos en operaciones y asignaciones, división entre cero, `printf`, `scanf` y advertencias.",
        "Integracion": "Genera todos los archivos de salida con los cuatro programas de ejemplo."}
filas = [["Grupo", "Qué verifica", "Pruebas"]]
for g in ["Gramatica", "Lexico", "Sintactico", "Semantico", "Integracion"]:
    filas.append([g, desc.get(g, ""), str(len(por_clase.get(g, [])))])
E += tabla(filas, [0.16, 0.7, 0.14], centro=(2,))
resumen = [l for l in salida_pruebas.strip().splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]
E += [terminal("python -m unittest -v test_compilador", "\n".join(resumen))]

# ---------------------------------------------------------------- 9
E += H1("9. Conclusiones y limitaciones")
E += [P("El proyecto cubre las tres fases del análisis y las justifica con los modelos de la teoría: expresiones regulares para los tokens, una gramática libre de contexto no ambigua y LL(1) con su autómata de pila determinista para la estructura, y una tabla de símbolos para el significado. El lema del bombeo aparece como argumento en dos puntos concretos: por qué la estructura anidada exige una pila y por qué «declarar antes de usar» queda fuera de la gramática."),
       P("Algunas decisiones merecen mencionarse porque afectan lo que el analizador acepta:")]
E += tabla([
    ["Decisión", "Efecto"],
    ["El cuerpo de un `if`, `while` o `for` sin llaves debe ser una sentencia simple", "Elimina el else colgante a cambio de exigir llaves al anidar estructuras de control."],
    ["Con errores léxicos no se analiza la sintaxis", "Evita errores sintácticos falsos, pero obliga a corregir primero los léxicos."],
    ["El árbol solo se construye si no hay errores léxicos ni sintácticos", "Con un programa incorrecto `arbol.txt` solo contiene un aviso."],
    ["Se reportan como máximo 25 errores sintácticos", "Evita cascadas de mensajes cuando la recuperación se desincroniza."],
    ["`arbol.png` solo hasta 160 hojas", "Los árboles grandes se consultan en `arbol.txt` o en `arbol.dot`."],
], [0.46, 0.54])
E += [P("Como mejoras posibles quedan las funciones definidas por el usuario, los arreglos, el tipo cadena, un seguimiento más fino de la inicialización de variables (hoy es un recorrido lineal sin considerar ramas) y la generación de código o una ejecución real del programa en lugar de la interpretación simbólica.")]

# ---------------------------------------------------------------- anexo
E += H1("Anexo A. Lista numerada de producciones")
E += [P(f"Las {len(PRODUCCIONES)} producciones de G, en el mismo orden que usa la tabla LL(1). El número de la producción es el que aparece en `gramatica.py`.")]
cols = 2
items = [f"({i}) {a} → {' '.join(r) if r else EPS}" for i, (a, r) in enumerate(PRODUCCIONES)]
mitad = (len(items) + 1) // 2
filas = []
for i in range(mitad):
    filas.append([items[i], items[i + mitad] if i + mitad < len(items) else ""])
E += tabla(filas, [0.5, 0.5], mono_cols=(0, 1), encabezado=False)

# ================================================================= construir
doc = Doc("Documentacion_Analizador_C.pdf", pagesize=letter, leftMargin=MARGEN, rightMargin=MARGEN,
          topMargin=0.95 * inch, bottomMargin=0.85 * inch,
          title="Analizador léxico, sintáctico y semántico de un subconjunto de C", author=INTEGRANTES or "Equipo",
          subject=MATERIA)
doc.nsec = 0
marco = Frame(MARGEN, 0.85 * inch, ANCHO, PAGE_H - 0.95 * inch - 0.85 * inch, id="f", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates([PageTemplate("portada", [Frame(0, 0, 1, 1, id="x")], onPage=dibujar_portada),
                      PageTemplate("normal", [marco], onPage=dibujar_pagina)])
doc.multiBuild(E)
print("PDF generado")

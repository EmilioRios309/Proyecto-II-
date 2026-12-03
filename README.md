# Proyecto II: Analizador de un subconjunto de C

Analizador léxico, sintáctico y semántico para un subconjunto del lenguaje C, escrito en Python. El análisis sintáctico usa un autómata de pila (APD) determinista sobre una gramática LL(1).

## Qué hace

Dado un archivo `.c`, genera en `salida/<nombre>/`:

- `tokens.txt`: tabla de tokens.
- `arbol.txt`, `arbol.dot`, `arbol.png`: árbol de derivación.
- `traza_apd.txt`: traza del autómata de pila.
- `errores.txt`: errores léxicos, sintácticos y semánticos.
- `interpretacion.txt`: resultado de la interpretación del programa.

## Estructura

| Archivo | Contenido |
|---|---|
| `main.py` | Punto de entrada |
| `lexer.py` | Analizador léxico |
| `gramatica.py` | Gramática, FIRST/FOLLOW y tabla LL(1) |
| `parser_apd.py` | Autómata de pila y árbol de derivación |
| `semantico.py` | Análisis semántico |
| `documentacion.py` | Generación del PDF de documentación |
| `test_compilador.py` | Pruebas |
| `animacion_lexico.py` | Genera `animacion_lexico.html` a partir de `plantilla_lexico.html` |
| `animacion.py` | Genera `animacion_apd.html` a partir de `plantilla_animacion.html` |
| `ejemplos/` | Programas con errores léxicos, sintácticos y semánticos |
| `documentos/` | Diagramas |
| `salida/` | Resultados de ejemplo |

## Requisitos

Python 3 y las dependencias de `requirements.txt` (matplotlib, reportlab).

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Uso

```bash
python main.py entrada.c
python main.py ejemplos/error_lexico.c -o mi_salida
```

## Animación del autómata de pila

Abre `animacion_apd.html` en el navegador para ver, paso a paso, cómo cambian el autómata (estados y transiciones), la pila y la entrada; se avanza con el botón **Siguiente** (incluye el ejemplo de 41 movimientos del documento). Para regenerarla o añadir programas propios:

```bash
python animacion.py
python animacion.py mi_programa.c
```

## Animación del analizador léxico

`animacion_lexico.html` muestra cómo el escáner lee el código carácter por carácter, cómo se llena la tabla de tokens y, para cada token, los movimientos que hace el autómata de pila al recibirlo (estados, transiciones y pila). Se regenera con `python animacion_lexico.py`.

## Pruebas

```bash
python -m unittest test_compilador.py
```

Documentación completa: `Documentacion_Analizador_C.pdf`.

## Uso de inteligencia artificial

En el desarrollo de este proyecto se usaron herramientas de inteligencia artificial como apoyo. En particular, el asistente Kiro se usó para crear las animaciones (`animacion.py`, `animacion_lexico.py` y sus plantillas HTML), redactar este README y explicar el funcionamiento del código.

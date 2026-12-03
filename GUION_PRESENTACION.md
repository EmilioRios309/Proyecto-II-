# Guion de presentación: Analizador léxico, sintáctico y semántico de un subconjunto de C

**Duración estimada:** 24 minutos más preguntas.
**Orden:** Leo → Parada → Yalim → Leo → Rico → Cesar → Leo.

- **Teoría:** Parada explica la gramática y Yalim el autómata de pila.
- **Código:** Leo, Cesar y Rico lo reparten de menor a mayor dificultad: Leo hace `main.py` y `lexer.py`, Cesar `semantico.py`, y Rico `gramatica.py` y `parser_apd.py`.

| Bloque | Quién | Tema | Tiempo | Apoyo en pantalla |
|---|---|---|---|---|
| 1 | Leo | Qué hace el proyecto y cómo se usa | 2 min | PDF secciones 1.1 a 1.3, terminal |
| 2 | Parada | Teoría: gramática libre de contexto | 4 min | PDF sección 3, Figura 2 |
| 3 | Yalim | Teoría: autómata de pila determinista y lema del bombeo | 6 min | PDF secciones 4 y 5, `animacion_apd.html` |
| 4 | Leo | Código: `main.py` y `lexer.py` | 3.5 min | Editor, `animacion_lexico.html` |
| 5 | Rico | Código: `gramatica.py` y `parser_apd.py` | 5 min | Editor, terminal |
| 6 | Cesar | Código: `semantico.py` | 3 min | Editor, terminal |
| 7 | Leo | Pruebas y conclusiones | 1 min | Terminal, PDF Tabla 22 |

Antes de empezar, dejen abiertos:

- el PDF;
- una terminal en `C:\LenguajeAutomatas`;
- el editor con los cinco archivos `.py`;
- `animacion_apd.html`;
- `animacion_lexico.html`.

Los números de línea de este guion corresponden a la versión actual del repositorio. Si alguien cambia el código, revísenlos.

---

## Bloque 1 · Leo · Introducción (2 min)

**En pantalla:** portada del PDF y luego la Figura 1.

> "Buenas tardes. Nuestro proyecto es un analizador para un subconjunto del lenguaje C. Recibe un archivo `.c` y lo revisa en tres etapas, como lo hace la primera parte de un compilador.
>
> Primero, el **análisis léxico** separa el texto en piezas llamadas tokens.
> Segundo, el **análisis sintáctico** comprueba que esos tokens estén en un orden válido y construye el árbol de derivación.
> Tercero, el **análisis semántico** revisa que el programa tenga sentido: que las variables estén declaradas y que los tipos sean compatibles."

**En pantalla:** Tabla 1 (subconjunto de C).

> "Aceptamos `int main()`, los tipos `int`, `float`, `char` y `bool`, `if`, `while`, `for`, `printf` y `scanf`. No hay funciones propias, arreglos ni punteros.
>
> Primero, Parada y Yalim van a explicar la teoría: la gramática y el autómata de pila. Después, Rico, Cesar y yo vamos a mostrar cómo está programado. Lo hicimos en **Python**, sin Flex ni Bison."

**En la terminal:**
```
python main.py entrada.c
```
> "Con este comando se ejecutan las tres fases. En `salida/entrada` quedan los tokens, el árbol, la traza del autómata, los errores y la interpretación. Parada, adelante."

---

## Bloque 2 · Parada · La gramática (4 min)

**En pantalla:** PDF Tabla 5 y Tabla 6.

> "La estructura del programa la define una gramática libre de contexto, **G = (V, Σ, P, S)**. Tiene 38 no terminales, 49 terminales y 90 producciones. El símbolo inicial es `Programa`.
>
> Los **terminales** son los tokens que entrega el léxico: `int`, `while`, `;`, y las clases `ID`, `ENTERO` o `CADENA`. Los **no terminales** son las categorías, como `Bloque`, `Sentencia` o `Expr`.
>
> La primera regla dice que un programa son directivas, luego `int main ( )` y un bloque:
> `Programa → Directivas int main ( ) Bloque`."

**Listas recursivas:**
> "Las listas se escriben con recursión que termina en vacío. `Sentencias → Sentencia Sentencias | ε` significa 'una sentencia seguida de más sentencias, o nada'. Así se aceptan programas de cualquier tamaño."

**En pantalla:** Tabla 7 (jerarquía) y Figura 2 (árbol de `3 + 4 * 2`).

> "La **precedencia de operadores** está en la propia gramática. Cada nivel de prioridad es un no terminal: `Expr` para `||`, `Conj` para `&&`, `Igual`, `Rel`, `Suma`, `Prod` para `*` y `/`, y `Unario`.
>
> Un nivel solo puede contener expresiones del nivel siguiente. Por eso en `3 + 4 * 2` la multiplicación queda **más abajo** en el árbol y se agrupa primero: `3 + (4 * 2)`."

**Eliminación de ambigüedad (PDF 3.4):**
> "Hicimos tres ajustes para que la gramática sea **LL(1)**, es decir, que se pueda elegir la regla mirando un solo token:
>
> 1. **Recursión por la izquierda.** Con `Suma → Suma + Prod`, un analizador descendente se llamaría a sí mismo sin fin. La reescribimos como `Suma → Prod SumaR` y `SumaR → + Prod SumaR | ε`. Genera el mismo lenguaje.
> 2. **Factorización.** Si dos reglas empiezan igual, separamos lo común. `SentId` decide, después del identificador, si viene una asignación o un `++`.
> 3. **El else colgante.** En `if (a) if (b) x; else y;` no se sabe de qué `if` es el `else`. Lo resolvimos exigiendo llaves cuando se anida un `if` sin llaves (`Cuerpo → Bloque | SentSimple`). El `else` siempre es del `if` más cercano y la tabla queda con **cero conflictos**.
>
> Esta gramática dice *qué* programas son válidos. Yalim les va a mostrar la máquina que lo comprueba."

---

## Bloque 3 · Yalim · El autómata de pila (6 min)

**En pantalla:** PDF Figura 3 y Tabla 9.

> "Como la gramática es LL(1), existe un **autómata de pila determinista** que reconoce exactamente su lenguaje:
> **M = (Q, Σ', Γ, δ, q_ini, Z0, F)**.
> - **Σ'** son los 49 terminales más `$`, que marca el fin de la entrada: 50 símbolos.
> - **Γ**, lo que puede estar en la pila, son los no terminales, los terminales y Z0: 88 símbolos.
> - **Q** son 52 estados: `q_ini`, `q_f` y un `q[a]` por cada símbolo.
>
> ¿Por qué un estado por símbolo? En un autómata de pila estándar cada movimiento lee un símbolo o ε. Para expandir hay que *mirar* el siguiente token sin consumirlo, así que lo guardamos en el estado: `q[a]` significa 'el siguiente símbolo es a'."

**En pantalla:** Tabla 10.

> "Hay cuatro reglas:
> 1. **Arrancar:** se lee el primer token y se apila `Programa` sobre Z0.
> 2. **Expandir:** `δ(q[a], ε, A) = (q[a], α)`. Un no terminal en la cima se reemplaza por el lado derecho de la regla que indique la tabla. No consume entrada.
> 3. **Emparejar:** `δ(q[a], b, a) = (q[b], ε)`. Si la cima es el mismo terminal del estado, se desapila y se lee el siguiente. Es la única regla que avanza.
> 4. **Aceptar:** con `$` leído y solo Z0 en la pila, se pasa a `q_f`.
>
> En total son 2743 transiciones: 50 + 242 + 49 × 50 + 1."

**FIRST, FOLLOW y PREDICT (PDF 4.2):**
> "La tabla se arma con tres conjuntos:
> - **FIRST** es el conjunto de terminales con los que puede empezar algo.
> - **FOLLOW** es lo que puede venir justo después de un no terminal. Se usa cuando el no terminal puede desaparecer.
> - **PREDICT** de una regla es su FIRST, más el FOLLOW si puede ser vacía.
>
> Por ejemplo, en `Directivas`, con `PREP` se usa `PREP Directivas` y con `int` se usa ε."

**En pantalla:** `animacion_apd.html`, ejemplo `while (a) { ; }`. Pulsen **Siguiente** y comenten:

- **Paso 0:** "Arrancamos: `Programa` entra a la pila."
- **Pasos 1 y 2:** "Expandimos. `Directivas` desaparece con ε porque el siguiente token es `int`, que está en FOLLOW(Directivas). El **lazo morado** indica que el estado no cambia."
- **Pasos 3 a 6:** "Emparejamos `int main ( )`. Con la **flecha verde** avanzamos de estado y se tacha el token."
- **Pasos 7 y 8:** "`Bloque → { Sentencias }`. La `}` queda abajo en la pila esperando. Así se controlan las llaves anidadas."
- **Pasos 13 a 20:** "La expresión `a` baja por todos los niveles de precedencia hasta llegar a `ID`."
- **Pasos 22 a 27:** "Todos los `R` desaparecen con ε porque el siguiente símbolo es `)`."
- **Pulsen Ir al final:** "Paso 40: `$` leído y solo Z0. Se **acepta**."

**Determinismo (PDF 4.7):**
> "Es determinista porque en cada configuración hay **a lo sumo un movimiento**. Con un no terminal en la cima solo aplica expandir, y los PREDICT de sus reglas no se cruzan. Con un terminal solo aplica emparejar. Z0 solo lo usa aceptar."

**Lema del bombeo (PDF sección 5):**
> "El lema del bombeo justifica por qué hay tres fases.
> - Las llaves anidadas `{ⁿ }ⁿ` **no son regulares**. Al bombear llaves de apertura quedarían más `{` que `}`. Un autómata finito no puede contar, por eso hace falta la **pila**.
> - 'Declarar antes de usar' se modela como `{ w c w }`, el mismo nombre dos veces. Ese lenguaje **no es libre de contexto**, así que ni la gramática ni el autómata pueden revisarlo. Se hace en la fase semántica.
>
> Hasta aquí la teoría. Leo les va a mostrar cómo está programado."

---

## Bloque 4 · Leo · Código: `main.py` y `lexer.py` (3.5 min)

**En el editor:** `main.py`, función `ejecutar` (línea 16).

> "`main.py` es el director. No analiza nada por sí mismo: llama a cada fase en orden y escribe los archivos.
> 1. Llama a `lexer.analizar()` y escribe `tokens.txt`.
> 2. En la línea 30, **si hay errores léxicos se detiene**, porque los tokens descartados generarían errores sintácticos falsos.
> 3. Si no hay errores, llama a `parser_apd.analizar()`, el autómata de Yalim.
> 4. Solo si hay árbol ejecuta el semántico, en la línea 42.
> 5. Al final junta los errores de las tres fases en `errores.txt`."

**En el editor:** `lexer.py`, función `analizar` (línea 36).

> "El léxico es un ciclo `while` que avanza con un índice `i` por el texto y lleva la cuenta de la línea y la columna. Según el carácter actual decide qué viene:
> - si es letra (línea 72), lee mientras haya letras o dígitos. En la línea 77 lo busca en `RESERVADAS`: si está, es PALABRA_RESERVADA y si no, IDENTIFICADOR;
> - si es dígito (línea 79), lee un ENTERO, o un REAL si hay punto y más dígitos;
> - para los operadores (línea 119) recorre la lista `OPS`, que tiene primero los de dos caracteres. Así se cumple la regla del **lexema más largo**: `<=` gana a `<`.
>
> Cada token es un `Token(tipo, lexema, linea, col)`. Si algo está mal escrito, guarda un error y **sigue**. Al final, en la línea 131, agrega `EOF`, que el autómata ve como `$`."

**En pantalla:** `animacion_lexico.html`, "Ejemplo corto". Pulsen **Siguiente** hasta `int total`:

> "Aquí se ve funcionando. El código se lee carácter por carácter, el token entra a la tabla y, a la derecha, el **autómata de pila** que explicó Yalim lo recibe. Con la flecha verde lo lee y con el lazo morado expande la pila. Es decir, el léxico produce los tokens uno por uno y el autómata los va consumiendo."

Cambien a **"error_lexico.c"** y pulsen **Ir al final**:

> "Con errores como `12ab`, `@` o una cadena sin cerrar, el léxico reporta los cinco en una pasada. El panel del autómata indica que no se ejecuta, por la regla de `main.py` que vimos. Rico, te toca la parte del autómata en código."

---

## Bloque 5 · Rico · Código: `gramatica.py` y `parser_apd.py` (5 min)

**En el editor:** `gramatica.py`.

> "La gramática que explicó Parada está escrita como texto en `GRAMATICA_TXT`, igual que en el documento.
> - `_cargar()` (línea 71) la convierte en una lista de producciones `(A, lado derecho)`. Lo que está a la izquierda de `->` es no terminal y todo lo demás es terminal.
> - `_calcular()` (línea 118) calcula FIRST y FOLLOW con un **punto fijo**: un `while cambio` (líneas 121 y 133) recorre todas las producciones y agrega símbolos a los conjuntos hasta que en una vuelta completa ya no cambia nada.
> - FOLLOW empieza con `$` en el símbolo inicial (línea 131).
> - En la línea 149, PREDICT de cada regla es su FIRST, más el FOLLOW si la regla puede ser vacía. Con eso se llena `TABLA[(no terminal, token)] = producción`.
> - Si dos reglas caen en la misma celda, se guarda un conflicto (línea 153). La prueba `test_ll1_sin_conflictos` comprueba que la lista quede vacía, y así sabemos que la gramática es LL(1).
>
> Como la tabla se calcula de la gramática, si cambiamos una regla la tabla se actualiza sola. El código y el documento no pueden diferir."

**En el editor:** `parser_apd.py`, función `analizar` (línea 55).

> "Este es el autómata de pila de Yalim, en código.
> - **La pila** se crea en la línea 59 con `[Nodo(Z0), raiz]`. Es una lista de Python con la cima al final. No guarda textos, guarda **nodos del árbol**.
> - **`pos`** es el índice del token actual, o sea, el `a` del estado `q[a]`.
> - El ciclo principal (línea 78) aplica las reglas:
>   - **Emparejar** (línea 92): si la cima es un terminal igual al token, guarda el token en el nodo, desapila y hace `pos += 1`.
>   - **Expandir** (línea 99): si es no terminal, busca en `TABLA`. En la línea 124 crea los hijos del nodo con el lado derecho y los apila **al revés**, para que el primer símbolo quede en la cima.
>   - **Aceptar:** si la cima es Z0 y el token es `$`, termina.
>
> El **árbol se construye solo**. Cada expansión le pone hijos a un nodo, y cuando el autómata acepta, la raíz `Programa` ya contiene el árbol completo."

**Recuperación de errores (línea 130):**
> "Si no hay transición, escribimos qué se esperaba y qué llegó. Luego aplicamos **modo pánico**:
> 1. Se descartan tokens hasta uno de sincronización, que son el inicio de una sentencia, `;`, `}` o `$` (los define `SINCRO` en la línea 77).
> 2. Se desapila hasta el siguiente `Sentencias` pendiente (línea 142).
> 3. Se sigue analizando.
>
> Hay un tope de 25 errores. Además, si el autómata vuelve a fallar en el mismo token, se adelanta uno a la fuerza, para no quedar en un ciclo infinito."

**En la terminal:**
```
python main.py ejemplos/error_sintactico.c
```
> "Por eso salen 6 errores en una sola corrida. Cuando hay errores, la función devuelve `None` en lugar del árbol (línea 147), y así `main.py` sabe que no debe ejecutar el semántico. Si hay árbol, se lo pasamos a Cesar."

---

## Bloque 6 · Cesar · Código: `semantico.py` (3 min)

**En el editor:** `semantico.py`, clase `Semantico`.

> "El semántico recibe el árbol de Rico y lo recorre con **un método por tipo de nodo**: `bloque`, `sentencia`, `declaracion`, `asignacion`, `expr`, `printf` y `scanf`.
>
> **Tabla de símbolos.** `self.ambitos` es una **pila de diccionarios**, uno por ámbito:
> - `abrir()` y `cerrar()` (líneas 33 y 36) se llaman al entrar y salir de cada `{ }` y de cada cuerpo de `if`, `while` o `for`. Al cerrar, avisa de las variables que nunca se leyeron.
> - `declarar()` (línea 47) marca **redeclaración** si el nombre ya está en el ámbito actual.
> - `buscar()` (línea 41) busca del ámbito más interno hacia afuera. Si no lo encuentra, es 'variable usada sin declarar'.
>
> Por eso este requisito, que el lema del bombeo dejó fuera de la gramática, se resuelve con un diccionario."

**Tipos:**
> "`expr()` (línea 114) devuelve el **tipo** de cada expresión.
> - En la línea 119 recorre la cadena `SumaR`, `ProdR` y las demás **de izquierda a derecha** y acumula el resultado. Así se recupera la asociatividad izquierda que la gramática perdió al quitar la recursión izquierda.
> - `binop()` (línea 72) revisa cada operador. Por ejemplo, `%` solo acepta enteros, `int + float` da `float`, y dividir entre la constante 0 es error.
> - `compatible()` (línea 58) revisa las asignaciones con la Tabla 18 del documento. No se puede asignar un `float` a un `int`, y asignar un `int` a un `char` da un aviso.
> - `printf()` y `scanf()` (líneas 282 y 317) cuentan los `%d`, `%f`… del formato, los comparan con los argumentos y revisan sus tipos. También generan la interpretación."

**En la terminal:**
```
python main.py ejemplos/error_semantico.c
```
> "Este archivo es correcto para la gramática, por eso sí hay árbol. Aun así salen 14 errores semánticos y 1 advertencia, cada uno con su línea y columna. Leo, cierras tú."

---

## Bloque 7 · Leo · Pruebas y conclusiones (1 min)

**En la terminal:**
```
python -m unittest -v test_compilador
```

> "Tenemos 23 pruebas automáticas. Revisan que la tabla LL(1) no tenga conflictos, los errores léxicos, la precedencia, el else, el autómata y la semántica. Pasan todas.
>
> En resumen, cada nivel del lenguaje usa el modelo que le corresponde: expresiones regulares para los tokens, gramática libre de contexto y autómata de pila para la estructura, y tabla de símbolos para el significado. Las limitaciones están en la Tabla 22, por ejemplo que no hay funciones ni arreglos. Gracias, ¿tienen preguntas?"

---

## Preguntas probables y quién responde

| Pregunta | Responde | Respuesta corta |
|---|---|---|
| ¿Qué es una gramática ambigua? | Parada | Una en la que una cadena tiene dos árboles de derivación, como en el else colgante. |
| ¿Por qué quitaron la recursión por la izquierda? | Parada | Un analizador descendente expandiría `Suma → Suma + Prod` sin consumir nada, en un ciclo infinito. |
| ¿Qué significa LL(1)? | Yalim | Lectura de izquierda a derecha (L), derivación por la izquierda (L), 1 token de anticipación. |
| ¿Por qué un autómata de pila y no uno finito? | Yalim | Por el anidamiento. El lema del bombeo prueba que `{ⁿ }ⁿ` no es regular. |
| ¿De dónde salen las 242 expansiones? | Yalim | Es la suma de los tamaños de PREDICT de las 90 producciones, una por celda llena de la tabla. |
| ¿Acepta por pila vacía o por estado final? | Yalim | Por estado final, `q_f`. Z0 se queda en la pila. |
| ¿Por qué el lexema más largo? | Leo | Para que `<=` sea un operador y no `<` seguido de `=`, y `while1` sea un identificador y no `while` seguido de `1`. |
| ¿Por qué no analizan la sintaxis si hay errores léxicos? | Leo | Los tokens descartados provocarían errores sintácticos falsos. |
| ¿Cómo saben que la gramática es LL(1)? | Rico | `_calcular()` registra cualquier celda de la tabla con dos producciones, y la prueba `test_ll1_sin_conflictos` exige que no haya ninguna. |
| ¿Cómo se construye el árbol? | Rico | La pila guarda nodos. Cada expansión le agrega hijos al nodo de la cima y cada emparejamiento guarda el token en su nodo. |
| ¿Por qué se apila al revés? | Rico | La cima es el final de la lista. Al apilar al revés, el primer símbolo del lado derecho queda arriba y se procesa primero. |
| ¿Cómo evitan un ciclo infinito al recuperarse de un error? | Rico | Si vuelve a fallar en el mismo token, se adelanta un token a la fuerza. Además hay un tope de 25 errores. |
| ¿Qué es la tabla de símbolos? | Cesar | Una pila de diccionarios nombre → (tipo, inicializada, usada), uno por ámbito. |
| ¿Cómo respetan la asociatividad izquierda sin recursión izquierda? | Cesar | `expr()` recorre la cadena `SumaR` de izquierda a derecha y aplica cada operador al resultado acumulado. |

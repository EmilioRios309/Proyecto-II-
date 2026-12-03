# Guion de presentación: Analizador léxico, sintáctico y semántico de un subconjunto de C

**Duración estimada:** 18 minutos más preguntas.
**Orden:** Leo → Cesar → Rico → Cesar → Leo.

| Bloque | Quién | Tema | Tiempo | Apoyo en pantalla |
|---|---|---|---|---|
| 1 | Leo | Qué hace el proyecto, subconjunto de C, cómo se usa | 2 min | PDF secciones 1.1 a 1.3 |
| 2 | Leo | Fase 1: análisis léxico | 3 min | `animacion_lexico.html` |
| 3 | Cesar | Gramática libre de contexto | 4 min | PDF sección 3, Figura 2 |
| 4 | Rico | Autómata de pila, LL(1), determinismo, errores | 5 min | `animacion_apd.html` |
| 5 | Rico | Lema del bombeo | 1.5 min | PDF sección 5 |
| 6 | Cesar | Fase 3: análisis semántico | 1.5 min | Terminal: `error_semantico.c` |
| 7 | Leo | Pruebas y conclusiones | 1 min | Terminal: pruebas, PDF Tabla 22 |

Antes de empezar, dejen abiertos:

- el PDF;
- una terminal en `C:\LenguajeAutomatas`;
- `animacion_lexico.html`;
- `animacion_apd.html`.

---

## Bloque 1 · Leo · Introducción (2 min)

**En pantalla:** portada del PDF y luego la Figura 1.

> "Buenas tardes. Nuestro proyecto es un analizador para un subconjunto del lenguaje C. Recibe un archivo `.c` y lo revisa en tres etapas, como lo hace la primera parte de un compilador.
>
> Primero, el **análisis léxico** separa el texto en piezas llamadas tokens: palabras reservadas, números, operadores…
> Segundo, el **análisis sintáctico** comprueba que esos tokens estén en un orden válido y construye el árbol de derivación.
> Tercero, el **análisis semántico** revisa que el programa tenga sentido: que las variables estén declaradas y que los tipos sean compatibles.
>
> Cada etapa usa un modelo distinto de la materia: expresiones regulares, una gramática libre de contexto con su autómata de pila, y una tabla de símbolos."

**En pantalla:** Tabla 1 (subconjunto de C).

> "El lenguaje que aceptamos tiene `int main()`, los tipos `int`, `float`, `char` y `bool`, `if`, `while`, `for`, `printf` y `scanf`. Dejamos fuera funciones propias, arreglos y punteros.
>
> Lo programamos en **Python**, sin Flex ni Bison. El escáner está hecho a mano y el analizador sintáctico es la implementación directa del autómata de pila que va a explicar Rico."

**En la terminal:**
```
python main.py entrada.c
```
> "Con este comando se ejecutan las tres fases. En la carpeta `salida/entrada` quedan los tokens, el árbol, la traza del autómata, los errores y la interpretación."

---

## Bloque 2 · Leo · Análisis léxico (3 min)

**En pantalla:** `animacion_lexico.html`, programa "Ejemplo corto".

> "El analizador léxico lee el archivo **carácter por carácter** y siempre toma el **lexema más largo posible**. Vamos a verlo."

Pulsen **Siguiente** despacio: primero se ilumina el lexema carácter por carácter y después el panel del autómata de pila muestra sus movimientos uno por uno. Comenten estos pasos:

1. **`#include <stdio.h>`**
   > "La directiva se reconoce como un solo token de tipo PREPROCESADOR."
2. **`int`**
   > "El patrón de los identificadores es una letra seguida de letras o dígitos. Al terminar se busca el lexema en la lista de palabras reservadas. `int` sí está, así que es PALABRA_RESERVADA. `total` no está, así que es IDENTIFICADOR."
3. **`// contador`**
   > "Los comentarios y los espacios se descartan. No generan tokens, pero se cuentan los saltos de línea para que las posiciones salgan correctas."
4. **`3.14`**
   > "Si solo hay dígitos, el token es ENTERO. Si hay un punto y más dígitos, es REAL."
5. **`<=`**
   > "Esta es la regla del lexema más largo. Se prueba primero el operador de dos caracteres. Si leyéramos `<` y luego `=`, el significado cambiaría."

**Panel "Autómata de pila: qué hace con este token"** (señálenlo en cualquiera de los pasos anteriores, por ejemplo en `int total`):
> "Abajo a la derecha ven qué pasa con cada token cuando sale del léxico. El token llega al **autómata de pila** que explicará Rico. Con la flecha verde el autómata lo lee y pasa al estado `q[int]`. Luego, con el lazo morado, expande no terminales en la pila sin consumir nada, hasta que la cima coincide con el token. Es decir, el léxico produce los tokens uno por uno y el autómata de pila los va consumiendo."

Cambien al programa **"error_lexico.c"** y pulsen **Ir al final**.

> "Cuando algo no encaja con ningún patrón, como `12ab`, `@`, `'xy'` o una cadena sin cerrar, se reporta el error con su línea y columna, se descarta ese texto y **el escáner sigue**. Por eso detectamos los cinco errores en una sola pasada.
>
> Si hay errores léxicos, no se ejecuta el análisis sintáctico, para no generar errores falsos.
>
> Una pregunta natural es por qué no hacemos todo con expresiones regulares. Cesar y Rico lo explican ahora. Cesar, adelante."

---

## Bloque 3 · Cesar · Gramática libre de contexto (4 min)

**En pantalla:** PDF Tabla 5 y Tabla 6.

> "La estructura del programa la define una gramática libre de contexto, **G = (V, Σ, P, S)**. Tiene 38 no terminales, 49 terminales y 90 producciones. El símbolo inicial es `Programa`.
>
> La primera regla dice que un programa son directivas, luego `int main ( )` y un bloque:
> `Programa → Directivas int main ( ) Bloque`."

**Listas recursivas:**
> "Las listas se escriben con recursión que termina en vacío. Por ejemplo, `Sentencias → Sentencia Sentencias | ε` significa 'una sentencia seguida de más sentencias, o nada'. Así se aceptan programas de cualquier tamaño."

**En pantalla:** Tabla 7 (jerarquía) y Figura 2 (árbol de `3 + 4 * 2`).

> "La **precedencia de operadores** está en la propia gramática. Cada nivel de prioridad es un no terminal: `Expr` para `||`, luego `Conj` para `&&`, y así hasta `Prod` para `*` y `/`, y `Unario`.
>
> Un nivel solo puede contener expresiones del nivel siguiente. Por eso en `3 + 4 * 2` la multiplicación queda **más abajo** en el árbol y se agrupa primero: `3 + (4 * 2)`. Lo ven en la Figura 2."

**Eliminación de ambigüedad (PDF 3.4):**
> "Hicimos tres ajustes para que la gramática sea **LL(1)**, es decir, que se pueda decidir qué regla usar mirando un solo token:
>
> 1. **Recursión por la izquierda.** `Suma → Suma + Prod` haría que el analizador se llamara a sí mismo sin fin. La reescribimos como `Suma → Prod SumaR` y `SumaR → + Prod SumaR | ε`. Genera el mismo lenguaje.
> 2. **Factorización.** Si dos reglas empiezan igual, separamos lo común. Por ejemplo, `SentId` decide después del identificador si es una asignación o un `++`.
> 3. **El else colgante.** En `if (a) if (b) x; else y;` no se sabe a qué `if` pertenece el `else`. Lo resolvimos exigiendo llaves cuando se anida un `if` dentro de otro sin llaves (`Cuerpo → Bloque | SentSimple`). Así el `else` siempre es del `if` más cercano y la tabla queda con **cero conflictos**.
>
> Con esta gramática, Rico les va a mostrar la máquina que la reconoce."

---

## Bloque 4 · Rico · Autómata de pila determinista (5 min)

**En pantalla:** PDF Figura 3 y Tabla 9.

> "Como la gramática es LL(1), existe un **autómata de pila determinista** que reconoce exactamente su lenguaje. Formalmente es
> **M = (Q, Σ', Γ, δ, q_ini, Z0, F)**:
> - **Σ'** son los 49 terminales más `$`, que marca el fin de la entrada: 50 símbolos.
> - **Γ**, el alfabeto de la pila, son los no terminales, los terminales y Z0: 88 símbolos.
> - **Q** son 52 estados: `q_ini`, `q_f` y un estado `q[a]` por cada símbolo.
>
> ¿Por qué un estado por símbolo? En un autómata de pila estándar cada movimiento lee un símbolo o ε. Para expandir un no terminal necesitamos *mirar* el siguiente token sin consumirlo. La solución es guardarlo en el estado: `q[a]` significa 'el siguiente símbolo es a'. Así δ cumple la definición formal sin un lookahead aparte."

**En pantalla:** Tabla 10.

> "Hay cuatro reglas de transición:
> 1. **Arrancar:** se lee el primer token y se apila `Programa` sobre Z0.
> 2. **Expandir:** `δ(q[a], ε, A) = (q[a], α)`. Si en la cima hay un no terminal, se reemplaza por el lado derecho de la regla que indique la tabla. No consume entrada.
> 3. **Emparejar:** `δ(q[a], b, a) = (q[b], ε)`. Si en la cima hay el mismo terminal que el del estado, se desapila y se lee el siguiente. Es la única regla que avanza en la entrada.
> 4. **Aceptar:** con `$` leído y solo Z0 en la pila, se pasa a `q_f`.
>
> En total son 2743 transiciones: 50 de arranque, 242 de expansión, 49 × 50 = 2450 de emparejamiento y 1 de aceptación."

**En pantalla:** `animacion_apd.html`, ejemplo `while (a) { ; }`. Pulsen **Siguiente** y comenten:

- **Paso 0:** "Arrancamos: `Programa` entra a la pila."
- **Pasos 1 y 2:** "Expandimos `Programa`. `Directivas` desaparece con ε porque el siguiente token es `int`, y `int` está en FOLLOW(Directivas). Vean el **lazo morado**: el estado no cambia."
- **Pasos 3 a 6:** "Emparejamos `int main ( )`. Vean la **flecha verde**: avanzamos al siguiente estado y se tacha el token."
- **Pasos 7 y 8:** "`Bloque → { Sentencias }`. Fíjense que la `}` queda abajo en la pila esperando. Así se controlan las llaves anidadas."
- **Pasos 13 a 20:** "La expresión `a` baja por todos los niveles de precedencia, de `Expr` a `Primario`, hasta llegar a `ID`."
- **Pasos 22 a 27:** "Todos los `R` desaparecen con ε porque el siguiente símbolo es `)`."
- **Pulsen Ir al final:** "Paso 40: `$` leído y solo Z0 en la pila. Se **acepta**."

**FIRST, FOLLOW y PREDICT (PDF 4.2):**
> "¿Cómo sabe la tabla qué regla usar?
> - **FIRST** es el conjunto de terminales con los que puede empezar algo.
> - **FOLLOW** es lo que puede venir justo después de un no terminal. Hace falta cuando un no terminal puede desaparecer.
> - **PREDICT** de una regla es su FIRST, más el FOLLOW si puede ser vacía.
>
> Por ejemplo, para `Directivas`: con `PREP` se usa `PREP Directivas` y con `int` se usa ε. Esto lo calcula el programa a partir de la gramática, así que el código y el documento no pueden diferir."

**Determinismo (PDF 4.7):**
> "Es determinista porque en cada configuración hay **a lo sumo un movimiento**. Si la cima es no terminal, solo aplica expandir, y los PREDICT de sus reglas no se cruzan. Si es terminal, solo aplica emparejar. Z0 solo lo usa aceptar."

**Errores (PDF 6.2):**
> "Si no hay transición, hay error sintáctico y decimos qué se esperaba. Para no parar en el primero usamos **modo pánico**: se descartan tokens hasta un `;`, una `}` o el inicio de una sentencia, y se continúa. Por eso `error_sintactico.c` muestra 6 errores en una corrida."

---

## Bloque 5 · Rico · Lema del bombeo (1.5 min)

**En pantalla:** PDF sección 5.

> "El lema del bombeo justifica por qué hay tres fases.
>
> **Primero:** las llaves anidadas `{ⁿ }ⁿ` **no son un lenguaje regular**. Si lo fueran, al bombear una parte de las llaves de apertura tendríamos más `{` que `}`, y esa cadena no pertenece al lenguaje. Un autómata finito no puede contar, por eso se necesita una **pila**.
>
> **Segundo:** 'declarar antes de usar' se modela como `{ w c w }`, el mismo nombre dos veces. Ese lenguaje **no es libre de contexto**, porque ninguna partición bombeada mantiene iguales las dos mitades. Por eso ni la gramática ni el autómata pueden revisarlo, y se hace en la fase semántica. Cesar, te toca."

---

## Bloque 6 · Cesar · Análisis semántico (1.5 min)

**En la terminal:**
```
python main.py ejemplos/error_semantico.c
```

> "El análisis semántico recorre el árbol que construyó el autómata y usa una **tabla de símbolos**. Es una pila de ámbitos: cada `{ }` y cada cuerpo de `if`, `while` o `for` abre uno nuevo.
>
> Revisa:
> - variables sin declarar y redeclaradas en el mismo ámbito;
> - **tipos**: cada expresión calcula su tipo, por ejemplo `int + float` da `float`, y no se puede asignar un `float` a un `int`;
> - **`printf` y `scanf`**: que el número de `%d`, `%f`… coincida con los argumentos y que los tipos correspondan;
> - avisos como 'la variable se declara pero nunca se lee'.
>
> Este archivo es correcto para la gramática, por eso sí se genera el árbol. Aun así tiene 14 errores semánticos, que aparecen en pantalla con su línea y columna."

---

## Bloque 7 · Leo · Pruebas y conclusiones (1 min)

**En la terminal:**
```
python -m unittest -v test_compilador
```

> "Tenemos 23 pruebas automáticas. Revisan que la tabla LL(1) no tenga conflictos, los errores léxicos, la precedencia, el else, el autómata y la semántica. Pasan todas.
>
> Como conclusión, cada nivel del lenguaje usa el modelo que le corresponde: expresiones regulares para los tokens, gramática libre de contexto y autómata de pila para la estructura, y tabla de símbolos para el significado. Las limitaciones están en la Tabla 22, por ejemplo que no hay funciones ni arreglos. Gracias, ¿tienen preguntas?"

---

## Preguntas probables y quién responde

| Pregunta | Responde | Respuesta corta |
|---|---|---|
| ¿Qué es un token? | Leo | La unidad mínima con significado: tipo, lexema, línea y columna. |
| ¿Por qué el lexema más largo? | Leo | Para que `<=` sea un operador y no `<` seguido de `=`, y `while1` sea un identificador y no `while` seguido de `1`. |
| ¿Por qué no analizan la sintaxis si hay errores léxicos? | Leo | Los tokens descartados provocarían errores sintácticos falsos. |
| ¿Qué es una gramática ambigua? | Cesar | Una en la que una cadena tiene dos árboles de derivación, como en el else colgante. |
| ¿Cómo se respeta la asociatividad izquierda sin recursión izquierda? | Cesar | El semántico recorre la cadena `SumaR` de izquierda a derecha y acumula el resultado. |
| ¿Qué significa LL(1)? | Rico | Lectura de izquierda a derecha (L), derivación por la izquierda (L), 1 token de anticipación. |
| ¿Por qué un autómata de pila y no uno finito? | Rico | Por el anidamiento. El lema del bombeo prueba que `{ⁿ }ⁿ` no es regular. |
| ¿De dónde salen las 242 expansiones? | Rico | Es la suma de los tamaños de PREDICT de las 90 producciones, una por celda llena de la tabla. |
| ¿Por qué 2450 transiciones de emparejar si casi no se usan? | Rico | Se define una por cada pareja (terminal en la cima, siguiente símbolo). La mayoría nunca ocurre, pero existen en δ. |
| ¿Acepta por pila vacía o por estado final? | Rico | Por estado final, `q_f`. Z0 se queda en la pila. |
| ¿Qué es la tabla de símbolos? | Cesar | Una pila de diccionarios nombre → (tipo, inicializada, usada), uno por ámbito. |

# Especificación del lenguaje `*.RPN`

Versión de la librería: **0.1.0**. Esta es la especificación del lenguaje de
módulos que ejecuta `rpn-astral`, el emulador libre del `.RPN` de **Kepler 4.0**
(de Miguel García Ferrández). Se ha escrito a partir de los manuales del
programa y de la observación de su comportamiento; describe exactamente lo que
hacen las implementaciones de Python y Node de este repositorio.

## 1. Un módulo es una lista de párrafos

Un módulo `.RPN` es texto plano (UTF-8; se aceptan también CRLF). Su unidad es
el **párrafo**, que empieza en una línea `$` y llega hasta la siguiente `$` o
hasta el final del fichero (o hasta una línea `$$$`).

```
!dialecto kepler          ← directiva opcional de preámbulo
\VARS x y                 ← declaración de variables (preámbulo)
$ El Sol en Tauro         ← empieza un párrafo; el título es lo que sigue a $
' comentario             ← las líneas que empiezan por apóstrofo se ignoran
SOL SIGNO 2 =             ← código RPN (una o varias líneas)
*Sol en Tauro             ← rótulo; a partir de aquí, texto
La voluntad tiene la
paciencia de la tierra.
```

Reglas de forma:

- **Código**: las líneas del párrafo anteriores al rótulo. Las líneas en blanco
  no cuentan; las que empiezan por `'` se ignoran; las que empiezan por `!` se
  ignoran dentro del código.
- **Rótulo**: la primera línea que empieza por `*`; el texto del rótulo es lo que
  sigue al `*` (sin espacios sobrantes). Es opcional.
- **Texto**: todo lo que sigue al rótulo hasta el siguiente `$`. Se conserva la
  línea tal cual, salvo espacios al final; las líneas que empiezan por `'` se
  ignoran también aquí.
- **Comentarios**: cualquier línea cuya primera letra (ya sin espacios) sea `'`.
- **Fin de módulo**: una línea que empieza por `$$$` termina la lectura; lo que
  venga detrás no se ejecuta.
- **Directivas de preámbulo** (antes del primer `$`): `!dialecto NOMBRE` y
  `\VARS nombre1 nombre2 ...`.
- **`\FRASE libro`**: no es una línea propia; es una palabra del código (ver §6).
- **`\SIGUE nombre`**: una línea suelta (en cualquier punto del módulo) que
  encadena el módulo `nombre` después de este; la línea se elimina antes de
  ejecutar.

### Regla de impresión

El párrafo se ejecuta con una **pila vacía**. Al terminar:

- si el párrafo no tenía código → **se imprime siempre**;
- si tenía código → se imprime si la pila no está vacía y su tope es distinto
  de cero.

Cada párrafo es, por tanto, una pregunta: el código deja en la pila un 1 o un 0.
Las variables, la memoria y el contexto de carta **se comparten** entre los
párrafos de un mismo módulo.

## 2. La pila y los valores

El código está en notación polaca inversa: primero los datos, después la
operación (`3 4 +` → 7). Los valores que maneja la pila son:

- **números** (reales; el separador decimal es el punto),
- **texto** (resultados de `LONTXT`, `SIGNOTXT`, `DECANO`, `GENIO`, `REGENTE`…),
- **factores** (referencias a un cuerpo de la carta: Sol, Luna, ASC…),
- **booleanos** disfrazados de 1 y 0.

Un factor no es su longitud: es el cuerpo entero. Las palabras `SIGNO`, `GRADO`,
`LON`, `CASA`, `DECL`… sacan datos de un factor. En una comparación o en una
operación aritmética, un factor o un texto no numérico valen 1.

Propiedades de la carta que pueden leerse como factores: `SOL LUNA MERCURIO
VENUS MARTE JUPITER SATURNO URANO NEPTUNO PLUTON NODO QUIRON ASC MC DESC IC` y
los **tokens de las partes árabes** que traiga la carta (p. ej. `FORTUNA`,
`ESPIRITU`, `PADREVICT`).

## 3. Pila, aritmética y lógica

| Grupo | Palabras |
|---|---|
| Pila | `DUP` (duplica el tope) · `POP` (descarta) · `SWAP` (intercambia los dos de arriba) |
| Aritmética | `+ - * /` · `MOD` (resto, signo del divisor) · `ABS` · `NEG` · `FLOOR` · `MIN` · `MAX` |
| Comparación | `= < > <= >= <>` (dejan 1 o 0) |
| Lógica | `AND OR NOT` (1/0) |

Una división por cero da 0 (no es error). Las comparaciones se hacen con los
valores numéricos; dos textos iguales comparan igual si se comparan como texto,
pero el uso normal es comparar números.

## 4. Memoria, variables y control

- **Memoria numerada**: `<valor> <celda> STO` guarda; `<celda> RCL` lee. Las
  celdas no inicializadas valen 0.
- **Variables con nombre**: se declaran en el preámbulo con `\VARS a b c`. En el
  código, `a` empuja una referencia a la variable `a`; `<valor> a STO` la guarda;
  `a RCL` la lee. En el texto se interpola con `@a`. Los nombres no distinguen
  mayúsculas y no deben coincidir con palabras del lenguaje.
- **Interpolación**: en rótulos y líneas de texto, `@nombre` se sustituye por el
  valor de la variable: si es un factor, su nombre (`Saturno`); si es texto, tal
  cual; si es número, entero si lo es y hasta dos decimales si no.
- **`IF … ELSE … ENDIF`**: `IF` consume la condición. Si es cierta sigue; si es
  falsa salta tras el `ELSE` correspondiente (o tras el `ENDIF` si no hay).
  `ELSE` salta tras su `ENDIF`. Se anidan.
- **`FOR … NEXT`**: `<desde> <hasta> <celda> FOR … <celda> NEXT`. Guarda
  `desde` en la celda contadora y ejecuta el cuerpo; `NEXT` incrementa la celda
  en 1 y repite mientras no pase de `hasta` (rango **inclusivo**). El cuerpo se
  ejecuta siempre al menos una vez.

Ejemplos:

```
0 IF 9 POP 4 ELSE 5 ENDIF          '→ deja 4
1 5 8 FOR 8 RCL 7 + 8 NEXT         '→ bucle de 1 a 5 con contador en la celda 8
0 5 STO 1 3 9 FOR 5 RCL 9 RCL + 5 STO 9 NEXT 5 RCL   '→ suma 1..3 = 6
```

## 5. Vocabulario de la carta

Salvo que se diga otra cosa, las palabras esperan un factor en el tope de la
pila. Los ángulos y longitudes están en grados; los signos se numeran 1 Aries …
12 Piscis.

### De un factor

| Palabra | Devuelve |
|---|---|
| `SIGNO` | el signo, 1–12 |
| `GRADO` | el grado dentro del signo, 0–30 |
| `LON` | la longitud eclíptica, 0–360 |
| `CASA` | la casa **por domitud** (domitud + 0,005°, en tramos de 30°) |
| `CASAC` | la casa **por cúspides** (geométrica) |
| `LAT` `DECL` `VEL` | latitud, declinación y velocidad |
| `RETRO` | 1 si el sentido es retrógrado |

### Entre dos factores

| Palabra | Devuelve |
|---|---|
| `ASPECTO` | el ángulo del aspecto (0, 30, 60, 90, 120, 150, 180) si hay uno dentro de orbe, o 0 si no. (La conjunción vale 0, igual que «sin aspecto».) |
| `DIST` | separación angular en grados, 0–180 |
| `CONJUNCION` `SEMISEXTIL` `SEXTIL` `CUADRATURA` `TRIGONO` `QUINCUNCIO` `OPOSICION` | 1 si el par está dentro del orbe de ese aspecto, si no 0 |
| `PARALELO` | 1 si las declinaciones distan ≤ 1° |
| `CONTRAPARALELO` | 1 si las declinaciones suman 0 (una positiva y otra negativa) dentro de 1° |
| `ANTISCIA` | 1 si las longitudes suman 180° dentro de 1,5° |
| `CONTRAANTISCIA` | 1 si las longitudes suman 0° (mód 360) dentro de 1,5° |
| `MEDIO` | longitud del punto medio por el arco corto |
| `ASPMAYOR` | 1 si el par hace conjunción (≤8°), sextil (≤5°), cuadratura (≤6°), trígono (≤6°) u oposición (≥172°) |
| `ASPCONOP` | 1 si conjunción u oposición (≤8° / ≥172°) |
| `ASPEN` | (pareja) `P Q modo ASPEN` → 1 si hay aspecto del conjunto `modo` y fija las variables `p1`, `a3`, `p2`; ver la tabla de modos abajo |
| `ARCOASPECTO` | menor arco positivo (desde el primero hasta el segundo) hasta el próximo aspecto destructivo 0°, 90° o 180° |

Orbes de `ASPECTO` y de los aspectos con nombre: conjunción 8°, semisextil 2,5°,
sextil 5°, cuadratura 6°, trígono 6°, quincuncio 3°, oposición 8°.

Modos de `ASPEN` (orbe en grados):

| modo | conjunción | sextil | cuadratura | trígono | oposición |
|---|---|---|---|---|---|
| 1 | 12 | 4 | — | 8 | — |
| 2 | — | 4 | — | 8 | — |
| 3 | — | — | 6 | — | 12 |
| 4 | 12 | — | 6 | — | 12 |
| 5 | — | 4 | — | 8 | — |
| 6 | 12 | — | — | — | — |
| 7 | — | — | — | — | 12 |
| 8 | — | — | 6 | — | — |
| 9 | — | — | 7,5 | — | 12 |
| 10 | 12 | — | 7,5 | — | 12 |
| 11 | — | — | 7,5 | — | — |

Si hay aspecto, `ASPEN` deja `p1` y `p2` con los nombres de los dos factores y
`a3` con `CONJ`, `SEXT`, `CUAD`, `TRIG` u `OPOS`; si no, deja `p1`/`a3`/`p2`
como estaban.

### Dignidades

Las dignidades son las **clásicas** (los siete planetas; los modernos no
puntúan). La triplicidad depende de la secta de la carta (diurna o nocturna).

| Palabra | Devuelve |
|---|---|
| `REGENTE` | si el tope es un factor: el factor regente de su signo; si es un número (longitud): el factor regente de ese signo |
| `DOMICILIO` `EXALTACION` `TRIPLICIDAD` `TERMINO` `FAZ` `DETRIMENTO` `CAIDA` | 1 si el factor tope ejerce esa dignidad en el punto donde está, si no 0 |
| `DIGNIDAD` | neto: +5 domicilio, +4 exaltación, +3 término, +2 triplicidad, +1 faz; −5 detrimento, −4 caída |

El `TERMINO` de dignidad es el **término regular** (el 5.º armónico: 5 tramos
iguales de 6° por signo, cuyo regente es el del signo que cae al multiplicar la
longitud por 5). El `FAZ` es el decanato caldeo. Para los términos egipcios
(tramos desiguales) están `TERMREG`, `TERMINI` y `TERMFIN`.

### Posición, casas, textos y relaciones

| Palabra | Devuelve |
|---|---|
| `ELEMENTO` | 1 fuego, 2 tierra, 3 aire, 4 agua |
| `MODALIDAD` | 1 cardinal, 2 fijo, 3 común |
| `DIURNO` | 1 si la carta es diurna |
| `LIBRE` | 1 si el factor no rige el signo de ningún otro de los diez planetas (tablas clásica y moderna) |
| `ENCUADRE` | deja dos factores: el planeta inmediatamente anterior y el inmediatamente posterior al factor tope entre los otros nueve |
| `CUSPIDE` | `n CUSPIDE` → longitud de la cúspide n (n de 1 a 12) |
| `LONTXT` | longitud → texto tipo `Tauro 10°07'41"` |
| `SIGNOTXT` | longitud → nombre del signo (`Tauro`) |
| `SEXOV` | 1 si la carta es de varón (`sexo` empieza por V), 0 si hembra (H o M); error si no hay sexo |
| `WSEL` | `w1 w2 flag WSEL` → `w1` si `flag` ≠ 0, si no `w2` |

### Cábala, figuras y Jones

| Palabra | Devuelve |
|---|---|
| `ARCSEG` | `a b ARCSEG` → arco directo de a a b en segundos de arco (entero redondeado) |
| `ARBOL` | valor del factor en el Árbol de la Vida: Plutón 1 … Luna 10 |
| `ESTRUC3` … `ESTRUC6` | busca figuras de aspecto entre los diez planetas; ver abajo |
| `MEJ` | número del modelo planetario de Marc Edmund Jones (1 Salpicadura … 8 Trípode; 5 = vacío) |

`ESTRUCn`: se empujan los ángulos de todos los pares en orden
`a12 a13 … a(n-1)n` (con 10° de tolerancia) y se ejecuta `ESTRUCn`. Busca
combinaciones de `n` planetas entre los diez y prueba todas las asignaciones de
roles; deja dos valores: un **texto** con una línea por figura (`Sol -- Luna --
…`) y el **número** de figuras halladas.

### Decanatos, genios y grados

Necesitan la **tabla de grados** (360 filas, una por grado) que se pasa en
`Recursos(grados=…)`. La columna 0 es el grado; las que usa el intérprete son:

| Palabra | Columna | Devuelve |
|---|---|---|
| `DECANO` | 4 | nombre del decano |
| `N_DECANO` | 5 | número del decanato |
| `REG_DECANO` | 6 | regente del decanato |
| `FAZPAR` | 7 | faz del decano (`Yang`/`Yin`) |
| `ESTACION` | 8 | estación |
| `GENIO` | 10 | nombre del genio par |
| `N_GENIO` | 11 | número del genio par |
| `REG_PAR` | 12 | regente del par |
| `FAZ_GRADO` | 13 | faz del grado |
| `TERMSID` | 14 | término sideral |

Genios de la kábala (quinances de 5°):

| Palabra | Devuelve |
|---|---|
| `N_GENIO72` | número del genio, 1–72 (aritmética pura: `floor(lon/5)+1`) |
| `GENIO72` | nombre (necesita `Recursos(genios72=…)`) |
| `META_GENIO72` | significado (necesita `Recursos(genios72=…)`) |

### Duración de la vida (Aben Ragel VI)

Usan la tabla de términos egipcios (`Recursos(terminos=…)`; si no se pasa, va la
tradicional incorporada).

| Palabra | Devuelve |
|---|---|
| `TERMREG` | planeta regente del término egipcio de una longitud |
| `TERMINI` / `TERMFIN` | grados inicial y final del término (dentro del signo) |
| `ALCOCODEN` | nombre del dador de años sobre el grado del hileg (o `Sin alcocoden`) |
| `ALCO_PTS` / `ALCO_ANIOS` | sus puntos de dignidad y sus años mayores |
| `DIVISORES` | `lon arco DIVISORES` → texto con las secciones de términos entre el hileg y el anareta (cronocratores y participantes) |

## 6. Libros de frases y módulos encadenados

- **`\FRASE libro`** es una palabra del código: el nombre del libro es la palabra
  siguiente del módulo y el número de entrada se toma de la pila. Deja el texto
  de la entrada en la variable interna `frase` (interpolable como `@frase`). Las
  entradas de un libro van separadas por líneas `#`; si la primera línea empieza
  por `#` es el título y se descarta. Si el libro no está cargado o el número se
  sale del libro, se registra un error.

  ```
  SOL SIGNO
  \FRASE planetas
  1
  *El Sol
  @frase
  ```

- **`\SIGUE nombre`** encadena otro módulo después de este (el nombre se busca en
  `Recursos(modulos=…)`). Admite hasta 20 encadenamientos.
- Las variables `n1`, `n2` y `flipn`, con `SUSTITUYE`, resuelven los comodines
  `&1`/`&2` de los módulos de pareja: `SUSTITUYE` sustituye en la variable
  `frase` `&1` y `&2` por `n1`/`n2` (o al revés si `flipn` es 1).

## 7. Dos cartas (sinastría y revolución solar)

- `1:` y `2:` eligen la carta activa (la segunda es opcional). El contexto es
  **pegajoso**: sigue activo hasta que otro prefijo lo cambie, también de un
  párrafo al siguiente.
- `NOM1` / `NOM2` → primera palabra del nombre de cada carta (o `uno`/`dos`).
- `EN1` / `EN2` → el mismo factor (por nombre) en la otra carta.
- `CASADOM5` → casa por domitud con el retraso de 5° (domitud − 5).
- `CASADOM1` / `CASADOM2` → casa por domitud de un punto con los parámetros de
  la carta 1 o 2.
- `CASARET` → casa por cúspides del punto adelantado 5° (retraso del curso).

## 8. Dialectos

La directiva `!dialecto NOMBRE` (o el argumento `dialecto`) elige una tabla de
traducción de palabras. Dialectos disponibles:

| Dialecto | Alias |
|---|---|
| `v0` | (ninguno; es el canónico) |
| `kepler` | `SEXT`→`SEXTIL`, `CUAD`→`CUADRATURA`, `TRIG`→`TRIGONO`, `OPOS`→`OPOSICION`, `QUIN`→`QUINCUNCIO`, `SMSX`→`SEMISEXTIL`, `ZERO`→`0`, `PHS`→`CASA` |
| `xli`, `armon` | reservados (sin alias en esta versión) |

Un dialecto desconocido avisa (`dialecto desconocido: … (se usa v0)`) y se
ejecuta con `v0`. Una palabra que no exista en el dialecto produce el error
`no conozco el token 'X' (dialecto …: token sin traducir)`.

## 9. Errores, límites y truncado

- Los errores **no abortan** el módulo: se anota el error del párrafo y se sigue
  con el siguiente. El formato es
  `Parrafo de la linea N: linea M: mensaje` (N = línea del `$`; M = línea del
  código).
- Límite de seguridad: **3.000.000 de pasos** por ejecución; al superarlo se
  detiene con `modulo detenido: limite de ejecucion superado (posible bucle
  infinito)`.
- Si se superan **6.000 párrafos** visibles, la salida se trunca y se añade el
  párrafo `— salida truncada por límite de seguridad —`.
- Un `IF` sin `ENDIF`, un `FOR` sin `NEXT`, un `NEXT` sin `FOR`, una pila vacía
  al hacer `POP`, un factor desconocido o una tabla no cargada son errores del
  párrafo.

## 10. Ejemplo comentado

```
\VARS signo
$ El Sol y su signo
SOL SIGNO signo STO
signo 2 =
*Sol en Tauro
El Sol está en Tauro, el signo de la paciencia.
```

1. `\VARS signo` declara la variable (preámbulo).
2. `SOL` apila el factor Sol; `SIGNO` lo convierte en 1–12; `signo STO` lo guarda.
3. `signo` empuja la variable; `2`; `=` deja 1 si vale 2, 0 si no.
4. Si queda 1, se imprime el rótulo y el texto. `@signo` podría usarse para
   interpolar su valor.

## 11. Notas de fidelidad

- `rpn-astral` reproduce la salida del emulador del que procede en los 21 módulos
  convertidos de Kepler usados en su validación (con sus libros de frases
  aportados aparte), párrafo a párrafo, en Python y en Node.
- La domitud se calcula aquí con la fórmula clásica de Placidus (semiarco
  diurno/nocturno) y no llama a Swiss Ephemeris; frente a `swe_house_pos` de
  Placidus coincide por debajo de 3·10⁻⁷ grados en la carta de prueba.
- Correcciones respecto al intérprete de referencia: la comprobación `TERMINO`
  de `DIGNIDAD` usa de verdad el regente del término regular (en la versión
  Python antigua comparaba una tupla con un texto y siempre daba 0), `$$$`
  cierra el módulo y las líneas `\SIGUE` no cuentan como código.

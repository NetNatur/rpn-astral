# rpn-astral · documento del proyecto

**Homenaje a Miguel García Ferrández (1952–2026)**, autor de *Kepler* y —junto a
Tito Maciá— de *Armon*, y creador del lenguaje de módulos `*.RPN`.

## Qué es

`rpn-astral` es un emulador libre del lenguaje de módulos `*.RPN` de Kepler 4.0
en forma de dos librerías equivalentes, **Python** y **Node.js**, que producen
la misma salida. Nace del emulador propio que ya teníamos y que reproduce,
párrafo a párrafo, la salida del programa original.

## Nombre

**rpn-astral** (`rpn_astral` al importar en Python). Está libre en npm y PyPI.
No usa *Kepler* ni *Armon* como marca: el nombre solo aparece en el README como
referencia de compatibilidad («compatible con el lenguaje `*.RPN` de Kepler»),
para no dar a entender que el proyecto es oficial o está bendecido por los
herederos.

## Licencia: MIT

Vale para el código, la documentación y las pruebas. Es permisiva, breve y
conocida: cualquiera puede usarla, copiarla, modificarla y vender una app con
ella.

**Con una condición de partida: separar lo nuestro de lo ajeno.** Por eso la
MIT **no** cubre ni se aplica a:

- los **módulos originales de Kepler** (`*.RPN`) y sus **libros de frases e
  interpretaciones**: son obra de Miguel García (y de Tito Maciá). No se
  distribuyen; el intérprete acepta los que cada cual aporte desde su copia
  legal;
- los **manuales** originales (tampoco se traducen aquí; la especificación es
  redacción propia);
- **Swiss Ephemeris** ni efemérides: la librería no calcula posiciones, recibe
  la carta en JSON. Así no entra la AGPL de Astrodienst;
- las **tablas de terceros** (grados/decanatos de Marga —Margarita Núñez,
  también fallecida—, los 72 genios con sus significados): se pasan al
  intérprete en `Recursos`.

Lo que sí viaja: la tabla tradicional de términos egipcios y, por supuesto,
todo el código del intérprete, la domitud Placidus propia, la matemática
armónica y la documentación. En `NOTICE.md` queda escrito con claridad que
*Kepler*, *Armon*, *Argus* y *XLI* son nombres ajenos y que no hay afiliación.

## Alcance de la versión 0.2.0

**Dentro:**

- Intérprete del lenguaje: párrafos `$`, pila, aritmética y lógica,
  `IF/ELSE/ENDIF`, `FOR/NEXT`, memoria, variables `\VARS`, `@interpolación`,
  `\FRASE`, `\SIGUE`, `!dialecto` y los alias de Kepler.
- Primitivas de carta: factores, partes, signos, casas (por domitud y por
  cúspides), aspectos, dignidades, recepciones, antíscidas, `ENCUADRE`,
  `LIBRE`, figuras `ESTRUC3…6`, Jones `MEJ`, términos, alcocoden y divisores.
- Armónicos y harmogramas: punto y carta armónica, conjunción armónica, curvas
  (`suave`, `vector`, `triangular`, `energia`, `barbault`), muestreo de
  posiciones por fechas con proveedor propio (Moira, Meeus…), dibujo en SVG
  (Python y Node) y en canvas (Node).
- Carta JSON compacta (y el formato de volcado antiguo, por compatibilidad),
  con domitud Placidus calculada sin dependencias (error < 3·10⁻⁷ ° frente a
  Swiss en la carta de prueba).
- Especificación del lenguaje en español, documento de carta y de armónicos,
  22 casos de conformidad compartidos entre Python y Node, y pruebas propias
  de cada lenguaje.

**Fuera (por ahora):**

- cálculo astronómico / efemérides;
- el motor XLI de Argus (lenguaje hermano, otro linaje) y el dialecto ORIÓN;
- interfaz gráfica, app de escritorio, web;
- el formato declarativo de Armon (`.SYN`, `.MOD`, `.DHQ`, `.ONI`);
- el corpus de textos y los datos de terceros citados arriba.

## Estado

- **GitHub**: https://github.com/NetNatur/rpn-astral (se puede transferir a una
  organización del grupo cuando se decida).
- **npm**: `rpn-astral@0.2.0` publicado — https://www.npmjs.com/package/rpn-astral
- **PyPI**: pendiente de subir (los paquetes están construidos y comprobados).
- Pruebas en verde: 26 pruebas Python (22 casos de conformidad entre ellas) y
  44 pruebas Node; comprobado que las dos librerías reproducen la salida del
  emulador original en los 21 módulos convertidos de Kepler usados como
  referencia.

El aviso a la familia y a Tito Maciá se lleva a través de astrologica.ning.com.

## Para sumarse

- Aportar **módulos propios** (`.RPN`) con licencia compatible y sus textos:
  mejor escritos por quien los firma que copiados.
- Aportar **pruebas de contraste** (cartas y salidas del Kepler original) para
  ampliar los casos de conformidad.
- Revisar la **especificación** y traducirla (inglés, portugués).
- Cualquier aporte: sin copiar textos ni tablas de terceros; las contribuciones
  entran con licencia MIT.

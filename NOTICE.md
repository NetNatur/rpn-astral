# Aviso de atribución y alcance

**rpn-astral** es una reimplementación independiente del lenguaje de módulos
`*.RPN` de **Kepler 4.0**, el programa de astrología escrito por **Miguel García
Ferrández** (1952–2026), autor también de **Armon** junto a Tito Maciá. El
proyecto nace como homenaje suyo: que el lenguaje y la manera de escribir
módulos que él inventó sigan vivos, documentados y libres, fuera de los
ejecutables de DOS.

Este repositorio no es una copia del programa ni de sus datos. Es un emulador
propio, escrito a partir de los manuales y de la observación del comportamiento
del lenguaje.

## Qué cubre la licencia MIT

La licencia [`LICENSE`](LICENSE) cubre el código fuente, las pruebas, los
ejemplos y la documentación originales que forman parte de este repositorio.

## Qué NO incluye ni cubre

- **Los módulos originales de Kepler** (`*.RPN`) y **sus textos de
  interpretación** (los libros de frases, las interpretaciones, los manuales).
  Son obra de sus autores y no se distribuyen aquí. El intérprete acepta los
  módulos y libros que cada usuario aporte desde su copia legal.
- **Kepler, Armon, Argus y XLI** son nombres de programas de terceros (los dos
  últimos de Electric Ephemeris), citados solo como referencia de
  compatibilidad. rpn-astral no está afiliado, patrocinado ni bendecido por sus
  autores o herederos.
- **Efemérides.** No se incluye Swiss Ephemeris (AGPL o licencia comercial) ni
  ningún otro motor astronómico. La librería no calcula posiciones planetarias:
  recibe la carta ya calculada en un JSON sencillo.
- **Tablas y libros opcionales.** La tabla de grados/decanatos de Marga
  —Margarita Núñez, también fallecida—, la lista de los 72 genios con sus
  significados y los libros de frases los aporta el usuario al cargar los
  recursos. En el paquete solo viaja la tabla de términos egipcios (una tabla
  astrológica tradicional) necesaria para las primitivas de términos y duración.
- **Método armónico.** Las técnicas de armónicos y harmogramas pertenecen a la
  tradición astrológica y a la obra de Miguel García y Tito Maciá. rpn-astral
  incluye solo las funciones matemáticas de cálculo (posiciones armónicas y
  curvas), no textos ni modelos originales de Armon.

## Atribución

Si usas o citas el proyecto:

> *rpn-astral*: intérprete libre del lenguaje `.RPN` de Kepler 4.0, homenaje a
> Miguel García Ferrández. Contribuyentes de rpn-astral, 2026.

Si eres titular de derechos de Kepler o Armon y quieres comentar algo sobre
este proyecto, abre una incidencia en el repositorio.

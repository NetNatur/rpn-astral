# rpn-astral

**Intérprete libre del lenguaje de módulos `*.RPN` de Kepler 4.0** —y utilidades
armónicas— para **Python** y **Node.js**. Licencia MIT.

Repositorio: **https://github.com/NetNatur/rpn-astral**

> Homenaje a **Miguel García Ferrández** (1952–2026), autor de *Kepler* y —junto
> a Tito Maciá— de *Armon*, y creador del lenguaje con el que se escriben los
> módulos `.RPN`. Que su manera de escribir interpretaciones astrológicas siga
> viva, documentada y libre, fuera de los ejecutables de DOS.

## Qué es

`rpn-astral` es un **emulador propio** del lenguaje de módulos `.RPN` de Kepler
4.0 en dos implementaciones paralelas (Python y JavaScript) que producen la
misma salida. Incluye:

- El **intérprete del lenguaje**: párrafos `$`, código RPN de pila, rótulos `*`,
  texto, variables `\VARS`, control `IF/ELSE/ENDIF`, bucles `FOR/NEXT`, memoria,
  directivas `\FRASE`, `\SIGUE`, `!dialecto`, y los dialectos de alias.
- Las **primitivas de carta**: factores, partes, signos, casas, aspectos,
  dignidades, recepciones, antíscidas, figuras `ESTRUC`, Jones `MEJ`, términos,
  alcocoden y divisores, etc.
- Las **funciones armónicas**: punto armónico, conjunción armónica, curvas de
  harmograma (`suave`, `vector`, `triangular`, `energia`, `barbault`), muestreo
  de posiciones por fechas (con proveedor propio: Moira, Meeus…) y dibujo en
  SVG (Python y Node) o canvas (Node).
- Una **carta JSON** sin dependencias astronómicas: la librería no calcula
  posiciones planetarias, las recibe ya calculadas.

## Qué NO es (alcance de la versión 0.1.0)

- **No incluye** los módulos originales de Kepler (`*.RPN`) ni sus libros de
  frases o interpretaciones: son obra de sus autores. El intérprete acepta los
  que cada usuario aporte desde su copia legal.
- **No incluye** motor astronómico ni Swiss Ephemeris. La carta entra hecha
  (longitudes, cúspides, ARMC, oblicuidad, latitud). Así la licencia MIT queda
  limpia y el paquete no depende de nada.
- **No es** el motor XLI de Argus (lenguaje hermano de otro linaje, Electric
  Ephemeris) ni incluye su dialecto extendido ORIÓN.
- **No incluye** el formato declarativo de Armon (`.SYN`, `.MOD`, `.DHQ`,
  `.ONI`) ni su interfaz. De armónicos solo hay matemática: posiciones,
  conjunciones y curvas.
- **No incluye** la tabla de grados de **Margarita Núñez (Marga)**, también
  fallecida, ni la lista de los 72 genios con sus significados: se pasan al
  intérprete en `Recursos`. (Sí viaja la tabla tradicional de términos
  egipcios, que es una tabla astrológica clásica.)

Todo esto está detallado en [`NOTICE.md`](NOTICE.md).

## Instalación

- **Node.js** (18+, ESM, sin dependencias), publicado en npm:

  ```bash
  npm install rpn-astral
  ```

- **Python** (3.9+, sin dependencias): aún sin publicar en PyPI; desde el
  repositorio:

  ```bash
  git clone https://github.com/NetNatur/rpn-astral.git
  pip install -e ./rpn-astral/python
  ```

  (o añade `python/src` al `PYTHONPATH`).

El nombre en ambos registros es **`rpn-astral`**; la subida a PyPI queda
pendiente.

## Uso rápido

### Python

```python
from rpn_astral import ejecutar_modulo, texto_plano, Recursos

modulo = """$ El Sol en Tauro
SOL SIGNO 2 =
*Sol en Tauro
La voluntad tiene la paciencia de la tierra.
"""

carta = {
    "nombre": "Ejemplo", "diurno": True,
    "armc": 130.5722, "eps": 23.4432, "lat": 40.4,
    "cuspidas": [212.13, 240.52, 273.09, 308.15, 341.22, 9.24,
                 32.13, 60.52, 93.09, 128.15, 161.22, 189.24],
    "factores": {"SOL": {"longitud": 40.1279, "declinacion": 14.8570}},
}

visibles, errores = ejecutar_modulo(modulo, carta)
print(texto_plano(visibles))
```

### Node.js (ESM)

```js
import { ejecutar_modulo, texto_plano, Recursos } from 'rpn-astral';

const [visibles, errores] = ejecutar_modulo(modulo, carta, {
  recursos: new Recursos(),          // opcional
});
console.log(texto_plano(visibles));
```

`ejecutar_modulo` devuelve `[visibles, errores]` en JS y `(visibles, errores)`
en Python: una lista de párrafos `{titulo, rotulo, texto, n}` y una lista de
mensajes de error con su línea.

## El lenguaje en treinta segundos

Un módulo es una lista de párrafos. Cada párrafo empieza por `$` (título), lleva
código RPN —los datos primero y la operación después—, un rótulo opcional `*` y
texto libre. **El párrafo se imprime si el último valor de la pila no es cero.**

```
$ El Sol en Tauro
SOL SIGNO 2 =
*Sol en Tauro
Texto que solo sale si el Sol es de Tauro.
```

La especificación completa, con todo el vocabulario, está en
[`docs/especificacion.md`](docs/especificacion.md).

## Cómo se aporta la carta

Un diccionario JSON con `armc`, `eps`, `lat`, las 12 `cuspidas` y un mapa
`factores` (nombre → longitud, o un objeto con `longitud`, `latitud`,
`declinacion`, `velocidad`, `retro`). Admite además `partes` y, por
compatibilidad, el formato de volcado con `datos`/`resumen`/`casas`/`posiciones`.

El campo `domitud` (la casa por domitud) se calcula con la fórmula clásica de
Placidus; en las pruebas coincide con `swe_house_pos` de Placidus por debajo de
3·10⁻⁷ grados. Detalles y ejemplo en [`docs/carta-json.md`](docs/carta-json.md).

## Recursos opcionales

```python
rec = Recursos(
    libros={"planetas": "# Título\n#\nfranja 1\n#\nfranja 2"},
    modulos={"otro": "$ Otro\n*...\n..."},        # para \SIGUE
    grados=texto_csv,                              # DECANO, GENIO, FAZPAR, ...
    genios72=texto_72,                             # GENIO72, META_GENIO72
)
```

- **`libros`**: libros de frases para `\FRASE libro`. Aceptan texto (entradas
  separadas por líneas `#`) o una lista ya troceada.
- **`modulos`**: módulos que enlazar con `\SIGUE nombre`.
- **`grados`**: tabla de 360 filas × 19 columnas (CSV con `;`).
- **`genios72`**: líneas `NN NOMBRE SIGNIFICADO`.
- **`terminos`**: tabla de términos egipcios; si se omite, va la tradicional.

Todos los datos de terceros los aporta el usuario; el paquete no los incluye.

## Armónicos

```python
from rpn_astral import punto_armonico, curva, muestrear_posiciones, svg_harmograma

punto_armonico(40.0, 4)            # 160.0
curva([{"Sol": 40.0, "Luna": 60.0, ...}], 4, "suave")
# armonicos u.harmograma: filas = muestrear_posiciones(jd, dias, leer_longitudes)
# svg_harmograma(curvas) -> texto SVG
```

Más en [`docs/armonicos.md`](docs/armonicos.md).

## Estructura

```
casos/            carta de ejemplo y casos de conformidad (los mismos para Python y JS)
docs/             especificación, carta JSON, armónicos y documento del proyecto
python/           paquete rpn_astral (src) y pruebas
js/               paquete rpn-astral (ESM) y pruebas
LICENSE           MIT
NOTICE.md         atribución, alcance y exclusiones
```

## Pruebas

```bash
cd python && python -m unittest discover -s tests
cd js && node --test          # o npm test
```

Las dos suites leen los mismos `casos/casos.json`, de modo que cualquier
divergencia entre Python y Node se ve al momento. Además de los casos de
conformidad, cada suite prueba por su cuenta: domitud Placidus, formato volcado,
tablas aportadas, 72 genios, dos cartas, armónicos y Jones.

## Licencia y atribución

- Código, documentación y pruebas de este repositorio: **MIT** ([`LICENSE`](LICENSE)).
- *Kepler*, *Armon*, *Argus* y *XLI* son nombres de programas de terceros; se
  citan solo para identificar el lenguaje y su compatibilidad. **rpn-astral no
  está afiliado ni patrocinado por sus autores o herederos** ([`NOTICE.md`](NOTICE.md)).
- Si eres titular de derechos de Kepler o Armon y quieres comentar algo sobre
  este proyecto, abre una incidencia.

---

### English summary

**rpn-astral** is a free, MIT-licensed, independent reimplementation of the
`*.RPN` module language of *Kepler 4.0*, the Spanish astrology software by
Miguel García Ferrández (1952–2026), plus small harmonic helpers. It ships two
identical interpreters (Python and Node.js ESM), consumes charts as plain JSON
(no ephemeris bundled) and deliberately excludes the original Kepler modules,
phrase books, manuals and third-party data tables. It is a tribute, not a
repackaging: the language survives, documented and free.

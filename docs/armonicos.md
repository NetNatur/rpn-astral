# Armónicos y harmogramas

La astrología armónica, que **Tito Maciá y Miguel García** sistematizaron en
*Armon*, mira el cielo con otra lupa: el **armónico n** de una longitud λ es
`λ · n (mod 360)`. Dos puntos que en el cielo natal están a 90° quedan
**conjuntos** en el armónico 4; a 120°, en el 3; a 180°, en el 2. Sobre esa idea
se construyen las cartas armónicas y los **harmogramas**, curvas que miden la
"intensidad" de un armónico a lo largo del tiempo o de una serie de cartas.

`rpn-astral` incluye de esto **la matemática y el dibujo**: ni textos, ni modelos
originales, ni el formato declarativo de Armon (`.SYN`, `.MOD`, `.DHQ`, `.ONI`).
Las cuentas son las mismas en Python y en Node.

## Punto y carta armónica

```python
from rpn_astral import punto_armonico, carta_armonica

punto_armonico(40.0, 4)        # 160.0
carta_armonica({"Sol": 40.1, "Luna": 49.4}, 3)   # {'Sol': 120.3, 'Luna': 148.2}
```

## Diferencia y conjunción armónica

```python
from rpn_astral import diferencia_armonica, conjuncion_armonica

diferencia_armonica(0.0, 90.0, 1)     # 90.0 (en el natal)
diferencia_armonica(0.0, 90.0, 4)     # 0.0  (en el armónico 4 quedan juntos)
conjuncion_armonica(0.0, 90.0, 4, 1.0)  # True
```

- `diferencia_armonica(lon_a, lon_b, n)` → separación 0–180 entre los dos puntos
  ya multiplicados por n.
- `conjuncion_armonica(lon_a, lon_b, n, orbe=8.0)` → True si esa separación es
  menor o igual que el orbe.

## Curvas de harmograma

Entrada común: una **serie de posiciones**, lista de filas (una por instante,
fecha o carta). Cada fila es un objeto con la longitud de los diez planetas;
se admiten los nombres españoles (`Sol`, `Luna`, …) o las claves cortas clásicas
del harmograma (`e` Sol, `l` Luna, `h` Mercurio, `v` Venus, `m` Marte,
`j` Júpiter, `s` Saturno, `u` Urano, `n` Neptuno, `p` Plutón).

```python
from rpn_astral import curva, calcular_curvas

filas = [
    {"Sol": 0.0, "Luna": 120.0, "Mercurio": 200.0, ...},
    {"Sol": 1.0, "Luna": 133.0, "Mercurio": 199.0, ...},
]
curva(filas, 3, "suave", 8.0)              # lista de intensidades (una por fila)
calcular_curvas(filas, {"armonicos": [1, 2, 3, 4],
                        "onda": "suave", "orbe": 8})   # {n: [valores...]}
```

Ondas disponibles (`onda`):

| Nombre | Perfil para una separación `d` (con `x = d / orbe`) |
|---|---|
| `suave` (por defecto) | `exp(−x²)` |
| `triangular` | `max(0, 1 − |x|)` |
| `energia` | `exp(−2x²)` |
| `barbault` | `cos²( min(π/2, |x|·π/2) )` |
| `vector` | módulo del vector suma de los diez planetas: `|Σ exp(i·n·λ)| / 10` |

En las cuatro primeras, para cada fila se multiplican las longitudes por n, se
calcula la separación `d` (0–180°) de los 45 pares planetarios, se evalúa el
perfil y se promedia. En `vector` hay una sola cuenta por fila.

Parámetros:

- `n` (o `armonicos` en `calcular_curvas`): número de armónico. Por defecto
  `calcular_curvas` hace 1..12.
- `onda`: una de la tabla (otra lanza `ValueError` / `Error`).
- `orbe`: ancho del perfil en grados (por defecto 8).

## Muestreo de posiciones (sin efemérides propias)

La librería **no calcula posiciones planetarias**. Para hacer un harmograma de
unos días se le pasa un **proveedor**: una función que devuelve, para un día
juliano, la longitud de los diez planetas. Puede apoyarse en Meeus, en Moira
(p. ej. su servidor REST) o en el motor de Nucleus.

```python
from rpn_astral import fechas_jd, muestrear_posiciones, calcular_harmograma

def leer_longitudes(jd):
    # Aquí va vuestro motor (Meeus, Moira...); debe devolver los 10 planetas.
    return {"Sol": 40.1, "Luna": 49.4, "Mercurio": 48.1, "Venus": 44.4,
            "Marte": 87.6, "Jupiter": 172.3, "Saturno": 253.2, "Urano": 123.0,
            "Neptuno": 211.0, "Pluton": 147.9}

filas = muestrear_posiciones(jd_inicio=2460000.5, dias=7, leer_longitudes=leer_longitudes,
                             por_dia=36)          # 252 filas {"jd", "Luna", ..., "Pluton"}
res = calcular_harmograma(filas, {"onda": "suave", "orbe": 8})
# res == {"posiciones": filas, "curvas": {1: [...], ..., 12: [...]}, "n": 252}
```

- `fechas_jd(jd_inicio, dias, por_dia=36)` → lista de días julianos
  equiespaciados: `n = max(2, round(dias * por_dia))` muestras, extremos
  incluidos.
- `muestrear_posiciones(jd_inicio, dias, leer_longitudes, por_dia=36)` → filas
  `{"jd": ..., "Luna": ..., ..., "Pluton": ...}`. El proveedor puede devolver
  los nombres españoles o las claves cortas (`e`, `l`, `h`…); si falta un
  planeta, lanza `KeyError`.

En **Node** `muestrear_posiciones` es asíncrona (acepta proveedores síncronos o
que devuelvan promesa):

```js
import { muestrear_posiciones, calcular_harmograma } from 'rpn-astral';

const filas = await muestrear_posiciones(jdInicio, 7, async (jd) => {
  // p. ej. una petición al servidor de Moira o una función Meeus
  return { Sol: 40.1, Luna: 49.4, /* ... */ };
}, 36);
const { curvas, n } = calcular_harmograma(filas, { onda: 'suave', orbe: 8 });
```

### Con el motor de Nucleus (JS)

`posiciones_con_motor(motor, tjd, opciones)` acepta un motor con la superficie
del de Nucleus Astral (`motor.swe.calc(jd, cuerpo, {flags}) → {longitude}`, y
opcionalmente `motor.swe.calcLote`) y muestrea la ventana:

```js
import { posiciones_con_motor, calcular_harmograma_motor } from 'rpn-astral';

const res = await calcular_harmograma_motor(motor, tjdNatal, {
  dias: 7, ndp: 36, onda: 'suave', orbe: 8, anio: 2026,
});
// res = { posiciones: [...], curvas: {...}, n: 252 }
```

`tjd` es el día juliano de la carta (centro de la ventana si no se da
`tjdInicio`). El motor puede ser el de Nucleus (Meeus/VSOP87) o cualquier
objeto con esa misma superficie (p. ej. un adaptador al servidor REST de Moira).

## Dibujo

**SVG (Python y Node)**: `svg_harmograma(curvas, opciones)` devuelve el dibujo
como texto SVG, sin dependencias. Opciones: `ancho` (1200), `alto` (620),
`margen` (30), `colores` (`COLORES`), `fondo` (`#ffffff`), `rejilla`
(`#ececec`), `grosor` (1.4).

```python
from rpn_astral import svg_harmograma
open("harmograma.svg", "w", encoding="utf-8").write(svg_harmograma(res["curvas"]))
```

**Canvas (Node/navegador)**: `dibujar(canvas, curvas, opciones)` pinta sobre un
canvas 2D y devuelve `{ maxv, nPuntos, activos }` — es el mismo dibujo que usa
la pestaña Harmogramas de Nucleus. `COLORES` trae la paleta clásica de los
armónicos 1–12.

## Notas

- Las posiciones se pasan ya calculadas (o se muestrean con vuestro proveedor).
  El proyecto evita Swiss Ephemeris por su licencia: la elección prevista es
  Meeus o Moira, pero cualquier motor sirve mientras devuelva las longitudes.
- El resultado es simétrico en el orden de los pares y no depende de la longitud
  absoluta, solo de las diferencias: es la misma idea que usan los harmogramas
  clásicos.
- Datos y colores son los mismos en Python y en Node; las pruebas de ambas
  suites cubren el muestreo, el cálculo y el SVG.

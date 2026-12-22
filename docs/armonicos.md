# Armónicos y harmogramas

La astrología armónica, que **Tito Maciá y Miguel García** sistematizaron en
*Armon*, mira el cielo con otra lupa: el **armónico n** de una longitud λ es
`λ · n (mod 360)`. Dos puntos que en el cielo natal están a 90° quedan
**conjuntos** en el armónico 4; a 120°, en el 3; a 180°, en el 2. Sobre esa idea
se construyen las cartas armónicas y los **harmogramas**, curvas que miden la
"intensidad" de un armónico a lo largo del tiempo o de una serie de cartas.

`rpn-astral` incluye de esto **solo la matemática**: ni textos, ni modelos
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

## Notas

- Las posiciones se pasan ya calculadas; si la serie viene de cartas a lo largo
  de un tiempo, el motor astronómico es cosa de quien llama (el proyecto original
  usaba Swiss Ephemeris, que aquí no se incluye).
- El resultado es simétrico en el orden de los pares y no depende de la longitud
  absoluta, solo de las diferencias: es la misma idea que usan los harmogramas
  clásicos.

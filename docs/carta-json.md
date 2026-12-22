# La carta en JSON

`rpn-astral` **no calcula posiciones planetarias**. La carta entra como un
diccionario JSON con las longitudes ya obtenidas por el motor astronómico que
use cada cual (Swiss Ephemeris, VSOP87, efemérides propias…). Esto mantiene la
librería sin dependencias y con licencia MIT limpia.

Hay dos formatos aceptados, y se puede mezclar lo que falte:

1. **compacto** (recomendado),
2. **volcado** (compatibilidad con el emulador original).

## Formato compacto

```json
{
  "nombre": "Ejemplo",
  "sexo": "V",
  "lugar": "Madrid",
  "diurno": true,
  "armc": 130.57219568047236,
  "eps": 23.443226049540215,
  "asc": 212.1338697092322,
  "mc": 128.1525346122854,
  "lat": 40.4,
  "cuspidas": [212.1339, 240.5237, 273.0888, 308.1535, 341.2216, 9.2413,
               32.1339, 60.5237, 93.0888, 128.1535, 161.2216, 189.2413],
  "factores": {
    "SOL":    {"longitud": 40.1279, "latitud": 0.0, "declinacion": 14.8570, "velocidad": 0.9710, "retro": false},
    "LUNA":   {"longitud": 49.3726, "latitud": 0.024, "declinacion": 17.5976, "velocidad": 13.061, "retro": false},
    "MERCURIO": {"longitud": 48.1450, "retro": true},
    "VENUS":  {"longitud": 44.3556},
    "MARTE":  {"longitud": 87.5677},
    "JUPITER": {"longitud": 172.3435, "retro": true},
    "SATURNO": {"longitud": 253.1929, "retro": true},
    "URANO":  {"longitud": 123.0498},
    "NEPTUNO": {"longitud": 210.9878, "retro": true},
    "PLUTON": {"longitud": 147.9444, "retro": true},
    "NODO":   {"longitud": 229.6335},
    "QUIRON": {"longitud": 317.1814}
  },
  "partes": {
    "FORTUNA": {"longitud": 221.3786, "declinacion": -15.2472},
    "ESPIRITU": {"longitud": 118.43}
  }
}
```

### Campos de primer nivel

| Campo | Obligatorio | Significado |
|---|---|---|
| `armc` | sí | Ascensión recta del medio cielo (ARMC), en grados |
| `cuspidas` | sí | 12 longitudes: cúspides de las casas 1 a 12, en grados |
| `eps` | no | Oblicuidad de la eclíptica, en grados (por defecto 23,4392911) |
| `lat` | no | Latitud geográfica del lugar, en grados (por defecto 0) |
| `asc`, `mc` | no | Longitudes del Ascendente y del Medio Cielo. Si faltan: cúspide 1 y cúspide 10 |
| `diurno` | no | `true`/`false`. Si falta se deduce: carta diurna si el Sol está en las casas 7–12 por domitud |
| `nombre`, `sexo`, `lugar` | no | Texto. `sexo`: `"V"` varón, `"H"` o `"M"` hembra (para `SEXOV`/`WSEL`) |
| `factores` | sí | Mapa nombre → longitud o → objeto de factor |
| `partes` | no | Mapa token → longitud o → objeto (también se acepta lista con `token`) |

Los nombres de `factores` pueden escribirse en mayúsculas (`SOL`) o como se
quiera: se normalizan a `Sol`, `Luna`, `Mercurio`, `Venus`, `Marte`, `Jupiter`,
`Saturno`, `Urano`, `Neptuno`, `Pluton`, `Nodo`, `Quiron`; los ángulos `ASC`,
`MC`, `DESC` e `IC` se conservan en mayúsculas. Los **cuatro ángulos se crean
siempre** a partir de `asc`/`mc` (no hace falta ponerlos en `factores`).

### Objeto de factor

| Campo | Obligatorio | Significado |
|---|---|---|
| `longitud` | sí | Longitud eclíptica, en grados (0–360) |
| `latitud` | no | Latitud eclíptica, en grados (por defecto 0) |
| `declinacion` | no | Declinación, en grados (positiva al norte). Si falta se estima con la eclíptica: `asin(sin ε · sin λ)` |
| `velocidad` | no | Velocidad en longitud, en grados por día (por defecto 0) |
| `retro` | no | `true` si es retrógrado (equivalente a `sentido: "R"`) |
| `sentido` | no | `"D"` directo o `"R"` retrógrado |

### Campos derivados

Al normalizar la carta se calculan si no vienen dados:

- `signo` (nombre) y `posicion` (texto `Tauro 10°07'41"`),
- `domitud` (grados, ver abajo) y `casa_domitud` (1–12),
- `casa_cuspides` (1–12, por cúspides).

La **domitud** es la medida de casa al estilo de Placidus llevada a la escala
0–360 desde el Ascendente: `domitud = (casa_continua − 1) · 30`. Se calcula con
la fórmula clásica del semiarco:

```
δ = declinación del punto, H = ARMC − AR (hora angular), φ = latitud
SD = acos(−tan φ · tan δ)        semiarco diurno
SN = 180 − SD                    semiarco nocturno
```

y el tramo de casa se interpola entre MC (H = 0), Ascendente (H = −SD), Descendente
(H = +SD) e IC (H = 180°). Si el punto es circumpolar (`|−tan φ · tan δ| ≥ 1`),
Placidus no está definido: `domitud` queda en `null`. En la carta de prueba esta
fórmula coincide con `swe_house_pos` de Swiss Ephemeris (casas Placidus) con un
error máximo de 2,8·10⁻⁷ grados.

## Formato volcado (compatibilidad)

Es el volcado que producía el emulador original. Se acepta tal cual y se
completan los campos que falten:

```json
{
  "datos": {"nombre": "Ejemplo", "sexo": "V", "lat": 40.4},
  "resumen": {"armc": 130.5722, "eps": 23.4432, "asc": 212.1339, "mc": 128.1525, "diurno": true},
  "casas": [{"longitud": 212.1339}, "… 12 en total …"],
  "posiciones": [
    {"factor": "Sol", "longitud": 40.1279, "latitud": 0.0,
     "declinacion": 14.8570, "velocidad": 0.9710, "sentido": "D"},
    "…"
  ],
  "partes": [
    {"token": "FORTUNA", "longitud": 221.3786, "declinacion": -15.2472}
  ]
}
```

En este formato los factores se llaman `Sol`, `Luna`, `Mercurio`… (el intérprete
los busca en mayúsculas, así que da igual el cote). `partes` puede traer
`homónimos` como `PADREVICT` o `PARTE38`; los que tengan `token` se pueden usar
como factores en el código.

## Qué se espera de la astronomía que aporta cada cual

- Longitudes y cúspides en la **eclíptica de la fecha**, en grados (0–360).
- `armc` coherente con las cúspides y `eps` del momento.
- Las casas del emulador son las que da el motor: la doctrina de **casa por
  domitud** (`CASA`) y la de **cúspides** (`CASAC`) se distinguen a propósito; el
  intérprete no mezcla una con otra. La casa por domitud se obtiene de `domitud`;
  la de cúspides, de `cuspidas`.

## Notas

- Una carta sin `cuspidas` (o con un número distinto de 12) es un error.
- `normalizar_carta` es idempotente: una carta ya normalizada se puede volver a
  pasar.
- El armazón de carta y la domitud son originales de este proyecto (MIT). No se
  distribuye ninguna efeméride ni motor astronómico.

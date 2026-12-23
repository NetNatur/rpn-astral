# -*- coding: utf-8 -*-
"""Funciones armónicas: posición armónica, conjunción armónica y harmogramas.

Son las cuentas de la astrología armónica (el armónico *n* multiplica las
longitudes por *n*; los harmogramas miden la "intensidad" del armónico a lo
largo de una serie de posiciones). Aquí no hay textos ni modelos originales
de Armon: solo matemática.

La librería **no calcula efemérides**. Para muestrear posiciones a lo largo de
unos días se le pasa una función ``leer_longitudes(jd)`` que devuelva las
longitudes de los diez planetas (con Moira, con Meeus, con el motor que sea).
"""

import math

from .carta import a360

# Los diez planetas, en el orden clasico del harmograma
PLANETAS = ["Luna", "Mercurio", "Venus", "Sol", "Marte",
            "Jupiter", "Saturno", "Urano", "Neptuno", "Pluton"]

_CLAVES_CORTAS = {"Luna": "l", "Mercurio": "h", "Venus": "v", "Sol": "e",
                  "Marte": "m", "Jupiter": "j", "Saturno": "s", "Urano": "u",
                  "Neptuno": "n", "Pluton": "p"}

ONDAS = ["suave", "vector", "triangular", "energia", "barbault"]

# Colores clasicos de los harmonicos 1..12 (los del harmograma de Nucleus)
COLORES = {1: "#000040", 2: "#ff8000", 3: "#00ff00", 4: "#ff0000",
           5: "#00ffff", 6: "#00a000", 7: "#ffd700", 8: "#ff0000",
           9: "#0040ff", 10: "#00b4b4", 11: "#ff00ff", 12: "#a0a0a0"}


def punto_armonico(lon, n):
    """Longitud de un punto en el armónico *n*: ``(lon * n) mod 360``."""
    return a360(float(lon) * n)


def carta_armonica(posiciones, n):
    """``{nombre: longitud_en_armonico_n}`` a partir de ``{nombre: longitud}``."""
    return {k: punto_armonico(v, n) for k, v in posiciones.items()}


def diferencia_armonica(lon_a, lon_b, n):
    """Separación (0..180) de dos puntos en el armónico *n*."""
    d = abs(punto_armonico(lon_a, n) - punto_armonico(lon_b, n)) % 360.0
    return d if d <= 180.0 else 360.0 - d


def conjuncion_armonica(lon_a, lon_b, n, orbe=8.0):
    """True si dos puntos forman conjunción (orbe) en el armónico *n*."""
    return diferencia_armonica(lon_a, lon_b, n) <= orbe


def _lon(fila, nombre):
    """Lee la longitud de un planeta de una fila (dict) con nombre largo o corto."""
    for clave in (nombre, nombre.lower(), _CLAVES_CORTAS[nombre]):
        if clave in fila:
            return float(fila[clave])
    raise KeyError("falta la longitud de %s en la fila de posiciones" % nombre)


def _perfil(d, orbe, onda):
    x = d / orbe
    if onda == "triangular":
        return max(0.0, 1.0 - abs(x))
    if onda == "energia":
        return math.exp(-2.0 * x * x)
    if onda == "barbault":
        return math.cos(min(math.pi / 2.0, abs(x) * math.pi / 2.0)) ** 2
    return math.exp(-x * x)  # suave (por defecto)


def curva(posiciones, n, onda="suave", orbe=8.0):
    """Curva de intensidad del armónico *n* sobre una serie de posiciones.

    ``posiciones`` es una lista de diccionarios (una fila por instante) con la
    longitud de los diez planetas, por nombre español (``"Sol"``, ``"Luna"``...)
    o con las claves cortas clásicas del harmograma (``e, l, h, v, m, j, s, u,
    n, p``).

    ``onda``: ``suave`` (gaussiana), ``triangular``, ``energia``, ``barbault``
    o ``vector`` (módulo del vector suma de todos los planetas).
    """
    if onda not in ONDAS:
        raise ValueError("onda desconocida: %r (usa una de %s)" % (onda, ", ".join(ONDAS)))
    out = []
    for fila in posiciones:
        if onda == "vector":
            re = im = 0.0
            for nombre in PLANETAS:
                a = math.radians(n * _lon(fila, nombre))
                re += math.cos(a)
                im += math.sin(a)
            out.append(math.hypot(re, im) / len(PLANETAS))
        else:
            s = 0.0
            c = 0
            for i in range(len(PLANETAS)):
                for j in range(i + 1, len(PLANETAS)):
                    t = (n * (_lon(fila, PLANETAS[i]) - _lon(fila, PLANETAS[j]))) % 360.0
                    d = min(t, 360.0 - t)
                    s += _perfil(d, orbe, onda)
                    c += 1
            out.append(s / c if c else 0.0)
    return out


def calcular_curvas(posiciones, opciones=None):
    """Curvas de todos los armónicos (1..12 por defecto).

    ``opciones``: ``{"armonicos": [..], "onda": "...", "orbe": 8}``.
    """
    opciones = opciones or {}
    armonicos = opciones.get("armonicos") or [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
    onda = opciones.get("onda", "suave")
    orbe = opciones.get("orbe", 8.0)
    return {n: curva(posiciones, n, onda, orbe) for n in armonicos}


# --- muestreo de posiciones (para harmogramas) -----------------------------

def fechas_jd(jd_inicio, dias, por_dia=36):
    """Días julianos equiespaciados de una ventana de ``dias`` días.

    Hay ``n = max(2, round(dias * por_dia))`` muestras, en el intervalo
    ``[jd_inicio, jd_inicio + dias]`` (ambos extremos incluidos).
    """
    jd_inicio = float(jd_inicio)
    dias = float(dias)
    if dias <= 0:
        raise ValueError("dias debe ser positivo")
    n = max(2, int(round(dias * float(por_dia))))
    return [jd_inicio + dias * i / (n - 1) for i in range(n)]


def muestrear_posiciones(jd_inicio, dias, leer_longitudes, por_dia=36):
    """Muestrea las longitudes de los diez planetas en una ventana de días.

    ``leer_longitudes(jd)`` debe devolver un diccionario con la longitud de
    cada uno de los diez planetas (``{"Sol": 40.1, "Luna": 49.4, ...}`` o con
    las claves cortas ``e, l, h, v, m, j, s, u, n, p``). La librería no trae
    efemérides: ese es el punto por el que se enchufa Moira, Meeus o lo que
    cada cual use.

    Devuelve una lista de filas ``{"jd": jd, "Luna": lon, ..., "Pluton": lon}``.
    """
    filas = []
    for jd in fechas_jd(jd_inicio, dias, por_dia):
        leidas = leer_longitudes(jd)
        fila = {"jd": jd}
        for nombre in PLANETAS:
            fila[nombre] = _lon(leidas, nombre)
        filas.append(fila)
    return filas


def calcular_harmograma(posiciones, opciones=None):
    """Atajo: ``{"posiciones", "curvas", "n"}`` a partir de una serie de posiciones."""
    curvas = calcular_curvas(posiciones, opciones)
    return {"posiciones": posiciones, "curvas": curvas, "n": len(posiciones)}


# --- dibujo ---------------------------------------------------------------

def svg_harmograma(curvas, opciones=None):
    """Dibujo del harmograma como SVG (texto), sin dependencias.

    ``curvas``: lo que devuelve :func:`calcular_curvas` (``{n: [valores...]}``).
    ``opciones``: ``ancho`` (1200), ``alto`` (620), ``margen`` (30),
    ``colores`` (``COLORES``), ``fondo`` ('#ffffff'), ``rejilla`` ('#ececec'),
    ``grosor`` (1.4).
    """
    opciones = opciones or {}
    W = float(opciones.get("ancho", 1200))
    H = float(opciones.get("alto", 620))
    pad = float(opciones.get("margen", 30))
    colores = opciones.get("colores") or COLORES
    fondo = opciones.get("fondo", "#ffffff")
    rejilla = opciones.get("rejilla", "#ececec")
    grosor = float(opciones.get("grosor", 1.4))

    activos = sorted(int(k) for k in curvas)
    maxv = 0.0
    npts = 0
    for k in activos:
        vals = curvas.get(k, curvas.get(str(k), []))
        npts = max(npts, len(vals))
        for v in vals:
            if float(v) > maxv:
                maxv = float(v)
    if maxv <= 0:
        maxv = 1.0

    def x(i):
        return pad + (W - 2 * pad) * i / max(1, npts - 1)

    def y(v):
        return H - pad - (H - 2 * pad) * float(v) / maxv

    partes = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
        % (int(W), int(H), int(W), int(H)),
        '<rect width="%d" height="%d" fill="%s"/>' % (int(W), int(H), fondo),
    ]
    for k in range(7):
        yy = pad + (H - 2 * pad) * k / 6.0
        partes.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="1"/>'
                      % (pad, yy, W - pad, yy, rejilla))
    for k in activos:
        vals = curvas.get(k, curvas.get(str(k), []))
        if not vals:
            continue
        puntos = " ".join("%.2f,%.2f" % (x(i), y(v)) for i, v in enumerate(vals))
        partes.append('<polyline fill="none" stroke="%s" stroke-width="%.2f" points="%s"/>'
                      % (colores.get(k, "#000000"), grosor, puntos))
    partes.append("</svg>")
    return "\n".join(partes)

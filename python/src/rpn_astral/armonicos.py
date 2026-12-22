# -*- coding: utf-8 -*-
"""Funciones armónicas: posición armónica, conjunción armónica y harmogramas.

Son las cuentas de la astrología armónica (el armónico *n* multiplica las
longitudes por *n*; los harmogramas miden la "intensidad" del armónico a lo
largo de una serie de posiciones). Aquí no hay textos ni modelos originales
de Armon: solo matemática.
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

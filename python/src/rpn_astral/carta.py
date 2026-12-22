# -*- coding: utf-8 -*-
"""Piezas puras de la carta: signos, aspectos, domitud (Placidus) y normalización.

Todo es matemática sin dependencias externas. La librería **no calcula
posiciones planetarias**: la carta entra como diccionario JSON con las
longitudes ya obtenidas por el motor astronómico que use cada cual.

Hay dos formatos de entrada (ver ``docs/carta-json.md``):

- **compacto** (recomendado): ``armc``, ``eps``, ``lat``, ``cuspidas`` (12) y
  ``factores`` (mapa nombre → longitud o diccionario).
- **volcado** (compatibilidad con el emulador original): ``datos``,
  ``resumen``, ``casas``, ``posiciones`` y ``partes``.
"""

import math

SIGNOS = ["Aries", "Tauro", "Geminis", "Cancer", "Leo", "Virgo",
          "Libra", "Escorpio", "Sagitario", "Capricornio", "Acuario", "Piscis"]

ORBES = {0: 8.0, 30: 2.5, 60: 5.0, 90: 6.0, 120: 6.0, 150: 3.0, 180: 8.0}

FACTORES = ["Sol", "Luna", "Mercurio", "Venus", "Marte", "Jupiter",
            "Saturno", "Urano", "Neptuno", "Pluton", "Nodo", "Quiron"]
DIEZ = FACTORES[:10]

# Regentes clasicos por signo (Aries .. Piscis)
REGENTES = ["Marte", "Venus", "Mercurio", "Luna", "Sol", "Mercurio",
            "Venus", "Marte", "Jupiter", "Saturno", "Saturno", "Jupiter"]

_ANGULOS = ("ASC", "MC", "DESC", "IC")


def a360(x):
    """Normaliza un angulo a [0, 360)."""
    return x % 360.0


def _sg(lon):
    """Longitud -> (indice de signo, grados, minutos, segundos)."""
    lon = a360(lon)
    s = int(lon // 30)
    r = lon - s * 30
    g = int(r)
    m = int((r - g) * 60)
    seg = int(round((((r - g) * 60) - m) * 60))
    if seg == 60:
        seg = 0
        m += 1
    if m == 60:
        m = 0
        g += 1
    return s, g, m, seg


def texto_sg(lon):
    """Longitud -> texto al estilo del emulador: ``Tauro 10°07'41"``."""
    s, g, m, seg = _sg(lon)
    return "%s %d\u00b0%02d'%02d\"" % (SIGNOS[s], g, m, seg)


def domitud(armc, geolat, eps, lon, lat=0.0):
    """Domitud en grados (escala 0-360 desde el Ascendente) al estilo Placidus.

    Es la misma medida que da ``swe_house_pos`` con casas Placidus pasada a la
    escala del emulador: ``(casa_continua - 1) * 30``. Se calcula con el
    semiarco diurno/nocturno del punto (formula clasica de Placidus).

    Devuelve ``None`` si el punto es circumpolar (no nace ni se pone a esa
    latitud), donde Placidus no esta definido.
    """
    L = math.radians(lon)
    E = math.radians(eps)
    B = math.radians(lat)
    dec = math.asin(max(-1.0, min(1.0,
        math.sin(B) * math.cos(E) + math.cos(B) * math.sin(E) * math.sin(L))))
    ra = math.atan2(math.sin(L) * math.cos(E) - math.tan(B) * math.sin(E), math.cos(L))
    ra = a360(math.degrees(ra))
    decd = math.degrees(dec)

    H = a360(armc - ra)
    if H > 180.0:
        H -= 360.0                      # hora angular en (-180, 180]

    x = -math.tan(math.radians(geolat)) * math.tan(math.radians(decd))
    if x <= -1.0 or x >= 1.0:
        return None                      # circumpolar: Placidus no definido
    SD = math.degrees(math.acos(x))      # semiarco diurno
    SN = 180.0 - SD                      # semiarco nocturno
    if SD <= 1e-9 or SN <= 1e-9:
        return None

    if -SD <= H <= 0.0:                  # cuadrante MC -> ASC (casas 10, 11, 12)
        p = 10.0 + (-H / SD) * 3.0
    elif 0.0 < H <= SD:                  # ASC -> MC por el occidente (10, 9, 8, 7)
        p = 10.0 - (H / SD) * 3.0
    elif SD < H <= 180.0:                # DSC -> IC (7, 6, 5, 4)
        p = 7.0 - ((H - SD) / SN) * 3.0
    else:                                # IC -> ASC (4, 3, 2, 1)
        p = 4.0 - ((H + 180.0) / SN) * 3.0
    return a360((p - 1.0) * 30.0)


def casa_de_domitud(dom):
    """Numero de casa (1..12) a partir de la domitud."""
    return int(a360(dom + 0.005) // 30) + 1


def casa_por_cuspides(lon, cuspides):
    """Casa geometrica (1..12) por las cuspides (longitudes de las 12 casas)."""
    lon = a360(lon)
    for i in range(12):
        a = a360(cuspides[i])
        b = a360(cuspides[(i + 1) % 12])
        if a <= b:
            if a <= lon < b:
                return i + 1
        else:
            if lon >= a or lon < b:
                return i + 1
    return None


def _nombre_factor(clave):
    up = str(clave).strip().upper()
    if up in _ANGULOS:
        return up
    if up == "NODO":
        return "Nodo"
    if up == "QUIRON":
        return "Quiron"
    return up.capitalize()


def _completar_posicion(f, armc, geolat, eps, cuspides):
    """Rellena los campos derivados de una posicion (diccionario) si faltan."""
    lon = float(f["longitud"])
    lat = float(f.get("latitud") or 0.0)
    dec = f.get("declinacion")
    if dec is None:
        # Sin declinacion declarada: se estima con la ecliptica (latitud 0).
        E = math.radians(eps)
        L = math.radians(lon)
        dec = math.degrees(math.asin(math.sin(E) * math.sin(L)))
    f.setdefault("latitud", lat)
    f["declinacion"] = float(dec)
    f.setdefault("velocidad", 0.0)
    if "sentido" not in f:
        f["sentido"] = "R" if f.get("retro") else "D"
    f["signo"] = SIGNOS[int(a360(lon) // 30) % 12]
    f["posicion"] = texto_sg(lon)
    if f.get("domitud") is None:
        dom = domitud(armc, geolat, eps, lon, lat)
        f["domitud"] = dom
        if f.get("casa_domitud") is None:
            f["casa_domitud"] = casa_de_domitud(dom) if dom is not None else None
    elif f.get("casa_domitud") is None:
        f["casa_domitud"] = casa_de_domitud(float(f["domitud"]))
    if f.get("casa_cuspides") is None:
        f["casa_cuspides"] = casa_por_cuspides(lon, cuspides)
    return f


def _normalizar_compacta(c):
    """Formato compacto -> formato volcado interno."""
    cusps = c.get("cuspidas")
    if cusps is None and "casas" in c:
        cusps = [x["longitud"] if isinstance(x, dict) else x for x in c["casas"]]
    if not cusps or len(cusps) != 12:
        raise ValueError("la carta necesita 'cuspidas' (12 longitudes)")
    cusps = [float(x) for x in cusps]
    armc = float(c["armc"])
    eps = float(c.get("eps", 23.4392911))
    geolat = float(c.get("lat", 0.0))
    asc = float(c.get("asc", cusps[0]))
    mc = float(c.get("mc", cusps[9]))

    facs = c.get("factores") or {}
    posiciones = []
    for clave, val in facs.items():
        f = {"longitud": float(val)} if isinstance(val, (int, float)) else dict(val)
        f["factor"] = _nombre_factor(clave)
        posiciones.append(f)

    partes = []
    pts = c.get("partes") or {}
    if isinstance(pts, dict):
        for tok, val in pts.items():
            p = {"longitud": float(val)} if isinstance(val, (int, float)) else dict(val)
            p.setdefault("token", str(tok).upper())
            p.setdefault("parte", str(tok))
            partes.append(p)
    else:
        for p in pts:
            partes.append(dict(p))

    r = {
        "datos": {"nombre": c.get("nombre", ""), "sexo": c.get("sexo", ""),
                  "lat": geolat, "lugar": c.get("lugar", "")},
        "resumen": {"armc": armc, "eps": eps, "asc": asc, "mc": mc,
                    "diurno": c.get("diurno")},
        "casas": [{"longitud": x} for x in cusps],
        "posiciones": posiciones,
        "partes": partes,
    }
    for p in r["posiciones"]:
        _completar_posicion(p, armc, geolat, eps, cusps)
    for p in r["partes"]:
        p.setdefault("parte", p.get("token", ""))
        _completar_posicion(p, armc, geolat, eps, cusps)

    if r["resumen"]["diurno"] is None:
        sol = next((x for x in r["posiciones"] if x["factor"] == "Sol"), None)
        if sol is not None and sol.get("casa_domitud") is not None:
            r["resumen"]["diurno"] = 7 <= sol["casa_domitud"] <= 12
        else:
            r["resumen"]["diurno"] = True
    r["resumen"]["diurno"] = bool(r["resumen"]["diurno"])
    return r


def _normalizar_legado(c):
    """Formato volcado (compatibilidad) -> mismo formato, completado."""
    r = {
        "datos": dict(c.get("datos") or {}),
        "resumen": dict(c.get("resumen") or {}),
        "casas": [dict(x) if isinstance(x, dict) else {"longitud": float(x)}
                  for x in c.get("casas", [])],
        "posiciones": [dict(x) for x in c.get("posiciones", [])],
        "partes": [dict(x) for x in c.get("partes", [])],
    }
    s = r["resumen"]
    s.setdefault("armc", 0.0)
    s.setdefault("eps", 23.4392911)
    cusps = [float(x["longitud"]) for x in r["casas"]]
    if not cusps:
        raise ValueError("la carta necesita 'casas' o 'cuspidas'")
    s.setdefault("asc", cusps[0])
    s.setdefault("mc", cusps[9])
    geolat = float(r["datos"].get("lat", 0.0))
    r["datos"].setdefault("nombre", "")
    r["datos"].setdefault("sexo", "")
    for p in r["posiciones"]:
        _completar_posicion(p, float(s["armc"]), geolat, float(s["eps"]), cusps)
    for p in r["partes"]:
        p.setdefault("parte", p.get("token", ""))
        _completar_posicion(p, float(s["armc"]), geolat, float(s["eps"]), cusps)
    if s.get("diurno") is None:
        sol = next((x for x in r["posiciones"] if x.get("factor") == "Sol"), None)
        s["diurno"] = bool(7 <= sol["casa_domitud"] <= 12) if sol and sol.get("casa_domitud") else True
    s["diurno"] = bool(s["diurno"])
    for clave in ("armc", "eps", "asc", "mc"):
        s[clave] = float(s[clave])
    return r


def normalizar_carta(cruda):
    """Acepta una carta en formato compacto o volcado y devuelve el interno.

    La función es idempotente: normalizar una carta ya normalizada la devuelve
    equivalente.
    """
    if not isinstance(cruda, dict):
        raise TypeError("la carta debe ser un diccionario")
    if "resumen" in cruda and "posiciones" in cruda:
        return _normalizar_legado(cruda)
    return _normalizar_compacta(cruda)

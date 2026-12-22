# -*- coding: utf-8 -*-
"""Duración de la vida (Aben Ragel, Libro VI): alcocoden y divisores de arco.

Primitivas del lenguaje: ``ARCOASPECTO``, ``TERMREG``, ``TERMINI``, ``TERMFIN``,
``ALCOCODEN``, ``ALCO_PTS``, ``ALCO_ANIOS`` y ``DIVISORES``.
"""

from .carta import a360

ANIOS_MAYORES = {"Sol": 120, "Luna": 108, "Mercurio": 76, "Venus": 82,
                 "Marte": 66, "Jupiter": 79, "Saturno": 57}

MALEFICOS = ("Marte", "Saturno")
ASPECTOS_DESTRUCTIVOS = (0.0, 90.0, 180.0)
TABLA_ASPECTOS = (0.0, 60.0, 90.0, 120.0, 180.0)

REGENTES = ["Marte", "Venus", "Mercurio", "Luna", "Sol", "Mercurio",
            "Venus", "Marte", "Jupiter", "Saturno", "Saturno", "Jupiter"]
EXALTACIONES = {0: "Sol", 1: "Luna", 3: "Jupiter", 5: "Mercurio",
                6: "Saturno", 9: "Marte", 11: "Venus"}
# Triplicidades por secta (agua-noche = Luna, como en la app)
TRIPLICIDADES = {0: ("Sol", "Jupiter"), 1: ("Venus", "Luna"),
                 2: ("Saturno", "Mercurio"), 3: ("Marte", "Luna")}
ELEMENTO = [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3]  # fuego, tierra, aire, agua
CICLO_DECANOS = ["Marte", "Sol", "Venus", "Mercurio", "Luna", "Saturno", "Jupiter"]
SIGNOS = ["Aries", "Tauro", "Geminis", "Cancer", "Leo", "Virgo",
          "Libra", "Escorpio", "Sagitario", "Capricornio", "Acuario", "Piscis"]
CLASICOS = ("Sol", "Luna", "Mercurio", "Venus", "Marte", "Jupiter", "Saturno")


def signo_idx(lon):
    return int(a360(lon) // 30) % 12


def arco_a_aspecto(hyleg_lon, planeta_lon, aspectos=ASPECTOS_DESTRUCTIVOS):
    """Menor arco positivo (grados; 1 grado = 1 año) hasta el próximo aspecto destructivo."""
    mejor = 1e9
    for ang in aspectos:
        for s in (1.0, -1.0):
            t = (planeta_lon + s * ang - hyleg_lon) % 360.0
            if t <= 0.001:
                t = 360.0
            if t < mejor:
                mejor = t
    return mejor


def planeta_del_termino(lon, recursos):
    return recursos.termino_de(lon)[0]


def bordes_del_termino(lon, recursos):
    _, ini, fin = recursos.termino_de(lon)
    return ini, fin


def alcocoden(hyleg_lon, planetas, diurno, recursos):
    """El dador de años: planeta con más dignidades sobre el grado del hileg.

    ``planetas``: nombres presentes en la carta. ``diurno``: bool.
    Devuelve ``{"nombre", "pts", "anios"}`` (nombre None si no hay).
    """
    s = signo_idx(hyleg_lon)
    dec = min(2, int((a360(hyleg_lon) % 30.0) // 10))
    presentes = set(planetas)
    pts = {}

    def sumar(nombre, p):
        if nombre and nombre in presentes:
            pts[nombre] = pts.get(nombre, 0) + p

    sumar(REGENTES[s], 5)
    sumar(EXALTACIONES.get(s), 4)
    sumar(planeta_del_termino(hyleg_lon, recursos), 3)
    sumar(TRIPLICIDADES[ELEMENTO[s]][0 if diurno else 1], 2)
    sumar(CICLO_DECANOS[(s * 3 + dec) % 7], 1)
    mejor = None
    for nombre, p in pts.items():
        if mejor is None or p > mejor[1]:
            mejor = (nombre, p)
    if mejor is None:
        return {"nombre": None, "pts": 0, "anios": None}
    return {"nombre": mejor[0], "pts": mejor[1],
            "anios": ANIOS_MAYORES.get(mejor[0])}


def _dist_a_rango(p_lon, a, b):
    """'cuerpo' si el planeta cae en [a,b]; 'rayos' si aspecta a <=3 grados; o None."""
    span = (b - a) % 360.0 or 360.0
    if ((p_lon - a) % 360.0) < span:
        return "cuerpo"
    mejor = 1e9
    for extremo in (a, b):
        for A in TABLA_ASPECTOS:
            d = abs((p_lon - extremo) % 360.0 - A)
            if d < mejor:
                mejor = d
    return "rayos" if mejor <= 3.0 else None


def divisores_de_arco(hyleg_lon, arco_anios, planetas, recursos):
    """Secciones de términos entre el hileg y el anareta (``planetas``: dict lon)."""
    secciones = []
    desde = 0.0
    guard = 0
    while desde < arco_anios - 1e-9 and guard < 240:
        lon_act = a360(hyleg_lon + desde)
        s = signo_idx(lon_act)
        grado = lon_act - s * 30.0
        plan, ini, fin = recursos.termino_de(lon_act)
        hasta = min(desde + (fin - grado), arco_anios)
        lon_b = a360(lon_act + (hasta - desde))
        participantes = []
        for nombre, plon in planetas.items():
            if nombre == plan:
                continue
            r = _dist_a_rango(plon, lon_act, lon_b)
            if r:
                participantes.append("%s (%s)" % (nombre, r))
        secciones.append({"planeta": plan, "signo": SIGNOS[s],
                          "desde": desde, "hasta": hasta,
                          "participantes": participantes})
        desde = hasta
        guard += 1
    return secciones


def planetas_de_carta(r):
    """``{nombre: longitud}`` de los clásicos + el Nodo (como en el test de referencia)."""
    d = {}
    for q in r["posiciones"]:
        if q["factor"] in CLASICOS or q["factor"] == "Nodo":
            d[q["factor"]] = q["longitud"]
    return d


def divisores_texto(hyleg_lon, arco_anios, planetas, recursos, maximo=24):
    """Texto multilínea con las secciones ('Jupiter 0.0-0.3 (Tauro) - participa: ...')."""
    secs = divisores_de_arco(hyleg_lon, arco_anios, planetas, recursos)
    lineas = []
    for x in secs[:maximo]:
        l = "%s %.1f-%.1f (%s)" % (x["planeta"], x["desde"], x["hasta"], x["signo"])
        if x["participantes"]:
            l += " - participa: " + ", ".join(x["participantes"])
        lineas.append(l)
    if len(secs) > maximo:
        lineas.append("(y %d tramos mas hasta el anareta)" % (len(secs) - maximo))
    return "\n".join(lineas)


def alcocoden_texto(lon, planetas, diurno, recursos):
    """Resumen legible del alcocoden (para utilidades de quien use la librería)."""
    al = alcocoden(lon, planetas, diurno, recursos)
    ini, fin = bordes_del_termino(lon, recursos)
    s = SIGNOS[signo_idx(lon)]
    if not al["nombre"]:
        return "Sin alcocoden claro entre los planetas."
    return "%s (%d puntos); anos mayores: %s; termino del hileg: %s (%s-%s de %s)" % (
        al["nombre"], al["pts"], al["anios"], planeta_del_termino(lon, recursos),
        ("%g" % ini), ("%g" % fin), s)

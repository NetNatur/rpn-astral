# -*- coding: utf-8 -*-
"""Interprete RPN (v1) para modulos de interpretacion por texto.

La forma del modulo es hermana de XLI y de Armon:

    !dialecto kepler                   <- (opcional) aviso del dialecto del modulo
    $ Titulo del parrafo               <- empieza parrafo (texto libre)
    \' una linea de comentario          <- se ignora
    SOL SIGNO 2 =                      <- lineas de CODIGO (RPN)
    *El Sol en Tauro                   <- rotulo (opcional)
    Texto que se imprime...            <- todo hasta el siguiente $ es el texto

El parrafo se imprime si el ultimo valor que queda en la pila es distinto de 0.
Si un parrafo no lleva codigo, se imprime siempre.

Vocabulario (v1) - ademas del v0:
  - Dignidades de un factor: REGENTE (da el factor regente del signo), DIGNIDAD (neto
    con escala domicilio 5, exaltacion 4, termino 3, triplicidad 2, faz 1),
    DOMICILIO EXALTACION TRIPLICIDAD TERMINO FAZ DETRIMENTO CAIDA (1 o 0).
    El TERMINO es el regular (5.o armonico), como en la vista caldea.
  - Relaciones por posicion: PARALELO CONTRAPARALELO (declinacion, orbe 1 grado),
    ANTISCIA CONTRAANTISCIA (eje solsticial/equinoccial, orbe 1.5), MEDIO (punto medio),
    ELEMENTO (1 fuego .. 4 agua), MODALIDAD (1 cardinal, 2 fijo, 3 comun).
  - Aspectos concretos: CONJUNCION SEMISEXTIL SEXTIL CUADRATURA TRIGONO QUINCUNCIO
    OPOSICION (1 o 0, con los orbes de la casa).
  - Control: IF / ELSE / ENDIF  y   <desde> <hasta> <celda> FOR ... <celda> NEXT.
  - Dialectos: tabla de traduccion por familia (v0, kepler, xli, armon). Un modulo
    puede declararlo con la directiva !dialecto NOMBRE; ejecutar.py acepta --dialecto.
"""

# -*- coding: utf-8 -*-
"""Interprete del lenguaje de modulos *.RPN (emulador de Kepler 4.0).

Uso basico::

    from rpn_astral import ejecutar_modulo, texto_plano
    visibles, errores = ejecutar_modulo(texto_del_modulo, carta, recursos=recursos)
    print(texto_plano(visibles))

La carta es un diccionario JSON (ver docs/carta-json.md); el interprete no
calcula posiciones: las recibe. Un modulo se escribe con la forma del lenguaje:
parrafos que empiezan por $, codigo RPN (pila), rotulo con * y texto.
"""

import math

from .carta import (SIGNOS, ORBES, a360, texto_sg, domitud, casa_de_domitud,
                    casa_por_cuspides, normalizar_carta)
from .errores import ErrorRPN
from . import tablas as _tab
from . import duracion as _dur
from . import jones as _jon

MAX_PASOS = 3000000

COMPARACIONES = {"=": lambda a, b: a == b, "<": lambda a, b: a < b,
                 ">": lambda a, b: a > b, "<=": lambda a, b: a <= b,
                 ">=": lambda a, b: a >= b, "<>": lambda a, b: a != b}

ASPECTOS_ESP = {"CONJUNCION": 0, "SEMISEXTIL": 30, "SEXTIL": 60, "CUADRATURA": 90,
                "TRIGONO": 120, "QUINCUNCIO": 150, "OPOSICION": 180}

# --- Dignidades clasicas ---
REGENTES = ["Marte", "Venus", "Mercurio", "Luna", "Sol", "Mercurio",
            "Venus", "Marte", "Jupiter", "Saturno", "Saturno", "Jupiter"]
VALORES_ARBOL = {"PLUTON": 1, "NEPTUNO": 2, "URANO": 3, "SATURNO": 4, "JUPITER": 5,
                 "MARTE": 6, "SOL": 7, "VENUS": 8, "MERCURIO": 9, "LUNA": 10}
DISPLAY = {"Sol": "Sol", "Luna": "Luna", "Mercurio": "Mercurio", "Venus": "Venus",
           "Marte": "Marte", "Jupiter": "Jupiter", "Saturno": "Saturno", "Urano": "Urano",
           "Neptuno": "Neptuno", "Pluton": "Pluton", "ASC": "Ascend.", "MC": "M. Cielo",
           "DESC": "Descen.", "IC": "F. Cielo"}
_DISPLAY = DISPLAY
DOMICILIOS = {"Sol": [4], "Luna": [3], "Mercurio": [2, 5], "Venus": [1, 6],
              "Marte": [0, 7], "Jupiter": [8, 11], "Saturno": [9, 10]}
EXALTACIONES = {"Sol": 0, "Luna": 1, "Mercurio": 5, "Venus": 11,
                "Marte": 9, "Jupiter": 3, "Saturno": 6}
TRIPLICIDADES = {0: ("Sol", "Jupiter"), 1: ("Venus", "Luna"),
                 2: ("Saturno", "Mercurio"), 3: ("Marte", "Marte")}
ESCALA = {"domicilio": 5.0, "exaltacion": 4.0, "termino": 3.0,
          "triplicidad": 2.0, "faz": 1.0}

# --- Dialectos: tabla de traduccion por familia (token -> token canonico) ---
# kepler: solo los inequivocos del corpus (KE4\*.RPN). Por identificar quedan:
#   P1 P2 A3 BUSCAR FLIPN PHS VARS SELECT N1 MA BA F_BOSON LISTA RP RN DATOS SMCU SQCU...
# xli: esqueleto (se completara con el manual XLI de PCA y el 'patron de oro' de Argus).
DIALECTOS = {
    "v0": {},
    "kepler": {
        "SEXT": "SEXTIL", "CUAD": "CUADRATURA", "TRIG": "TRIGONO",
        "OPOS": "OPOSICION", "QUIN": "QUINCUNCIO", "SMSX": "SEMISEXTIL",
        "ZERO": "0", "PHS": "CASA",
    },
    "xli": {},
    "armon": {},
}


class Pila:
    def __init__(self):
        self.v = []

    def push(self, x):
        self.v.append(x)

    def pop(self):
        if not self.v:
            raise ErrorRPN("la pila esta vacia")
        return self.v.pop()

    def arriba(self):
        return self.v[-1] if self.v else None

    def vacia(self):
        return not self.v


class VarRef:
    """Referencia a una variable con nombre (declarada con \\VARS)."""

    __slots__ = ("ctx", "nombre")

    def __init__(self, ctx, nombre):
        self.ctx = ctx
        self.nombre = nombre

    @property
    def valor(self):
        return self.ctx.vars.get(self.nombre, 0.0)


class Contexto:
    """Los datos de la carta, listos para el lenguaje.

    Puede llevar DOS cartas (para sinastría / revolución solar): los tokens `1:` y `2:`
    eligen cuál está activa (por defecto la primera)."""

    def __init__(self, r, r2=None, recursos=None):
        self.datos = [r, r2] if r2 is not None else [r]
        self.carta = 0
        self.recursos = recursos if recursos is not None else _tab.Recursos()
        self.vars = {}
        self.factores = self._montar_factores(r)
        self.factores2 = self._montar_factores(r2) if r2 is not None else None
        self.memoria = {}

    def _montar_factores(self, r):
        factores = {}
        for f in r["posiciones"]:
            factores[f["factor"].upper()] = dict(f)
        for p in r["partes"]:
            tok = p.get("token")
            if tok:
                factores[tok] = {
                    "factor": tok, "longitud": p["longitud"], "posicion": p["posicion"],
                    "signo": p["signo"], "casa_domitud": p["casa_domitud"],
                    "casa_cuspides": p["casa_cuspides"], "latitud": 0.0,
                    "declinacion": p["declinacion"], "velocidad": 0.0, "sentido": "D",
                }
        s = r["resumen"]
        cuspides = [c["longitud"] for c in r["casas"]]
        for tok, lon in (("ASC", s["asc"]), ("MC", s["mc"]),
                         ("DESC", a360(s["asc"] + 180.0)),
                         ("IC", a360(s["mc"] + 180.0))):
            dom = domitud(s["armc"], r["datos"]["lat"], s["eps"], lon, 0.0)
            factores[tok] = {
                "factor": tok, "longitud": lon, "posicion": texto_sg(lon),
                "signo": SIGNOS[int(lon // 30)], "casa_domitud":
                    casa_de_domitud(dom) if dom is not None else None,
                "casa_cuspides": casa_por_cuspides(lon, cuspides),
                "latitud": 0.0, "declinacion": None, "velocidad": 0.0, "sentido": "D",
            }
        return factores

    @property
    def activo(self):
        """La carta activa (1: o 2:)."""
        return self.datos[self.carta]

    def fact(self, nombre):
        """Factor de la carta activa (o None)."""
        tabla = self.factores if self.carta == 0 else self.factores2
        return tabla.get(nombre) if tabla else None


def _aspecto(a, b):
    dif = (b - a) % 360.0
    if dif > 180.0:
        dif = 360.0 - dif
    for ang, orb in ORBES.items():
        if abs(dif - ang) <= orb:
            return ang
    return 0


def _es_numero(t):
    try:
        float(t)
        return True
    except ValueError:
        return False


def _v(x):
    if isinstance(x, VarRef):
        return x.valor
    return x if isinstance(x, (int, float)) else 1.0


def _fmt_var(v):
    """Formato de un valor para la interpolacion @nombre."""
    if isinstance(v, dict):
        return str(v.get("factor", "?"))
    if isinstance(v, str):
        return v
    if isinstance(v, VarRef):
        v = v.valor
    try:
        x = float(v)
    except Exception:
        return str(v)
    if abs(x - round(x)) < 1e-9:
        return "%d" % round(x)
    return ("%.2f" % x).rstrip("0").rstrip(".")


def _interpolar(texto, ctx):
    """Sustituye @nombre por el valor de la variable (en texto y rotulos)."""
    import re as _re

    def _cambio(m):
        nom = m.group(1).lower()
        if nom in ctx.vars:
            return _fmt_var(ctx.vars[nom])
        return m.group(0)

    return _re.sub(r"@([A-Za-z_][A-Za-z0-9_]*)", _cambio, texto)


def leer_vars(texto):
    """Los nombres declarados con \\VARS en el preambulo."""
    nombres = []
    for linea in texto.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        s = linea.strip()
        if s.startswith("$"):
            break
        if s.upper().startswith("\\VARS"):
            nombres += s[5:].split()
    return [n.lower() for n in nombres]


def _lon(x):
    if isinstance(x, dict):
        return x["longitud"]
    return float(x)


def _dec(x):
    if isinstance(x, dict):
        d = x.get("declinacion")
        return float(d) if d is not None else 999.0
    return float(x)


def _campo(op, f):
    if not isinstance(f, dict):
        raise ErrorRPN("%s necesita un factor (no un numero)" % op)
    if op == "SIGNO":
        return float(int(f["longitud"] // 30) + 1)
    if op == "GRADO":
        return f["longitud"] % 30.0
    if op == "LON":
        return f["longitud"]
    if op == "CASA":
        return float(f["casa_domitud"] or 0)
    if op == "CASAC":
        return float(f["casa_cuspides"] or 0)
    if op == "LAT":
        return float(f.get("latitud") or 0.0)
    if op == "DECL":
        return float(f.get("declinacion") or 0.0)
    if op == "VEL":
        return float(f.get("velocidad") or 0.0)
    if op == "RETRO":
        return 1.0 if f.get("sentido") == "R" else 0.0
    raise ErrorRPN("campo desconocido %s" % op)


def _signo_idx(f):
    if not isinstance(f, dict):
        raise ErrorRPN("aqui hace falta un factor (no un numero)")
    return int(f["longitud"] // 30)


def _nombre(f):
    return f.get("factor") if isinstance(f, dict) else None


def _es_dignidad(planeta, tipo, f, diurno):
    """1.0/0.0: si el planeta es regente de la dignidad 'tipo' en ese punto."""
    sig = _signo_idx(f)
    if tipo == "domicilio":
        return 1.0 if sig in DOMICILIOS.get(planeta, []) else 0.0
    if tipo == "exaltacion":
        return 1.0 if EXALTACIONES.get(planeta) == sig else 0.0
    if tipo == "detrimento":
        return 1.0 if sig in [((d + 6) % 12) for d in DOMICILIOS.get(planeta, [])] else 0.0
    if tipo == "caida":
        return 1.0 if (EXALTACIONES.get(planeta) is not None
                       and (EXALTACIONES[planeta] + 6) % 12 == sig) else 0.0
    if tipo == "triplicidad":
        pareja = TRIPLICIDADES[sig % 4]
        return 1.0 if pareja[0 if diurno else 1] == planeta else 0.0
    if tipo == "termino":
        return 1.0 if _tab.termino_regular(f["longitud"])[0] == planeta else 0.0
    if tipo == "faz":
        return 1.0 if _tab.decanato_de(f["longitud"])[0] == planeta else 0.0
    raise ErrorRPN("dignidad desconocida %s" % tipo)


def _ejecutar_token(tok, pila, ctx, dialecto):
    arriba = tok.upper() if not _es_numero(tok) else tok
    if _es_numero(arriba):
        pila.push(float(arriba))
        return
    if tok == "1:":
        ctx.carta = 0
        return
    if tok == "2:":
        if len(ctx.datos) < 2:
            raise ErrorRPN("2: sin segunda carta cargada")
        ctx.carta = 1
        return
    f_act = ctx.fact(arriba)
    if f_act is not None:
        pila.push(f_act)
        return
    if arriba.lower() in ctx.vars:
        pila.push(VarRef(ctx, arriba.lower()))
        return
    if arriba == "DUP":
        x = pila.pop()
        pila.push(x)
        pila.push(x)
    elif arriba == "POP":
        pila.pop()
    elif arriba == "SWAP":
        b = pila.pop()
        a = pila.pop()
        pila.push(b)
        pila.push(a)
    elif arriba == "STO":
        celda = pila.pop()
        if isinstance(celda, VarRef):
            ctx.vars[celda.nombre] = pila.pop()
        else:
            ctx.memoria[int(celda)] = pila.pop()
    elif arriba == "RCL":
        celda = pila.pop()
        if isinstance(celda, VarRef):
            pila.push(celda.valor)
        else:
            pila.push(ctx.memoria.get(int(celda), 0.0))
    elif arriba in ("+", "-", "*", "/"):
        b = float(_v(pila.pop()))
        a = float(_v(pila.pop()))
        pila.push({"+": a + b, "-": a - b, "*": a * b,
                   "/": (a / b if b else 0.0)}[arriba])
    elif arriba == "MOD":
        b = float(_v(pila.pop()))
        a = float(_v(pila.pop()))
        pila.push(a % b if b else 0.0)
    elif arriba == "FLOOR":
        import math as _math
        pila.push(float(_math.floor(float(_v(pila.pop())))))
    elif arriba == "ARCSEG":
        b = _lon(pila.pop())
        a = _lon(pila.pop())
        pila.push(float(int(((b - a) % 360.0) * 3600.0 + 0.5)))
    elif arriba == "ARBOL":
        f = pila.pop()
        nombre = (_nombre(f) or "").upper()
        if nombre not in VALORES_ARBOL:
            raise ErrorRPN("ARBOL: el factor no esta en el Arbol: %r" % nombre)
        pila.push(float(VALORES_ARBOL[nombre]))
    elif arriba == "MEJ":
        lons = []
        for nombre in ("Sol", "Luna", "Mercurio", "Venus", "Marte", "Jupiter",
                       "Saturno", "Urano", "Neptuno", "Pluton"):
            f = ctx.fact(nombre.upper())
            if f is None:
                raise ErrorRPN("MEJ: falta el factor %s" % nombre)
            lons.append(f["longitud"])
        pila.push(float(_jon.modelo_jones(lons)))
    elif arriba == "ASPEN":
        # Aspecto entre los dos puntos (de cartas distintas) al estilo SINASTRA/PAAREJA:
        #   P Q modo ASPEN  -> 1 si hay aspecto del conjunto `modo`; fija p1/a3/p2.
        # Orbes calibrados 9/10-oct-2026 (A&P + M&C): conj/opos 12, trig 8, cuad 6, sext 4.
        modo = int(_v(pila.pop()))
        q = pila.pop()
        p = pila.pop()
        dif = abs(_lon(p) - _lon(q)) % 360.0
        if dif > 180.0:
            dif = 360.0 - dif
        conjuntos = {
            1: ((0.0, "CONJ", 12.0), (120.0, "TRIG", 8.0), (60.0, "SEXT", 4.0)),
            2: ((120.0, "TRIG", 8.0), (60.0, "SEXT", 4.0)),
            3: ((90.0, "CUAD", 6.0), (180.0, "OPOS", 12.0)),
            4: ((0.0, "CONJ", 12.0), (90.0, "CUAD", 6.0), (180.0, "OPOS", 12.0)),
            5: ((120.0, "TRIG", 8.0), (60.0, "SEXT", 4.0)),   # (sext,trig)
            6: ((0.0, "CONJ", 12.0),),                          # conj =
            7: ((180.0, "OPOS", 12.0),),                        # opos =
            8: ((90.0, "CUAD", 6.0),),                          # cuad =
            9: ((90.0, "CUAD", 7.5), (180.0, "OPOS", 12.0)),   # MA con cuad 7.5 (T_INDIVI)
            10: ((0.0, "CONJ", 12.0), (90.0, "CUAD", 7.5), (180.0, "OPOS", 12.0)),
            11: ((90.0, "CUAD", 7.5),),                         # cuad = con cuad 7.5 (T_INDIVI)
        }
        hallado = None
        for ang, nombre, lim in conjuntos.get(modo, ()):
            if abs(dif - ang) <= lim:
                hallado = nombre
                break
        if hallado:
            ctx.vars["p1"] = _DISPLAY.get(_nombre(p), _nombre(p))
            ctx.vars["p2"] = _DISPLAY.get(_nombre(q), _nombre(q))
            ctx.vars["a3"] = hallado
            pila.push(1.0)
        else:
            pila.push(0.0)
    elif arriba in ("NOM1", "NOM2"):
        idx = 0 if arriba == "NOM1" else 1
        if idx >= len(ctx.datos):
            raise ErrorRPN("%s: sin segunda carta cargada" % arriba)
        nom = (ctx.datos[idx]["datos"].get("nombre") or "").strip()
        pila.push(nom.split()[0] if nom else ("uno" if idx == 0 else "dos"))
    elif arriba == "CASARET":
        # Casa con el retraso del curso (-5 grados; los puntos se adelantan 5):
        # validado en los cuadrantes de T_PAREJA/T_INDIVI.
        f = pila.pop()
        cuspides = [c["longitud"] for c in ctx.activo["casas"]]
        pila.push(float(casa_por_cuspides(_lon(f) + 5.0, cuspides)))
    elif arriba == "DECL":
        f = pila.pop()
        if not isinstance(f, dict) or f.get("declinacion") is None:
            raise ErrorRPN("DECL: el factor no tiene declinacion")
        pila.push(float(f["declinacion"]))
    elif arriba == "SEXOV":
        s = (ctx.datos[0]["datos"].get("sexo") or "").strip().upper()
        if s.startswith("V"):
            pila.push(1.0)
        elif s.startswith("H") or s.startswith("M"):
            pila.push(0.0)
        else:
            raise ErrorRPN("SEXOV: la carta no tiene sexo (campo 'sexo': V/H)")
    elif arriba == "WSEL":
        # w1 w2 flag WSEL -> w1 si flag, w2 si no (pares [varon, mujer])
        flag = _v(pila.pop())
        w2 = _v(pila.pop())
        w1 = _v(pila.pop())
        pila.push(float(w1 if flag else w2))
    elif arriba in ("EN1", "EN2"):
        # F EN1 / F EN2: el mismo factor (por nombre) en la carta 1 o 2
        f = pila.pop()
        nombre = (_nombre(f) or "").upper()
        idx = 0 if arriba == "EN1" else 1
        if idx >= len(ctx.datos):
            raise ErrorRPN("%s: sin segunda carta" % arriba)
        tabla = ctx.factores if idx == 0 else ctx.factores2
        f2 = tabla.get(nombre) if tabla else None
        if f2 is None:
            raise ErrorRPN("%s: no encuentro %s en la carta %d" % (arriba, nombre, idx + 1))
        pila.push(f2)
    elif arriba == "CASADOM5":
        # F CASADOM5: casa por domitud con el retraso de 5 (regla de casa 7 de T_INDIVI)
        f = pila.pop()
        r = ctx.activo
        dom = domitud(r["resumen"]["armc"], r["datos"]["lat"], r["resumen"]["eps"],
                            _lon(f), 0.0)
        if dom is None:
            raise ErrorRPN("CASADOM5: domitud no definida (punto circumpolar)")
        pila.push(float(casa_de_domitud(a360(dom - 5.0))))
    elif arriba in ("CASADOM1", "CASADOM2"):
        # X CASADOM1/2: casa por domitud (sin declinacion) con los parametros de la carta 1/2
        x = pila.pop()
        r = ctx.datos[0 if arriba == "CASADOM1" else 1]
        dom = domitud(r["resumen"]["armc"], r["datos"]["lat"], r["resumen"]["eps"],
                            _lon(x), 0.0)
        if dom is None:
            raise ErrorRPN("%s: domitud no definida (punto circumpolar)" % arriba)
        pila.push(float(casa_de_domitud(dom)))
    elif arriba == "SUSTITUYE":
        # Sustituye &1/&2 en la frase cargada por los nombres (FLIPN voltea).
        frase = ctx.vars.get("frase") or ""
        n1 = ctx.vars.get("n1") or "uno"
        n2 = ctx.vars.get("n2") or "dos"
        a, b = (n2, n1) if _v(ctx.vars.get("flipn") or 0) else (n1, n2)
        ctx.vars["frase"] = frase.replace("&1", str(a)).replace("&2", str(b))
    elif arriba == "ABS":
        pila.push(abs(float(_v(pila.pop()))))
    elif arriba == "NEG":
        pila.push(-float(_v(pila.pop())))
    elif arriba in COMPARACIONES:
        b = pila.pop()
        a = pila.pop()
        pila.push(1.0 if COMPARACIONES[arriba](_v(a), _v(b)) else 0.0)
    elif arriba == "AND":
        b = _v(pila.pop())
        a = _v(pila.pop())
        pila.push(1.0 if (a and b) else 0.0)
    elif arriba == "OR":
        b = _v(pila.pop())
        a = _v(pila.pop())
        pila.push(1.0 if (a or b) else 0.0)
    elif arriba == "NOT":
        pila.push(0.0 if _v(pila.pop()) else 1.0)
    elif arriba in ("SIGNO", "GRADO", "LON", "CASA", "CASAC", "LAT", "DECL",
                    "VEL", "RETRO"):
        pila.push(_campo(arriba, pila.pop()))
    elif arriba == "ASPECTO":
        b = _lon(pila.pop())
        a = _lon(pila.pop())
        pila.push(float(_aspecto(a, b)))
    elif arriba == "DIST":
        b = _lon(pila.pop())
        a = _lon(pila.pop())
        d = abs(b - a) % 360.0
        pila.push(d if d <= 180.0 else 360.0 - d)
    elif arriba == "DIURNO":
        pila.push(1.0 if ctx.activo["resumen"]["diurno"] else 0.0)
    elif arriba == "REGENTE":
        f = pila.pop()
        if isinstance(f, dict):
            sig = _signo_idx(f)
        else:
            sig = int(a360(float(f)) // 30) % 12
        reg = REGENTES[sig].upper()
        f_reg = ctx.fact(reg)
        if f_reg is None:
            raise ErrorRPN("el regente %s no esta entre los factores" % reg)
        pila.push(f_reg)
    elif arriba in ("DOMICILIO", "EXALTACION", "TRIPLICIDAD", "TERMINO", "FAZ",
                    "DETRIMENTO", "CAIDA"):
        f = pila.pop()
        diurno = bool(ctx.activo["resumen"]["diurno"])
        pila.push(_es_dignidad(_nombre(f), arriba.lower(), f, diurno))
    elif arriba == "DIGNIDAD":
        f = pila.pop()
        diurno = bool(ctx.activo["resumen"]["diurno"])
        neto = 0.0
        for tipo, peso in ESCALA.items():
            if _es_dignidad(_nombre(f), tipo, f, diurno):
                neto += peso
        for tipo, peso in (("detrimento", 5.0), ("caida", 4.0)):
            if _es_dignidad(_nombre(f), tipo, f, diurno):
                neto -= peso
        pila.push(neto)
    elif arriba in ("PARALELO", "CONTRAPARALELO"):
        b = _dec(pila.pop())
        a = _dec(pila.pop())
        if arriba == "PARALELO":
            dentro = abs(a - b) <= 1.0
        else:
            dentro = abs(a + b) <= 1.0
        pila.push(1.0 if dentro else 0.0)
    elif arriba in ("ANTISCIA", "CONTRAANTISCIA"):
        b = _lon(pila.pop())
        a = _lon(pila.pop())
        if arriba == "ANTISCIA":
            dif = abs(((a + b) - 180.0) % 360.0)
        else:
            # contra-antiscia: reflexion sobre el eje equinoccial: lambda1 + lambda2 = 0
            dif = abs((a + b) % 360.0)
        if dif > 180.0:
            dif = 360.0 - dif
        pila.push(1.0 if dif <= 1.5 else 0.0)
    elif arriba == "MEDIO":
        b = _lon(pila.pop())
        a = _lon(pila.pop())
        m = ((a + b) / 2.0) % 360.0
        if abs(((b - a) % 360.0)) > 180.0:
            m = (m + 180.0) % 360.0
        pila.push(m)
    elif arriba == "ELEMENTO":
        pila.push(float(_signo_idx(pila.pop()) % 4 + 1))
    elif arriba == "MODALIDAD":
        pila.push(float(_signo_idx(pila.pop()) % 3 + 1))
    elif arriba == "LIBRE":
        f = pila.pop()
        if not isinstance(f, dict):
            raise ErrorRPN("LIBRE necesita un factor")
        nombre = f["factor"]
        rigen = ["Marte", "Venus", "Mercurio", "Luna", "Sol", "Mercurio",
                 "Venus", "Marte", "Jupiter", "Saturno", "Saturno", "Jupiter"]
        rigen2 = ["Marte", "Venus", "Mercurio", "Luna", "Sol", "Mercurio",
                  "Venus", "Pluton", "Jupiter", "Saturno", "Urano", "Neptuno"]
        otros = [q for q in ctx.activo["posiciones"]
                 if q["factor"] in ("Sol", "Luna", "Mercurio", "Venus", "Marte",
                                    "Jupiter", "Saturno", "Urano", "Neptuno", "Pluton")
                 and q["factor"] != nombre]
        rige = False
        for i in range(12):
            if rigen[i] == nombre or rigen2[i] == nombre:
                if any(int(q["longitud"] // 30) == i for q in otros):
                    rige = True
                    break
        pila.push(0.0 if rige else 1.0)
    elif arriba == "ENCUADRE":
        f = pila.pop()
        if not isinstance(f, dict):
            raise ErrorRPN("ENCUADRE necesita un factor")
        planetas = [q for q in ctx.activo["posiciones"]
                    if q["factor"] in ("Sol", "Luna", "Mercurio", "Venus", "Marte",
                                       "Jupiter", "Saturno", "Urano", "Neptuno", "Pluton")
                    and q["factor"] != f.get("factor")]
        if not planetas:
            raise ErrorRPN("ENCUADRE sin planetas")
        lon = f["longitud"]
        post = min(planetas, key=lambda q: (q["longitud"] - lon) % 360.0)
        ant = max(planetas, key=lambda q: (q["longitud"] - lon) % 360.0)
        pila.push(ant)
        pila.push(post)
    elif arriba in ASPECTOS_ESP:
        ang = ASPECTOS_ESP[arriba]
        b = _lon(pila.pop())
        a = _lon(pila.pop())
        dif = abs(b - a) % 360.0
        if dif > 180.0:
            dif = 360.0 - dif
        pila.push(1.0 if abs(dif - ang) <= ORBES.get(ang, 3.0) else 0.0)
    elif arriba == "ASPCONOP":
        # conjuncion u oposicion (con los orbes del sistema)
        b = _lon(pila.pop())
        a = _lon(pila.pop())
        dif = abs(b - a) % 360.0
        if dif > 180.0:
            dif = 360.0 - dif
        pila.push(1.0 if (dif <= 8.0 or dif >= 172.0) else 0.0)
    elif arriba == "ASPMAYOR":
        # aspectos mayores (conj/sextil/cuadratura/trigono/oposicion; orbes del sistema)
        b = _lon(pila.pop())
        a = _lon(pila.pop())
        dif = abs(b - a) % 360.0
        if dif > 180.0:
            dif = 360.0 - dif
        ok = (dif <= 8.0 or abs(dif - 60.0) <= 5.0 or abs(dif - 90.0) <= 6.0
              or abs(dif - 120.0) <= 6.0 or dif >= 172.0)
        pila.push(1.0 if ok else 0.0)
    elif arriba in ("ESTRUC3", "ESTRUC4", "ESTRUC5", "ESTRUC6"):
        # busca estructuras de aspectacion entre los 10 planetas:
        #   <ang12> <ang13> ... <ang(n-1)n> ESTRUCn  ->  [lista de estructuras, n]
        import itertools as _it
        nparts = int(arriba[-1])
        pares = []
        for _ in range(nparts * (nparts - 1) // 2):
            pares.append(float(_v(pila.pop())))
        pares.reverse()
        orden10 = []
        for _n in ("Sol", "Luna", "Mercurio", "Venus", "Marte", "Jupiter",
                   "Saturno", "Urano", "Neptuno", "Pluton"):
            for _p in ctx.activo["posiciones"]:
                if _p["factor"] == _n:
                    orden10.append(_p)
                    break
        lons = [p["longitud"] for p in orden10]
        tol = 10.0
        hallados = []
        for comb in _it.combinations(range(len(orden10)), nparts):
            vale = False
            for perm in _it.permutations(comb):
                bien = True
                k = 0
                for x in range(nparts):
                    for y in range(x + 1, nparts):
                        d = abs(lons[perm[x]] - lons[perm[y]]) % 360.0
                        if d > 180.0:
                            d = 360.0 - d
                        if abs(d - pares[k]) > tol:
                            bien = False
                            break
                        k += 1
                    if not bien:
                        break
                if bien:
                    vale = True
                    break
            if vale:
                hallados.append(" -- ".join(orden10[c]["factor"] for c in comb))
        pila.push("\n".join(hallados))
        pila.push(float(len(hallados)))
    elif arriba == "MIN":
        b = float(_v(pila.pop()))
        a = float(_v(pila.pop()))
        pila.push(min(a, b))
    elif arriba == "MAX":
        b = float(_v(pila.pop()))
        a = float(_v(pila.pop()))
        pila.push(max(a, b))
    elif arriba == "CUSPIDE":
        n = int(_v(pila.pop()))
        pila.push(float(ctx.activo["casas"][(n - 1) % 12]["longitud"]))
    elif arriba == "LONTXT":
        pila.push(texto_sg(_lon(pila.pop())))
    elif arriba == "SIGNOTXT":
        k = a360(_lon(pila.pop()))
        pila.push(SIGNOS[int(k // 30) % 12])
    elif arriba == "DECANO":
        pila.push(ctx.recursos.decano(_lon(pila.pop())))
    elif arriba == "N_DECANO":
        pila.push(float(ctx.recursos.num_decanato(_lon(pila.pop()))))
    elif arriba == "REG_DECANO":
        pila.push(ctx.recursos.regente_decano(_lon(pila.pop())))
    elif arriba == "GENIO":
        pila.push(ctx.recursos.genio_par(_lon(pila.pop())))
    elif arriba == "N_GENIO":
        pila.push(float(ctx.recursos.num_genio(_lon(pila.pop()))))
    elif arriba == "REG_PAR":
        pila.push(ctx.recursos.regente_par(_lon(pila.pop())))
    elif arriba == "FAZPAR":
        pila.push(ctx.recursos.faz_decano(_lon(pila.pop())))
    elif arriba == "FAZ_GRADO":
        pila.push(ctx.recursos.faz_grado(_lon(pila.pop())))
    elif arriba == "ESTACION":
        pila.push(ctx.recursos.estacion(_lon(pila.pop())))
    elif arriba == "TERMSID":
        pila.push(ctx.recursos.termino_sideral(_lon(pila.pop())))
    elif arriba == "N_GENIO72":
        pila.push(float(_tab.num_genio72(_lon(pila.pop()))))
    elif arriba == "GENIO72":
        pila.push(ctx.recursos.genio72(_lon(pila.pop())))
    elif arriba == "META_GENIO72":
        pila.push(ctx.recursos.meta_genio72(_lon(pila.pop())))
    elif arriba == "ARCOASPECTO":
        b = _lon(pila.pop())
        a = _lon(pila.pop())
        mejor = 1e9
        for ang in (0.0, 90.0, 180.0):
            for s in (1.0, -1.0):
                t = (b + s * ang - a) % 360.0
                if t <= 0.001:
                    t = 360.0
                if t < mejor:
                    mejor = t
        pila.push(mejor)
    elif arriba == "TERMREG":
        pila.push(_dur.planeta_del_termino(_lon(pila.pop()), ctx.recursos))
    elif arriba == "TERMINI":
        pila.push(float(_dur.bordes_del_termino(_lon(pila.pop()), ctx.recursos)[0]))
    elif arriba == "TERMFIN":
        pila.push(float(_dur.bordes_del_termino(_lon(pila.pop()), ctx.recursos)[1]))
    elif arriba == "ALCOCODEN":
        al = _dur.alcocoden(_lon(pila.pop()), list(_dur.planetas_de_carta(ctx.activo)),
                            bool(ctx.activo["resumen"]["diurno"]), ctx.recursos)
        pila.push(al["nombre"] or "Sin alcocoden")
    elif arriba == "ALCO_PTS":
        al = _dur.alcocoden(_lon(pila.pop()), list(_dur.planetas_de_carta(ctx.activo)),
                            bool(ctx.activo["resumen"]["diurno"]), ctx.recursos)
        pila.push(float(al["pts"]))
    elif arriba == "ALCO_ANIOS":
        al = _dur.alcocoden(_lon(pila.pop()), list(_dur.planetas_de_carta(ctx.activo)),
                            bool(ctx.activo["resumen"]["diurno"]), ctx.recursos)
        pila.push(float(al["anios"] or 0))
    elif arriba == "DIVISORES":
        arco = float(_v(pila.pop()))
        lon = _lon(pila.pop())
        pila.push(_dur.divisores_texto(lon, arco, _dur.planetas_de_carta(ctx.activo), ctx.recursos))
    else:
        extra = " (dialecto %s: token sin traducir)" % dialecto if dialecto != "v0" else ""
        raise ErrorRPN("no conozco el token '%s'%s" % (tok, extra))


def _traducir(tok, tabla):
    """Traduce un token por la tabla del dialecto. Devuelve la lista de tokens."""
    v = tabla.get(tok.upper())
    if v is None:
        return [tok]
    if isinstance(v, str):
        return v.split() if v.strip() else []
    return list(v)


def _control(expandido):
    if len(expandido) == 1 and expandido[0] in ("IF", "ELSE", "ENDIF", "FOR", "NEXT"):
        return expandido[0]
    return None


def _buscar(tokens, i, tabla, objetivo):
    """Busca desde i+1 (exclusive) el ELSE o ENDIF de nivel 0 (objetivo 'else' o 'endif')."""
    nivel = 0
    j = i + 1
    while j < len(tokens):
        c = _control(_traducir(tokens[j][0], tabla))
        if c == "IF":
            nivel += 1
        elif c == "ENDIF":
            if nivel == 0:
                return j
            nivel -= 1
        elif c == "ELSE" and nivel == 0:
            if objetivo == "else":
                return j
            return j  # el ENDIF vendra despues de este ELSE: para IF-falso queremos +1
        j += 1
    raise ErrorRPN("hay un IF sin su ENDIF")


def ejecutar_tokens(tokens, pila, ctx, dialecto="v0"):
    """Motor: ejecuta una lista de tokens (tok, num) con saltos y bucles."""
    tabla = DIALECTOS.get(dialecto, {})
    bucles = []  # (celda, hasta, indice de reinicio)
    i = 0
    n = len(tokens)
    while i < n:
        ctx.pasos = getattr(ctx, "pasos", 0) + 1
        if ctx.pasos > MAX_PASOS:
            raise ErrorRPN("modulo detenido: limite de ejecucion superado (posible bucle infinito)")
        tok0, num = tokens[i]
        expandido = _traducir(tok0, tabla)
        ctl = _control(expandido)
        try:
            if ctl == "IF":
                cond = _v(pila.pop())
                if not cond:
                    j = _buscar(tokens, i, tabla, "else")
                    c2 = _control(_traducir(tokens[j][0], tabla))
                    i = j + 1 if c2 == "ELSE" else j + 1
                    continue
            elif ctl == "ELSE":
                j = _buscar(tokens, i, tabla, "endif")
                i = j + 1
                continue
            elif ctl == "ENDIF":
                pass
            elif ctl == "FOR":
                celda = int(pila.pop())
                hasta = float(_v(pila.pop()))
                desde = float(_v(pila.pop()))
                ctx.memoria[celda] = desde
                bucles.append((celda, hasta, i + 1))
            elif expandido and expandido[0] == "\\FRASE":
                libro = tokens[i + 1][0].lower() if i + 1 < n else "planetas"
                i += 1
                nn = int(_v(pila.pop()))
                lista_libro = ctx.recursos.libro(libro)
                if 1 <= nn <= len(lista_libro):
                    ctx.vars["frase"] = lista_libro[nn - 1]
                else:
                    raise ErrorRPN("FRASE: numero fuera del libro %s: %d" % (libro, nn))
            elif ctl == "NEXT":
                celda = int(pila.pop())
                for k in range(len(bucles) - 1, -1, -1):
                    if bucles[k][0] == celda:
                        break
                else:
                    raise ErrorRPN("hay un NEXT sin su FOR (celda %d)" % celda)
                b = bucles[k]
                ctx.memoria[celda] = ctx.memoria.get(celda, 0.0) + 1.0
                if ctx.memoria[celda] <= b[1]:
                    i = b[2]
                    continue
                del bucles[k]
            else:
                for t in expandido:
                    _ejecutar_token(t, pila, ctx, dialecto)
        except ErrorRPN as e:
            raise ErrorRPN("linea %d: %s" % (num, e))
        i += 1
    if bucles:
        raise ErrorRPN("hay un FOR sin su NEXT")


def ejecutar_linea(linea, pila, ctx, dialecto="v0"):
    """Ejecuta una linea de codigo RPN sobre la pila."""
    tokens = [(t, 0) for t in linea.strip().split()]
    ejecutar_tokens(tokens, pila, ctx, dialecto)


def partir_parrafos(texto):
    """Parte el modulo en parrafos: (titulo, lineas_codigo, rotulo, lineas_texto)."""
    parrafos = []
    actual = None
    en_texto = False
    for num, linea in enumerate(texto.replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):
        s = linea.strip()
        if s.startswith("$$$"):
            break
        if s.startswith("$"):
            if actual:
                parrafos.append(actual)
            actual = {"titulo": s[1:].strip(), "codigo": [], "rotulo": "",
                      "texto": [], "n": num}
            en_texto = False
            continue
        if actual is None:
            continue
        if s.startswith("'"):
            continue
        if not en_texto and s.startswith("*"):
            actual["rotulo"] = s[1:].strip()
            en_texto = True
            continue
        if not en_texto:
            if s and not s.startswith("!"):
                actual["codigo"].append((num, s))
        else:
            actual["texto"].append(linea.rstrip())
    if actual:
        parrafos.append(actual)
    return parrafos


def leer_dialecto(texto):
    """La directiva !dialecto NOMBRE del preambulo (o None)."""
    for linea in texto.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        s = linea.strip()
        if not s or s.startswith("'") or s.startswith("$"):
            if s.startswith("$"):
                break
            continue
        if s.startswith("!"):
            partes = s[1:].split()
            if len(partes) >= 2 and partes[0].lower() == "dialecto":
                return partes[1].lower()
    return None


def ejecutar_modulo_detallado(texto, carta, dialecto=None, segunda=None, recursos=None,
                              _prof=0):
    """Ejecuta un modulo entero y devuelve ``(visibles, errores, contexto)``.

    ``carta`` y, si la hay, ``segunda`` (para sinastrias y revoluciones solares;
    tokens ``1:`` / ``2:``) son diccionarios de carta (ver docs/carta-json.md).
    """
    import re as _re
    r = normalizar_carta(carta)
    r2 = normalizar_carta(segunda) if segunda is not None else None
    recursos = recursos if recursos is not None else _tab.Recursos()
    sigue = _re.search(r"^\s*\\SIGUE\s+([A-Za-z0-9_-]+)", texto, _re.M)
    if sigue:
        texto = _re.sub(r"^\s*\\SIGUE\s+[A-Za-z0-9_-]+\s*$", "", texto, flags=_re.M)
    ctx = Contexto(r, r2, recursos)
    for nombre in leer_vars(texto):
        ctx.vars[nombre] = 0.0
    visibles = []
    errores = []
    dial = dialecto or leer_dialecto(texto) or "v0"
    if dial not in DIALECTOS:
        errores.append("dialecto desconocido: %s (se usa v0)" % dial)
        dial = "v0"
    for p in partir_parrafos(texto):
        tokens = []
        for num, linea in p["codigo"]:
            tokens += [(t, num) for t in linea.split()]
        try:
            pila = Pila()
            if tokens:
                ejecutar_tokens(tokens, pila, ctx, dial)
            if tokens:
                mostrar = bool(_v(pila.pop())) if not pila.vacia() else False
            else:
                mostrar = True
            if mostrar:
                for i, l in enumerate(p["texto"]):
                    p["texto"][i] = _interpolar(l, ctx)
                p["rotulo"] = _interpolar(p["rotulo"], ctx)
                visibles.append(p)
        except ErrorRPN as e:
            errores.append("Parrafo de la linea %d: %s" % (p["n"], e))
    if sigue:
        nombre = sigue.group(1)
        sub = recursos.modulo(nombre)
        if sub is None:
            errores.append("SIGUE: no encuentro el modulo %s" % nombre)
        elif _prof >= 20:
            errores.append("SIGUE: demasiados modulos encadenados (%s)" % nombre)
        else:
            vis2, err2, _ = ejecutar_modulo_detallado(sub, r, dialecto, r2, recursos,
                                                      _prof + 1)
            visibles += vis2
            errores += err2
    if len(visibles) > 6000:
        visibles = visibles[:6000]
        visibles.append({"texto": ["\u2014 salida truncada por l\u00edmite de seguridad \u2014"]})
    return visibles, errores, ctx


def ejecutar_modulo(texto, carta, dialecto=None, segunda=None, recursos=None):
    """Ejecuta un modulo entero.  Devuelve ``(parrafos_visibles, errores)``.

    Ejemplo::

        visibles, errores = ejecutar_modulo(modulo, carta)
        for p in visibles:
            print(p["titulo"], p["texto"])
    """
    visibles, errores, _ = ejecutar_modulo_detallado(texto, carta, dialecto,
                                                     segunda, recursos)
    return visibles, errores


def texto_plano(visibles):
    """Vuelca los parrafos visibles a texto corrido (formato de consola)."""
    salida = []
    for p in visibles:
        if p["titulo"]:
            salida.append("== %s ==" % p["titulo"])
        if p["rotulo"]:
            salida.append("* %s" % p["rotulo"])
        for l in p["texto"]:
            salida.append(l)
        salida.append("")
    return "\n".join(salida).strip() + "\n"

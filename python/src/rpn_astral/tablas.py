# -*- coding: utf-8 -*-
"""Tablas y libros que usa el lenguaje, y el objeto :class:`Recursos`.

El paquete **no distribuye** los datos de terceros (la tabla de grados de
Marga, Margarita Núñez, los 72 genios con sus significados ni los libros de
frases de Kepler).
Se los pasa el usuario a ``Recursos``. Solo viaja incorporada la tabla
tradicional de términos egipcios, que necesitan las primitivas de términos y
duración de la vida.
"""

from .carta import a360
from .errores import ErrorRPN

SIGNOS = ["Aries", "Tauro", "Geminis", "Cancer", "Leo", "Virgo",
          "Libra", "Escorpio", "Sagitario", "Capricornio", "Acuario", "Piscis"]

CICLO_DECANOS = ["Marte", "Sol", "Venus", "Mercurio", "Luna", "Saturno", "Jupiter"]

_REGENTE_SIGNO = ["Marte", "Venus", "Mercurio", "Luna", "Sol", "Mercurio",
                  "Venus", "Marte", "Jupiter", "Saturno", "Saturno", "Jupiter"]

# Terminos egipcios: grados FIN de cada tramo y su regente (5 tramos por signo).
# Tabla tradicional (la misma que usaba el emulador para TERMREG, ALCOCODEN...).
DEFAULT_TERMINOS = """# Terminos (egipcios) por signo: grados FIN de cada tramo y su regente.
# Formato: signo | Planeta fin, Planeta fin, ... (5 por signo)
Aries       | Jupiter 6, Venus 12, Mercurio 20, Marte 25, Saturno 30
Tauro       | Venus 8, Mercurio 14, Jupiter 22, Saturno 27, Marte 30
Geminis     | Mercurio 6, Jupiter 12, Venus 17, Saturno 24, Marte 30
Cancer      | Marte 7, Venus 13, Mercurio 19, Jupiter 26, Saturno 30
Leo         | Jupiter 6, Venus 11, Saturno 18, Mercurio 24, Marte 30
Virgo       | Mercurio 7, Venus 17, Jupiter 21, Marte 28, Saturno 30
Libra       | Saturno 6, Mercurio 14, Jupiter 21, Venus 28, Marte 30
Escorpio    | Marte 7, Venus 11, Mercurio 19, Jupiter 24, Saturno 30
Sagitario   | Jupiter 12, Venus 17, Mercurio 21, Saturno 26, Marte 30
Capricornio | Mercurio 7, Jupiter 14, Venus 22, Saturno 26, Marte 30
Acuario     | Venus 6, Mercurio 13, Jupiter 20, Marte 26, Saturno 30
Piscis      | Venus 12, Jupiter 16, Mercurio 19, Marte 28, Saturno 30
"""


def partir_libro(texto):
    """Texto de un libro de frases -> lista de entradas.

    Las entradas van separadas por lineas ``#``; la primera linea, si empieza
    por ``#``, es el titulo y se descarta (mismo formato que los libros de
    frases del emulador).
    """
    t = texto.replace("\r\n", "\n").replace("\r", "\n")
    lista = [x.strip() for x in t.split("\n#\n") if x.strip()]
    if lista and lista[0].startswith("#"):
        lista = lista[1:]
    return lista


def cargar_terminos(texto):
    """Texto de términos -> ``{indice_signo: [(planeta, grados_fin), ...]}``."""
    tabla = {}
    signo = 0
    for linea in texto.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        linea = linea.strip()
        if not linea or linea.startswith("#") or "|" not in linea:
            continue
        _, resto = linea.split("|", 1)
        tramos = []
        for trozo in resto.split(","):
            trozo = trozo.strip()
            if not trozo:
                continue
            partes = trozo.split()
            try:
                tramos.append((partes[0], float(partes[1])))
            except (IndexError, ValueError):
                continue
        if tramos:
            tabla[signo] = tramos
            signo += 1
    return tabla


def cargar_grados_csv(texto):
    """Texto CSV (separado por ``;``) de la tabla de grados -> filas.

    La tabla tiene 360 filas (una por grado) y 19 columnas. Se salta la
    cabecera si la primera fila no empieza por un numero.
    """
    filas = []
    for linea in texto.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if not linea.strip():
            continue
        filas.append([c.strip() for c in linea.split(";")])
    if filas and not filas[0][0].strip().lstrip("-").isdigit():
        filas = filas[1:]
    return filas


def cargar_genios72_txt(texto):
    """Texto ``NN NOMBRE SIGNIFICADO`` -> lista de ``(num, nombre, meta)``."""
    lista = []
    for linea in texto.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        p = linea.strip().split()
        if len(p) >= 2:
            lista.append((p[0], p[1], " ".join(p[2:])))
    return lista


# --- terminos regulares: el 5.o armonico (5 tramos iguales de 6 grados) ---

def termino_regular(lon):
    """``(regente, tramo, grados_ini, grados_fin)`` del término regular."""
    lon = a360(lon)
    signo = int(lon // 30)
    tramo = int((lon - signo * 30) // 6)
    if tramo > 4:
        tramo = 4
    signo_h5 = (5 * signo + tramo) % 12
    planeta = _REGENTE_SIGNO[signo_h5]
    return planeta, tramo, tramo * 6.0, tramo * 6.0 + 6.0


def decanato_de(lon):
    """``(planeta, indice 0-35, grados_ini, grados_fin)`` del decanato caldeo."""
    lon = a360(lon)
    i = int(lon // 10)
    ini = (i * 10.0) % 30.0
    return CICLO_DECANOS[i % 7], i, ini, ini + 10.0


def par_de(lon):
    """Regente del par (tramo de 2 grados): ciclo caldeo de dos en dos grados."""
    return CICLO_DECANOS[int(a360(lon) // 2) % 7]


def num_genio72(lon):
    """Número del genio de la kábala (1..72): quinance de 5 grados."""
    return int(a360(lon) // 5) + 1


class Recursos:
    """Datos opcionales que el usuario aporta al intérprete.

    Parámetros
    ----------
    terminos : str | dict | None
        Tabla de términos egipcios (texto o ``{signo: [(planeta, fin)]}``).
        Si es ``None`` se usa la tabla tradicional incorporada.
    grados : str | list | None
        Tabla de grados (CSV con ``;`` o lista de 360 filas). La necesita
        ``DECANO``, ``GENIO``, ``ESTACION``, ``FAZPAR``... No se distribuye.
    genios72 : str | list | None
        ``NN NOMBRE SIGNIFICADO`` por línea (o lista de tuplas). La necesitan
        ``GENIO72`` y ``META_GENIO72`` (``N_GENIO72`` es aritmética pura).
    libros : dict | None
        ``{nombre: texto_o_lista}`` con los libros de frases (``\\FRASE``).
    modulos : dict | None
        ``{nombre: texto}`` para encadenar con ``\\SIGUE``.
    """

    def __init__(self, terminos=None, grados=None, genios72=None,
                 libros=None, modulos=None):
        if terminos is None:
            self.terminos = cargar_terminos(DEFAULT_TERMINOS)
        elif isinstance(terminos, str):
            self.terminos = cargar_terminos(terminos)
        else:
            self.terminos = {int(k): [(p, float(f)) for p, f in v]
                             for k, v in terminos.items()}

        if isinstance(grados, str):
            self.grados = cargar_grados_csv(grados)
        else:
            self.grados = grados

        if isinstance(genios72, str):
            self.genios72 = cargar_genios72_txt(genios72)
        else:
            self.genios72 = genios72

        self.libros = {}
        for nombre, valor in (libros or {}).items():
            self.libros[str(nombre).lower()] = (partir_libro(valor)
                                                 if isinstance(valor, str) else list(valor))
        self.modulos = dict(modulos or {})
        self._modulos_low = {str(k).lower(): v for k, v in self.modulos.items()}

    # --- libros y modulos ---
    def libro(self, nombre):
        nom = str(nombre).lower()
        if nom not in self.libros:
            raise ErrorRPN("FRASE: no hay libro de frases '%s' cargado" % nom)
        return self.libros[nom]

    def modulo(self, nombre):
        if nombre in self.modulos:
            return self.modulos[nombre]
        return self._modulos_low.get(str(nombre).lower())

    # --- terminos egipcios (tabla incorporada) ---
    def termino_de(self, lon):
        """``(planeta, grados_ini, grados_fin)`` del término egipcio."""
        lon = a360(lon)
        signo = int(lon // 30)
        grados = lon - signo * 30
        ini = 0.0
        tramos = self.terminos.get(signo)
        if not tramos:
            raise ErrorRPN("la tabla de terminos no tiene el signo %d" % signo)
        for planeta, fin in tramos:
            if grados < fin - 1e-9:
                return planeta, ini, fin
            ini = fin
        planeta, fin = tramos[-1]
        return planeta, ini, fin

    # --- tabla de grados (opcional, del usuario) ---
    def _campo(self, grado, i):
        if not self.grados:
            raise ErrorRPN("esta primitiva necesita la tabla de grados: "
                           "pasala en Recursos(grados=...)")
        fila = self.grados[int(round(grado)) % 360]
        return fila[i].strip()

    def decano(self, grado):
        return self._campo(grado, 4)

    def genio_par(self, grado):
        return self._campo(grado, 10)

    def estacion(self, grado):
        return self._campo(grado, 8)

    def termino_sideral(self, grado):
        return self._campo(grado, 14)

    def num_decanato(self, grado):
        return int(self._campo(grado, 5))

    def regente_decano(self, grado):
        return self._campo(grado, 6)

    def faz_decano(self, grado):
        return self._campo(grado, 7)

    def num_genio(self, grado):
        return int(self._campo(grado, 11))

    def regente_par(self, grado):
        return self._campo(grado, 12)

    def faz_grado(self, grado):
        return self._campo(grado, 13)

    # --- 72 genios (opcional, del usuario) ---
    def _genio72_fila(self, lon):
        if not self.genios72:
            raise ErrorRPN("esta primitiva necesita los 72 genios: "
                           "pasalos en Recursos(genios72=...)")
        i = num_genio72(lon) - 1
        if i < 0 or i >= len(self.genios72):
            raise ErrorRPN("genio 72 fuera de la tabla: %d" % (i + 1))
        return self.genios72[i]

    def genio72(self, lon):
        return self._genio72_fila(lon)[1]

    def meta_genio72(self, lon):
        return self._genio72_fila(lon)[2]

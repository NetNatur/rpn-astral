# -*- coding: utf-8 -*-
"""Modelo planetario de Marc Edmund Jones (primitiva ``MEJ``).

Reglas calibradas contra la salida de Kepler 4.0 (módulo JONES.RPN sobre el
lote FAMOSOS.DAT) al 99,4 % en cartas posteriores a 1583:

- U = 67,0 grados: umbral de hueco "grande".
- nT = número de huecos >= U.
- deep = ¿hay algún planeta con sus DOS huecos adyacentes >= U?
- nT >= 3 -> 8 TRÍPODE; nT == 2 -> 6 CESTA si deep, si no 7 COLUMPIO.
- resto: hueco mayor G: <90 SALPICADURA · <150 LOCOMOTORA · <210 TAZA · >=210 PESA.
"""

NOMBRES = {0: "nada", 1: "SALPICADURA", 2: "LOCOMOTORA", 3: "TAZA", 4: "PESA",
           5: "vacio", 6: "CESTA", 7: "COLUMPIO", 8: "TRIPODE"}

U = 67.0


def _huecos(lons):
    s = sorted(x % 360.0 for x in lons)
    return [(s[(i + 1) % len(s)] - s[i]) % 360.0 for i in range(len(s))]


def modelo_jones(lons):
    """Devuelve el número de modelo (1..8; 5 = vacío) al estilo de MEJ."""
    gg = _huecos(lons)
    g = sorted(gg, reverse=True)
    nT = sum(1 for v in g if v >= U)
    deep = max(min(gg[i], gg[(i + 1) % len(gg)]) for i in range(len(gg)))

    if nT >= 3:
        return 8  # TRIPODE
    if nT == 2:
        return 6 if deep >= U else 7  # CESTA (asa) / COLUMPIO
    if g[0] < 90.0:
        return 1  # SALPICADURA
    if g[0] < 150.0:
        return 2  # LOCOMOTORA
    if g[0] < 210.0:
        return 3  # TAZA
    return 4  # PESA

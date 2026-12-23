# -*- coding: utf-8 -*-
"""Pruebas de harmogramas: muestreo, cálculo y dibujo SVG."""

import os
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "src"))

from rpn_astral import (COLORES, ONDAS, PLANETAS, fechas_jd,  # noqa: E402
                        muestrear_posiciones, calcular_harmograma, svg_harmograma)


class TestMuestreo(unittest.TestCase):
    def test_fechas_jd(self):
        jds = fechas_jd(100.0, 2.0, 1.0)       # round(2*1)=2 muestras
        self.assertEqual(len(jds), 2)
        self.assertEqual(jds[0], 100.0)
        self.assertEqual(jds[1], 102.0)
        jds = fechas_jd(100.0, 7.0, 36.0)      # 252 muestras
        self.assertEqual(len(jds), 252)
        self.assertAlmostEqual(jds[0], 100.0)
        self.assertAlmostEqual(jds[-1], 107.0)
        with self.assertRaises(ValueError):
            fechas_jd(100.0, 0.0, 36.0)

    def test_muestrear_posiciones(self):
        def leer(jd):
            return {nombre: (i * 10.0 + jd) % 360.0
                    for i, nombre in enumerate(PLANETAS)}

        filas = muestrear_posiciones(0.0, 1.0, leer, 2.0)   # 2 muestras: 0 y 1
        self.assertEqual(len(filas), 2)
        self.assertEqual([f["jd"] for f in filas], [0.0, 1.0])
        self.assertEqual(filas[1]["Sol"], 30.0 + 1.0)
        self.assertEqual(filas[1]["Luna"], 0.0 + 1.0)

    def test_muestrear_acepta_claves_cortas(self):
        def leer(jd):
            return {"e": 10.0, "l": 20.0, "h": 30.0, "v": 40.0, "m": 50.0,
                    "j": 60.0, "s": 70.0, "u": 80.0, "n": 90.0, "p": 100.0}

        filas = muestrear_posiciones(0.0, 1.0, leer, 2.0)
        self.assertEqual(filas[0]["Sol"], 10.0)
        self.assertEqual(filas[0]["Pluton"], 100.0)

    def test_falta_un_planeta(self):
        with self.assertRaises(KeyError):
            muestrear_posiciones(0.0, 1.0, lambda jd: {"Sol": 1.0}, 2.0)


class TestHarmograma(unittest.TestCase):
    def _filas(self):
        return [
            {n: (i * 36.0) for i, n in enumerate(PLANETAS)},
            {n: (i * 36.0 + 10.0) for i, n in enumerate(PLANETAS)},
        ]

    def test_calcular_harmograma(self):
        filas = self._filas()
        res = calcular_harmograma(filas, {"armonicos": [2, 3], "onda": "suave"})
        self.assertEqual(res["n"], 2)
        self.assertEqual(res["posiciones"], filas)
        self.assertEqual(sorted(res["curvas"]), [2, 3])
        self.assertEqual(len(res["curvas"][2]), 2)

    def test_colores_y_ondas(self):
        self.assertEqual(len(COLORES), 12)
        self.assertTrue(all(c.startswith("#") for c in COLORES.values()))
        self.assertIn("vector", ONDAS)


class TestSvg(unittest.TestCase):
    def test_svg_harmograma(self):
        curvas = {1: [0.1, 0.2, 0.3], 2: [0.3, 0.0, 0.1]}
        s = svg_harmograma(curvas)
        self.assertTrue(s.startswith("<svg "))
        self.assertTrue(s.endswith("</svg>"))
        self.assertEqual(s.count("<polyline"), 2)
        self.assertEqual(s.count("<line "), 7)
        self.assertIn(COLORES[1], s)
        self.assertIn(COLORES[2], s)
        self.assertNotIn("nan", s.lower())

    def test_svg_vacio_y_opciones(self):
        s = svg_harmograma({}, {"ancho": 400, "alto": 200})
        self.assertIn('width="400"', s)
        self.assertEqual(s.count("<polyline"), 0)
        self.assertEqual(s.count("<line "), 7)


if __name__ == "__main__":
    unittest.main()

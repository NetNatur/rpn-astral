# -*- coding: utf-8 -*-
"""Pruebas de conformidad: los mismos casos que la librería de Node."""

import io
import json
import os
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "src"))
sys.path.insert(0, os.path.join(AQUI, "..", ".."))

from rpn_astral import ejecutar_modulo, Recursos  # noqa: E402


def _cargar_json(*partes):
    ruta = os.path.join(AQUI, "..", "..", *partes)
    with io.open(ruta, encoding="utf-8") as f:
        return json.load(f)


class TestConformidad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.carta = _cargar_json("casos", "carta-ejemplo.json")
        datos = _cargar_json("casos", "casos.json")
        cls.recursos = datos["recursos"]
        cls.casos = datos["casos"]

    def test_casos(self):
        for caso in self.casos:
            with self.subTest(caso=caso["nombre"]):
                rec = Recursos(**self.recursos)
                vis, err = ejecutar_modulo(caso["modulo"], self.carta, recursos=rec)
                got = [{"titulo": p["titulo"], "rotulo": p["rotulo"],
                        "texto": p["texto"]} for p in vis]
                self.assertEqual(got, caso["visibles"])
                self.assertEqual(err, caso["errores"])


if __name__ == "__main__":
    unittest.main()

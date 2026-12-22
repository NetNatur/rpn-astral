# -*- coding: utf-8 -*-
"""Pruebas propias de la librería Python: carta, tablas, dos cartas y armónicos."""

import copy
import io
import json
import os
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "src"))
sys.path.insert(0, os.path.join(AQUI, "..", ".."))

from rpn_astral import (ErrorRPN, Pila, Contexto, Recursos, ejecutar_linea,  # noqa: E402
                        ejecutar_modulo, texto_plano, normalizar_carta,
                        domitud, casa_de_domitud, casa_por_cuspides, texto_sg,
                        punto_armonico, carta_armonica, diferencia_armonica,
                        conjuncion_armonica, curva, calcular_curvas, modelo_jones,
                        partir_libro, termino_regular, decanato_de, num_genio72)


def _carta():
    ruta = os.path.join(AQUI, "..", "..", "casos", "carta-ejemplo.json")
    with io.open(ruta, encoding="utf-8") as f:
        return json.load(f)


def _eval(expr, carta, recursos=None):
    ctx = Contexto(normalizar_carta(carta), recursos=recursos)
    p = Pila()
    ejecutar_linea(expr, p, ctx)
    return p.arriba()


class TestCarta(unittest.TestCase):
    def test_domitud_placidus(self):
        c = _carta()
        r = normalizar_carta(c)
        doms = {p["factor"]: p["domitud"] for p in r["posiciones"]}
        self.assertAlmostEqual(doms["Sol"], 188.90126082812208, places=6)
        self.assertAlmostEqual(doms["Luna"], 198.7405956679596, places=6)
        self.assertAlmostEqual(doms["Quiron"], 96.4390325063298, places=6)
        # coherencia con las casas
        self.assertEqual(r["posiciones"][0]["casa_domitud"], 7)
        self.assertEqual(casa_de_domitud(doms["Sol"]), 7)

    def test_domitud_circumpolar(self):
        # Un punto muy al norte en latitud alta puede no salir ni ponerse.
        self.assertIsNone(domitud(0.0, 80.0, 23.44, 270.0, 80.0))

    def test_cuspides_y_texto(self):
        c = _carta()
        self.assertEqual(casa_por_cuspides(40.1279, c["cuspidas"]), 7)
        self.assertEqual(texto_sg(40.127918657269525), 'Tauro 10\u00b007\'41"')
        self.assertEqual(texto_sg(0), "Aries 0\u00b000'00\"")

    def test_formato_legado(self):
        c = _carta()
        legado = {
            "datos": {"nombre": "Legado", "sexo": "V", "lat": c["lat"]},
            "resumen": {"armc": c["armc"], "eps": c["eps"], "asc": c["asc"],
                        "mc": c["mc"], "diurno": True},
            "casas": [{"longitud": x} for x in c["cuspidas"]],
            "posiciones": [
                {"factor": "Sol", "longitud": c["factores"]["SOL"]["longitud"],
                 "latitud": 0.0, "declinacion": 14.856963407283674,
                 "velocidad": 0.9709991838171081, "sentido": "D"}],
            "partes": [],
        }
        r = normalizar_carta(legado)
        self.assertEqual(r["posiciones"][0]["casa_domitud"], 7)
        vis, err = ejecutar_modulo("$ Sol\nSOL CASA 7 =\n*ok\nSi.\n", legado)
        self.assertEqual(err, [])
        self.assertEqual(len(vis), 1)


class TestTablas(unittest.TestCase):
    def test_termino_y_dignidad(self):
        # Marte a 4 de Aries: regente del término regular de ese tramo y de su
        # domicilio y faz -> MARTE TERMINO = 1 y DIGNIDAD = 9.
        c = copy.deepcopy(_carta())
        c["factores"]["MARTE"]["longitud"] = 4.0
        self.assertEqual(_eval("MARTE TERMINO", c), 1.0)
        self.assertEqual(_eval("MARTE DOMICILIO", c), 1.0)
        self.assertEqual(_eval("MARTE FAZ", c), 1.0)
        self.assertEqual(_eval("MARTE DIGNIDAD", c), 9.0)

    def test_termino_regular_y_decanato(self):
        self.assertEqual(termino_regular(40.1)[0], "Venus")
        self.assertEqual(termino_regular(40.1)[1:], (1, 6.0, 12.0))
        self.assertEqual(decanato_de(10.0)[0], "Sol")
        self.assertEqual(decanato_de(10.0)[1], 1)

    def test_tabla_de_grados(self):
        filas = [[str(i)] + ["0"] * 18 for i in range(360)]
        filas[0][4] = "DecanoX"; filas[0][5] = "3"; filas[0][6] = "Marte"
        filas[0][7] = "Yang"; filas[0][8] = "Siembra"; filas[0][10] = "GenioY"
        filas[0][11] = "7"; filas[0][12] = "Sol"; filas[0][13] = "Yin"
        filas[0][14] = "Jupiter"
        rec = Recursos(grados=filas)
        c = _carta()
        self.assertEqual(_eval("0 DECANO", c, rec), "DecanoX")
        self.assertEqual(_eval("0 GENIO", c, rec), "GenioY")
        self.assertEqual(_eval("0 N_GENIO", c, rec), 7.0)
        self.assertEqual(_eval("0 REG_PAR", c, rec), "Sol")
        self.assertEqual(_eval("0 ESTACION", c, rec), "Siembra")
        self.assertEqual(_eval("0 FAZPAR", c, rec), "Yang")
        self.assertEqual(_eval("0 FAZ_GRADO", c, rec), "Yin")
        self.assertEqual(_eval("0 TERMSID", c, rec), "Jupiter")
        self.assertEqual(_eval("0 REG_DECANO", c, rec), "Marte")
        self.assertEqual(_eval("0 N_DECANO", c, rec), 3.0)

    def test_sin_tabla_de_grados(self):
        c = _carta()
        vis, err = ejecutar_modulo("$ X\n0 DECANO\n*r\ntexto\n", c)
        self.assertEqual(vis, [])
        self.assertEqual(len(err), 1)
        self.assertIn("tabla de grados", err[0])

    def test_genios72(self):
        rec = Recursos(genios72=[("01", "VEHUIAH", "VOLUNTAD")])
        c = _carta()
        self.assertEqual(_eval("0 GENIO72", c, rec), "VEHUIAH")
        self.assertEqual(_eval("0 META_GENIO72", c, rec), "VOLUNTAD")
        self.assertEqual(num_genio72(0.0), 1)
        self.assertEqual(num_genio72(4.99), 1)
        self.assertEqual(num_genio72(5.0), 2)

    def test_partir_libro(self):
        lista = partir_libro("# Titulo\n#\nuno\n#\ndos\n")
        self.assertEqual(lista, ["uno", "dos"])


class TestDosCartas(unittest.TestCase):
    def test_nombres_y_prefijos(self):
        a = copy.deepcopy(_carta())
        b = copy.deepcopy(_carta())
        a["nombre"] = "Uno Ejemplo"
        b["nombre"] = "Dos Ejemplo"
        mod = ("\\VARS n1 n2 s2\n"
               "$ Dos cartas\n"
               "NOM1 n1 STO\n"
               "NOM2 n2 STO\n"
               "2: SOL SIGNO s2 STO\n"
               "1\n"
               "*@n1-@n2\n"
               "@n1 / @n2 \u00b7 signo 2: @s2\n")
        vis, err = ejecutar_modulo(mod, a, segunda=b)
        self.assertEqual(err, [])
        self.assertEqual(vis[0]["rotulo"], "Uno-Dos")
        self.assertEqual(vis[0]["texto"][0], "Uno / Dos \u00b7 signo 2: 2")


class TestArmonicos(unittest.TestCase):
    def test_punto_y_carta(self):
        self.assertEqual(punto_armonico(40.0, 2), 80.0)
        self.assertEqual(punto_armonico(350.0, 2), 340.0)
        ca = carta_armonica({"Sol": 10.0, "Luna": 20.0}, 3)
        self.assertEqual(ca, {"Sol": 30.0, "Luna": 60.0})

    def test_diferencia_y_conjuncion(self):
        self.assertEqual(diferencia_armonica(0.0, 90.0, 1), 90.0)
        self.assertEqual(diferencia_armonica(0.0, 90.0, 4), 0.0)
        self.assertTrue(conjuncion_armonica(0.0, 90.0, 4, 1.0))
        self.assertFalse(conjuncion_armonica(0.0, 90.0, 2, 1.0))

    def test_curvas(self):
        fila = {k: 0.0 for k in
                ["Luna", "Mercurio", "Venus", "Sol", "Marte", "Jupiter",
                 "Saturno", "Urano", "Neptuno", "Pluton"]}
        self.assertEqual(curva([fila], 1), [1.0])
        self.assertEqual(curva([fila], 1, "vector"), [1.0])
        self.assertEqual(curva([fila], 5, "triangular", 8.0), [1.0])
        curvas = calcular_curvas([fila], {"armonicos": [2, 3]})
        self.assertEqual(sorted(curvas), [2, 3])
        with self.assertRaises(ValueError):
            curva([fila], 1, "desconocida")


class TestJones(unittest.TestCase):
    def test_modelos(self):
        self.assertEqual(modelo_jones([0, 36, 72, 108, 144, 180, 216, 252, 288, 324]), 1)
        self.assertEqual(modelo_jones([0, 10, 20, 30, 40, 50, 60, 70, 80, 90]), 4)


class TestUtilidades(unittest.TestCase):
    def test_texto_plano(self):
        t = texto_plano([{"titulo": "T", "rotulo": "R", "texto": ["a", "b"]}])
        self.assertEqual(t, "== T ==\n* R\na\nb\n")

    def test_error_de_pila(self):
        with self.assertRaises(ErrorRPN):
            _eval("+", _carta())


if __name__ == "__main__":
    unittest.main()

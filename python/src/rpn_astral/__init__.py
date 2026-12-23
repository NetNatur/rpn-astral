# -*- coding: utf-8 -*-
"""rpn-astral — intérprete libre del lenguaje de módulos ``*.RPN`` de Kepler 4.0.

Homenaje a Miguel García Ferrández (1952–2026), autor de Kepler y Armon.

Uso mínimo::

    from rpn_astral import ejecutar_modulo, texto_plano

    visibles, errores = ejecutar_modulo(modulo_rpn, carta)
    print(texto_plano(visibles))

La carta es un diccionario JSON (ver ``docs/carta-json.md``): la librería no
calcula posiciones planetarias, las recibe ya calculadas.
"""

from .errores import ErrorRPN
from .carta import (SIGNOS, ORBES, FACTORES, DIEZ, REGENTES, a360, texto_sg,
                    domitud, casa_de_domitud, casa_por_cuspides, normalizar_carta)
from .tablas import (Recursos, partir_libro, cargar_grados_csv,
                     cargar_genios72_txt, cargar_terminos, termino_regular,
                     decanato_de, par_de, num_genio72)
from .jones import modelo_jones
from . import armonicos
from .armonicos import (PLANETAS, ONDAS, COLORES, punto_armonico, carta_armonica,
                        diferencia_armonica, conjuncion_armonica, curva,
                        calcular_curvas, fechas_jd, muestrear_posiciones,
                        calcular_harmograma, svg_harmograma)
from .interprete import (Pila, Contexto, ejecutar_tokens, ejecutar_linea,
                         partir_parrafos, leer_dialecto, leer_vars,
                         ejecutar_modulo, ejecutar_modulo_detallado,
                         texto_plano, DIALECTOS)

__version__ = "0.2.0"

__all__ = [
    "ErrorRPN", "Recursos", "Pila", "Contexto",
    "ejecutar_modulo", "ejecutar_modulo_detallado", "ejecutar_tokens",
    "ejecutar_linea", "texto_plano", "partir_parrafos", "leer_dialecto",
    "leer_vars", "normalizar_carta", "DIALECTOS",
    "SIGNOS", "ORBES", "FACTORES", "DIEZ", "REGENTES",
    "a360", "texto_sg", "domitud", "casa_de_domitud", "casa_por_cuspides",
    "partir_libro", "cargar_grados_csv", "cargar_genios72_txt",
    "cargar_terminos", "termino_regular", "decanato_de", "par_de",
    "num_genio72", "modelo_jones",
    "armonicos", "punto_armonico", "carta_armonica", "diferencia_armonica",
    "conjuncion_armonica", "curva", "calcular_curvas",
    "PLANETAS", "ONDAS", "COLORES", "fechas_jd", "muestrear_posiciones",
    "calcular_harmograma", "svg_harmograma",
]

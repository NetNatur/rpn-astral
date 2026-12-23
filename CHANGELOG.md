# Cambios

## 0.2.0 — 2026-12-23

Armónicos y harmogramas completos en las dos implementaciones (Python y Node):

- **Muestreo de posiciones**: `fechas_jd`, `muestrear_posiciones` (con
  proveedor propio: Moira, Meeus, motor de Nucleus…), `calcular_harmograma`.
- **Motor (Node)**: `posiciones_con_motor`, `calcular_harmograma_motor`
  (compatible con el motor de Nucleus Astral).
- **Dibujo**: `svg_harmograma` (Python y Node) y `dibujar` sobre canvas
  (Node/navegador); paleta `COLORES` de los armónicos 1–12.
- Documentación de armónicos actualizada y pruebas nuevas en ambas suites.

## 0.1.0 — 2026-12-23

Primera versión: intérprete libre del lenguaje de módulos `*.RPN` de Kepler 4.0
(Python y Node), carta JSON sin efemérides, primitivas de carta, funciones
armónicas básicas (`punto_armonico`, `curva`, `calcular_curvas`),
documentación, casos de conformidad y pruebas.

# rpn-astral · Python

Intérprete libre del lenguaje de módulos `*.RPN` de Kepler 4.0 y utilidades
armónicas. Ver el [README del repositorio](../README.md) y la
[especificación del lenguaje](../docs/especificacion.md).

```python
from rpn_astral import ejecutar_modulo, texto_plano, Recursos

visibles, errores = ejecutar_modulo(modulo, carta, recursos=Recursos())
print(texto_plano(visibles))
```

Sin dependencias. Pruebas: `python -m unittest discover -s tests` desde esta
carpeta (o `python -m pytest`).

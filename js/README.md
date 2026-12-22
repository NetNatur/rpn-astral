# rpn-astral · Node

Intérprete libre del lenguaje de módulos `*.RPN` de Kepler 4.0 y utilidades
armónicas. Ver el [README del repositorio](../README.md) y la
[especificación del lenguaje](../docs/especificacion.md).

```js
import { ejecutar_modulo, texto_plano, Recursos } from 'rpn-astral';

const [visibles, errores] = ejecutar_modulo(modulo, carta, {
  recursos: new Recursos(),
});
console.log(texto_plano(visibles));
```

Sin dependencias. Pruebas: `npm test` (o `node --test`) desde esta carpeta.

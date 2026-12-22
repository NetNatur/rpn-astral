// conformidad.test.mjs — los mismos casos que la suite de Python.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { ejecutar_modulo, Recursos } from '../src/index.js';

const leer = (ruta) => JSON.parse(readFileSync(new URL(ruta, import.meta.url), 'utf8'));
const carta = leer('../../casos/carta-ejemplo.json');
const datos = leer('../../casos/casos.json');

for (const caso of datos.casos) {
  test('conformidad: ' + caso.nombre, () => {
    const rec = new Recursos(datos.recursos);
    const [vis, err] = ejecutar_modulo(caso.modulo, carta, { recursos: rec });
    const got = vis.map((p) => ({ titulo: p.titulo, rotulo: p.rotulo, texto: p.texto }));
    assert.deepEqual(got, caso.visibles);
    assert.deepEqual(err, caso.errores);
  });
}

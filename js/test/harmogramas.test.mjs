// harmogramas.test.mjs — muestreo, cálculo y dibujo de harmogramas (Node).
import test from 'node:test';
import assert from 'node:assert/strict';
import {
  PLANETAS, ONDAS, COLORES, fechas_jd, muestrear_posiciones,
  calcular_harmograma, posiciones_con_motor, calcular_harmograma_motor,
  dibujar, svg_harmograma,
} from '../src/index.js';

test('fechas_jd', () => {
  const jds = fechas_jd(100, 2, 1);        // round(2*1)=2 muestras
  assert.deepEqual(jds, [100, 102]);
  const j7 = fechas_jd(100, 7, 36);        // 252 muestras
  assert.equal(j7.length, 252);
  assert.equal(j7[0], 100);
  assert.ok(Math.abs(j7[j7.length - 1] - 107) < 1e-9);
  assert.throws(() => fechas_jd(100, 0, 36));
});

test('muestrear_posiciones (síncrona y con promesa)', async () => {
  const leer = (jd) => Object.fromEntries(PLANETAS.map((n, i) => [n, (i * 10 + jd) % 360]));
  const filas = await muestrear_posiciones(0, 1, leer, 2);
  assert.equal(filas.length, 2);
  assert.deepEqual(filas.map((f) => f.jd), [0, 1]);
  assert.equal(filas[1].Sol, 31);     // índice 3 en PLANETAS: 3*10 + 1
  assert.equal(filas[1].Luna, 1);

  const filas2 = await muestrear_posiciones(0, 1, async (jd) => leer(jd), 2);
  assert.deepEqual(filas2, filas);

  const cortas = { e: 10, l: 20, h: 30, v: 40, m: 50, j: 60, s: 70, u: 80, n: 90, p: 100 };
  const f2 = await muestrear_posiciones(0, 1, () => cortas, 2);
  assert.equal(f2[0].Sol, 10);
  assert.equal(f2[0].Pluton, 100);

  await assert.rejects(() => muestrear_posiciones(0, 1, () => ({ Sol: 1 }), 2));
});

test('calcular_harmograma', () => {
  const fila = (off) => Object.fromEntries(PLANETAS.map((n, i) => [n, i * 36 + off]));
  const filas = [fila(0), fila(10)];
  const res = calcular_harmograma(filas, { armonicos: [2, 3], onda: 'suave' });
  assert.equal(res.n, 2);
  assert.deepEqual(res.posiciones, filas);
  assert.deepEqual(Object.keys(res.curvas).map(Number).sort(), [2, 3]);
  assert.equal(res.curvas[2].length, 2);
});

test('posiciones_con_motor con un motor compatible', async () => {
  const motor = { swe: { calc: (jd, id) => ({ longitude: (id * 10 + jd) % 360 }) } };
  const filas = await posiciones_con_motor(motor, 0.5, { dias: 1, ndp: 2, tjdInicio: 0 });
  assert.equal(filas.length, 2);
  assert.equal(filas[1].Sol, 1);       // id 0
  assert.equal(filas[1].Luna, 11);     // id 1
  const h = await calcular_harmograma_motor(motor, 0.5, { dias: 1, ndp: 2, tjdInicio: 0 });
  assert.equal(h.n, 2);
  assert.ok(h.curvas[1]);
});

test('dibujar sobre un canvas simulado', () => {
  const calls = { stroke: 0, moveTo: 0, lineTo: 0, clearRect: 0, fillRect: 0 };
  const ctx = {
    clearRect() { calls.clearRect++; }, fillRect() { calls.fillRect++; },
    beginPath() {}, moveTo() { calls.moveTo++; }, lineTo() { calls.lineTo++; },
    stroke() { calls.stroke++; }, fillStyle: '', strokeStyle: '', lineWidth: 0,
  };
  const canvas = { width: 400, height: 200, getContext: () => ctx };
  const r = dibujar(canvas, { 1: [0.1, 0.2], 2: [0.3, 0.2] });
  assert.deepEqual(r.activos, [1, 2]);
  assert.equal(r.nPuntos, 2);
  assert.equal(r.maxv, 0.3);
  assert.equal(calls.stroke, 7 + 2);   // 7 líneas de rejilla + 2 curvas
  assert.equal(calls.lineTo, 7 + 2);   // 7 rejillas + 1 segmento por curva de 2 puntos
});

test('svg_harmograma', () => {
  const s = svg_harmograma({ 1: [0.1, 0.2, 0.3], 2: [0.3, 0, 0.1] });
  assert.ok(s.startsWith('<svg '));
  assert.ok(s.endsWith('</svg>'));
  assert.equal((s.match(/<polyline/g) || []).length, 2);
  assert.equal((s.match(/<line /g) || []).length, 7);
  assert.ok(s.includes(COLORES[1]));
  assert.ok(s.includes(COLORES[2]));
  assert.ok(!s.toLowerCase().includes('nan'));

  const vacio = svg_harmograma({}, { ancho: 400, alto: 200 });
  assert.ok(vacio.includes('width="400"'));
  assert.equal((vacio.match(/<polyline/g) || []).length, 0);
  assert.equal((vacio.match(/<line /g) || []).length, 7);
});

test('colores y ondas', () => {
  assert.equal(Object.keys(COLORES).length, 12);
  assert.ok(Object.values(COLORES).every((c) => c.startsWith('#')));
  assert.ok(ONDAS.includes('vector'));
});

// extra.test.mjs — pruebas propias de la librería Node (carta, tablas, dos cartas, armónicos).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import {
  ErrorRPN, Pila, Contexto, Recursos, ejecutar_linea, ejecutar_modulo,
  texto_plano, normalizar_carta, domitud, casa_de_domitud, casa_por_cuspides,
  texto_sg, punto_armonico, carta_armonica, diferencia_armonica,
  conjuncion_armonica, curva, calcular_curvas, modelo_jones, partir_libro,
  termino_regular, decanato_de, num_genio72,
} from '../src/index.js';

const carta = JSON.parse(readFileSync(new URL('../../casos/carta-ejemplo.json', import.meta.url), 'utf8'));
const copia = (o) => JSON.parse(JSON.stringify(o));

function ev(expr, c, recursos = null) {
  const ctx = new Contexto(normalizar_carta(c), recursos);
  const pila = new Pila();
  ejecutar_linea(expr, pila, ctx);
  return pila.arriba();
}

test('domitud Placidus', () => {
  const r = normalizar_carta(carta);
  const doms = Object.fromEntries(r.posiciones.map((p) => [p.factor, p.domitud]));
  assert.ok(Math.abs(doms.Sol - 188.90126082812208) < 1e-6);
  assert.ok(Math.abs(doms.Luna - 198.7405956679596) < 1e-6);
  assert.ok(Math.abs(doms.Quiron - 96.4390325063298) < 1e-6);
  assert.equal(r.posiciones[0].casa_domitud, 7);
  assert.equal(casa_de_domitud(doms.Sol), 7);
});

test('domitud circumpolar devuelve null', () => {
  assert.equal(domitud(0.0, 80.0, 23.44, 270.0, 80.0), null);
});

test('cuspides y texto', () => {
  assert.equal(casa_por_cuspides(40.1279, carta.cuspidas), 7);
  assert.equal(texto_sg(40.127918657269525), 'Tauro 10\u00b007\'41"');
  assert.equal(texto_sg(0), "Aries 0\u00b000'00\"");
});

test('formato volcado (legado)', () => {
  const legado = {
    datos: { nombre: 'Legado', sexo: 'V', lat: carta.lat },
    resumen: { armc: carta.armc, eps: carta.eps, asc: carta.asc, mc: carta.mc, diurno: true },
    casas: carta.cuspidas.map((x) => ({ longitud: x })),
    posiciones: [{ factor: 'Sol', longitud: carta.factores.SOL.longitud, latitud: 0.0,
      declinacion: 14.856963407283674, velocidad: 0.9709991838171081, sentido: 'D' }],
    partes: [],
  };
  const r = normalizar_carta(legado);
  assert.equal(r.posiciones[0].casa_domitud, 7);
  const [vis, err] = ejecutar_modulo('$ Sol\nSOL CASA 7 =\n*ok\nSi.\n', legado);
  assert.deepEqual(err, []);
  assert.equal(vis.length, 1);
});

test('TERMINO y DIGNIDAD (Marte a 4 de Aries)', () => {
  const c = copia(carta);
  c.factores.MARTE.longitud = 4.0;
  assert.equal(ev('MARTE TERMINO', c), 1.0);
  assert.equal(ev('MARTE DOMICILIO', c), 1.0);
  assert.equal(ev('MARTE FAZ', c), 1.0);
  assert.equal(ev('MARTE DIGNIDAD', c), 9.0);
});

test('termino regular y decanato', () => {
  assert.equal(termino_regular(40.1)[0], 'Venus');
  assert.deepEqual(termino_regular(40.1).slice(1), [1, 6.0, 12.0]);
  assert.equal(decanato_de(10.0)[0], 'Sol');
  assert.equal(decanato_de(10.0)[1], 1);
});

test('tabla de grados aportada por el usuario', () => {
  const filas = Array.from({ length: 360 }, (_, i) => [String(i), ...Array(18).fill('0')]);
  filas[0][4] = 'DecanoX'; filas[0][5] = '3'; filas[0][6] = 'Marte';
  filas[0][7] = 'Yang'; filas[0][8] = 'Siembra'; filas[0][10] = 'GenioY';
  filas[0][11] = '7'; filas[0][12] = 'Sol'; filas[0][13] = 'Yin';
  filas[0][14] = 'Jupiter';
  const rec = new Recursos({ grados: filas });
  assert.equal(ev('0 DECANO', carta, rec), 'DecanoX');
  assert.equal(ev('0 GENIO', carta, rec), 'GenioY');
  assert.equal(ev('0 N_GENIO', carta, rec), 7.0);
  assert.equal(ev('0 REG_PAR', carta, rec), 'Sol');
  assert.equal(ev('0 ESTACION', carta, rec), 'Siembra');
  assert.equal(ev('0 FAZPAR', carta, rec), 'Yang');
  assert.equal(ev('0 FAZ_GRADO', carta, rec), 'Yin');
  assert.equal(ev('0 TERMSID', carta, rec), 'Jupiter');
  assert.equal(ev('0 REG_DECANO', carta, rec), 'Marte');
  assert.equal(ev('0 N_DECANO', carta, rec), 3.0);
});

test('sin tabla de grados avisa', () => {
  const [vis, err] = ejecutar_modulo('$ X\n0 DECANO\n*r\ntexto\n', carta);
  assert.equal(vis.length, 0);
  assert.equal(err.length, 1);
  assert.match(err[0], /tabla de grados/);
});

test('72 genios con tabla aportada', () => {
  const rec = new Recursos({ genios72: [['01', 'VEHUIAH', 'VOLUNTAD']] });
  assert.equal(ev('0 GENIO72', carta, rec), 'VEHUIAH');
  assert.equal(ev('0 META_GENIO72', carta, rec), 'VOLUNTAD');
  assert.equal(num_genio72(0.0), 1);
  assert.equal(num_genio72(4.99), 1);
  assert.equal(num_genio72(5.0), 2);
});

test('partir_libro', () => {
  assert.deepEqual(partir_libro('# Titulo\n#\nuno\n#\ndos\n'), ['uno', 'dos']);
});

test('dos cartas: nombres y prefijos', () => {
  const a = copia(carta); a.nombre = 'Uno Ejemplo';
  const b = copia(carta); b.nombre = 'Dos Ejemplo';
  const mod = '\\VARS n1 n2 s2\n$ Dos cartas\nNOM1 n1 STO\nNOM2 n2 STO\n2: SOL SIGNO s2 STO\n1\n*@n1-@n2\n@n1 / @n2 \u00b7 signo 2: @s2\n';
  const [vis, err] = ejecutar_modulo(mod, a, { segunda: b });
  assert.deepEqual(err, []);
  assert.equal(vis[0].rotulo, 'Uno-Dos');
  assert.equal(vis[0].texto[0], 'Uno / Dos \u00b7 signo 2: 2');
});

test('armónicos: punto, carta, diferencia y conjunción', () => {
  assert.equal(punto_armonico(40.0, 2), 80.0);
  assert.equal(punto_armonico(350.0, 2), 340.0);
  assert.deepEqual(carta_armonica({ Sol: 10.0, Luna: 20.0 }, 3), { Sol: 30.0, Luna: 60.0 });
  assert.equal(diferencia_armonica(0.0, 90.0, 1), 90.0);
  assert.equal(diferencia_armonica(0.0, 90.0, 4), 0.0);
  assert.equal(conjuncion_armonica(0.0, 90.0, 4, 1.0), true);
  assert.equal(conjuncion_armonica(0.0, 90.0, 2, 1.0), false);
});

test('armónicos: curvas', () => {
  const fila = { Luna: 0, Mercurio: 0, Venus: 0, Sol: 0, Marte: 0, Jupiter: 0,
    Saturno: 0, Urano: 0, Neptuno: 0, Pluton: 0 };
  assert.deepEqual(curva([fila], 1), [1.0]);
  assert.deepEqual(curva([fila], 1, 'vector'), [1.0]);
  assert.deepEqual(curva([fila], 5, 'triangular', 8.0), [1.0]);
  const curvas = calcular_curvas([fila], { armonicos: [2, 3] });
  assert.deepEqual(Object.keys(curvas).map(Number).sort(), [2, 3]);
  assert.throws(() => curva([fila], 1, 'desconocida'));
});

test('Jones', () => {
  assert.equal(modelo_jones([0, 36, 72, 108, 144, 180, 216, 252, 288, 324]), 1);
  assert.equal(modelo_jones([0, 10, 20, 30, 40, 50, 60, 70, 80, 90]), 4);
});

test('texto_plano y error de pila', () => {
  assert.equal(texto_plano([{ titulo: 'T', rotulo: 'R', texto: ['a', 'b'] }]),
    '== T ==\n* R\na\nb\n');
  assert.throws(() => ev('+', carta), ErrorRPN);
});

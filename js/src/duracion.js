// duracion.js — duración de la vida (Aben Ragel, Libro VI): alcocoden y
// divisores de arco. Primitivas: ARCOASPECTO, TERMREG, TERMINI, TERMFIN,
// ALCOCODEN, ALCO_PTS, ALCO_ANIOS y DIVISORES.

import { a360 } from './carta.js';

export const ANIOS_MAYORES = { Sol: 120, Luna: 108, Mercurio: 76, Venus: 82,
  Marte: 66, Jupiter: 79, Saturno: 57 };

const ASPECTOS_DESTRUCTIVOS = [0.0, 90.0, 180.0];
const TABLA_ASPECTOS = [0.0, 60.0, 90.0, 120.0, 180.0];

const REGENTES = ['Marte', 'Venus', 'Mercurio', 'Luna', 'Sol', 'Mercurio',
  'Venus', 'Marte', 'Jupiter', 'Saturno', 'Saturno', 'Jupiter'];
const EXALTACIONES = { 0: 'Sol', 1: 'Luna', 3: 'Jupiter', 5: 'Mercurio',
  6: 'Saturno', 9: 'Marte', 11: 'Venus' };
const TRIPLICIDADES = { 0: ['Sol', 'Jupiter'], 1: ['Venus', 'Luna'],
  2: ['Saturno', 'Mercurio'], 3: ['Marte', 'Luna'] };
const ELEMENTO = [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3];
const CICLO_DECANOS = ['Marte', 'Sol', 'Venus', 'Mercurio', 'Luna', 'Saturno', 'Jupiter'];
export const SIGNOS = ['Aries', 'Tauro', 'Geminis', 'Cancer', 'Leo', 'Virgo',
  'Libra', 'Escorpio', 'Sagitario', 'Capricornio', 'Acuario', 'Piscis'];
const CLASICOS = ['Sol', 'Luna', 'Mercurio', 'Venus', 'Marte', 'Jupiter', 'Saturno'];

const posmod = (x) => ((x % 360) + 360) % 360;

export const signo_idx = (lon) => Math.floor(a360(lon) / 30) % 12;

export function arco_a_aspecto(hyleg_lon, planeta_lon, aspectos = ASPECTOS_DESTRUCTIVOS) {
  let mejor = 1e9;
  for (const ang of aspectos) {
    for (const s of [1.0, -1.0]) {
      let t = posmod(planeta_lon + s * ang - hyleg_lon);
      if (t <= 0.001) t = 360.0;
      if (t < mejor) mejor = t;
    }
  }
  return mejor;
}

export const planeta_del_termino = (lon, recursos) => recursos.termino_de(lon)[0];

export function bordes_del_termino(lon, recursos) {
  const r = recursos.termino_de(lon);
  return [r[1], r[2]];
}

export function alcocoden(hyleg_lon, planetas, diurno, recursos) {
  const s = signo_idx(hyleg_lon);
  const dec = Math.min(2, Math.floor((a360(hyleg_lon) % 30.0) / 10));
  const presentes = new Set(planetas);
  const pts = {};
  const sumar = (nombre, p) => {
    if (nombre && presentes.has(nombre)) pts[nombre] = (pts[nombre] || 0) + p;
  };
  sumar(REGENTES[s], 5);
  sumar(EXALTACIONES[s], 4);
  sumar(planeta_del_termino(hyleg_lon, recursos), 3);
  sumar(TRIPLICIDADES[ELEMENTO[s]][diurno ? 0 : 1], 2);
  sumar(CICLO_DECANOS[(s * 3 + dec) % 7], 1);
  let mejor = null;
  for (const nombre of Object.keys(pts)) {
    const p = pts[nombre];
    if (mejor === null || p > mejor[1]) mejor = [nombre, p];
  }
  if (mejor === null) return { nombre: null, pts: 0, anios: null };
  return { nombre: mejor[0], pts: mejor[1], anios: ANIOS_MAYORES[mejor[0]] ?? null };
}

function _dist_a_rango(p_lon, a, b) {
  const span = posmod(b - a) || 360.0;
  if (posmod(p_lon - a) < span) return 'cuerpo';
  let mejor = 1e9;
  for (const extremo of [a, b]) {
    for (const A of TABLA_ASPECTOS) {
      const d = Math.abs(posmod(p_lon - extremo) - A);
      if (d < mejor) mejor = d;
    }
  }
  return mejor <= 3.0 ? 'rayos' : null;
}

export function divisores_de_arco(hyleg_lon, arco_anios, planetas, recursos) {
  const secciones = [];
  let desde = 0.0;
  let guard = 0;
  while (desde < arco_anios - 1e-9 && guard < 240) {
    const lon_act = a360(hyleg_lon + desde);
    const s = signo_idx(lon_act);
    const grado = lon_act - s * 30.0;
    const r = recursos.termino_de(lon_act);
    const plan = r[0], fin = r[2];
    const hasta = Math.min(desde + (fin - grado), arco_anios);
    const lon_b = a360(lon_act + (hasta - desde));
    const participantes = [];
    for (const nombre of Object.keys(planetas)) {
      if (nombre === plan) continue;
      const rr = _dist_a_rango(planetas[nombre], lon_act, lon_b);
      if (rr) participantes.push(`${nombre} (${rr})`);
    }
    secciones.push({ planeta: plan, signo: SIGNOS[s], desde, hasta, participantes });
    desde = hasta;
    guard += 1;
  }
  return secciones;
}

export function planetas_de_carta(r) {
  const d = {};
  for (const q of r.posiciones) {
    if (CLASICOS.includes(q.factor) || q.factor === 'Nodo') d[q.factor] = q.longitud;
  }
  return d;
}

export function divisores_texto(hyleg_lon, arco_anios, planetas, recursos, maximo = 24) {
  const secs = divisores_de_arco(hyleg_lon, arco_anios, planetas, recursos);
  const lineas = [];
  for (const x of secs.slice(0, maximo)) {
    let l = `${x.planeta} ${x.desde.toFixed(1)}-${x.hasta.toFixed(1)} (${x.signo})`;
    if (x.participantes.length) l += ' - participa: ' + x.participantes.join(', ');
    lineas.push(l);
  }
  if (secs.length > maximo) lineas.push(`(y ${secs.length - maximo} tramos mas hasta el anareta)`);
  return lineas.join('\n');
}

export function alcocoden_texto(lon, planetas, diurno, recursos) {
  const al = alcocoden(lon, planetas, diurno, recursos);
  const [ini, fin] = bordes_del_termino(lon, recursos);
  const s = SIGNOS[signo_idx(lon)];
  if (!al.nombre) return 'Sin alcocoden claro entre los planetas.';
  return `${al.nombre} (${al.pts} puntos); anos mayores: ${al.anios}; termino del hileg: ${planeta_del_termino(lon, recursos)} (${ini}-${fin} de ${s})`;
}

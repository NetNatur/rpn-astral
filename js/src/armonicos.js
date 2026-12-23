// armonicos.js — funciones armónicas: posición armónica, conjunción armónica y
// harmogramas. Son las cuentas de la astrología armónica (el armónico n
// multiplica las longitudes por n); aquí no hay textos ni modelos originales
// de Armon, solo matemática.
//
// La librería NO calcula efemérides. Para muestrear posiciones a lo largo de
// unos días se le pasa una función leer_longitudes(jd) que devuelva las
// longitudes de los diez planetas (con Moira, con Meeus, con el motor que sea).

import { a360 } from './carta.js';

export const PLANETAS = ['Luna', 'Mercurio', 'Venus', 'Sol', 'Marte',
  'Jupiter', 'Saturno', 'Urano', 'Neptuno', 'Pluton'];

const _CLAVES_CORTAS = { Luna: 'l', Mercurio: 'h', Venus: 'v', Sol: 'e', Marte: 'm',
  Jupiter: 'j', Saturno: 's', Urano: 'u', Neptuno: 'n', Pluton: 'p' };

// Numeración de cuerpos de Swiss Ephemeris (la que usa el motor de Nucleus).
const _ID_CUERPO = { Luna: 1, Mercurio: 2, Venus: 3, Sol: 0, Marte: 4,
  Jupiter: 5, Saturno: 6, Urano: 7, Neptuno: 8, Pluton: 9 };

export const ONDAS = ['suave', 'vector', 'triangular', 'energia', 'barbault'];

// Colores clásicos de los armónicos 1..12 (los del harmograma de Nucleus)
export const COLORES = {
  1: '#000040', 2: '#ff8000', 3: '#00ff00', 4: '#ff0000',
  5: '#00ffff', 6: '#00a000', 7: '#ffd700', 8: '#ff0000',
  9: '#0040ff', 10: '#00b4b4', 11: '#ff00ff', 12: '#a0a0a0',
};

export const punto_armonico = (lon, n) => a360(Number(lon) * n);

export function carta_armonica(posiciones, n) {
  const out = {};
  for (const k of Object.keys(posiciones)) out[k] = punto_armonico(posiciones[k], n);
  return out;
}

export function diferencia_armonica(lon_a, lon_b, n) {
  let d = Math.abs(punto_armonico(lon_a, n) - punto_armonico(lon_b, n)) % 360;
  if (d > 180) d = 360 - d;
  return d;
}

export function conjuncion_armonica(lon_a, lon_b, n, orbe = 8.0) {
  return diferencia_armonica(lon_a, lon_b, n) <= orbe;
}

function _lon(fila, nombre) {
  for (const clave of [nombre, nombre.toLowerCase(), _CLAVES_CORTAS[nombre]]) {
    if (Object.prototype.hasOwnProperty.call(fila, clave)) return Number(fila[clave]);
  }
  throw new Error('falta la longitud de ' + nombre + ' en la fila de posiciones');
}

function _perfil(d, orbe, onda) {
  const x = d / orbe;
  if (onda === 'triangular') return Math.max(0, 1 - Math.abs(x));
  if (onda === 'energia') return Math.exp(-2 * x * x);
  if (onda === 'barbault') return Math.cos(Math.min(Math.PI / 2, Math.abs(x) * Math.PI / 2)) ** 2;
  return Math.exp(-x * x); // suave
}

// curva(posiciones, n, onda='suave', orbe=8)
// posiciones: lista de objetos {Sol: lon, Luna: lon, ...} (o claves cortas e,l,h...).
export function curva(posiciones, n, onda = 'suave', orbe = 8.0) {
  if (!ONDAS.includes(onda)) {
    throw new Error('onda desconocida: ' + onda + ' (usa una de ' + ONDAS.join(', ') + ')');
  }
  const out = [];
  for (const fila of posiciones) {
    if (onda === 'vector') {
      let re = 0, im = 0;
      for (const nombre of PLANETAS) {
        const a = n * _lon(fila, nombre) * Math.PI / 180;
        re += Math.cos(a); im += Math.sin(a);
      }
      out.push(Math.hypot(re, im) / PLANETAS.length);
    } else {
      let s = 0, c = 0;
      for (let i = 0; i < PLANETAS.length; i++) {
        for (let j = i + 1; j < PLANETAS.length; j++) {
          let t = (n * (_lon(fila, PLANETAS[i]) - _lon(fila, PLANETAS[j]))) % 360;
          if (t < 0) t += 360;
          const d = Math.min(t, 360 - t);
          s += _perfil(d, orbe, onda);
          c++;
        }
      }
      out.push(c ? s / c : 0);
    }
  }
  return out;
}

export function calcular_curvas(posiciones, opciones = {}) {
  const armonicos = opciones.armonicos || [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];
  const onda = opciones.onda || 'suave';
  const orbe = opciones.orbe === undefined ? 8.0 : opciones.orbe;
  const out = {};
  for (const n of armonicos) out[n] = curva(posiciones, n, onda, orbe);
  return out;
}

// --- muestreo de posiciones (para harmogramas) -----------------------------

// Días julianos equiespaciados de una ventana de `dias` días: n = max(2, round(dias*por_dia)),
// desde jd_inicio hasta jd_inicio + dias (ambos extremos incluidos).
export function fechas_jd(jd_inicio, dias, por_dia = 36) {
  const ini = Number(jd_inicio);
  const d = Number(dias);
  if (!(d > 0)) throw new Error('dias debe ser positivo');
  const n = Math.max(2, Math.round(d * Number(por_dia)));
  const out = [];
  for (let i = 0; i < n; i++) out.push(ini + d * i / (n - 1));
  return out;
}

// Muestrea las longitudes de los diez planetas en una ventana de días.
// leer_longitudes(jd) devuelve {Sol: lon, Luna: lon, ...} o claves cortas (e,l,h...).
// Puede ser síncrona o devolver una promesa. Devuelve filas {jd, Luna, ..., Pluton}.
export async function muestrear_posiciones(jd_inicio, dias, leer_longitudes, por_dia = 36) {
  const filas = [];
  for (const jd of fechas_jd(jd_inicio, dias, por_dia)) {
    const leidas = await leer_longitudes(jd);
    const fila = { jd };
    for (const nombre of PLANETAS) fila[nombre] = _lon(leidas, nombre);
    filas.push(fila);
  }
  return filas;
}

// Atajo: { posiciones, curvas, n } a partir de una serie de posiciones.
export function calcular_harmograma(posiciones, opciones = {}) {
  return { posiciones, curvas: calcular_curvas(posiciones, opciones), n: posiciones.length };
}

// Muestreo con un motor tipo Nucleus (motor.swe.calc(jd, bodyId, {flags}) -> {longitude}).
// El motor puede ser el de Nucleus (Meeus/VSOP87) o cualquier objeto con esa superficie.
export async function posiciones_con_motor(motor, tjd, opciones = {}) {
  const dias = opciones.dias === undefined ? 7 : opciones.dias;
  const ndp = opciones.ndp === undefined ? 36 : opciones.ndp;
  const anio = opciones.anio === undefined ? new Date().getFullYear() : opciones.anio;
  const jdInicio = opciones.tjdInicio === undefined ? tjd - dias / 2 : opciones.tjdInicio;
  if (motor.asegurar) {
    try { await motor.asegurar(anio); } catch (e) { /* opcional */ }
    try { await motor.asegurar(anio + 1); } catch (e) { /* opcional */ }
  }
  const jds = fechas_jd(jdInicio, dias, ndp);
  let lote = null;
  if (motor.swe && typeof motor.swe.calcLote === 'function') {
    try {
      const items = [];
      for (const jd of jds) for (const nombre of PLANETAS) items.push({ jd, body: _ID_CUERPO[nombre] });
      lote = motor.swe.calcLote(items, { flags: 256 });
    } catch (e) { lote = null; }
  }
  const out = [];
  let idx = 0;
  for (const jd of jds) {
    const row = { jd };
    for (const nombre of PLANETAS) {
      if (lote) { row[nombre] = lote[idx++].longitude; continue; }
      try {
        row[nombre] = motor.swe.calc(jd, _ID_CUERPO[nombre], { flags: 256 }).longitude;
      } catch (e) {
        row[nombre] = 0;
      }
    }
    out.push(row);
  }
  return out;
}

// Muestreo con motor + curvas en una llamada: { posiciones, curvas, n }.
export async function calcular_harmograma_motor(motor, tjd, opciones = {}) {
  const posiciones = await posiciones_con_motor(motor, tjd, opciones);
  return { posiciones, curvas: calcular_curvas(posiciones, opciones), n: posiciones.length };
}

// --- dibujo ---------------------------------------------------------------

// Dibuja las curvas en un canvas 2D (navegador). Devuelve { maxv, nPuntos, activos }.
export function dibujar(canvas, curvas, opciones = {}) {
  const ctx = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height;
  const pad = opciones.pad ?? 30;
  const colores = opciones.colores || COLORES;
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = opciones.fondo || '#ffffff';
  ctx.fillRect(0, 0, W, H);

  // rejilla
  ctx.strokeStyle = opciones.rejilla || '#ececec';
  ctx.lineWidth = 1;
  for (let k = 0; k <= 6; k++) {
    const y = pad + (H - 2 * pad) * k / 6;
    ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(W - pad, y); ctx.stroke();
  }

  const activos = Object.keys(curvas).map(Number).sort((a, b) => a - b);
  let maxv = 0;
  for (const n of activos) for (const v of curvas[n]) if (v > maxv) maxv = v;
  if (maxv <= 0) maxv = 1;
  const nPuntos = activos.length ? Math.max(...activos.map((n) => curvas[n].length)) : 0;
  const xs = (i) => pad + (W - 2 * pad) * i / Math.max(1, nPuntos - 1);
  const ys = (v) => H - pad - (H - 2 * pad) * v / maxv;

  ctx.lineWidth = opciones.grosor ?? 1.4;
  for (const n of activos) {
    const vals = curvas[n];
    ctx.strokeStyle = colores[n] || '#000';
    ctx.beginPath();
    vals.forEach((v, i) => {
      const x = xs(i), y = ys(v);
      if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y);
    });
    ctx.stroke();
  }
  return { maxv, nPuntos, activos };
}

// Dibujo del harmograma como SVG (texto), sin dependencias (sirve en Node y navegador).
// curvas: {n: [valores...]}; opciones: ancho(1200), alto(620), margen(30), colores, fondo, rejilla, grosor.
export function svg_harmograma(curvas, opciones = {}) {
  const W = opciones.ancho ?? 1200;
  const H = opciones.alto ?? 620;
  const pad = opciones.margen ?? 30;
  const colores = opciones.colores || COLORES;
  const fondo = opciones.fondo || '#ffffff';
  const rejilla = opciones.rejilla || '#ececec';
  const grosor = opciones.grosor ?? 1.4;

  const activos = Object.keys(curvas).map(Number).sort((a, b) => a - b);
  let maxv = 0, npts = 0;
  for (const k of activos) {
    const vals = curvas[k] || [];
    npts = Math.max(npts, vals.length);
    for (const v of vals) if (v > maxv) maxv = v;
  }
  if (maxv <= 0) maxv = 1;

  const xs = (i) => pad + (W - 2 * pad) * i / Math.max(1, npts - 1);
  const ys = (v) => H - pad - (H - 2 * pad) * v / maxv;
  const f = (x) => Number(x).toFixed(2);

  const partes = [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">`,
    `<rect width="${W}" height="${H}" fill="${fondo}"/>`,
  ];
  for (let k = 0; k <= 6; k++) {
    const yy = pad + (H - 2 * pad) * k / 6;
    partes.push(`<line x1="${f(pad)}" y1="${f(yy)}" x2="${f(W - pad)}" y2="${f(yy)}" stroke="${rejilla}" stroke-width="1"/>`);
  }
  for (const k of activos) {
    const vals = curvas[k] || [];
    if (!vals.length) continue;
    const puntos = vals.map((v, i) => `${f(xs(i))},${f(ys(v))}`).join(' ');
    partes.push(`<polyline fill="none" stroke="${colores[k] || '#000000'}" stroke-width="${f(grosor)}" points="${puntos}"/>`);
  }
  partes.push('</svg>');
  return partes.join('\n');
}

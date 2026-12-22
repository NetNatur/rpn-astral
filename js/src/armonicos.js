// armonicos.js — funciones armónicas: posición armónica, conjunción armónica y
// harmogramas. Son las cuentas de la astrología armónica (el armónico n
// multiplica las longitudes por n); aquí no hay textos ni modelos originales
// de Armon, solo matemática.

import { a360 } from './carta.js';

export const PLANETAS = ['Luna', 'Mercurio', 'Venus', 'Sol', 'Marte',
  'Jupiter', 'Saturno', 'Urano', 'Neptuno', 'Pluton'];

const _CLAVES_CORTAS = { Luna: 'l', Mercurio: 'h', Venus: 'v', Sol: 'e', Marte: 'm',
  Jupiter: 'j', Saturno: 's', Urano: 'u', Neptuno: 'n', Pluton: 'p' };

export const ONDAS = ['suave', 'vector', 'triangular', 'energia', 'barbault'];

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

// tablas.js — tablas y libros que usa el lenguaje, y el objeto Recursos.
//
// El paquete NO distribuye los datos de terceros (la tabla de grados de Marga
// —Margarita Núñez—, los 72 genios con sus significados ni los libros de frases
// de Kepler): se los pasa el usuario a Recursos. Solo viaja incorporada la
// tabla tradicional de términos egipcios, que necesitan las primitivas de
// términos y duración.

import { a360 } from './carta.js';
import { ErrorRPN } from './errores.js';

export const SIGNOS = ['Aries', 'Tauro', 'Geminis', 'Cancer', 'Leo', 'Virgo',
  'Libra', 'Escorpio', 'Sagitario', 'Capricornio', 'Acuario', 'Piscis'];

export const CICLO_DECANOS = ['Marte', 'Sol', 'Venus', 'Mercurio', 'Luna', 'Saturno', 'Jupiter'];

const _REGENTE_SIGNO = ['Marte', 'Venus', 'Mercurio', 'Luna', 'Sol', 'Mercurio',
  'Venus', 'Marte', 'Jupiter', 'Saturno', 'Saturno', 'Jupiter'];

// Terminos egipcios: grados FIN de cada tramo y su regente (5 tramos por signo).
export const DEFAULT_TERMINOS = `# Terminos (egipcios) por signo: grados FIN de cada tramo y su regente.
# Formato: signo | Planeta fin, Planeta fin, ... (5 por signo)
Aries       | Jupiter 6, Venus 12, Mercurio 20, Marte 25, Saturno 30
Tauro       | Venus 8, Mercurio 14, Jupiter 22, Saturno 27, Marte 30
Geminis     | Mercurio 6, Jupiter 12, Venus 17, Saturno 24, Marte 30
Cancer      | Marte 7, Venus 13, Mercurio 19, Jupiter 26, Saturno 30
Leo         | Jupiter 6, Venus 11, Saturno 18, Mercurio 24, Marte 30
Virgo       | Mercurio 7, Venus 17, Jupiter 21, Marte 28, Saturno 30
Libra       | Saturno 6, Mercurio 14, Jupiter 21, Venus 28, Marte 30
Escorpio    | Marte 7, Venus 11, Mercurio 19, Jupiter 24, Saturno 30
Sagitario   | Jupiter 12, Venus 17, Mercurio 21, Saturno 26, Marte 30
Capricornio | Mercurio 7, Jupiter 14, Venus 22, Saturno 26, Marte 30
Acuario     | Venus 6, Mercurio 13, Jupiter 20, Marte 26, Saturno 30
Piscis      | Venus 12, Jupiter 16, Mercurio 19, Marte 28, Saturno 30
`;

export function partir_libro(texto) {
  const t = String(texto).replace(/\r\n/g, '\n').replace(/\r/g, '\n');
  let lista = t.split('\n#\n').map((x) => x.trim()).filter(Boolean);
  if (lista.length && lista[0].startsWith('#')) lista = lista.slice(1);
  return lista;
}

export function cargar_terminos(texto) {
  const tabla = {};
  let signo = 0;
  for (const linea of String(texto).replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n')) {
    const s = linea.trim();
    if (!s || s.startsWith('#') || !s.includes('|')) continue;
    const resto = s.slice(s.indexOf('|') + 1);
    const tramos = [];
    for (const trozo of resto.split(',')) {
      const partes = trozo.trim().split(/\s+/);
      if (partes.length < 2) continue;
      const fin = Number(partes[1]);
      if (Number.isNaN(fin)) continue;
      tramos.push([partes[0], fin]);
    }
    if (tramos.length) { tabla[signo] = tramos; signo += 1; }
  }
  return tabla;
}

export function cargar_grados_csv(texto) {
  let filas = [];
  for (const linea of String(texto).replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n')) {
    if (!linea.trim()) continue;
    filas.push(linea.split(';').map((c) => c.trim()));
  }
  if (filas.length && !/^\s*-?\d/.test(filas[0][0])) filas = filas.slice(1);
  return filas;
}

export function cargar_genios72_txt(texto) {
  const lista = [];
  for (const linea of String(texto).replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n')) {
    const p = linea.trim().split(/\s+/);
    if (p.length >= 2) lista.push([p[0], p[1], p.slice(2).join(' ')]);
  }
  return lista;
}

// --- terminos regulares: el 5.o armonico (5 tramos iguales de 6 grados) ---
export function termino_regular(lon) {
  lon = a360(lon);
  const signo = Math.floor(lon / 30);
  let tramo = Math.floor((lon - signo * 30) / 6);
  if (tramo > 4) tramo = 4;
  const signo_h5 = (5 * signo + tramo) % 12;
  const planeta = _REGENTE_SIGNO[signo_h5];
  return [planeta, tramo, tramo * 6.0, tramo * 6.0 + 6.0];
}

export function decanato_de(lon) {
  lon = a360(lon);
  const i = Math.floor(lon / 10);
  const ini = (i * 10.0) % 30.0;
  return [CICLO_DECANOS[i % 7], i, ini, ini + 10.0];
}

export const par_de = (lon) => CICLO_DECANOS[Math.floor(a360(lon) / 2) % 7];

export const num_genio72 = (lon) => Math.floor(a360(lon) / 5) + 1;

export class Recursos {
  // Recursos({ terminos, grados, genios72, libros, modulos })
  constructor(opciones = {}) {
    const { terminos, grados, genios72, libros, modulos } = opciones;
    if (terminos === undefined || terminos === null) this.terminos = cargar_terminos(DEFAULT_TERMINOS);
    else if (typeof terminos === 'string') this.terminos = cargar_terminos(terminos);
    else {
      this.terminos = {};
      for (const k of Object.keys(terminos)) {
        this.terminos[Number(k)] = terminos[k].map((x) => [x[0], Number(x[1])]);
      }
    }
    this.grados = typeof grados === 'string' ? cargar_grados_csv(grados) : (grados || null);
    this.genios72 = typeof genios72 === 'string' ? cargar_genios72_txt(genios72) : (genios72 || null);
    this.libros = {};
    for (const nombre of Object.keys(libros || {})) {
      const v = libros[nombre];
      this.libros[String(nombre).toLowerCase()] = typeof v === 'string' ? partir_libro(v) : Array.from(v);
    }
    this.modulos = { ...(modulos || {}) };
    this._modulos_low = {};
    for (const k of Object.keys(this.modulos)) this._modulos_low[String(k).toLowerCase()] = this.modulos[k];
  }

  libro(nombre) {
    const nom = String(nombre).toLowerCase();
    if (!Object.prototype.hasOwnProperty.call(this.libros, nom)) {
      throw new ErrorRPN("FRASE: no hay libro de frases '" + nom + "' cargado");
    }
    return this.libros[nom];
  }

  modulo(nombre) {
    if (Object.prototype.hasOwnProperty.call(this.modulos, nombre)) return this.modulos[nombre];
    const v = this._modulos_low[String(nombre).toLowerCase()];
    return v === undefined ? null : v;
  }

  termino_de(lon) {
    lon = a360(lon);
    const signo = Math.floor(lon / 30);
    const grados = lon - signo * 30;
    const tramos = this.terminos[signo];
    if (!tramos || !tramos.length) throw new ErrorRPN('la tabla de terminos no tiene el signo ' + signo);
    let ini = 0.0;
    for (const [planeta, fin] of tramos) {
      if (grados < fin - 1e-9) return [planeta, ini, fin];
      ini = fin;
    }
    const [planeta, fin] = tramos[tramos.length - 1];
    return [planeta, ini, fin];
  }

  _campo(grado, i) {
    if (!this.grados || !this.grados.length) {
      throw new ErrorRPN('esta primitiva necesita la tabla de grados: pasala en Recursos({grados})');
    }
    const fila = this.grados[((Math.round(grado) % 360) + 360) % 360];
    return String(fila[i]).trim();
  }

  decano(grado) { return this._campo(grado, 4); }
  genio_par(grado) { return this._campo(grado, 10); }
  estacion(grado) { return this._campo(grado, 8); }
  termino_sideral(grado) { return this._campo(grado, 14); }
  num_decanato(grado) { return parseInt(this._campo(grado, 5), 10); }
  regente_decano(grado) { return this._campo(grado, 6); }
  faz_decano(grado) { return this._campo(grado, 7); }
  num_genio(grado) { return parseInt(this._campo(grado, 11), 10); }
  regente_par(grado) { return this._campo(grado, 12); }
  faz_grado(grado) { return this._campo(grado, 13); }

  _genio72_fila(lon) {
    if (!this.genios72 || !this.genios72.length) {
      throw new ErrorRPN('esta primitiva necesita los 72 genios: pasalos en Recursos({genios72})');
    }
    const i = num_genio72(lon) - 1;
    if (i < 0 || i >= this.genios72.length) throw new ErrorRPN('genio 72 fuera de la tabla: ' + (i + 1));
    return this.genios72[i];
  }

  genio72(lon) { return this._genio72_fila(lon)[1]; }
  meta_genio72(lon) { return this._genio72_fila(lon)[2]; }
}

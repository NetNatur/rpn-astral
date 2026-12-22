// interprete.js — intérprete del lenguaje de módulos *.RPN (emulador de Kepler 4.0).
//
// Uso básico:
//   import { ejecutar_modulo, texto_plano } from 'rpn-astral';
//   const [visibles, errores] = ejecutar_modulo(modulo, carta, { recursos });
//
// La carta es un objeto JSON (ver docs/carta-json.md); el intérprete no calcula
// posiciones: las recibe. Un módulo tiene párrafos que empiezan por $, código
// RPN (pila), rótulo con * y texto.

import { SIGNOS, ORBES, a360, texto_sg, domitud, casa_de_domitud,
  casa_por_cuspides, normalizar_carta } from './carta.js';
import { ErrorRPN } from './errores.js';
import * as _tab from './tablas.js';
import * as _dur from './duracion.js';
import { modelo_jones } from './jones.js';

const hasOwn = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
const posmod = (x) => ((x % 360) + 360) % 360;
const norm = (t) => t.replace(/\r\n/g, '\n').replace(/\r/g, '\n');

const COMPARACIONES = {
  '=': (a, b) => a === b, '<': (a, b) => a < b, '>': (a, b) => a > b,
  '<=': (a, b) => a <= b, '>=': (a, b) => a >= b, '<>': (a, b) => a !== b,
};

const ASPECTOS_ESP = { CONJUNCION: 0, SEMISEXTIL: 30, SEXTIL: 60, CUADRATURA: 90,
  TRIGONO: 120, QUINCUNCIO: 150, OPOSICION: 180 };

// --- Dignidades clasicas ---
const REGENTES = ['Marte', 'Venus', 'Mercurio', 'Luna', 'Sol', 'Mercurio',
  'Venus', 'Marte', 'Jupiter', 'Saturno', 'Saturno', 'Jupiter'];
const DISPLAY = { Sol: 'Sol', Luna: 'Luna', Mercurio: 'Mercurio', Venus: 'Venus',
  Marte: 'Marte', Jupiter: 'Jupiter', Saturno: 'Saturno', Urano: 'Urano',
  Neptuno: 'Neptuno', Pluton: 'Pluton', ASC: 'Ascend.', MC: 'M. Cielo',
  DESC: 'Descen.', IC: 'F. Cielo' };
const VALORES_ARBOL = { PLUTON: 1, NEPTUNO: 2, URANO: 3, SATURNO: 4, JUPITER: 5,
  MARTE: 6, SOL: 7, VENUS: 8, MERCURIO: 9, LUNA: 10 };
const DOMICILIOS = { 'Sol': [4], 'Luna': [3], 'Mercurio': [2, 5], 'Venus': [1, 6],
  'Marte': [0, 7], 'Jupiter': [8, 11], 'Saturno': [9, 10] };
const EXALTACIONES = { 'Sol': 0, 'Luna': 1, 'Mercurio': 5, 'Venus': 11,
  'Marte': 9, 'Jupiter': 3, 'Saturno': 6 };
const TRIPLICIDADES = { 0: ['Sol', 'Jupiter'], 1: ['Venus', 'Luna'],
  2: ['Saturno', 'Mercurio'], 3: ['Marte', 'Marte'] };
const ESCALA = { domicilio: 5.0, exaltacion: 4.0, termino: 3.0, triplicidad: 2.0, faz: 1.0 };

// --- Dialectos: tabla de traduccion por familia (token -> token canonico) ---
export const DIALECTOS = {
  v0: {},
  kepler: { SEXT: 'SEXTIL', CUAD: 'CUADRATURA', TRIG: 'TRIGONO', OPOS: 'OPOSICION',
    QUIN: 'QUINCUNCIO', SMSX: 'SEMISEXTIL', ZERO: '0', PHS: 'CASA' },
  xli: {},
  armon: {},
};

export class Pila {
  constructor() { this.v = []; }
  push(x) { this.v.push(x); }
  pop() { if (!this.v.length) throw new ErrorRPN('la pila esta vacia'); return this.v.pop(); }
  arriba() { return this.v.length ? this.v[this.v.length - 1] : null; }
  vacia() { return this.v.length === 0; }
}

class VarRef {
  constructor(ctx, nombre) { this.ctx = ctx; this.nombre = nombre; }
  get valor() { const v = this.ctx.vars[this.nombre]; return v === undefined ? 0.0 : v; }
}

export class Contexto {
  // Puede llevar DOS cartas (para sinastría / revolución solar): los tokens `1:` y `2:`
  // eligen cuál está activa (por defecto la primera).
  constructor(r, recursos, r2) {
    this.recursos = recursos || new _tab.Recursos();
    this.datos = (r2 !== undefined && r2 !== null) ? [r, r2] : [r];
    this.carta = 0;
    this.vars = {};
    this.factores = this._montarFactores(r);
    this.factores2 = (r2 !== undefined && r2 !== null) ? this._montarFactores(r2) : null;
    this.memoria = {};
  }

  _montarFactores(r) {
    const factores = {};
    for (const f of r.posiciones) factores[f.factor.toUpperCase()] = { ...f };
    for (const p of r.partes) {
      const tok = p.token;
      if (tok) {
        factores[tok] = {
          factor: tok, longitud: p.longitud, posicion: p.posicion, signo: p.signo,
          casa_domitud: p.casa_domitud, casa_cuspides: p.casa_cuspides,
          latitud: 0.0, declinacion: p.declinacion, velocidad: 0.0, sentido: 'D',
        };
      }
    }
    const s = r.resumen;
    const cuspides = r.casas.map((c) => c.longitud);
    for (const [tok, lon] of [['ASC', s.asc], ['MC', s.mc], ['DESC', a360(s.asc + 180)], ['IC', a360(s.mc + 180)]]) {
      const dom = domitud(s.armc, r.datos.lat, s.eps, lon, 0);
      factores[tok] = {
        factor: tok, longitud: lon, posicion: texto_sg(lon),
        signo: SIGNOS[Math.floor(lon / 30)],
        casa_domitud: dom !== null ? casa_de_domitud(dom) : null,
        casa_cuspides: casa_por_cuspides(lon, cuspides),
        latitud: 0.0, declinacion: null, velocidad: 0.0, sentido: 'D',
      };
    }
    return factores;
  }

  get activo() { return this.datos[this.carta]; }

  fact(nombre) {
    const tabla = this.carta === 0 ? this.factores : this.factores2;
    return tabla && hasOwn(tabla, nombre) ? tabla[nombre] : null;
  }
}

function _es_numero(t) {
  if (typeof t !== 'string' || t.trim() === '') return false;
  return !Number.isNaN(Number(t));
}

function _v(x) {
  if (x instanceof VarRef) return x.valor;
  return typeof x === 'number' ? x : 1.0;
}

function _fmt_var(v) {
  if (v instanceof VarRef) v = v.valor;
  if (v !== null && typeof v === 'object') return String(v.factor === undefined ? '?' : v.factor);
  if (typeof v === 'string') return v;
  const x = Number(v);
  if (Number.isNaN(x)) return String(v);
  if (Math.abs(x - Math.round(x)) < 1e-9) return String(Math.round(x));
  return x.toFixed(2).replace(/0+$/, '').replace(/\.$/, '');
}

function _interpolar(texto, ctx) {
  return texto.replace(/@([A-Za-z_][A-Za-z0-9_]*)/g, (todo, nom0) => {
    const nom = nom0.toLowerCase();
    if (hasOwn(ctx.vars, nom)) return _fmt_var(ctx.vars[nom]);
    return todo;
  });
}

export function leer_vars(texto) {
  const nombres = [];
  for (const linea of norm(texto).split('\n')) {
    const s = linea.trim();
    if (s.startsWith('$')) break;
    if (s.toUpperCase().startsWith('\\VARS')) {
      nombres.push(...s.slice(5).split(/\s+/).filter(Boolean));
    }
  }
  return nombres.map((n) => n.toLowerCase());
}

function _lon(x) { return (x !== null && typeof x === 'object') ? x.longitud : Number(x); }

function _dec(x) {
  if (x !== null && typeof x === 'object') {
    return x.declinacion == null ? 999.0 : Number(x.declinacion);
  }
  return Number(x);
}

function _campo(op, f) {
  if (f === null || typeof f !== 'object') {
    throw new ErrorRPN(`${op} necesita un factor (no un numero)`);
  }
  if (op === 'SIGNO') return Math.floor(f.longitud / 30) + 1;
  if (op === 'GRADO') return ((f.longitud % 30) + 30) % 30;
  if (op === 'LON') return f.longitud;
  if (op === 'CASA') return Number(f.casa_domitud || 0);
  if (op === 'CASAC') return Number(f.casa_cuspides || 0);
  if (op === 'LAT') return Number(f.latitud || 0.0);
  if (op === 'DECL') return Number(f.declinacion || 0.0);
  if (op === 'VEL') return Number(f.velocidad || 0.0);
  if (op === 'RETRO') return f.sentido === 'R' ? 1.0 : 0.0;
  throw new ErrorRPN(`campo desconocido ${op}`);
}

function _signo_idx(f) {
  if (f === null || typeof f !== 'object') {
    throw new ErrorRPN('aqui hace falta un factor (no un numero)');
  }
  return Math.floor(f.longitud / 30);
}

function _nombre(f) { return (f !== null && typeof f === 'object') ? f.factor : null; }

function _es_dignidad(planeta, tipo, f, diurno) {
  const sig = _signo_idx(f);
  if (tipo === 'domicilio') return (DOMICILIOS[planeta] || []).includes(sig) ? 1.0 : 0.0;
  if (tipo === 'exaltacion') return EXALTACIONES[planeta] === sig ? 1.0 : 0.0;
  if (tipo === 'detrimento') {
    return (DOMICILIOS[planeta] || []).some((d) => ((d + 6) % 12) === sig) ? 1.0 : 0.0;
  }
  if (tipo === 'caida') {
    return (EXALTACIONES[planeta] !== undefined
      && ((EXALTACIONES[planeta] + 6) % 12) === sig) ? 1.0 : 0.0;
  }
  if (tipo === 'triplicidad') {
    const pareja = TRIPLICIDADES[sig % 4];
    return pareja[diurno ? 0 : 1] === planeta ? 1.0 : 0.0;
  }
  if (tipo === 'termino') return _tab.termino_regular(f.longitud)[0] === planeta ? 1.0 : 0.0;
  if (tipo === 'faz') return _tab.decanato_de(f.longitud)[0] === planeta ? 1.0 : 0.0;
  throw new ErrorRPN(`dignidad desconocida ${tipo}`);
}

function _aspecto(a, b) {
  let dif = posmod(b - a);
  if (dif > 180) dif = 360 - dif;
  for (const ang of Object.keys(ORBES).map(Number)) {
    if (Math.abs(dif - ang) <= ORBES[ang]) return ang;
  }
  return 0;
}

const DIEZ = ['Sol', 'Luna', 'Mercurio', 'Venus', 'Marte', 'Jupiter', 'Saturno',
  'Urano', 'Neptuno', 'Pluton'];

function _ejecutar_token(tok, pila, ctx, dialecto) {
  const arriba = _es_numero(tok) ? tok : tok.toUpperCase();
  if (_es_numero(tok)) { pila.push(Number(tok)); return; }
  if (tok === '1:') { ctx.carta = 0; return; }
  if (tok === '2:') {
    if (ctx.datos.length < 2) throw new ErrorRPN('2: sin segunda carta cargada');
    ctx.carta = 1;
    return;
  }
  const fAct = ctx.fact(arriba);
  if (fAct !== null) { pila.push(fAct); return; }
  if (hasOwn(ctx.vars, arriba.toLowerCase())) {
    pila.push(new VarRef(ctx, arriba.toLowerCase()));
    return;
  }
  if (arriba === 'DUP') {
    const x = pila.pop(); pila.push(x); pila.push(x);
  } else if (arriba === 'POP') {
    pila.pop();
  } else if (arriba === 'SWAP') {
    const b = pila.pop(); const a = pila.pop(); pila.push(b); pila.push(a);
  } else if (arriba === 'STO') {
    const celda = pila.pop();
    if (celda instanceof VarRef) ctx.vars[celda.nombre] = pila.pop();
    else ctx.memoria[Math.trunc(celda)] = pila.pop();
  } else if (arriba === 'RCL') {
    const celda = pila.pop();
    if (celda instanceof VarRef) pila.push(celda.valor);
    else pila.push(ctx.memoria[Math.trunc(celda)] === undefined ? 0.0 : ctx.memoria[Math.trunc(celda)]);
  } else if (arriba === '+' || arriba === '-' || arriba === '*' || arriba === '/') {
    const b = Number(_v(pila.pop()));
    const a = Number(_v(pila.pop()));
    if (arriba === '+') pila.push(a + b);
    else if (arriba === '-') pila.push(a - b);
    else if (arriba === '*') pila.push(a * b);
    else pila.push(b !== 0 ? a / b : 0.0);
  } else if (arriba === 'MOD') {
    const b = Number(_v(pila.pop()));
    const a = Number(_v(pila.pop()));
    pila.push(b !== 0 ? a - b * Math.floor(a / b) : 0.0);
  } else if (arriba === 'FLOOR') {
    pila.push(Math.floor(Number(_v(pila.pop()))));
  } else if (arriba === 'ARCSEG') {
    const b = _lon(pila.pop());
    const a = _lon(pila.pop());
    pila.push(Math.floor(posmod(b - a) * 3600 + 0.5));
  } else if (arriba === 'ARBOL') {
    const f = pila.pop();
    const v = (f !== null && typeof f === 'object') && f.factor
      ? VALORES_ARBOL[f.factor.toUpperCase()] : undefined;
    if (v === undefined) throw new ErrorRPN('ARBOL: el factor no esta en el Arbol: ' + (f && f.factor));
    pila.push(v);
  } else if (arriba === 'MEJ') {
    const diez = ['Sol', 'Luna', 'Mercurio', 'Venus', 'Marte', 'Jupiter', 'Saturno', 'Urano', 'Neptuno', 'Pluton'];
    const lons = diez.map((n) => {
      const f = ctx.fact(n.toUpperCase());
      if (!f) throw new ErrorRPN('MEJ: falta el factor ' + n);
      return f.longitud;
    });
    pila.push(modelo_jones(lons));
  } else if (arriba === 'ASPEN') {
    // Aspecto entre dos puntos (de cartas distintas) al estilo S_PAREJA:
    //   P Q modo ASPEN -> 1 si hay aspecto del conjunto; fija p1/a3/p2.
    // Orbes calibrados 9/10-oct-2026 (A&P + M&C): conj/opos 12, trig 8, cuad 6, sext 4.
    const modo = Math.trunc(Number(_v(pila.pop())));
    const q = pila.pop();
    const p = pila.pop();
    let dif = Math.abs(_lon(p) - _lon(q)) % 360;
    if (dif > 180) dif = 360 - dif;
    const conjuntos = {
      1: [[0, 'CONJ', 12], [120, 'TRIG', 8], [60, 'SEXT', 4]],
      2: [[120, 'TRIG', 8], [60, 'SEXT', 4]],
      3: [[90, 'CUAD', 6], [180, 'OPOS', 12]],
      4: [[0, 'CONJ', 12], [90, 'CUAD', 6], [180, 'OPOS', 12]],
      5: [[120, 'TRIG', 8], [60, 'SEXT', 4]],
      6: [[0, 'CONJ', 12]],
      7: [[180, 'OPOS', 12]],
      8: [[90, 'CUAD', 6]],
      9: [[90, 'CUAD', 7.5], [180, 'OPOS', 12]],
      10: [[0, 'CONJ', 12], [90, 'CUAD', 7.5], [180, 'OPOS', 12]],
      11: [[90, 'CUAD', 7.5]],
    };
    let hallado = null;
    for (const [ang, nombre, lim] of (conjuntos[modo] || [])) {
      if (Math.abs(dif - ang) <= lim) { hallado = nombre; break; }
    }
    if (hallado) {
      const np = _nombre(p);
      const nq = _nombre(q);
      ctx.vars.p1 = DISPLAY[np] || np;
      ctx.vars.p2 = DISPLAY[nq] || nq;
      ctx.vars.a3 = hallado;
      pila.push(1.0);
    } else {
      pila.push(0.0);
    }
  } else if (arriba === 'NOM1' || arriba === 'NOM2') {
    const idx = arriba === 'NOM1' ? 0 : 1;
    if (idx >= ctx.datos.length) throw new ErrorRPN(arriba + ': sin segunda carta cargada');
    const nom = String((ctx.datos[idx].datos && ctx.datos[idx].datos.nombre) || '').trim();
    pila.push(nom ? nom.split(/\s+/)[0] : (idx === 0 ? 'uno' : 'dos'));
  } else if (arriba === 'CASARET') {
    // Casa con el retraso del curso (-5 grados; los puntos se adelantan 5).
    const f = pila.pop();
    const cuspides = ctx.activo.casas.map((c) => c.longitud);
    pila.push(casa_por_cuspides(_lon(f) + 5.0, cuspides));
  } else if (arriba === 'DECL') {
    const f = pila.pop();
    if (f === null || typeof f !== 'object' || f.declinacion === null || f.declinacion === undefined) {
      throw new ErrorRPN('DECL: el factor no tiene declinacion');
    }
    pila.push(Number(f.declinacion));
  } else if (arriba === 'SEXOV') {
    const s = String((ctx.datos[0].datos && ctx.datos[0].datos.sexo) || '').trim().toUpperCase();
    if (s.startsWith('V')) pila.push(1.0);
    else if (s.startsWith('H') || s.startsWith('M')) pila.push(0.0);
    else throw new ErrorRPN("SEXOV: la carta no tiene sexo (campo 'sexo': V/H)");
  } else if (arriba === 'WSEL') {
    const flag = _v(pila.pop());
    const w2 = _v(pila.pop());
    const w1 = _v(pila.pop());
    pila.push(flag ? w1 : w2);
  } else if (arriba === 'EN1' || arriba === 'EN2') {
    const f = pila.pop();
    const idx = arriba === 'EN1' ? 0 : 1;
    if (idx >= ctx.datos.length) throw new ErrorRPN(arriba + ': sin segunda carta');
    const tabla = idx === 0 ? ctx.factores : ctx.factores2;
    const nm = _nombre(f) ? _nombre(f).toUpperCase() : null;
    const f2 = tabla && nm ? tabla[nm] : null;
    if (!f2) throw new ErrorRPN(arriba + ': no encuentro ' + _nombre(f) + ' en la carta ' + (idx + 1));
    pila.push(f2);
  } else if (arriba === 'CASADOM5') {
    const f = pila.pop();
    const r = ctx.activo;
    const dom = domitud(r.resumen.armc, r.datos.lat, r.resumen.eps, _lon(f), 0);
    if (dom === null) throw new ErrorRPN('CASADOM5: domitud no definida (punto circumpolar)');
    pila.push(casa_de_domitud((dom - 5 + 360) % 360));
  } else if (arriba === 'CASADOM1' || arriba === 'CASADOM2') {
    const x = pila.pop();
    const r = ctx.datos[arriba === 'CASADOM1' ? 0 : 1];
    const dom = domitud(r.resumen.armc, r.datos.lat, r.resumen.eps, _lon(x), 0);
    if (dom === null) throw new ErrorRPN(arriba + ': domitud no definida (punto circumpolar)');
    pila.push(casa_de_domitud(dom));
  } else if (arriba === 'SUSTITUYE') {
    const frase = String(ctx.vars.frase || '');
    const n1 = ctx.vars.n1 || 'uno';
    const n2 = ctx.vars.n2 || 'dos';
    const flip = _v(ctx.vars.flipn || 0);
    const a = flip ? n2 : n1;
    const b = flip ? n1 : n2;
    ctx.vars.frase = frase.replace(/&1/g, a).replace(/&2/g, b);
  } else if (arriba === 'ABS') {
    pila.push(Math.abs(Number(_v(pila.pop()))));
  } else if (arriba === 'NEG') {
    pila.push(-Number(_v(pila.pop())));
  } else if (hasOwn(COMPARACIONES, arriba)) {
    const b = pila.pop();
    const a = pila.pop();
    pila.push(COMPARACIONES[arriba](_v(a), _v(b)) ? 1.0 : 0.0);
  } else if (arriba === 'AND') {
    const b = _v(pila.pop());
    const a = _v(pila.pop());
    pila.push((a && b) ? 1.0 : 0.0);
  } else if (arriba === 'OR') {
    const b = _v(pila.pop());
    const a = _v(pila.pop());
    pila.push((a || b) ? 1.0 : 0.0);
  } else if (arriba === 'NOT') {
    pila.push(_v(pila.pop()) ? 0.0 : 1.0);
  } else if (['SIGNO', 'GRADO', 'LON', 'CASA', 'CASAC', 'LAT', 'DECL', 'VEL', 'RETRO'].includes(arriba)) {
    pila.push(_campo(arriba, pila.pop()));
  } else if (arriba === 'ASPECTO') {
    const b = _lon(pila.pop());
    const a = _lon(pila.pop());
    pila.push(_aspecto(a, b));
  } else if (arriba === 'DIST') {
    const b = _lon(pila.pop());
    const a = _lon(pila.pop());
    let d = Math.abs(b - a) % 360;
    pila.push(d <= 180 ? d : 360 - d);
  } else if (arriba === 'DIURNO') {
    pila.push(ctx.activo.resumen.diurno ? 1.0 : 0.0);
  } else if (arriba === 'REGENTE') {
    const f = pila.pop();
    let sig;
    if (f !== null && typeof f === 'object') sig = _signo_idx(f);
    else sig = Math.floor(a360(Number(f)) / 30) % 12;
    const reg = REGENTES[sig].toUpperCase();
    const fReg = ctx.fact(reg);
    if (fReg === null) { throw new ErrorRPN(`el regente ${reg} no esta entre los factores`); }
    pila.push(fReg);
  } else if (['DOMICILIO', 'EXALTACION', 'TRIPLICIDAD', 'TERMINO', 'FAZ',
    'DETRIMENTO', 'CAIDA'].includes(arriba)) {
    const f = pila.pop();
    const diurno = !!ctx.activo.resumen.diurno;
    pila.push(_es_dignidad(_nombre(f), arriba.toLowerCase(), f, diurno));
  } else if (arriba === 'DIGNIDAD') {
    const f = pila.pop();
    const diurno = !!ctx.activo.resumen.diurno;
    let neto = 0.0;
    for (const tipo of Object.keys(ESCALA)) {
      if (_es_dignidad(_nombre(f), tipo, f, diurno)) neto += ESCALA[tipo];
    }
    for (const [tipo, peso] of [['detrimento', 5.0], ['caida', 4.0]]) {
      if (_es_dignidad(_nombre(f), tipo, f, diurno)) neto -= peso;
    }
    pila.push(neto);
  } else if (arriba === 'PARALELO' || arriba === 'CONTRAPARALELO') {
    const b = _dec(pila.pop());
    const a = _dec(pila.pop());
    const dentro = arriba === 'PARALELO' ? Math.abs(a - b) <= 1.0 : Math.abs(a + b) <= 1.0;
    pila.push(dentro ? 1.0 : 0.0);
  } else if (arriba === 'ANTISCIA' || arriba === 'CONTRAANTISCIA') {
    const b = _lon(pila.pop());
    const a = _lon(pila.pop());
    let dif;
    if (arriba === 'ANTISCIA') dif = Math.abs(posmod((a + b) - 180.0));
    else dif = Math.abs(posmod(a + b));
    if (dif > 180) dif = 360 - dif;
    pila.push(dif <= 1.5 ? 1.0 : 0.0);
  } else if (arriba === 'MEDIO') {
    const b = _lon(pila.pop());
    const a = _lon(pila.pop());
    let m = posmod((a + b) / 2.0);
    if (Math.abs(posmod(b - a)) > 180) m = posmod(m + 180.0);
    pila.push(m);
  } else if (arriba === 'ELEMENTO') {
    pila.push((_signo_idx(pila.pop()) % 4) + 1);
  } else if (arriba === 'MODALIDAD') {
    pila.push((_signo_idx(pila.pop()) % 3) + 1);
  } else if (arriba === 'LIBRE') {
    const f = pila.pop();
    if (f === null || typeof f !== 'object') throw new ErrorRPN('LIBRE necesita un factor');
    const nombre = f.factor;
    const rigen = REGENTES.slice();
    const rigen2 = ['Marte', 'Venus', 'Mercurio', 'Luna', 'Sol', 'Mercurio',
      'Venus', 'Pluton', 'Jupiter', 'Saturno', 'Urano', 'Neptuno'];
    const otros = ctx.activo.posiciones.filter((q) =>
      DIEZ.includes(q.factor) && q.factor !== nombre);
    let rige = false;
    for (let i = 0; i < 12; i++) {
      if (rigen[i] === nombre || rigen2[i] === nombre) {
        if (otros.some((q) => Math.floor(q.longitud / 30) === i)) { rige = true; break; }
      }
    }
    pila.push(rige ? 0.0 : 1.0);
  } else if (arriba === 'ENCUADRE') {
    const f = pila.pop();
    if (f === null || typeof f !== 'object') throw new ErrorRPN('ENCUADRE necesita un factor');
    const planetas = ctx.activo.posiciones.filter((q) =>
      DIEZ.includes(q.factor) && q.factor !== f.factor);
    if (!planetas.length) throw new ErrorRPN('ENCUADRE sin planetas');
    const lon = f.longitud;
    let post = planetas[0], ant = planetas[0];
    let dmin = posmod(planetas[0].longitud - lon);
    let dmax = dmin;
    for (const q of planetas.slice(1)) {
      const d = posmod(q.longitud - lon);
      if (d < dmin) { dmin = d; post = q; }
      if (d > dmax) { dmax = d; ant = q; }
    }
    pila.push(ant);
    pila.push(post);
  } else if (hasOwn(ASPECTOS_ESP, arriba)) {
    const ang = ASPECTOS_ESP[arriba];
    const b = _lon(pila.pop());
    const a = _lon(pila.pop());
    let dif = Math.abs(b - a) % 360;
    if (dif > 180) dif = 360 - dif;
    pila.push(Math.abs(dif - ang) <= (ORBES[ang] === undefined ? 3.0 : ORBES[ang]) ? 1.0 : 0.0);
  } else if (arriba === 'ASPCONOP') {
    const b = _lon(pila.pop());
    const a = _lon(pila.pop());
    let d = Math.abs(b - a) % 360;
    if (d > 180) d = 360 - d;
    pila.push((d <= 8.0 || d >= 172.0) ? 1.0 : 0.0);
  } else if (arriba === 'ASPMAYOR') {
    const b = _lon(pila.pop());
    const a = _lon(pila.pop());
    let d = Math.abs(b - a) % 360;
    if (d > 180) d = 360 - d;
    const ok = (d <= 8.0 || Math.abs(d - 60.0) <= 5.0 || Math.abs(d - 90.0) <= 6.0
      || Math.abs(d - 120.0) <= 6.0 || d >= 172.0);
    pila.push(ok ? 1.0 : 0.0);
  } else if (['ESTRUC3', 'ESTRUC4', 'ESTRUC5', 'ESTRUC6'].includes(arriba)) {
    const nparts = Number(arriba.slice(-1));
    const pares = [];
    for (let k = 0; k < (nparts * (nparts - 1)) / 2; k++) pares.push(Number(_v(pila.pop())));
    pares.reverse();
    const orden10 = [];
    for (const n of ['Sol', 'Luna', 'Mercurio', 'Venus', 'Marte', 'Jupiter',
      'Saturno', 'Urano', 'Neptuno', 'Pluton']) {
      const p = ctx.activo.posiciones.find((q) => q.factor === n);
      if (p) orden10.push(p);
    }
    const lons = orden10.map((p) => p.longitud);
    const tol = 10.0;
    const hallados = [];
    const combos = [];
    (function gen(start, acc) {
      if (acc.length === nparts) { combos.push(acc.slice()); return; }
      for (let x = start; x < orden10.length; x++) { acc.push(x); gen(x + 1, acc); acc.pop(); }
    })(0, []);
    for (const comb of combos) {
      let vale = false;
      const perms = [];
      (function genP(acc, rest) {
        if (!rest.length) { perms.push(acc.slice()); return; }
        for (let x = 0; x < rest.length; x++) {
          acc.push(rest[x]);
          genP(acc, rest.slice(0, x).concat(rest.slice(x + 1)));
          acc.pop();
        }
      })([], comb);
      for (const perm of perms) {
        let bien = true;
        let k = 0;
        for (let x = 0; x < nparts && bien; x++) {
          for (let y = x + 1; y < nparts; y++) {
            let d = Math.abs(lons[perm[x]] - lons[perm[y]]) % 360;
            if (d > 180) d = 360 - d;
            if (Math.abs(d - pares[k]) > tol) { bien = false; break; }
            k++;
          }
        }
        if (bien) { vale = true; break; }
      }
      if (vale) hallados.push(comb.map((c) => orden10[c].factor).join(' -- '));
    }
    pila.push(hallados.join('\n'));
    pila.push(hallados.length);
  } else if (arriba === 'MIN') {
    const b = Number(_v(pila.pop()));
    const a = Number(_v(pila.pop()));
    pila.push(Math.min(a, b));
  } else if (arriba === 'MAX') {
    const b = Number(_v(pila.pop()));
    const a = Number(_v(pila.pop()));
    pila.push(Math.max(a, b));
  } else if (arriba === 'CUSPIDE') {
    const n = Math.trunc(Number(_v(pila.pop())));
    pila.push(Number(ctx.activo.casas[((n - 1) % 12 + 12) % 12].longitud));
  } else if (arriba === 'LONTXT') {
    pila.push(texto_sg(_lon(pila.pop())));
  } else if (arriba === 'SIGNOTXT') {
    const k = a360(_lon(pila.pop()));
    pila.push(SIGNOS[Math.floor(k / 30) % 12]);
  } else if (arriba === 'DECANO') {
    pila.push(ctx.recursos.decano(_lon(pila.pop())));
  } else if (arriba === 'N_DECANO') {
    pila.push(Number(ctx.recursos.num_decanato(_lon(pila.pop()))));
  } else if (arriba === 'REG_DECANO') {
    pila.push(ctx.recursos.regente_decano(_lon(pila.pop())));
  } else if (arriba === 'GENIO') {
    pila.push(ctx.recursos.genio_par(_lon(pila.pop())));
  } else if (arriba === 'N_GENIO') {
    pila.push(Number(ctx.recursos.num_genio(_lon(pila.pop()))));
  } else if (arriba === 'REG_PAR') {
    pila.push(ctx.recursos.regente_par(_lon(pila.pop())));
  } else if (arriba === 'FAZPAR') {
    pila.push(ctx.recursos.faz_decano(_lon(pila.pop())));
  } else if (arriba === 'FAZ_GRADO') {
    pila.push(ctx.recursos.faz_grado(_lon(pila.pop())));
  } else if (arriba === 'ESTACION') {
    pila.push(ctx.recursos.estacion(_lon(pila.pop())));
  } else if (arriba === 'TERMSID') {
    pila.push(ctx.recursos.termino_sideral(_lon(pila.pop())));
  } else if (arriba === 'N_GENIO72') {
    pila.push(Number(_tab.num_genio72(_lon(pila.pop()))));
  } else if (arriba === 'GENIO72') {
    pila.push(ctx.recursos.genio72(_lon(pila.pop())));
  } else if (arriba === 'META_GENIO72') {
    pila.push(ctx.recursos.meta_genio72(_lon(pila.pop())));
  } else if (arriba === 'ARCOASPECTO') {
    const b = _lon(pila.pop());
    const a = _lon(pila.pop());
    let mejor = 1e9;
    for (const ang of [0.0, 90.0, 180.0]) {
      for (const s of [1.0, -1.0]) {
        let t = posmod(b + s * ang - a);
        if (t <= 0.001) t = 360.0;
        if (t < mejor) mejor = t;
      }
    }
    pila.push(mejor);
  } else if (arriba === 'TERMREG') {
    pila.push(_dur.planeta_del_termino(_lon(pila.pop()), ctx.recursos));
  } else if (arriba === 'TERMINI') {
    pila.push(Number(_dur.bordes_del_termino(_lon(pila.pop()), ctx.recursos)[0]));
  } else if (arriba === 'TERMFIN') {
    pila.push(Number(_dur.bordes_del_termino(_lon(pila.pop()), ctx.recursos)[1]));
  } else if (arriba === 'ALCOCODEN') {
    const al = _dur.alcocoden(_lon(pila.pop()), Object.keys(_dur.planetas_de_carta(ctx.activo)),
      !!ctx.activo.resumen.diurno, ctx.recursos);
    pila.push(al.nombre || 'Sin alcocoden');
  } else if (arriba === 'ALCO_PTS') {
    const al = _dur.alcocoden(_lon(pila.pop()), Object.keys(_dur.planetas_de_carta(ctx.activo)),
      !!ctx.activo.resumen.diurno, ctx.recursos);
    pila.push(Number(al.pts));
  } else if (arriba === 'ALCO_ANIOS') {
    const al = _dur.alcocoden(_lon(pila.pop()), Object.keys(_dur.planetas_de_carta(ctx.activo)),
      !!ctx.activo.resumen.diurno, ctx.recursos);
    pila.push(Number(al.anios || 0));
  } else if (arriba === 'DIVISORES') {
    const arco = Number(_v(pila.pop()));
    const lon = _lon(pila.pop());
    pila.push(_dur.divisores_texto(lon, arco, _dur.planetas_de_carta(ctx.activo), ctx.recursos));
  } else {
    const extra = dialecto !== 'v0' ? ` (dialecto ${dialecto}: token sin traducir)` : '';
    throw new ErrorRPN(`no conozco el token '${tok}'${extra}`);
  }
}

function _traducir(tok, tabla) {
  const v = tabla[tok.toUpperCase()];
  if (v === undefined || v === null) return [tok];
  if (typeof v === 'string') return v.trim() ? v.split(/\s+/) : [];
  return Array.from(v);
}

function _control(expandido) {
  if (expandido.length === 1 && ['IF', 'ELSE', 'ENDIF', 'FOR', 'NEXT'].includes(expandido[0])) {
    return expandido[0];
  }
  return null;
}

function _buscar(tokens, i, tabla, objetivo) {
  let nivel = 0;
  let j = i + 1;
  while (j < tokens.length) {
    const c = _control(_traducir(tokens[j][0], tabla));
    if (c === 'IF') nivel += 1;
    else if (c === 'ENDIF') { if (nivel === 0) return j; nivel -= 1; }
    else if (c === 'ELSE' && nivel === 0) { return j; }
    j += 1;
  }
  throw new ErrorRPN('hay un IF sin su ENDIF');
}

export function ejecutar_tokens(tokens, pila, ctx, dialecto = 'v0') {
  const tabla = DIALECTOS[dialecto] || {};
  const bucles = [];
  let i = 0;
  const n = tokens.length;
  while (i < n) {
    ctx.pasos = (ctx.pasos || 0) + 1;
    if (ctx.pasos > 3000000) throw new ErrorRPN('Módulo detenido: límite de ejecución superado (posible bucle infinito)');
    const tok0 = tokens[i][0];
    const num = tokens[i][1];
    const expandido = _traducir(tok0, tabla);
    const ctl = _control(expandido);
    try {
      if (ctl === 'IF') {
        const cond = _v(pila.pop());
        if (!cond) {
          const j = _buscar(tokens, i, tabla, 'else');
          i = j + 1;
          continue;
        }
      } else if (ctl === 'ELSE') {
        const j = _buscar(tokens, i, tabla, 'endif');
        i = j + 1;
        continue;
      } else if (ctl === 'ENDIF') {
        // nada
      } else if (ctl === 'FOR') {
        const celda = Math.trunc(Number(pila.pop()));
        const hasta = Number(_v(pila.pop()));
        const desde = Number(_v(pila.pop()));
        ctx.memoria[celda] = desde;
        bucles.push([celda, hasta, i + 1]);
      } else if (expandido.length && expandido[0] === '\\FRASE') {
        const libro = (i + 1 < n) ? tokens[i + 1][0].toLowerCase() : 'planetas';
        i += 1;
        const nn = Math.trunc(Number(_v(pila.pop())));
        const lista = ctx.recursos.libro(libro);
        if (nn >= 1 && nn <= lista.length) ctx.vars['frase'] = lista[nn - 1];
        else throw new ErrorRPN(`FRASE: numero fuera del libro ${libro}: ${nn}`);
      } else if (ctl === 'NEXT') {
        const celda = Math.trunc(Number(pila.pop()));
        let k = -1;
        for (let j2 = bucles.length - 1; j2 >= 0; j2--) {
          if (bucles[j2][0] === celda) { k = j2; break; }
        }
        if (k === -1) throw new ErrorRPN(`hay un NEXT sin su FOR (celda ${celda})`);
        const b = bucles[k];
        ctx.memoria[celda] = (ctx.memoria[celda] === undefined ? 0.0 : ctx.memoria[celda]) + 1.0;
        if (ctx.memoria[celda] <= b[1]) { i = b[2]; continue; }
        bucles.splice(k, 1);
      } else {
        for (const t of expandido) _ejecutar_token(t, pila, ctx, dialecto);
      }
    } catch (e) {
      if (e instanceof ErrorRPN) throw new ErrorRPN(`linea ${num}: ${e.message}`);
      throw e;
    }
    i += 1;
  }
  if (bucles.length) throw new ErrorRPN('hay un FOR sin su NEXT');
}

export function partir_parrafos(texto) {
  const parrafos = [];
  let actual = null;
  let en_texto = false;
  const lineas = norm(texto).split('\n');
  for (let idx = 0; idx < lineas.length; idx++) {
    const linea = lineas[idx];
    const num = idx + 1;
    const s = linea.trim();
    if (s.startsWith('$$$')) break;
    if (s.startsWith('$')) {
      if (actual) parrafos.push(actual);
      actual = { titulo: s.slice(1).trim(), codigo: [], rotulo: '', texto: [], n: num };
      en_texto = false;
      continue;
    }
    if (actual === null) continue;
    if (s.startsWith("'")) continue;
    if (!en_texto && s.startsWith('*')) {
      actual.rotulo = s.slice(1).trim();
      en_texto = true;
      continue;
    }
    if (!en_texto) {
      if (s && !s.startsWith('!')) actual.codigo.push([num, s]);
    } else {
      actual.texto.push(linea.replace(/\s+$/, ''));
    }
  }
  if (actual) parrafos.push(actual);
  return parrafos;
}

export function leer_dialecto(texto) {
  for (const linea of norm(texto).split('\n')) {
    const s = linea.trim();
    if (!s || s.startsWith("'") || s.startsWith('$')) {
      if (s.startsWith('$')) break;
      continue;
    }
    if (s.startsWith('!')) {
      const partes = s.slice(1).split(/\s+/).filter(Boolean);
      if (partes.length >= 2 && partes[0].toLowerCase() === 'dialecto') {
        return partes[1].toLowerCase();
      }
    }
  }
  return null;
}

export function ejecutar_modulo_detallado(texto, carta, dialecto = null, segunda = undefined,
                                          recursos = null, _prof = 0) {
  const r = normalizar_carta(carta);
  const r2 = (segunda === undefined || segunda === null) ? undefined : normalizar_carta(segunda);
  const rec = recursos || new _tab.Recursos();
  const sigue = /^\s*\\SIGUE\s+([A-Za-z0-9_-]+)/m.exec(texto);
  if (sigue) texto = texto.replace(/^\s*\\SIGUE\s+[A-Za-z0-9_-]+\s*$/gm, '');
  const ctx = new Contexto(r, rec, r2);
  for (const nombre of leer_vars(texto)) ctx.vars[nombre] = 0.0;
  const visibles = [];
  const errores = [];
  let dial = dialecto || leer_dialecto(texto) || 'v0';
  if (!hasOwn(DIALECTOS, dial)) {
    errores.push(`dialecto desconocido: ${dial} (se usa v0)`);
    dial = 'v0';
  }
  for (const p of partir_parrafos(texto)) {
    const tokens = [];
    for (const cod of p.codigo) {
      const num = cod[0];
      for (const t of cod[1].split(/\s+/).filter(Boolean)) tokens.push([t, num]);
    }
    try {
      const pila = new Pila();
      if (tokens.length) ejecutar_tokens(tokens, pila, ctx, dial);
      let mostrar;
      if (tokens.length) mostrar = pila.vacia() ? false : !!_v(pila.pop());
      else mostrar = true;
      if (mostrar) {
        p.texto = p.texto.map((l) => _interpolar(l, ctx));
        p.rotulo = _interpolar(p.rotulo, ctx);
        visibles.push(p);
      }
    } catch (e) {
      if (e instanceof ErrorRPN) errores.push(`Parrafo de la linea ${p.n}: ${e.message}`);
      else throw e;
    }
  }
  if (sigue) {
    const nombre = sigue[1];
    const sub = rec.modulo(nombre);
    if (!sub) {
      errores.push(`SIGUE: no encuentro el modulo ${nombre}`);
    } else if (_prof >= 20) {
      errores.push(`SIGUE: demasiados modulos encadenados (${nombre})`);
    } else {
      const res2 = ejecutar_modulo_detallado(sub, r, dialecto, r2, rec, _prof + 1);
      visibles.push(...res2[0]);
      errores.push(...res2[1]);
    }
  }
  if (visibles.length > 6000) {
    visibles.length = 6000;
    visibles.push({ texto: ['— salida truncada por límite de seguridad —'] });
  }
  return [visibles, errores, ctx];
}

// ejecutar_modulo(texto, carta, opciones) -> [visibles, errores]
// opciones: { dialecto, segunda, recursos }
export function ejecutar_modulo(texto, carta, opciones = {}) {
  const { dialecto = null, segunda = undefined, recursos = null } = opciones || {};
  const res = ejecutar_modulo_detallado(texto, carta, dialecto, segunda, recursos);
  return [res[0], res[1]];
}

// Ejecuta una línea de código RPN sobre una pila y un contexto ya creados.
export function ejecutar_linea(linea, pila, ctx, dialecto = 'v0') {
  const tokens = String(linea).trim().split(/\s+/).filter(Boolean).map((t) => [t, 0]);
  ejecutar_tokens(tokens, pila, ctx, dialecto);
}

export function texto_plano(visibles) {
  const salida = [];
  for (const p of visibles) {
    if (p.titulo) salida.push(`== ${p.titulo} ==`);
    if (p.rotulo) salida.push(`* ${p.rotulo}`);
    for (const l of p.texto) salida.push(l);
    salida.push('');
  }
  return salida.join('\n').trim() + '\n';
}

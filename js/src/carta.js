// carta.js — piezas puras de la carta: signos, aspectos, domitud (Placidus) y
// normalización. La librería no calcula posiciones planetarias: la carta entra
// como objeto JSON con las longitudes ya obtenidas por el motor que use cada cual.
//
// Formatos de entrada (ver docs/carta-json.md):
//   - compacto (recomendado): armc, eps, lat, cuspidas (12) y factores.
//   - volcado (compatibilidad con el emulador original): datos, resumen, casas,
//     posiciones y partes.

export const SIGNOS = ['Aries', 'Tauro', 'Geminis', 'Cancer', 'Leo', 'Virgo',
  'Libra', 'Escorpio', 'Sagitario', 'Capricornio', 'Acuario', 'Piscis'];

export const ORBES = { 0: 8.0, 30: 2.5, 60: 5.0, 90: 6.0, 120: 6.0, 150: 3.0, 180: 8.0 };

export const FACTORES = ['Sol', 'Luna', 'Mercurio', 'Venus', 'Marte', 'Jupiter',
  'Saturno', 'Urano', 'Neptuno', 'Pluton', 'Nodo', 'Quiron'];
export const DIEZ = FACTORES.slice(0, 10);

export const REGENTES = ['Marte', 'Venus', 'Mercurio', 'Luna', 'Sol', 'Mercurio',
  'Venus', 'Marte', 'Jupiter', 'Saturno', 'Saturno', 'Jupiter'];

const _ANGULOS = ['ASC', 'MC', 'DESC', 'IC'];

export const a360 = (x) => ((x % 360) + 360) % 360;

function _sg(lon) {
  lon = a360(lon);
  const s = Math.floor(lon / 30);
  const r = lon - s * 30;
  const g = Math.floor(r);
  let m = Math.floor((r - g) * 60);
  let seg = Math.round((((r - g) * 60) - m) * 60);
  if (seg === 60) { seg = 0; m += 1; }
  if (m === 60) { m = 0; /* g+=1 no hace falta: solo texto */ }
  return [s, g, m, seg];
}

export function texto_sg(lon) {
  const [s, g, m, seg] = _sg(lon);
  return `${SIGNOS[s]} ${g}\u00b0${String(m).padStart(2, '0')}'${String(seg).padStart(2, '0')}"`;
}

// Domitud en grados (escala 0-360 desde el Ascendente) al estilo Placidus:
// es (casa_continua - 1) * 30, la misma medida que swe_house_pos con casas
// Placidus. Devuelve null si el punto es circumpolar (Placidus no definido).
export function domitud(armc, geolat, eps, lon, lat = 0.0) {
  const L = lon * Math.PI / 180, E = eps * Math.PI / 180, B = lat * Math.PI / 180;
  const dec = Math.asin(Math.max(-1, Math.min(1,
    Math.sin(B) * Math.cos(E) + Math.cos(B) * Math.sin(E) * Math.sin(L))));
  let ra = Math.atan2(Math.sin(L) * Math.cos(E) - Math.tan(B) * Math.sin(E), Math.cos(L));
  ra = a360(ra * 180 / Math.PI);
  const decd = dec * 180 / Math.PI;

  let H = a360(armc - ra);
  if (H > 180.0) H -= 360.0;                 // hora angular en (-180, 180]

  const x = -Math.tan(geolat * Math.PI / 180) * Math.tan(decd * Math.PI / 180);
  if (x <= -1.0 || x >= 1.0) return null;    // circumpolar
  const SD = Math.acos(x) * 180 / Math.PI;   // semiarco diurno
  const SN = 180.0 - SD;                     // semiarco nocturno
  if (SD <= 1e-9 || SN <= 1e-9) return null;

  let p;
  if (H >= -SD && H <= 0.0) p = 10.0 + (-H / SD) * 3.0;          // casas 10,11,12
  else if (H > 0.0 && H <= SD) p = 10.0 - (H / SD) * 3.0;        // 10,9,8,7
  else if (H > SD && H <= 180.0) p = 7.0 - ((H - SD) / SN) * 3.0; // 7,6,5,4
  else p = 4.0 - ((H + 180.0) / SN) * 3.0;                       // 4,3,2,1
  return a360((p - 1.0) * 30.0);
}

export const casa_de_domitud = (dom) => Math.floor(a360(dom + 0.005) / 30) + 1;

export function casa_por_cuspides(lon, cuspides) {
  lon = a360(lon);
  for (let i = 0; i < 12; i++) {
    const a = a360(cuspides[i]), b = a360(cuspides[(i + 1) % 12]);
    if (a <= b) { if (lon >= a && lon < b) return i + 1; }
    else { if (lon >= a || lon < b) return i + 1; }
  }
  return null;
}

function _nombre_factor(clave) {
  const up = String(clave).trim().toUpperCase();
  if (_ANGULOS.includes(up)) return up;
  if (up === 'NODO') return 'Nodo';
  if (up === 'QUIRON') return 'Quiron';
  return up.charAt(0) + up.slice(1).toLowerCase();
}

function _completar_posicion(f, armc, geolat, eps, cuspides) {
  const lon = Number(f.longitud);
  const lat = Number(f.latitud || 0.0);
  let dec = f.declinacion;
  if (dec === undefined || dec === null) {
    const E = eps * Math.PI / 180, L = lon * Math.PI / 180;
    dec = Math.asin(Math.sin(E) * Math.sin(L)) * 180 / Math.PI;
  }
  if (f.latitud === undefined || f.latitud === null) f.latitud = lat;
  f.declinacion = Number(dec);
  if (f.velocidad === undefined || f.velocidad === null) f.velocidad = 0.0;
  if (f.sentido === undefined) f.sentido = f.retro ? 'R' : 'D';
  f.signo = SIGNOS[Math.floor(a360(lon) / 30) % 12];
  f.posicion = texto_sg(lon);
  if (f.domitud === undefined || f.domitud === null) {
    const dom = domitud(armc, geolat, eps, lon, lat);
    f.domitud = dom;
    if (f.casa_domitud === undefined || f.casa_domitud === null) {
      f.casa_domitud = dom === null ? null : casa_de_domitud(dom);
    }
  } else if (f.casa_domitud === undefined || f.casa_domitud === null) {
    f.casa_domitud = casa_de_domitud(Number(f.domitud));
  }
  if (f.casa_cuspides === undefined || f.casa_cuspides === null) {
    f.casa_cuspides = casa_por_cuspides(lon, cuspides);
  }
  return f;
}

function _normalizar_compacta(c) {
  let cusps = c.cuspidas;
  if (cusps === undefined && c.casas) cusps = c.casas.map((x) => (typeof x === 'object' ? x.longitud : x));
  if (!cusps || cusps.length !== 12) throw new Error("la carta necesita 'cuspidas' (12 longitudes)");
  cusps = cusps.map(Number);
  const armc = Number(c.armc);
  const eps = c.eps === undefined ? 23.4392911 : Number(c.eps);
  const geolat = c.lat === undefined ? 0.0 : Number(c.lat);
  const asc = c.asc === undefined ? cusps[0] : Number(c.asc);
  const mc = c.mc === undefined ? cusps[9] : Number(c.mc);

  const facs = c.factores || {};
  const posiciones = [];
  for (const clave of Object.keys(facs)) {
    const val = facs[clave];
    const f = (typeof val === 'number') ? { longitud: val } : { ...val };
    f.factor = _nombre_factor(clave);
    posiciones.push(f);
  }

  const partes = [];
  const pts = c.partes || {};
  if (Array.isArray(pts)) {
    for (const p of pts) partes.push({ ...p });
  } else {
    for (const tok of Object.keys(pts)) {
      const val = pts[tok];
      const p = (typeof val === 'number') ? { longitud: val } : { ...val };
      if (p.token === undefined) p.token = String(tok).toUpperCase();
      if (p.parte === undefined) p.parte = String(tok);
      partes.push(p);
    }
  }

  const r = {
    datos: { nombre: c.nombre || '', sexo: c.sexo || '', lat: geolat, lugar: c.lugar || '' },
    resumen: { armc, eps, asc, mc, diurno: c.diurno },
    casas: cusps.map((x) => ({ longitud: x })),
    posiciones,
    partes,
  };
  for (const p of r.posiciones) _completar_posicion(p, armc, geolat, eps, cusps);
  for (const p of r.partes) {
    if (p.parte === undefined) p.parte = p.token || '';
    _completar_posicion(p, armc, geolat, eps, cusps);
  }
  if (r.resumen.diurno === undefined || r.resumen.diurno === null) {
    const sol = r.posiciones.find((x) => x.factor === 'Sol');
    if (sol && sol.casa_domitud !== null && sol.casa_domitud !== undefined) {
      r.resumen.diurno = sol.casa_domitud >= 7 && sol.casa_domitud <= 12;
    } else {
      r.resumen.diurno = true;
    }
  }
  r.resumen.diurno = !!r.resumen.diurno;
  return r;
}

function _normalizar_legado(c) {
  const r = {
    datos: { ...(c.datos || {}) },
    resumen: { ...(c.resumen || {}) },
    casas: (c.casas || []).map((x) => (typeof x === 'object' ? { ...x } : { longitud: Number(x) })),
    posiciones: (c.posiciones || []).map((x) => ({ ...x })),
    partes: (c.partes || []).map((x) => ({ ...x })),
  };
  const s = r.resumen;
  if (s.armc === undefined) s.armc = 0.0;
  if (s.eps === undefined) s.eps = 23.4392911;
  const cusps = r.casas.map((x) => Number(x.longitud));
  if (!cusps.length) throw new Error("la carta necesita 'casas' o 'cuspidas'");
  if (s.asc === undefined) s.asc = cusps[0];
  if (s.mc === undefined) s.mc = cusps[9];
  const geolat = r.datos.lat === undefined ? 0.0 : Number(r.datos.lat);
  if (r.datos.nombre === undefined) r.datos.nombre = '';
  if (r.datos.sexo === undefined) r.datos.sexo = '';
  for (const p of r.posiciones) _completar_posicion(p, Number(s.armc), geolat, Number(s.eps), cusps);
  for (const p of r.partes) {
    if (p.parte === undefined) p.parte = p.token || '';
    _completar_posicion(p, Number(s.armc), geolat, Number(s.eps), cusps);
  }
  if (s.diurno === undefined || s.diurno === null) {
    const sol = r.posiciones.find((x) => x.factor === 'Sol');
    s.diurno = (sol && sol.casa_domitud) ? (sol.casa_domitud >= 7 && sol.casa_domitud <= 12) : true;
  }
  s.diurno = !!s.diurno;
  for (const k of ['armc', 'eps', 'asc', 'mc']) s[k] = Number(s[k]);
  return r;
}

export function normalizar_carta(cruda) {
  if (cruda === null || typeof cruda !== 'object' || Array.isArray(cruda)) {
    throw new Error('la carta debe ser un objeto');
  }
  if ('resumen' in cruda && 'posiciones' in cruda) return _normalizar_legado(cruda);
  return _normalizar_compacta(cruda);
}

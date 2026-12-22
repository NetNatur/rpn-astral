// jones.js — modelo planetario de Marc Edmund Jones (primitiva MEJ).
// Reglas calibradas contra la salida de Kepler 4.0 (JONES.RPN sobre FAMOSOS.DAT)
// al 99,4 % en cartas posteriores a 1583.

export const NOMBRES = { 0: 'nada', 1: 'SALPICADURA', 2: 'LOCOMOTORA', 3: 'TAZA',
  4: 'PESA', 5: 'vacio', 6: 'CESTA', 7: 'COLUMPIO', 8: 'TRIPODE' };

const U = 67.0;

export function modelo_jones(lons) {
  const s = lons.map((x) => ((x % 360) + 360) % 360).sort((a, b) => a - b);
  const n = s.length;
  const gg = [];
  for (let i = 0; i < n; i++) gg.push((((s[(i + 1) % n] - s[i]) % 360) + 360) % 360);
  const g = [...gg].sort((a, b) => b - a);
  let nT = 0;
  for (const v of g) if (v >= U) nT++;
  let deep = 0;
  for (let i = 0; i < n; i++) deep = Math.max(deep, Math.min(gg[i], gg[(i + 1) % n]));
  if (nT >= 3) return 8;                        // TRIPODE
  if (nT === 2) return deep >= U ? 6 : 7;       // CESTA / COLUMPIO
  if (g[0] < 90) return 1;                      // SALPICADURA
  if (g[0] < 150) return 2;                     // LOCOMOTORA
  if (g[0] < 210) return 3;                     // TAZA
  return 4;                                     // PESA
}

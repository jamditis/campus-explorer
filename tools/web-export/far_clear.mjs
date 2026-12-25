// What of the town (far_houses.glb, far_trees.bin, from town.py) stands where a campus tile has built something: nothing
// may stand twice. ground_far.mjs paints the tiles into the mask of tile_mask.mjs and asks here. Pure, tested in
// tests/far_clear.test.mjs. Viewer frame: x east, z south.
import { CELL, KINDS, TRUNK } from './tile_mask.mjs';

const INTO = 0.2; // metres, under the eaves of farhouse.py (OVERHANG)
const bit = name => 1 << KINDS.findIndex(k => k.name === name);
/** The mask's bit for the ground of a scripted area (a tile of its own, not the first model's): it brings its own trees and houses. */
export const OWN = KINDS.length, OWN_BIT = 1 << OWN;
const TAKES_TREE = bit('pitch') | bit('water') | bit('road') | bit('path') | bit('building') | OWN_BIT;
const TAKES_HOUSE = { [bit('building')]: 0.2, [bit('road') | bit('pitch') | bit('water')]: 0.35, [OWN_BIT]: 0.5 };
/** Is it a tile of a scripted area? t_x_y.glb and n_t_x_y.glb are the first model's, the rest carry their area's name. */
export const areaTile = file => /_t_-?\d+_-?\d+\.glb$/.test(file) && !/^n_t_/.test(file);

/** Does (x, z) lie in the triangle T (x, z three times)? */
export function inTri(x, z, T) {
  const d = (T[3] - T[5]) * (T[0] - T[4]) + (T[4] - T[2]) * (T[1] - T[5]); if (Math.abs(d) < 1e-9) return false;
  const a = ((T[3] - T[5]) * (x - T[4]) + (T[4] - T[2]) * (z - T[5])) / d, b = ((T[5] - T[1]) * (x - T[4]) + (T[0] - T[4]) * (z - T[5])) / d;
  return a >= -1e-6 && b >= -1e-6 && a + b <= 1 + 1e-6;
}

/**
 * The houses of a mesh. `P` holds world positions (three numbers each), `idx` its triangles. A house is a block, or several
 * where one runs in under another's roof (farhouse.py `joined`): faces of a block share corners, a wing's corner lies in
 * the plan of the roof it runs under. Returns [{ points, tris, roof, box }]: corner numbers, triangle numbers, the plan of
 * its roof (triangles of x, z) and [x0, z0, x1, z1].
 */
export function housesOf(P, idx, step = 0.05) {
  const n = P.length / 3, par = Int32Array.from({ length: n }, (_, i) => i), at = new Map();
  const find = i => { while (par[i] !== i) i = par[i] = par[par[i]]; return i; }, join = (a, b) => { a = find(a); b = find(b); if (a !== b) par[a] = b; };
  for (let i = 0; i < n; i++) { const k = [0, 1, 2].map(c => Math.round(P[i * 3 + c] / step)).join(); if (at.has(k)) join(i, at.get(k)); else at.set(k, i); }
  // a wall's top and the roof over it hang together by no corner (the eaves reach out), but the wall stands under the roof
  for (let t = 0; t < idx.length; t += 3) { join(idx[t], idx[t + 1]); join(idx[t + 1], idx[t + 2]); }
  const B = 20, roofs = new Map();
  for (let t = 0; t < idx.length; t += 3) {
    const [a, b, c] = [idx[t] * 3, idx[t + 1] * 3, idx[t + 2] * 3], T = [P[a], P[a + 2], P[b], P[b + 2], P[c], P[c + 2]];
    if (Math.abs((T[2] - T[0]) * (T[5] - T[1]) - (T[4] - T[0]) * (T[3] - T[1])) < 0.2) continue; // a wall has no plan
    const r = { T, i: idx[t] };
    for (let x = Math.floor(Math.min(T[0], T[2], T[4]) / B); x <= Math.floor(Math.max(T[0], T[2], T[4]) / B); x++) for (let z = Math.floor(Math.min(T[1], T[3], T[5]) / B); z <= Math.floor(Math.max(T[1], T[3], T[5]) / B); z++) { const k = `${x},${z}`; roofs.has(k) ? roofs.get(k).push(r) : roofs.set(k, [r]); }
  }
  // under it by more than INTO: neighbours whose eaves touch stay two houses
  const over = (x, z) => new Set((roofs.get(`${Math.floor(x / B)},${Math.floor(z / B)}`) ?? []).filter(r => inTri(x, z, r.T)).map(r => find(r.i)));
  for (let i = 0; i < n; i++) {
    const x = P[i * 3], z = P[i * 3 + 2], [first, ...rest] = [[INTO, 0], [-INTO, 0], [0, INTO], [0, -INTO]].map(([u, v]) => over(x + u, z + v));
    for (const r of first) if (rest.every(s => s.has(r))) join(i, r);
  }
  const out = new Map(), of = i => { const r = find(i); if (!out.has(r)) out.set(r, { points: [], tris: [], roof: [], box: [Infinity, Infinity, -Infinity, -Infinity] }); return out.get(r); };
  for (let i = 0; i < n; i++) { const h = of(i), x = P[i * 3], z = P[i * 3 + 2]; h.points.push(i); h.box = [Math.min(h.box[0], x), Math.min(h.box[1], z), Math.max(h.box[2], x), Math.max(h.box[3], z)]; }
  for (let t = 0; t < idx.length; t += 3) of(idx[t]).tris.push(t / 3);
  for (const r of new Set([...roofs.values()].flat())) of(r.i).roof.push(r.T);
  return [...out.values()];
}

/** Why a house (housesOf) may not stand, or null: the share of its plan that lies on what a tile has built there. */
export function houseTaken(mask, { roof, box }) {
  const hit = new Map(Object.keys(TAKES_HOUSE).map(k => [+k, 0])); let all = 0;
  for (let x = (Math.floor(box[0] / CELL) + 0.5) * CELL; x < box[2]; x += CELL) for (let z = (Math.floor(box[1] / CELL) + 0.5) * CELL; z < box[3]; z += CELL) {
    if (!roof.some(T => inTri(x, z, T))) continue;
    all++; const b = mask.at(x, z); for (const k of hit.keys()) if (b & k) hit.set(k, hit.get(k) + 1);
  }
  for (const [k, n] of hit) if (all && n / all >= TAKES_HOUSE[k]) return k === OWN_BIT ? 'own' : KINDS.find((_, i) => k & 1 << i).name;
  return null;
}

/** Why a tree with its trunk at (x, z) may not stand, or null. It was measured there, so its crown may reach over anything. */
export function treeTaken(mask, x, z) {
  const b = mask.near(x, z, TRUNK) & TAKES_TREE; if (!b) return null;
  return b & OWN_BIT ? 'own' : KINDS.find((_, i) => b & 1 << i).name;
}

/** Asks whether a tile's own tree stands so close to (x, z) that the two are one, for a crown of `r`. `trees`: [x, z, r] each. */
export function besideTrees(trees, B = 12) {
  const at = new Map(); for (const t of trees) { const k = `${Math.floor(t[0] / B)},${Math.floor(t[1] / B)}`; at.has(k) ? at.get(k).push(t) : at.set(k, [t]); }
  return (x, z, r) => { const i = Math.floor(x / B), j = Math.floor(z / B); for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const t of at.get(`${i + a},${j + b}`) ?? []) if (Math.hypot(t[0] - x, t[1] - z) < Math.min(B, 0.5 * (r + t[2]))) return true; return false; };
}

const SMALL = 2; // metres across, up to which a thing is a headstone, not a building
/**
 * How high the foot of a house or stone goes. `lands`: the lowest ground below its corners in the full model and in the
 * lite profile (null where there is none), `at`: its corners in plan. Never in the air on either; a stone, half a metre to
 * one metre high, no deeper than that asks for. Null where no land lies.
 */
export function footOn([full = null, lite = null], at, sink) {
  const xs = at.map(p => p[0]), zs = at.map(p => p[1]), low = Math.min(full ?? Infinity, lite ?? Infinity);
  if (low === Infinity) return null;
  const stone = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...zs) - Math.min(...zs)) < SMALL;
  return stone ? Math.min((full ?? lite) - sink, low) : low - sink;
}

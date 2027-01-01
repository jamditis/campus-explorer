// The clay tiles of the campus's roofs: one channel tile drawn in code, and where the tiles lie on a roof. Every slope
// has a frame of its own, so channels run down it and courses lie along its eave, whatever way the building is turned.

import { cellDice } from './noise-math.js';

/** One tile in metres, and the size of its picture. Measured on Cole Hall: drone photographs of October 2024 laid on the
 *  planes of its roof, about 2,600 tiles in three pictures (0.208 to 0.211 m across, 0.290 to 0.292 m per course). */
export const TILE = { across: 0.21, course: 0.29, px: 64, py: 88 };

const BARREL = 0.62; // the share of the width under the round barrel; a channel takes the rest
const RISE = 0.05, LAP = 0.016, DIP = 0.006; // metres: the barrel, a course's foot over the next one's head, the channel's hollow
/** Where a place across the tile lies: 0 on the barrel's back to 1 at its flank, then -1 at the flank to 0 in mid channel. */
function part(x, y) {
  const half = BARREL / 2 * (0.94 + 0.12 * y), d = Math.abs(x - 0.5); // a tile is a little wider at its foot
  return d < half ? d / half : (d - 0.5) / (0.5 - half);
}
const face = (x, y) => { const p = part(x, y); return (p >= 0 ? RISE * Math.sqrt(1 - p * p) : -DIP * (1 - p * p)) + LAP * y; };
const ARC = 0.12; // how far up the tile the mouth of a barrel seems to stand, seen from in front of the eaves
/** How light the clay is. The body of a tile is evenly lit; dark are the pan beside its barrel, most of all along the
 *  barrel's foot, and the open mouth of each barrel with the shadow under it: a round edge, because a barrel stands higher
 *  than its pan and one sees a slope from the side it falls to. The averaged tiles of the photographs have these values. */
function light(x, y) {
  const p = part(x, y), back = p >= 0 ? Math.sqrt(1 - p * p) : 0, down = (y + ARC * back) % 1, edge = Math.min(down, 1 - down);
  return (p >= 0 ? 0.78 + 0.34 * back : 0.32 + 0.24 * (1 - p * p)) * (1 - 0.68 * Math.exp(-((edge / (down < 0.5 ? 0.06 : 0.022)) ** 2)));
}
const srgb = v => Math.round(255 * (v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055));

/** RGBA pixels of one tile: a grey with the mean that look.js expects (linear 1/2.7), and its height in alpha. Row 0 is its head. */
export function tilePixels({ px, py } = TILE) {
  const out = new Uint8Array(px * py * 4), tone = new Float64Array(px * py); let sum = 0;
  for (let i = 0; i < tone.length; i++) sum += tone[i] = light((i % px + 0.5) / px, (Math.floor(i / px) + 0.5) / py);
  for (let i = 0; i < tone.length; i++) {
    out[4 * i] = out[4 * i + 1] = out[4 * i + 2] = srgb(tone[i] / sum * tone.length / 2.7);
    out[4 * i + 3] = Math.round(255 * (face((i % px + 0.5) / px, (Math.floor(i / px) + 0.5) / py) + DIP) / (RISE + LAP + DIP));
  }
  return out;
}

/** RGBA pixels of the tile's normals: red to the right along the eave, green down the slope, blue out of the roof. */
export function tileNormals({ across, course, px, py } = TILE) {
  const out = new Uint8Array(px * py * 4), at = (i, j) => face(((i + px) % px + 0.5) / px, ((j + py) % py + 0.5) / py);
  for (let j = 0; j < py; j++) for (let i = 0; i < px; i++) {
    const a = (at(i - 1, j) - at(i + 1, j)) * px / (2 * across), b = (at(i, j - 1) - at(i, j + 1)) * py / (2 * course), l = Math.hypot(a, b, 1);
    out.set([a, b, 1].map(v => Math.round(127.5 + 127.5 * v / l)), 4 * (j * px + i)); out[4 * (j * px + i) + 3] = 255;
  }
  return out;
}

const DEG = Math.PI / 180, QUARTER = Math.PI / 2;
const LEVEL = 1.5 * DEG; // flatter than this a roof is a membrane: there is no way down
const TURN = 12 * DEG;   // a face turned less than this from one of the roof's lines follows the line
const APART = 6 * DEG;   // two lines of one roof are at least so far apart
const BEND = 8 * DEG;    // two faces that meet are one slope while their pitch differs by less
const SMALL = 0.5;       // square metres: a smaller part has a shape of its own (a barrel tile, a ridge cap) and no drawn tiles
const ROUND = 100;       // a way down of ROUND + k is no angle: the face lies on the curved roof k

/** The way down of each face, straightened: a roof's slopes look along a few lines at right angles, and faces measured from
 *  the air scatter about them by a degree, which would tear the pattern from face to face. */
function straighten(way, area) {
  const off = (a, b) => { const d = (((a - b) % QUARTER) + QUARTER) % QUARTER; return d > QUARTER / 2 ? d - QUARTER : d; };
  const faces = [...way.keys()].filter(t => area[t] > 0 && way[t] < ROUND), whole = faces.reduce((s, t) => s + area[t], 0), lines = [];
  // the lines first, the strongest of those that are left each time: a tower turned a little against its hall has its own
  for (let left = faces; lines.length < 6 && left.length;) {
    const bins = new Float64Array(180), near = i => { let s = 0; for (let k = -6; k <= 6; k++) s += bins[(i + k + 180) % 180]; return s; };
    for (const t of left) bins[Math.floor(off(way[t], 0) / QUARTER * 180 + 180) % 180] += area[t];
    let best = 0; for (let i = 1; i < 180; i++) if (near(i) > near(best)) best = i;
    if (near(best) < 0.04 * whole) break;
    let line = (best + 0.5) / 180 * QUARTER, sum = 0, all = 0;
    for (const t of left) { const d = off(way[t], line); if (Math.abs(d) < 3.5 * DEG) { sum += area[t] * d; all += area[t]; } }
    lines.push(line += all ? sum / all : 0);
    left = left.filter(t => Math.abs(off(way[t], line)) >= APART);
  }
  for (const t of faces) {
    const line = lines.reduce((a, b) => (a !== null && Math.abs(off(way[t], a)) <= Math.abs(off(way[t], b)) ? a : b), null);
    if (line !== null && Math.abs(off(way[t], line)) < TURN) way[t] = line + Math.round((way[t] - line) / QUARTER) * QUARTER;
    else way[t] = Math.round(way[t] / (5 * DEG)) * 5 * DEG; // a turret: every face its own way
  }
}

/** Which faces hang together: those that share a place and are `alike(t, o)`. Returns a function that names each face's group by one of its faces. */
function joined(xyz, corner, n, takes, alike) {
  const up = new Int32Array(n).map((_, t) => t), find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, last = new Map(); // the last face seen at each place, one of each kind
  for (let t = 0; t < n; t++) if (takes(t)) for (let k = 0; k < 3; k++) {
    const p = 3 * corner(3 * t + k), key = Math.imul(Math.round(xyz[p] * 50), 73856093) ^ Math.imul(Math.round(xyz[p + 1] * 50), 19349663) ^ Math.imul(Math.round(xyz[p + 2] * 50), 83492791);
    const here = last.get(key); if (!here) { last.set(key, [t]); continue; }
    let known = false;
    for (const o of here) if (alike(t, o)) { up[find(o)] = find(t); known = true; }
    if (!known) here.push(t);
  }
  return find;
}

/** The curved roofs: faces that hang together, turn step by step and all fall away from one upright line, or all toward it.
 *  Each gets a number, ROUND + k, for its way down, and an entry { x, z: where the line stands, out: 1 or -1, mid: the middle bearing }. */
function curves(xyz, corner, n, way, pitch, area) {
  const turn = (a, b) => { const d = (a - b) % (2 * Math.PI); return d > Math.PI ? d - 2 * Math.PI : d < -Math.PI ? d + 2 * Math.PI : d; };
  const find = joined(xyz, corner, n, t => area[t] > 0.1 && !Number.isNaN(way[t]), (t, o) => Math.abs(turn(way[t], way[o])) < 6 * DEG && Math.abs(pitch[t] - pitch[o]) < BEND), groups = new Map(), out = [];
  for (let t = 0; t < n; t++) if (area[t] > 0.1 && !Number.isNaN(way[t])) { const r = find(t); if (!groups.has(r)) groups.set(r, []); groups.get(r).push(t); }
  for (const faces of groups.values()) {
    let sx = 0, sz = 0; for (const t of faces) { sx += area[t] * Math.sin(way[t]); sz += area[t] * Math.cos(way[t]); }
    const mid = Math.atan2(sx, sz); let least = 0, most = 0; for (const t of faces) { const d = turn(way[t], mid); least = Math.min(least, d); most = Math.max(most, d); }
    if (faces.length < 8 || most - least < 10 * DEG || most - least > 300 * DEG) continue;
    // the place that all the lines down the faces pass, by least squares
    const at = t => [0, 2].map(k => (xyz[3 * corner(3 * t) + k] + xyz[3 * corner(3 * t + 1) + k] + xyz[3 * corner(3 * t + 2) + k]) / 3);
    let a = 0, b = 0, c = 0, e = 0, f = 0;
    for (const t of faces) { const [x, z] = at(t), s = Math.sin(way[t]), k = Math.cos(way[t]), g = s * z - k * x, w = area[t]; a += w * k * k; b -= w * s * k; c += w * s * s; e -= w * k * g; f += w * s * g; }
    const det = a * c - b * b, x = (e * c - b * f) / det, z = (a * f - b * e) / det;
    let side = 0, off = 0, all = 0;
    for (const t of faces) { const [p, q] = at(t), r = Math.hypot(p - x, q - z), s = Math.sin(way[t]), k = Math.cos(way[t]); side += Math.sign((p - x) * s + (q - z) * k); off += area[t] * (((p - x) * k - (q - z) * s) / r) ** 2; all += area[t]; }
    if (Math.abs(side) < faces.length || Math.sqrt(off / all) > 1.5 * DEG) continue;
    for (const t of faces) way[t] = ROUND + out.length;
    out.push({ x, z, out: Math.sign(side), mid: side > 0 ? mid : mid + Math.PI });
  }
  return out;
}

/**
 * Where each corner of a tiled roof lies on its slope. `xyz`: world positions (x east, y up, z south), `index`: the
 * triangles, or null. Returns `at`, three numbers per corner: metres along the eave, metres down the slope (0 at its
 * lowest corner, where a course ends), and 1 where tiles lie, 0 on level and small parts. A corner that two slopes share
 * is needed twice: then `from` names each new corner's old one, `index` holds the triangles anew, and `nrm` the normal of
 * a corner's own slope (0, 0, 0: keep the old one), so that the light does not bend over a hip either. Else they are null.
 */
export function slopes(xyz, index) {
  const count = xyz.length / 3, n = (index ? index.length : count) / 3, corner = i => (index ? index[i] : i);
  const none = { at: new Float32Array(3 * count), from: null, index: null, nrm: null };
  const area = new Float64Array(n), way = new Float64Array(n).fill(NaN), pitch = new Float64Array(n), out = new Float64Array(3 * n);
  let steep = false;
  for (let t = 0; t < n; t++) {
    const a = 3 * corner(3 * t), b = 3 * corner(3 * t + 1), c = 3 * corner(3 * t + 2);
    const ux = xyz[b] - xyz[a], uy = xyz[b + 1] - xyz[a + 1], uz = xyz[b + 2] - xyz[a + 2], vx = xyz[c] - xyz[a], vy = xyz[c + 1] - xyz[a + 1], vz = xyz[c + 2] - xyz[a + 2];
    let x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx; const l = Math.sqrt(x * x + y * y + z * z); if (!(l > 1e-9)) continue;
    if (y < -0.2 * l) { x = -x; y = -y; z = -z; } // wound the other way round: a roof is seen from above
    area[t] = l / 2; pitch[t] = Math.atan2(Math.sqrt(x * x + z * z), y); out[3 * t] = x; out[3 * t + 1] = y; out[3 * t + 2] = z;
    if (pitch[t] > LEVEL) { way[t] = Math.atan2(x, z); steep = true; }
  }
  if (!steep) return none;
  const curved = curves(xyz, corner, n, way, pitch, area);
  straighten(way, area);

  // faces that meet, look the same way and have one pitch are one slope
  const find = joined(xyz, corner, n, t => !Number.isNaN(way[t]), (t, o) => way[o] === way[t] && Math.abs(pitch[o] - pitch[t]) < BEND);
  const slope = new Map(); // of each: its size, its mean pitch and how far down it goes
  for (let t = 0; t < n; t++) if (!Number.isNaN(way[t])) { const r = find(t); let s = slope.get(r); if (!s) slope.set(r, s = { size: 0, tilt: 0, low: -Infinity, way: way[t] }); s.size += area[t]; s.tilt += area[t] * pitch[t]; }
  let any = false;
  for (const [r, s] of slope) {
    if (s.size < SMALL) { slope.delete(r); continue; }
    any = true; s.tilt /= s.size; Object.assign(s, { x: Math.sin(s.way), z: Math.cos(s.way), flat: Math.cos(s.tilt), steep: Math.sin(s.tilt), round: curved[s.way - ROUND], eave: 0 });
  }
  if (!any) return none;
  const reach = (c, p) => Math.hypot(xyz[p] - c.x, xyz[p + 2] - c.z);
  const down = (s, p) => (s.round ? s.round.out * reach(s.round, p) : xyz[p] * s.x + xyz[p + 2] * s.z) * s.flat - xyz[p + 1] * s.steep;
  // along the eave; on a curved roof the bearing from its middle, in metres of its lowest edge
  const along = (s, p) => { if (!s.round) return xyz[p] * s.z - xyz[p + 2] * s.x; const { x, z, out, mid } = s.round, a = xyz[p] - x, b = xyz[p + 2] - z, m = Math.sin(mid), k = Math.cos(mid); return out * s.eave * Math.atan2(a * k - b * m, a * m + b * k); };
  const of = new Int32Array(n).fill(-1);
  for (let t = 0; t < n; t++) if (!Number.isNaN(way[t])) { const r = find(t), s = slope.get(r); if (s) { of[t] = r; for (let k = 0; k < 3; k++) { const p = 3 * corner(3 * t + k), d = down(s, p); if (d > s.low) { s.low = d; if (s.round) s.eave = reach(s.round, p); } } } }

  // a corner belongs to the first slope that uses it; every other slope there gets a corner of its own
  const first = new Int32Array(count).fill(-2), again = new Map(), more = [], tri = new Uint32Array(3 * n);
  for (let i = 0; i < 3 * n; i++) {
    const old = corner(i), r = of[(i - i % 3) / 3]; tri[i] = old;
    if (first[old] === -2) first[old] = r;
    else if (first[old] !== r) {
      const key = old * (n + 1) + r + 1; let id = again.get(key);
      if (id === undefined) { id = count + more.length; again.set(key, id); more.push(old); }
      tri[i] = id;
    }
  }
  const all = count + more.length, at = new Float32Array(3 * all), nrm = more.length ? new Float32Array(3 * all) : null;
  for (let i = 0; i < 3 * n; i++) {
    const t = (i - i % 3) / 3; if (of[t] < 0) continue;
    const s = slope.get(of[t]), p = 3 * corner(i), q = 3 * tri[i];
    at[q] = along(s, p); at[q + 1] = down(s, p) - s.low; at[q + 2] = 1;
    if (nrm) for (let k = 0; k < 3; k++) nrm[q + k] += out[3 * t + k];
  }
  if (!nrm) return { ...none, at };
  for (let q = 0; q < nrm.length; q += 3) { const l = Math.hypot(nrm[q], nrm[q + 1], nrm[q + 2]); if (l > 0) for (let k = 0; k < 3; k++) nrm[q + k] /= l; }
  const from = new Uint32Array(all); for (let i = 0; i < all; i++) from[i] = i < count ? i : more[i - count];
  return { at, from, index: tri, nrm };
}

/**
 * The flat roofs among the triangles of a mesh. `xyz`: points in the world, `index`: three to a triangle. Returns for each point `way`, the way
 * of its roof's sheets, along the longest edge that the roof ends in, in whole degrees 0 to 179 (255: on no flat roof), and `seed`, a number
 * from 0 to 1 that all points of one roof share, and that only its place decides.
 */
export function flatRoofs(xyz, index) {
  const n = xyz.length / 3, way = new Uint8Array(n).fill(255), seed = new Float32Array(n), level = [], at = new Map(), same = new Map(), v = (i, k) => xyz[3 * i + k];
  for (let t = 0; t < index.length; t += 3) {
    const a = index[t], b = index[t + 1], c = index[t + 2];
    const ux = v(b, 0) - v(a, 0), uy = v(b, 1) - v(a, 1), uz = v(b, 2) - v(a, 2), wx = v(c, 0) - v(a, 0), wy = v(c, 1) - v(a, 1), wz = v(c, 2) - v(a, 2);
    const x = uy * wz - uz * wy, y = uz * wx - ux * wz, z = ux * wy - uy * wx;
    if (y > 0.995 * Math.hypot(x, y, z)) level.push(t);
  }
  const up = new Map(), edges = new Map(), best = new Map();
  const find = i => { while (up.get(i) !== i) { up.set(i, up.get(up.get(i))); i = up.get(i); } return i; };
  for (const t of level) {
    for (let k = 0; k < 3; k++) { // points of one place are one: a corner can be there once for each colour
      const i = index[t + k], key = `${Math.round(v(i, 0) * 100)},${Math.round(v(i, 1) * 100)},${Math.round(v(i, 2) * 100)}`;
      if (!at.has(key)) { at.set(key, i); up.set(i, i); } same.set(i, at.get(key));
    }
    const [a, b, c] = [0, 1, 2].map(k => same.get(index[t + k])); up.set(find(b), find(a)); up.set(find(c), find(a));
    for (const [p, q] of [[a, b], [b, c], [c, a]]) { const k = p < q ? p * n + q : q * n + p; edges.set(k, (edges.get(k) ?? 0) + 1); }
  }
  for (const [k, times] of edges) if (times === 1) { // an edge of one triangle only is the roof's own
    const p = Math.floor(k / n), q = k % n, dx = v(q, 0) - v(p, 0), dz = v(q, 2) - v(p, 2), long = Math.hypot(dx, dz), r = find(p);
    if (long > (best.get(r)?.long ?? 0)) best.set(r, { long, way: (Math.round(Math.atan2(-dz, dx) / DEG) + 360) % 180, seed: cellDice(Math.round(v(p, 0) + v(q, 0)), Math.round(v(p, 2) + v(q, 2))) });
  }
  for (const t of level) for (let k = 0; k < 3; k++) { const i = index[t + k], b = best.get(find(same.get(i))); way[i] = b?.way ?? 0; seed[i] = b?.seed ?? 0; }
  return { way, seed };
}

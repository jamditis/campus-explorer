// Makes viewer/shop-rooms.js: the room behind the glass of each shop that a sign or the map names.
//   node tools/town/shop_rooms.mjs            (needs the export's node tools: npm ci in tools/web-export)
// From tools/town/bloomfield/shops.json ([name, kind, the middles of its windows, x and z in metres]), the glass of the squares in models/bloomfield and the outlines in plan.json. Run it again when a front moves.
// A room is a box: its front is the first window's wall. Its ends are half a metre past its last glass, less where the next shop or the end of the building is nearer. Its depth is its kind's, never past the back of
// the building, and round a corner it reaches the last window of the side. UNVERIFIED: the depth of every room.
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { reader } from '../web-export/level_file.mjs';
import { parts } from '../../viewer/lamp-math.js';

const ROOT = new URL('../../', import.meta.url), read = f => JSON.parse(readFileSync(new URL(f, ROOT), 'utf8')), GAP = 0.3, PAST = 0.5;
const DEEP = { plain: 7, cafe: 6.5, eat: 8, takeaway: 5, pizza: 5.5, deli: 6, bar: 7, hair: 6.5, nails: 7, health: 5, goods: 10, grocery: 10, pharmacy: 8, clothes: 8, phones: 6, cases: 5.5, laundry: 8, office: 5.5, bank: 7, garage: 9, furniture: 9, mats: 9 };
const ORDER = ['plain', 'cafe', 'eat', 'takeaway', 'pizza', 'deli', 'bar', 'hair', 'nails', 'health', 'goods', 'grocery', 'pharmacy', 'clothes', 'phones', 'cases', 'laundry', 'office', 'bank', 'garage', 'furniture', 'mats']; // KINDS of shops-math.js

/** The windows of the town: panes with no more than a frame between them, each with its box and the way it looks. */
async function windows() {
  const io = await reader(), dir = new URL('models/bloomfield/', ROOT), out = [];
  for (const f of readdirSync(dir).filter(f => f.endsWith('.glb'))) {
    const list = [];
    for (const n of (await io.read(new URL(f, dir).pathname)).getRoot().listNodes()) for (const p of n.getMesh()?.listPrimitives() ?? []) {
      if (p.getMaterial()?.getName() !== 'window' || n.getExtension('EXT_mesh_gpu_instancing')) continue;
      const a = p.getAttribute('POSITION'), m = n.getWorldMatrix(), xyz = new Float32Array(3 * a.getCount()), v = [], index = p.getIndices()?.getArray() ?? null;
      for (let i = 0; i < a.getCount(); i++) { a.getElement(i, v); for (let k = 0; k < 3; k++) xyz[3 * i + k] = m[k] * v[0] + m[4 + k] * v[1] + m[8 + k] * v[2] + m[12 + k]; }
      const { list: own, of } = parts(xyz, index), first = list.length; list.push(...own.map(o => ({ box: o.box, n: [0, 0], of: f })));
      for (let t = 0; t + 2 < (index ? index.length : a.getCount()); t += 3) {
        const [i, j, k] = [t, t + 1, t + 2].map(q => (index ? index[q] : q)), g = list[first + of[i]], at = (q, c) => xyz[3 * q + c], e = [0, 1, 2].map(c => at(j, c) - at(i, c)), h = [0, 1, 2].map(c => at(k, c) - at(i, c));
        if (g) { g.n[0] += e[1] * h[2] - e[2] * h[1]; g.n[1] += e[0] * h[1] - e[1] * h[0]; }
      }
    }
    const up = list.map((_, i) => i), find = i => { while (up[i] !== i) i = up[i]; return i; };
    for (let i = 0; i < list.length; i++) for (let j = 0; j < i; j++) if ([0, 1, 2].every(k => list[i].box[k] - list[j].box[k + 3] <= GAP && list[j].box[k] - list[i].box[k + 3] <= GAP)) up[find(i)] = find(j);
    const whole = new Map(); list.forEach((g, i) => { const r = find(i), w = whole.get(r); if (!w) whole.set(r, { box: [...g.box], n: [...g.n], panes: [g] }); else { w.panes.push(g); w.n[0] += g.n[0]; w.n[1] += g.n[1]; for (let k = 0; k < 6; k++) w.box[k] = (k < 3 ? Math.min : Math.max)(w.box[k], g.box[k]); } });
    for (const w of whole.values()) { const l = Math.hypot(...w.n); if (l < 0.5) continue; out.push({ ...w, n: [w.n[0] / l, w.n[1] / l], at: [(w.box[0] + w.box[3]) / 2, (w.box[2] + w.box[5]) / 2] }); }
  }
  return out;
}
const inside = (ring, x, z) => { let odd = false; for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) { const [a, b] = ring[i], [c, d] = ring[j]; if ((b > z) !== (d > z) && x < a + (z - b) * (c - a) / (d - b)) odd = !odd; } return odd; };

const all = await windows(), plan = read('tools/town/bloomfield/plan.json').buildings.map(b => b.body.map(([ring]) => ring.map(([x, y]) => [x, 7040 - y]))), rows = [];
/** The window with its middle at (x, z): the lowest of the large ones there. */
const windowAt = (name, x, z) => {
  const near = all.filter(w => Math.hypot(w.at[0] - x, w.at[1] - z) < 1.5 && w.box[4] - w.box[1] > 1.7), low = Math.min(...near.map(w => w.box[1]));
  if (!near.length) throw new Error(`${name}: no window at ${x}, ${z}`);
  return near.filter(w => w.box[1] < low + 1.5).reduce((a, b) => (Math.hypot(b.at[0] - x, b.at[1] - z) < Math.hypot(a.at[0] - x, a.at[1] - z) ? b : a));
};
const shops = read('tools/town/bloomfield/shops.json').map(([name, kind, at]) => ({ name, kind, glass: [...new Set(at.map(([x, z]) => windowAt(name, x, z)))] }));
for (const shop of shops) {
  const { name, kind, glass } = shop, n = glass[0].n, d = [-n[0], -n[1]], r = [-d[1], d[0]]; // inward, and to the right seen from the street
  const u = ([x, z]) => x * r[0] + z * r[1], v = ([x, z]) => x * d[0] + z * d[1];
  /** The ends of a window along its own wall. */
  const ends = w => { const way = [w.n[1], -w.n[0]], s = Math.sign(way[0] * way[1]) || 1, [x0, , z0, x1, , z1] = w.box; return Math.abs(way[0]) < 0.02 ? [[x0, z0], [x0, z1]] : Math.abs(way[1]) < 0.02 ? [[x0, z0], [x1, z0]] : s > 0 ? [[x0, z0], [x1, z1]] : [[x0, z1], [x1, z0]]; };
  const faces = w => w.n[0] * n[0] + w.n[1] * n[1], front = glass.filter(w => faces(w) > 0.7), side = glass.filter(w => Math.abs(faces(w)) <= 0.7), points = front.flatMap(ends), plane = Math.min(...points.map(v));
  const mid = points.map(u).reduce((a, b) => a + b) / points.length, house = plan.find(rings => rings.some(ring => inside(ring, glass[0].at[0] + d[0], glass[0].at[1] + d[1]))) ?? [];
  const within = (a, b) => house.some(ring => inside(ring, a * r[0] + b * d[0], a * r[1] + b * d[1]));
  let lo = Math.min(...points.map(u)) - PAST, hi = Math.max(...points.map(u)) + PAST;
  const others = shops.filter(o => o !== shop).flatMap(o => o.glass).filter(w => faces(w) > 0.9 && Math.abs(v(w.at) - plane) < 2).map(w => ends(w).map(u));
  for (const o of others) { const a = Math.min(...o), b = Math.max(...o); if (b < mid && b > lo - PAST) lo = Math.max(lo, (b + lo + PAST) / 2); if (a > mid && a < hi + PAST) hi = Math.min(hi, (a + hi - PAST) / 2); }
  for (const w of side) { const a = u(w.at); if (a < mid) lo = a; else hi = a; } // the glass round the corner is the room's side wall
  // the depth: the building's, looked for along three lines
  let back = 30; for (const s of [0.15, 0.5, 0.85]) { let b = 0.6; while (b < 30 && within(lo + (hi - lo) * s, plane + b)) b += 0.25; if (b > 1.2) back = Math.min(back, b - 0.3); }
  const dice = Math.abs(Math.sin(glass[0].at[0] * 12.9 + glass[0].at[1] * 78.2)), want = Math.max(DEEP[kind] * (0.75 + 0.5 * dice), ...side.flatMap(ends).map(p => v(p) - plane + PAST), ...glass.filter(w => faces(w) < -0.7).map(w => v(w.at) - plane)), deep = Math.max(2, Math.min(back, want));
  const floor = Math.min(...glass.map(w => w.box[1])), sill = Math.max(...front.map(w => w.box[1])) - floor, foot = floor - (Math.max(...glass.flatMap(w => w.panes).map(p => p.box[4] - p.box[1])) > 1.95 ? 0.1 : 0.45), high = Math.min(5.5, Math.max(...glass.map(w => w.box[4])) - foot + 0.3);
  const sign = front.reduce((a, b) => (b.box[4] - b.box[1] + Math.hypot(b.box[3] - b.box[0], b.box[5] - b.box[2]) > a.box[4] - a.box[1] + Math.hypot(a.box[3] - a.box[0], a.box[5] - a.box[2]) ? b : a));
  const corner = [lo * r[0] + plane * d[0], lo * r[1] + plane * d[1]], f = (q, p = 2) => +q.toFixed(p);
  rows.push([f(corner[0]), f(corner[1]), f(Math.atan2(r[1], r[0]), 4), f(hi - lo), f(deep), f(high), f(foot), ORDER.indexOf(kind), f(u(sign.at) - lo + 0.25 * (ends(sign).map(u)[1] - ends(sign).map(u)[0])), name]);
  if (back < want || process.argv.includes('--list')) console.log(`${name}: ${f(hi - lo, 1)} m wide, ${f(deep, 1)} deep (building ${f(back, 1)}), ${f(high, 1)} high, sill ${f(sill, 1)}${side.length ? ', round a corner' : ''}`);
}
writeFileSync(new URL('viewer/shop-rooms.js', ROOT), `// Made by tools/town/shop_rooms.mjs from tools/town/bloomfield/shops.json: do not edit by hand.
/** The room behind each shop's glass: the left corner of its front seen from the street (x, z), the turn of its front, its width, its depth and its height in metres, its floor, its kind (shops-math.js KINDS), and where a sign may hang in its glass. */
export const SHOPS = [
${rows.map(([...r]) => `  [${r.slice(0, 9).join(', ')}], // ${r[9]}`).join('\n')}
];
`);
console.log(rows.length, 'rooms');

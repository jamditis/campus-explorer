// Counts, on a built site, where the ground's pieces do not agree in height: curbs over the walk behind them, curbs under
// the asphalt, curb ends cut off in the open, covers that do not lie on their ground, road sheets with a step between them.
// With --limits it fails when a count is over LIMITS: CI runs it on the built site, since a new area's plan, or a step of
// site.sh in another place, brings the walls back at once and nothing else in the build looks at it. It takes about 10 seconds.
//   node curb_check.mjs MODELS_DIR [OUT.json | --limits]
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { readdirSync, writeFileSync } from 'node:fs';
import { along, COVER, CURB, parts, plane, rim, WIDTH } from './curbs.mjs';
import { toModel } from './glbcut.mjs';
import { kind, TopIndex, upness } from './pave.mjs';

// metres (ends and covers: how many) on the campus; what is left are slopes just behind a curb of the interchange and places
// where two plans meet. Before level_curbs.mjs they were 9008, 32206, 1103, 208 and 1091
const LIMITS = { 'over the walk behind': 750, 'over the lawn behind': 3000, 'ends cut in the open': 200, 'covers off their ground': 50, 'step between road sheets': 400 };
const [dir, out] = process.argv.slice(2);
if (!dir) { console.error('usage: node curb_check.mjs MODELS_DIR [OUT.json | --limits]'); process.exit(2); }
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
// the far land's triangles are up to a kilometre long and lie beside no curb
const small = t => [0, 1].every(k => Math.max(t[0][k], t[1][k], t[2][k]) - Math.min(t[0][k], t[1][k], t[2][k]) < 60);
const ground = new TopIndex(), curbTop = new TopIndex(), curbs = [], covers = [], roads = [];
for (const f of readdirSync(dir).filter(f => /^(\w+_)?(t_-?\d+_-?\d+|context)\.glb$|^bloomfield_-?\d+_-?\d+\.glb$/.test(f)).sort()) {
  const doc = await io.read(`${dir}/${f}`);
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    for (const prim of mesh.listPrimitives()) {
      if (prim.getMode() !== 4 || !prim.getIndices()) continue;
      const mat = prim.getMaterial()?.getName() ?? '', cat = prim.getMaterial()?.getExtras()?.cat ?? '';
      const curb = CURB.test(mat), cover = COVER.test(mat), k = curb || cover ? null : kind(mesh.getName(), mat, cat);
      if (!curb && !cover && !k) continue;
      const w = node.getWorldMatrix(), pos = prim.getAttribute('POSITION'), ix = prim.getIndices().getArray(), p = [0, 0, 0];
      const P = Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, p))), tris = [];
      for (let t = 0; t < ix.length; t += 3) tris.push([P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]]);
      const label = { k, road: cat === 'asphalt', name: mesh.getName(), f };
      if (curb) { curbs.push([f, mesh.getName(), tris]); for (const t of tris) curbTop.add(...t); }
      else if (cover) covers.push([f, mesh.getName(), tris]);
      else { for (const t of tris) if (small(t)) ground.add(...t, label); if (label.road && k === 'paving') roads.push([label, tris]); }
    }
  }
}
// the top ground at (x, y) that lies no more than `over` above and `under` below z
const near = (x, y, z, over = 0.6, below = 1) => {
  let best = null;
  for (const h of ground.all(x, y)) if (h[0] < z + over && h[0] > z - below && (!best || h[0] > best[0])) best = h;
  return best;
};
const r3 = v => Math.round(v * 1000) / 1000, n = {}, bad = [];
const count = (k, by = 1) => { n[k] = (n[k] ?? 0) + by; };
const note = (what, p, f, name, v) => bad.push({ what, at: p.map(r3), tile: f, name, v: r3(v) });
const hist = {}, face = {}, samples = [];
for (const [f, name, all] of curbs) for (const part of parts(all)) for (const e of rim(part)) {
  // long edges: the top ends within its width inward; the others are ends
  const m = [(e.a[0] + e.b[0]) / 2, (e.a[1] + e.b[1]) / 2, (e.a[2] + e.b[2]) / 2];
  const own = (x, y) => curbTop.all(x, y).some(h => Math.abs(h[0] - m[2]) < 0.25);
  if (own(m[0] - e.n[0] * WIDTH * 1.6, m[1] - e.n[1] * WIDTH * 1.6)) {
    if (e.l > WIDTH * 1.6) continue;
    const q = [m[0] + e.n[0] * 0.12, m[1] + e.n[1] * 0.12];
    count('ends');
    if (own(...q)) continue; // the next curb goes on
    const g = near(...q, m[2]);
    if (!g || m[2] - g[0] > 0.05) { count('ends cut in the open'); note('end', m, f, name, g ? m[2] - g[0] : 9); }
    continue;
  }
  for (const [p, len] of along(e.a, e.b, 1)) {
    const front = near(p[0] + e.n[0] * 0.1, p[1] + e.n[1] * 0.1, p[2]), back = near(p[0] - e.n[0] * (WIDTH + 0.1), p[1] - e.n[1] * (WIDTH + 0.1), p[2]);
    // each metre once, from the road's side; without a road, from the lower side
    const fr = !!front?.[1].road, br = !!back?.[1].road;
    if (fr !== br ? br : (front?.[0] ?? -99) > (back?.[0] ?? -99)) continue;
    if (fr === br && Math.abs((front?.[0] ?? -99) - (back?.[0] ?? -99)) < 1e-6) continue;
    count('curb', len);
    const mid = near(p[0] - e.n[0] * WIDTH / 2, p[1] - e.n[1] * WIDTH / 2, p[2]);
    if (mid && mid[1].road && mid[0] > p[2] + 0.002) { count('curb under the asphalt', len); note('buried', p, f, name, mid[0] - p[2]); continue; }
    if (fr === br) count(fr ? 'curb with road on both sides' : 'curb with no road beside it', len);
    samples.push([p[0], p[1], p[2], e.n[0], e.n[1], front?.[0] ?? null, back?.[0] ?? null, back ? (br ? 2 : back[1].k === 'soft' ? 1 : 0) : 3].map(v => v && r3(v)));
    if (!back) { count('nothing behind', len); continue; }
    const d = p[2] - back[0], b = Math.round(Math.max(-0.3, Math.min(0.5, d)) * 50) / 50;
    if (!br) hist[b] = (hist[b] ?? 0) + len;
    if (front) { const s = Math.round(Math.min(0.5, p[2] - front[0]) * 50) / 50; face[s] = (face[s] ?? 0) + len; }
    if (!br && d > 0.02) { const k = `over the ${back[1].k === 'soft' ? 'lawn' : 'walk'} behind`; count(k, len); note('wall', p, f, name, d); }
    if (!br && d < -0.03) { count('under what is behind', len); note('sunk', p, f, name, d); }
  }
}
for (const [f, name, all] of covers) for (const part of parts(all)) {
  const z = part.flat().map(p => p[2]), hi = Math.max(...z), lo = Math.min(...z), top = part.filter(t => (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 1e-6 && upness(...t) > 0.8).flat();
  const xs = part.flat().map(p => p[0]), ys = part.flat().map(p => p[1]), size = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys));
  if (hi - lo > 0.12 + size * 0.15 || size < 0.2 || !top.length) continue; // a post, a box, a lamp's foot
  const [x, y, h, q, r] = plane(top), road = near(x, y, hi, 0.1, 0.4)?.[1].road, over = top.map(p => { const g = near(p[0], p[1], hi, 0.1, 0.4); return g && g[1].road === road && h + q * (p[0] - x) + r * (p[1] - y) - g[0]; })
    .filter(v => typeof v === 'number');
  if (!over.length) continue;
  const a = Math.min(...over), b = Math.max(...over);
  count('covers');
  if (a < 0.001 || b > 0.025) { count(a < 0.001 ? 'covers partly under the ground' : 'covers over the ground'); note('cover', [x, y, h], f, name, b - a); }
}
// steps between two road sheets: along the edges that one triangle of a sheet uses, where the sheet is the top one and the
// next lies lower (seen from above, a dark line; a sheet's rim under another road is hidden)
for (const [label, tris] of roads) for (const e of rim(tris)) for (const [p, len] of along(e.a, e.b, 1)) {
  const out = near(p[0] + e.n[0] * 0.06, p[1] + e.n[1] * 0.06, p[2], 0.35, 0.35), own = near(p[0] - e.n[0] * 0.06, p[1] - e.n[1] * 0.06, p[2], 0.35, 0.35);
  if (!out?.[1].road || !own?.[1].road || own[0] > p[2] + 0.02 || curbTop.top(p[0], p[1]) !== null) continue;
  count('edge between road sheets', len);
  if (p[2] - out[0] > 0.015) { count('step between road sheets', len); note('sheet', p, label.f, label.name, p[2] - out[0]); }
}
for (const [k, v] of Object.entries(n).sort()) console.log(`curb check: ${k}: ${Math.round(v)}`);
if (out === '--limits') {
  n['covers off their ground'] = (n['covers over the ground'] ?? 0) + (n['covers partly under the ground'] ?? 0);
  const over = Object.entries(LIMITS).filter(([k, most]) => (n[k] ?? 0) > most);
  for (const [k, most] of over) console.error(`curb check: ${k}: ${Math.round(n[k])}, over the limit of ${most}`);
  if (!n.curb || over.length) process.exit(1);
} else if (out) writeFileSync(out, JSON.stringify({ n, hist, face, bad, samples }));

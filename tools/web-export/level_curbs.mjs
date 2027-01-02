// The ground's pieces agree in height at the curbs, in the site build (site.sh). The scripted ground (blender/scripted/ground.py)
// is one mesh, so walk and lawn meet the road's edge at the road's height, with the curb 15 cm over both, like a little wall. The
// LiDAR shows the step that the smoothing of that mesh took out: 11 to 13 cm from road to walk in the middle. It runs twice.
// With --roads, before road_gaps.mjs and pave_ground.mjs, which then see one road:
//  1. what is left of the older ground's roads, gutters, curbs and terrain inside a scripted road goes: its edges stood out of
//     the asphalt as lines and strips;
//  2. where one road sheet's rim stands over the next, that one comes up to it over 2 m, with the walk, lawn, curb and
//     paint beside it. Else no road moves.
// Without it, after pave_ground.mjs and ground_edges.mjs, which would take ground that stands over the road beside it down again:
//  3. a curb comes down to the road over RAMP metres at an end where nothing goes on;
//  4. walk, brick border and lawn behind a curb come up to its top and ease out over EASE metres (curbs.lift), held where a road
//     has no curb, at doors and at stairs. Every piece of ground there goes up by the same field, so they still meet;
//  5. covers and flat things on that ground (paint, tactile plates) follow it;
//  6. what stands on it goes up with it: plants and fences along the lift, lamps, benches, signs and other small things whole
//     (things.mjs). Buildings, walls, stairs and what touches them stay;
//  7. a curb with the same road on both sides, left where one area's plan reaches into another's road, goes.
// Runs on the tiles' copies in _site, so every export gets it without a tile change.
//   node level_curbs.mjs MODELS_DIR [DOORS.json | --roads]   (without --roads it can be shared out, share.mjs)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { along, COVER, CURB, JOIN, keeps, lay, lift, LIP, Near, OVER, parts, plane, RAMP, rim, room, WIDTH } from './curbs.mjs';
import { dropUnused, rewrite, standOf, toModel, turned } from './glbcut.mjs';
import { kind, LMIN, normals, reach, refine, TERRAIN_REACH, TopIndex, upness } from './pave.mjs';
import { boxOf, FENCE, long, PLANT, Things } from './things.mjs';
import { cellId, meet as holds, sumCells } from './cells.mjs';
import { having } from './outline.mjs';
import { mine, out as outOf, shared } from './share.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const [dir, doorFile] = process.argv.slice(2), ROADS = doorFile === '--roads';
if (ROADS && process.env.SHARE) throw new Error('level curbs: the two passes of --roads change the tiles one after the other');
if (!dir) { console.error('usage: node level_curbs.mjs MODELS_DIR [DOORS.json | --roads]'); process.exit(2); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const files = readdirSync(dir).filter(f => /^(\w+_)?(t_-?\d+_-?\d+|context)\.glb$/.test(f) && !f.startsWith('sw_in_')).sort();
const SCRIPTED_ROAD = /^SW_ground_\w+_asphalt/, OLD_EDGE = /curb|kerb|gutter/i, STAIR = /step|stair|tread|ramp/i, DOOR = /(^|_)doors?(_|$)|^DOOR_/i;
const ON_TOP = /wall|deck|roof|terrace|stair|step|bridge|landing|porch/i; // a fence on something that stays
const BUILT = /^SW_(?!ground_)/; // paving by its material, but a deck, foundation, facade, platform or wall of the scripted builds: a thing, no ground
const small = t => [0, 1].every(k => Math.max(t[0][k], t[1][k], t[2][k]) - Math.min(t[0][k], t[1][k], t[2][k]) < 60); // not the far land's faces

function* prims(doc) {
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    for (const prim of mesh.listPrimitives()) {
      if (prim.getMode() !== 4 || !prim.getIndices()) continue;
      const mat = prim.getMaterial()?.getName() ?? '', cat = prim.getMaterial()?.getExtras()?.cat ?? '', name = mesh.getName();
      const what = PLANT.test(mat) ? 'plant' : CURB.test(mat) ? 'curb' : COVER.test(mat) ? 'cover' : kind(name, mat, cat) ?? 'other', road = what === 'paving' && cat === 'asphalt';
      yield { node, mesh, prim, mat, cat, name, road, what: (what === 'paving' || what === 'soft') && !road && BUILT.test(name) ? 'other' : what };
    }
  }
}
// the road of one area is one sheet, whatever tiles and materials it is cut into
const area = name => name.replace(/_-?\d+_-?\d+(_UNVERIFIED\w*)?(\.\d+)?$/, '');
const pointsOf = (w, prim) => { const pos = prim.getAttribute('POSITION'), p = [0, 0, 0]; return Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, p))); };
const trisOf = (P, ix) => { const out = []; for (let t = 0; t < ix.length; t += 3) out.push([P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]]); return out; };
const save = async (f, doc) => {
  for (const a of doc.getRoot().listAccessors()) if (!a.listParents().some(x => x.propertyType !== 'Root')) a.dispose();
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  const path = `${dir}/${f}`;
  writeFileSync(`${outOf(dir)}/${f}`, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
};
// a mesh that two nodes share is changed for one of them only: it gets a copy of its own first
function ownPrim(doc, node, prim) {
  const mesh = node.getMesh();
  if (mesh.listParents().filter(x => x.propertyType === 'Node').length < 2) return prim;
  const copy = doc.createMesh(mesh.getName()).setExtras(mesh.getExtras());
  let mine = prim;
  for (const p of mesh.listPrimitives()) { const c = p.clone(); for (const s of c.listSemantics()) c.setAttribute(s, c.getAttribute(s).clone()); copy.addPrimitive(c); if (p === prim) mine = c; }
  node.setMesh(copy);
  return mine;
}

// what is left of the older roads and curbs inside a scripted road
if (ROADS) await leftovers();
async function leftovers() {
  const scripted = new TopIndex(0.9);
  for (const f of having(dir, files, (mat, box, mesh) => SCRIPTED_ROAD.test(mesh))) for (const { node, prim, name, road } of prims(await io.read(`${dir}/${f}`)))
    if (road && SCRIPTED_ROAD.test(name)) for (const t of trisOf(pointsOf(node.getWorldMatrix(), prim), prim.getIndices().getArray())) scripted.add(...t);
  const onRoad = (x, y, z) => scripted.all(x, y).some(([h]) => Math.abs(h - z) < 0.3);
  let left = 0;
  for (const f of having(dir, files, (mat, [x0, y0, x1, y1], mesh) => !/^SW_/.test(mesh) && scripted.meets([x0, y0], [x1, y1], [x1, y1]))) {
    const doc = await io.read(`${dir}/${f}`);
    let gone = 0;
    for (const { node, prim, mat, cat, what, name, road } of [...prims(doc)]) {
      if (/^SW_/.test(name) || !(road || OLD_EDGE.test(`${name} ${mat}`) || what === 'soft' && reach(name, cat) === TERRAIN_REACH)) continue;
      const P = pointsOf(node.getWorldMatrix(), prim), ix = prim.getIndices().getArray(), keep = [];
      for (let t = 0; t < ix.length; t += 3) {
        const T = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]], m = [0, 1, 2].map(k => (T[0][k] + T[1][k] + T[2][k]) / 3);
        // corners a hair inside, so a triangle that ends at the road's rim counts
        if (![m, ...T.map(p => p.map((v, k) => v + (m[k] - v) * 0.05))].every(p => onRoad(...p))) keep.push(ix[t], ix[t + 1], ix[t + 2]);
      }
      if (keep.length === ix.length) continue;
      gone += (ix.length - keep.length) / 3;
      const own = ownPrim(doc, node, prim);
      if (keep.length) rewrite(own, P.length, [], keep);
      else { const mesh = node.getMesh(); mesh.removePrimitive(own); own.dispose(); if (!mesh.listPrimitives().length) node.setMesh(null); }
    }
    if (!gone) continue;
    left += gone;
    dropUnused(doc);
    await save(f, doc);
  }
  console.log(`level curbs: ${left} triangles of older ground inside a scripted road out`);
}

// the curbs, and the ground, stairs and walls near them
let curbs = [], where = new Set();
const cell = (x, y) => cellId(Math.floor(x / 8), Math.floor(y / 8)), todo = mine(dir, files), covers = [];
/** Calls `tell` with each 8 m cell of triangle t's plan box, until it answers true: whether it did. */
const cellsOf = (t, tell) => {
  const [a, b, c] = t, { min, max, floor } = Math, x1 = max(a[0], b[0], c[0]) / 8, y0 = floor(min(a[1], b[1], c[1]) / 8), y1 = max(a[1], b[1], c[1]) / 8;
  for (let x = floor(min(a[0], b[0], c[0]) / 8); x <= x1; x++) for (let y = y0; y <= y1; y++) if (tell(cellId(x, y))) return true;
  return false;
};
const round = T => { for (const t of T) for (const p of t) for (const dx of [-16, -8, 0, 8, 16]) for (const dy of [-16, -8, 0, 8, 16]) where.add(cell(p[0] + dx, p[1] + dy)); };
for (const f of having(dir, files, mat => CURB.test(mat) || COVER.test(mat))) for (const { node, prim, what } of prims(await io.read(`${dir}/${f}`))) if (what === 'curb' || what === 'cover') (what === 'curb' ? curbs : covers).push(trisOf(pointsOf(node.getWorldMatrix(), prim), prim.getIndices().getArray()));
curbs.forEach(round); covers.forEach(round);
const tops = new TopIndex();
for (const T of curbs) for (const t of T) tops.add(...t);
// one process of several needs the curbs, and the ground at them, within AWAY cells of its own tiles: nothing here reaches as far
const AWAY = 5;
if (shared) {
  const own = new Set(), region = new Set(), here = k => region.has(k), put = k => { if (where.has(k)) own.add(k); };
  for (const f of todo) {
    const doc = await io.read(`${dir}/${f}`);
    for (const { node, prim } of prims(doc)) for (const t of trisOf(pointsOf(node.getWorldMatrix(), prim), prim.getIndices().getArray())) if (small(t)) cellsOf(t, put);
    for (const node of doc.getRoot().listNodes()) {
      const at = node.getMesh() && node.getExtension('EXT_mesh_gpu_instancing')?.getAttribute('TRANSLATION'), p = [0, 0, 0];
      if (at) for (let i = 0; i < at.getCount(); i++) put(cell(...toModel(node.getWorldMatrix(), at.getElement(i, p))));
    }
  }
  for (const k of own) for (let i = -AWAY; i <= AWAY; i++) for (let j = -AWAY; j <= AWAY; j++) region.add(k + cellId(i, j) - cellId(0, 0));
  curbs = curbs.map(T => { const far = new Set(parts(T).filter(part => !part.some(t => cellsOf(t, here))).flat()); return T.filter(t => !far.has(t)); });
  where = new Set(); curbs.forEach(round); covers.forEach(T => round(T.filter(t => cellsOf(t, here))));
}
covers.length = 0;
const sums = sumCells(where), at8 = v => Math.floor(v / 8), beside8 = having(dir, files, (_, [x0, y0, x1, y1]) => holds(sums, at8(x0), at8(x1), at8(y0), at8(y1))); // the tiles with something near a curb
const byCurb = t => cellsOf(t, k => where.has(k));
const nearCurb = t => small(t) && byCurb(t);
const paves = name => p => kind(name, p.getMaterial()?.getName() ?? '', p.getMaterial()?.getExtras()?.cat ?? '') === 'paving';
// a platform, a deck or a terrace is a thing and stays: the ground under its top, where pave_ground.mjs put it, may not rise through it
const decks = new TopIndex(0.9);
const ground = new TopIndex(), roads = [], held = new Near(2), open = new Near(2), sills = [], others = []; // others: [name, triangles] of what may hold small things
/** Whether the box of a mesh part meets the cells of `g` (sumCells). */
const partIn = (g, w, pos) => {
  const [lo, hi] = [pos.getMinNormalized([]), pos.getMaxNormalized([])], at = [0, 1, 2, 3, 4, 5, 6, 7].map(k => toModel(w, [k & 1 ? hi[0] : lo[0], k & 2 ? hi[1] : lo[1], k & 4 ? hi[2] : lo[2]])), xs = at.map(p => p[0]), ys = at.map(p => p[1]);
  return holds(g, at8(Math.min(...xs)), at8(Math.max(...xs)), at8(Math.min(...ys)), at8(Math.max(...ys)));
};
for (const f of beside8) for (const [i, { node, mesh, prim, what, road, mat, name }] of [...prims(await io.read(`${dir}/${f}`))].entries()) {
  if (what === 'plant' || what === 'curb' || what === 'cover' || !partIn(sums, node.getWorldMatrix(), prim.getAttribute('POSITION'))) continue;
  const P = pointsOf(node.getWorldMatrix(), prim), all = trisOf(P, prim.getIndices().getArray());
  if (!ROADS && what === 'other' && !FENCE.test(`${name} ${mat}`) && all.some(nearCurb)) others.push([`${f} ${i}`, all]);
  const stair = what === 'other' && STAIR.test(`${name} ${mat}`);
  if (what === 'other' && DOOR.test(mat)) for (const p of P) if (where.has(cell(p[0], p[1]))) sills.push(p);
  const deck = what === 'other' && BUILT.test(name) && mesh.listPrimitives().some(paves(name)); // with the line painted on it
  if (what !== 'paving' && what !== 'soft' && !stair && !deck) continue;
  const T = all.filter(deck ? byCurb : nearCurb); // a platform has faces over 60 m long
  if (stair) for (const t of T) { if (upness(...t) > 0.8) for (const p of t) held.add(...p); }
  if (deck) for (const t of T) decks.add(...t);
  if (!stair && !deck) for (const t of T) ground.add(...t, road ? 'road' : what);
  if (road) roads.push([area(name), T]);
}
if (doorFile && existsSync(doorFile)) for (const d of JSON.parse(readFileSync(doorFile, 'utf8')).doors) held.add(...d.at);
const near = (x, y, z, over = 0.4, below = 0.6) => {
  let best = null;
  for (const h of ground.all(x, y)) if (h[0] < z + over && h[0] > z - below && (!best || h[0] > best[0])) best = h;
  return best;
};
for (const p of sills) { const g = ground.all(p[0], p[1]).find(([h]) => Math.abs(h - p[2]) < 0.12); if (g) held.add(p[0], p[1], g[0]); } // a door's foot
// a curb with one road on both sides of most of it is another plan's: this area's road runs on there. It goes, and no ground
// rises for it
const stray = new Set();
for (const T of ROADS ? [] : curbs) for (const part of parts(T)) {
  let both = 0, all = 0;
  for (const e of rim(part)) for (const [p, len] of along(e.a, e.b, 0.5)) {
    const at = [0.1, 0.8, -WIDTH - 0.1, -WIDTH - 0.8].map(d => near(p[0] + e.n[0] * d, p[1] + e.n[1] * d, p[2]));
    if (tops.all(p[0] - e.n[0] * WIDTH * 1.6, p[1] - e.n[1] * WIDTH * 1.6).some(([h]) => Math.abs(h - p[2]) < 0.25)) continue; // an end
    all += len;
    if (at.every(g => g?.[1] === 'road') && Math.abs(at[0][0] - at[2][0]) < 0.05) both += len;
  }
  if (both > 0.8 * all) for (const t of part) stray.add(t.flat().map(v => v.toFixed(3)).join());
}
// the ends where nothing goes on, and each curb's road side
const ends = new Near(2), lines = [];
for (const T of curbs) for (const part of parts(T)) for (const e of stray.has(part[0].flat().map(v => v.toFixed(3)).join()) ? [] : rim(part)) {
  const m = [0, 1, 2].map(k => (e.a[k] + e.b[k]) / 2), own = (x, y) => tops.all(x, y).some(([h]) => Math.abs(h - m[2]) < 0.25);
  if (!own(m[0] - e.n[0] * WIDTH * 1.6, m[1] - e.n[1] * WIDTH * 1.6)) { lines.push(e); continue; }
  if (e.l > WIDTH * 1.6 || own(m[0] + e.n[0] * 0.12, m[1] + e.n[1] * 0.12)) continue;
  const g = near(m[0] + e.n[0] * 0.12, m[1] + e.n[1] * 0.12, m[2]);
  if (g && m[2] - g[0] > 0.04) ends.add(m[0], m[1], m[2]);
}
const feet = new Near(2), sides = [], fronts = [];
for (const e of lines) for (const [p, len] of along(e.a, e.b, 0.75)) {
  // the road, or what lies before the curb; a strip of the curb's own area can lie between it and another area's road
  const [first, ...more] = [0.1, 0.25, 0.4, 0.6].map(d => near(p[0] + e.n[0] * d, p[1] + e.n[1] * d, p[2]));
  const front = first && [first, ...more].find(g => g?.[1] === 'road' && Math.abs(g[0] - first[0]) < 0.1) || first, back = near(p[0] - e.n[0] * (WIDTH + 0.08), p[1] - e.n[1] * (WIDTH + 0.08), p[2]);
  // the curb of a road, or the kerb of a bed or lawn beside a walk
  if (!front || !(front[1] === 'road' || front[1] === 'paving' && back?.[1] === 'soft') || p[2] - front[0] > 0.3 || p[2] - front[0] < 0.03) continue;
  feet.add(p[0], p[1], { z: p[2], road: front[0], n: e.n });
  // the piece of the edge that this sample stands for
  const at = d => p.map((v, k) => v + (e.b[k] - e.a[k]) / e.l * d);
  fronts.push({ a: at(-len / 2), b: at(len / 2), n: e.n, high: p[2] - front[0], strip: front[1] === 'road' });
  if (back && back[1] !== 'road') sides.push([p, len, e.n, front[0], back[0], front[1] === 'road']);
}
// where a road sheet's rim stands a little over the next sheet, that one comes up to it (paving is only raised, AGENTS.md rule 6):
// else a dark line crosses the road
const joins = new Near(2), rims = new Near(2), none = new Near(2), sheets = new TopIndex();
if (ROADS) for (const [sheet, T] of roads) for (const t of T) sheets.add(...t, sheet);
function joinTo(sheet, p, n) {
  // the next sheet, also across a slit of lawn (which road_gaps.mjs then fills), but not across a curb
  const at = d => near(p[0] + n[0] * d, p[1] + n[1] * d, p[2], 0.05, 0.2), first = at(0.06), slit = !first || first[1] === 'soft';
  const out = !slit ? first : [0.15, 0.25, 0.4, 0.6].map(at).find(g => g?.[1] === 'road'), own = near(p[0] - n[0] * 0.06, p[1] - n[1] * 0.06, p[2], 0.2, 0.05);
  if (slit && [0.06, 0.15, 0.25, 0.4].some(d => tops.top(p[0] + n[0] * d, p[1] + n[1] * d) !== null)) return;
  if (out?.[1] === 'road' && own?.[1] === 'road' && own[0] < p[2] + 0.02 && p[2] - out[0] > 0.01) {
    const lower = sheets.all(p[0] + n[0] * 0.06, p[1] + n[1] * 0.06).concat(sheets.all(p[0] + n[0] * 0.6, p[1] + n[1] * 0.6)).find(([h, k]) => k !== sheet && Math.abs(h - out[0]) < 0.1);
    if (!lower) return;
    const join = { n: n.map(v => -v), z: out[0], up: p[2] - 0.002 - out[0] };
    joins.add(p[0], p[1], { ...join, sheet: lower[1] }); rims.add(p[0], p[1], join);
  }
}
// a road's edge without a curb: the ground there meets the road as it is
for (const [sheet, T] of roads) for (const e of rim(T)) for (const [p] of along(e.a, e.b, 0.5)) {
  if (ROADS) { joinTo(sheet, p, e.n); continue; }
  if (feet.least(p[0], p[1], 0.8, c => Math.abs(c.road - p[2]) < 0.3) < 0.8) continue;
  const g = near(p[0] + e.n[0] * 0.06, p[1] + e.n[1] * 0.06, p[2], 0.15, 0.15), own = near(p[0] - e.n[0] * 0.06, p[1] - e.n[1] * 0.06, p[2], 0.15, 0.15);
  if (!g || g[1] === 'road' || own?.[1] !== 'road') continue; // the rim of a sheet that a walk covers
  // where a curb runs alongside, two plans differ by a little: no opening. The curb keeps its height, and so does ground behind
  // it on which the road goes on
  let beside = 0;
  for (const [, x, y, c] of feet.within(p[0], p[1], 2)) {
    const out = (p[0] - x) * c.n[0] + (p[1] - y) * c.n[1], along = Math.abs((p[1] - y) * c.n[0] - (p[0] - x) * c.n[1]);
    if (along < 0.5 && Math.abs(c.road - p[2]) < 0.3) { beside = out > 0 ? 1 : -1; if (beside > 0) break; }
  }
  if (beside <= 0) held.add(...p);
  if (!beside) open.add(...p);
}
// how much of its height the curb at (x, y) with its top at z keeps: it comes down at an open end and at an open road edge
const kept = (x, y, z) => keeps(Math.min(ends.least(x, y, RAMP, h => Math.abs(h - z) < 0.3), open.least(x, y, RAMP, h => h > z - 0.22 && h < z - 0.08)));
// how far the ground behind each curb comes up
const behind = new Near(2);
// the curb's top as it ends up, close together along it
const caps = new Near(0.5);
// where the ground behind is cut under the curb: metres from its road edge, 2 cm from its back. Some plans' curbs are narrower
const cutAt = (p, n) => {
  let least = WIDTH;
  for (const s of [-0.1, 0, 0.1]) {
    let d = 0.01;
    while (d < WIDTH && tops.all(p[0] - n[0] * d - n[1] * s, p[1] - n[1] * d + n[0] * s).some(([h]) => Math.abs(h - p[2]) < 0.1)) d += 0.01;
    if (d > 0.01) least = Math.min(least, d);
  }
  return -Math.max(least - 0.02, 0.01);
};
for (const { a, b, n, strip, high } of ROADS ? [] : fronts) for (const [p, len] of along(a, b, 0.25)) caps.add(p[0], p[1], { n, strip, half: len / 2, cut: strip ? cutAt(p, n) : 0, top: p[2] - high * (1 - kept(...p)), z: p[2] });
// the caps within WIDE of each 2 m square, in the order in which a Near tells them: most ground lies in no such square
const WIDE = 1.2, squares = new Map(), two = (x, y) => cellId(Math.floor(x / 2), Math.floor(y / 2));
for (const [, row] of [...caps.rows].sort((a, b) => a[0] - b[0])) for (const [, l] of [...row].sort((a, b) => a[0] - b[0])) for (const e of l) {
  const [x0, x1, y0, y1] = [e[0] - WIDE, e[0] + WIDE, e[1] - WIDE, e[1] + WIDE].map(v => Math.floor(v / 2));
  for (let i = x0; i <= x1; i++) for (let j = y0; j <= y1; j++) { const k = cellId(i, j), own = squares.get(k); if (own) own.push(e); else squares.set(k, [e]); }
}
let up = 0, metres = 0;
for (const [p, len, n, front, back, strip] of sides) {
  const rise = Math.max(0, front + (p[2] - front) * kept(...p) - LIP - back);
  const edge = near(p[0] - n[0] * 0.02, p[1] - n[1] * 0.02, back, 0.1, 0.1);
  behind.add(p[0], p[1], { n, strip, z: back, up: Math.min(0.3, rise), edge: edge?.[0] ?? back });
  metres += len; up += rise * len;
}
if (ROADS) console.log(`level curbs: ${Math.round(joins.n / 2)} m of road edge over the next sheet, which comes up to it`);
else console.log(`level curbs: ${Math.round(metres)} m of curb, ${ends.n} open ends; the ground behind comes up ${(up / metres).toFixed(3)} m on average`);

// move the vertices. Ground that pave_ground.mjs took under a road's edge stays under it
const sunk = (x, y, z) => ground.all(x, y).some(([h, k]) => k === 'road' && h > z + 0.015 && h < z + 0.3);
// ground that ends on the curb's road edge ends 3 cm inside the curb once it is up: its own upright edge lay in the plane of the
// curb's face and showed through it. A lawn that climbs toward the road ends 14 cm inside, near the curb's back, where it is as
// high as the curb
const INSIDE = 0.03, CLIMBS = 0.14;
function inset(x, y, z) {
  let best = 0.5, c = null, a, b;
  for (const [d, i, j, v] of behind.within(x, y, 0.5)) if (d < best && v.z - z < 1 && z - v.z < 0.3) [best, c, a, b] = [d, v, i, j];
  const out = c ? (x - a) * c.n[0] + (y - b) * c.n[1] : -1;
  // the foot of that edge, which hangs up to a metre down, moves with it
  const to = c && c.edge > c.z + 0.01 ? CLIMBS : INSIDE;
  if (out <= -to || out >= OVER + 0.01 || rise(x, y, c.edge) <= 0.02) return null;
  if (c.strip || before(x, y, c.edge)) return null; // beside a road the ground is cut instead (strips)
  return [-c.n[0] * (out + to), -c.n[1] * (out + to)];
}
// where (x, y) lies at the nearest curb, or the nearest beside a road: { out: metres toward the road from its road edge, along: metres
// from the sample beside it, covered: not past the curb's end, n, top, strip, front: metres toward the road from the cut }
function beside(x, y, z, r = 0.6, road = false) {
  const e = cap(x, y, z, r, road); if (!e) return null;
  const [a, b, c] = e, at = { along: Math.abs((y - b) * c.n[0] - (x - a) * c.n[1]), out: (x - a) * c.n[0] + (y - b) * c.n[1], top: c.top, strip: c.strip, n: c.n };
  at.front = at.out - c.cut;
  // beside the piece of curb that the sample stands for, or, at a bend, beside the curb that goes on: not past the curb's end
  const s = c.cut / 2 - at.out;
  at.covered = at.along < c.half + 0.001 || at.along < 0.2 && tops.all(x + c.n[0] * s, y + c.n[1] * s).some(([h]) => Math.abs(h - c.z) < 0.1);
  return at;
}
// the nearest sample of a curb less than r (up to WIDE) away, and how far before its road curb's cut a point lies (undefined: no curb near)
function cap(x, y, z, r, road) {
  const l = squares.get(two(x, y)); let best = r, at = null; if (!l) return at;
  for (let k = 0; k < l.length; k++) {
    const e = l[k], u = e[0] - x, v = e[1] - y; if (u * u + v * v > best * best * 1.000001) continue; // a little over, for the exact length is slower to take
    const d = Math.hypot(u, v), c = e[2]; if (d >= best || Math.abs(z - c.z) >= 0.5 || !(c.strip || !road)) continue;
    best = d; at = e;
  }
  return at;
}
const frontOf = (x, y, z) => { const e = cap(x, y, z, WIDE, true); return e ? (x - e[0]) * e[2].n[0] + (y - e[1]) * e[2].n[1] - e[2].cut : undefined; };
const FRONT = 0.01;
// ground before the cut under a road's curb, which stays with the road
const before = (x, y, z) => { const c = beside(x, y, z, 0.6, true); return c !== null && c.covered && c.front > FRONT; };
const known = new Map(); // the corners of many triangles are one point
const rise = (x, y, z) => {
  const k = (Math.round(x * 250) + 1.5e6) * 3e9 + (Math.round(y * 250) + 1.5e6) * 1e3 + Math.round(z * 250) % 1000;
  let d = known.get(k);
  if (d === undefined) { if (known.size > 5e6) known.clear(); known.set(k, d = settle(x, y, z, lift(behind, held, x, y, z))); }
  return d && sunk(x, y, z) ? 0 : d && Math.min(d, room(decks, x, y, z));
};
// ground at a curb ends under its top, also where it climbs toward the road; the strip of an older plan's walk or lawn that
// reaches out before the curb stays with the road
function settle(x, y, z, d) {
  if (d > 0 && before(x, y, z)) return 0;
  const c = d > 0 ? beside(x, y, z) : null;
  if (!c || c.out < -0.3) return d;
  if (c.out > OVER) return c.strip && c.covered ? 0 : d;
  return Math.max(0, Math.min(d, c.top - 0.002 - z));
}
const n = { split: 0, strip: 0, ground: 0, curb: 0, cover: 0, flat: 0, thing: 0, plant: 0, stray: 0 };
// how far a plant, or a point of a fence, goes up: as the ground under it, up to `down` metres lower
const seen = new Map();
function follow(x, y, z, over, down) {
  const k = `${Math.round(x * 4)} ${Math.round(y * 4)} ${Math.round(z / 3)}`;
  let d = seen.get(k);
  if (d === undefined) { const g = where.has(cell(x, y)) ? near(x, y, z, over, down) : null; seen.set(k, d = g && g[1] !== 'road' ? rise(x, y, g[0]) : 0); }
  return d;
}
// the small things: a group goes up whole, as the ground under its foot
// but paint and inlays that lie on the ground follow it at each corner (`flat` below); a lamp's foot plate stays with its lamp
const lies = part => {
  const [lo, hi] = [0, 1, 2].reduce(([a, b], k) => [[...a, Math.min(...part.map(t => Math.min(t[0][k], t[1][k], t[2][k])))], [...b, Math.max(...part.map(t => Math.max(t[0][k], t[1][k], t[2][k])))]], [[], []]);
  if (hi[2] - lo[2] >= 0.06 || Math.max(hi[0] - lo[0], hi[1] - lo[1]) < 0.6) return false;
  const p = part[0][0];
  return !!near(p[0], p[1], p[2], 0.02, 0.08);
};
const things = new Things(), lifted = new Map();
if (!ROADS) {
  for (const [id, T] of others.splice(0)) for (const [k, part] of parts(T).entries()) if (part.some(nearCurb) && !lies(part)) { if (long(boxOf(part))) things.build(part.filter(nearCurb)); else things.add(`${id} ${k}`, part); }
  for (const { ids, foot: [x, y, z], fixed } of things.groups()) {
    const g = fixed ? null : near(x, y, z, 1.5, 0.12), d = g && g[1] !== 'road' ? rise(x, y, g[0]) : 0;
    if (d > 0.002) { n.thing++; for (const id of ids) lifted.set(id, d); }
  }
}
// copies of one mesh: plants, trees, posts, each up as the ground under it
function copies(doc) {
  let any = false;
  for (const node of doc.getRoot().listNodes()) {
    const x = node.getMesh() && node.getExtension('EXT_mesh_gpu_instancing'), t = x && x.getAttribute('TRANSLATION');
    if (!t) continue;
    const w = node.getWorldMatrix(), up = unitUp(w), tree = node.getMesh().listPrimitives().some(p => /^(Leaf|Bark)_/.test(p.getMaterial()?.getName() ?? '')), own = Float32Array.from({ length: 3 * t.getCount() });
    // a tree's place in the file is a corner of its box: it is its trunk's foot that stands on the ground
    const foot = standOf(node.getMesh()), turn = x.getAttribute('ROTATION'), size = x.getAttribute('SCALE'), r = [0, 0, 0, 1], s = [1, 1, 1];
    let moved = false;
    for (let i = 0, p = [0, 0, 0]; i < t.getCount(); i++) {
      t.getElement(i, p);
      turn?.getElement(i, r); size?.getElement(i, s);
      const at = turned(r, foot.map((v, k) => v * s[k])), d = follow(...toModel(w, p.map((v, k) => v + at[k])), 1, tree ? 4 : 1);
      if (d > 0.002) { moved = true; n.plant++; }
      for (let k = 0; k < 3; k++) own[3 * i + k] = p[k] + up[k] * d;
    }
    if (!moved) continue;
    any = true;
    x.setAttribute('TRANSLATION', t.clone().setNormalized(false).setArray(own));
  }
  return any;
}
// one metre up, or along `v` (model frame), in the space of a node with world matrix w
function unitUp(w, v = [0, 0, 1]) {
  const m = [w[0], w[1], w[2], w[4], w[5], w[6], w[8], w[9], w[10]];
  const det = m[0] * (m[4] * m[8] - m[5] * m[7]) - m[3] * (m[1] * m[8] - m[2] * m[7]) + m[6] * (m[1] * m[5] - m[2] * m[4]);
  const [x, y, z] = [v[0], v[2], -v[1]]; // viewer axes; then the inverse of m, a column for each axis
  return [
    (x * (m[4] * m[8] - m[5] * m[7]) + y * (m[5] * m[6] - m[3] * m[8]) + z * (m[3] * m[7] - m[4] * m[6])) / det,
    (x * (m[2] * m[7] - m[1] * m[8]) + y * (m[0] * m[8] - m[2] * m[6]) + z * (m[1] * m[6] - m[0] * m[7])) / det,
    (x * (m[1] * m[5] - m[2] * m[4]) + y * (m[2] * m[3] - m[0] * m[5]) + z * (m[0] * m[4] - m[1] * m[3])) / det,
  ];
}
// the ground's height at (x, y) once it has moved: the road's, or what is no road, and which of the two it is
const after = (x, y, z, over, road) => {
  let best = null;
  for (const [h, k] of ground.all(x, y)) if (Math.abs(h - z) < over && (road === undefined || (k === 'road') === road)) {
    const g = h + (k === 'road' ? 0 : rise(x, y, h));
    if (!best || g > best[0]) best = [g, k === 'road'];
  }
  return best;
};
// ground is split where the field bends over an edge: else a long edge of one sheet leaves the corners of the next, and a
// dark crack opens between the two
const BEND = 0.015, bender = up => (...t) => nearCurb(t) && t.some((a, i) => {
  const b = t[(i + 1) % 3], m = a.map((v, k) => (v + b[k]) / 2);
  return Math.hypot(b[0] - a[0], b[1] - a[1]) > LMIN && Math.abs(up(...m) - (up(...a) + up(...b)) / 2) > BEND;
});
// how far a curb's top comes down near an open end; its long straight edges are split there, or a whole run would sink with its end
function lower(x, y, z) {
  const keep = kept(x, y, z);
  if (keep > 0.999) return 0;
  let best = 0.6, c = null;
  for (const [e, , , v] of feet.within(x, y, 0.6)) if (e < best && Math.abs(v.z - z) < 0.1) [best, c] = [e, v];
  return c && z > c.road + 0.02 ? (c.road + 0.004 - z) * (1 - keep) : 0;
}
// a long edge can have a flat field at its ends and its middle and a ramp between: a curb is asked every half metre
const sinks = (...t) => t.some((a, i) => {
  const b = t[(i + 1) % 3], l = Math.hypot(b[0] - a[0], b[1] - a[1]);
  if (l <= LMIN) return false;
  const [d, e] = [lower(...a), lower(...b)];
  return along(a, b, 0.5).some(([p], k, all) => Math.abs(lower(...p) - d - (e - d) * (k + 0.5) / all.length) > 0.01);
});
const bends = bender(rise), meet = q => q.road ? (x, y, z) => lift(joins, none, x, y, z, { ...JOIN, sheet: area(q.name) }) : (x, y, z) => lift(rims, none, x, y, z, JOIN);
function finer(doc, q, w, bends, least) {
  const P = pointsOf(w, q.prim), size = P.length, ix = Array.from(q.prim.getIndices().getArray());
  const { tris, added } = refine({ X: P.map(p => p[0]), Y: P.map(p => p[1]), Z: P.map(p => p[2]) }, ix, bends, least);
  if (!added.length) return q.prim;
  const prim = ownPrim(doc, q.node, q.prim);
  rewrite(prim, size, added, tris);
  n.split += added.length;
  return prim;
}
// the ground behind a road's curb is cut under the curb, which hides the step: the part before the cut stays with the road. Past the
// curb's end both parts rise alike, so the cut is closed there. Returns the corners that stay
function strips(doc, q, w) {
  const low = new Set();
  // the triangles there made small first, so that all their corners lie at this curb
  q.prim = finer(doc, q, w, (...t) => nearCurb(t) && t.some(p => { const c = beside(...p, 0.4, true); return c && c.front > FRONT; }));
  // round a sharp corner of the curb, or on a narrow island, smaller still, so that the cut stays under both sides
  q.prim = finer(doc, q, w, (...t) => {
    if (!nearCurb(t)) return false;
    const at = t.map(p => beside(...p, 0.6, true));
    return !at.includes(null) && at.some(c => c.front > -0.1) && at.some(c => c.n[0] * at[0].n[0] + c.n[1] * at[0].n[1] < 0.85);
  }, 0.08);
  const P = pointsOf(w, q.prim), ix = Array.from(q.prim.getIndices().getArray()), size = P.length;
  const front = P.map(p => frontOf(p[0], p[1], p[2]) ?? null);
  if (!front.some(o => o > FRONT)) return low;
  const added = [], twin = new Map(), tris = [];
  const make = (key, weights) => {
    let i = twin.get(key);
    if (i === undefined) {
      i = size + added.length; added.push(weights); twin.set(key, i);
      const at = [0, 1, 2].map(k => weights.reduce((v, [j, f]) => v + f * P[j][k], 0));
      if (key[0] === 'f' && (weights.length < 2 ? before(...at) : beside(...at, 0.6, true)?.covered)) low.add(i);
    }
    return i;
  };
  // where the edge from corner g to corner h, which lie on two sides of the cut, crosses it
  const cross = (g, h) => {
    const [x, y, z] = P[g], [x1, y1, z1] = P[h]; let lo = 0, hi = 1;
    for (let k = 0; k < 12; k++) {
      const u = (lo + hi) / 2, v = frontOf(x + (x1 - x) * u, y + (y1 - y) * u, z + (z1 - z) * u);
      if (v === undefined) return front[g] / (front[g] - front[h]);
      if (v >= 0 === front[g] >= 0) lo = u; else hi = u;
    }
    return (lo + hi) / 2;
  };
  for (let t = 0; t < ix.length; t += 3) {
    const T = [ix[t], ix[t + 1], ix[t + 2]], o = T.map(i => front[i]);
    if (o.includes(null) || Math.max(...o) <= FRONT) { tris.push(...T); continue; }
    for (const side of ['f', 'b']) {
      const inside = v => side === 'f' ? v >= 0 : v < 0, ring = [];
      T.forEach((i, k) => {
        const j = T[(k + 1) % 3], [a, b] = [o[k], o[(k + 1) % 3]];
        if (inside(a)) ring.push(side === 'f' ? make(`f${i}`, [[i, 1]]) : i);
        if (inside(a) !== inside(b)) { const [g, h] = i < j ? [i, j] : [j, i], u = cross(g, h); ring.push(make(`${side}${g} ${h}`, [[g, 1 - u], [h, u]])); }
      });
      for (let k = 2; k < ring.length; k++) tris.push(ring[0], ring[k - 1], ring[k]);
    }
  }
  if (!added.length) return low;
  q.prim = ownPrim(doc, q.node, q.prim);
  // rewrite() packs the corners anew: the ones that stay are found again by their place in the triangles
  const stay = tris.map(i => low.has(i));
  rewrite(q.prim, size, added, tris);
  n.strip += added.length;
  const now = q.prim.getIndices().getArray();
  return new Set(Array.from(now).filter((_, k) => stay[k]));
}
// a copy of a position accessor that holds any height: whole numbers end at the mesh's own box
const loose = a => { const n = a.getCount(), out = new Float32Array(3 * n), p = [0, 0, 0]; for (let i = 0; i < n; i++) out.set(a.getElement(i, p), 3 * i); return a.clone().setNormalized(false).setArray(out); };
// with --roads only what lies at a sheet's rim moves: most tiles have nothing there and stay unread
const atRims = new Set(); for (const row of rims.rows.values()) for (const l of row.values()) for (const [x, y] of l) for (const dx of [-JOIN.ease, JOIN.ease]) for (const dy of [-JOIN.ease, JOIN.ease]) atRims.add(cell(x + dx, y + dy));
const rimSums = sumCells(atRims);
for (const f of ROADS ? having(dir, todo, (_, [x0, y0, x1, y1]) => holds(rimSums, at8(x0), at8(x1), at8(y0), at8(y1))) : todo) {
  known.clear(); seen.clear(); // what one tile asked first may not count in another
  const doc = await io.read(`${dir}/${f}`), meshes = new Map();
  let changed = !ROADS && copies(doc);
  for (const [index, q] of [...prims(doc)].entries()) {
    // the walk, lawn, curb and paint beside a road that comes up go with it
    if (!ROADS && q.road || ROADS && (q.what === 'plant' || q.what === 'cover')) continue;
    const w = q.node.getWorldMatrix();
    if (ROADS && !partIn(rimSums, w, q.prim.getAttribute('POSITION'))) continue;
    if (!ROADS && (q.what === 'paving' || q.what === 'soft')) { q.prim = finer(doc, q, w, bends); q.low = strips(doc, q, w); }
    if (ROADS && (q.what === 'paving' || q.what === 'soft')) q.prim = finer(doc, q, w, bender(meet(q)));
    if (q.what === 'curb' && stray.size) {
      const P = pointsOf(w, q.prim), ix = q.prim.getIndices().getArray(), keep = [];
      for (let t = 0; t < ix.length; t += 3) if (!stray.has([P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]].flat().map(v => v.toFixed(3)).join())) keep.push(ix[t], ix[t + 1], ix[t + 2]);
      if (keep.length < ix.length) {
        n.stray += (ix.length - keep.length) / 3; changed = true;
        q.prim = ownPrim(doc, q.node, q.prim);
        if (!keep.length) { q.node.getMesh().removePrimitive(q.prim); q.prim.dispose(); continue; }
        rewrite(q.prim, P.length, [], keep);
      }
    }
    if (!ROADS && q.what === 'curb') q.prim = finer(doc, q, w, sinks);
    const P = pointsOf(w, q.prim), ix = q.prim.getIndices().getArray(), dz = new Float64Array(P.length);
    if (ROADS) {
      const up = meet(q), T = q.what === 'other' ? trisOf(P, ix) : [];
      if (q.what !== 'other') P.forEach((p, i) => { dz[i] = up(...p); });
      else if (T.some(nearCurb)) {
        const at = new Map(T.map((t, k) => [t, 3 * k]));
        for (const part of parts(T)) {
          // paint: a sheet no thicker than 3 cm, also on a slope
          const pts = part.flat(), [x, y, z, a, b] = plane(pts);
          if (pts.every(p => Math.abs(p[2] - z - a * (p[0] - x) - b * (p[1] - y)) < 0.03)) for (const t of part) t.forEach((p, k) => { dz[ix[at.get(t) + k]] = up(...p); });
        }
      }
    }
    else if (q.what === 'curb') P.forEach((p, i) => { dz[i] = lower(...p); });
    else if (q.what === 'paving' || q.what === 'soft') { q.aside = new Map(); P.forEach((p, i) => { if (q.low?.has(i)) return; dz[i] = rise(...p); const s = inset(...p); if (s) q.aside.set(i, s); }); }
    else if (q.what === 'plant') { const tree = /^(Leaf|Bark)_/.test(q.mat); P.forEach((p, i) => { dz[i] = follow(...p, 1, tree ? 30 : 4); }); }
    else {
      // things, covers, and flat things on the ground
      const T = trisOf(P, ix), at = new Map();
      if (q.what === 'other' && !T.some(nearCurb)) continue;
      T.forEach((t, k) => at.set(t, k));
      const fence = q.what === 'other' && FENCE.test(`${q.name} ${q.mat}`) && !ON_TOP.test(q.name);
      for (const [k, part] of parts(T).entries()) {
        const ids = [...new Set(part.flatMap(t => { const k = 3 * at.get(t); return [ix[k], ix[k + 1], ix[k + 2]]; }))], pts = ids.map(i => P[i]);
        const whole = lifted.get(`${f} ${index} ${k}`);
        if (whole || fence) { ids.forEach((i, j) => { dz[i] = whole ?? follow(...pts[j], 0.3, 3); }); continue; }
        const box = [0, 1, 2].map(k => { let lo = Infinity, hi = -Infinity; for (const p of pts) { lo = Math.min(lo, p[k]); hi = Math.max(hi, p[k]); } return [lo, hi]; });
        const size = Math.max(box[0][1] - box[0][0], box[1][1] - box[1][0]), high = box[2][1] - box[2][0];
        if (q.what === 'cover' && high < 0.12 && size > 0.2 && size < 6) {
          // the surface under its middle: a grate at a curb lies on the road, also where its rim reaches the lawn
          const mid = after((box[0][0] + box[0][1]) / 2, (box[1][0] + box[1][1]) / 2, box[2][1], 0.35);
          const r = mid && lay(pts, pts.map(p => after(p[0], p[1], box[2][1], 0.35, mid[1])?.[0] ?? null));
          if (r) { ids.forEach((i, k) => { dz[i] = r[k]; }); n.cover++; }
        } else if (high < 0.06 && size < 30) {
          let moved = false;
          ids.forEach((i, k) => { const g = near(pts[k][0], pts[k][1], pts[k][2], 0.02, 0.08); if (g && g[1] !== 'road') { dz[i] = rise(pts[k][0], pts[k][1], g[0]); moved ||= dz[i] > 0.002; } });
          if (moved) n.flat++;
        }
      }
    }
    if (!q.aside?.size && !dz.some(d => Math.abs(d) > 0.0005)) continue;
    const l = meshes.get(q.node) ?? meshes.set(q.node, []).get(q.node);
    l.push({ ...q, w, P, dz });
  }
  if (!meshes.size) { if (changed) await save(f, doc); continue; }
  for (const [node, list] of meshes) {
    const unit = unitUp(list[0].w), east = unitUp(list[0].w, [1, 0, 0]), north = unitUp(list[0].w, [0, 1, 0]);
    const own = node.getMesh().listPrimitives(), order = list.map(q => own.indexOf(q.prim));
    ownPrim(doc, node, list[0].prim);
    const now = node.getMesh().listPrimitives(), done = [];
    list.forEach((q, k) => {
      const prim = now[order[k]], acc = loose(prim.getAttribute('POSITION')), p = [0, 0, 0], size = acc.getCount(), moved = new Uint8Array(size), P = new Float64Array(3 * size);
      for (let i = 0; i < size; i++) {
        acc.getElement(i, p);
        const s = q.aside?.get(i);
        if (q.dz[i] || s) { const [e, o] = s ?? [0, 0]; acc.setElement(i, p.map((v, k) => v + unit[k] * q.dz[i] + east[k] * e + north[k] * o)); moved[i] = 1; if (q.what === 'curb') n.curb++; else if (q.what === 'paving' || q.what === 'soft') n.ground++; }
        P.set(acc.getElement(i, p), 3 * i);
      }
      prim.setAttribute('POSITION', acc);
      if (q.what === 'paving' || q.what === 'soft') done.push({ prim, P, tris: prim.getIndices().getArray(), moved });
    });
    normals(done).forEach((out, k) => { const nrm = done[k].prim.getAttribute('NORMAL'); if (nrm) for (const [i, v] of out) nrm.setElement(i, v); });
  }
  await save(f, doc);
}
if (!ROADS) console.log(`level curbs: ${n.ground} vertices of ground and ${n.curb} of curbs moved, ${n.split} new ones where the lift bends and ${n.strip} at strips before a curb, ${n.cover} covers laid on their ground, ${n.flat} flat things, ${n.thing} small things and ${n.plant} copies of plants and trees moved with it, ${n.stray} triangles of stray curb out`);

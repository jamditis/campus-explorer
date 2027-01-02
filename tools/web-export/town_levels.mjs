// Lighter triangle lists for the distance in the squares of Bloomfield (models/bloomfield/<square>.glb). A square keeps its points, and each
// mesh gets up to three more lists over the same points, for an error of 12, 25 and 50 cm. The viewer draws with a list where its
// error is smaller than a pixel (viewer/far-lists.js). Without them a phone at Six Points draws 1.5 million triangles, most of them
// roof edges and trim more than 250 m away. In the file: accessors after all others, and `far: [accessor, ...]` in the extras of the primitive.
//   node town_levels.mjs SITE     (the built site; writes the squares again, and their sizes and hashes in viewer/bloomfield.json)
import { createHash } from 'node:crypto';
import { readFileSync, statSync, writeFileSync } from 'node:fs';
import { availableParallelism } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { buildGlb, parseGlb } from './tex.mjs';
import { nearTo } from './tridist.mjs';

/** Metres that a list may be off, by level, and how much a turned face counts beside that (in metres for a turn by 1 rad). */
export const LISTS = [{ error: 0.12, turn: 0.1 }, { error: 0.25, turn: 0.2 }, { error: 0.5, turn: 0.3 }];
const FEWEST = 60;     // triangles: a mesh of fewer stays as it is
const WORTH = 0.75;    // a list must have less than this share of the one before it
const MOVES = /^(BF_flag|CLOCK_|DOOR_)/; // what moves keeps its shape
const GROUND = /lawn|asphalt|walk|kerb|ground|grass|paving|plaza/i; // its edge meets another mesh: it stays, so that no gap opens
const ROWS = /fence|picket|iron|rail/i; // narrow parts close together are a dark line from far off: they stay
const SHINES = /window|lamp|signal|glass/i; // after dark it is seen from further than its size says
const DIAL = /^SW_clock_/; // it goes with its hands, which move, by one radius (CLOCK_R in look.js)
const PAINT = /painted|sign_words$/i;  // road markings are colour on the points of the asphalt: a thin line needs them all; a flat letter is two triangles
const ARRAYS = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }, WIDTH = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }, MOST = { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 };

/** Reads accessors of a file as plain numbers. */
export function readerOf(json, bin) {
  const views = new Map(), view = i => {
    if (views.has(i)) return views.get(i);
    const v = json.bufferViews[i], e = v.extensions?.EXT_meshopt_compression; let bytes;
    if (e) { bytes = new Uint8Array(e.count * e.byteStride); MeshoptDecoder.decodeGltfBuffer(bytes, e.count, e.byteStride, bin.subarray(e.byteOffset ?? 0, (e.byteOffset ?? 0) + e.byteLength), e.mode, e.filter); }
    else bytes = bin.slice(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength);
    const r = { bytes, stride: e?.byteStride ?? v.byteStride ?? 0 }; views.set(i, r); return r;
  };
  return i => {
    const a = json.accessors[i], { bytes, stride } = view(a.bufferView), A = ARRAYS[a.componentType], n = WIDTH[a.type], step = stride || A.BYTES_PER_ELEMENT * n, k = a.normalized ? MOST[a.componentType] : 1, out = new Float32Array(a.count * n), one = new A(n), raw = new Uint8Array(one.buffer);
    if (a.componentType === 5125) return new Uint32Array(bytes.slice(a.byteOffset ?? 0, (a.byteOffset ?? 0) + a.count * 4).buffer);
    for (let p = 0; p < a.count; p++) { const at = (a.byteOffset ?? 0) + p * step; raw.set(bytes.subarray(at, at + raw.length)); for (let c = 0; c < n; c++) out[p * n + c] = one[c] / k; }
    return out;
  };
}

/** The points at a place where two colours meet: 2 (meshoptimizer: no collapse across it), others 0. Null when no colours meet. */
function seamsOf(points, colors) {
  const first = new Map(), seam = new Uint8Array(points.length / 3), key = i => `${points[3 * i]},${points[3 * i + 1]},${points[3 * i + 2]}`, color = i => colors.subarray(4 * i, 4 * i + 4).join(); let any = false;
  for (let i = 0; i < seam.length; i++) { const k = key(i), c = color(i), f = first.get(k); if (!f) first.set(k, { c, mixed: false }); else if (f.c !== c) f.mixed = any = true; }
  if (any) for (let i = 0; i < seam.length; i++) if (first.get(key(i)).mixed) seam[i] = 2;
  return any ? seam : null;
}

/** Whether a triangle of the list has corners of different colours: it would smear one colour into the other. */
export function smears(list, colors) {
  for (let t = 0; t < list.length; t += 3) for (let c = 0; c < 4; c++) { const v = colors[4 * list[t] + c]; if (colors[4 * list[t + 1] + c] !== v || colors[4 * list[t + 2] + c] !== v) return true; }
  return false;
}
/** Whether each place on the list `from` is within `reach` metres of the list `to`. Places: a net on each triangle that `to` does not have, `reach` apart. */
function covers(to, from, P, reach) {
  const name = (l, t) => [l[t], l[t + 1], l[t + 2]].sort((x, y) => x - y).join(), same = new Set(); for (let t = 0; t < to.length; t += 3) same.add(name(to, t)); let close = null;
  for (let t = 0; t < from.length; t += 3) {
    if (same.has(name(from, t))) continue; close ??= nearTo(P, to, reach);
    let [a, b, c] = [3 * from[t], 3 * from[t + 1], 3 * from[t + 2]]; const side = (p, q) => Math.hypot(P[p] - P[q], P[p + 1] - P[q + 1], P[p + 2] - P[q + 2]);
    for (let k = 0; k < 2 && side(b, c) < Math.max(side(a, b), side(a, c)); k++) [a, b, c] = [b, c, a]; // from the corner opposite the longest side: a long thin triangle gets few rows
    const rows = Math.max(1, Math.ceil(side(a, b) / reach)), row = Math.max(1, Math.ceil(side(a, c) / reach));
    for (let i = 0; i <= rows; i++) {
      const s = i / rows, most = 1 - s, n = Math.ceil(most * row);
      for (let j = 0; j <= n; j++) { const r = n ? most * j / n : 0, q = most - r; if (!close(P[a] * q + P[b] * s + P[c] * r, P[a + 1] * q + P[b + 1] * s + P[c + 1] * r, P[a + 2] * q + P[b + 2] * s + P[c + 2] * r)) return false; }
    }
  }
  return true;
}
/** Whether two lists over the points P (metres) are nowhere further than `reach` from each other: nothing wider than twice that goes or closes. The
 * error that meshoptimizer gives is a mean: a wall of loose panels lost 830 of its 902 m2 at a given error of 10 cm. */
export const near = (a, b, P, reach) => covers(b, a, P, reach) && covers(a, b, P, reach);

/** The connected part that each triangle of `index` is in (points at one place are one): { of: part by point, count }. */
export function partsOf(index, P) {
  const n = P.length / 3, up = Int32Array.from({ length: n }, (_, i) => i), top = i => { while (up[i] !== i) { up[i] = up[up[i]]; i = up[i]; } return i; }, join = (a, b) => { up[top(a)] = top(b); }, first = new Map();
  for (let i = 0; i < n; i++) { const k = `${P[3 * i]},${P[3 * i + 1]},${P[3 * i + 2]}`, f = first.get(k); if (f === undefined) first.set(k, i); else join(i, f); }
  for (let t = 0; t < index.length; t += 3) { join(index[t], index[t + 1]); join(index[t], index[t + 2]); }
  const ids = new Map(), of = Int32Array.from({ length: n }, (_, i) => { const r = top(i); if (!ids.has(r)) ids.set(r, ids.size); return ids.get(r); }); return { of, count: ids.size };
}
/** A list cut into the connected parts of its mesh. */
function byPart(list, { of, count }) { const out = Array.from({ length: count }, () => []); for (let t = 0; t < list.length; t += 3) out[of[list[t]]].push(list[t], list[t + 1], list[t + 2]); return out; }
/** How wide a part is: the middle one of the three sides of its box. */
function widthOf(list, points) { const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity]; for (const i of list) for (let c = 0; c < 3; c++) { lo[c] = Math.min(lo[c], points[3 * i + c]); hi[c] = Math.max(hi[c], points[3 * i + c]); } return hi.map((h, c) => h - lo[c]).sort((a, b) => a - b)[1]; }

/** The lists of one mesh: `index` over `points` (metres), `normals` and `colors` (RGBA); null for a level that is not worth it. `edge`: its open edge
 * stays. Each connected part gets the shortest of several lists that is measured to be near enough, or stays whole. A part narrower than a
 * third of the error, so of a pixel, goes, but not where `rows` of them stand. */
export function listsOf(index, points, normals, { edge = false, rows = false, colors = null } = {}) {
  let last = index.length; if (last / 3 < FEWEST) return [];
  const P = Float32Array.from(points), N = normals ? Float32Array.from(normals) : new Float32Array(P.length), end = edge ? 'LockBorder' : 'Prune', out = [], seams = colors && seamsOf(P, colors), flat = colors && !smears(index, colors), parts = partsOf(index, P), full = byPart(index, parts), best = [...full];
  for (const { error, turn } of LISTS) {
    const tries = [['Permissive', end], [end]].flatMap(flags => [1, 3].map(k => byPart(MeshoptSimplifier.simplifyWithAttributes(index, P, 3, N, 3, [turn, turn, turn], seams, 0, error / k, ['ErrorAbsolute', ...flags])[0], parts)));
    full.forEach((part, i) => {
      if (!part.length) return; if (!edge && !rows && widthOf(part, P) < error * 0.35) { best[i] = []; return; }
      for (const list of tries.map(t => t[i]).sort((a, b) => a.length - b.length)) { if (list.length >= best[i].length) break; if (list.length && !(flat && smears(list, colors)) && near(part, list, P, error / 2)) { best[i] = list; break; } }
    });
    const list = Uint32Array.from(best.flat()); if (list.length >= last * WORTH) { out.push(null); continue; }
    out.push(list); last = list.length;
  }
  return out;
}

/** The flat faces of a mesh, the widest first: { a: m2, wide: m }. A face is all that lies flat and joins at whole edges; its width is that of a strip of its area and
 * outline, so a kerb that runs round a block is as wide as its stone. */
export function facesOf(index, P) {
  const n = index.length / 3, up = Int32Array.from({ length: n }, (_, i) => i), top = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, ids = new Map(), N = new Float32Array(n * 3), area = new Float32Array(n), edges = new Map();
  const id = i => { const k = [0, 1, 2].map(c => Math.round(P[3 * i + c] * 1000)).join(); let v = ids.get(k); if (v === undefined) ids.set(k, v = ids.size); return v; };
  for (let t = 0; t < n; t++) {
    const [a, b, c] = [0, 1, 2].map(k => 3 * index[3 * t + k]), u = [0, 1, 2].map(k => P[b + k] - P[a + k]), v = [0, 1, 2].map(k => P[c + k] - P[a + k]), x = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...x);
    area[t] = l / 2; for (let k = 0; k < 3; k++) N[3 * t + k] = x[k] / (l || 1);
    for (let k = 0; k < 3; k++) {
      const i = index[3 * t + k], j = index[3 * t + (k + 1) % 3], p = id(i), q = id(j); if (p === q) continue;
      const key = Math.min(p, q) * 2 ** 26 + Math.max(p, q), e = edges.get(key); if (e) e.at.push(t); else edges.set(key, { at: [t], long: Math.hypot(P[3 * i] - P[3 * j], P[3 * i + 1] - P[3 * j + 1], P[3 * i + 2] - P[3 * j + 2]) });
    }
  }
  const flat = (s, t) => Math.abs(N[3 * s] * N[3 * t] + N[3 * s + 1] * N[3 * t + 1] + N[3 * s + 2] * N[3 * t + 2]) > 0.97;
  for (const { at } of edges.values()) for (let a = 1; a < at.length; a++) if (flat(at[0], at[a])) up[top(at[a])] = top(at[0]);
  const faces = new Map(); for (let t = 0; t < n; t++) { const f = faces.get(top(t)); if (f) f.area += area[t]; else faces.set(top(t), { area: area[t], round: 0 }); }
  for (const { at, long } of edges.values()) { const sides = at.map(top); for (const f of new Set(sides)) if (sides.filter(s => s === f).length === 1) faces.get(f).round += long; }
  return [...faces.values()].map(({ area: a, round }) => ({ a, wide: round ? 2 * a / round : Infinity })).sort((a, b) => b.wide - a.wide);
}
/** How wide a pixel is, in metres, from where nobody misses this mesh: its faces are under SLIM of a pixel wide, but for some that cover no more than ONE pixel each and FEW in all. */
const SLIM = 0.6, FEW = 60, ONE = 9, MOST_M = 4; // MOST_M: no eye in the town is so high that a pixel is wider
export function goneAt(index, P) {
  let sum = 0, big = 0, least = Infinity; const wider = () => Math.max(Math.sqrt(sum / FEW), Math.sqrt(big / ONE));
  for (const { a, wide } of facesOf(index, P)) { least = Math.min(least, Math.max(wider(), wide / SLIM)); sum += a; big = Math.max(big, a); } // the faces before this one are few and small, this one and all after it are thin
  return Math.min(least, wider());
}
/** Whether the viewer hides this mesh by its radius as before, and not by `gone`: it stands in rows, shines after dark or is part of a clock. */
export const byRadius = (name, kind) => ROWS.test(kind) || SHINES.test(kind) || MOVES.test(name) || DIAL.test(name);

/** The file again with the lists in it: { glb, full, lists: triangles by level }, or null when it has them already. */
export function withLists(u8) {
  const { json, bin } = parseGlb(u8); if (json.meshes.some(m => m.primitives.some(p => p.extras?.far))) return null;
  const read = readerOf(json, bin), parts = [bin], lists = LISTS.map(() => 0); let full = 0, size = bin.length, fallback = json.buffers[1]?.byteLength ?? 0;
  const scaleOf = new Map(json.nodes.filter(n => n.mesh !== undefined).map(n => [n.mesh, { scale: n.scale ?? [1, 1, 1], name: n.name ?? '' }]));
  json.meshes.forEach((mesh, m) => {
    const { scale, name } = scaleOf.get(m) ?? { scale: [1, 1, 1], name: '' };
    for (const p of mesh.primitives) {
      if (p.indices === undefined || (p.mode ?? 4) !== 4) continue;
      const index = Uint32Array.from(read(p.indices)); full += index.length / 3; const kind = json.materials?.[p.material]?.name ?? ''; if (MOVES.test(name) || PAINT.test(kind)) { LISTS.forEach((_, k) => { lists[k] += index.length / 3; }); continue; }
      const points = read(p.attributes.POSITION).map((v, i) => v * scale[i % 3]), normals = p.attributes.NORMAL === undefined ? null : read(p.attributes.NORMAL), got = listsOf(index, points, normals, { edge: GROUND.test(kind), rows: ROWS.test(kind), colors: p.attributes.COLOR_0 === undefined ? null : read(p.attributes.COLOR_0) }), far = []; let drawn = index.length;
      LISTS.forEach((_, k) => {
        const list = got[k]; if (!list) { far.push(k ? far[k - 1] : null); lists[k] += drawn / 3; return; } drawn = list.length; lists[k] += drawn / 3;
        if (!list.length) { far.push(-1); return; } // nothing of it is left at that distance
        const wide = points.length / 3 > 65535 ? 4 : 2, raw = new Uint8Array((wide === 4 ? list : Uint16Array.from(list)).buffer), packed = MeshoptEncoder.encodeGltfBuffer(raw, list.length, wide, 'TRIANGLES'), at = size;
        parts.push(packed, new Uint8Array((4 - packed.length % 4) % 4)); size += packed.length + (4 - packed.length % 4) % 4; fallback += (4 - fallback % 4) % 4;
        json.bufferViews.push({ buffer: 1, byteOffset: fallback, byteLength: raw.length, target: 34963, extensions: { EXT_meshopt_compression: { buffer: 0, byteOffset: at, byteLength: packed.length, mode: 'TRIANGLES', byteStride: wide, count: list.length } } }); fallback += raw.length;
        json.accessors.push({ type: 'SCALAR', componentType: wide === 4 ? 5125 : 5123, count: list.length, bufferView: json.bufferViews.length - 1 }); far.push(json.accessors.length - 1);
      });
      if (far.some(a => a !== null)) p.extras = { ...p.extras, far };
      const gone = byRadius(name, kind) ? Infinity : goneAt(index, points); if (gone < MOST_M) p.extras = { ...p.extras, gone: Math.ceil(gone * 100) / 100 };
    }
  });
  const all = new Uint8Array(size); let at = 0; for (const part of parts) { all.set(part, at); at += part.length; }
  json.buffers[0].byteLength = size; json.buffers[1] = { ...json.buffers[1], byteLength: fallback, extensions: { EXT_meshopt_compression: { fallback: true } } };
  return { glb: buildGlb(json, all), full, lists };
}

/** Some of the squares of a site, written again: [{ file, bytes, sha256, was, full, lists }]. */
async function writeSquares(site, files) {
  await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]); const out = [];
  for (const name of files) {
    const file = join(site, 'models/bloomfield', name), was = readFileSync(file), got = withLists(was); if (!got) continue;
    writeFileSync(file, got.glb); out.push({ file: name, bytes: got.glb.length, sha256: createHash('sha256').update(got.glb).digest('hex'), was: was.length, full: got.full, lists: got.lists });
  }
  return out;
}

const SELF = fileURLToPath(import.meta.url);
if (!isMainThread && workerData?.squares) parentPort.postMessage(await writeSquares(workerData.site, workerData.squares));
else if (isMainThread && process.argv[1] && resolve(process.argv[1]) === SELF) {
  const site = process.argv[2], table = join(site, 'viewer/bloomfield.json'), town = JSON.parse(readFileSync(table, 'utf8')), size = s => statSync(join(site, 'models/bloomfield', s.file)).size;
  const hands = Array.from({ length: Math.min(4, availableParallelism()) }, () => ({ squares: [], size: 0 })); // the largest first, each to the hand with the least
  for (const s of [...town.squares].sort((a, b) => size(b) - size(a))) { const h = hands.reduce((a, b) => (b.size < a.size ? b : a)); h.squares.push(s.file); h.size += size(s); }
  const done = (await Promise.all(hands.filter(h => h.squares.length).map(h => new Promise((ok, no) => { const w = new Worker(SELF, { workerData: { site, squares: h.squares } }); w.once('message', ok); w.once('error', no); w.once('exit', code => no(new Error(`town levels: a worker ended with ${code}`))); })))).flat();
  for (const d of done) Object.assign(town.squares.find(s => s.file === d.file), { bytes: d.bytes, sha256: d.sha256 });
  writeFileSync(table, JSON.stringify(town)); const sum = of => done.reduce((n, d) => n + of(d), 0);
  console.log(`town levels: ${done.length} squares, ${sum(d => d.full)} triangles, far ${LISTS.map((_, k) => Math.round(sum(d => d.lists[k]))).join(', ')}, ${(sum(d => d.was) / 1e6).toFixed(1)} -> ${(sum(d => d.bytes) / 1e6).toFixed(1)} MB`);
}

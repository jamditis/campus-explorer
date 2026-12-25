// Lighter levels of the land's ground, for land_levels.mjs, which says why. No dependencies but the helpers beside it:
// the meshopt codec and simplifier come in from outside, so this is unit-tested from node --test.
import { compactBin } from './geoshare.mjs';
import { TYPED, UNIT, pieceOf, placesOf, rows } from './landsplit.mjs';
import { nearTo } from './tridist.mjs';

const MESHOPT = 'EXT_meshopt_compression', NEEDS = [MESHOPT, 'KHR_mesh_quantization'];
const USHORT = 5123, UINT = 5125, TRIANGLES = 4, WELD = 500; // corners within 2 mm of each other are one place
const XYZ = [0, 1, 2];

/** The bare ground, by the names of its nodes: one landscape in one look, whatever its material says (look.js `canopy`). */
export const GROUND = /^(Context_skirt|Terrain_LiDAR|M3[ab]_north|WS60_terrain|North_terrain|MH_terrain)/;
/**
 * A level that keeps more than this share of the triangles of the one before it is not worth its bytes, and the cell goes
 * without it. The last level holds every cell all the same, so the land is whole as soon as that one file is in.
 */
export const WORTH = 0.75;

/** An accessor out of its file: `bytes`, its rows without the compression, and `values`, the same as numbers, `step` of them a row. */
function columnOf(json, bin, decode, i) {
  const a = json.accessors[i], m = json.bufferViews[a.bufferView]?.extensions?.[MESHOPT], T = TYPED[a.componentType];
  if (!m || a.sparse || a.byteOffset || m.count !== a.count) throw new Error(`land levels: accessor ${i} is not a compressed view of its own`);
  const from = m.byteOffset || 0, bytes = decode(m, bin.subarray(from, from + m.byteLength), m.filter ?? 'NONE');
  const values = new T(bytes.buffer, bytes.byteOffset, bytes.byteLength / T.BYTES_PER_ELEMENT);
  return { a, bytes, values, stride: m.byteStride, step: m.byteStride / T.BYTES_PER_ELEMENT };
}

/** The corners of a position column under the matrix `w`, in metres, three numbers each. */
function inWorld({ a, step, values }, w) {
  const unit = a.normalized ? 1 / UNIT[a.componentType] : 1, out = new Float64Array(a.count * 3);
  for (let i = 0; i < a.count; i++) for (const k of XYZ) {
    out[i * 3 + k] = (w[k] * values[i * step] + w[4 + k] * values[i * step + 1] + w[8 + k] * values[i * step + 2]) * unit + w[12 + k];
  }
  return out;
}

/**
 * The ground of a file, a part for each primitive. A piece of land_split.mjs is a `cell` and gets levels; the others only
 * hold the edges they share with it.
 */
export function groundOf(json, bin, decode) {
  const out = [], column = i => columnOf(json, bin, decode, i);
  for (const [i, { w }] of placesOf(json)) {
    const node = json.nodes[i], mesh = json.meshes[node.mesh];
    if (!mesh || node.extensions || !GROUND.test(node.name ?? '')) continue;
    if (!json.scenes.some(s => s.nodes?.includes(i))) throw new Error(`land levels: ${node.name} hangs below another node`);
    for (const prim of mesh.primitives) {
      if ((prim.mode ?? TRIANGLES) !== TRIANGLES || prim.indices === undefined) continue;
      const position = column(prim.attributes.POSITION), cell = node.extras?.land !== undefined && mesh.primitives.length === 1;
      const normal = cell && column(prim.attributes.NORMAL);
      out.push({ node, prim, w, cell, position, normal, at: inWorld(position, w), index: column(prim.indices).values });
    }
  }
  return out;
}

/** The stored normal of vertex `v` turned by the matrix `w`, of length 1. */
function normalOf({ values, step }, w, v) {
  const n = XYZ.map(k => w[k] * values[v * step] + w[4 + k] * values[v * step + 1] + w[8 + k] * values[v * step + 2]), long = Math.hypot(...n) || 1;
  return n.map(x => x / long);
}

/** One number for each place where the parts have a corner: `of`, a list for each part, and `rim`, 1 where two parts meet. */
export function weld(parts) {
  const ids = new Map(), last = [], rim = [];
  const of = parts.map(({ at, index }, part) => {
    const own = new Uint32Array(at.length / 3);
    for (let v = 0; v < own.length; v++) {
      const key = XYZ.map(k => Math.round(at[v * 3 + k] * WELD)).join();
      if (!ids.has(key)) ids.set(key, ids.size);
      own[v] = ids.get(key);
    }
    for (const v of index) {
      const p = own[v]; if (last[p] !== undefined && last[p] !== part) rim[p] = 1;
      last[p] = part;
    }
    return own;
  });
  return { of, rim: Uint8Array.from({ length: ids.size }, (_, p) => rim[p] ?? 0) };
}

/**
 * The corners of the surface `whole` that lie farther than `reach` from the surface `list`, and the corners of its
 * triangles whose middle does. Both are lists of triangles over the corners `P`.
 */
export function astray(P, whole, list, reach) {
  const near = nearTo(P, list, reach), known = new Uint8Array(P.length / 3), out = new Set();
  for (const v of list) known[v] = 1; // a corner of the level lies on it
  for (const v of whole) if (!known[v]) { known[v] = 1; if (!near(P[v * 3], P[v * 3 + 1], P[v * 3 + 2])) out.add(v); }
  for (let t = 0; t < whole.length; t += 3) {
    const [a, b, c] = [whole[t] * 3, whole[t + 1] * 3, whole[t + 2] * 3];
    if (near((P[a] + P[b] + P[c]) / 3, (P[a + 1] + P[b + 1] + P[c + 1]) / 3, (P[a + 2] + P[b + 2] + P[c + 2]) / 3)) continue;
    out.add(whole[t]).add(whole[t + 1]).add(whole[t + 2]);
  }
  return [...out];
}

/**
 * A cell with fewer triangles, in its own vertex numbers: no part of its surface lies farther than `err` metres from the
 * level sideways, and `err` / `flat` up and down, but for loose specks of about that size, which go. The simplifier alone
 * keeps only a mean error: it dropped a lawn of 20 by 36 m from a level of 2 m. So each level is measured at the corners and
 * the middle of every triangle, what lies too far off is kept, and it is made again until nothing does. It keeps every corner on the rim it shares with others too,
 * so any two levels side by side meet without a crack. The simplifier gets the mean normal of each place as well: a corner
 * at the foot of a bank would else spread the shade of the bank over the wide flat triangles beside it.
 */
export function thinned({ at, index, normal, w }, own, rim, err, flat, simplify) {
  // one vertex a place, or the simplifier keeps each crease in the shade as if the ground ended there
  const seats = new Map(), corner = [], I = [];
  const seat = v => {
    if (!seats.has(own[v])) { seats.set(own[v], corner.length); corner.push(v); }
    return seats.get(own[v]);
  };
  for (let t = 0; t < index.length; t += 3) {
    const [a, b, c] = [seat(index[t]), seat(index[t + 1]), seat(index[t + 2])];
    if (a !== b && b !== c && a !== c) I.push(a, b, c);
  }
  // measured from a corner of its own, where a float32 is exact enough
  const o = at.slice(corner[0] * 3, corner[0] * 3 + 3), P = new Float32Array(corner.length * 3);
  corner.forEach((v, i) => { for (const k of XYZ) P[i * 3 + k] = (at[v * 3 + k] - o[k]) * (k === 1 ? flat : 1); });
  const N = new Float32Array(corner.length * 3);
  for (const v of new Set(index)) normalOf(normal, w, v).forEach((x, k) => { N[seat(v) * 3 + k] += x; });
  for (let i = 0; i < N.length; i += 3) { const long = Math.hypot(N[i], N[i + 1], N[i + 2]) || 1; for (const k of XYZ) N[i + k] /= long; }
  const whole = Uint32Array.from(I), kept = Uint8Array.from(corner, v => rim[own[v]]);
  for (;;) {
    const list = simplify(whole, P, kept, err, N), more = astray(P, whole, list, err).filter(v => !kept[v]);
    if (!more.length) return list.map(i => corner[i]); // what is still far off is a speck: kept, and dropped all the same
    for (const v of more) kept[v] = 1;
  }
}

/** The way the triangle with these corners faces, by the order they are stored in. */
function facing(at, a, b, c) {
  const u = XYZ.map(k => at[b * 3 + k] - at[a * 3 + k]), v = XYZ.map(k => at[c * 3 + k] - at[a * 3 + k]);
  return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
}

/**
 * The stored vertex for each corner of a level's triangles, so that a level is lit as the whole is at every corner it
 * keeps: where a cell has several at one place, for a crease in the shade, the one whose normal lies nearest to the way the
 * triangle faces. A triangle stored face down gets a normal that looks down: the renderer turns the normal of a back it sees.
 */
export function shaded({ at, index, normal, w }, own, list) {
  const here = new Map();
  for (const v of index) { if (!here.has(own[v])) here.set(own[v], new Set()); here.get(own[v]).add(v); }
  const towards = (v, face) => normalOf(normal, w, v).reduce((sum, x, k) => sum + x * face[k], 0);
  const out = new Uint32Array(list.length);
  for (let t = 0; t < list.length; t += 3) {
    const face = facing(at, list[t], list[t + 1], list[t + 2]);
    for (const k of XYZ) out[t + k] = [...here.get(own[list[t + k]])].reduce((best, v) => (towards(v, face) > towards(best, face) ? v : best));
  }
  return out;
}

/** Collects compressed accessors for a new file: `store` one and get its number, then `finish` with the file's JSON. */
function writer(encode) {
  const accessors = [], bufferViews = [], put = new Map(); let spare = 0; // the room the bytes take unpacked, for a reader without the codec
  return {
    store(bytes, stride, mode, accessor) {
      const count = bytes.byteLength / stride, ext = { buffer: 0, byteOffset: 0, byteLength: 0, byteStride: stride, count, mode };
      put.set(ext, encode(bytes, count, stride, mode));
      const view = { buffer: 1, byteOffset: spare, byteLength: bytes.byteLength, ...(mode === 'ATTRIBUTES' && { byteStride: stride }) };
      spare += Math.ceil(bytes.byteLength / 16) * 16;
      return accessors.push({ bufferView: bufferViews.push({ ...view, extensions: { [MESHOPT]: ext } }) - 1, count, ...accessor }) - 1;
    },
    finish(rest) {
      const buffers = [{ byteLength: 0 }, { byteLength: spare, extensions: { [MESHOPT]: { fallback: true } } }];
      const json = { ...rest, extensionsUsed: NEEDS, extensionsRequired: NEEDS, accessors, bufferViews, buffers };
      return { json, bin: compactBin(json, new Uint8Array(0), put) };
    },
  };
}

/** The lowest and the highest stored number of each of three columns, over the rows `from`. */
function boundsOf({ values, step }, from) {
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (const v of from) for (const k of XYZ) { min[k] = Math.min(min[k], values[v * step + k]); max[k] = Math.max(max[k], values[v * step + k]); }
  return { min, max };
}

/**
 * A file with these cells alone: [{ part, cell, from, index }]. Each is a node with the name, the place, the material and the
 * marks of the piece it stands for, and with that piece's own bytes for every vertex it keeps.
 */
export function levelFile(json, cells, encode) {
  const { store, finish } = writer(encode), materials = [], nodes = [], meshes = [];
  const material = i => {
    const { name } = json.materials[i];
    if (/Texture"/.test(JSON.stringify(json.materials[i]))) throw new Error(`land levels: ${name} has an image, and a level file carries none`);
    if (!materials.includes(i)) materials.push(i);
    return materials.indexOf(i);
  };
  for (const { part: { node, prim, position, normal }, cell, from, index } of cells) {
    const column = ({ a, bytes, stride }, more) => store(rows(bytes, stride, from), stride, 'ATTRIBUTES',
      { componentType: a.componentType, ...(a.normalized && { normalized: true }), type: 'VEC3', ...more });
    const attributes = { POSITION: column(position, boundsOf(position, from)), NORMAL: column(normal) }, wide = index.BYTES_PER_ELEMENT;
    const indices = store(new Uint8Array(index.buffer), wide, 'TRIANGLES', { componentType: wide === 2 ? USHORT : UINT, type: 'SCALAR' });
    const mesh = meshes.push({ name: node.name, primitives: [{ attributes, indices, material: material(prim.material) }] }) - 1;
    // the node as the file has it: the same numbers in its matrix give the same corners to the last bit
    nodes.push({ ...node, mesh, extras: { land: node.extras.land, rise: node.extras.rise, cell } });
  }
  return finish({ asset: json.asset, scene: 0, scenes: [{ nodes: nodes.map((_, i) => i) }], nodes, meshes, materials: materials.map(i => json.materials[i]) });
}

/** The box round corners in the world: its lowest and its highest corner, six numbers, to the centimetre and outwards. */
function boxOf({ at }) {
  const { min, max } = boundsOf({ values: at, step: 3 }, Array.from({ length: at.length / 3 }, (_, i) => i));
  return [...min.map(v => Math.floor(v * 100) / 100), ...max.map(v => Math.ceil(v * 100) / 100)];
}

/**
 * The levels of a land file. `errors`: how far (m) the surface of each may lie from the true one, finest first; `flat`: up
 * and down that many times less. `simplify(index, positions, lock, err, normals)` returns the triangles it keeps. Returns
 * null when the file has no cell, else `boxes`, one for each cell, `levels`, each { err, cells, triangles, json, bin }, and
 * `json`, the file's own with the number of its cell in each piece's extras.
 */
export function levelsOf(json0, bin, { errors, flat, decode, encode, simplify }) {
  const json = structuredClone(json0), parts = groundOf(json, bin, decode), { of, rim } = weld(parts);
  const cells = parts.map((part, k) => ({ part, own: of[k], kept: part.index.length })).filter(c => c.part.cell);
  if (!cells.length) return null;
  cells.forEach(({ part }, cell) => { part.node.extras.cell = cell; });
  const levels = errors.map((err, i) => {
    const made = cells.flatMap((c, cell) => {
      const list = thinned(c.part, c.own, rim, err, flat, simplify);
      if (i < errors.length - 1 && list.length > WORTH * c.kept) return [];
      c.kept = list.length;
      return list.length ? [{ part: c.part, cell, ...pieceOf(shaded(c.part, c.own, list), Uint32Array.from({ length: list.length / 3 }, (_, t) => t)) }] : [];
    });
    return { err, cells: made.map(m => m.cell), triangles: made.reduce((n, m) => n + m.index.length / 3, 0), ...levelFile(json, made, encode) };
  }).filter(l => l.cells.length);
  return { json, boxes: cells.map(c => boxOf(c.part)), levels };
}

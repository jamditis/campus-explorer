// The wide meshes of a land file cut into pieces (land_split.mjs, which says why). No dependencies but the helpers beside
// it; the meshopt codec comes in from outside, so this is unit-tested from node --test.
import { compactBin, splitIndexViews } from './geoshare.mjs';
import { compose, mul } from './mat4.mjs';

/** Radius (m) from which the viewer never hides a mesh for its size on the screen (look.js register). */
export const WIDE = 120;
const MESHOPT = 'EXT_meshopt_compression', USHORT = 5123;
/** The numbers of an accessor by its component type, and what 1 is stored as when it is normalized. */
export const TYPED = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
export const UNIT = { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 };
const align = (n, a) => Math.ceil(n / a) * a;

/**
 * The triangles of a mesh in pieces that lie together: halved at the middle of its triangles along the longer side of
 * its plan, and each half again, into as few pieces of one size as hold at most `most`. `corners`: the world x and z of
 * each triangle's three corners, six numbers a triangle. Each piece lists its triangles by number, in their old order.
 */
export function halved(corners, most) {
  const n = corners.length / 6, middle = [0, 1].map(k => Float64Array.from({ length: n }, (_, t) => corners[t * 6 + k] + corners[t * 6 + 2 + k] + corners[t * 6 + 4 + k]));
  const out = [], width = (part, k) => {
    let lo = Infinity, hi = -Infinity;
    for (const t of part) for (let i = t * 6 + k; i < t * 6 + 6; i += 2) { lo = Math.min(lo, corners[i]); hi = Math.max(hi, corners[i]); }
    return hi - lo;
  };
  const halve = (part, pieces) => {
    if (pieces < 2) { out.push(part.sort()); return; }
    const m = middle[width(part, 0) >= width(part, 1) ? 0 : 1], left = pieces >> 1, cut = Math.round(part.length * left / pieces);
    part.sort((a, b) => m[a] - m[b] || a - b);
    halve(part.slice(0, cut), left); halve(part.slice(cut), pieces - left);
  };
  halve(Uint32Array.from({ length: n }, (_, t) => t), Math.ceil(n / most));
  return out;
}

/**
 * One piece of an indexed mesh: `from`, the old number of each vertex it uses, in the order of use, and `index`, its
 * triangles in the new numbers. A vertex on a cut is in both pieces, copied and never computed, so no crack opens.
 */
export function pieceOf(index, triangles) {
  const now = new Map(), out = new Uint32Array(triangles.length * 3);
  triangles.forEach((t, i) => {
    for (let k = 0; k < 3; k++) {
      const v = index[t * 3 + k];
      if (!now.has(v)) now.set(v, now.size);
      out[i * 3 + k] = now.get(v);
    }
  });
  return { from: Uint32Array.from(now.keys()), index: now.size < 65535 ? Uint16Array.from(out) : out }; // 65535 is no vertex: WebGL ends a strip with it
}

/** Radius and height (m) of the box `lo` to `hi` under the world matrix `w`, as the viewer's loader measures a mesh: half the box's diagonal. */
export function sizeOf(lo, hi, w) {
  const d = lo.map((v, k) => hi[k] - v), scale = Math.max(...[0, 4, 8].map(k => Math.hypot(w[k], w[k + 1], w[k + 2])));
  return { radius: Math.hypot(...d) / 2 * scale, rise: d.reduce((s, v, k) => s + Math.abs(w[4 * k + 1]) * v, 0) };
}

/** The world matrix of each node, and the list (a scene's or a node's) that holds it. */
export function placesOf(json) {
  const out = new Map(), walk = (list, m) => {
    for (const i of list) {
      const n = json.nodes[i], w = mul(m, n.matrix ?? compose(n.translation, n.rotation, n.scale));
      out.set(i, { w, list }); if (n.children) walk(n.children, w);
    }
  };
  for (const s of json.scenes ?? []) walk(s.nodes ?? [], compose());
  return out;
}

/** What a file's accessors hold, and new ones for a piece. Only data that one primitive alone uses is taken apart. */
function storeOf(json, bin, { decode, encode }) {
  const users = new Map(), views = new Map(), put = new Map(), count = (map, k) => map.set(k, (map.get(k) ?? 0) + 1);
  for (const m of json.meshes ?? []) for (const p of m.primitives) for (const i of [p.indices, ...Object.values(p.attributes)]) if (i !== undefined) count(users, i);
  for (const a of json.accessors ?? []) count(views, a.bufferView);
  /** The parts of accessor `i`, or null when it cannot be taken apart: shared, sparse, or not compressed in this file. */
  const partsOf = i => {
    const a = json.accessors[i], v = json.bufferViews[a.bufferView], m = v?.extensions?.[MESHOPT];
    return m && m.buffer === 0 && v.buffer !== 0 && !a.sparse && !a.byteOffset && m.count === a.count && users.get(i) === 1 && views.get(a.bufferView) === 1 ? { i, a, v, m } : null;
  };
  /** The bytes of an accessor: decoded, or as the filter stored them (`raw`), which come back from a second encoding unchanged. */
  const bytesOf = ({ m }, raw = false) => decode(m, bin.subarray(m.byteOffset || 0, (m.byteOffset || 0) + m.byteLength), raw ? 'NONE' : m.filter ?? 'NONE');
  const typed = (bytes, type) => { const T = TYPED[type]; return new T(bytes.buffer, bytes.byteOffset, bytes.byteLength / T.BYTES_PER_ELEMENT); };
  /** Store `bytes` as an accessor like `part`: in its place (`first`), or as a new one. Returns its number. */
  const store = ({ i, a, v, m }, first, bytes, stride, more) => {
    const n = bytes.byteLength / stride, ext = { ...m, byteOffset: 0, byteLength: 0, byteStride: stride, count: n }, { min, max, ...rest } = a;
    const view = { ...v, byteLength: bytes.byteLength, extensions: { ...v.extensions, [MESHOPT]: ext } }, accessor = { ...rest, count: n, ...more };
    if (v.byteStride) view.byteStride = stride;
    put.set(ext, encode(bytes, n, stride, m.mode));
    if (first) { json.bufferViews[a.bufferView] = view; json.accessors[i] = accessor; return i; }
    const spare = json.buffers[v.buffer]; // never read: the room these bytes take unpacked, for a reader without the codec
    view.byteOffset = align(spare.byteLength, 16); spare.byteLength = view.byteOffset + view.byteLength;
    json.bufferViews.push(view);
    return json.accessors.push({ ...accessor, bufferView: json.bufferViews.length - 1 }) - 1;
  };
  return { partsOf, bytesOf, typed, store, done: () => compactBin(json, bin, put) };
}

/** Rows of `stride` bytes picked by number. */
export function rows(bytes, stride, from) {
  const out = new Uint8Array(from.length * stride);
  from.forEach((v, i) => out.set(bytes.subarray(v * stride, (v + 1) * stride), i * stride));
  return out;
}

/** The pieces of one primitive under the world matrix `w`, with what each tells the viewer of the whole; null: it stays as it is. */
function piecesOf(json, store, prim, w, most) {
  if ((prim.mode ?? 4) !== 4 || prim.targets || prim.indices === undefined || json.accessors[prim.indices].count <= 3 * most) return null;
  const pos = json.accessors[prim.attributes.POSITION], unit = pos.normalized ? 1 / UNIT[pos.componentType] : 1;
  const { radius, rise } = sizeOf(pos.min.map(v => v * unit), pos.max.map(v => v * unit), w); if (radius < WIDE) return null;
  const names = Object.keys(prim.attributes), corner = store.partsOf(prim.indices), parts = names.map(k => store.partsOf(prim.attributes[k]));
  if (!corner || parts.includes(null)) return null;
  const at = names.indexOf('POSITION'), index = store.typed(store.bytesOf(corner), corner.a.componentType), P = store.typed(store.bytesOf(parts[at]), pos.componentType);
  const wide = P.length / pos.count, corners = new Float64Array(index.length * 2), raw = parts.map(p => store.bytesOf(p, true));
  index.forEach((v, i) => {
    const [x, y, z] = [P[v * wide] * unit, P[v * wide + 1] * unit, P[v * wide + 2] * unit];
    corners[i * 2] = w[0] * x + w[4] * y + w[8] * z + w[12]; corners[i * 2 + 1] = w[2] * x + w[6] * y + w[10] * z + w[14];
  });
  const extras = { land: +radius.toFixed(2), rise: +rise.toFixed(2) };
  return halved(corners, most).map((triangles, k) => {
    const piece = pieceOf(index, triangles), bytes = new Uint8Array(piece.index.buffer), size = piece.index.BYTES_PER_ELEMENT;
    const box = [Math.min, Math.max].map((f, side) => [0, 1, 2].map(c => piece.from.reduce((m, v) => f(m, P[v * wide + c]), side ? -Infinity : Infinity)));
    const attributes = Object.fromEntries(names.map((name, j) => [name, store.store(parts[j], !k, rows(raw[j], parts[j].m.byteStride, piece.from), parts[j].m.byteStride, j === at ? { min: box[0], max: box[1] } : {})]));
    return { prim: { ...prim, attributes, indices: store.store(corner, !k, bytes, size, size === 2 ? { componentType: USHORT } : {}) }, extras };
  });
}

/**
 * Cut every wide mesh of a file whose primitives hold more than `most` triangles. Each piece is a node of its own beside
 * the old one, with its name and matrix, so the viewer's loader makes one plain mesh of it and hands it the marks:
 * `land`, the radius of the whole mesh, and `rise`, its height (m). `decode(ext, bytes, filter)` and `encode(bytes,
 * count, stride, mode)`: the meshopt codec. Returns a new { json, bin, meshes, pieces }, or null when nothing is cut.
 */
export function splitLand(json0, bin0, most, codec) {
  const single = splitIndexViews(json0, bin0, (m, bytes) => codec.decode(m, bytes, 'NONE'), (raw, n, stride) => codec.encode(raw, n, stride, 'TRIANGLES'));
  const { json, bin } = single ?? { json: structuredClone(json0), bin: bin0 };
  const store = storeOf(json, bin, codec), placed = placesOf(json), told = { meshes: 0, pieces: 0 };
  for (const [i, { w, list }] of placed) {
    const node = json.nodes[i], mesh = json.meshes[node.mesh];
    if (!mesh || node.extensions || json.nodes.filter(n => n.mesh === node.mesh).length > 1) continue;
    const whole = [], made = [];
    for (const prim of mesh.primitives) {
      const pieces = piecesOf(json, store, prim, w, most);
      if (!pieces) { whole.push(prim); continue; }
      made.push(...pieces); told.meshes++; told.pieces += pieces.length;
    }
    if (!made.length) continue;
    const { children, ...like } = node; // the pieces stand beside the old node; what hangs below it stays with it
    if (whole.length) mesh.primitives = whole;
    else { const { prim, extras } = made.shift(); mesh.primitives = [prim]; node.extras = { ...like.extras, ...extras }; }
    list.splice(list.indexOf(i) + 1, 0, ...made.map(({ prim, extras }) => {
      json.meshes.push({ name: mesh.name, primitives: [prim] });
      return json.nodes.push({ ...like, extras: { ...like.extras, ...extras }, mesh: json.meshes.length - 1 }) - 1;
    }));
  }
  return told.meshes ? { json, bin: store.done(), ...told } : null;
}

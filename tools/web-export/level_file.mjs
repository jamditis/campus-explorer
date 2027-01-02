// The file of one detail level of a square (levels.mjs): the surfaces of each cell sorted by kind, with their colours, and written as a GLB
// packed with meshopt. All places are whole steps of the one grid of level_geom.mjs, so cells and squares that touch have the same points there.
import { Document, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, EXTTextureWebP, KHRMeshQuantization } from '@gltf-transform/extensions';
import { reorder } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { GRID, HALF, normal } from './level_geom.mjs';
import { KINDS, joinKinds, vertexColour } from './level_look.mjs';

const metallic = kind => kind === 'metal' || kind === 'fence'; // the kinds that mirror the sky, each as much as the mean of what it stands for

/** What reads and writes the files, when its coders are ready. */
export async function reader() {
  await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
  return new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
}

/** The surface of some triangles in square metres by kind, with the means of what a kind has one number for: Map kind -> { area, metal, alpha, name }. */
function sumsOf(meshes, looks) {
  const out = new Map();
  for (const { P, G, I } of meshes) for (let t = 0; t < I.length; t += 3) {
    const look = looks[G[I[t]]], at = k => [P[I[t + k] * 3], P[I[t + k] * 3 + 1], P[I[t + k] * 3 + 2]], area = Math.hypot(...normal(at(0), at(1), at(2))) / 2;
    if (!out.has(look.kind)) out.set(look.kind, { area: 0, metal: 0, alpha: 0, look });
    const sum = out.get(look.kind); sum.area += area; sum.metal += area * look.metal; sum.alpha += area * look.alpha;
  }
  for (const s of out.values()) { s.metal /= s.area || 1; s.alpha /= s.area || 1; }
  return out;
}

/** A mesh that has its normals already, by kind, as level_geom.mjs `dressed` gives one that has none. */
export function given({ G, N, I }, kindOf) {
  const out = new Map(), to = new Int32Array(G.length);
  G.forEach((g, v) => {
    const kind = kindOf(g); if (!out.has(kind)) out.set(kind, { V: [], N: [], I: [] });
    const s = out.get(kind); to[v] = s.V.length; s.V.push(v); s.N.push(N[v * 3], N[v * 3 + 1], N[v * 3 + 2]);
  });
  for (const i of I) out.get(kindOf(G[i])).I.push(to[i]);
  return out;
}

/** The surfaces of a cell as they are written: for each kind its vertices { P, N, C, F, T, R } (F: 1 on a roof that holds its snow) and triangles I. `meshes` are all that will be added. */
export class Cell {
  constructor(looks, level, meshes) {
    this.looks = looks; this.kinds = new Map(); this.sums = sumsOf(meshes, looks);
    const to = joinKinds(new Map([...this.sums].map(([k, s]) => [k, s.area])), level);
    this.kindOf = g => to.get(looks[g].kind);
  }
  /** Adds a mesh, dressed. `lift`: metres that a painted line goes up, so that it does not flicker in its road. */
  add(mesh, skins, lift = 0) {
    for (const [kind, { V, N, I }] of skins) {
      if (kind === undefined) continue;
      if (!this.kinds.has(kind)) this.kinds.set(kind, { P: [], N: [], C: [], F: [], T: [], R: [], I: [] });
      const part = this.kinds.get(kind), first = part.P.length / 3;
      V.forEach((v, i) => this.vertex(part, kind, mesh, v, lift, N[i * 3 + 1]));
      for (const n of N) part.N.push(n);
      for (const i of I) part.I.push(first + i);
    }
  }
  vertex(part, kind, { P, A, T, R, G }, v, lift, up) {
    const look = this.looks[G[v]];
    part.P.push(P[v * 3], P[v * 3 + 1] + (look.line ? lift : 0), P[v * 3 + 2]);
    const own = kind.startsWith('lit:') ? this.sums.get(kind).look.drawn : undefined, mean = metallic(kind) ? this.sums.get(kind).metal : 0;
    part.C.push(...vertexColour(kind, look.plain ? look.drawn : [A[v * 3], A[v * 3 + 1], A[v * 3 + 2]], look.metal, mean, up, own)); part.F.push(look.roof ? 1 : 0);
    if (look.place) part.T.push(look.place[0] + T[v * 2] * look.place[2], look.place[1] + T[v * 2 + 1] * look.place[3]);
    if (kind === 'glass') part.R.push(...(R ? [0, 1, 2, 3].map(k => R[v * 4 + k]) : [0, 0, 0, 255]));
  }
  get triangles() { return [...this.kinds.values()].reduce((s, k) => s + k.I.length / 3, 0); }
  /** The box round it, or null for an empty cell. */
  box() { return boxAround([...this.kinds.values()].map(k => boxAt(k.P))); }
}
function boxAt(P) {
  const b = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
  for (let i = 0; i < P.length; i += 3) for (let k = 0; k < 3; k++) { b[k] = Math.min(b[k], P[i + k]); b[k + 3] = Math.max(b[k + 3], P[i + k]); }
  return b;
}
/** The box round some boxes [low, high], or null for none. */
export function boxAround(boxes) {
  const list = boxes.filter(Boolean); if (!list.length) return null;
  return [0, 1, 2, 3, 4, 5].map(k => (k < 3 ? Math.min : Math.max)(...list.map(b => b[k])));
}

/** The material of a kind: a real one of its class by name, so that the viewer gives it that class's look (level_look.mjs). */
function materialOf(doc, kind, { look, metal, alpha }, roofs, picture, pictures) {
  const sheet = kind.startsWith('sheet:'), lit = kind.startsWith('lit:'), is = KINDS[kind];
  const name = sheet ? pictures[look.sheet].name : lit ? kind.slice('lit:'.length) : is.name;
  const cat = sheet ? kind.slice('sheet:'.length) : lit ? look.cat : is.cat;
  const base = lit ? look.base : is?.base ?? [1, 1, 1], blend = !!is?.blend;
  const m = doc.createMaterial(name).setExtras({ ...(cat && { cat }), ...(roofs && { roofs }) }).setDoubleSided(true).setRoughnessFactor(metallic(kind) ? 0.5 : 0.85);
  m.setMetallicFactor(metallic(kind) ? metal : 0);
  m.setBaseColorFactor([...base, blend ? alpha : 1]).setAlphaMode(blend ? 'BLEND' : 'OPAQUE');
  return sheet ? m.setBaseColorTexture(picture) : m;
}

/** A cell as a node: whole numbers of grid steps from the middle of the cell, bytes for normals and colours. */
function nodeOf(doc, cell, name, q, materials) {
  const mesh = doc.createMesh(name), buffer = doc.getRoot().listBuffers()[0], b = cell.box();
  const at = [(q & 1 ? 1 : -1) * HALF / 2, Math.round((b[1] + b[4]) / 2), (q & 2 ? -1 : 1) * HALF / 2];
  const far = Math.max(...b.map((v, k) => Math.abs(v - at[k % 3]))), wide = far / GRID > 32767; // a very long roof: plain numbers
  const accessor = (type, array, normalized = false) => doc.createAccessor().setType(type).setArray(array).setNormalized(normalized).setBuffer(buffer);
  for (const [kind, { P, N, C, F, T, R, I }] of cell.kinds) {
    const p = doc.createPrimitive().setMaterial(materials(kind)), step = (v, i) => Math.round((v - at[i % 3]) / GRID);
    p.setAttribute('POSITION', accessor('VEC3', wide ? Float32Array.from(P, step) : Int16Array.from(P, step)));
    p.setAttribute('NORMAL', accessor('VEC3', Int8Array.from(N, v => Math.round(v * 127)), true));
    const byte = v => Math.round(v * 255); // the roofs of a cell are the clear vertices (viewer/weather-glsl.js WX_ROOFS)
    if (F.includes(1)) p.setAttribute('COLOR_0', accessor('VEC4', Uint8Array.from({ length: F.length * 4 }, (_, i) => (i % 4 < 3 ? byte(C[(i >> 2) * 3 + i % 4]) : 255 * (1 - F[i >> 2]))), true));
    else if (C.some(v => v < 0.998)) p.setAttribute('COLOR_0', accessor('VEC3', Uint8Array.from(C, byte), true));
    if (T.length) p.setAttribute('TEXCOORD_0', accessor('VEC2', Uint16Array.from(T, v => Math.round(Math.min(1, Math.max(0, v)) * 65535)), true));
    if (kind === 'glass') p.setAttribute('_ROOM', accessor('VEC4', Uint8Array.from(R), true));
    mesh.addPrimitive(p.setIndices(accessor('SCALAR', P.length / 3 > 65535 ? Uint32Array.from(I) : Uint16Array.from(I))));
  }
  return { node: doc.createNode(name).setMesh(mesh).setScale([GRID, GRID, GRID]), at };
}

/** The bytes of a level's file: a node for each cell that has anything in it, and `extras` on the scene. */
export async function fileOf(io, cells, { name, middle, image, pictures, extras }) {
  const doc = new Document().setLogger({ debug() {}, info() {}, warn() {}, error: console.error }), scene = doc.createScene(name).setExtras(extras);
  doc.createBuffer(); doc.createExtension(KHRMeshQuantization).setRequired(true); if (image) doc.createExtension(EXTTextureWebP).setRequired(true);
  const picture = image && doc.createTexture(name).setImage(image).setMimeType('image/webp');
  cells.forEach((cell, q) => {
    if (!cell.triangles) return;
    const made = new Map(), make = kind => materialOf(doc, kind, cell.sums.get(kind) ?? { metal: 0, alpha: 1 }, cell.kinds.get(kind).F.includes(1), picture, pictures);
    const materials = kind => made.get(kind) ?? made.set(kind, make(kind)).get(kind);
    const { node, at } = nodeOf(doc, cell, `${name}_${q}`, q, materials); scene.addChild(node.setTranslation(at.map((v, k) => v + middle[k])));
  });
  await doc.transform(reorder({ encoder: MeshoptEncoder, target: 'size' }));
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  return io.writeBinary(doc);
}

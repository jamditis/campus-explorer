// Land files for the tests of land_split.mjs and land_levels.mjs: rolling ground built here, and read again with the viewer's own loader.
import { register } from 'node:module';
import { buildGlb } from '../tools/web-export/tex.mjs';

register('./three-hook.mjs', import.meta.url);
const { GLTFLoader } = await import('../vendor/addons/loaders/GLTFLoader.js');

// a meshopt codec that packs nothing: the bytes in the file are the bytes of the mesh
const MESHOPT = 'EXT_meshopt_compression';
export const codec = { decode: (m, bytes) => bytes.slice(), encode: bytes => bytes.slice() };
const loader = () => new GLTFLoader().setMeshoptDecoder({ supported: true, ready: Promise.resolve(), decodeGltfBuffer: (to, count, size, from) => to.set(from) });

/** A file with one primitive for each of `prims` ([name of its mesh, cells a side, metres a side, x of its corner]): rolling ground as a grid of squares, int16 positions and int8 normals. */
export function land(prims, { node = {}, height = 0.01 } = {}) {
  const json = { asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [] }], nodes: [], meshes: [], accessors: [], bufferViews: [], materials: [{ name: 'Lawn' }], extensionsUsed: [MESHOPT, 'KHR_mesh_quantization'], buffers: [{ byteLength: 0 }, { byteLength: 0, extensions: { [MESHOPT]: { fallback: true } } }] };
  const parts = []; let size = 0;
  const store = (array, stride, mode, accessor) => {
    const bytes = new Uint8Array(array.buffer), count = bytes.length / stride;
    json.bufferViews.push({ buffer: 1, byteOffset: size, byteLength: bytes.length, ...(mode === 'ATTRIBUTES' && { byteStride: stride }), extensions: { [MESHOPT]: { buffer: 0, byteOffset: size, byteLength: bytes.length, byteStride: stride, count, mode } } });
    parts.push([size, bytes]); size += Math.ceil(bytes.length / 16) * 16;
    return json.accessors.push({ bufferView: json.bufferViews.length - 1, count, ...accessor }) - 1;
  };
  for (const [name, n, metres, x0 = 0] of prims) {
    const P = new Int16Array((n + 1) ** 2 * 4), N = new Int8Array((n + 1) ** 2 * 4), I = [], at = (i, j) => i * (n + 1) + j;
    for (let i = 0; i <= n; i++) for (let j = 0; j <= n; j++) { P.set([i / n * 32767, Math.sin(i * 1.7 + j) * height * 32767, j / n * 32767], at(i, j) * 4); N.set([(i * 7) % 90, 100, (j * 5) % 90], at(i, j) * 4); }
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) I.push(at(i, j), at(i, j + 1), at(i + 1, j), at(i + 1, j), at(i, j + 1), at(i + 1, j + 1));
    const all = k => Array.from({ length: P.length / 4 }, (_, v) => P[v * 4 + k]), min = [0, 1, 2].map(k => Math.min(...all(k))), max = [0, 1, 2].map(k => Math.max(...all(k)));
    json.meshes.push({ name, primitives: [{ material: 0, extras: { from: name }, indices: store(Uint32Array.from(I), 4, 'TRIANGLES', { componentType: 5125, type: 'SCALAR' }),
      attributes: { POSITION: store(P, 8, 'ATTRIBUTES', { componentType: 5122, normalized: true, type: 'VEC3', min, max }), NORMAL: store(N, 4, 'ATTRIBUTES', { componentType: 5120, normalized: true, type: 'VEC3' }) } }] });
    json.scenes[0].nodes.push(json.nodes.push({ name, mesh: json.meshes.length - 1, translation: [x0, 100, 0], scale: [metres, metres, metres], extras: { kept: 1 }, ...node }) - 1);
  }
  const bin = new Uint8Array(size); for (const [o, b] of parts) bin.set(b, o);
  json.buffers[0].byteLength = json.buffers[1].byteLength = size;
  return { json, bin };
}
/** The meshes of a file as the viewer has them. */
export const open = async ({ json, bin }) => { const glb = buildGlb(json, bin), root = (await loader().parseAsync(glb.buffer, '')).scene; root.updateMatrixWorld(true); const out = []; root.traverse(o => { if (o.isMesh) out.push(o); }); return out; };
/** Every triangle of the meshes as the stored numbers of its corners and the matrix they stand under, from its first corner on; sorted. */
export const triangles = meshes => meshes.flatMap(o => {
  const { position: P, normal: N } = o.geometry.attributes, row = a => (a.isInterleavedBufferAttribute ? [a.data.array, a.data.stride] : [a.array, a.itemSize]), corner = v => [P, N].map(a => { const [arr, s] = row(a); return arr.slice(v * s, v * s + 3).join(); }).join('/');
  return Array.from({ length: o.geometry.index.count / 3 }, (_, t) => { const c = [0, 1, 2].map(k => corner(o.geometry.index.getX(t * 3 + k))), first = c.indexOf([...c].sort()[0]); return [...c.slice(first), ...c.slice(0, first), o.matrixWorld.elements.join()].join(' '); });
}).sort();

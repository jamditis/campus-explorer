// What a tile holds and where, from the list at the head of its file alone: unpacking all tiles takes ten seconds, and a step that looks at
// one part of the campus, or at one kind of thing, needs few of them.
import { closeSync, openSync, readSync } from 'node:fs';
import { toModel } from './glbcut.mjs';
import { compose, mul } from './mat4.mjs';

const MOST = { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 }; // the number that stands for 1 in a packed accessor
const SPARE = 0.1; // metres round a box, for the packing rounds its points
const ONE = compose();

/** The JSON of a .glb file. */
export function head(path) {
  const fd = openSync(path, 'r');
  try {
    const first = Buffer.alloc(20); readSync(fd, first, 0, 20, 0);
    const json = Buffer.alloc(first.readUInt32LE(12)); readSync(fd, json, 0, json.length, 20);
    return JSON.parse(json.toString());
  } finally { closeSync(fd); }
}
/** Each triangle mesh that stands in the scene and is no instanced one: [{ mat: the material's name, mesh: its name, box: [x0, y0, x1, y1] in the model frame }]. */
export function outline(json) {
  const out = [];
  const visit = (i, up) => {
    const node = json.nodes[i], w = mul(up, node.matrix ?? compose(node.translation, node.rotation, node.scale));
    for (const p of node.mesh === undefined || node.extensions?.EXT_mesh_gpu_instancing ? [] : json.meshes[node.mesh].primitives) {
      const a = json.accessors[p.attributes.POSITION]; if ((p.mode ?? 4) !== 4) continue;
      const [lo, hi] = [a.min, a.max].map(v => v.map(n => (a.normalized ? Math.max(-1, n / MOST[a.componentType]) : n))), box = [Infinity, Infinity, -Infinity, -Infinity];
      for (let k = 0; k < 8; k++) { const [x, y] = toModel(w, [k & 1 ? hi[0] : lo[0], k & 2 ? hi[1] : lo[1], k & 4 ? hi[2] : lo[2]]); box[0] = Math.min(box[0], x - SPARE); box[1] = Math.min(box[1], y - SPARE); box[2] = Math.max(box[2], x + SPARE); box[3] = Math.max(box[3], y + SPARE); }
      out.push({ mat: json.materials?.[p.material]?.name ?? '', mesh: json.meshes[node.mesh].name ?? '', box });
    }
    for (const c of node.children ?? []) visit(c, w);
  };
  for (const s of json.scenes ?? []) for (const i of s.nodes ?? []) visit(i, ONE);
  return out;
}
/** Those of `files` in `dir` with a mesh that `test(material, box, mesh's name)` names. */
export const having = (dir, files, test) => files.filter(f => outline(head(`${dir}/${f}`)).some(({ mat, box, mesh }) => test(mat, box, mesh)));

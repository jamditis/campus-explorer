// Points that stand twice become one (tools/web-export/one_point.mjs). Needs `npm ci --prefix tools/web-export`.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';

const skip = !existsSync(new URL('../tools/web-export/node_modules/@gltf-transform/core', import.meta.url)) && 'needs npm ci --prefix tools/web-export';
const at = [0, 1, 2, 2, 1, 3].flatMap(i => [[0, 0, 0], [1, 0, 0], [0, 0, 1], [1, 0, 1]][i]);

/** Two triangles that share an edge, each with corners of its own: six points. `normals`: of the six. */
async function square(normals, more = {}) {
  const { Document } = await import('../tools/web-export/node_modules/@gltf-transform/core/dist/index.js');
  const doc = new Document(), buffer = doc.createBuffer(), put = (type, array) => doc.createAccessor().setType(type).setArray(array).setBuffer(buffer);
  const prim = doc.createPrimitive().setAttribute('POSITION', put('VEC3', new Float32Array(at))).setAttribute('NORMAL', put('VEC3', new Int8Array(normals.flat())).setNormalized(true)).setIndices(put('SCALAR', new Uint16Array([0, 1, 2, 3, 4, 5])));
  for (const [name, type, array] of Object.values(more)) prim.setAttribute(name, put(type, array));
  doc.createScene().addChild(doc.createNode().setMesh(doc.createMesh().addPrimitive(prim))); return { doc, prim };
}
const up = [0, 127, 0], aside = [90, 90, 0], load = () => import('../tools/web-export/one_point.mjs');

test('corners alike in all become one, and each triangle has the corners it had', { skip }, async () => {
  const { unTwin } = await load(), { doc, prim } = await square(Array(6).fill(up)), corners = () => [...prim.getIndices().getArray()].map(i => prim.getAttribute('POSITION').getElement(i, []).join()), before = corners();
  assert.deepEqual(await unTwin(doc), [6, 4]); assert.deepEqual(corners(), before);
});

test('a hard edge and a seam in the picture keep both their points', { skip }, async () => {
  const { unTwin } = await load(); assert.deepEqual(await unTwin((await square([up, up, up, aside, aside, aside])).doc), [6, 6]);
  const seam = await square(Array(6).fill(up), { uv: ['TEXCOORD_0', 'VEC2', new Float32Array([0, 0, 1, 0, 0, 1, 0.5, 1, 1.5, 0, 1.5, 1])] }); assert.deepEqual(await unTwin(seam.doc), [6, 6]);
  const colour = await square(Array(6).fill(up), { c: ['COLOR_0', 'VEC3', new Float32Array([...Array(9).fill(1), ...Array(9).fill(0.5)])] }); assert.deepEqual(await unTwin(colour.doc), [6, 6]);
});

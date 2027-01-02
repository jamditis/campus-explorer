// What a tile holds and where, without unpacking it (tools/web-export/outline.mjs)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { outline } from '../tools/web-export/outline.mjs';

const json = (node, accessor) => ({ scenes: [{ nodes: [0] }], nodes: [{ children: [1], translation: [100, 5, 50] }, { mesh: 0, ...node }], meshes: [{ primitives: [{ attributes: { POSITION: 0 }, material: 0 }] }], materials: [{ name: 'SW_curb' }], accessors: [accessor] });
const near = (box, want) => box.forEach((v, i) => assert.ok(Math.abs(v - want[i]) < 0.101, `${box} and not ${want}`));
test('a mesh is found by its material, with its plan box in the model frame (north is -z), its parents and packed numbers counted', () => {
  const [{ mat, box }] = outline(json({ scale: [2, 1, 2] }, { min: [-1, 0, -3], max: [1, 1, 3], componentType: 5126 })); assert.equal(mat, 'SW_curb'); near(box, [98, -56, 102, -44]);
  near(outline(json({ scale: [10, 10, 10] }, { min: [-32767, 0, 0], max: [32767, 32767, 16383.5], componentType: 5122, normalized: true }))[0].box, [90, -55, 110, -50]);
  near(outline(json({ rotation: [0, Math.SQRT1_2, 0, Math.SQRT1_2] }, { min: [0, 0, 0], max: [4, 1, 1], componentType: 5126 }))[0].box, [100, -50, 101, -46]);
});
test('instanced meshes and lines are not in it', () => {
  const a = { min: [0, 0, 0], max: [1, 1, 1], componentType: 5126 }, lines = json({}, a); lines.meshes[0].primitives[0].mode = 1;
  assert.equal(outline(json({ extensions: { EXT_mesh_gpu_instancing: {} } }, a)).length, 0); assert.equal(outline(lines).length, 0);
});

import test from 'node:test';
import assert from 'node:assert/strict';
import { headOf, shellOf } from '../viewer/early-math.js';

const json = {
  asset: { version: '2.0' }, extensionsUsed: ['EXT_meshopt_compression', 'EXT_mesh_gpu_instancing', 'EXT_texture_webp'], extensionsRequired: ['EXT_meshopt_compression'],
  accessors: [{ componentType: 5126, type: 'VEC3', count: 900, bufferView: 0 }, { componentType: 5120, type: 'VEC3', count: 900, normalized: true, bufferView: 1 }, { componentType: 5123, type: 'SCALAR', count: 2700, bufferView: 2 }, { componentType: 5126, type: 'VEC3', count: 40, bufferView: 3 }],
  materials: [{ name: 'brick' }, { name: 'grass', pbrMetallicRoughness: { baseColorTexture: { index: 1 } } }], textures: [{ source: 0 }, { extensions: { EXT_texture_webp: { source: 3 } }, sampler: 0 }], samplers: [{}], images: [{ uri: 'a.png' }],
  meshes: [{ name: 'wall', primitives: [{ attributes: { POSITION: 0, NORMAL: 1 }, indices: 2, material: 0 }] }, { name: 'lawn', primitives: [{ attributes: { NORMAL: 1, POSITION: 0 }, material: 1 }] }],
  nodes: [{ name: 'a', mesh: 0, scale: [2, 2, 2], translation: [1, 2, 3] }, { name: 'b', mesh: 0 }, { mesh: 1 }, { mesh: 1, extensions: { EXT_mesh_gpu_instancing: { attributes: { TRANSLATION: 3 } } } }, { name: 'empty' }],
};

test('one tiny mesh for each kind of thing, with nothing that waits for the rest of the file', () => {
  const s = shellOf(json);
  assert.deepEqual(s.nodes.map(n => n.name), ['a', 'lawn', 'lawn'], 'the second wall is the same kind'); assert.deepEqual(s.nodes[0].scale, [2, 2, 2]);
  assert.ok(s.accessors.every(a => a.bufferView === undefined && a.count <= 3)); assert.equal(s.accessors[s.meshes[0].primitives[0].attributes.NORMAL].normalized, true);
  assert.equal(s.accessors[s.nodes[2].extensions.EXT_mesh_gpu_instancing.attributes.TRANSLATION].count, 1);
  assert.deepEqual(s.textures, [{ source: 0 }, { source: 0, sampler: 0 }]); assert.match(s.images[0].uri, /^data:/); assert.deepEqual(s.extensionsRequired, []);
  assert.equal(shellOf({ asset: {}, nodes: [] }), null);
});

test('a shape at a lit room is a kind of its own, and so is one too large for a page', () => {
  const a = { componentType: 5122, type: 'VEC3', normalized: true, count: 3, min: [-32767, 0, 0], max: [32767, 32767, 32767] }, j = { asset: {}, materials: [{}], accessors: [a, { ...a, count: 70000 }], meshes: [{ primitives: [{ attributes: { POSITION: 0 }, material: 0 }] }, { primitives: [{ attributes: { POSITION: 1 }, material: 0 }] }],
    nodes: [{ mesh: 0 }, { mesh: 0, scale: [4, 4, 4], translation: [100, 0, 0] }, { mesh: 0, translation: [50, 0, 0] }, { mesh: 1 }] };
  const asked = [], s = shellOf(j, { atRoom: (min, max) => { asked.push([min, max]); return max[0] > 100; }, most: 65535 });
  assert.deepEqual(asked[1], [[96, 0, 0], [104, 4, 4]]); assert.deepEqual(s.nodes.map(n => [n.translation?.[0], !!n.extras?.alone]), [[undefined, false], [100, false], [undefined, true]]); assert.deepEqual(s.accessors[0].min, a.min);
});

test('the head is found in pieces of any length, once, and a file of another kind is left alone', () => {
  const text = new TextEncoder().encode(JSON.stringify(json)), file = new Uint8Array(20 + text.length + 50), v = new DataView(file.buffer);
  v.setUint32(0, 0x46546c67, true); v.setUint32(12, text.length, true); v.setUint32(16, 0x4e4f534a, true); file.set(text, 20);
  for (const step of [1, 7, 19, 20, 21, 500, 1e6]) { const seen = []; const add = headOf(j => seen.push(j)); for (let i = 0; i < file.length; i += step) add(file.subarray(i, i + step)); assert.deepEqual(seen, [json]); }
  const add = headOf(() => assert.fail()); add(new Uint8Array(64)); add(new Uint8Array(64));
});

test('a picture that a plugin reads itself keeps its address, and every other one is a dot', () => {
  const j = structuredClone(json); j.materials.push({ name: 'x_sign_words', pbrMetallicRoughness: { baseColorTexture: { index: 2 } } }); j.textures.push({ source: 1 }); j.images.push({ uri: 'tex/words.png' });
  const s = shellOf(j, { keeps: name => /sign_words$/.test(name) });
  assert.deepEqual(s.images.map(i => i.uri.slice(0, 13)), ['data:image/pn', 'tex/words.png']); assert.deepEqual(s.textures.map(t => t.source), [0, 0, 1]);
});

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { WIDE, halved, pieceOf, sizeOf, splitLand } from '../tools/web-export/landsplit.mjs';
import { SMALL, bigEnough, drawnAs, isWideAndLow } from '../viewer/land-math.js';
import { codec, land, open, triangles } from './land-file.mjs'; // it registers the hook for three

const THREE = await import('../vendor/three.module.js');
const { coverSkirt } = await import('../viewer/scenery.js');

// land_split.mjs (site.sh): the meshes that reach over the whole land round the campus are cut into pieces, so what lies
// behind the visitor is not drawn. Nothing else may change.

test('triangles are halved where they lie, and no piece holds more than the limit', () => {
  // 300 small triangles in a row along x, in a mixed order
  const at = Array.from({ length: 300 }, (_, i) => (i * 7) % 300), corners = at.flatMap(x => [x, 0, x + 1, 0, x, 1]), parts = halved(corners, 100);
  assert.deepEqual(parts.map(p => p.length), [100, 100, 100], 'as few as the limit allows, all of one size');
  assert.deepEqual(parts.flatMap(p => [...p]).sort((a, b) => a - b), at.map((_, i) => i), 'each triangle once');
  for (const [i, p] of parts.entries()) assert.ok([...p].every(t => at[t] >= i * 100 && at[t] < i * 100 + 100), 'a piece lies together');
  for (const p of parts) assert.deepEqual([...p], [...p].sort((a, b) => a - b), 'in their old order');
});

test('a piece has its own vertices, numbered in the order of use', () => {
  const { from, index } = pieceOf([9, 4, 7, 7, 4, 2, 0, 1, 2], [0, 1]);
  assert.deepEqual([[...from], [...index]], [[9, 4, 7, 2], [0, 1, 2, 2, 1, 3]]);
  assert.equal(index.constructor, Uint16Array);
});

test('the size of a mesh is the one the viewer\'s loader measures', async () => {
  const file = land([['Skirt', 8, 4000]]), [o] = await open(file), { min, max } = file.json.accessors[file.json.meshes[0].primitives[0].attributes.POSITION];
  const { radius, rise } = sizeOf(min.map(v => v / 32767), max.map(v => v / 32767), o.matrixWorld.elements), box = o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld);
  assert.ok(Math.abs(radius - o.geometry.boundingSphere.clone().applyMatrix4(o.matrixWorld).radius) < 0.01);
  assert.ok(Math.abs(rise - (box.max.y - box.min.y)) < 0.01);
});

test('the wide meshes come in pieces: the same triangles, byte for byte, and each piece tells of the whole', async () => {
  const file = land([['Skirt', 60, 4000], ['Lawn', 60, 50], ['Road', 8, 900]]), cut = splitLand(file.json, file.bin, 1000, codec);
  const was = await open(file), now = await open(cut);
  assert.deepEqual([cut.meshes, cut.pieces], [1, 8]);
  assert.deepEqual(triangles(now), triangles(was), 'nothing missing, nothing twice, no corner moved: so no crack either');
  const pieces = now.filter(o => o.userData.land);
  assert.equal(pieces.length, 8); assert.equal(now.length, 10, 'a small mesh and a light one stay whole');
  for (const o of pieces) {
    assert.match(o.name, /^Skirt/); assert.equal(o.material, pieces[0].material); assert.equal(o.userData.kept, 1); assert.equal(o.geometry.userData.from, 'Skirt');
    assert.ok(o.geometry.index.count <= 3000 && o.geometry.index.array instanceof Uint16Array);
    assert.ok(Math.abs(o.userData.land - was[0].geometry.boundingSphere.clone().applyMatrix4(was[0].matrixWorld).radius) < 0.01);
    const own = new THREE.Box3().setFromBufferAttribute(o.geometry.attributes.position);
    assert.ok(own.min.distanceTo(o.geometry.boundingBox.min) < 1e-6 && own.max.distanceTo(o.geometry.boundingBox.max) < 1e-6, 'its box is its own, so it leaves the view');
  }
  assert.ok(Math.max(...pieces.map(o => o.geometry.boundingSphere.clone().applyMatrix4(o.matrixWorld).radius)) < 0.6 * pieces[0].userData.land);
  assert.equal(file.json.nodes.length, 3, 'what came in is not changed');
});

test('what must stay whole does: instances, a mesh two nodes use, shared data; and a file without wide meshes is left alone', () => {
  const cut = (json, bin) => splitLand(json, bin, 1000, codec);
  const inst = land([['Trees', 60, 4000]], { node: { extensions: { EXT_mesh_gpu_instancing: { attributes: {} } } } }); assert.equal(cut(inst.json, inst.bin), null);
  const twice = land([['Hill', 60, 4000]]); twice.json.scenes[0].nodes.push(twice.json.nodes.push({ ...twice.json.nodes[0], name: 'again' }) - 1); assert.equal(cut(twice.json, twice.bin), null);
  const shared = land([['Hill', 60, 4000]]); shared.json.meshes.push({ name: 'other', primitives: [{ attributes: { POSITION: shared.json.meshes[0].primitives[0].attributes.POSITION } }] }); assert.equal(cut(shared.json, shared.bin), null);
  const small = land([['Lawn', 60, 50]]); assert.equal(cut(small.json, small.bin), null);
});

test('a mesh of several materials: the wide parts leave it, the others stay together in it', async () => {
  const file = land([['Terrain', 60, 4000], ['Verge', 4, 4000]]); // one node with both
  file.json.meshes[0].primitives.push(file.json.meshes[1].primitives[0]); file.json.scenes[0].nodes = [0]; file.json.meshes.pop(); file.json.nodes.pop();
  const cut = splitLand(file.json, file.bin, 1000, codec), was = await open(file), now = await open(cut);
  assert.deepEqual(triangles(now), triangles(was)); assert.equal(now.filter(o => o.userData.land).length, 8); assert.equal(now.length, 9);
});

test('the viewer draws a piece as the whole was drawn: never hidden for its size, a shadow only when the whole cast one', () => {
  assert.equal(SMALL, WIDE);
  assert.deepEqual(drawnAs(60), { culled: true, casts: true }, 'a bench or a house');
  assert.deepEqual(drawnAs(60, { land: 2800 }), { culled: false, casts: false }, 'a piece of the skirt');
  assert.deepEqual(drawnAs(60, { land: 352 }), { culled: false, casts: true }, 'a piece of the campus terrain, which casts');
  assert.deepEqual(drawnAs(2, { level: 2 }), { culled: false, casts: true }, 'the doors of a square in a lighter level');
  assert.deepEqual([drawnAs(120), drawnAs(400), drawnAs(401)], [{ culled: false, casts: true }, { culled: false, casts: true }, { culled: false, casts: false }]);
});

test('and a ray for the wide surfaces takes a piece as it took the whole', () => {
  const flat = (x, y, z) => ({ x, y, z });
  assert.ok(isWideAndLow(flat(40, 3, 9)) && !isWideAndLow(flat(9, 3, 9)) && !isWideAndLow(flat(40, 150, 9)));
  assert.ok(isWideAndLow(flat(9, 3, 9), { land: 250, rise: 60 }), 'a narrow piece of a lawn');
  assert.ok(!isWideAndLow(flat(900, 40, 900), { land: 16000, rise: 225 }), 'a flat piece of the far hills');
});

test('all pieces of the skirt share one material', () => {
  const root = new THREE.Group(), mesh = name => { const o = new THREE.Mesh(new THREE.BufferGeometry(), 'its own'); o.name = name; root.add(o); return o; };
  const pieces = ['Context_skirt', 'Context_skirt_1', 'Context_skirt_2'].map(mesh), other = mesh('Road'); let made = 0;
  coverSkirt(root, () => ({ made: ++made }));
  assert.equal(made, 1); assert.ok(pieces.every(o => o.material === pieces[0].material)); assert.equal(other.material, 'its own');
});

test('look.js and world.js ask these rules, and the site build cuts after the last step that reads the files whole', () => {
  const read = f => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');
  assert.match(read('look.js'), /drawnAs\(bs\.radius, o\.userData\)/);
  assert.match(read('viewer/world.js'), /isWideAndLow\(box\.getSize\(_ms\), o\.userData\)/);
  const site = read('tools/web-export/site.sh'), at = step => { const i = site.search(new RegExp(`^ *(\\[.*&& )?node ${step}\\.mjs`, 'm')); assert.ok(i > 0, step); return i; };
  for (const before of ['start_cut', 'skirt_lite', 'terrain_lite', 'town_lite', 'ground_far', 'plain_lite']) assert.ok(at(before) < at('land_split'), before);
  // the trees leave the land's own files before their light versions are made, or a phone loads meshes that the viewer throws away
  const out = site.indexOf('| xargs -0 -n 1 -P "$(nproc)" node trees_out.mjs'); assert.ok(out > 0 && out < at('skirt_lite') && out < at('terrain_lite') && out < at('ground_far'), 'trees_out');
  assert.match(site.slice(site.lastIndexOf('\n', out), out), /\(n_\)\?context/);
  for (const after of ['share_tex', 'share_geo']) assert.ok(site.lastIndexOf(`node ${after}.mjs "$S" |`) > at('land_split'), after);
});

test('a mesh is hidden by its radius, one of Bloomfield by how wide a pixel is there', () => {
  const view = { zoom: 1, share: 0.008, sharp: 1000 }; // from 1,000 m a pixel is 1 m wide
  assert.equal(bigEnough({ r: 7 }, 1000, view), false); assert.equal(bigEnough({ r: 9 }, 1000, view), true); assert.equal(bigEnough({ r: 7 }, 1000, { ...view, zoom: 2 }), true, 'a long lens');
  assert.equal(bigEnough({ r: 90, gone: 0.5 }, 1000, view), false, 'the kerbs of a whole square'); assert.equal(bigEnough({ r: 90, gone: 0.5 }, 499, view), true); assert.equal(bigEnough({ r: 7, gone: 2 }, 1000, view), true, 'a small flat roof');
});

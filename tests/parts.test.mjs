import { test } from 'node:test';
import assert from 'node:assert/strict';
import { THREE } from './world-rig.mjs';
import { NO_WAY } from '../viewer/walk-math.js';
const { canBePart, evenScale, createParts } = await import('../viewer/parts.js');

// ---- a chip that only remembers: the buffers' bytes, and what each draw takes from them ----
function chip({ many = true } = {}) {
  const T = ['ARRAY_BUFFER', 'ELEMENT_ARRAY_BUFFER', 'COPY_WRITE_BUFFER', 'STATIC_DRAW', 'FLOAT', 'BYTE', 'UNSIGNED_BYTE', 'UNSIGNED_SHORT', 'TRIANGLES', 'VERTEX_ARRAY_BINDING'], gl = Object.fromEntries(T.map((k, i) => [k, i + 1])), bound = {}, draws = [];
  const bytes = a => (ArrayBuffer.isView(a) ? new Uint8Array(a.buffer, a.byteOffset, a.byteLength) : new Uint8Array(a));
  const all = new Set();
  Object.assign(gl, {
    draws, all, createBuffer: () => { const b = { data: null, target: 0 }; all.add(b); return b; }, deleteBuffer: b => all.delete(b), getParameter: () => null, bindVertexArray() {}, isContextLost: () => gl.lost === true,
    bindBuffer(t, b) { // WebGL: a buffer first bound for corners is never bound for points, and the other way round
      if (b && t !== gl.COPY_WRITE_BUFFER) { assert.ok(!b.target || b.target === t, 'a buffer changes what it is for'); b.target = t; } else if (b) assert.ok(b.target, 'a buffer is written before it has a use');
      bound[t] = b;
    },
    bufferData(t, n) { bound[t].data = new Uint8Array(n); }, bufferSubData(t, at, a) { bound[t].data.set(bytes(a), at); },
    drawElements(m, n, t, at) { draws.push([at / 2, n]); }, getExtension: k => (many && k === 'WEBGL_multi_draw' ? { multiDrawElementsWEBGL(m, count, ci, t, at, ai, n) { for (let i = 0; i < n; i++) draws.push([at[ai + i] / 2, count[ci + i]]); } } : null),
  });
  return gl;
}
const setup = opts => { const gl = chip(opts), scene = new THREE.Scene(), renderer = { getContext: () => gl, setOpaqueSort(f) { this.sort = f; }, info: { render: { calls: 0, triangles: 0 } } }; return { gl, scene, renderer, parts: createParts(renderer, scene) }; };
/** A triangle at (x, y, z), 1 m wide. */
function mesh(x, y, z, look = {}, name = 'wall') {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([x, y, z, x + 1, y, z, x, y + 1, z]), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array([0, 0, 127, 0, 0, 127, 0, 0, 127]), 3, true)); g.setIndex([0, 1, 2]);
  const o = new THREE.Mesh(g, new THREE.MeshStandardMaterial(look)); o.name = name; o.castShadow = o.receiveShadow = true; o.updateMatrixWorld(); return o;
}
const tile = (scene, parts, ...meshes) => { const root = new THREE.Group(); root.add(...meshes); parts.plan(root); for (const o of meshes) parts.put(o); scene.add(root); return root; };
const camera = () => { const c = new THREE.PerspectiveCamera(60, 1, 0.1, 1000); c.position.set(0, 0, 10); c.updateMatrixWorld(); return c; };
/** What a picture draws of the pages: for each the corners it takes, as places on the campus with their colour. */
function draw({ gl, scene, renderer, parts }, cam = camera()) {
  scene.onBeforeRender(renderer, scene, cam); const out = [];
  for (const page of parts.home.children) {
    if (!page.visible) continue; gl.draws.length = 0; page.onBeforeRender(); const { start, count } = page.geometry.drawRange; gl.draws.push([start, count]); page.onAfterRender();
    const { position, part } = page.geometry.attributes, f = new DataView(position.data.buffer.data.buffer), idx = new Uint16Array(page.geometry.index.buffer.data.buffer);
    for (const [from, n] of gl.draws) for (let i = from; i < from + n; i++) { const at = idx[i] * position.data.stride * 4; out.push([0, 4, 8].map(k => f.getFloat32(at + k, true)).concat(f.getUint8(at + part.offset)).join(' ')); }
  }
  return out.sort();
}

test('two walls of another colour are one page and one draw, each point where it stands and with its own colour', () => {
  const s = setup(), root = tile(s.scene, s.parts, mesh(0, 0, 0, { color: '#ff0000', roughness: 0.4 }), mesh(3, 0, 0, { color: '#00ff00', roughness: 0.9 }));
  assert.deepEqual([s.parts.stats.kinds, s.parts.stats.pages, s.parts.stats.parts], [1, 1, 2]);
  assert.deepEqual(draw(s), ['0 0 0 0', '0 1 0 0', '1 0 0 0', '3 0 0 1', '3 1 0 1', '4 0 0 1']); assert.equal(s.gl.draws.length, 1, 'parts that lie side by side are one run');
  assert.ok(root.children.every(o => !o.layers.test(new THREE.Layers())), 'a camera sees the mesh of a part'); assert.ok(root.children.every(o => o.layers.mask === 1));
});

test('the table of a page holds colour, roughness and share of metal as they are, to the last bit', () => {
  const s = setup(), a = mesh(0, 0, 0, { color: '#c86432', roughness: 0.37, metalness: 0.81 }); tile(s.scene, s.parts, a);
  const [{ pages: [{ table: { tones: { image: { data } } } }] }] = s.parts.kinds.values(), { r, g, b } = a.material.color; assert.deepEqual([...data.slice(0, 4), data[1024]], [r, g, b, 0.37, 0.81].map(Math.fround));
});

test("the way of a walk's joints lies in the table: each point names it with its colour, and takes no bytes for it", () => {
  const s = setup(), o = mesh(0, 0, 0), ways = [0, 65535 / 4, 65000].map(Math.round), between = Uint16Array.from({ length: 2 * o.geometry.attributes.position.count }, (_, i) => (i % 2 ? ways[(i >> 1) % 3] : 7)); o.geometry.setAttribute('_way', new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(between, 2), 1, 1, true)); // other numbers lie between
  tile(s.scene, s.parts, o, mesh(3, 0, 0)); assert.equal(s.parts.stats.kinds, 1); const [{ layout, pages: [{ table: { tone, tones: { image: { data } } }, parts: [one, two] }] }] = s.parts.kinds.values();
  assert.equal(layout.size, 16); assert.equal(tone.size, 4); assert.deepEqual(one.tones.map(i => data[1024 + i * 4 + 1]), ways.map(w => Math.fround(w / 65535))); assert.deepEqual(two.tones.map(i => data[1024 + i * 4 + 1]), [NO_WAY]);
});

test('walks, kerbs and plain concrete lie in one page, and the table tells them apart', () => {
  const s = setup(), [walk, kerb, wall] = [0, 3, 6].map(x => mesh(x, 0, 0)); walk.geometry.setAttribute('_way', new THREE.BufferAttribute(new Uint16Array([0, 0, Math.round(65535 * 200 / 360)]), 1, true));
  for (const [o, pave] of [[walk, [2, 2.5, 0.25]], [kerb, [0, 0, -0.5]], [wall, [0, 0, 0]]]) { o.material.userData.pave = pave; o.material.onBeforeCompile = sh => { sh.uniforms.tpPave = { value: new THREE.Vector3(...pave) }; }; o.material.customProgramCacheKey = () => 'pave'; }
  tile(s.scene, s.parts, walk, kerb, wall); assert.equal(s.parts.stats.kinds, 1); assert.equal(s.parts.stats.pages, 1);
  const [{ pages: [{ table: { tones: { image: { data } } }, parts }] }] = s.parts.kinds.values(), numbers = parts.map(({ tones }) => tones.map(i => [...data.slice(1024 + i * 4 + 2, 1024 + i * 4 + 4)]));
  assert.deepEqual(numbers, [[[2, 0.25], [2.5, 0.25]], [[0, -0.5]], [[0, 0]]]);
});

test('what differs in more than the numbers of the table goes to another page', () => {
  const s = setup(); tile(s.scene, s.parts, mesh(0, 0, 0), mesh(1, 0, 0, { metalness: 0.5 }), mesh(2, 0, 0, { side: THREE.DoubleSide }), mesh(3, 0, 0, { emissive: '#ffffff' }), mesh(4, 0, 0, { color: '#123456' }));
  assert.equal(s.parts.stats.kinds, 3); assert.equal(s.parts.stats.pages, 3);
});

test('a number that a shader hook reads for good parts two kinds; one that all read at every draw does not', () => {
  const s = setup(), all = { value: 1 }, hooked = (x, own) => { const o = mesh(x, 0, 0); o.material.onBeforeCompile = sh => { sh.uniforms.all = all; sh.uniforms.own = { value: own }; }; o.material.customProgramCacheKey = () => 'hook'; return o; };
  tile(s.scene, s.parts, hooked(0, 1), hooked(1, 1), hooked(2, 2)); assert.equal(s.parts.stats.kinds, 2);
  const fixed = mesh(5, 0, 0); fixed.material.onBeforeCompile = sh => { sh.uniforms.all = { value: 1 }; sh.uniforms.own = { value: 1 }; }; fixed.material.customProgramCacheKey = () => 'hook';
  tile(s.scene, s.parts, fixed); assert.equal(s.parts.stats.kinds, 3, 'the same number today, but one of them can change');
});

test('only what stands and what the camera meets is drawn, in one more call for all the other runs', () => {
  const s = setup(), all = [0, 1, 2, 3, 4].map(x => mesh(x, 0, 0)), root = tile(s.scene, s.parts, ...all, mesh(5000, 0, 0));
  assert.equal(draw(s).length, 15); assert.equal(s.renderer.info.render.calls, 0);
  all[1].visible = false; all[3].layers.set(2); assert.equal(draw(s).length, 9); assert.deepEqual(s.renderer.info.render, { calls: 1, triangles: 2 });
  root.visible = false; assert.equal(draw(s).length, 0); assert.equal(s.parts.home.children[0].visible, false); root.visible = true;
  s.scene.remove(root); assert.equal(draw(s).length, 0, 'a tile that is not in the scene is drawn');
});

test('without the extension for many draws each run is a draw', () => {
  const s = setup({ many: false }), all = [0, 1, 2].map(x => mesh(x, 0, 0)); tile(s.scene, s.parts, ...all); all[1].visible = false; assert.equal(draw(s).length, 6); assert.equal(s.renderer.info.render.calls, 1);
});

test('the light lists what casts a shadow, seen by the camera or not', () => {
  const s = setup(), far = mesh(60, 0, 0), flat = mesh(1, 0, 0); flat.castShadow = false; tile(s.scene, s.parts, mesh(0, 0, 0), flat, far);
  const sun = new THREE.OrthographicCamera(-100, 100, 100, -100, 0, 100); sun.position.z = 50; sun.updateMatrixWorld(); const f = new THREE.Frustum().setFromProjectionMatrix(sun.projectionMatrix.clone().multiply(sun.matrixWorldInverse)), [page] = s.parts.home.children;
  assert.equal(draw(s).length, 6); s.parts.forShadow(f); s.gl.draws.length = 0; page.onBeforeShadow(); s.gl.draws.push([page.geometry.drawRange.start, page.geometry.drawRange.count]); page.onAfterShadow();
  assert.equal(s.gl.draws.reduce((n, d) => n + d[1], 0), 6, 'the wall in view and the one far off, not the one that casts none'); assert.equal(draw(s).length, 6, 'the picture draws its own list again');
});

test('a tile that goes gives back its room and its pages, and its meshes are what they were', () => {
  const s = setup(), a = tile(s.scene, s.parts, mesh(0, 0, 0), mesh(1, 0, 0)), b = tile(s.scene, s.parts, mesh(2, 0, 0)), [page] = s.parts.home.children;
  s.parts.release(a); assert.deepEqual(draw(s), ['2 0 0 0', '2 1 0 0', '3 0 0 0']); assert.ok(a.children[0].layers.test(new THREE.Layers()));
  tile(s.scene, s.parts, mesh(7, 0, 0)); assert.equal(s.parts.home.children[0], page); assert.equal(s.parts.stats.points, 6);
  s.parts.clear(); assert.deepEqual([s.parts.stats.pages, s.parts.stats.kinds, s.parts.home.children.length, s.gl.all.size], [0, 0, 0, 0]); assert.ok(b.children.every(o => !o.userData.part));
});

test('a tile that nobody waits for any more leaves nothing behind', () => {
  const s = setup(), root = new THREE.Group(); root.add(mesh(0, 0, 0)); s.parts.plan(root); assert.equal(s.parts.stats.kinds, 1); s.parts.release(root); assert.equal(s.parts.stats.kinds, 0);
});

test('another material moves a part to the pages of its new kind, or makes it a mesh of its own again', () => {
  const s = setup(), a = mesh(0, 0, 0), b = mesh(1, 0, 0), c = mesh(2, 0, 0), root = tile(s.scene, s.parts, a, b, c);
  a.material = new THREE.MeshStandardMaterial({ side: THREE.BackSide }); b.material = new THREE.MeshStandardMaterial({ transparent: true, opacity: 0.4 }); s.parts.again(root);
  assert.equal(s.parts.stats.pages, 2); assert.equal(draw(s).length, 6); assert.equal(b.userData.part, undefined); assert.ok(b.layers.test(new THREE.Layers())); s.parts.release(root); assert.equal(s.gl.all.size, 0);
});

test('after a lost context every page has its bytes again', () => {
  const s = setup(); tile(s.scene, s.parts, mesh(0, 0, 0), mesh(1, 0, 0)); const was = draw(s); for (const b of s.gl.all) b.data = null; s.parts.restore(); assert.deepEqual(draw(s), was);
});

test('pages of the campus leave the chip and come back with their bytes; one that it shares with another place stays', () => {
  const s = setup(), root = tile(s.scene, s.parts, mesh(0, 0, 0), mesh(1, 0, 0)), other = tile(s.scene, s.parts, mesh(2, 0, 0, { side: THREE.DoubleSide })), was = draw(s), buffers = s.gl.all.size, run = list => { for (const w of list) { assert.ok(w.bytes > 0); w.run(); } };
  run(s.parts.stow([root])); assert.equal(s.gl.all.size, buffers - 2); s.gl.all.forEach(b => { b.data = null; }); s.parts.restore(); assert.equal(s.gl.all.size, buffers, 'a lost context brings new buffers for what is shown alone: two more in this list');
  const late = tile(s.scene, s.parts, mesh(3, 0, 0)); run(s.parts.unstow()); assert.deepEqual(s.parts.unstow(), []); s.parts.release(late); assert.deepEqual(draw(s), was, 'and what came meanwhile stood in a page of its own');
  const shared = tile(s.scene, s.parts, mesh(4, 0, 0, { side: THREE.DoubleSide })); assert.equal(s.parts.stow([shared]).length, 0); assert.ok(other);
  const waits = s.parts.stow([root]); assert.equal(waits.length, 1); tile(s.scene, s.parts, mesh(5, 0, 0)); const now = s.gl.all.size; run(waits); assert.equal(s.gl.all.size, now, 'a part of another place came into the page while it stood in line: it stays');
});

test('a page on its way back: a lost context brings it at once, and one that leaves again half way comes back whole', () => {
  const s = setup(), root = tile(s.scene, s.parts, ...Array.from({ length: 3000 }, (_, i) => mesh(i % 20, i / 300, 0))), was = draw(s), buffers = s.gl.all.size, run = list => list.forEach(w => w.run());
  run(s.parts.stow([root])); const some = s.parts.unstow(); assert.ok(some.length > 3, `${some.length} pieces`); run(some.slice(0, 2)); for (const b of s.gl.all) b.data = null; s.parts.restore(); run(some.slice(2)); assert.deepEqual(draw(s), was);
  run(s.parts.stow([root])); s.gl.lost = true; run(s.parts.unstow()); s.gl.lost = false; s.parts.restore(); assert.deepEqual(draw(s), was, 'all of the way back while the context was lost');
  run(s.parts.stow([root])); run(s.parts.unstow().slice(0, 2)); run(s.parts.stow([root])); assert.equal(s.gl.all.size, buffers, 'two are left here of the context that was lost, and the page has none'); run(s.parts.unstow()); assert.deepEqual(draw(s), was);
  run(s.parts.stow([root])); const old = s.parts.unstow(); run(old.slice(0, 2)); run(s.parts.stow([root])); const again = s.parts.unstow(); run(old.slice(2, 3)); run(again.slice(0, 2)); run(old.slice(3)); run(again.slice(2)); assert.deepEqual(draw(s), was, 'pieces of the way back that was given up come late and write nothing');
});

test('a level that stands in whole numbers under a scale and a place lies where it stood', () => {
  const s = setup(), o = mesh(0, 0, 0); o.geometry.setAttribute('position', new THREE.BufferAttribute(new Int16Array([0, 0, 0, 32767, 0, 0, 0, 32767, 0]), 3, true)); o.geometry.boundingSphere = null; o.position.set(10, 0, 0); o.scale.setScalar(4); o.updateMatrixWorld();
  tile(s.scene, s.parts, o); const cam = camera(); cam.position.x = 10; cam.updateMatrixWorld(); assert.deepEqual(draw(s, cam), ['10 0 0 0', '10 4 0 0', '14 0 0 0']);
});

test('what moves, what is seen through and what is drawn in a way of its own stays a mesh', () => {
  const as = f => { const o = mesh(0, 0, 0); f(o); o.updateMatrixWorld(true); return canBePart(o); };
  assert.ok(as(() => {}));
  for (const f of [o => { o.name = 'DOOR_a'; }, o => { o.material.transparent = true; }, o => { o.material.map = new THREE.Texture(); }, o => { o.material.emissiveMap = new THREE.Texture(); }, o => { o.material.userData.sway = true; }, o => { o.material.userData.lampDay = 0; }, o => { o.renderOrder = 1; }, o => { o.onBeforeRender = () => {}; }, o => { o.rotation.y = 1; }, o => { o.scale.x = 2; }, o => { o.scale.x = -1; },
    o => { o.material = [o.material]; }, o => { o.material.vertexColors = true; }, o => { o.geometry.deleteAttribute('normal'); }, o => { o.receiveShadow = false; }]) assert.ok(!as(f), String(f));
  assert.ok(evenScale(new THREE.Matrix4().makeScale(3, 3, 3)));
});

test('the colours of the points go over as the tile has them, in their own kind of number', () => {
  const s = setup(), list = [1, 2, 3, 65535, 5, 6, 7, 8, 9], o = mesh(0, 0, 0, { vertexColors: true }), p = mesh(1, 0, 0, { vertexColors: true }); o.geometry.setAttribute('color', new THREE.BufferAttribute(new Uint16Array(list), 3, true)); p.geometry.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(12), 4, true));
  tile(s.scene, s.parts, o, p); assert.equal(s.parts.stats.kinds, 2, 'three numbers of two bytes, four of one'); const { color } = s.parts.home.children[0].geometry.attributes, { buffer } = color.data.buffer.data;
  assert.deepEqual([0, 1, 2].flatMap(i => [...new Uint16Array(buffer, i * color.data.stride * 2 + color.offset * 2, 3)]), list); assert.ok(color.normalized);
});

test('the pass for the normals draws the pages of the picture again, whatever a shadow map made of them between; then each picture lists anew', () => {
  const k = setup(), a = mesh(0, 0, 0), b = mesh(3, 0, 0); tile(k.scene, k.parts, a, b); const cam = camera(), [page] = k.parts.home.children;
  assert.equal(draw(k, cam).length, 6); a.castShadow = b.castShadow = false;
  k.parts.forShadow(new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse))); assert.equal(page.visible, false, 'nothing for the light');
  k.gl.draws.length = 0; page.onBeforeRender(); page.onAfterRender(); assert.equal(page.geometry.drawRange.count, 6, 'the same parts, though the light saw none (again.js shows the page)');
  a.visible = false; assert.equal(draw(k, cam).length, 3);
});

test('a page out of the view is left alone whole, one that stands in it whole needs no look at each part, and a part that comes or goes changes both', () => {
  const k = setup(), near = mesh(0, 0, 0), beside = mesh(500, 0, 0); tile(k.scene, k.parts, near); const [here, there] = [['0 0 0 0', '0 1 0 0', '1 0 0 0'], ['500 0 0 0', '500 1 0 0', '501 0 0 0']]; assert.deepEqual(draw(k), here);
  const root = tile(k.scene, k.parts, beside); assert.deepEqual(draw(k), here, 'the one beside the view is not drawn');
  const cam = camera(); cam.position.x = 500; cam.updateMatrixWorld(); assert.deepEqual(draw(k, cam), there);
  k.parts.release(root); k.scene.remove(root); assert.deepEqual(draw(k, cam), []); assert.deepEqual(draw(k), here);
});

/** A wall of `n` triangles: too large for what is left of a small page. */
function wide(n, look, z = 0) {
  const o = mesh(0, 0, z, look), g = new THREE.BufferGeometry(), pos = new Float32Array(n * 9), nor = new Int8Array(n * 9); for (let i = 0; i < n * 3; i++) { pos[i * 3] = i % 3 === 1 ? 1 : 0; pos[i * 3 + 1] = i % 3 === 2 ? 1 : 0; pos[i * 3 + 2] = z; nor[i * 3 + 2] = 127; }
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3, true)); o.geometry = g; return o;
}

test('the pages of a kind wear one material with one table: three.js sets a material anew only where the next draw has another', () => {
  const k = setup(), a = tile(k.scene, k.parts, wide(600, { color: 0xff0000 })), b = tile(k.scene, k.parts, wide(600, { color: 0x00ff00 })); assert.equal(k.parts.stats.pages, 2);
  const [p, q] = k.parts.home.children; assert.equal(p.material, q.material); assert.notEqual(p.geometry, q.geometry); assert.deepEqual([...new Set(draw(k).map(c => c.split(' ')[3]))], ['0', '1'], 'each part keeps its own colour');
  let gone = 0; p.material.addEventListener('dispose', () => gone++); k.parts.release(a); assert.equal(gone, 0, 'the other page wears it still'); k.parts.release(b); assert.equal(gone, 1); assert.equal(k.parts.kinds.size, 0);
});

test('a kind with more colours than a table holds gets another table, and its material', () => {
  const k = setup(), all = Array.from({ length: 300 }, (_, i) => mesh(i, 0, 0, { color: i + 1 })), root = tile(k.scene, k.parts, ...all);
  assert.equal(k.parts.stats.pages, 2); assert.equal(new Set(k.parts.home.children.map(o => o.material)).size, 2); assert.equal(k.parts.stats.parts, 300);
  const more = tile(k.scene, k.parts, wide(600, { color: 300 })); assert.equal(new Set(k.parts.home.children.map(o => o.material)).size, 2, 'the third page wears the material whose table has its colour'); k.parts.release(root); k.parts.release(more); assert.equal(k.parts.home.children.length, 0);
});

test('close pages are drawn near to far; beyond 80 m those of one material come one after the other, where the nearest of them stands', () => {
  const k = setup(), both = { side: THREE.DoubleSide }; for (const [z, look] of [[-300, {}], [-200, both], [-100, {}], [-40, both], [-5, {}]]) tile(k.scene, k.parts, wide(600, look, z)); draw(k);
  const item = object => ({ object, material: object.material, z: 0, id: object.id, groupOrder: 0, renderOrder: 0 }), line = k.parts.home.children.map(item).sort(k.renderer.sort).map(i => Math.round(Math.sqrt(i.object.near)));
  assert.deepEqual(line, [15, 50, 110, 310, 210]);
});

test('pages of different materials are drawn near to far by the nearest middle of their parts in the view, before all else; the rest goes by its material, then near to far', () => {
  const k = setup(), far = mesh(0, 0, -300, { side: THREE.DoubleSide }), near = mesh(0, 0, -5), hidden = mesh(0, 0, 5, { side: THREE.DoubleSide }); hidden.visible = false; tile(k.scene, k.parts, far, hidden, near); draw(k);
  const item = (object, z = 0, id = object.id) => ({ object, material: object.material, z, id, groupOrder: 0, renderOrder: object.renderOrder }), page = p => item(k.parts.home.children.find(o => o.near === p));
  const [a, b] = [mesh(0, 0, 0), mesh(0, 0, 0)], sky = mesh(0, 0, 0); sky.renderOrder = 1; const deep = item(a, 0.9, 1), high = item(a, 0.2, 2), other = item(b, 0.1), nears = k.parts.home.children.map(o => o.near).sort((x, y) => x - y);
  assert.ok(nears[0] < 400 && nears[1] > 9e4, 'the hidden part near by does not count'); const line = [page(nears[0]), page(nears[1]), high, deep, other, item(sky)];
  assert.deepEqual([line[5], line[3], line[4], line[1], line[2], line[0]].sort(k.renderer.sort), line);
});

test('a picture that a material hands its shader counts by its name: it is not written out as text, which took 28 s of a start on a phone\'s settings', () => {
  const k = setup(), picture = () => Object.assign(new THREE.Texture(), { toJSON() { throw new Error('written out'); } }), one = picture(), other = picture();
  const with_ = map => { const o = mesh(0, 0, 0); o.material.onBeforeCompile = sh => { sh.uniforms.tCat = { value: map }; }; o.material.customProgramCacheKey = () => 'cat'; return o; };
  tile(k.scene, k.parts, with_(one), with_(one), with_(other)); assert.equal(k.parts.home.children.length, 2, 'a page for each picture');
});
test('points that a tile holds as whole numbers, among others and scaled, stand in the page where three.js would put them', () => {
  for (const [T, whole] of [[Int16Array, true], [Int16Array, false], [Uint16Array, true], [Float32Array, false]]) {
    const k = setup(), o = mesh(0, 0, 0), raw = T.from([0, 0, 0, 9, 1200, -400, 77, 9, -32768, 31000, 5, 9], x => (T === Uint16Array ? Math.abs(x) : x));
    o.geometry.setAttribute('position', new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(raw, 4), 3, 0, whole)); o.position.set(12.25, 130.5, -310.75); o.scale.setScalar(0.3); o.updateMatrixWorld();
    const at = new THREE.Vector3(), a = o.geometry.attributes.position, want = [0, 1, 2].map(i => at.fromBufferAttribute(a, i).applyMatrix4(o.matrixWorld).toArray(new Float32Array(3)));
    tile(k.scene, k.parts, o); const { position } = k.parts.home.children[0].geometry.attributes, f = new DataView(position.data.buffer.data.buffer);
    want.forEach((p, i) => p.forEach((x, q) => assert.ok(Math.abs(f.getFloat32(i * position.data.stride * 4 + q * 4, true) - x) < 1e-4 * Math.max(1, Math.abs(x) / 1000), `${T.name} ${i} ${q}`)));
  }
});

test('a hand of a tower clock stays a draw of its own: the page would show it at twelve for good', async () => {
  const s = setup(), { createClocks } = await import('../viewer/clocks.js'), hand = mesh(0, 0, 0, {}, 'CLOCK_tower_hour'), on = {}; hand.userData.clock = { id: 'tower', hand: 'hour', centre: [0, 0, 0], axis: [0, -1, 0] };
  const root = tile(s.scene, s.parts, hand, mesh(3, 0, 0)); createClocks({ on: (k, f) => { on[k] = f; }, time: { date: new Date('2026-12-28T15:00:00-05:00') }, invalidate() {} }); on.tile({ tile: { root } });
  assert.ok(Math.abs(hand.matrixWorld.elements[1]) > 0.9, 'three o\'clock: the hand is turned'); assert.ok(hand.layers.test(new THREE.Layers()), 'the camera does not see the hand'); assert.equal(s.parts.stats.parts, 1);
});

test('a door leaf of several materials stays its own draws: the loader makes it a group, and its meshes have other names', () => {
  const s = setup(), leaf = new THREE.Group(), frame = mesh(0, 0, 0, {}, 'SW_DOOR_lobby_A1'), pull = mesh(0, 1, 0, { metalness: 1 }, 'SW_DOOR_lobby_A1_1'); leaf.name = 'DOOR_lobby_A1'; leaf.add(frame, pull);
  const root = new THREE.Group(), wall = mesh(3, 0, 0); root.add(leaf, wall); s.scene.add(root); s.parts.plan(root); for (const o of [frame, pull, wall]) s.parts.put(o);
  assert.equal(s.parts.stats.parts, 1); for (const o of [frame, pull]) assert.ok(o.layers.test(new THREE.Layers()), `the camera does not see ${o.name}`);
});

test('instanced meshes stand together: the pass that draws the normals has one material for all, and three.js works its program out anew at each change between the two kinds', () => {
  const k = setup(), plain = [1, 3, 5].map(id => ({ object: mesh(0, 0, 0), id })), many = [2, 4, 6].map(id => ({ object: new THREE.InstancedMesh(plain[0].object.geometry, new THREE.MeshStandardMaterial(), 2), id }));
  const items = [plain[0], many[0], plain[1], many[1], plain[2], many[2]].map(({ object, id }) => ({ object, id, z: id, material: { id }, groupOrder: 0, renderOrder: 0 }));
  assert.deepEqual(items.sort(k.renderer.sort).map(i => i.id), [1, 3, 5, 2, 4, 6]);
});
test('a page of words on signs says so, and the soft shadows leave it out', () => {
  const { scene, parts } = setup(), o = mesh(0, 0, -5, { vertexColors: false }); o.geometry.setAttribute('uv', new THREE.BufferAttribute(new Uint16Array(6), 2, true)); o.material.userData.words = true; tile(scene, parts, o);
  const pages = []; scene.traverse(p => { if (p.userData.page) pages.push(p); });
  assert.equal(pages.length, 1); assert.ok(pages[0].material.userData.words); assert.ok(pages[0].geometry.getAttribute('uv'));
});

test('for its first draw ahead each page shows one corner, also outside the view, and then what it showed before', () => {
  const { gl, scene, parts } = setup(); tile(scene, parts, mesh(0, 0, 0), mesh(0, 0, 900)); // in front of the camera and behind it
  const own = scene.onBeforeRender, [page] = parts.pages; page.visible = false;
  parts.oneEach(() => { assert.equal(page.visible, true); scene.onBeforeRender(); page.onBeforeRender(); assert.equal(page.geometry.drawRange.count, 3); page.onAfterRender(); });
  assert.equal(page.visible, false); assert.equal(scene.onBeforeRender, own); assert.equal(gl.draws.length, 0, 'three.js draws it, and nothing comes after');
});

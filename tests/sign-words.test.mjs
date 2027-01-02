import { test } from 'node:test';
import assert from 'node:assert/strict';
import { THREE } from './world-rig.mjs';
const { wordsIn } = await import('../viewer/words.js'), { JOBS } = await import('../viewer/aside-jobs.js'), { canBePart } = await import('../viewer/parts.js');
const { shellOf } = await import('../viewer/early-math.js'), { retryWait } = await import('../viewer/fetching.js');
const { readTarget } = await import('../viewer/treecards.js'), { drawnAs } = await import('../viewer/land-math.js');

const file = image => ({ materials: [{ name: 'brick', pbrMetallicRoughness: { baseColorTexture: { index: 0 } } }, { name: 'sign_words', pbrMetallicRoughness: { baseColorTexture: { index: 1 } } }], textures: [{ source: 1 }, { extensions: { EXT_texture_webp: { source: 0 } } }], images: [image, { uri: 'brick.webp' }] });
function sign() {
  const g = new THREE.BufferGeometry(), put = (k, a, n, whole) => g.setAttribute(k, new THREE.BufferAttribute(a, n, whole));
  put('position', new Float32Array(12), 3); put('normal', new Int8Array(12), 3, true); put('color', new Uint16Array(16), 4, true); put('uv', new Uint16Array(8), 2, true); g.setIndex([0, 1, 2, 0, 2, 3]);
  const m = new THREE.MeshStandardMaterial({ name: 'sign_words', alphaTest: 0.5, vertexColors: true }); m.userData.cutout = true; return new THREE.Mesh(g, m);
}

test('the words of every file wear one sheet, which is asked for once', async t => {
  const asked = [], pixels = new Uint8ClampedArray([255, 255, 255, 0, 255, 255, 255, 200]), { fetch, createImageBitmap, OffscreenCanvas } = globalThis; t.after(() => Object.assign(globalThis, { fetch, createImageBitmap, OffscreenCanvas }));
  Object.assign(globalThis, { fetch: async url => { asked.push(url); return new Response(new Uint8Array(4)); }, createImageBitmap: async () => ({ width: 2, height: 1, close() {} }),
    OffscreenCanvas: class { getContext() { return { drawImage() {}, getImageData: () => ({ data: pixels }) }; } } });
  const one = file({ uri: 'tex/a.webp' }), two = file({ uri: '../main/tex/a.webp' }), scenes = [sign(), sign()].map(o => new THREE.Group().add(o));
  await wordsIn({ json: one, options: { path: './models/main/' } }).afterRoot({ scene: scenes[0] }); await wordsIn({ json: two, options: { path: './models/bloomfield/' } }).afterRoot({ scene: scenes[1] });
  assert.deepEqual(asked, ['./models/main/tex/a.webp']); assert.equal(one.materials[1].pbrMetallicRoughness.baseColorTexture, undefined, 'three.js does not load it again for each file'); assert.ok(one.materials[0].pbrMetallicRoughness.baseColorTexture);
  const [a, b] = scenes.map(s => { const o = s.children[0], sh = { uniforms: {}, vertexShader: '#include <common>\n#include <begin_vertex>', fragmentShader: '#include <common>\n#include <alphatest_fragment>' }; o.material.onBeforeCompile(sh); return { o, sh }; });
  assert.equal(a.sh.uniforms.wordSheet, b.sh.uniforms.wordSheet); const sheet = a.sh.uniforms.wordSheet.value; assert.deepEqual([...sheet.image.data], [0, 200]); assert.equal(sheet.format, THREE.RedFormat, 'one byte a pixel');
  assert.match(a.sh.fragmentShader, /wordSheet/); assert.doesNotMatch(a.sh.fragmentShader, /alphatest_fragment/);
  assert.deepEqual([a.o.material.alphaTest, a.o.userData.words, a.o.onBeforeRender], [0, true, readTarget], 'no leaf (look.js), and it reads what it is drawn into'); assert.equal(drawnAs(2, a.o.userData).casts, false);
  const newer = sign(); await wordsIn({ json: file({ uri: 'tex/b.webp' }), options: { path: './models/main/' } }).afterRoot({ scene: new THREE.Group().add(newer) });
  const sh = { uniforms: {}, vertexShader: '', fragmentShader: '' }; newer.material.onBeforeCompile(sh); assert.equal(asked.length, 2); assert.notEqual(sh.uniforms.wordSheet, a.sh.uniforms.wordSheet, 'a file of a newer site has its own sheet');
  a.o.receiveShadow = true; a.o.updateMatrixWorld(); assert.ok(canBePart(a.o), 'the words of all tiles are drawn together');
});
test('a sheet that fails is tried again without another file, and the page draws when it is here', async t => {
  const { fetch, createImageBitmap, OffscreenCanvas } = globalThis, { warn } = console; t.after(() => { Object.assign(globalThis, { fetch, createImageBitmap, OffscreenCanvas }); console.warn = warn; }); console.warn = () => {};
  t.mock.timers.enable({ apis: ['setTimeout'] }); let asks = 0, drawn = 0; const settled = async () => { for (let k = 0; k < 50; k++) await new Promise(r => setImmediate(r)); };
  Object.assign(globalThis, { fetch: async () => { if (++asks <= 2) throw new Error('no connection'); return new Response(new Uint8Array(4)); }, createImageBitmap: async () => ({ width: 1, height: 1, close() {} }),
    OffscreenCanvas: class { getContext() { return { drawImage() {}, getImageData: () => ({ data: new Uint8ClampedArray([0, 0, 0, 90]) }) }; } } });
  const { wordsIn: fresh } = await import('../viewer/words.js?fresh'), o = sign();
  await fresh({ json: file({ uri: 'tex/a.webp' }), options: { path: '' } }, () => drawn++).afterRoot({ scene: new THREE.Group().add(o) }); assert.deepEqual([asks, drawn], [1, 0], 'the file does not wait for the next try');
  const sh = { uniforms: {}, vertexShader: '', fragmentShader: '' }; o.material.onBeforeCompile(sh);
  t.mock.timers.tick(retryWait(1)); await settled(); assert.deepEqual([asks, drawn], [2, 0]); t.mock.timers.tick(retryWait(2)); await settled(); assert.deepEqual([asks, drawn], [3, 1]); assert.deepEqual([...sh.uniforms.wordSheet.value.image.data], [90]);
});
test('the stand-in that asks for the shaders early wears the same shader and asks for no sheet', async t => {
  const { fetch } = globalThis, asked = []; t.after(() => Object.assign(globalThis, { fetch })); globalThis.fetch = async url => { asked.push(url); throw new Error('none'); };
  const head = { ...file({ uri: 'tex/a.webp' }), nodes: [{ mesh: 0 }], meshes: [{ primitives: [{ attributes: { POSITION: 0 }, material: 1 }] }], accessors: [{ componentType: 5126, type: 'VEC3', count: 4 }] };
  const o = sign(), real = sign(); await wordsIn({ json: shellOf(head), options: { path: './models/main/' } }).afterRoot({ scene: new THREE.Group().add(o) });
  assert.deepEqual(asked, []); assert.equal(o.material.customProgramCacheKey(), `${real.material.customProgramCacheKey()}_words`);
});
test('a file with a sheet of its own, or without words, stays as it is', () => {
  const own = file({ bufferView: 0 }); wordsIn({ json: own, options: { path: '' } }); assert.ok(own.materials[1].pbrMetallicRoughness.baseColorTexture); assert.doesNotThrow(() => wordsIn({ json: {}, options: { path: '' } }));
});
test('the job beside the page gives the see-through of a picture and lets the picture go', t => {
  const { OffscreenCanvas } = globalThis; t.after(() => Object.assign(globalThis, { OffscreenCanvas })); let closed = 0;
  globalThis.OffscreenCanvas = class { getContext() { return { drawImage() {}, getImageData: () => ({ data: new Uint8ClampedArray([1, 2, 3, 4, 5, 6, 7, 8]) }) }; } };
  assert.deepEqual(JOBS.alpha({ image: { width: 2, height: 1, close() { closed++; } } }), { w: 2, h: 1, alpha: new Uint8Array([4, 8]) }); assert.equal(closed, 1);
});

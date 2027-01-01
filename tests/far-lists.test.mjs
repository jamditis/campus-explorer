// The lighter triangle lists of Bloomfield's squares in the viewer (viewer/far-lists.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
const THREE = await import('three'), { ERRORS, drawFar, freeLists, levelAt, readLists } = await import('../viewer/far-lists.js');
const list = (...a) => new THREE.BufferAttribute(new Uint16Array(a), 1);

test('a list is taken from where its error is under a pixel, the lightest of them', () => {
  assert.equal(levelAt(0, 1000), -1); ERRORS.forEach((e, k) => { assert.equal(levelAt(e * 1000, 1000), k - 1); assert.equal(levelAt(e * 1000 + 1, 1000), k); });
});

test('only the draw has the light list, after it the full one is back; the map from above is drawn with all', async () => {
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry()), root = new THREE.Group().add(mesh), g = mesh.geometry, full = g.index, light = list(0, 1, 2); g.userData = { far: [null, 7, -1], own: 1 };
  await readLists(root, { getDependency: async (kind, i) => { assert.deepEqual([kind, i], ['accessor', 7]); return light; } }); assert.equal(g.userData.own, 1); assert.equal(g.userData.far, undefined);
  const calls = []; mesh.onBeforeRender = () => calls.push('before'); mesh.onAfterRender = () => calls.push('after'); root.updateMatrixWorld(true); drawFar(root);
  const renderer = { getRenderTarget: () => null, getDrawingBufferSize: v => v.set(100, 1000) }, camera = new THREE.PerspectiveCamera(90), draw = (z, cam = camera) => { cam.position.z = z; mesh.onBeforeRender(renderer, null, cam, g); const used = g.index; mesh.onAfterRender(renderer, null, cam, g); assert.equal(g.index, full); return used; };
  const at = e => e * 500 + 1; // a right angle over 1000 pixels: 500 pixels to a metre at a metre
  assert.equal(draw(1), full); assert.equal(draw(at(ERRORS[0])), full, 'no list of its own at this level'); assert.equal(draw(at(ERRORS[1])), light); assert.equal(draw(at(ERRORS[2])).count, 0, 'nothing of it is left');
  assert.equal(draw(1e4, new THREE.OrthographicCamera()), full); assert.equal(calls.length, 10);
});

test('the lists leave the graphics card with their geometry', () => {
  const g = new THREE.BufferGeometry(), a = list(0), b = list(0); g.userData.lists = [a, null, b]; freeLists(g); assert.deepEqual(Object.values(g.attributes), [a, b]); freeLists(new THREE.BufferGeometry());
});

// The trees of a page through the season (trees.js), with the pictures' files served from the repository and no browser.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
let broken = true; // whether the picture of the trees without leaves fails to load
globalThis.fetch = async url => { const f = String(url).split('/').at(-1); if (broken && f === 'treecards-bare.webp') return new Response('', { status: 503 }); return new Response(readFileSync(new URL(url))); };
globalThis.createImageBitmap = async () => ({ width: 1, height: 1 }); globalThis.requestIdleCallback = () => 0; console.warn = () => {};
const THREE = await import('three'), { createTrees } = await import('../trees.js'), { seasonAt, dayOf, woodsOn, woodsBare } = await import('../viewer/season-math.js');
const wait = ms => new Promise(f => setTimeout(f, ms)), december = () => seasonAt(dayOf(12, 23)), until = async f => { for (let i = 0; i < 400 && !f(); i++) await wait(5); assert.ok(f()); };
function page() {
  const look = { woods: woodsOn(null), setWoods(w) { this.woods = w; }, warm: () => Promise.resolve(), arrive: async () => {} }, scene = new THREE.Scene(), renderer = { info: { render: { frame: 0 } }, domElement: { addEventListener() {} } };
  const trees = createTrees({ scene, camera: new THREE.PerspectiveCamera(), renderer, look }), far = () => scene.getObjectByName('far_trees'), cards = () => scene.getObjectByName('tree_impostors');
  trees.addFar(Float32Array.from([...Array(40)].flatMap((_, i) => [i * 20, 0, -30, 4, 9]))); // the town's trees: x, y, z, crown radius, height
  return { trees, look, cards, far, renderer, down: () => [...far().geometry.attributes.cardIn.array].filter((_, i) => i % 3 === 2).reduce((a, v) => a + v, 0) / 40 };
}

test('the far trees stand still: no picture walks them (viewer/still.js)', async () => {
  broken = false; const p = page(); await until(() => p.far()); const scene = p.far().parent.parent; scene.updateMatrix(); scene.matrixAutoUpdate = false; scene.updateMatrixWorld();
  let n = 0; p.far().updateMatrixWorld = () => { n++; }; scene.updateMatrixWorld(); assert.equal(n, 0);
});

test('without the picture of the bare trees a page in December still shows its trees, near and far in summer green, and they turn bare when the picture comes', async () => {
  broken = true; const p = page(); p.trees.setSeason(december()); await until(() => p.trees.cardsSettled && p.far());
  assert.equal(p.cards().visible, true, 'the trees stand'); assert.equal(p.down(), 0); assert.equal(woodsBare(p.look.woods), 0, 'the woods beyond with them'); assert.equal(p.trees.day, null, 'so the next step of the clock asks again');
  await p.trees.setSeason(december()); assert.equal(p.down(), 0); assert.equal(p.trees.day, null);
  broken = false; const frame = p.renderer.info.render.frame; await p.trees.setSeason(december()); assert.ok(p.down() > 0.6); assert.ok(woodsBare(p.look.woods) > 0.6); assert.equal(p.trees.day, dayOf(12, 23));
  assert.ok(p.renderer.info.render.frame > frame, 'their places are sent (treecards.js upload)'); assert.equal(p.far().geometry.attributes.cardIn.updateRanges.length, 1);
  await p.trees.setSeason(null); assert.equal(p.down(), 0); assert.equal(woodsBare(p.look.woods), 0); assert.equal(p.trees.day, null);
});
test('the cards get their shaders in the look of the day, and the first view waits until these are built', async () => {
  broken = false; const p = page(); let built; const asked = []; p.look.arrive = ([imp]) => { asked.push(imp.material); return new Promise(r => { built = r; }); };
  p.trees.setSeason(december()); await until(() => built); await wait(20); assert.equal(p.trees.cardsSettled, false); assert.equal(asked[0], p.cards().material, 'the bare look, not the one of summer before it');
  built(); await wait(0); assert.equal(p.trees.cardsSettled, true);
});
test('of several days asked for one after the other the last one stays', async () => {
  broken = false; const p = page(); await until(() => p.far()); p.trees.setSeason(december()); p.trees.setSeason(seasonAt(dayOf(6, 21))); await wait(40);
  assert.equal(p.down(), 0); assert.equal(p.trees.day, dayOf(6, 21)); assert.equal(woodsBare(p.look.woods), 0);
});
test('the trees are settled once they wear the day that was asked for, also when its picture does not come', async () => {
  broken = false; const p = page(); await until(() => p.trees.cardsSettled && p.far()); assert.equal(p.trees.settled, true, 'in summer');
  const worn = p.trees.setSeason(december()); assert.equal(p.trees.day, dayOf(12, 23), 'the day that was asked for'); assert.equal(p.trees.settled, false, 'and not worn yet'); assert.equal(p.down(), 0);
  await worn; assert.equal(p.trees.settled, true); assert.ok(p.down() > 0.6);
});

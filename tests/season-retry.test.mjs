// The second try for the picture of the trees without leaves (trees.js `missed`). One test, for a picture that is in stays in for the whole process (treecards.js loadBare).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
let broken = true; const timer = globalThis.setTimeout, later = []; // whether that picture fails to load; the second tries that wait, run by hand
globalThis.fetch = async url => { const f = String(url).split('/').at(-1); if (broken && f === 'treecards-bare.webp') return new Response('', { status: 503 }); return new Response(readFileSync(new URL(url))); };
globalThis.createImageBitmap = async () => ({ width: 1, height: 1 }); globalThis.requestIdleCallback = () => 0; console.warn = () => {};
const THREE = await import('three'), { createTrees } = await import('../trees.js'), { seasonAt, dayOf, woodsOn } = await import('../viewer/season-math.js'), { RETRY_MS } = await import('../viewer/fetching.js');
globalThis.setTimeout = (f, ms, ...a) => (ms === RETRY_MS ? later.push(f) : timer(f, ms, ...a));
const wait = ms => new Promise(f => timer(f, ms)), until = async f => { for (let i = 0; i < 400 && !f(); i++) await wait(5); assert.ok(f()); }, december = () => seasonAt(dayOf(12, 23));
function page() {
  const scene = new THREE.Scene(), look = { woods: woodsOn(null), setWoods(w) { this.woods = w; }, warm: () => Promise.resolve(), arrive: async () => {} }, renderer = { info: { render: { frame: 0 } }, domElement: { addEventListener() {} } };
  const trees = createTrees({ scene, camera: new THREE.PerspectiveCamera(), renderer, look }), far = () => scene.getObjectByName('far_trees');
  trees.addFar(Float32Array.from([...Array(40)].flatMap((_, i) => [i * 20, 0, -30, 4, 9]))); // the town's trees: x, y, z, crown radius, height
  return { trees, far, in: () => until(() => trees.cardsSettled && far()), down: () => [...far().geometry.attributes.cardIn.array].filter((_, i) => i % 3 === 2).reduce((a, v) => a + v, 0) / 40 };
}

test('a date that stands still gets its bare trees when their picture fails once: one second try a day, and none when another day came first', async () => {
  const p = page(); await p.in();
  await p.trees.setSeason(december()); assert.equal(later.length, 1); assert.equal(p.trees.settled, false, 'a picture waits for the second try'); later.pop()(); await wait(60); assert.equal(p.trees.settled, true, 'and not for a third'); assert.equal(later.length, 0, 'no third try'); assert.equal(p.trees.day, null); assert.equal(p.down(), 0);
  await p.trees.setSeason(december()); assert.equal(later.length, 1, 'the next step of the clock has a second try of its own'); await p.trees.setSeason(seasonAt(dayOf(6, 21))); later.pop()(); await wait(60); assert.equal(p.trees.day, dayOf(6, 21));
  const q = page(); q.trees.setSeason(december()); await q.in(); await until(() => later.length); assert.equal(q.down(), 0, 'the first view stands in summer green'); assert.equal(later.length, 1);
  broken = false; later.pop()(); await until(() => q.down() > 0.6); assert.equal(q.trees.day, dayOf(12, 23)); assert.equal(later.length, 0);
});

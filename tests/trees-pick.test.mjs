// What of the trees goes to the GPU while the camera turns and walks (trees.js), and what throws their shadows (viewer/growntrees.js cast): no browser, the pictures' files from the repository.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
globalThis.fetch = async url => new Response(readFileSync(new URL(url))); globalThis.createImageBitmap = async () => ({ width: 1, height: 1 }); globalThis.requestIdleCallback = f => setTimeout(() => f({ timeRemaining: () => 40 }));
let clock = null; const real = performance.now.bind(performance); performance.now = () => clock ?? real();
const THREE = await import('three'), { createTrees } = await import('../trees.js'), { treeRecord, treeRows, standIn } = await import('../viewer/trees-math.js');
const wait = ms => new Promise(f => setTimeout(f, ms));
const D = Math.PI / 180, all = { intersectsSphere: () => true };
/** A bed of 300 low plants round the eye, 2 to 14 m off. */
function bed() {
  const o = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.5, 1).translate(0, 0.5, 0), new THREE.MeshBasicMaterial({ name: 'green' }), 300), m = new THREE.Matrix4(); o.name = 'SW_clump_green';
  for (let i = 0; i < 300; i++) { const a = i * 2.399963, r = 2 + i / 25; o.setMatrixAt(i, m.makeTranslation(r * Math.sin(a), 0, r * Math.cos(a))); } return o;
}
const crownsIn = scene => scene.children.filter(o => o.visible && /^grown_crown_/.test(o.name));
/** A page with `n` red maples in a ring of `r` metres round the eye. */
async function page(n = 72, r = 40, low = null) {
  clock = null; let fill = null; const later = [], camera = new THREE.PerspectiveCamera(68, 1.6, 0.1, 5000), scene = new THREE.Scene(), renderer = { info: { render: { frame: 0 } }, domElement: { addEventListener() {} } };
  const look = { setWoods() {}, woods: [], warm: () => Promise.resolve(), barkWood: m => m, swayUniforms: { k: { value: 1 }, t: { value: 0 } }, setCasters: f => { fill = f; }, throwsLater: (c, rad) => later.push([c, rad]) };
  const app = { scene, camera, renderer, look }, trees = createTrees(app), root = new THREE.Group();
  root.userData.treeList = treeRows(Array.from({ length: n }, (_, i) => { const x = r * Math.sin(i * 2 * Math.PI / n), z = r * Math.cos(i * 2 * Math.PI / n); return treeRecord('RedMaple', standIn([x, 6, z, 3, 4, 3, x, 0, z, 5])); }));
  if (low) { root.add(low); root.updateMatrixWorld(true); }
  if (low) { trees.prepare(root); trees.add(root, 'a.glb'); } else trees.addLists({ 'a.glb': root.userData.treeList }); await trees.load(); for (let i = 0; i < 400 && !trees.cardsSettled; i++) await wait(5);
  const cards = scene.getObjectByName('tree_impostors'), turn = a => { camera.rotation.set(0, a * D, 0); camera.updateMatrixWorld(); };
  /** Until the trees near the eye are meshes and rest. */
  const grown = async () => { trees.update(true); await trees.grow(); for (let i = 0; i < 2000 && (trees.stats.grown.waiting || !trees.stats.grown.near); i++) { trees.update(true); trees.tick(); await wait(5); } for (let i = 0; i < 3; i++) { trees.update(true, true); trees.tick(); } };
  /** The floats of the cards' lists that wait to be sent, and what is sent so far forgotten. */
  const sent = () => { let k = 0; for (const a of [cards.instanceMatrix, ...Object.values(cards.geometry.attributes)]) { k += (a.updateRanges ?? []).reduce((s, q) => s + q.count, 0); a.clearUpdateRanges?.(); } return k; };
  return { app, trees, camera, scene, root, cards, look, later, turn, sent, grown, cast: () => fill(all) };
}

test('every tree has its card, whichever way the camera looks: a turn sends nothing', async () => {
  const p = await page(); p.turn(0); p.trees.update(true); assert.equal(p.cards.count, 72); p.sent();
  clock = real(); for (let i = 1; i <= 90; i++) { clock += 1000 / 60; p.turn(i * 2); p.trees.follow(); } assert.equal(p.cards.count, 72); assert.equal(p.sent(), 0);
  p.camera.position.x = 9; p.trees.update(true); assert.equal(p.sent(), 0, 'nor a few steps'); p.camera.position.x = 150; p.trees.update(true); assert.ok(p.sent() > 72 * 16, 'another place: they lie front to back again');
});

test('near the eye the meshes of the trees in the picture draw, all of them, however fast the camera turns, and those behind the eye throw their shadow', async () => {
  const p = await page(24, 25); p.turn(0); await p.grown();
  const crowns = () => crownsIn(p.scene), places = list => new Set(list.flatMap(o => Array.from({ length: o.count }, (_, i) => `${Math.round(o.instanceMatrix.array[i * 16 + 12])} ${Math.round(o.instanceMatrix.array[i * 16 + 14])}`)));
  assert.ok(p.trees.stats.grown.sets > 0); const thrown = p.cast(), shade = places(thrown.filter(o => /^grown_crown_/.test(o.name)));
  assert.equal(shade.size, 24, 'all round'); assert.ok(places(crowns()).size < 16, 'the picture has only its own'); assert.ok(thrown.every(o => o.castShadow && !o.parent)); assert.ok(crowns().every(o => !o.castShadow));
  clock = real(); const fr = new THREE.Frustum(), at = new THREE.Vector3();
  for (let i = 1; i <= 120; i++) {
    clock += 1000 / 60; p.turn(i * 3); p.trees.follow(); const got = places(crowns()); fr.setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(p.camera.projectionMatrix, p.camera.matrixWorldInverse));
    for (const k of shade) { const [x, z] = k.split(' ').map(Number); if (fr.containsPoint(at.set(x, 5, z))) assert.ok(got.has(k), `${k} after ${i * 3} degrees`); }
  }
  assert.deepEqual(places(p.cast().filter(o => /^grown_crown_/.test(o.name))), shade, 'a turn changes no shadow');
});

test('while another place is shown (the ride to Newark, which stands at the campus origin too) no tree or plant of the campus throws a shadow there', async () => {
  const p = await page(24, 25, bed()); p.turn(0); await p.grown(); const here = p.cast().length; assert.ok(here > 0);
  p.app.away = 'newark'; assert.equal(p.cast().length, 0); p.app.away = null; assert.equal(p.cast().length, here);
});

test('a tree that goes over to its card tells the shadow map, one that stays does not', async () => {
  const p = await page(24, 25); await p.trees.grow(); for (let i = 0; i < 2000 && (p.trees.stats.grown.waiting || !p.trees.stats.grown.near); i++) { p.trees.update(true); p.trees.tick(); await wait(5); }
  p.trees.update(true, true); p.later.length = 0; for (let i = 0; i < 30; i++) { p.turn(i * 12); p.trees.update(true); } assert.equal(p.later.length, 0); p.camera.position.x = 400; p.trees.update(true); assert.equal(p.later.length, 24);
});

test('an eye that walks sideways or back has every tree and plant at the edge of its picture, and one that walks on picks no oftener for it', async () => {
  const p = await page(24, 25, bed()), m = new THREE.Matrix4(), pic = new THREE.Frustum(), at = new THREE.Vector3(), side = new THREE.Vector3(); p.turn(0); await p.grown(); clock = real();
  const places = list => new Set(list.flatMap(o => Array.from({ length: o.count }, (_, i) => { o.getMatrixAt(i, m); return `${m.elements[12].toFixed(1)} ${m.elements[14].toFixed(1)}`; })));
  const plants = () => { const out = []; p.root.traverse(o => { if (o.isInstancedMesh && o.visible) out.push(o); }); return out; };
  const trees = [...places(p.cast().filter(o => /^grown_crown_/.test(o.name)))], low = []; p.trees.showAll(); low.push(...places(plants())); assert.ok(trees.length === 24 && low.length === 300);
  /** Whether some of what stands at `key`, `r` metres round a point `y` over the ground, is in the picture. */
  const shows = (key, y, r) => { const [x, z] = key.split(' ').map(Number); return [-1, 0, 1].some(k => pic.containsPoint(at.set(x, y, z).addScaledVector(side, k * r))); };
  for (const [name, speed, right, back] of [['left', 1.4, -1, 0], ['right, at a run', 7, 1, 0], ['back', 2.8, 0, 1], ['sideways in flight', 40, 1, 0], ['on', 1.4, 0, -1]]) for (const yaw of [0, 100]) {
    let picks = 0; p.camera.position.set(0, 1.6, 0); p.turn(yaw); p.trees.update(true, true); const a = yaw * D, x = right * Math.cos(a) + back * Math.sin(a), z = back * Math.cos(a) - right * Math.sin(a), secs = Math.min(4, 14 / speed);
    for (let t = 0; t < secs; t += 1 / 60) {
      clock += 1000 / 60; p.camera.position.set(x * speed * t, 1.6, z * speed * t); p.camera.updateMatrixWorld(); if (p.trees.follow()) picks++;
      pic.setFromProjectionMatrix(m.multiplyMatrices(p.camera.projectionMatrix, p.camera.matrixWorldInverse)); side.setFromMatrixColumn(p.camera.matrixWorld, 0); const crowns = places(crownsIn(p.scene)), beds = places(plants());
      for (const k of trees) if (shows(k, 4, 2)) assert.ok(crowns.has(k), `${name}: the tree at ${k} after ${t.toFixed(2)} s`);
      for (const k of low) if (shows(k, 0.5, 0.45)) assert.ok(beds.has(k), `${name}: the plant at ${k} after ${t.toFixed(2)} s`);
    }
    if (name === 'on') assert.ok(picks / secs <= 2, `${picks / secs} picks a second`);
  }
});

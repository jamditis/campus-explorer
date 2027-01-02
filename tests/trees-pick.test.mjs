// What of the trees goes to the GPU while the camera turns and walks (trees.js), and what throws their shadows (viewer/growntrees.js cast): no browser, the pictures' files from the repository.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
globalThis.fetch = async url => new Response(readFileSync(new URL(url))); globalThis.createImageBitmap = async () => ({ width: 1, height: 1 }); globalThis.requestIdleCallback = f => setTimeout(() => f({ timeRemaining: () => 40 }));
let clock = null; const real = performance.now.bind(performance); performance.now = () => clock ?? real();
const THREE = await import('three'), { createTrees } = await import('../trees.js'), { treeRecord, treeRows, rowTrees, standIn } = await import('../viewer/trees-math.js');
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
  const look = { setWoods() {}, woods: [], warm: () => Promise.resolve(), arrive: async () => {}, barkWood: m => m, swayUniforms: { k: { value: 1 }, t: { value: 0 } }, setCasters: f => { fill = f; }, throwsLater: (c, rad) => later.push([c, rad]) };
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

test('a tile that comes and goes while its list shows the same trees changes none of them, and its going costs no pick', async () => {
  const p = await page(72, 40), { trees, root, cards } = p; p.turn(0); trees.update(true); p.sent(); p.later.length = 0; const same = () => { assert.equal(cards.count, 72); assert.equal(p.sent(), 0); assert.equal(p.later.length, 0); };
  trees.prepare(root); trees.add(root, 'a.glb'); same(); const n = trees.stats.picks; trees.remove(root); same(); assert.equal(trees.stats.picks, n);
  // the tile knows better than its list: a tree less, till it goes and after
  const tile = new THREE.Group(); tile.userData.treeList = treeRows(rowTrees(root.userData.treeList).slice(0, -1)); trees.prepare(tile); trees.add(tile, 'a.glb'); assert.equal(cards.count, 71); trees.remove(tile); trees.update(true); assert.equal(cards.count, 71);
});

test('the ground gets a chart of the trees that stand: of the campus, of the place that is shown, and of the campus again', async () => {
  const p = await page(72, 40), { trees, look, root } = p, charts = []; look.setChart = c => charts.push(c);
  const next = async n => { for (let i = 0; i < 400 && charts.length < n; i++) await wait(5); assert.equal(charts.length, n); return charts.at(-1); }, mid = c => [c.box[0] + c.box[2] / 2, c.box[1] + c.box[3] / 2];
  const town = new THREE.Group(); town.userData.treeList = treeRows([treeRecord('RedMaple', standIn([5000, 0, 5000, 4, 9])), treeRecord('RedMaple', standIn([5040, 0, 5000, 4, 9]))]); trees.prepare(town);
  trees.visit([town]); assert.ok(mid(await next(1))[0] > 4900);
  trees.leave(); trees.update(true); assert.ok(Math.abs(mid(await next(2))[0]) < 100); // what was asked for before is not laid over it
  trees.setLite(true); assert.equal((await next(3)).size, 512); void root;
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

/** The scene of another place as its file has it: each kind a group with its crowns and its wood instanced, here pin oaks `at` [x, z]. */
function place(at, kind = 'PinOak') {
  const root = new THREE.Group(), tree = new THREE.Group(), box = new THREE.BoxGeometry(6, 8, 6).translate(0, 8, 0), pole = new THREE.BoxGeometry(0.4, 6, 0.4).translate(0, 3, 0); root.add(tree);
  for (const [g, name] of [[pole, 'PaletteMaterial003'], [box, `Leaf_${kind}`]]) { const o = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({ name }), at.length); at.forEach(([x, z], i) => o.setMatrixAt(i, new THREE.Matrix4().makeTranslation(x, 0, z))); tree.add(o); }
  return root;
}

test('while another place is shown its trees stand alone, as cards, meshes and shadows; then the campus has its own back and nothing of the others stays', async () => {
  const p = await page(24, 25, bed()), { trees } = p, plants = () => { let n = 0; p.root.traverse(o => { if (o.isInstancedMesh && o.visible) n += o.count; }); return n; }; p.turn(0); await p.grown();
  const cardsAt = () => Array.from({ length: p.cards.count }, (_, i) => `${Math.round(p.cards.instanceMatrix.array[i * 16 + 12])} ${Math.round(p.cards.instanceMatrix.array[i * 16 + 14])}`).sort(), kinds = list => [...new Set(list.map(o => /_(RedMaple|PinOak)_|clump/.exec(o.name)?.[0]))].sort();
  const here = p.cast().length, own = cardsAt(), forms = trees.stats.grown.forms, count = plants(); assert.ok(here > 0 && count > 0); assert.deepEqual(kinds(p.cast()), ['_RedMaple_', 'clump']);
  const at = [...Array.from({ length: 12 }, (_, i) => [20 * Math.sin(i), 20 * Math.cos(i)]), [300, 0]], town = place(at); trees.prepare(town); let left = 0; town.traverse(o => { if (o.isMesh) left++; }); assert.equal(left, 0, 'the trees of the file are not drawn');
  trees.visit([town]); assert.equal(trees.stats.trees, 13); assert.deepEqual(cardsAt(), at.map(q => q.map(Math.round).join(' ')).sort()); assert.equal(crownsIn(p.scene).length, 0); assert.equal(p.cast().length, 0, 'nothing of the campus throws a shadow there');
  await p.grown(); assert.deepEqual(kinds(crownsIn(p.scene)), ['_PinOak_']); assert.deepEqual(kinds(p.cast()), ['_PinOak_']); assert.ok(trees.stats.grown.forms > forms);
  trees.addLists({ 'b.glb': treeRows([treeRecord('RedMaple', standIn([90, 6, 0, 3, 4, 3, 90, 0, 0, 5]))]) }); assert.equal(p.cards.count, 13, 'what comes to the campus meanwhile waits there');
  await trees.setSeason({ day: 1, most: 1, woods: [], reach: () => [1, 1], of: (name, a, b, green) => ({ down: 1, colour: green }) }); assert.equal(trees.stats.down, 1, 'their season is that of the campus'); await trees.setSeason(null);
  const gone = []; p.scene.traverse(o => { if (/_PinOak_/.test(o.name)) o.geometry.addEventListener('dispose', () => gone.push(o.name)); }); assert.ok(gone.length === 0);
  trees.leave(); assert.deepEqual(cardsAt(), [...own, '90 0'].sort()); await p.grown(); assert.deepEqual(kinds(crownsIn(p.scene)), ['_RedMaple_']); assert.ok(gone.length > 0); assert.equal(trees.stats.grown.forms, forms); assert.equal(plants(), count);
  assert.ok(!p.scene.children.some(o => /_PinOak_/.test(o.name)), 'the meshes grown for the other place are gone'); assert.deepEqual(kinds(p.cast()), ['_RedMaple_', 'clump']);
  trees.visit([town]); const sets = trees.stats.grown.sets; await wait(20); assert.ok(trees.stats.grown.waiting > 0 && trees.stats.grown.sets === sets, 'one is growing'); trees.leave(); await p.grown(); await wait(50);
  assert.equal(trees.stats.grown.forms, forms); assert.ok(!p.scene.children.some(o => /_PinOak_/.test(o.name)), 'one that was still growing for the other place goes too');
});

test('a tree that goes over to its card tells the shadow map, one that stays does not', async () => {
  const p = await page(24, 25); await p.trees.grow(); for (let i = 0; i < 2000 && (p.trees.stats.grown.waiting || !p.trees.stats.grown.near); i++) { p.trees.update(true); p.trees.tick(); await wait(5); }
  p.trees.update(true, true); p.later.length = 0; for (let i = 0; i < 30; i++) { p.turn(i * 12); p.trees.update(true); } assert.equal(p.later.length, 0); p.camera.position.x = 400; p.trees.update(true); assert.equal(p.later.length, 24);
});

test('an eye that walks sideways or back has every tree and plant at the edge of its picture, and one that walks on picks no oftener for it', async () => {
  const all300 = bed(), m = new THREE.Matrix4(), places = list => new Set(list.flatMap(o => Array.from({ length: o.count }, (_, i) => { o.getMatrixAt(i, m); return `${m.elements[12].toFixed(1)} ${m.elements[14].toFixed(1)}`; })));
  const low = [...places([all300])], p = await page(24, 25, all300), pic = new THREE.Frustum(), at = new THREE.Vector3(), side = new THREE.Vector3(); p.turn(0); await p.grown(); clock = real();
  const plants = () => { const out = []; p.root.traverse(o => { if (o.isInstancedMesh && o.visible) out.push(o); }); return out; };
  const trees = [...places(p.cast().filter(o => /^grown_crown_/.test(o.name)))]; assert.ok(trees.length === 24 && low.length === 300);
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

test('the list of a tile that another level of its square brings again changes nothing', async () => {
  const p = await page(12), came = p.later.length; assert.equal(came, 12, 'each tree throws its shadow');
  p.trees.addLists({ 'a.glb': p.root.userData.treeList }); assert.equal(p.later.length, came, 'none goes, none comes'); assert.equal(p.trees.stats.trees, 12);
});

test('lists that come close together are laid out once; before the first view, at once', async () => {
  const p = await page(12), row = x => treeRows([treeRecord('RedMaple', standIn([x, 6, 0, 3, 4, 3, x, 0, 0, 5]))]), { picks } = p.trees.stats;
  p.trees.addLists({ 'b.glb': row(60) }); p.trees.addLists({ 'c.glb': row(70) }); assert.deepEqual([p.trees.stats.picks, p.trees.stats.trees], [picks, 12]);
  await wait(260); assert.deepEqual([p.trees.stats.picks, p.trees.stats.trees, p.cards.count], [picks + 1, 14, 14]);
  p.trees.addLists({ 'd.glb': row(80) }); p.trees.layLists(); assert.equal(p.cards.count, 15); await wait(260); assert.equal(p.trees.stats.picks, picks + 2, 'and not again');
});

test('a square of another place that comes later brings its trees: all stand as if they had come together, and those that were there stay meshes', async () => {
  const p = await page(6, 400), { trees, cards } = p, a = place([[10, 0], [0, 12], [-14, 3]]), b = place([[16, 2], [5, 14], [200, 0]], 'RedMaple'); trees.prepare(a); trees.prepare(b); p.turn(0);
  const sp = () => cards.geometry.attributes.cardSp.array, all = () => Array.from({ length: cards.count }, (_, i) => [...cards.instanceMatrix.array.slice(i * 16, i * 16 + 16), sp()[i * 2], sp()[i * 2 + 1]].map(v => v.toFixed(4)).join()).sort();
  trees.visit([a, b]); const whole = all(); assert.equal(whole.length, 6); trees.leave();
  trees.visit([a]); const alone = all(); assert.equal(alone.length, 3); await p.grown(); const { sets } = trees.stats.grown, crowns = p.cast().length; assert.ok(crowns > 0);
  const shade = () => p.cast().flatMap(o => Array.from({ length: o.count }, (_, i) => o.geometry.attributes.stand?.array[i * 4 + 3] ?? 0)).reduce((x, y) => x + y, 0), before = shade();
  await trees.join([b]); assert.equal(p.cast().length >= crowns, true, 'no tree goes back to its card'); assert.ok(trees.stats.grown.sets >= sets);
  assert.ok(shade() > before, 'the meshes that stand take light from the new trees too'); assert.deepEqual(all(), whole); assert.ok(alone.some(t => !whole.includes(t)), 'the new trees stand close to the old ones and take light from them'); trees.leave(); assert.equal(trees.stats.trees, 6);
});

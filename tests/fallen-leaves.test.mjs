// The leaves on the ground under the trees in fall (viewer/fallen-leaves.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';
import { dayOf, seasonOf } from '../viewer/season-math.js';
import { GREEN } from '../viewer/treecards-math.js';
register('./three-hook.mjs', import.meta.url);
const { coverOf, sheet, draped, createFallenLeaves, FALLEN_MOST } = await import('../viewer/fallen-leaves.js'), THREE = await import('three');

test('the ground is clear in summer, covered as the leaves come down, and clear again at the end of the year', () => {
  const on = (m, d) => { const day = dayOf(m, d); return coverOf(day, seasonOf(day, 'RedMaple', 0.5, 0.5, GREEN.RedMaple).down); };
  assert.equal(on(4, 1), 0, 'bare in spring, and nothing under it'); assert.equal(on(7, 15), 0); assert.ok(on(10, 27) > 0.3 && on(11, 8) > on(10, 27) && on(11, 20) <= 1); assert.ok(on(12, 28) < 0.01);
});
test('the sheet follows a slope, and lies over a walk beside a street, not under it', () => {
  const corners = sheet(), hill = draped(corners.map(([x, z]) => 50 + 0.8 * x - 0.3 * z)); hill.forEach(([y, on], i) => { assert.equal(on, 1); assert.ok(Math.abs(y - (50 + 0.8 * corners[i][0] - 0.3 * corners[i][1])) < 1e-6); });
  const ground = ([x]) => (x > 1 ? 9.85 : 10), street = draped(corners.map(ground)); // a street 15 cm lower from x = 1 on
  corners.forEach((c, i) => assert.ok(street[i][0] >= ground(c) - 1e-9 && street[i][0] < ground(c) + 0.2 + 1e-9)); const first = corners.findIndex(([x, z]) => x > 1 && Math.abs(z) < 1e-9); assert.ok(street[first][0] > 9.95, `${street[first][0]}`);
  const hump = corners.map(([x]) => 10 - 0.3 * x * x); draped(hump, hump.map(() => false)).forEach(([y], i) => assert.equal(y, hump[i], 'on a hill it lies on the ground'));
  const wall = draped(corners.map(([x], i) => (i === 3 ? null : 10))); assert.deepEqual(wall.map(c => c[1]).filter(v => !v).length, 1);
});
test('one mesh for the nearest trees that have lost leaves, once the ground under them is known', async () => {
  const scene = new THREE.Scene(), warmed = []; let told = 0;
  const leaves = createFallenLeaves(scene, () => ({ warm: async (x, z) => { warmed.push([x, z]); }, groundAt: () => 5, raycast: ({ x }) => ({ object: { material: { userData: { cat: x > 27 ? 'concrete' : 'grass' } } } }) }), () => { told++; });
  const tree = (i, more) => ({ name: 'RedMaple', age: 'grown', h: 15, wide: 1, base: new THREE.Vector3(i * 9, 4.6, 0), d: i, sheds: true, down: 0.5, colour: [0.2, 0.1, 0.02], turn: [0.3, 0.05, 0.02, 1.5], ...more });
  const trees = [tree(3), tree(1), tree(2, { down: 0 }), tree(4, { d: 500 }), tree(5, { sheds: false })], wait = () => new Promise(setImmediate);
  leaves.lay(trees, 305); assert.equal(scene.children.length, 0, 'the ground is not known yet'); await wait(); await wait(); assert.deepEqual(warmed.map(w => w[0]), [9, 27], 'the nearest first, and none for a tree without leaves to show'); assert.equal(told, 2);
  leaves.lay(trees, 305); const [mesh] = scene.children, { position, fall } = mesh.geometry.attributes; assert.ok(mesh.visible); assert.equal(mesh.geometry.drawRange.count, 2 * 220 * 3); assert.equal(position.getX(0), 9); assert.ok(Math.abs(position.getY(0) - 5.03) < 1e-5); assert.ok(Math.abs(fall.getX(0) - 0.3) < 1e-6, 'in the colour that its leaves turn');
  const lie = [0, 1].map(t => sheet().map((_, i) => fall.getW(t * sheet().length + i))); assert.ok(lie[0].every(v => Math.abs(v - lie[0][0]) < 1e-6)); assert.ok(lie[1].some(v => Math.abs(v - 0.15 * lie[0][0]) < 1e-6) && lie[1].some(v => Math.abs(v - lie[0][0]) < 1e-6), 'few stay on a walk');
  const { rim } = mesh.geometry.attributes, out = sheet().length - 20; assert.ok(rim.getX(out) < rim.getX(out + 10), 'they lie farther out in the east, where the wind takes them');
  const I = mesh.geometry.index.array, p = i => new THREE.Vector3().fromBufferAttribute(position, i); for (let i = 0; i < 220 * 3; i += 3) { const [a, b, c] = [p(I[i]), p(I[i + 1]), p(I[i + 2])]; assert.ok(b.sub(a).cross(c.sub(a)).y > 0, 'each face looks up'); }
  leaves.lay(Array.from({ length: 70 }, (_, i) => tree(i, { lie: trees[0].lie })), 305); assert.equal(mesh.geometry.drawRange.count, FALLEN_MOST * 220 * 3);
  leaves.lay(trees, 180); assert.equal(mesh.visible, false); leaves.lay(trees, 305); leaves.clear(); assert.equal(mesh.visible, false);
});
test('a sheet is measured again when the ground under a part of it has come', async () => {
  const scene = new THREE.Scene(); let half = true; const wait = () => new Promise(setImmediate), on = () => { const { fall } = scene.children[0].geometry.attributes; return sheet().filter((_, i) => fall.getW(i) > 0).length; };
  const leaves = createFallenLeaves(scene, () => ({ warm: async () => {}, groundAt: x => (half && x > 0 ? null : 5), raycast: () => null }), () => {}), tile = x => [new THREE.Mesh(new THREE.BoxGeometry(40, 1, 40)).translateX(x)], trees = [{ name: 'RedMaple', age: 'grown', h: 15, wide: 1, base: new THREE.Vector3(0, 4.6, 0), d: 5, sheds: true, down: 0.5, colour: [0.2, 0.1, 0.02] }];
  leaves.lay(trees, 305); await wait(); await wait(); leaves.lay(trees, 305); const few = on(); assert.ok(few > 0 && few < sheet().length); half = false; leaves.lay(trees, 305); await wait(); await wait(); leaves.lay(trees, 305); assert.equal(on(), few, 'not asked for');
  leaves.again(trees, tile(0)); leaves.lay(trees, 305); assert.equal(on(), few, 'it stays until it is measured'); await wait(); await wait(); leaves.lay(trees, 305); assert.equal(on(), sheet().length); const { lie } = trees[0]; leaves.again(trees, tile(200)); assert.ok(!lie.again, 'ground elsewhere'); leaves.again(trees, tile(0)); assert.ok(lie.again, 'a walk may have come on the lawn');
});
test('the ground of the other town is not read for a tree that the visitor has left', async () => {
  let ready; const wait = () => new Promise(setImmediate), leaves = createFallenLeaves(new THREE.Scene(), () => ({ warm: () => new Promise(go => { ready = go; }), groundAt: () => 5, raycast: () => null }), () => {});
  const tree = { name: 'RedMaple', age: 'grown', h: 15, wide: 1, base: new THREE.Vector3(0, 4.6, 0), d: 5, sheds: true, down: 0.5, colour: [0.2, 0.1, 0.02] };
  leaves.lay([tree], 305); leaves.lay([], 305); ready(); await wait(); assert.ok(!tree.lie); leaves.lay([tree], 305); ready(); await wait(); assert.ok(tree.lie);
});

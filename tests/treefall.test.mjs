import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { asideOf, fallOf, footOfWood, groundOf, placed, rimOf, rooted, treeAt, ASIDE, HANG, STEP, SUNK } from '../tools/web-export/treefall.mjs';
import { ROW, rowTrees, treeRecord, treeRows, standIn } from '../viewer/trees-math.js';

// trees_ground.mjs (site.sh): no tree of the published site hangs over the ground
test('the foot of a tree that hangs comes down as deep as the others stand; one on a deck, on a bank or over nothing stays', () => {
  assert.equal(fallOf(100, [96]), 4 + SUNK);
  assert.equal(fallOf(100, [90, 97, 96]), 3 + SUNK, 'onto the highest surface under it');
  assert.equal(fallOf(100, [90, 99.96]), 0, 'as good as on the ground');
  assert.ok(fallOf(115.26, [115.03]) > 0.23, 'from the walk below, a hand of air under a trunk is seen');
  assert.equal(fallOf(100, [100 - HANG]), 0);
  assert.equal(fallOf(100, [90, 100.6]), 0, 'a little under the ground is how a tree stands');
  assert.equal(fallOf(100, [90, 108]), 10 + SUNK, 'the deck or the crown of a bank high over it is not its ground');
  assert.equal(fallOf(100, []), 0); assert.equal(fallOf(100, [70]), 0, 'so far down that the tile\'s own ground is missing');
});

// on the bank behind the College the trunks stood with the middle of their foot in the ground and its lower edge in the air (seen in a film, 25 December 2026)
test('on a bank the foot goes down to the lowest ground under the edge of the trunk; a wall beside the tree is no bank', () => {
  const slope = d => [[100.2 + d], [100.2], [100.2 - d], [100.2]];
  assert.equal(fallOf(100, [100.2], slope(0.4), 0.6), 0.2 + SUNK, 'the edge down the bank hung 0.2 m over the ground');
  assert.equal(fallOf(100, [100.2], slope(0.2), 0.6), 0, 'the edge down the bank is on the ground');
  assert.equal(fallOf(100, [100.2], [[100.2], [97], [90, 100.2], []], 0.6), 0, 'the foot of a wall beside the trunk, a surface further down and no ground at all do not pull it down');
  assert.equal(fallOf(100, [96], [[96.4], [95.6]], 0.6), 4.4 + SUNK, 'a tree that hangs comes down to the bank\'s lower side');
  const [t] = rowTrees(treeRows([treeRecord('PinOak', rec(10, 100, -20, 30))])), rim = rimOf(t);
  assert.ok(rim.r > 0.3 && rim.r < 1, `${rim.r} m`); assert.equal(rim.at.length, 8);
  for (const [x, z] of rim.at) assert.ok(Math.abs(Math.hypot(x - 10, z + 20) - rim.r) < 1e-9);
});

const rec = (x, y, z, h = 10) => standIn([x, y + h - 3, z, 3, 3, 3, x, y, z, h / 2, 0, 0, 0]);
// against the 2023 scan the tops of the trees that hung by more than a metre were right in 46 of 55, and only their feet were wrong
test('a tree in a list whose foot comes down keeps its top and its crown: it is that much taller', () => {
  const all = [treeRecord('PinOak', rec(10, 100, -20)), treeRecord('RedMaple', rec(40, 104, -20))], list = treeRows(all), was = structuredClone(list);
  const now = rooted(list, [0, 4.25]), [a, b] = rowTrees(now), old = rowTrees(was)[1];
  assert.deepEqual(list, was, 'the list given is not changed'); assert.deepEqual(now.rows.slice(0, ROW), was.rows.slice(0, ROW)); assert.deepEqual(now.kinds, was.kinds);
  assert.equal(b.base[1], 99.75); assert.equal(b.h, old.h + 4.25); assert.equal(a.base[1], 100);
  for (const k of ['kind', 'c', 's', 'yaw']) assert.deepEqual(b[k], old[k], k);
  assert.ok(Math.abs(b.trunkH - old.trunkH - 4.25) < 1e-9); assert.ok(b.rad >= b.h / 2, 'the ball that decides whether it is drawn holds all of it'); assert.ok(b.wide < old.wide, 'as broad as it was, so narrower for its height');
});

test('a solid trunk belongs to the tree that stands where its wood meets the ground', () => {
  const trunk = [[0.3, 100], [0.2, 104]].flatMap(([r, y]) => [[-r, -r], [r, -r], [0, r]].flatMap(([x, z]) => [30 + x, y, -5 + z])), limb = [31, 98, -5, 36, 98.2, -5, 36, 98.2, -4.8]; // the limb hangs lower than the foot
  const foot = footOfWood([...trunk, ...limb], [0, 1, 4, 0, 4, 3, 1, 2, 5, 1, 5, 4, 2, 0, 3, 2, 3, 5, 6, 7, 8]);
  assert.ok(Math.hypot(foot[0] - 30, foot[1] - 100, foot[2] + 5) < 0.2, String(foot));
  assert.deepEqual(footOfWood([10, 50, 0, 14, 51, 2, 12, 50, 4], [0, 1, 2]), [12, 50, 2], 'no trunk: the middle, at the lowest point');
  const trees = [{ x: 31.5, y: 100, z: -5 }, { x: 30.4, y: 100.2, z: -5 }, { x: 30, y: 96, z: -5 }]; assert.equal(treeAt(foot, trees), 1); assert.equal(treeAt([60, 100, -5], trees), -1);
});

test('a tree on asphalt goes to the nearest soil that has room for it, and to none under a deck or too far off', () => {
  const lawnFrom = (x0, y = 100) => i => [{ y: 99.9, mat: 'SW_asphalt_base' }, ...(i * STEP >= x0 ? [{ y, mat: 'SW_lawn_base' }] : [])];
  assert.deepEqual(asideOf(99.8, lawnFrom(2)), [2 + STEP, 100 - SUNK - 99.8, 0], 'a step into the lawn, clear of the curb');
  assert.equal(asideOf(99.8, lawnFrom(ASIDE)), null, 'only the edge of the lawn is that near');
  assert.equal(asideOf(99.8, lawnFrom(2, 90)), null, 'the lawn lies under the asphalt');
  assert.equal(asideOf(99.8, i => [...lawnFrom(2)(i), { y: 101.5, mat: 'SW_concrete_base' }]), null, 'a terrace covers it');
  assert.equal(asideOf(99.8, i => [...lawnFrom(2)(i), { y: 109, mat: 'Roof' }]), null, 'a building stands on it');
  assert.ok(asideOf(99.8, lawnFrom(2), x => x > 4)[0] > 4, 'another trunk is near'); assert.equal(asideOf(99.8, lawnFrom(2), () => false), null);
  assert.equal(groundOf(100, [{ y: 99, mat: 'a' }, { y: 100.5, mat: 'b' }, { y: 104, mat: 'c' }]).mat, 'b'); assert.equal(groundOf(100, []), undefined);
});

test('a moved tree keeps its shape, and one that is taken out leaves the others as they were', () => {
  const list = treeRows([treeRecord('PinOak', rec(10, 100, -20)), treeRecord('RedMaple', rec(40, 104, -20)), treeRecord('RedMaple', rec(60, 90, -20))]), old = rowTrees(list), was = structuredClone(list);
  const now = rowTrees(placed(list, [[1, 0.5, -2], null]));
  assert.deepEqual(list, was, 'the list given is not changed'); assert.equal(now.length, 2); assert.deepEqual(now[1].base, old[2].base);
  assert.deepEqual(now[0].base, [11, 100.5, -22]); assert.deepEqual(now[0].c, old[0].c.map((v, k) => v + [1, 0.5, -2][k])); assert.equal(now[0].h, old[0].h);
});

const tool = new URL('../tools/web-export/', import.meta.url);
const skip = !existsSync(new URL('node_modules/@gltf-transform/core', tool)) && 'the export\'s node tools are not installed';
test('trees_ground: ground of another tile counts, the solid trunk follows, and a second run changes nothing', { skip }, async () => {
  const need = createRequire(new URL('package.json', tool)), { Document, NodeIO } = need('@gltf-transform/core'), io = new NodeIO();
  const dir = mkdtempSync(join(tmpdir(), 'trees_ground-'));
  const file = async (name, sheets, list) => {
    const doc = new Document(), buf = doc.createBuffer(), scene = doc.createScene().setExtras({ label: 'kept', ...(list && { treeList: list }) }), acc = (type, a) => doc.createAccessor().setType(type).setArray(a).setBuffer(buf);
    for (const [n, mat, [x0, x1, y, z0, z1], at = [0, 0, 0]] of sheets) scene.addChild(doc.createNode(n).setTranslation(at).setMesh(doc.createMesh(n).addPrimitive(doc.createPrimitive()
      .setAttribute('POSITION', acc('VEC3', new Float32Array([x0, y, z0, x0, y, z1, x1, y, z1, x1, y, z0]))).setIndices(acc('SCALAR', new Uint16Array([0, 1, 2, 0, 2, 3]))).setMaterial(doc.createMaterial(mat)))));
    writeFileSync(join(dir, name), await io.writeBinary(doc));
  };
  const trees = [treeRecord('PinOak', rec(10, 104, -20)), treeRecord('RedMaple', rec(40, 100, -20)), treeRecord('RedMaple', rec(60, 103, -20))], list = treeRows(trees);
  await file('t_0_0.glb', [['Lawn', 'Grass', [30, 50, 100, -40, 0]], ['Hedge', 'Leaf_Shrub_Yew', [55, 65, 102.9, -40, 0]], ['northOak', 'Bark_tree', [-0.3, 0.3, 0, -0.3, 0.3], [10, 104, -20]], ['otherOak', 'Bark_tree', [-0.3, 0.3, 0, -0.3, 0.3], [40, 100, -20]],
    ['farOrigin', 'Bark_tree', [59.7, 60.3, 103, -20.3, -19.7]], ['noTree', 'Bark_tree', [9.7, 10.3, 90, -20.3, -19.7]]], list);
  await file('sw_t_0_0.glb', [['SW_ground', 'SW_lawn', [0, 20, 100, -40, 0]], ['SW_deck', 'Concrete', [0, 20, 110, -40, 0]], ['SW_bed', 'SW_mulch', [55, 65, 101, -40, 0]]]);
  const run = () => execFileSync(process.execPath, [fileURLToPath(new URL('trees_ground.mjs', tool)), dir], { encoding: 'utf8' }).trim(), extras = async n => (await io.read(join(dir, n))).getRoot().listScenes()[0].getExtras();
  assert.match(run(), /^trees on the ground: 2 of 3 feet came down, 4\.25 m at the most, with 2 solid trunks$/m);
  const e = await extras('t_0_0.glb'); assert.equal(e.label, 'kept'); assert.deepEqual(rowTrees(e.treeList).map(t => [t.base[1], t.h]), [[99.75, 14.25], [100, 10], [100.75, 12.25]]);
  const nodes = (await io.read(join(dir, 't_0_0.glb'))).getRoot().listNodes(), at = n => nodes.find(o => o.getName() === n).getTranslation()[1]; assert.equal(at('northOak'), 99.75); assert.equal(at('otherOak'), 100); assert.equal(at('Lawn'), 0);
  assert.equal(at('farOrigin'), -2.25, 'a trunk is known by where it stands, not by where its node has its origin'); assert.equal(at('noTree'), 0, 'nor by its place on the map alone');
  const was = readFileSync(join(dir, 't_0_0.glb')); assert.match(run(), /0 of 3 feet came down/); assert.deepEqual(readFileSync(join(dir, 't_0_0.glb')), was);
  rmSync(dir, { recursive: true });
});

test('trees_ground: on a bank no edge of a trunk is left in the air', { skip }, async () => {
  const need = createRequire(new URL('package.json', tool)), { Document, NodeIO } = need('@gltf-transform/core'), io = new NodeIO(), dir = mkdtempSync(join(tmpdir(), 'trees_bank-'));
  const list = treeRows([treeRecord('PinOak', rec(10, 100, -20, 30))]), [tree] = rowTrees(list), doc = new Document(), buf = doc.createBuffer(), acc = (type, a) => doc.createAccessor().setType(type).setArray(a).setBuffer(buf);
  const y = x => 100 - 0.7 * (x - 10); // 35 degrees, down to the east; its middle point lies on the ground
  doc.createScene().setExtras({ treeList: list }).addChild(doc.createNode('Bank').setMesh(doc.createMesh('Bank').addPrimitive(doc.createPrimitive().setIndices(acc('SCALAR', new Uint16Array([0, 1, 2, 0, 2, 3])))
    .setAttribute('POSITION', acc('VEC3', new Float32Array([0, y(0), -40, 0, y(0), 0, 20, y(20), 0, 20, y(20), -40]))).setMaterial(doc.createMaterial('SW_lawn')))));
  writeFileSync(join(dir, 't_0_0.glb'), await io.writeBinary(doc));
  const run = () => execFileSync(process.execPath, [fileURLToPath(new URL('trees_ground.mjs', tool)), dir], { encoding: 'utf8' });
  assert.match(run(), /1 of 1 feet came down/); const [now] = rowTrees((await io.read(join(dir, 't_0_0.glb'))).getRoot().listScenes()[0].getExtras().treeList);
  assert.ok(now.base[1] < y(10 + rimOf(tree).r), `the foot at ${now.base[1]} m, the ground at the trunk's lower edge at ${y(10 + rimOf(tree).r)} m`); assert.ok(Math.abs(now.base[1] + now.h - tree.base[1] - tree.h) < 1e-3, 'the top stays');
  assert.match(run(), /0 of 1 feet came down/); rmSync(dir, { recursive: true });
});

test('trees_ground: a tree on a street goes to the lawn of another tile with its trunk, one without a lawn near goes out', { skip }, async () => {
  const need = createRequire(new URL('package.json', tool)), { Document, NodeIO } = need('@gltf-transform/core'), io = new NodeIO(), dir = mkdtempSync(join(tmpdir(), 'trees_street-'));
  const file = async (name, sheets, list) => {
    const doc = new Document(), buf = doc.createBuffer(), scene = doc.createScene(), acc = (type, a) => doc.createAccessor().setType(type).setArray(a).setBuffer(buf); if (list) scene.setExtras({ treeList: list });
    for (const [n, mat, [x0, x1, y, z0, z1]] of sheets) scene.addChild(doc.createNode(n).setMesh(doc.createMesh(n).addPrimitive(doc.createPrimitive().setMaterial(doc.createMaterial(mat))
      .setAttribute('POSITION', acc('VEC3', new Float32Array([x0, y, z0, x0, y, z1, x1, y, z1, x1, y, z0]))).setIndices(acc('SCALAR', new Uint16Array([0, 1, 2, 0, 2, 3]))))));
    writeFileSync(join(dir, name), await io.writeBinary(doc));
  };
  const trunk = x => ['Bark_tree', [x - 0.3, x + 0.3, 99.75, -20.3, -19.7]];
  await file('t_0_0.glb', [['Street', 'SW_asphalt_base', [0, 40, 100, -40, 0]], ['near', ...trunk(38)], ['far', ...trunk(10)]], treeRows([treeRecord('PinOak', rec(38, 99.75, -20)), treeRecord('RedMaple', rec(10, 99.75, -20))]));
  await file('t_1_0.glb', [['Lawn', 'SW_lawn_base', [40, 60, 100.1, -40, 0]]]);
  const run = () => execFileSync(process.execPath, [fileURLToPath(new URL('trees_ground.mjs', tool)), dir], { encoding: 'utf8' }), root = async () => (await io.read(join(dir, 't_0_0.glb'))).getRoot();
  assert.match(run(), /curbs and water: 1 moved to soil, 1 taken out/);
  const now = await root(), trees = rowTrees(now.listScenes()[0].getExtras().treeList), node = n => now.listNodes().find(o => o.getName() === n);
  assert.equal(trees.length, 1); const [x, y, z] = trees[0].base; assert.ok(x > 40 && x < 41.1 && z === -20, `${x}, ${z}`); assert.ok(Math.abs(y - 99.85) < 2e-3, `${y}`);
  assert.ok(Math.abs(node('near').getTranslation()[0] - (x - 38)) < 1e-6); assert.equal(node('far').getMesh(), null, 'nobody runs into a trunk that is gone');
  const was = readFileSync(join(dir, 't_0_0.glb')); assert.match(run(), /0 moved to soil, 0 taken out/); assert.deepEqual(readFileSync(join(dir, 't_0_0.glb')), was); rmSync(dir, { recursive: true });
});

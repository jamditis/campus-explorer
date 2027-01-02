import test from 'node:test';
import assert from 'node:assert/strict';
import { farCells, FAR_CELL, treeRecord } from '../viewer/trees-math.js';

// far trees: [x, y, z, crown radius, height] per tree, three.js axes
const A = new Float32Array([
  10, 100, 10, 3, 9, // cell 0,0
  490, 100, 20, 3, 9, // cell 0,0
  510, 100, 20, 3, 9, // cell 1,0
  -10, 100, -600, 3, 9, // cell -1,-2
  20, 100, 30, 3, 9, // cell 0,0
]);

test('far trees are grouped in square cells of FAR_CELL metres, each tree once, in input order', () => {
  assert.equal(FAR_CELL, 500);
  const cells = farCells(A);
  assert.deepEqual([...cells.keys()].sort(), ['-1,-2', '0,0', '1,0']);
  assert.deepEqual(cells.get('0,0'), [0, 1, 4]);
  assert.deepEqual(cells.get('1,0'), [2]);
  assert.deepEqual(cells.get('-1,-2'), [3]);
  assert.equal([...cells.values()].flat().length, 5);
});

test('a cell size can be given, and an empty or ragged array gives no cells', () => {
  assert.equal(farCells(A, 2000).size, 2); // -600 falls in the cell below zero
  assert.equal(farCells(new Float32Array(0)).size, 0);
  assert.equal(farCells(new Float32Array(4)).size, 0);
});

test('a stand-in record gives the far tree trees.js draws: crown, base, trunk, height, culling radius', async () => {
  const { standIn, STAND_IN } = await import('../viewer/trees-math.js');
  assert.equal(STAND_IN, 13);
  // crown centre (0, 10, 0), half-size 3 x 4 x 2, base at y 0, half height 7, colour
  const a = new Float32Array([5, 5, 5, 1, 1, 1, 5, 4, 5, 1, 0, 0, 0, 0, 10, 0, 3, 4, 2, 0, 0, 0, 7, 0.1, 0.2, 0.3]);
  const t = standIn(a, 1);
  assert.deepEqual(t.c, [0, 10, 0]);
  assert.deepEqual(t.s.map(v => +v.toFixed(4)), [2.85, 3.8, 1.9]);
  assert.deepEqual(t.base, [0, 0, 0]);
  assert.equal(+t.trunkH.toFixed(4), 7.6); // 10 - 4 * 0.6
  assert.equal(t.h, 14);
  assert.equal(t.rad, 7); // the half height is the largest
  assert.equal(standIn(a, 0).trunkH, 0.5); // a low crown keeps a 0.5 m trunk (the film's clearance)
});

test('a card shows the baked view nearest the eye, turned with its tree', async () => {
  const { frameFor, viewsOf, TREE_AZ, TREE_EL } = await import('../viewer/treecards-math.js');
  const s = Math.SQRT1_2;
  assert.equal(frameFor([0, 0, 1], 0), 0); // level, from +z: the first picture
  assert.equal(frameFor([1, 0, 0], 0), 2); // from +x: a quarter turn, 1.5 steps of 60 degrees rounds up
  assert.equal(frameFor([0, s, s], 0), TREE_AZ[0]); // 45 degrees up: the overview row (36)
  assert.equal(frameFor([0, 0.99, 0.14], 0), TREE_AZ[0] + TREE_AZ[1]); // from above: the last views
  assert.equal(frameFor([0, 0, 1], Math.PI / 3), TREE_AZ[0] - 1); // the tree turned one step: the picture one step back
  assert.equal(TREE_EL.length, TREE_AZ.length); assert.equal(viewsOf().length, TREE_AZ.reduce((a, b) => a + b));
  for (const [i, { a, e }] of viewsOf().entries()) assert.equal(frameFor([Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)], 0), i, `view ${i}`);
});

test('a tree of the town stands as high and as wide as the scan has it, as a broadleaf that grows so', async () => {
  const { farKinds, farShape, hash2 } = await import('../viewer/treecards-math.js'), { readFileSync } = await import('node:fs');
  const { rows } = JSON.parse(readFileSync(new URL('../viewer/treecards.json', import.meta.url))), kinds = farKinds(rows), slim = new Set(), broad = new Set();
  for (const k of [0, 0.2, 0.5, 0.8, 0.999]) {
    for (const [across, high] of [[14, 21.5], [20, 21], [9, 20], [12, 12]]) { // the usual crown in the wood, a broad one, the slimmest that fartree.py writes, a yard tree
      const s = farShape(kinds, k, across, high); assert.equal(s.h, high); assert.ok(Math.abs(s.h * s.wide * rows[s.row].width - across) < 1e-6); assert.ok(!/Spruce|Pine$|Cedar/.test(rows[s.row].name) || rows[s.row].name === 'PinOak');
    }
    slim.add(rows[farShape(kinds, k, 9, 20).row].name); broad.add(rows[farShape(kinds, k, 20, 21).row].name);
    const bush = farShape(kinds, k, 12, 6); assert.equal(bush.h, 6); assert.equal(bush.wide, 1.25); // wider than any kind: as wide as a card may be
  }
  assert.ok(slim.has('AmericanBeech') && !slim.has('SugarMaple')); assert.ok(broad.size > 2 && !broad.has('AmericanBeech'));
  assert.deepEqual(farKinds([{ name: 'NorwaySpruce', width: 0.4 }]), [[0, 0.4]]); // only a conifer baked: that one
  assert.equal(hash2(12.5, -40), hash2(12.5, -40)); assert.ok(hash2(12.5, -40) >= 0 && hash2(12.5, -40) < 1);
});

test('a tree wears the picture of its kind at its age, or else of its kind', async () => {
  const { rowOf } = await import('../viewer/treecards-math.js'), rows = [['PinOak', 'grown'], ['RedMaple', 'grown'], ['PinOak', 'old']].map(([name, age]) => ({ name, age }));
  assert.equal(rowOf(rows, { name: 'PinOak', age: 'old' }), 2); assert.equal(rowOf(rows, { name: 'PinOak', age: 'young' }), 0); assert.equal(rowOf(rows, { name: 'RedMaple', age: 'old' }), 1);
});

test('the pictures of the cards are of the trees that the page grows, in the views the viewer reads', async () => {
  const { TREE_AZ, TREE_EL, TREE_FRAME, viewsOf, rowOf } = await import('../viewer/treecards-math.js'), { KINDS } = await import('../viewer/trees-math.js');
  const { habitOf, AGES, HABIT, EVERGREENS } = await import('../viewer/tree-grow-math.js'), { ROWS } = await import('../tools/treebake/bake.mjs'), { readFileSync } = await import('node:fs');
  const meta = JSON.parse(readFileSync(new URL('../viewer/treecards.json', import.meta.url))), { rows } = meta;
  assert.deepEqual(meta.az, TREE_AZ); assert.deepEqual(meta.el, TREE_EL); assert.equal(meta.frame, TREE_FRAME);
  assert.deepEqual(meta.grid, [viewsOf().length, rows.length]); assert.deepEqual(rows.map(r => [r.name, r.age]), ROWS);
  // baked again when a tree grows another way: its first seed and its width say so
  for (const r of rows) { const S = habitOf(r.name, r.age), n = `${r.name} ${r.age}`; assert.equal(r.seed, S.seeds[0], n); assert.equal(r.width, S.box, n); assert.ok(r.r > 0.48 && r.r < 0.75, n); assert.ok(r.wood.every(v => v > 0.03 && v < 0.4), n); }
  for (const name of [...KINDS, ...Object.keys(HABIT), ...Object.keys(EVERGREENS)]) for (const age of Object.keys(AGES)) assert.ok(rowOf(rows, { name, age }) >= 0, name);
  for (const f of ['treecards.webp', 'treecards-tone.webp', 'treecards-n.webp']) assert.ok(readFileSync(new URL(`../viewer/${f}`, import.meta.url)).length < 300000, f);
});

test('a tree is the same tree in the list of its tile, however its numbers are rounded there', async () => {
  const { treeRecord, standIn, treeRows, rowTrees, ROW, kindIn, KINDS } = await import('../viewer/trees-math.js');
  assert.equal(kindIn('Leaf_PinOak_v2'), 'PinOak'); assert.equal(kindIn('Leaf_COLES_pine_tuft'), 'WhitePine'); assert.equal(kindIn('Leaf_boxwood'), null); assert.equal(KINDS.length, 10);
  const rec = [40.2, 151.1, -77.4, 5, 5.5, 5.2, 40.1, 140, -77.3, 8.1, 0, 0, 0], at = (x, z) => standIn(rec.map((v, i) => (i === 0 || i === 6 ? v + x : i === 2 || i === 8 ? v + z : v)));
  const all = [treeRecord('PinOak', at(0, 0)), treeRecord('PinOak', at(6, 0)),
    treeRecord('RedMaple', { ...at(30, 9), yaw: 1.23456789, trunkH: 3.3333333 }, { leafless: true }),
    treeRecord('SugarMaple', at(0.3996 + 1e-4, 50))]; // its foot at 40.4997: a millimetre more and the metre it stands on is another, and so is the tree
  const list = JSON.parse(JSON.stringify(treeRows(all))), back = rowTrees(list); assert.equal(list.rows.length, 4 * ROW); assert.deepEqual(list.kinds, ['PinOak', 'RedMaple', 'SugarMaple']);
  all.forEach((t, i) => { for (const k of ['kind', 'key', 'name', 'age', 'seed', 'colour']) assert.deepEqual(back[i][k], t[k], `${i} ${k}`); for (const k of ['h', 'rad', 'trunkH', 'wide', 'clear', 'yaw']) assert.ok(Math.abs(back[i][k] - t[k]) < 1e-3, `${i} ${k}`); for (const k of ['c', 's', 'base']) t[k].forEach((v, n) => assert.ok(Math.abs(back[i][k][n] - v) < 1e-3, `${i} ${k}`)); });
  assert.deepEqual(back.map(t => !!t.leafless), [false, false, true, false]);
  // neighbours turn and look apart
  assert.notEqual(all[0].yaw, all[1].yaw); assert.notDeepEqual(all[0].colour, all[1].colour);
  assert.deepEqual(treeRows([]), { kinds: [], rows: [] }); assert.deepEqual(rowTrees(treeRows([])), []);
});

test('a tree in a wood knows how closely the others stand round it, and one alone that it is alone', async () => {
  const { crowdBook } = await import('../viewer/trees-math.js');
  const tree = (x, z, r = 4, h = 14, y = 0) => ({ beside: [x, z, r, y + 0.62 * h, y + h], crowd: -1 }), of = list => { crowdBook().put(list); return list.map(t => t.crowd); };
  assert.deepEqual(of([tree(0, 0), tree(100, 0)]), [0, 0]); // too far to matter
  const wood = []; for (let i = -4; i <= 4; i++) for (let j = -4; j <= 4; j++) wood.push(tree(8 * i + 4 * (j & 1), j * 6.93)); // crown to crown
  const c = of(wood); assert.ok(c[40] > 0.85 && c[40] <= 1, `inside: ${c[40]}`); assert.ok(c[4] > 0.4 && c[4] < 0.7, `at its edge: ${c[4]}`); assert.ok(c[0] < c[4], 'at its corner');
  const [end, mid] = of([tree(-8, 0), tree(0, 0), tree(8, 0)]); assert.ok(mid > 0.2 && mid < 0.4, `in a row: ${mid}`); assert.ok(Math.abs(end - mid / 2) < 0.01);
  const [low, tall] = of([tree(0, 0, 2, 6), tree(6, 0, 5, 20)]); assert.ok(low > 0.25); assert.equal(tall, 0, 'what does not reach the middle of a crown takes nothing from it');
  assert.ok(of([tree(0, 0), tree(12, 0)])[0] < of([tree(0, 0), tree(8, 0)])[0], 'a gap lets light in');
  const seat = of([tree(0, 0), tree(8, 0, 4, 14, 6)])[0]; assert.ok(seat > of([tree(0, 0), tree(8, 0)])[0], 'one that stands higher up a slope takes more');
});

test('trees that come and go change what stands beside them, and nothing else', async () => {
  const { crowdBook } = await import('../viewer/trees-math.js');
  const wood = Array.from({ length: 400 }, (_, i) => { const a = i * 2.399963, r = 5 * Math.sqrt(i), h = 10 + i % 9; return { beside: [r * Math.cos(a), r * Math.sin(a), 3 + i % 4, 0.62 * h, h], crowd: -1 }; });
  const book = crowdBook(); book.put(wood); const all = wood.map(t => t.crowd), tile = wood.slice(100, 130), rest = wood.filter(t => !tile.includes(t));
  book.put([], tile); const without = rest.map(t => t.crowd); assert.ok(rest.some((t, i) => t.crowd < all[wood.indexOf(t)] - 0.05), 'its neighbours stand freer');
  crowdBook().put(rest); assert.ok(rest.every((t, i) => Math.abs(t.crowd - without[i]) < 1e-9), 'as if it had never stood there');
  const again = crowdBook(); again.put(rest); again.put(tile); assert.ok(wood.every((t, i) => Math.abs(t.crowd - all[i]) < 1e-9), 'whichever tile comes first');
});
test('a tree that stands in PLACES is as wide there as the photographs show it', () => {
  const at = (x, y) => treeRecord('PinOak', { c: [x, 146, -y], s: [5, 7, 7.6], base: [x, 136, -y], h: 18.7, rad: 0.3 }), wide = at(-57.4, -50.4), other = at(-40, -80);
  assert.equal(wide.age, 'old'); assert.equal(other.age, 'grown'); assert.ok(Math.abs(wide.wide / other.wide - 1.35) < 1e-9);
});

test('a tree that is given on the ground is drawn with the flare of its trunk on it: every kind at every age', async () => {
  const { rootedIn } = await import('../viewer/trees-math.js'), { HABIT, EVERGREENS, habitOf, grow, mesh, whole } = await import('../viewer/tree-grow-math.js');
  const GROUND = 41.8;
  for (const [age, h] of [['young', 8], ['grown', 16], ['old', 22]]) for (const kind of [...Object.keys(HABIT), ...Object.keys(EVERGREENS)]) {
    const clear = h * 0.2, given = treeRecord(kind, { c: [10, GROUND + clear + (h - clear) / 2, -20], s: [4, (h - clear) / 2 * 0.95, 4], base: [10, GROUND, -20], h, rad: h / 2, trunkH: clear, yaw: 1 }), t = rootedIn(given), what = `${kind}, ${age}`;
    assert.deepEqual([t.name, t.age, t.seed, t.key, t.base[0], t.base[2]], [given.name, given.age, given.seed, given.key, 10, -20], what); // the same form in the same place
    assert.ok(Math.abs(t.base[1] + t.h - (GROUND + h)) < 1e-9 && Math.abs(t.h * t.wide - given.h * given.wide) < 1e-9, `${what}: as high and as wide as it was`);
    assert.ok(t.base[1] < GROUND, `${what}: its end is in the ground`);
    const S = habitOf(t.name, t.age), { position } = whole(mesh(whole(grow(t.name, t.seed, t.age)), { leafy: true }));
    assert.ok(Math.abs(t.base[1] + S.ground * t.h - GROUND) < 1e-9, `${what}: the height of the form that is its ground lies on the ground`);
    const ring = [9, 10, 11, 12, 13, 14, 15, 16, 17].map(i => t.base[1] + position[i * 4 + 1] / 32767 * t.h - GROUND); // the trunk's second ring of nine points, where its flare is widest
    assert.ok(Math.abs(ring.reduce((a, b) => a + b) / 9) < 0.01, `${what}: and the drawn flare too, not ${ring.map(v => v.toFixed(2))}`);
  }
});
test('a tree of the land beyond stands on the ground, as high and as wide as the scan has it', async () => {
  const { farRooted } = await import('../viewer/trees-math.js'), { habitOf } = await import('../viewer/tree-grow-math.js'), { readFileSync } = await import('node:fs');
  for (const row of JSON.parse(readFileSync(new URL('../viewer/treecards.json', import.meta.url), 'utf8')).rows) {
    const t = farRooted({ row: 3, h: 15, wide: 1.1 }, row, 41.5), what = `${row.name} ${row.age}`; assert.equal(t.row, 3); // the file has 41.5 for a ground of 42
    assert.ok(Math.abs(t.y + habitOf(row.name, row.age).ground * t.h - 42) < 1e-9, `${what}: its foot`); assert.ok(Math.abs(t.y + t.h - 57) < 1e-9 && Math.abs(t.h * t.wide - 16.5) < 1e-9, `${what}: its top and its width`);
  }
});

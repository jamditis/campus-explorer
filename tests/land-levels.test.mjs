import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { WORTH, astray, levelsOf, shaded, thinned, weld } from '../tools/web-export/landlevels.mjs';
import { splitLand } from '../tools/web-export/landsplit.mjs';
import { codec, land, open } from './land-file.mjs'; // it registers the hook for three

const THREE = await import('../vendor/three.module.js');

// land_levels.mjs (site.sh): lighter levels of the ground round the campus, cell by cell. Two levels side by side must meet.

/**
 * A simplifier that pulls every corner it may onto a neighbour, the open edges too: what must stay stays only because it is
 * locked, and no triangle at a locked corner goes.
 */
function greedy(index, P, lock) {
  const to = Uint32Array.from({ length: P.length / 3 }, (_, i) => i), done = new Set(), out = [];
  for (let t = 0; t < index.length; t += 3) { const s = [...index.slice(t, t + 3)]; if (s.some(v => lock[v])) for (const v of s) done.add(v); }
  for (let t = 0; t < index.length; t += 3) for (let k = 0; k < 3; k++) {
    const v = index[t + k], u = index[t + (k + 1) % 3];
    if (!done.has(v) && !done.has(u)) { to[v] = u; done.add(v).add(u); }
  }
  for (let t = 0; t < index.length; t += 3) { const s = [0, 1, 2].map(k => to[index[t + k]]); if (new Set(s).size === 3) out.push(...s); }
  return Uint32Array.from(out);
}
const ONE = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
// squares of 67 m that roll by 2 m, and levels coarse enough for them
const NAME = 'Terrain_LiDAR_DTM_1m', ground = () => { const f = land([[NAME, 60, 4000]], { height: 0.0005 }); return splitLand(f.json, f.bin, 1000, codec); };
const levels = (file, more) => levelsOf(file.json, file.bin, { errors: [20, 80], flat: 4, ...codec, simplify: greedy, ...more });
const corners = o => {
  const p = o.geometry.attributes.position, v = new THREE.Vector3();
  return Array.from({ length: p.count }, (_, i) => v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld).toArray().join());
};
const byCell = meshes => new Map(meshes.map(o => [o.userData.cell, o]));

test('each piece of the ground gets lighter meshes with its number, its name, its material and the marks of the whole', async () => {
  const file = ground(), made = levels(file), whole = byCell(await open({ json: made.json, bin: file.bin }));
  assert.equal(whole.size, 8); assert.deepEqual([...whole.keys()].sort(), [0, 1, 2, 3, 4, 5, 6, 7]);
  assert.equal(file.json.nodes[0].extras.cell, undefined, 'what came in is not changed');
  for (const level of made.levels) {
    const cells = byCell(await open(level)); assert.deepEqual([...cells.keys()], level.cells);
    assert.equal([...cells.values()].reduce((n, o) => n + o.geometry.index.count / 3, 0), level.triangles);
    for (const [cell, o] of cells) {
      const full = whole.get(cell); assert.ok(o.name.startsWith(NAME)); assert.equal(o.material.name, full.material.name);
      assert.deepEqual([o.userData.land, o.userData.rise], [full.userData.land, full.userData.rise]);
      assert.ok(o.geometry.index.count < full.geometry.index.count);
      const own = new THREE.Box3().setFromBufferAttribute(o.geometry.attributes.position);
      assert.ok(own.min.distanceTo(o.geometry.boundingBox.min) < 1e-6 && own.max.distanceTo(o.geometry.boundingBox.max) < 1e-6);
    }
  }
});

test('two levels side by side meet: every corner on a rim that cells share is in every level, to the last bit', async () => {
  const file = ground(), made = levels(file), all = [await open({ json: made.json, bin: file.bin }), ...await Promise.all(made.levels.map(open))].map(byCell);
  const seen = new Map(); for (const [cell, o] of all[0]) for (const p of new Set(corners(o))) seen.set(p, [...seen.get(p) ?? [], cell]);
  const rim = [...seen].filter(([, cells]) => cells.length > 1); assert.ok(rim.length > 100);
  for (const level of all.slice(1)) {
    const there = new Map([...level].map(([cell, o]) => [cell, new Set(corners(o))]));
    for (const [p, cells] of rim) for (const c of cells) assert.ok(there.get(c).has(p));
    for (const [cell, set] of there) for (const p of set) assert.ok(seen.get(p)?.includes(cell), 'and no level has a corner that the ground has not');
  }
});

test('a cell shares a rim with ground that has no levels too', () => {
  const at = [[0, 0, 0, 1, 0, 0, 0, 0, 1], [1, 0, 0, 0, 0, 1, 1, 0, 1]].map(p => Float64Array.from(p)), index = Uint32Array.of(0, 1, 2);
  const { of, rim } = weld([{ at: at[0], index }, { at: at[1], index }]);
  assert.deepEqual([0, 1, 2].map(v => rim[of[0][v]]), [0, 1, 1]); assert.equal(of[0][1], of[1][0]);
});

test('up and down counts more than sideways, and corners at one place are one for the simplifier, with their mean normal', () => {
  const at = Float64Array.of(1000, 50, 7, 1001, 51, 7, 1000, 50, 8, 1000, 50, 7), own = Uint32Array.of(0, 1, 2, 0); let got; // the last on the first: a crease
  const normal = { step: 3, values: [5, 0, 0, 0, 2, 0, 0, 2, 0, 0, 9, 0] }, cell = { at, index: Uint32Array.of(3, 1, 2, 0, 3, 1), normal, w: ONE };
  const list = thinned(cell, own, Uint8Array.of(0, 1, 0), 0.12, 4, (I, P, lock, err, N) => {
    got = { I: [...I], P: [...P], lock: [...lock], err, N: [...N].map(x => +x.toFixed(3)) }; return I;
  });
  assert.deepEqual(got, { I: [0, 1, 2], P: [0, 0, 0, 1, 4, 0, 0, 0, 1], lock: [0, 1, 0], err: 0.12, N: [0.707, 0.707, 0, 0, 1, 0, 0, 1, 0] });
  assert.deepEqual([...list], [3, 1, 2]);
});

/** A row of `n` squares of 10 m, `y` metres high: the cell of a test, its normals straight up. */
function strip(n, y = () => 0) {
  const at = [], index = [];
  for (let i = 0; i <= n; i++) at.push(i * 10, y(i), 0, i * 10, y(i), 10);
  for (let i = 0; i < n; i++) index.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 2, i * 2 + 1, i * 2 + 3);
  return { at: Float64Array.from(at), index: Uint32Array.from(index), normal: { step: 3, values: at.map((_, k) => +(k % 3 === 1)) }, w: ONE };
}
const same = cell => Uint32Array.from({ length: cell.at.length / 3 }, (_, v) => v);
/** A simplifier that throws away all it may: only triangles at a corner that must stay are left. */
const careless = (index, P, lock) => index.filter((_, k) => [0, 1, 2].some(j => lock[index[k - k % 3 + j]]));

test('no part of the ground lies farther from a level than its error, whatever the simplifier throws away', () => {
  const cell = strip(20), own = same(cell), free = new Uint8Array(own.length), list = thinned(cell, own, free, 2, 4, careless);
  assert.equal(careless(cell.index, null, free).length, 0, 'left alone it keeps nothing of 200 by 10 m');
  assert.deepEqual(astray(cell.at, cell.index, list, 2), []);
  const rough = strip(20, i => (i === 10 ? 1 : 0)); // a hump of 1 m, and a sheet that passes it by
  const flat = (index, P, lock) => (lock[20] ? index : Uint32Array.of(0, 1, 40, 40, 1, 41));
  assert.equal(thinned(rough, own, free, 2, 1, flat).length, 6, 'a hump lower than the error may go');
  assert.equal(thinned(rough, own, free, 2, 4, flat).length, rough.index.length, 'but up and down counts four times');
});

test('a speck that the simplifier drops although it must stay does not hold up the build', () => {
  const cell = strip(1), own = same(cell); let asked = 0;
  assert.equal(thinned(cell, own, new Uint8Array(4), 50, 4, () => { asked++; return new Uint32Array(0); }).length, 0); assert.equal(asked, 2);
});

test('what lies astray: a corner far from the level, and the corners of a triangle whose middle does', () => {
  const { at, index } = strip(3);
  assert.deepEqual(astray(at, index, index.slice(0, 6), 1).sort((a, b) => a - b), [2, 3, 4, 5, 6, 7]);
  assert.deepEqual(astray(at, index, index, 1), []); assert.deepEqual(astray(at, index, index.slice(0, 6), 25), []);
});

test('at a crease a level takes the stored normal of its own side', () => {
  const at = Float64Array.of(0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0), own = Uint32Array.of(0, 1, 2, 0), w = [2, 0, 0, 0, 0, 2, 0, 0, 0, 0, 2, 0, 0, 0, 0, 1];
  const index = Uint32Array.of(0, 1, 2, 3, 1, 2);
  const normal = { step: 4, values: Int8Array.of(127, 0, 0, 0, 0, 127, 0, 0, 0, 127, 0, 0, 0, 120, 10, 0) };
  assert.deepEqual([...shaded({ at, index, normal, w }, own, [0, 1, 2])], [3, 1, 2], 'the flat triangle has the normal that looks up');
  // the renderer turns the normal of a face it sees from behind, so one stored face down needs the normal that looks down
  const back = { step: 4, values: Int8Array.of(0, 127, 0, 0, 0, 127, 0, 0, 0, 127, 0, 0, 0, -127, 0, 0) };
  assert.deepEqual([...shaded({ at, index, normal: back, w }, own, [0, 1, 2])], [0, 1, 2]);
  assert.deepEqual([...shaded({ at, index, normal: back, w }, own, [0, 2, 1])], [3, 2, 1]);
});

test('a level that saves too little is left out, but the last one has every cell', () => {
  const asked = new Map(), cut = share => index => index.slice(0, Math.round(index.length / 3 * share) * 3);
  // so loose that no part lies astray
  const made = simplify => levels(ground(), { errors: [1e4, 2e4, 4e4], simplify }).levels.map(l => [l.err, l.cells.length]);
  assert.deepEqual(made(cut(1)), [[4e4, 8]]);
  assert.deepEqual(made(cut(0.5)), [[1e4, 8], [4e4, 8]], 'as heavy as the level before it');
  const three = index => { if (!asked.has(index)) asked.set(index, asked.size); return cut(asked.get(index) < 3 ? 0.5 : 0.9)(index); };
  assert.ok(WORTH < 1); assert.deepEqual(levels(ground(), { simplify: three }).levels[0].cells, [0, 1, 2]);
});

test('the box of a cell holds it, and grows it by a centimetre at most', async () => {
  const file = ground(), { json, boxes } = levels(file);
  for (const o of await open({ json, bin: file.bin })) {
    const box = o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld), [x0, y0, z0, x1, y1, z1] = boxes[o.userData.cell];
    for (const [a, b] of [[x0, box.min.x], [y0, box.min.y], [z0, box.min.z], [box.max.x, x1], [box.max.y, y1], [box.max.z, z1]]) assert.ok(a - b < 1e-3 && b - a < 0.012);
  }
});

test('only pieces of the ground have levels', () => {
  const file = name => { const f = land([[name, 60, 4000]]); return splitLand(f.json, f.bin, 1000, codec); };
  assert.equal(levels(file('Roads_OSM')), null);
  const whole = land([[NAME, 60, 4000]]); assert.equal(levels(whole), null, 'not a piece');
  assert.equal(levels(file('Context_skirt_3DEP')).boxes.length, 8);
});

test('ground with an image stops the build: a level file carries none', () => {
  const file = ground(); file.json.materials[0].pbrMetallicRoughness = { baseColorTexture: { index: 0 } };
  assert.throws(() => levels(file), /has an image/);
});

test('the site build writes them from the pieces, and the manifest names them', () => {
  const read = f => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8'), site = read('tools/web-export/site.sh');
  assert.ok(site.indexOf('\nnode land_split.mjs') < site.indexOf('\nnode land_levels.mjs') && site.indexOf('\nnode land_levels.mjs') < site.indexOf('python3 manifest.py'));
  assert.match(read('tools/web-export/manifest.py'), /land\/levels\.json/);
});

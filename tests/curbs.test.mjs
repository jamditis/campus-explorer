import test from 'node:test';
import assert from 'node:assert/strict';
import { along, EASE, JOIN, keeps, lay, lift, LEVEL, Near, parts, plane, RAMP, rim, room } from '../tools/web-export/curbs.mjs';
import { DEPTH, TopIndex } from '../tools/web-export/pave.mjs';

// a curb 0.15 m wide along x from 0 to 4, its top at 0.15, the road south of it (y < 0)
const top = [[[0, 0, 0.15], [4, 0, 0.15], [4, 0.15, 0.15]], [[0, 0, 0.15], [4, 0.15, 0.15], [0, 0.15, 0.15]]];
const face = [[[0, 0, 0], [4, 0, 0], [4, 0, 0.15]], [[0, 0, 0], [4, 0, 0.15], [0, 0, 0.15]]];

test('the rim of a curb is its two long edges and its two ends, each looking out', () => {
  const r = rim([...top, ...face]);
  assert.equal(r.length, 4);
  assert.deepEqual(r.map(e => e.l.toFixed(2)).sort(), ['0.15', '0.15', '4.00', '4.00']);
  const south = r.find(e => e.l > 1 && e.a[1] === 0);
  assert.ok(south.n[1] < -0.99);
});

test('two curbs that do not touch are two parts', () => {
  const far = top.map(t => t.map(([x, y, z]) => [x + 10, y, z]));
  assert.deepEqual(parts([...top, ...far, ...face]).map(p => p.length).sort(), [2, 4]);
});

const road = () => {
  const curbs = new Near(2);
  for (let x = -20; x <= 20; x += 0.5) curbs.add(x, 0, { n: [0, -1], z: 0, up: 0.14 });
  return curbs;
};

test('the ground behind a curb comes up to it, stays level for a walk and eases out', () => {
  const c = road(), none = new Near(2);
  assert.ok(Math.abs(lift(c, none, 0.2, 0, 0) - 0.14) < 1e-6);
  assert.ok(Math.abs(lift(c, none, 0.2, LEVEL, 0) - 0.14) < 1e-3);
  assert.equal(lift(c, none, 0.2, EASE + 0.1, 0), 0);
  let last = 1;
  for (let y = 0; y < 7; y += 0.25) { const h = lift(c, none, 0.2, y, 0); assert.ok(h <= last + 1e-9); assert.ok(last === 1 || last - h < 0.25 * 0.06); last = h; }
});

test('the road side stays, and so does ground far under or over the curb', () => {
  const c = road(), none = new Near(2);
  assert.equal(lift(c, none, 0, -0.5, 0), 0);
  assert.equal(lift(c, none, 0, 0.5, -3), 0);
});

test('a held height, such as a road edge without a curb, keeps its ground', () => {
  const c = road(), held = new Near(2);
  held.add(0, 0.5, 0);
  assert.equal(lift(c, held, 0, 0.5, 0), 0);
  assert.ok(lift(c, held, 0.7, 0.5, 0) < 0.14);
  assert.ok(Math.abs(lift(c, held, RAMP + 0.1, 0.5, 0) - 0.14) < 1e-6);
});

test('a curb runs out to nothing at an open end', () => {
  assert.equal(keeps(0), 0);
  assert.equal(keeps(RAMP), 1);
  assert.ok(keeps(RAMP / 2) > 0.4 && keeps(RAMP / 2) < 0.6);
});

test('a plate lies on the slope under it and not on a neighbour surface', () => {
  const slope = (x, y) => 5 + 0.1 * x - 0.05 * y, flat = [[0, 0], [1, 0], [1, 0.6], [0, 0.6]].flatMap(([x, y]) => [[x, y, 5.02], [x, y, 4.96]]);
  const up = lay(flat, flat.map(([x, y]) => slope(x, y)));
  flat.forEach(([x, y, z], i) => assert.ok(Math.abs(z + up[i] - (z > 5 ? slope(x, y) + 0.004 : slope(x, y) + 0.004 - 0.06)) < 1e-9));
  assert.equal(lay(flat, flat.map(() => null)), null);
});

test('plane and along', () => {
  const [, , z, q, r] = plane([[0, 0, 1], [1, 0, 2], [0, 1, 1], [1, 1, 2]]);
  assert.ok(Math.abs(z - 1.5) < 1e-9 && Math.abs(q - 1) < 1e-9 && Math.abs(r) < 1e-9);
  assert.ok(Math.abs(along([0, 0, 0], [4, 0, 0], 1).reduce((s, [, l]) => s + l, 0) - 4) < 1e-9);
});

test("a road sheet's rim comes down to the next sheet, and only that sheet's", () => {
  const joins = new Near(2), none = new Near(2);
  for (let x = -3; x <= 3; x += 0.5) joins.add(x, 0, { n: [0, -1], z: 0, up: -0.1, sheet: 'a' });
  const at = (y, sheet) => lift(joins, none, 0, y, 0, { ...JOIN, sheet });
  assert.ok(Math.abs(at(0, 'a') + 0.1) < 1e-6);
  assert.ok(at(1, 'a') < 0 && at(1, 'a') > -0.1);
  assert.equal(Math.abs(at(JOIN.ease, 'a')), 0);
  assert.equal(at(0, 'b'), 0);
});

test("the ground under a platform stays under its top, also at its outline", () => {
  const tops = new TopIndex();
  tops.add([0, 0, 0.2], [4, 0, 0.2], [4, 4, 0.2]);
  tops.add([0, 0, 0.2], [4, 4, 0.2], [0, 4, 0.2]);
  assert.ok(Math.abs(room(tops, 1, 2, 0) - (0.2 - DEPTH)) < 1e-9);
  assert.equal(room(tops, 1, 2, 0.2 - DEPTH), 0);
  assert.equal(room(tops, 1, 2, 0.19), 0); // nearly flush with it: it does not go down
  assert.equal(room(tops, 1, 2, 0.203), 0); // flush with it, as pave_ground.mjs leaves it
  for (const [x, y] of [[4.01, 2], [4.01, -0.01], [1.01, 0.99]]) assert.ok(room(tops, x, y, 0) < 0.2);
  for (const [x, z] of [[4.1, 0], [1, 0.3], [1, -1]]) assert.equal(room(tops, x, 2, z), Infinity); // beside, over and far under it
});

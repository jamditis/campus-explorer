// The lit lenses of the traffic lights (viewer/signals-math.js): found in the shapes, set where the props stand, and one street's turn at a crossing.
import test from 'node:test';
import assert from 'node:assert/strict';
import { SHINE, SIGNAL, facing, lensBody, lensesOf, litAs, placed, turns } from '../viewer/signals-math.js';
import { matrixOf } from '../viewer/props-math.js';

const near = (a, b, e = 1e-6) => a.forEach((v, i) => assert.ok(Math.abs(v - b[i]) < e, `${a} is not ${b}`));
/** A fan of 8 that looks along +x, its middle at (x, y, z). */
const disc = (x, y, z, r = 0.14) => ({ xyz: Array.from({ length: 8 }, (_, i) => [x, y + r * Math.cos(i * Math.PI / 4), z + r * Math.sin(i * Math.PI / 4)]).flat(), index: Array.from({ length: 6 }, (_, i) => [0, i + 1, i + 2]).flat() });

test('lit glass is known by its colour; paint and dark glass are not', () => {
  assert.equal(litAs([0.808, 0.051, 0.024]), 'red'); assert.equal(litAs([0.035, 0.769, 0.373]), 'green'); assert.equal(litAs([0.855, 0.196, 0.024]), 'hand');
  for (const paint of [[0.694, 0.361, 0.012], [0.073, 0.01, 0.009], [0.573, 0.322, 0.02]]) assert.equal(litAs(paint), null);
  for (const kind of ['signal_mast_0', 'signal_mast_black_0', 'beacon_head_two_0']) assert.match(kind, SIGNAL);
  assert.doesNotMatch('box_signal_0', SIGNAL); assert.doesNotMatch('beacon_mast_0', SIGNAL);
});

test('a lens looks where its glass does, and goes with its mast', () => {
  const a = disc(0.1, 4, 0), b = disc(0.1, 5, 0), [low, high, ...more] = lensesOf([...a.xyz, ...b.xyz], [...a.index, ...b.index.map(i => i + 8)]);
  assert.equal(more.length, 0); near(low.at, [0.1, 4, 0]); near(high.at, [0.1, 5, 0]); near(low.way, [1, 0, 0]); near([low.r], [0.14]);
  const there = placed({ ...low, lit: 'red' }, matrixOf(10, 40, 7000, Math.PI / 2, 2)); // turned to the left, twice as large
  near(there.at, [10, 48, 6999.8]); near(there.way, [0, 0, -1]); near([there.r], [0.28]); assert.equal(there.lit, 'red');
});

test('the thin box of a hand looks both ways, and its parts are one hand when asked', () => {
  const [x, y, z] = [0.004, 0.1, 0.07], xyz = []; for (const a of [-x, x]) for (const b of [-y, y]) for (const c of [-z, z]) xyz.push(a, b, c);
  const box = [4, 6, 7, 4, 7, 5, 0, 1, 3, 0, 3, 2, 2, 3, 7, 2, 7, 6, 1, 5, 7, 1, 7, 3, 0, 2, 6, 0, 6, 4], hand = lensesOf(xyz, box);
  assert.deepEqual(hand.map(h => Math.round(h.way[0])).sort(), [-1, 1]); near([hand[0].r], [0.1]);
  const a = disc(0, 1, 0), b = disc(0, 2, 0); assert.equal(lensesOf([...a.xyz, ...b.xyz], [...a.index, ...b.index.map(i => i + 8)], true).length, 1);
});

test('at a crossing the street with the most heads has green, and a head that stops has its green out', () => {
  const head = (x, z, way) => [{ at: [x, 4, z], way, r: 0.11 }, { at: [x, 4.67, z], way, r: 0.11 }], all = [head(0, 0, [1, 0, 0]), head(20, 0, [-1, 0, 0]), head(10, 10, [0, 0, 1]), head(500, 0, [0, 0, 1])];
  const lit = turns(all.map(h => h[0]), all.map(h => h[1]));
  assert.deepEqual(lit.map(l => `${l.lit} ${l.at[0]} ${l.at[1]}`), ['green 0 4', 'green 20 4', 'red 10 4.67', 'off 10 4', 'green 500 4']);
});

test('the body of a lens faces where it looks, its glass is drawn over its halo, and a dark one has none', () => {
  for (const way of [[1, 0, 0], [0, 0, -1], [-0.6, 0, 0.8]]) for (const lit of ['red', 'hand', 'off']) {
    const b = lensBody([{ at: [5, 4, 3], way, r: 0.14, lit }]), p = i => b.spread.slice(3 * i, 3 * i + 3), share = i => b.color[4 * i + 3];
    for (let t = 0; t < b.index.length; t += 3) {
      const [o, q, s] = b.index.slice(t, t + 3).map(p), u = q.map((v, k) => v - o[k]), v = s.map((w, k) => w - o[k]), n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
      assert.ok(n[0] * way[0] + n[2] * way[2] > 0, `${lit} ${way}: a face looks back`);
    }
    assert.equal(share(b.index.at(-1)), 1); assert.equal(b.index.some(i => share(i) < 1), lit !== 'off');
    assert.equal(b.way.length / 4, b.position.length / 3); near(b.way.slice(3, 4), [0.14]);
  }
  assert.equal(lensBody([]).index.length, 0);
});

test('wet ground shows the lights that look toward the eye, and none that is out', () => {
  const l = (way, lit = 'green') => ({ at: [0, 5, 0], way, r: 0.14, lit }), eye = { x: 20, y: 1.65, z: 0 };
  assert.deepEqual(facing([l([1, 0, 0]), l([-1, 0, 0]), l([0, 0, 1]), l([1, 0, 0], 'off')], eye), [{ at: [0, 5, 0], rgb: SHINE.green, k: 1 }]);
  assert.deepEqual(facing([{ ...l([1, 0, 0]), twin: true }], eye), [], 'the back of a walk signal throws no light on the street behind it');
  const one = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 2, 0, 0, 1]; assert.deepEqual([placed({ ...l([1, 0, 0]), twin: true }, one).twin, 'twin' in placed(l([1, 0, 0]), one)], [true, false], 'nor does one of the street kit');
  const [side] = facing([l([0.5, 0, Math.sqrt(0.75)])], eye); assert.ok(side.k > 0 && side.k < 1, `${side.k}`);
});

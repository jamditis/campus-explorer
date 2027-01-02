import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { blocks, fit, isWord, kindOf, LEAST, letter, MARGIN, placed, WALL } from '../tools/web-export/boards.mjs';

const quad = (mat, x0, x1, y0, y1, z) => { const [a, b, c, d] = [[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]]; return [{ mat, t: [a, b, c] }, { mat, t: [a, c, d] }]; };
const word = (x, y, n = 5, high = 0.2, wide = 0.1, z = 0.02) => Array.from({ length: n }, (_, i) => quad('SW_letter', x + i * wide * 1.5, x + i * wide * 1.5 + wide, y, y + high, z)).flat();
const box = tris => { const p = tris.flatMap(o => o.t); return [Math.min(...p.map(q => q[0])), Math.max(...p.map(q => q[0])), Math.min(...p.map(q => q[1])), Math.max(...p.map(q => q[1]))]; };
const yes = () => true, no = () => false;

test('the rule has the same numbers in the town and on the campus', () => {
  const py = readFileSync(new URL('../tools/town/boards.py', import.meta.url), 'utf8');
  assert.match(py, new RegExp(`^MARGIN, LEAST = ${MARGIN}, ${LEAST}$`, 'm'));
  assert.match(py, new RegExp(`^WALL = ${WALL.join(', ')} `, 'm'));
});
test('a word that fits stays where it is', () => {
  const w = word(0, 0), was = box(w), got = fit([...quad('board', -0.3, 1, -0.2, 0.4, 0), ...w], yes);
  assert.deepEqual([got.did.length, got.wrong.length, box(w)], [0, 0, was]);
});
test('a word near an edge moves, and one that is too wide shrinks with its second line', () => {
  const near = word(0, 0), a = fit([...quad('board', -0.02, 1, -0.2, 0.4, 0), ...near], yes);
  assert.equal(a.did.length, 1); assert.equal(a.did[0].k, 1); assert.ok(box(near)[0] - -0.02 > 0.065);
  const two = [...word(0, 0), ...word(0, 0.3)], b = fit([...quad('board', -0.02, 0.72, -0.1, 0.6, 0), ...two], yes), [x0, x1, y0, y1] = box(two);
  assert.equal(b.did.length, 1); assert.ok(b.did[0].k < 1 && b.did[0].k > LEAST);
  assert.ok(x0 > 0.03 && x1 < 0.67 && y0 > -0.05 && y1 < 0.55); assert.equal(b.wrong.length, 0);
});
test('a word past its board, or under something, is wrong and has its place', () => {
  const past = fit([...quad('board', 0, 0.45, -0.1, 0.3, 0), ...word(0, 0)], no);
  assert.deepEqual(past.wrong.map(w => w.why), ['runs past its board']); assert.ok(Math.abs(past.wrong[0].at[1] - 0.1) < 1e-9);
  const under = fit([...quad('board', -1, 2, -1, 1, 0), ...quad('shutter', 0.3, 0.6, -1, 1, 0.06), ...word(0, 0)], no);
  assert.deepEqual(under.wrong.map(w => w.why), ['is covered by shutter']);
});
test('a word without room stops the build', () => {
  const got = fit([...quad('board', -0.01, 0.42, -0.1, 0.3, 0), ...word(0, 0)], yes);
  assert.ok(got.wrong.some(w => w.why === 'has no room on its board'));
});
test('a joint in the board is no edge, letters with nothing behind them stand free, and the back of a board is its own', () => {
  assert.equal(fit([...quad('board', -1, 0.3, -1, 1, 0), ...quad('board', 0.32, 2, -1, 1, 0), ...word(0, 0)], yes).did.length, 0);
  assert.deepEqual(fit(word(0, 0), yes).wrong, []);
  const back = quad('board', -1, 2, -1, 1, -0.05).map(o => ({ ...o, t: [...o.t].reverse() }));
  assert.equal(fit([...quad('board', -1, 2, -1, 1, 0), ...back, ...word(0, 0), ...word(0, 0, 5, 0.2, 0.1, -0.07)], no).wrong.length, 0);
});
test('lines over one another are a block, and lines far apart are not', () => {
  const row = z0 => ({ s0: 0, s1: 1, z0, z1: z0 + 0.2 });
  assert.deepEqual(blocks([row(0), row(0.3), row(2)]).map(b => b.length).sort(), [1, 2]);
  assert.equal(placed([{ ...row(0), high: 0.2, face: { s0: 0.9, s1: 0.95, z0: 0, z1: 0.2 } }]), null);
});
test('a letter faces the way it is thinnest, also where its sides are larger than its front', () => {
  const slab = (x0, x1, y0, y1, d) => { // a box from z = 0 to d, without its back
    const q = (a, b, c, e) => [[a, b, c], [a, c, e]], P = (x, y, z) => [x, y, z];
    return [q(P(x0, y0, d), P(x1, y0, d), P(x1, y1, d), P(x0, y1, d)), q(P(x0, y0, 0), P(x0, y0, d), P(x0, y1, d), P(x0, y1, 0)), q(P(x1, y0, d), P(x1, y0, 0), P(x1, y1, 0), P(x1, y1, d))].flat();
  };
  const l = letter([...slab(0, 0.01, 0, 0.06, 0.02), ...slab(0.03, 0.04, 0, 0.06, 0.02), ...slab(0.01, 0.03, 0.025, 0.035, 0.02)]);
  assert.deepEqual(l.n.map(Math.abs), [0, 0, 1]);
});
test('words of one board whose letters face a hair apart keep their true distance to it, also far from the origin', () => {
  const X = 1000, turned = (tris, at, by) => tris.map(({ mat, t }) => ({ mat, t: t.map(([x, y, z]) => [x, y, z + (x - at) * by]) }));
  const tris = [...quad('SW_board', X - 1, X + 7, 0, 2, 0), ...word(X, 1), ...turned(word(X + 5, 1), X + 5.3, 0.0004)];
  const { all } = fit(tris, no); assert.equal(all.length, 2);
  for (const r of all) for (const l of r.word) for (const p of l.points) assert.ok(Math.abs(p[0] * r.n[0] + p[2] * r.n[2] - r.near - 0.02) < 0.003, `${p} is ${p[0] * r.n[0] + p[2] * r.n[2] - r.near} before its board`);
});
test('in a square of the town a board or a clock dial with the material of the letters is no word', () => {
  for (const mesh of ['BF_trim__UNVERIFIED_-1_0', 'SW_clock_bloomfield_esplanade_e_dial']) assert.ok(!isWord(kindOf('letter_', mesh)), mesh);
  for (const mesh of ['BF_letter__-1_0', 'BF_letter__UNVERIFIED_-1_0']) assert.ok(isWord(kindOf('letter_', mesh)), mesh);
  assert.ok(isWord(kindOf('SW_ccis_black_letters', 'SW_CCIS_letters')), 'on the campus the material says it');
});

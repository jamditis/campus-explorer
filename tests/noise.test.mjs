import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { cellDice, cellDiceGLSL, cellNoiseGLSL } from '../viewer/noise-math.js';

const root = new URL('../', import.meta.url), files = ['look.js', 'trees.js', ...readdirSync(new URL('viewer/', root)).filter(f => f.endsWith('.js')).map(f => `viewer/${f}`)];

test('no noise reads a corner that its neighbour cell rounds another way: a number from a sine is for one cell alone', () => {
  let found = 0;
  for (const f of files) {
    const text = readFileSync(new URL(f, root), 'utf8'), corners = new Set([...text.matchAll(/(\w+)\(\s*[a-z]\w* \+ (?:vec2\(|1\.0)/g)].map(m => m[1]).filter(n => !/^vec\d$/.test(n)));
    for (const name of corners) { found++; assert.doesNotMatch(text, new RegExp(`float ${name}\\(\\s*vec2 \\w+\\s*\\)\\s*\\{[^}]*\\bsin\\(`), `${f}: ${name}`); }
  }
  assert.ok(found >= 4, `value noise in ${found} places`);
});

test('the numbers of the cells: from 0 to 1, evenly, and none like its neighbours', () => {
  const N = 256, at = (x, y) => cellDice(x - 90, y - 4000); let sum = 0, square = 0; const share = new Array(10).fill(0), pair = [0, 0, 0];
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const v = at(x, y); assert.ok(v >= 0 && v < 1); sum += v; square += v * v; share[Math.floor(v * 10)]++;
    [[1, 0], [0, 1], [1, 1]].forEach(([i, j], k) => { pair[k] += (v - 0.5) * (at(x + i, y + j) - 0.5); });
  }
  const n = N * N; assert.ok(Math.abs(sum / n - 0.5) < 0.005); assert.ok(Math.abs(square / n - 1 / 3) < 0.005);
  for (const s of share) assert.ok(Math.abs(s / n - 0.1) < 0.006); for (const p of pair) assert.ok(Math.abs(p / n) * 12 < 0.02, `like its neighbour: ${p / n * 12}`);
});

test('the shader\'s text and the page\'s share their numbers', () => {
  const glsl = cellDiceGLSL('x'); for (const k of ['1597334673', '3812015801', '2246822519', '3266489917']) { assert.ok(glsl.includes(`${k}u`)); assert.ok(cellDice.toString().includes(k)); }
});

test('the noise in one step has the numbers of the four cells', () => {
  const K = [1597334673, 3812015801], glsl = cellNoiseGLSL('x'); for (const k of [...K, 2246822519, 3266489917]) assert.ok(glsl.includes(`${k}u`));
  const one = n => { n = Math.imul(n ^ (n >>> 15), 2246822519); n = Math.imul(n ^ (n >>> 13), 3266489917); return (n >>> 8) / 16777216; };
  for (const [x, y] of [[0, 0], [-1, -1], [-90, 4000], [123456, -98765]]) {
    const ax = Math.imul(x, K[0]), ay = Math.imul(y, K[1]), bx = ax + K[0] | 0, by = ay + K[1] | 0;
    assert.deepEqual([ax ^ ay, bx ^ ay, ax ^ by, bx ^ by].map(one), [cellDice(x, y), cellDice(x + 1, y), cellDice(x, y + 1), cellDice(x + 1, y + 1)]);
  }
});

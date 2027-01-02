import { test } from 'node:test';
import assert from 'node:assert/strict';
import { FLAT, GRAVEL, RECIPES, WEAR_GLSL, roofAge, wearDice } from '../viewer/wear-math.js';
import { SURFACES } from '../viewer/surfaces.js';

test('the patches of a lawn have no favourite tone, no rows and no repeat over the town', () => {
  const N = 500, at = (x, y) => wearDice(x - 250, y + 800); // cells of 8 m: 4 km
  let sum = 0, square = 0; const beside = [0, 0, 0, 0], steps = [[1, 0], [0, 1], [1, 1], [64, 0]];
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const v = at(x, y) - 0.5; sum += v; square += v * v; steps.forEach(([i, j], k) => { beside[k] += v * (at(x + i, y + j) - 0.5); });
  }
  assert.ok(Math.abs(sum / N / N) < 0.005, `mean ${sum / N / N}`);
  assert.ok(Math.abs(square / N / N - 1 / 12) < 0.003, `spread ${square / N / N}`);
  beside.forEach((b, k) => assert.ok(Math.abs(b / square) < 0.02, `cells ${steps[k]} apart go together: ${b / square}`));
});

test('each recipe is drawn by a function that the shader has, and a row gives only strengths that its recipe reads', () => {
  /** How many arguments stand between the outer brackets. */
  const count = list => { let deep = 0, n = 0; for (const c of list) { if (c === '(') deep++; if (c === ')') deep--; if (c === ',' && deep === 1) n++; } return n + 1; };
  for (const [name, { numbers, call }] of Object.entries(RECIPES)) {
    const taken = new RegExp(` ${/^\w+/.exec(call)[0]}(\\([^)]*\\))`).exec(WEAR_GLSL); assert.ok(taken, name); assert.equal(count(call), count(taken[1]), name); assert.ok(numbers.length <= 4, 'they travel in one vec4');
  }
  for (const { kind, wear } of Object.values(SURFACES)) if (wear) for (const k of Object.keys(wear)) assert.ok(k === 'recipe' ? RECIPES[wear.recipe] : RECIPES[wear.recipe].numbers.includes(k), `${kind}: ${k}`);
});

test('no flat roof stays white, an old one is darker than a new one, and a dark roof fades with its age', () => {
  const light = ([r, g, b]) => 0.2126 * r + 0.7152 * g + 0.0722 * b, white = seed => light(roofAge(0.9, 0.9, 0.9, seed)), tar = seed => light(roofAge(0.03, 0.03, 0.03, seed));
  assert.ok(white(0) < 0.75 && white(1) < 0.6 * white(0)); assert.ok(tar(0) === light([0.03, 0.03, 0.03]) && tar(1) > 1.8 * tar(0));
  assert.equal(roofAge(0.5, 0.4, 0.3, 0)[3], true); assert.equal(roofAge(0.9, 0.9, 0.9, 0.1)[3], false);
  assert.ok(180 < GRAVEL && GRAVEL / 255 < FLAT, 'gravel is no way of a sheet, and still a flat roof');
});

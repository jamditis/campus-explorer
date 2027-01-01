import { test } from 'node:test';
import assert from 'node:assert/strict';
import { WORN, wearDice } from '../viewer/wear-math.js';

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

test('only the surfaces of a town wear: the campus has its own paint sheets', () => {
  const is = name => Object.keys(WORN).filter(k => WORN[k].test(name));
  assert.deepEqual(is('SW_asphalt_painted_bloomfield'), ['road']);
  assert.deepEqual(is('drive_worn'), ['road', 'yard']);
  assert.deepEqual(is('kerb'), ['kerb']);
  for (const campus of ['SW_asphalt_painted_yogidrive_p014_1', 'WS173_driveway_asphalt_aged_UNVERIFIED', 'SW_asphalt_drive_over_road', 'SW_metal_delta_island_kerb']) assert.deepEqual(is(campus), [], campus);
});

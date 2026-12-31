// The joints of the town's concrete walks (viewer/walk-math.js): where they lie, and that the shader says the same numbers.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { HALF, NAMED, SQUARE, WALK_GLSL, toJoint, unpack } from '../viewer/walk-math.js';

test('the way of the kerb and the breadth of the walk come back from one number', () => {
  for (const turn of [0, 1, 45, 90, 179]) for (const broad of [false, true]) {
    const way = (turn + 180 * broad) / 360, stored = Math.round(way * 65535) / 65535;
    assert.deepEqual(unpack(stored), { turn, broad });
  }
});

test('a slim walk has joints across it alone, a broad one along the kerb too', () => {
  const east = 0, broad = 180 / 360;
  assert.ok(toJoint(SQUARE, 0.4, east) < 1e-9);
  assert.ok(Math.abs(toJoint(SQUARE / 2, 0, east) - SQUARE / 2) < 1e-9);
  assert.ok(toJoint(SQUARE / 2, SQUARE, broad) < 1e-9);
  const c = Math.SQRT1_2 * SQUARE; // north-east on the plan: x grows and z falls
  assert.ok(toJoint(c, -c, 45 / 360) < 1e-9);
});

test('the shader has the same measures, and only the walks of squares ask for it', () => {
  assert.ok(WALK_GLSL.includes(`/ ${SQUARE}`) && WALK_GLSL.includes(String(HALF)));
  assert.ok(NAMED.test('BF_walk_squares_7') && !NAMED.test('BF_sidewalk'));
  const look = readFileSync(new URL('../look.js', import.meta.url), 'utf8');
  assert.ok(look.includes('attribute float _way') && look.includes("'_squares'"));
});

import test from 'node:test';
import assert from 'node:assert/strict';
import { layerGains, roadDistance, streetSegments, loopBounds, joinSeam, smoothstep } from '../viewer/sound-math.js';

const near = (a, b, eps = 1e-6) => assert.ok(Math.abs(a - b) <= eps, `${a} != ${b}`);

test('smoothstep clamps and eases', () => {
  near(smoothstep(0, 10, -5), 0); near(smoothstep(0, 10, 15), 1); near(smoothstep(0, 10, 5), 0.5);
});

test('day: birds, no insects; night: insects, no birds; both at dusk', () => {
  const day = layerGains({ elevation: 30, height: 2, road: 500 });
  near(day.birds, 0.55); near(day.insects, 0);
  const night = layerGains({ elevation: -20, height: 2, road: 500 });
  near(night.birds, 0); near(night.insects, 0.5);
  const dusk = layerGains({ elevation: -3, height: 2, road: 500 });
  assert.ok(dusk.birds > 0.05 && dusk.insects > 0.05);
});

test('nature layers fade with height; wind rises', () => {
  const low = layerGains({ elevation: 30, height: 2, road: 500 }), high = layerGains({ elevation: 30, height: 450, road: 500 });
  near(high.birds, 0); assert.ok(high.wind > low.wind); near(low.wind, 0.16);
});

test('traffic rises near a street and is quieter at night', () => {
  const at = road => layerGains({ elevation: 30, height: 2, road }).traffic;
  near(at(5), 0.5); assert.ok(at(50) < at(5) && at(400) < at(50)); assert.ok(at(1e6) >= 0.05);
  near(layerGains({ elevation: -30, height: 2, road: 5 }).traffic, 0.25);
  near(at(Infinity), 0.05, 1e-3);
});

test('street segments and distance to them', () => {
  const paths = { nodes: [0, 0, 10, 0, 0, 50], edges: [[0, 1, 4, 0], [0, 2, 0, 0]], flags: { street: 4 } };
  const segs = streetSegments(paths);
  assert.deepEqual([...segs], [0, 0, 10, 0]);
  near(roadDistance(5, 3, segs), 3); near(roadDistance(13, 4, segs), 5);
  assert.equal(roadDistance(0, 0, new Float32Array(0)), Infinity);
});

test('loop bounds skip encoder silence at both ends only', () => {
  const d = new Float32Array([0, 0, 0.5, 0, -0.5, 0.2, 0, 0]);
  assert.deepEqual(loopBounds(d), { start: 2, end: 6 });
  assert.deepEqual(loopBounds(d, 1), { start: 1, end: 7 });
});

test('the seam ramp makes the last sample meet the first, leaving the rest', () => {
  const d = new Float32Array([0, 0.4, 0.1, 0.1, 0.1, 0.1, -0.5, 0]);
  joinSeam(d, { start: 1, end: 7 }, 2);
  near(d[6], 0.4); near(d[5], 0.1 + 0.45); near(d[4], 0.1); near(d[1], 0.4);
});

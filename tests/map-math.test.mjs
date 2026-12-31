import test from 'node:test';
import assert from 'node:assert/strict';
import { drawnSpan, mapView, atRim, room, iconOf } from '../viewer/map-math.js';

const near = (a, b) => a.forEach((v, i) => assert.ok(Math.abs(v - b[i]) < 1e-6, `${a} is not ${b}`));

test('the drawn map stops zooming out', () => {
  assert.equal(drawnSpan('walk', 5000), 200);
  assert.equal(drawnSpan('orbit', 100), 260);
  assert.equal(drawnSpan('orbit', 1e6), 900);
  assert.equal(drawnSpan('orbit', NaN), 260);
});
test('a point goes to the map and back, by the function and by the matrix, on a turned map with the visitor low on it', () => {
  const v = mapView({ x: 10, z: 7000, span: 200, w: 400, h: 400, turn: 0.7, ay: 0.64 }), [u, w] = v.to(60, 6960), p = v.from(u, w), [a, b, c, d, e, f] = v.matrix;
  near([p.x, p.z], [60, 6960]); near([a * 60 + c * 6960 + e, b * 60 + d * 6960 + f], [u, w]);
  near(v.to(10, 7000), [200, 256]);
});
test('a map turned against the heading has the way ahead at the top', () => {
  const heading = Math.PI / 2, v = mapView({ x: 0, z: 0, span: 100, w: 100, h: 100, turn: -heading }); // looking east
  near(v.to(10, 0), [50, 40]);
});
test('what lies outside stands at the rim, on the way to it', () => {
  const v = mapView({ x: 0, z: 0, span: 100, w: 100, h: 100 });
  assert.equal(atRim(v.to(10, 10), v, 5).out, false);
  const e = atRim(v.to(500, 0), v, 5); near([e.u, e.v, e.angle], [95, 50, 0]); assert.ok(e.out);
  const low = mapView({ x: 0, z: 0, span: 100, w: 100, h: 100, ay: 0.64 }), c = atRim(low.to(-300, 200), low, 5, true);
  assert.ok(c.out && Math.abs(Math.hypot(c.u - 50, c.v - 50) - 45) < 1e-6);
});
test('names do not lie on each other, and a name without room takes none', () => {
  const r = room(); assert.ok(r.take([0, 0, 10, 10])); assert.equal(r.take([20, 0, 30, 10], [5, 5, 8, 8]), false); assert.ok(r.take([20, 0, 30, 10]));
});
test('known places have a picture and plain halls none', () => {
  assert.equal(iconOf({ name: 'Sprague Library', kind: 'building' }), 'book'); assert.equal(iconOf({ name: 'Lot 45', kind: 'parking' }), 'parking'); assert.equal(iconOf({ name: 'Blanton Hall', kind: 'building' }), null);
});

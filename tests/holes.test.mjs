import assert from 'node:assert/strict';
import { register } from 'node:module';
import test from 'node:test';

register('./three-hook.mjs', import.meta.url);
const { floors, holes, judge, spots, world } = await import('../tools/web-export/holes_geom.mjs');

// a walk along north = 0, over a floor of 2 m squares from -30 to 30; `gone` squares are left out, `roof` lies 5 m up
const GRAPH = { nodes: [-10, 0, 10, 0], edges: [[0, 1, 0]] };
function place({ gone = () => false, roof = false } = {}) {
  const t = [];
  const quad = (x, y, side, z) => t.push(x, y, z, x + side, y, z, x + side, y + side, z, x, y, z, x + side, y + side, z, x, y + side, z);
  for (let x = -30; x < 30; x += 2) for (let y = -30; y < 30; y += 2) if (!gone(x, y)) quad(x, y, 2, 0);
  if (roof) quad(-30, -30, 60, 5);
  const positions = new Float32Array(t), ground = new Uint8Array(positions.length / 9).fill(1);
  if (roof) ground.fill(0, ground.length - 2);
  return { bvh: world(positions), ground };
}
const seen = p => holes(p.bvh, p.ground, spots(GRAPH));
const pit = (x, y) => x === 0 && y === 4; // 0..2 east, 4..6 north

test('a whole floor has no hole', () => assert.deepEqual(seen(place()), []));

test('ground that is missing beside the walk is a hole, under a roof too', () => {
  for (const roof of [false, true]) {
    const [h, ...more] = seen(place({ gone: pit, roof }));
    assert.equal(more.length, 0);
    assert.ok(Math.hypot(h.x - 1, h.y - 5) < 1.5, `${h.x}, ${h.y}`);
    assert.ok(h.rays >= 12 && h.spots > 1);
    assert.equal(h.z, 0);
    assert.equal(h.eye[2], 1.65);
  }
});

test('a roof without ground is no floor to stand on', () => {
  const { bvh, ground } = place({ roof: true });
  assert.deepEqual(floors(bvh, ground, [1, 1]).map(f => f.z), [0]);
});

test('a known hole is not new, and one that is closed leaves the list', () => {
  const found = seen(place({ gone: pit }));
  assert.equal(judge(found, []).fresh.length, 1);
  assert.deepEqual(judge(found, [[1, 5]]), { fresh: [], gone: [] });
  const { fresh, gone } = judge(found, [[-20, -20]]);
  assert.equal(fresh.length, 1);
  assert.deepEqual(gone, [[-20, -20]]);
});

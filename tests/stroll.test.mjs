import test from 'node:test'; import assert from 'node:assert/strict';
import { strollStep } from '../viewer/stroll-math.js';
const walk = (to, yaw = 0, wall = null) => { // a walker without walls, or one that stops at z = wall
  const at = { x: 0, z: 0 }, way = {}; let s, t = 0, ran = false, pitch = 0;
  while ((s = strollStep(way, at, to, { yaw, pitch }, 1 / 60)) && t < 60) {
    const k = (s.run ? 7 : 2.8) / 60; ran ||= s.run; yaw += s.turn; pitch += s.tilt; t += 1 / 60;
    at.x += (-Math.sin(yaw) * s.moveZ + Math.cos(yaw) * s.moveX) * k; at.z += (-Math.cos(yaw) * s.moveZ - Math.sin(yaw) * s.moveX) * k; if (wall !== null) at.z = Math.max(wall, at.z);
  }
  return { at, yaw, pitch, t, ran };
};
test('a tap leads the walker there and the view comes round', () => {
  for (const [x, z] of [[0, -5], [4, 1], [-3, 3], [0, 6]]) { const { at, yaw } = walk({ x, z, near: 0.3 }); assert.ok(Math.hypot(at.x - x, at.z - z) <= 0.31, `${x} ${z}`); assert.ok(Math.cos(yaw - Math.atan2(-x, -z)) > 0.9 || Math.hypot(x, z) < 3.2, `faces ${x} ${z}`); }
});
test('a far one is run to, a near one walked to', () => { assert.equal(walk({ x: 0, z: -20, near: 0.3 }).ran, true); assert.equal(walk({ x: 0, z: -6, near: 0.3 }).ran, false); });
test('a wall in the way ends it within a second', () => { const { at, t } = walk({ x: 0, z: -8, near: 0.3 }, 0, -2); assert.equal(at.z, -2); assert.ok(t < 2, `${t}`); });
test('before a card the walker turns to it also when they stand there already', () => { const { at, yaw, pitch } = walk({ x: 1, z: 0, near: 1.2, face: true, tilt: -0.6 }); assert.ok(Math.abs(pitch + 0.6) < 0.07); assert.ok(Math.hypot(at.x, at.z) < 0.01); assert.ok(Math.abs(yaw + Math.PI / 2) < 0.07, `${yaw}`); });

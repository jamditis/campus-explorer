import test from 'node:test';
import assert from 'node:assert/strict';
import { mul, compose, apply } from '../tools/web-export/mat4.mjs';

const near = (a, b, e = 1e-6) => a.every((v, i) => Math.abs(v - b[i]) < e);

test('compose and mul follow glTF: translation, unit quaternion, scale, column-major', () => {
  const q = [0, Math.SQRT1_2, 0, Math.SQRT1_2]; // 90 degrees about y: x -> -z
  const m = compose([1, 2, 3], q, [2, 2, 2]);
  assert.ok(near(apply(m, [1, 0, 0]), [1, 2, 1]));
  const p = mul(compose([10, 0, 0]), m); // parent moves the child
  assert.ok(near(apply(p, [1, 0, 0]), [11, 2, 1]));
  assert.ok(near(mul(compose(), m), m));
});

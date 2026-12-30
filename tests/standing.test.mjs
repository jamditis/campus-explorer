import test from 'node:test';
import assert from 'node:assert/strict';
import { long, Things } from '../tools/web-export/standing.mjs';

// a box from (x, y, z) with sides a, b, c, as triangles
const box = (x, y, z, a, b, c) => {
  const p = [0, 1, 2, 3, 4, 5, 6, 7].map(i => [x + (i & 1) * a, y + (i >> 1 & 1) * b, z + (i >> 2) * c]);
  return [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]].flatMap(([i, j, k, l]) => [[p[i], p[j], p[k]], [p[i], p[k], p[l]]]);
};

test('a lamp of three parts is one thing, with its foot at the bottom', () => {
  const t = new Things();
  t.add('post', box(0, 0, 5, 0.1, 0.1, 3)); t.add('head', box(-0.1, -0.1, 8, 0.3, 0.3, 0.4)); t.add('foot', box(-0.05, -0.05, 4.9, 0.2, 0.2, 0.1));
  t.add('bin', box(3, 0, 5, 0.5, 0.5, 1));
  const g = t.groups().sort((a, b) => b.ids.length - a.ids.length);
  assert.deepEqual(g.map(x => x.ids.length), [3, 1]);
  assert.ok(Math.abs(g[0].foot[0] - 0.05) < 1e-9 && g[0].foot[2] === 4.9 && !g[0].fixed);
});

test('what touches a wall stays with it, and what stands beside it does not', () => {
  const t = new Things(), wall = box(0, 1, 0, 10, 0.3, 3);
  t.build(wall);
  t.add('sconce', box(2, 0.9, 1, 0.1, 0.1, 0.2)); t.add('bench', box(5, -1, 0, 1.5, 0.5, 0.5));
  assert.ok(long([[0, 10], [1, 1.3], [0, 3]]));
  assert.deepEqual(Object.fromEntries(t.groups().map(g => [g.ids[0], g.fixed])), { sconce: true, bench: false });
});

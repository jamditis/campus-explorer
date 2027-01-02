// viewer/tree-chart-math.js: the chart of the trees that are drawn. No browser.
import test from 'node:test';
import assert from 'node:assert/strict';
import { treeChart } from '../viewer/tree-chart-math.js';

const at = (c, x, z, n) => { const i = Math.floor((x - c.box[0]) / c.box[2] * c.size), j = Math.floor((z - c.box[1]) / c.box[3] * c.size); return i < 0 || j < 0 || i >= c.size || j >= c.size ? 0 : c.data[2 * (j * c.size + i) + n]; };
const wood = Array.from({ length: 400 }, (_, i) => [(i % 20) * 6, Math.floor(i / 20) * 6, 5]);

test('the floor of a wood is covered, that of a lone tree less than half, and a lawn not at all', () => {
  const c = treeChart([...wood, [300, 60, 5]], null, 512);
  assert.equal(at(c, 60, 60, 0), 255);
  const lone = at(c, 300, 60, 0); assert.ok(lone > 60 && lone < 128, `${lone}`);
  assert.equal(at(c, 320, 60, 0), 0); assert.equal(at(c, 220, 60, 0), 0);
});

test('round the drawn trees all are known to be drawn; that ends softly and before the chart does', () => {
  const c = treeChart(wood, null, 512); let last = 255, steepest = 0;
  assert.equal(at(c, 60, 60, 1), 255); assert.equal(at(c, 60, 125, 1), 255);
  for (let z = 115; z < 400; z += 2) { const v = at(c, 60, z, 1); steepest = Math.max(steepest, last - v); last = v; }
  assert.equal(last, 0); assert.ok(steepest < 32, `${steepest}`);
  for (let k = 0; k < c.size; k++) for (const o of [k, (c.size - 1) * c.size + k, k * c.size, k * c.size + c.size - 1]) assert.deepEqual([c.data[2 * o], c.data[2 * o + 1]], [0, 0]);
});

test('the trees of the land round them count where all of those are drawn, as far as the chart goes', () => {
  const beside = []; for (let x = -3000; x < 3000; x += 30) for (let z = -3000; z < 3000; z += 30) beside.push([x, z, 5]);
  const c = treeChart(wood, beside, 512);
  assert.equal(at(c, 60, -300, 1), 255); assert.ok(at(c, 60, -300, 0) < 255);
  const share = treeChart(wood, beside, 512, false); assert.equal(at(share, 60, -300, 1), 0, 'a share of them: crowns are painted between'); assert.equal(at(share, 60, -300, 0), at(c, 60, -300, 0), 'and their leaves lie');
  for (let k = 0; k < c.size; k++) for (const o of [k, (c.size - 1) * c.size + k, k * c.size, k * c.size + c.size - 1]) assert.deepEqual([c.data[2 * o], c.data[2 * o + 1]], [0, 0]);
});

test('no tree, no chart; a tree smaller than a spot still shows', () => {
  assert.equal(treeChart([]), null);
  const c = treeChart([[0, 0, 0.4], [4000, 4000, 0.4]], null, 512); assert.ok(at(c, 0, 0, 0) > 0);
});

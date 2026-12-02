import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cellId, meet, sumCells } from '../tools/web-export/cells.mjs';

test('a box meets the held cells as a walk over its cells says', () => {
  const held = [[-3, 2], [0, 0], [4, -5], [4, 2]], keys = new Set(held.map(([x, y]) => cellId(x, y)));
  const g = sumCells(keys);
  for (let x0 = -5; x0 <= 6; x0++) for (let x1 = x0; x1 <= 6; x1++) for (let y0 = -7; y0 <= 4; y0++) for (let y1 = y0; y1 <= 4; y1++) {
    const walk = held.some(([x, y]) => x >= x0 && x <= x1 && y >= y0 && y <= y1);
    assert.equal(meet(g, x0, x1, y0, y1), walk, `${x0}..${x1}, ${y0}..${y1}`);
  }
});

test('no cells: no box meets', () => assert.equal(meet(sumCells(new Set()), -1e4, 1e4, -1e4, 1e4), false));

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { BOOKS, CARPET, ROW, booksPixels, carpetPixels } from '../viewer/library-math.js';

test('books: a board at the foot of each row, books over it, and the dark under the next one', () => {
  const p = booksPixels(), n = BOOKS.px, high = n / BOOKS.rows, grey = (x, y) => p[(y * n + x) * 4];
  assert.equal(BOOKS.size, BOOKS.rows * ROW);
  for (let row = 0; row < BOOKS.rows; row++) {
    const foot = Math.round(row * high);
    for (const x of [0, 300, 700, n - 1]) { assert.equal(grey(x, foot + 2), 150); assert.equal(grey(x, Math.round(foot + high) - 2), 22); }
    const backs = new Set(); for (let x = 0; x < n; x++) { const k = ((foot + 60) * n + x) * 4; backs.add(`${p[k] >> 4},${p[k + 1] >> 4},${p[k + 2] >> 4}`); }
    assert.ok(backs.size > 12, `${backs.size} colours in row ${row}`);
  }
});

test('books: the library shelves stand where the picture has its boards', async () => {
  const { readFileSync } = await import('node:fs');
  const [{ top }] = JSON.parse(readFileSync(new URL('../blender/scripted/libraryinside/interior.json', import.meta.url))).interiors;
  assert.ok(Math.abs(top / ROW - Math.round(top / ROW)) < 1e-6, `the floor at ${top} is no multiple of ${ROW}`);
});

test('carpet: a mid-grey mean, and its streaks turn from tile to tile', () => {
  const p = carpetPixels(), n = CARPET.px, one = n / CARPET.tiles, at = (x, y) => p[(y * n + x) * 4];
  let sum = 0; for (let i = 0; i < p.length; i += 4) sum += p[i];
  assert.ok(Math.abs(sum / (n * n) - 160) < 6, `the mean is ${sum / (n * n)}`);
  const spread = (i, along) => { const lines = []; for (let a = 0; a < one; a++) { let s = 0; for (let b = 0; b < one; b++) s += along ? at(i * one + a, b) : at(i * one + b, a); lines.push(s / one); } return Math.max(...lines) - Math.min(...lines); };
  assert.ok(spread(0, true) > 3 * spread(0, false)); assert.ok(spread(1, false) > 3 * spread(1, true));
});

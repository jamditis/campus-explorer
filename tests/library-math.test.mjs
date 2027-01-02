import { test } from 'node:test';
import assert from 'node:assert/strict';
import { BOOKS, CARPET, LOOPS, ROW, VINYL, booksPixels, carpetPixels, loopsPixels, vinylPixels } from '../viewer/library-math.js';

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

test('loops and vinyl: a mid-grey mean, no visible edge where they repeat, the loops rougher than the polished floor', () => {
  const read = (p, n) => { let sum = 0, rough = 0, seam = 0; const at = (x, y) => p[(y * n + x) * 4];
    for (let y = 0; y < n; y++) { for (let x = 0; x < n; x++) sum += at(x, y); for (let x = 0; x + 2 < n; x += 2) rough += Math.abs(at(x, y) - at(x + 2, y)); seam += Math.abs(at(n - 1, y) - at(0, y)); }
    return { mean: sum / (n * n), rough: rough / (n * (n / 2 - 1)), seam: seam / n }; };
  const loops = read(loopsPixels(), LOOPS.px), vinyl = read(vinylPixels(), VINYL.px);
  for (const [name, r] of Object.entries({ loops, vinyl })) { assert.ok(Math.abs(r.mean - 160) < 8, `${name}: the mean is ${r.mean}`); assert.ok(r.seam < 1.5 * r.rough + 2, `${name}: a seam of ${r.seam} beside ${r.rough}`); }
  assert.ok(loops.rough > 2 * vinyl.rough, `${loops.rough} and ${vinyl.rough}`);
});

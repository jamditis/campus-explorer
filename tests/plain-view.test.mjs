import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { CODE, COVER, OUT, covers, ROWS, SHEET, farOut, rowPiece, rowPixels, rowShown, rowTop, pastCrowns, stripHalf } from '../viewer/skyline-math.js';
import { VERTEX_MAIN, COLOUR, NORMAL, LAMP_VERTEX } from '../viewer/skyline-glsl.js';

const near = (a, b, tol) => assert.ok(Math.abs(a - b) <= tol, `${a} is not within ${tol} of ${b}`);
const { data, wide, high } = rowPixels();
const [WOOD, HOUSES, TOWN] = [0, 1, 2], part = wide / 3;
/** The four values of a pixel of one kind's part, 0 to 1. */
const at = (kind, x, y) => [0, 1, 2, 3].map(c => data[(y * wide + kind * part + x) * 4 + c] / 255);
function mean(kind, of, from = 0, to = high) {
  let sum = 0;
  for (let y = from; y < to; y++) for (let x = 0; x < part; x++) sum += of(at(kind, x, y));
  return sum / part / (to - from);
}

test('the picture of rows holds a wood, houses under trees and a town, side by side', () => {
  assert.deepEqual([wide, high], [3 * ROWS.long * ROWS.perMetre, ROWS.high]);
  assert.ok(Math.log2(wide / 3) % 1 === 0 && Math.log2(high) % 1 === 0, 'smaller levels without a seam between the parts');
  const walls = [WOOD, HOUSES, TOWN].map(k => mean(k, ([r, g, , a]) => (r + g ? a * g / (r + g) : 0)) / mean(k, v => v[3]));
  assert.equal(walls[WOOD], 0);
  assert.ok(walls[HOUSES] > 0.15 && walls[HOUSES] < 0.4, `trees hide most of a suburb's houses: ${walls[HOUSES]}`);
  assert.ok(walls[TOWN] > 0.75, `${walls[TOWN]}`);
  assert.deepEqual(rowPixels().data, data, 'the same every time');
});

test('a row stands on the ground without a gap and thins out at its top', () => {
  for (const k of [WOOD, HOUSES, TOWN]) {
    assert.ok(mean(k, v => v[3], 0, 8) > 0.88, `foot of ${k}`);
    assert.ok(mean(k, v => v[3], high - 4) < 0.45, `top of ${k}`);
  }
});

test('lamps burn only in walls, in few windows, and the colours are laid on by cover', () => {
  assert.equal(mean(WOOD, v => v[2]), 0);
  for (const k of [HOUSES, TOWN]) {
    const lit = mean(k, v => v[2] > 0.2);
    assert.ok(lit > 0.005 && lit < 0.09, `${lit} of ${k}`);
    for (let y = 0; y < high; y += 3) for (let x = 0; x < part; x += 3) { const [r, g, b, a] = at(k, x, y); assert.ok(b <= g / 0.16 + 0.02 && r + g <= 1.25 * a + 0.01); }
  }
});

test('a high row has wider crowns, so a tree keeps its shape', () => {
  assert.equal(rowPiece(WOOD, 100, ROWS.tall[WOOD]), 100);
  assert.equal(rowPiece(WOOD, 100, 2 * ROWS.tall[WOOD]), 50);
});

test('a row ends in the round of a crown, not in a cut, and a town\'s in its last wall', () => {
  assert.equal(rowTop(0), 0); assert.equal(rowTop(ROWS.round), 1); assert.equal(rowTop(80), 1);
  assert.ok(rowTop(1) > 0.4 && rowTop(1) < 0.8);
  assert.equal(rowTop(0, TOWN), 1);
});

test('a row goes before the camera comes to it, and from steeply above', () => {
  assert.equal(rowShown(SHEET.near[0]), 0);
  assert.equal(rowShown(3000, 0.05), 1);
  assert.equal(rowShown(600, 100 / 600), rowShown(600, 0.1), 'a drone over the campus sees them whole');
  assert.equal(rowShown(1500, 540 / 1500), 0, 'from 600 m up the near ones would lie there like cards');
  for (let d = 200; d < 500; d += 10) assert.ok(rowShown(d + 10) - rowShown(d) < 0.09);
});

test('the plain is drawn as the campus near by and as the skyline far out', () => {
  assert.equal(farOut(OUT[0]), 0); assert.equal(farOut(2000), 0); assert.equal(farOut(17000), 1);
  assert.ok(farOut(8000) > 0.1 && farOut(8000) < 0.5);
});

test('from the ridge the bright lamps shine past the leaves and the faint ones do not; from the air all do', () => {
  assert.equal(pastCrowns(1, 0), 1);
  assert.ok(pastCrowns(0.3, 0.01) < 0.05 && pastCrowns(0.3, 0.01, 1) > 2 * pastCrowns(0.3, 0.01), 'more when the crowns are bare');
  near(pastCrowns(0.3, 0.3), 0.3, 1e-9);
});

test('a crossbar is wider than a mast\'s own byte holds', () => {
  near(stripHalf(128 + 45), 0.9, 1e-9); near(stripHalf(128 - 45), -0.9, 1e-9);
  assert.ok(stripHalf(255, 18) > 7 && stripHalf(255, 255) > 60);
});

test('the viewer reads the files\' codes as the tool writes them', () => {
  const py = readFileSync(new URL('../tools/skyline/glb.py', import.meta.url), 'utf8');
  const [, row, tall, long, , ground, bar] = py.match(/^ROW_USE, TALLEST, LONGEST, KIND, GROUND, BAR = (\d+), ([\d.]+), ([\d.]+), (\d+), ([\d.]+), ([\d.]+)$/m).map(Number);
  assert.deepEqual({ row, tall, long, ground, bar }, { row: CODE.row, tall: CODE.tall, long: CODE.long, ground: CODE.ground, bar: CODE.bar });
  // the hour and the weather change values only: nothing here is compiled again
  for (const text of [VERTEX_MAIN, COLOUR, NORMAL, LAMP_VERTEX]) assert.ok(!/#(define|if)/.test(text));
});

test('the street lamps light the lowest floors, never a level roof', () => {
  const lines = COLOUR.split('\n').filter(l => /skLamps \+=.*exp\( - max\( skHigh/.test(l));
  assert.equal(lines.length, 1); assert.match(lines[0], /^\s*if \( ! mast && ! level \)/);
});

test('the solid buildings near enough for the depth buffer hide the lamps behind them, rows and masts do not', () => {
  // four triangles: a building at 2 km, a row and a mast beside it, a building past COVER
  const index = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11];
  const away = i => (i < 9 ? 2000 : COVER + 100), use = i => [CODE.home + 31, CODE.row + 1, CODE.mast, 5][Math.floor(i / 3)];
  assert.deepEqual(covers(index, away, use), [0, 1, 2]);
  assert.deepEqual(covers(index, i => away(i) + 4000 * (i === 2), use), [], 'whole faces only');
  const step = 170 * (COVER / 17000) ** 2; // metres between two depths there, in walk mode
  assert.ok(step < 12, `a lamp in the street before a house keeps clear of its wall: ${step}`);
});

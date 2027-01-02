import { test } from 'node:test';
import assert from 'node:assert/strict';
import { isWord } from '../tools/web-export/boards.mjs';
import { marked, raisedWords } from '../tools/web-export/raised.mjs';
import { CAP, SPREAD, distances, finder, front, isBar, packed, raster, shapesOf, shows } from '../tools/web-export/glyphs.mjs';

/** A front made of boxes [s0, s1, z0, z1], in its own bounds. */
function shape(...boxes) {
  const flat = boxes.flatMap(([a, b, c, d]) => [[[a, c], [b, c], [b, d]], [[a, c], [b, d], [a, d]]]), s = boxes.flatMap(b => b.slice(0, 2)), z = boxes.flatMap(b => b.slice(2));
  return { s0: Math.min(...s), s1: Math.max(...s), z0: Math.min(...z), z1: Math.max(...z), front: flat };
}
const H = (x = 0, k = 1, stroke = 0.2) => shape([x, x + stroke * k, 0, k], [x + (0.7 - stroke) * k, x + 0.7 * k, 0, k], [x + stroke * k, x + (0.7 - stroke) * k, 0.4 * k, 0.6 * k]), L = shape([0, 0.2, 0, 1], [0.2, 0.7, 0, 0.2]);

test('the front of a letter is what looks the way it faces, and its depth that of its foremost corner', () => {
  const at = (s, z, d) => [s, z, d], face = d => [[at(0, 0, d), at(1, 0, d), at(1, 1, d)], [at(0, 0, d), at(1, 1, d), at(0, 1, d)]], back = face(0).map(([a, b, c]) => [a, c, b]), side = [[at(0, 0, 0), at(0, 0, 0.1), at(0, 1, 0.1)]];
  const f = front([...face(0.1), ...back, ...side], [0, 0, 1]); assert.equal(f.front.length, 2); assert.equal(f.d, 0.1); assert.deepEqual([f.s0, f.s1, f.z0, f.z1], [0, 1, 0, 1]);
  assert.equal(front(side, [0, 0, 1]), null);
});
test('letters of one shape share a cell wherever they stand, however large or a little wider they are; others do not', () => {
  const wide = H(); wide.front = wide.front.map(t => t.map(([s, z]) => [s * 1.2, z])); wide.s1 *= 1.2;
  const shapes = shapesOf([H(), H(5, 3), H(1, 0.1), wide, L]); assert.equal(shapes.length, 2); const find = finder(shapes);
  assert.equal(find(H(9, 0.4)), 0); assert.equal(find(L), 1); assert.equal(find(shape([0, 0.7, 0, 0.2], [0.25, 0.45, 0.2, 1])), -1, 'a T on its head is neither');
  assert.equal(find(H(0, 1, 0.1)), -1, 'nor is a letter of thin strokes');
});
test('the bytes say how far the edge is: over a half inside, under it outside, nothing at the rim', () => {
  const s = H(), w = Math.round(0.7 * CAP), d = distances(s, w, CAP), wide = w + 2 * SPREAD, at = (x, y) => d[Math.round(SPREAD + y * CAP) * wide + Math.round(SPREAD + x * CAP)];
  assert.ok(at(0.1, 0.5) > 128); assert.ok(at(0.35, 0.15) < 128); assert.equal(d[0], 0); assert.equal(d.length, wide * (CAP + 2 * SPREAD)); assert.ok(shows(s, d, w, CAP));
});
test('a shape of fine lines is not for the sheet', () => {
  const t = 0.004, s = shape([0, t, 0, 1], [1 - t, 1, 0, 1], [0, 1, 0, t], [0, 1, 1 - t, 1]); assert.ok(!shows(s, distances(s, CAP, CAP), CAP, CAP));
});
test('a plain bar needs no picture', () => { assert.ok(isBar(shape([2, 2.1, 0, 1]))); assert.ok(!isBar(H())); });
test('the cells lie on the sheet and beside each other', () => {
  const sizes = Array.from({ length: 60 }, (_, i) => [10 + i % 7, 20 + i % 5]), { wide, high, cells } = packed(sizes, 128); assert.equal(high % 4, 0);
  cells.forEach(([x, y, w, h], i) => { assert.deepEqual([w, h], sizes[i]); assert.ok(x + w <= wide && y + h <= high); for (const [a, b, c, d] of cells.slice(0, i)) assert.ok(x + w <= a || a + c <= x || y + h <= b || b + d <= y); });
});
test('a raster has the letter the right way up', () => { const { on, w } = raster(L, 10); assert.equal(on[9 * w + w - 1], 1, 'its foot is in the last row'); assert.equal(on[w - 1], 0); });
test('a building marks the letters that keep their depth, by the keys of its materials', () => {
  const text = 'MATERIALS = {\n    "wall": ("brick", "hall_wall", "#aa0000", 0.9, 0),\n    "gold": ("metal", "hall_letter", "#c9a227", 0.4, 0.6),\n}\nRAISED = ("gold",)\n';
  assert.deepEqual(marked(text), ['SW_metal_hall_letter']); assert.deepEqual(marked('MATERIALS = {}'), []); assert.throws(() => marked('RAISED = ("gone",)'), /gone/);
  const all = raisedWords(new URL('../blender/scripted/', import.meta.url)); assert.ok(all.size >= 6); for (const name of all) assert.ok(isWord(name), `${name} is a material of words`);
});

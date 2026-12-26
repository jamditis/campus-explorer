// What stands for a square of the campus (viewer/square-math.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { pixelAngle } from '../viewer/level-math.js';
import { ROUGH, joinSquares, boxAway, squareAway, pixelsOf, reachOf, drawIn, bareOf, roughOf, asksOf, stepsOf, chooseFiles, comesFirst } from '../viewer/square-math.js';

const PHONE = pixelAngle(68, 1372), all = () => true; // a Galaxy S24 in the lite profile: the first level from 244 m, the second from 508, the last from 2 km
const errors = [0.12, 0.25, 1], box = (x, z) => [x, 0, z, x + 80, 20, z + 80];
const manifest = () => ({ tiles: ['a.glb', 'b.glb', 'clock.glb'].map(file => ({ file, center: [0, 0] })).concat({ file: 'skirt.glb' }),
  levels: { errors, squares: [{ at: [0, 0], tiles: ['a.glb', 'b.glb'], whole: ['clock.glb'], files: ['1.glb', '2.glb', '3.glb'], bytes: [30, 20, 10], cells: [0, 1, 2, 3].map(q => ({ q, box: box((q & 1) * 80 - 80, (q >> 1) * 80 - 80) })) }] } });
const square = () => { const m = manifest(); return joinSquares(m.tiles, m.levels)[0]; };
const awayFrom = (s, p) => s.cells.map(c => boxAway(c.box, p)), draw = (s, p, isIn) => { drawIn(s, awayFrom(s, p), PHONE, isIn).forEach((n, i) => { s.cells[i].now = n; }); return s.cells.map(c => c.now).join(' '); };

test('the tiles of a square know it, and one of no square, or of one with nothing to see, stands alone', () => {
  const m = manifest(); m.tiles.push({ file: 'trunks.glb', center: [160, 0] }, { file: 'gone.glb', center: [320, 0] }); m.levels.squares.push({ at: [1, 0], tiles: ['trunks.glb'], whole: [], files: ['4.glb'], bytes: [1], cells: [] }, { at: [9, 9], tiles: ['not here.glb'], files: [], bytes: [], cells: [{ q: 0, box: box(0, 0) }] });
  const [s, ...more] = joinSquares(m.tiles, m.levels), [a, b, clock, skirt, trunks, gone] = m.tiles; assert.equal(more.length, 0);
  assert.equal(a.square, s); assert.equal(b.square, s); assert.deepEqual(s.errors, [0, ...errors]); assert.deepEqual(s.files.map(f => [f.file, f.k, f.bytes, f.base]), [['1.glb', 1, 30, false], ['2.glb', 2, 20, false], ['3.glb', 3, 10, true]]);
  assert.ok(clock.alone && trunks.alone && gone.alone && !a.alone && !skirt.alone && !skirt.square);
});

test('a manifest without levels has no squares and nothing alone', () => { const { tiles } = manifest(); assert.deepEqual(joinSquares(tiles, undefined), []); assert.ok(tiles.every(t => !t.square && !t.alone)); });

test('distances go to the cells, in height too when the point has one', () => {
  const s = square(); assert.equal(squareAway(s, { x: 0, z: 0 }), 0); assert.equal(squareAway(s, { x: 180, z: 0 }), 100); assert.equal(squareAway(s, { x: 110, y: 60, z: 0 }), 50); assert.equal(boxAway(box(0, 0), { x: -30, y: 10, z: 120 }), 50);
  assert.equal(pixelsOf(0, 0, PHONE), 0); assert.equal(pixelsOf(undefined, 10, PHONE), Infinity); assert.ok(Math.abs(pixelsOf(0.12, reachOf(0.12, PHONE), PHONE) - 0.5) < 1e-9);
});

test('the full tiles draw a whole square or nothing of it', () => {
  const s = square(); assert.equal(draw(s, { x: 0, y: 2, z: 0 }, all), '0 0 0 0');
  assert.equal(draw(s, { x: 300, y: 2, z: 0 }, all), '0 0 0 0', 'its near cells are 220 m away'); assert.equal(draw(s, { x: 340, y: 2, z: 0 }, all), '1 1 1 1'); assert.equal(draw(s, { x: 650, y: 2, z: 0 }, all), '2 2 2 2', 'each cell for itself from here on'); assert.equal(draw(s, { x: 590, y: 2, z: 0 }, all), '2 2 2 2', 'held a little'); assert.equal(draw(square(), { x: 560, y: 2, z: 0 }, all), '2 1 2 1');
});

test('never nothing while something is in, and never two things', () => {
  const s = square(), near = { x: 0, y: 2, z: 0 }; assert.equal(draw(s, near, () => false), '-1 -1 -1 -1');
  assert.equal(draw(s, near, k => k === 3), '3 3 3 3'); assert.equal(draw(s, near, k => k > 1), '2 2 2 2'); assert.equal(draw(s, near, k => k > 0), '1 1 1 1', 'one of its tiles is still to come'); assert.equal(draw(s, near, all), '0 0 0 0');
  assert.equal(draw(s, { x: 700, y: 2, z: 0 }, k => k === 0 || k === 3), '0 0 0 0', 'finer than it need be, rather than coarser');
});

test('no level flips back and forth on a step back and forth', () => {
  for (let x = 90; x < 3000; x += 7) { const s = square(); draw(s, { x, y: 2, z: 0 }, all); draw(s, { x: x + 3, y: 2, z: 0 }, all); const was = draw(s, { x, y: 2, z: 0 }, all); for (let k = 0; k < 4; k++) assert.equal(draw(s, { x: x + (k % 2 ? 0 : 3), y: 2, z: 0 }, all), was, `${x}`); }
});

test('what a square would look like without its full tiles, and how rough it is in view', () => {
  const s = square(), at = awayFrom(s, { x: 260, z: 0 }), seen = [true, true, true, true]; // 180 m
  assert.ok(bareOf(s, at, PHONE, k => k === 0 || k === 3) > ROUGH); assert.ok(bareOf(s, at, PHONE, k => k !== 1) < ROUGH); assert.equal(bareOf(s, at, PHONE, k => k === 0), Infinity);
  assert.equal(roughOf(s, at, PHONE, seen), Infinity); assert.equal(roughOf(s, at, PHONE, seen.map(() => false)), 0); s.cells.forEach(c => { c.now = 3; }); assert.ok(roughOf(s, at, PHONE, seen) > ROUGH);
  s.cells.forEach(c => { c.now = 1; }); assert.equal(roughOf(s, awayFrom(s, { x: 0, z: 0 }), PHONE, seen), 0, 'the full tiles hold no first view');
});

test('a square asks for what its cells are to draw, for the first level where that is the full tiles, and for nothing where those stay', () => {
  const ask = (p, steps, stays) => asksOf(square(), awayFrom(square(), p), PHONE, steps, stays).join(' '), at = x => ({ x, z: 0 });
  assert.equal(ask(at(0)), '1 1 1 1'); assert.equal(ask(at(0), 0, true), '0 0 0 0'); assert.equal(ask(at(300), 0, true), '0 0 0 0', 'its far cells are not drawn by a level either'); assert.equal(ask(at(560)), '2 1 2 1');
  assert.equal(ask(at(560), 0, true), '2 1 2 1', 'a level is lighter than the full tiles that are in'); assert.equal(ask(at(2300)), '3 3 3 3');
  assert.equal(ask(at(560), 3), '2 2 2 2', 'a third coarser: from 382 m on'); assert.equal(ask(at(300), 5, true), '0 0 0 0', 'the full tiles are drawn as ever');
  const s = square(), far = awayFrom(s, at(1000)); s.cells.forEach(c => { c.want = 1; }); assert.equal(asksOf(s, far, PHONE).join(' '), '2 2 2 2'); assert.ok(s.cells.every(c => c.want === 1), 'it only reckons');
});

test('where the cap is short all levels are asked for a little coarser, and as fine as can be again when there is room', () => {
  const needs = scale => n => scale / 1.1 ** n; assert.equal(stepsOf(0, needs(90), 100), 0); assert.equal(stepsOf(0, needs(119), 100), 2); assert.equal(stepsOf(4, needs(90), Infinity), 0); assert.equal(stepsOf(6, needs(80), 100), 0);
  assert.equal(stepsOf(0, () => 1e9, 100), 14, 'not without end');
  let n = 0, changes = 0; for (let k = 0; k < 40; k++) { const now = stepsOf(n, needs(k % 2 ? 119 : 123), 100); if (now !== n) changes++; n = now; } assert.equal(changes, 1, 'a step back and forth changes nothing');
});

let id = 0; const file = (away, more) => ({ away, spare: away, holds: [[`f${id++}`, 10]], ...more }), names = list => [...list].map(f => f.away).sort((a, b) => a - b);
test('the memory of the levels has a cap: the nearest stay, the last level of all of them always, what nothing asks for while there is room', () => {
  const far = file(900, { base: true }), files = [file(300), file(100), file(200), far]; let c = chooseFiles(files, 30); assert.deepEqual(names(c.want), [100, 200, 900]); assert.deepEqual(names(c.cut), [300]); assert.deepEqual(c.drop, []);
  c = chooseFiles(files, 5); assert.deepEqual([...c.want], [far]); c = chooseFiles(files); assert.equal(c.want.size, 4);
  const spare = [file(Infinity, { here: true, spare: 700 }), file(Infinity, { here: true, spare: 50 })]; c = chooseFiles([...files, ...spare], 50); assert.ok(c.want.has(spare[1])); assert.deepEqual(c.drop, [spare[0]]);
  c = chooseFiles([...files, ...spare], 30); assert.deepEqual(c.drop, [spare[1], spare[0]].reverse(), 'the farthest first'); assert.equal(chooseFiles([file(Infinity)]).want.size, 0, 'nobody asks for it and it is not here');
  const next = [file(Infinity, { later: 90 }), file(Infinity, { later: 40, here: true })]; c = chooseFiles([...next, spare[0], ...files], 60); // the film's next shot: after all that is asked for now, before what only stays
  assert.deepEqual([...c.want].slice(-2), [next[1], next[0]]); assert.deepEqual(c.drop, [spare[0]]); c = chooseFiles([...next, ...files], 40); assert.deepEqual([c.cut, c.drop], [next.toReversed(), [next[1]]]);
  assert.ok(chooseFiles([file(400, { here: true }), file(100), file(110)], 20).drop.length === 1);
});

test('a picture that several files show counts once, and not for one that finds no place', () => {
  const brick = ['brick', 30], f = (away, n, ...more) => file(away, { holds: [[`g${away}`, n], ...more] }), near = [f(100, 5, brick), f(200, 5, brick), f(300, 5, brick)]; let c = chooseFiles(near, 45); assert.equal(c.want.size, 3); assert.equal(c.held, 45);
  c = chooseFiles([...near, f(400, 5)], 44); assert.deepEqual(names(c.want), [100, 200]); assert.equal(c.held, 40);
  c = chooseFiles([f(50, 40, brick), ...near], 60); assert.deepEqual([c.want.size, c.held], [0, 0], 'the brick of the first that does not fit counts for nobody');
});

test('two files at the edge of the cap do not take turns', () => {
  const a = file(100), b = file(100); let loads = 0, here = null;
  for (let k = 0; k < 20; k++) { a.away = k % 2 ? 100 : 106; b.away = 206 - a.away; a.here = here === a; b.here = here === b; const [now] = chooseFiles([a, b], 10).want; if (now !== here) loads++; here = now; } assert.equal(loads, 1);
});

test('the campus stands in outline first, then the roughest comes, and what is in view before the rest', () => {
  const base = (spare, seen) => ({ base: true, spare, seen, away: Infinity, off: Infinity }), f = (off, away, seen = true) => ({ off, away, seen });
  const list = [f(1, 300), f(9, 100, false), f(4, 200), base(500, false), base(900, true), base(100, true), f(4, 150), f(Infinity, 400), f(Infinity, 390)];
  assert.deepEqual([...list].sort(comesFirst).map(x => list.indexOf(x)), [5, 4, 3, 8, 7, 6, 2, 0, 1]);
});

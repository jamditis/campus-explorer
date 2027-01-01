import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { marksOn, markSizes } from '../viewer/map-marks.js';
import { parseSmallRooms, ROOM_COMES, ROOM_GOES, roomsFor, wayAt } from '../viewer/smallrooms-math.js';

const read = f => readFileSync(new URL(`../${f}`, import.meta.url));
const good = { id: 'a', place: 'town', door: [0, 5, 0], ring: [[0, 0], [4, 0], [4, 4]], y0: 5, y1: 8, file: 'a.glb', sha256: 'ab' };

test('a list with broken rooms, rooms of another place and a second of the same name gives the good ones', () => {
  const rooms = [good, { ...good }, { ...good, id: 'b', place: 'campus' }, { ...good, id: 'c', ring: [[0, 0]] }, { ...good, id: 'd', door: [0, null, 0] }, null, { ...good, id: 'e' }];
  assert.deepEqual(parseSmallRooms({ rooms }, 'town').map(r => r.id), ['a', 'e']);
  for (const broken of [null, {}, { rooms: 'no' }]) assert.deepEqual(parseSmallRooms(broken, 'town'), []);
});

test('a room comes for a walker near its door, stays until they are far, and is for nobody who does not walk', () => {
  const at = d => ({ x: d, z: 0 }), none = new Set(), has = new Set(['a']), ids = (p, h) => [...roomsFor([good], p, h)];
  assert.deepEqual(ids(at(ROOM_COMES + 1), none), []); assert.deepEqual(ids(at(ROOM_COMES - 1), none), ['a']);
  assert.deepEqual(ids(at(ROOM_GOES - 1), has), ['a']); assert.deepEqual(ids(at(ROOM_GOES + 1), has), []);
  assert.deepEqual(ids(null, has), []);
});

test('a thing goes its way, rests, comes back and rests, again and again', () => {
  const way = { seconds: 10, rest: 2 };
  assert.deepEqual([0, 5, 10, 11, 17, 22, 23, 24, 29].map(t => wayAt(t, way)), [0, 0.5, 1, 1, 0.5, 0, 0, 0, 0.5]);
});

test("each room of the list has its file, and a door of its name in the place's squares", () => {
  const { rooms } = JSON.parse(read('viewer/smallrooms.json')), town = JSON.parse(read('viewer/bloomfield.json'));
  assert.equal(parseSmallRooms({ rooms }, 'bloomfield').length, rooms.length);
  const names = town.squares.flatMap(({ file }) => { const b = read(`models/bloomfield/${file}`); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12))).nodes.map(n => n.extras?.door?.id).filter(Boolean); });
  for (const r of rooms) {
    const bytes = read(`models/rooms/${r.file}`);
    assert.equal(bytes.length, r.bytes); assert.equal(createHash('sha256').update(bytes).digest('hex'), r.sha256);
    assert.ok(names.includes(r.id), `${r.id}: no door`);
  }
});

test('the minimap marks the buildings in its view, and a small one less than a large one', () => {
  const at = x => ({ outline: [[x, 0], [x + 10, 0], [x + 10, 10]] }), e = { x0: -50, z0: -50 };
  assert.deepEqual(marksOn([at(0), at(45), at(80), { ...good }], e, 100), [at(0), at(45)]);
  const [far, near, nearer] = [2, 14, 60].map(markSizes);
  for (const key of ['line', 'light', 'alpha']) assert.ok(far[key] < near[key] && near[key] === nearer[key], key);
  for (const r of JSON.parse(read('viewer/smallrooms.json')).rooms) assert.ok(marksOn([r], { x0: r.door[0] - 50, z0: r.door[2] - 50 }, 100).length, r.id);
});

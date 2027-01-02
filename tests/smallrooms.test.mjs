import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { parseSmallRooms, ROOM_COMES, ROOM_GOES, roomsFor, wayAt } from '../viewer/smallrooms-math.js';

const read = f => readFileSync(new URL(`../${f}`, import.meta.url));
const good = { id: 'a', place: 'town', door: [0, 5, 0], ring: [[0, 0], [4, 0], [4, 4]], y0: 5, y1: 8, file: 'a.glb', sha256: 'ab' };

test('a list with broken rooms and a second of the same name gives the good ones of every place', () => {
  const rooms = [good, { ...good }, { ...good, id: 'b', place: 'campus' }, { ...good, id: 'c', ring: [[0, 0]] }, { ...good, id: 'd', door: [0, null, 0] }, null, { ...good, id: 'e' }, { ...good, id: 'f', place: null }];
  assert.deepEqual(parseSmallRooms({ rooms }).map(r => r.id), ['a', 'b', 'e']);
  for (const broken of [null, {}, { rooms: 'no' }]) assert.deepEqual(parseSmallRooms(broken), []);
});

test('a room comes for a walker near its door, stays until they are far, and is for nobody who does not walk', () => {
  const at = d => ({ x: d, z: 0 }), none = new Set(), has = new Set(['a']), ids = (p, h, place = 'town') => [...roomsFor([good], place, p, h)];
  assert.deepEqual(ids(at(ROOM_COMES + 1), none), []); assert.deepEqual(ids(at(ROOM_COMES - 1), none), ['a']);
  assert.deepEqual(ids(at(ROOM_GOES - 1), has), ['a']); assert.deepEqual(ids(at(ROOM_GOES + 1), has), []);
  assert.deepEqual(ids(null, has), []); assert.deepEqual(ids(at(0), none, 'campus'), [], 'a room of the other place came');
});

test('a thing goes its way, rests, comes back and rests, again and again', () => {
  const way = { seconds: 10, rest: 2 };
  assert.deepEqual([0, 5, 10, 11, 17, 22, 23, 24, 29].map(t => wayAt(t, way)), [0, 0.5, 1, 1, 0.5, 0, 0, 0, 0.5]);
});

test("each room of the list has its file, and a door of its name in the place's squares", () => {
  const { rooms } = JSON.parse(read('viewer/smallrooms.json')), town = JSON.parse(read('viewer/bloomfield.json'));
  assert.equal(parseSmallRooms({ rooms }).length, rooms.length);
  const names = town.squares.flatMap(({ file }) => { const b = read(`models/bloomfield/${file}`); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12))).nodes.map(n => n.extras?.door?.id).filter(Boolean); });
  for (const r of rooms) {
    const bytes = read(`models/rooms/${r.file}`);
    assert.equal(bytes.length, r.bytes); assert.equal(createHash('sha256').update(bytes).digest('hex'), r.sha256);
    assert.equal(names.includes(r.id), !r.open, `${r.id}: a room has a door, a bench has none`);
  }
});

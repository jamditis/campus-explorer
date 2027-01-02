// The one search (viewer/finder.js): the rooms of both places are in one list, and each is found as a room of its own place.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createFinder } from '../viewer/finder.js';
import { parseRooms, roomPlaces } from '../viewer/rooms-math.js';

const level = [{ floor: 1, y: 40 }], ring = [[0, 0], [9, 0], [9, 9]];
const rooms = roomPlaces(parseRooms({
  volumes: [{ building: 'Long Hall', short: 'LH', ring, y0: 39, y1: 44, levels: level }, { building: 'College library', ring, y0: 39, y1: 44, levels: level, map: 'bloomfield', small: true }],
  rooms: [{ name: '201', building: 'Long Hall', x: 1, y: 40, z: 1, floor: 1 }, { name: 'Printing 132', building: 'Long Hall', x: 1, y: 40, z: 1, floor: 1 }, { name: 'Studio A', building: 'Long Hall', x: 1, y: 40, z: 1, floor: 1 }, { name: 'Reading room', building: 'College library', x: 1, y: 40, z: 1, floor: 1, map: 'bloomfield' }],
}));

test('a room is found from either place, as one of its own place, and the directions of a place name only its rooms', async t => {
  const answers = { search: { towns: [], streets: [], corners: [], places: [] }, bloomfield: { places: [{ name: 'College library', kind: 'building', x: 0, z: 0 }] } }, heard = {};
  t.mock.method(globalThis, 'fetch', async url => ({ ok: true, json: async () => answers[/(\w+)\.json/.exec(url)[1]] }));
  const app = { places: [{ name: 'Long Hall', kind: 'building', x: 0, z: 0 }], roomPlaces: rooms, on: (name, f) => { heard[name] = f; } }, finder = createFinder(app); heard.places(); await finder.load();
  const names = (q, only) => finder.find(q, { only }).results.map(r => `${r.place.name} ${r.map}`);
  for (const away of [undefined, 'bloomfield']) {
    if (away) Object.assign(app, { away, places: answers.bloomfield.places }); heard.places();
    assert.equal(names('printing')[0], 'Printing 132, LH null');
    assert.deepEqual(names('reading room'), ['Reading room, College library bloomfield']);
    assert.deepEqual(names('studio a'), ['Studio A, LH null']); assert.deepEqual(names('lh 201'), ['LH 201 null']);
  }
  assert.deepEqual(names('reading room', 'bloomfield'), ['Reading room, College library bloomfield']); assert.ok(!names('reading room', null).some(n => n.includes('Reading')));
});

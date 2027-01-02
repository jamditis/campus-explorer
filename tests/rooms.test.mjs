import test from 'node:test';
import assert from 'node:assert/strict';
import { builtRooms } from './built-rooms.mjs';
import {
  parseRooms, closedDoor, closedStops, inRing, ringGap, inVolume, volumeGap, nearVolumes, volumeAt, floorAt, visibleRooms,
  roomPlaces, searchPool, walkStartY, standY, roofed, openGroundNear, keepAim, isDeck, INTERIOR_REACH, interiorLit, roomVolume, interiorDepth, roughDaylight, roomSky, packVolumes, VOL_TEX_W, shellInside, ambientFactor, roomHere, sightPass, sightPending,
} from '../viewer/rooms-math.js';

// a 20 x 10 m building in viewer metres, floors at 100 and 104, roof at 110
const DATA = {
  volumes: [{
    id: 't', building: 'Test Hall', short: 'TH', ring: [[0, 0], [20, 0], [20, -10], [0, -10]],
    y0: 100, y1: 110, levels: [{ floor: 2, y: 104 }, { floor: 1, y: 100 }],
  }],
  rooms: [
    { name: '1001', x: 5, z: -5, y: 100, floor: 1, building: 'Test Hall', unverified: true },
    { name: '2001', x: 5, z: -5, y: 104, floor: 2, building: 'Test Hall', unverified: true },
    { name: '2002', x: 18, z: -5, y: 104, floor: 2, building: 'Test Hall', unverified: true },
  ],
};
const D = parseRooms(DATA), V = D.volumes[0];

test('parse keeps good volumes and rooms, sorts levels, drops broken entries', () => {
  assert.deepEqual(V.levels.map(l => l.floor), [1, 2]);
  assert.equal(D.rooms.length, 3);
  const bad = parseRooms({ volumes: [{ ring: [[0, 0]], y0: 1, y1: 2 }, null], rooms: [{ name: 'x' }, 5] });
  assert.deepEqual(bad, { volumes: [], rooms: [], closed: [] });
  assert.deepEqual(parseRooms(null), { volumes: [], rooms: [], closed: [] });
});

test('a walk that would start inside a closed building starts at its door', () => {
  const R = parseRooms({ closed: [{ id: 'c', building: 'Shut Hall', ring: [[0, 0], [10, 0], [10, -10], [0, -10]], door: [12, 100, -5] }, { id: 'bad', ring: [[0, 0]], door: [1, 2, 3] }] });
  assert.equal(R.closed.length, 1);
  assert.deepEqual(closedDoor(R, 5, -5), { x: 12, y: 100, z: -5, face: { x: 10, z: -5 } }); // faces the wall that holds the door
  assert.equal(closedDoor(R, 15, -5), null);
  assert.equal(closedDoor(undefined, 5, -5), null);
});

test('ring tests: inside, outside, gap to the nearest edge', () => {
  assert.equal(inRing(V.ring, 5, -5), true);
  assert.equal(inRing(V.ring, 25, -5), false);
  assert.equal(ringGap(V.ring, 5, -5), 0);
  assert.equal(ringGap(V.ring, 25, -5), 5);
  assert.ok(Math.abs(ringGap(V.ring, 23, 4) - 5) < 1e-9); // off a corner
});

test('a volume grown by a metre takes glass on the wall line and just outside it', () => {
  assert.equal(inVolume(V, 20.5, 105, -5), false);
  assert.equal(inVolume(V, 20.5, 105, -5, 1), true);
  assert.equal(inVolume(V, 21.5, 105, -5, 1), false);
  assert.equal(inVolume(V, 5, 110.8, -5, 1), true);
  assert.equal(inVolume(V, 5, 111.2, -5, 1), false);
  assert.equal(inVolume(V, 5, 99.5, -5, 1), true);
});

test('the interior rule works within reach of a volume, inside or out', () => {
  assert.equal(volumeGap(V, 5, 105, -5), 0);
  assert.equal(volumeGap(V, 50, 105, -5), 30);
  assert.equal(volumeGap(V, 5, 140, -5), 30); // straight above the roof
  assert.ok(Math.abs(volumeGap(V, 50, 150, -5) - 50) < 1e-9);
  assert.equal(INTERIOR_REACH, 40);
  assert.deepEqual(nearVolumes(D.volumes, { x: 50, y: 105, z: -5 }), [0]);
  assert.deepEqual(nearVolumes(D.volumes, { x: 70, y: 105, z: -5 }), []);
  assert.equal(volumeAt(D.volumes, { x: 5, y: 105, z: -5 }), 0);
  assert.equal(volumeAt(D.volumes, { x: 50, y: 105, z: -5 }), -1);
});

test('the floor comes from the camera height against the levels', () => {
  assert.equal(floorAt(V.levels, 101.65), 1);
  assert.equal(floorAt(V.levels, 104.2), 1); // still on the stair below floor 2
  assert.equal(floorAt(V.levels, 105.65), 2);
  assert.equal(floorAt(V.levels, 99), 1);
  assert.equal(floorAt([], 99), null);
});

test('a building with a second volume keeps the labels of all its floors', () => {
  // a part of the building in the house next door, with rooms on floor 1 only
  const part = { ...V, id: 'part', ring: V.ring.map(([x, z]) => [x + 100, z]), levels: [V.levels[0]] };
  for (const volumes of [[V, part], [part, V]]) {
    assert.deepEqual(visibleRooms({ ...D, volumes }, { x: 6, y: 105.65, z: -5 }, 'orbit'), [1, 2]);
    assert.deepEqual(visibleRooms({ ...D, volumes }, { x: 6, y: 101.65, z: -5 }, 'fly'), [0]);
  }
});

test('room labels show for the floor you are on, near, in walk mode or inside', () => {
  const at = (x, y, z) => ({ x, y, z });
  // inside on floor 2, orbit: both floor 2 rooms within 20 m
  assert.deepEqual(visibleRooms(D, at(6, 105.65, -5), 'orbit'), [1, 2]);
  // inside on floor 1
  assert.deepEqual(visibleRooms(D, at(6, 101.65, -5), 'fly'), [0]);
  // outside, orbit: none; outside in walk mode within 20 m of the room: shown
  assert.deepEqual(visibleRooms(D, at(-10, 101.65, -5), 'orbit'), []);
  assert.deepEqual(visibleRooms(D, at(-10, 101.65, -5), 'walk'), [0]);
  assert.deepEqual(visibleRooms(D, at(-30, 101.65, -5), 'walk'), []);
  assert.deepEqual(visibleRooms(D, at(6, 105.65, -5), 'orbit', { reach: 5 }), [1]);
});

test('rooms become search places named by the short name, flown to at their floor', () => {
  const p = roomPlaces(D);
  assert.equal(p.length, 3);
  assert.equal(p[0].name, 'TH 1001');
  assert.equal(p[0].kind, 'room');
  assert.equal(p[0].y, 100);
  assert.match(p[0].tags.alt_name, /Room 1001/);
  const long = roomPlaces(parseRooms({ ...DATA, volumes: [{ ...DATA.volumes[0], short: '' }] }));
  assert.equal(long[0].name, 'Test Hall 1001');
});

test('rooms join the search only for a query with a digit', () => {
  const places = [{ name: 'Test Hall' }], rooms = roomPlaces(D);
  assert.equal(searchPool(places, rooms, 'test').length, 1);
  assert.equal(searchPool(places, rooms, 'TH 2001').length, 4);
  assert.equal(searchPool(places, rooms, '2001').length, 4);
  const named = roomPlaces(parseRooms({ ...DATA, rooms: [{ ...DATA.rooms[0], name: 'vMix studio' }, ...DATA.rooms] }));
  assert.deepEqual(searchPool(places, named, 'studio').map(p => p.name), ['Test Hall', 'TH vMix studio'], 'a room with a name');
  const both = roomPlaces(parseRooms({ ...DATA, rooms: [{ ...DATA.rooms[0], name: '2025 Radio studio' }, { ...DATA.rooms[0], name: '2010A' }] }));
  assert.deepEqual(searchPool(places, both, 'radio').map(p => p.name), ['Test Hall', 'TH 2025 Radio studio'], 'a room with a number and a name');
});

test('walk starts on the storey the camera is on, from orbit and from fly', () => {
  assert.equal(walkStartY('orbit', 141.2), 141.2);
  assert.equal(walkStartY('fly', 143.5), 143.5);
  assert.equal(walkStartY('walk', 143.5), null);
  assert.equal(walkStartY('fly', NaN), null);
});

test('a walker sent to a spot with no height keeps its floor inside the same building', () => {
  const vols = D.volumes;
  assert.equal(standY(vols, 15, -5, { x: 5, y: 104.02, z: -5 }), 104.02); // on floor 2, to another spot in the building
  assert.equal(standY(vols, 15, -5, { x: -30, y: 98, z: 4 }), 100);       // from outside: the ground floor, not the roof
  assert.equal(standY(vols, 15, -5), 100);
  assert.equal(standY(vols, 15, -5, { x: 5, y: 120, z: -5 }), 100);       // above the building (on its roof): the ground floor
  assert.equal(standY(vols, 40, -5, { x: 5, y: 104.02, z: -5 }), null);   // out of the building: the top surface there
  assert.equal(standY([], 15, -5), null);
});

test('at every door of every closed building the walker is stopped at the wall, and one inside may walk out', () => {
  const R = parseRooms(builtRooms());
  assert.ok(R.closed.length >= 1, 'rooms.json lists the closed buildings');
  for (const c of R.closed) {
    // from the door, straight at the wall that holds it and on for 15 m, in walker substeps (viewer/player.js tryStep)
    const { face } = closedDoor(R, ...centreIn(c.ring)) ?? {};
    let x = c.door.x, z = c.door.z;
    const L = Math.hypot(face.x - x, face.z - z) || 1, ux = (face.x - x) / L, uz = (face.z - z) / L;
    for (let i = 0; i < 100; i++) {
      const nx = x + ux * 0.2, nz = z + uz * 0.2;
      if (closedStops(R.closed, x, z, nx, nz, 0.3)) break;
      x = nx; z = nz;
    }
    assert.ok(ringGap(c.ring, x, z) >= 0.29, `${c.building}: the walker stops outside its door (gap ${ringGap(c.ring, x, z).toFixed(2)} m)`);
    assert.ok(Math.hypot(x - c.door.x, z - c.door.z) < L + 0.5, `${c.building}: stopped at the wall, not elsewhere`);
  }
  const ring = [[0, 0], [10, 0], [10, -10], [0, -10]];
  assert.equal(closedStops([{ ring }], 5, -5, 5, -5.2, 0.3), false); // inside: free to walk out
  assert.equal(closedStops([{ ring }], 5, 2, 5, 0.2, 0.3), true);     // at the wall from outside: stopped
  assert.equal(closedStops([{ ring }], 5, 0.2, 5, 0.4, 0.3), false);  // walking away: free
  assert.equal(closedStops(undefined, 5, 2, 5, 0.2, 0.3), false);     // no rooms.json yet
});

// a point inside the ring: the middle of its first triangle that holds its own centre (rings are simple polygons)
function centreIn(ring) {
  for (let i = 1; i + 1 < ring.length; i++) {
    const x = (ring[0][0] + ring[i][0] + ring[i + 1][0]) / 3, z = (ring[0][1] + ring[i][1] + ring[i + 1][1]) / 3;
    if (inRing(ring, x, z)) return [x, z];
  }
  return ring[0];
}

test('a spot inside a closed block (a stair core) gets the top surface, not the inside of the block', () => {
  const core = { ring: [[2, -2], [5, -2], [5, -6], [2, -6]], y0: 100, y1: 110 };
  const [v] = parseRooms({ volumes: [{ ...DATA.volumes[0], blocks: [core, { ring: [[0, 0]], y0: 1, y1: 2 }] }] }).volumes;
  assert.equal(v.blocks.length, 1); // a broken block is dropped
  assert.equal(standY([v], 3, -4), null);
  assert.equal(standY([v], 3, -4, { x: 15, y: 104.02, z: -5 }), null);
  assert.equal(standY([v], 15, -5), 100); // beside the core
  assert.equal(standY(D.volumes, 3, -4), 100); // no blocks in the file: as before
});

test('a back face inside the shell or on its outline is the shell seen from inside', () => {
  assert.equal(shellInside(V, 20, 101, -5), true); // the outer wall face, on the outline
  assert.equal(shellInside(V, 20.4, 101, -5), true); // a wall face standing just outside it
  assert.equal(shellInside(V, 5, 109.9, -5), true); // a roof's underside
  assert.equal(shellInside(V, 21, 101, -5), false); // outside the building
  assert.equal(shellInside(V, 5, 111, -5), false); // above it
});

test('the built rooms file parses, and every room lies in a volume of its building', () => {
  const data = parseRooms(builtRooms());
  assert.ok(data.volumes.length >= 1 && data.rooms.length >= 1);
  for (const r of data.rooms) {
    assert.ok(data.volumes.some(v => v.building === r.building && inRing(v.ring, r.x, r.z)), r.name);
  }
});

test('under a ceiling the sky\'s light keeps its strength and loses most of its blue', () => {
  const lum = c => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2], sky = [0.45, 0.62, 1.0], room = roomSky(sky);
  assert.ok(Math.abs(lum(room) - lum(sky)) < 1e-9, 'as strong as before');
  const cast = c => Math.max(...c) - Math.min(...c);
  assert.ok(cast(room) < 0.25 * cast(sky), 'nearly white');
  assert.ok(room[2] > room[0], 'still daylight');
  assert.deepEqual(roomSky([0.5, 0.5, 0.5]).map(x => +x.toFixed(9)), [0.5, 0.5, 0.5]);
});

test('interior light: inside the ring, away from the outer wall face, not on the roof', () => {
  const v = { ...V, ceiling: 107 };
  assert.equal(interiorLit(v, 5, 101, -5, 0), true); // an inner wall
  assert.equal(interiorLit(v, 5, 106.9, -5, -1), true); // the top floor's ceiling
  assert.equal(interiorLit(v, 5, 100.0, -5, 1), true); // a floor
  assert.equal(interiorLit(v, 20, 101, -5, 0), false); // the outer face of the shell, on the outline
  assert.equal(interiorLit(v, 19.9, 101, -5, 0), false); // within EDGE of it
  assert.equal(interiorLit(v, 19.6, 101, -5, 0), true); // the inner face of a 0.4 m wall
  assert.equal(interiorLit(v, 5, 109.5, -5, 1), false); // the roof, facing up, above the ceiling
  assert.equal(interiorLit(v, 5, 109.5, -5, -1), true); // under the roof (an atrium), facing down
  assert.equal(interiorLit(v, 5, 109.7, -5, 0), false); // a parapet in the top half metre
  assert.equal(interiorLit(v, 5, 109.7, -5, -1), true); // the underside of a flat roof with no ceiling under it
  assert.equal(interiorLit(v, 25, 101, -5, 0), false); // outside
  assert.equal(interiorLit(v, 5, 111, -5, -1), false); // above the volume
  // a volume's own edge (its plan's wall): a window reveal 0.3 m in from a 0.4 m wall's outer face stays unlit
  assert.equal(interiorLit({ ...v, edge: 0.4 }, 19.7, 101, -5, 0), false);
  assert.equal(interiorLit({ ...v, edge: 0.4 }, 19.5, 101, -5, 0), true);
  // a ceiling goes on to a wall thinner than the edge: no dark strip along it
  assert.equal(interiorLit(v, 19.9, 104, -5, -1), true);
  assert.equal(interiorDepth(v, 19.9, 104, -5, -1), 0);
  assert.equal(interiorLit(v, 20.1, 104, -5, -1), false, 'a soffit outside stays outside');
});

test('interior light is strongest on ceilings and weakest on floors', () => {
  assert.ok(ambientFactor(-1) > ambientFactor(0) && ambientFactor(0) > ambientFactor(1));
  assert.equal(ambientFactor(-1), 1);
});

test('the room you stand in is the nearest room point on your floor, inside the building', () => {
  assert.equal(roomHere(D, { x: 6, y: 105.65, z: -5 }), 1);
  assert.equal(roomHere(D, { x: 17, y: 105.65, z: -5 }), 2);
  assert.equal(roomHere(D, { x: 6, y: 101.65, z: -5 }), 0);
  assert.equal(roomHere(D, { x: 12, y: 105.65, z: -5 }), -1); // more than ROOM_HERE from any room point
  assert.equal(roomHere(D, { x: -3, y: 101.65, z: -5 }), -1); // outside
});

test('line of sight: a dozen rays a pass, unchecked rooms first, the room you are in always shows', () => {
  const ids = Array.from({ length: 30 }, (_, i) => i);
  const memo = new Map(); let rays = 0;
  const clear = id => { rays++; return id % 2 === 0; }; // odd rooms are behind walls
  let shown = sightPass(ids, memo, clear, { budget: 12, here: 7 });
  assert.equal(rays, 12);
  assert.deepEqual([...shown].sort((a, b) => a - b), [0, 2, 4, 6, 7, 8, 10, 12]); // no ray for the room you are in
  sightPass(ids, memo, clear, { budget: 12, here: 7 });
  shown = sightPass(ids, memo, clear, { budget: 12, here: 7 });
  assert.equal(rays, 36); // every room checked once, the next pass starts again with the oldest
  assert.equal(shown.size, 16); // 15 even rooms and the room you stand in
  assert.equal(sightPass([], memo, clear).size, 0);
});

test('the sight pass settles while the camera stands in a room', () => {
  const memo = new Map(), ids = [0, 1, 2, 3, 4];
  assert.equal(sightPending(ids, memo, 1, 2), true); // nothing checked yet
  sightPass(ids, memo, () => true, { budget: 12, here: 2 });
  assert.equal(memo.has(2), false); // the room you stand in gets no ray
  assert.equal(sightPending(ids, memo, 1, 2), false); // and does not keep the pass open
  assert.equal(sightPending(ids, memo, 1, -1), true); // outside every room it would still wait
  assert.equal(sightPending([], memo, 5), false);
});

test('packVolumes puts every volume and every ring point in the texture, past the old 4 volumes and 64 points', async () => {
  const { packVolumes, VOL_TEX_W } = await import('../viewer/rooms-math.js');
  const sq = (x, z, s, n = 4) => Array.from({ length: n }, (_, i) => [x + s * Math.cos(i * 2 * Math.PI / n), z + s * Math.sin(i * 2 * Math.PI / n)]);
  const vols = Array.from({ length: 12 }, (_, k) => ({ ring: sq(k * 100, 0, 10, 30), y0: 100 + k, y1: 120 + k, ceiling: 118 + k }));
  const W = 8, p = packVolumes(vols, 1, W); // a narrow texture: ring points run over several rows
  assert.equal(p.n, 8); // no more volumes than a row holds
  const big = packVolumes(vols);
  assert.equal(big.n, 12); assert.equal(big.width, VOL_TEX_W);
  const at = i => [...big.data.subarray(i * 4, i * 4 + 4)];
  const W2 = big.width;
  // volume 11: ring from point 330, 30 points, heights; its box grown by 1 m; its ceiling; its first ring point
  assert.deepEqual(at(11), [330, 30, 111, 131]);
  const b = at(W2 + 11); assert.ok(Math.abs(b[0] - (1100 - 11)) < 1e-3 && Math.abs(b[2] - (1100 + 11)) < 1e-3);
  assert.equal(at(2 * W2 + 11)[0], 129);
  assert.equal(at(2 * W2 + 11)[1], Math.fround(0.2)); // no edge of its own: EDGE
  const r = at(3 * W2 + 330); assert.ok(Math.abs(r[0] - 1110) < 1e-3 && Math.abs(r[1]) < 1e-3);
  assert.equal(big.height, 3 + Math.ceil(360 / W2));
  assert.equal(packVolumes([]).n, 0);
});

test('a rough interior is darker deeper in: depth in from the edge, daylight falling to a floor', () => {
  const v = { ring: [[0, 0], [10, 0], [10, -10], [0, -10]], y0: 100, y1: 108, ceiling: 107, edge: 0.4 };
  assert.equal(interiorDepth(v, 5, 101, -5, 0), 5 - 0.4);
  assert.equal(interiorDepth(v, 0.2, 101, -5, 0), -1); // in the wall
  assert.equal(interiorDepth(v, 20, 101, -5, 0), -1); // outside
  assert.equal(roughDaylight(0, 0.3, 2.5), 1);
  assert.ok(Math.abs(roughDaylight(100, 0.3, 2.5) - 0.3) < 1e-9);
  assert.ok(roughDaylight(1, 0.3, 2.5) > roughDaylight(3, 0.3, 2.5));
});

test('a rough interior keeps its flag from rooms.json into the volume texture', () => {
  const ring = [[0, 0], [10, 0], [10, -10], [0, -10]];
  const { volumes } = parseRooms({ volumes: [{ id: 'a', ring, y0: 100, y1: 108, rough: true }, { id: 'b', ring, y0: 100, y1: 108 }] });
  assert.deepEqual(volumes.map(v => v.rough), [true, false]);
  const { data } = packVolumes(volumes);
  assert.equal(data[(2 * VOL_TEX_W) * 4 + 2], 1);
  assert.equal(data[(2 * VOL_TEX_W + 1) * 4 + 2], 0);
});

// a 20 x 20 m roofed block round the origin: roof at 110, ground at 100 under it and round it; a 1 m bench at (0, 13)
const block = (x, z) => (Math.abs(x) <= 10 && Math.abs(z) <= 10 ? [110, 100] : Math.hypot(x, z - 13) < 0.6 ? [100.5, 100] : [100]);

test('roofed: a surface well over the lowest one; a bench or a step is not a roof', () => {
  assert.equal(roofed([110, 100]), true);
  assert.equal(roofed([100.5, 100]), false);
  assert.equal(roofed([100]), false);
  assert.equal(roofed([]), false);
});

test('openGroundNear: the nearest point outside the roof, a little clear of the wall', () => {
  const p = openGroundNear(0, 8, block);
  assert.ok(p, 'found');
  assert.equal(roofed(block(p.x, p.z)), false);
  assert.ok(Math.abs(p.z) > 10 || Math.abs(p.x) > 10, 'outside');
  assert.ok(Math.hypot(p.x, p.z - 8) <= 4 + 3 + 1e-9, 'the near side, not across the building');
  assert.equal(openGroundNear(0, 0, block, { max: 6 }), null, 'none within max');
  assert.equal(openGroundNear(0, 0, () => [], { max: 6 }), null, 'no ground loaded');
});

test('keepAim and openGroundNear toward: the side stays through jitter and moves along with the fix', () => {
  const south = { x: 0, z: -33 }, north = { x: 0, z: 33 };
  assert.equal(keepAim(south, north, 0, 0.1), south, 'a 0.2 m jitter');
  assert.equal(keepAim(south, north, 0, 6), north, 'the north side 12 m nearer');
  assert.equal(keepAim(null, north, 0, 0), north);
  assert.equal(keepAim(south, null, 0, 0), null);
  // a long roof x -50..50, z -10..10: from (0, 8) the nearest side is +z; moving along it keeps that side, beside the fix
  const long = (x, z) => (Math.abs(x) <= 50 && Math.abs(z) <= 10 ? [110, 100] : [100]);
  const first = openGroundNear(0, 8, long);
  assert.ok(Math.abs(first.side - Math.PI) < 1e-9 && first.z > 10 && Math.abs(first.x) < 1e-9, 'straight out the near side');
  const later = keepAim(openGroundNear(20, 8, long, { toward: first.side }), openGroundNear(20, 8, long), 20, 8);
  assert.ok(Math.abs(later.x - 20) < 1e-9 && later.z > 10, 'beside the fix, same side');
  const kept = keepAim(openGroundNear(0, -1, long, { toward: first.side }), openGroundNear(0, -1, long), 0, -1);
  assert.ok(kept.z > 10, 'past the middle: still the +z side within the slack');
  const swapped = keepAim(openGroundNear(0, -9, long, { toward: first.side }), openGroundNear(0, -9, long), 0, -9);
  assert.ok(swapped.z < -10, 'at the far edge the other side is more than the slack nearer');
});

test('isDeck: a parking deck level or ramp, not a roof', () => {
  assert.equal(isDeck({ name: 'Red_Hawk_Deck_3', mat: 'by_rhd_concrete_deck_weathered' }), true);
  assert.equal(isDeck({ name: 'JQ_Deck_ramp_E', mat: 'JZ_NJT_deck_top_wearing_surface' }), true);
  assert.equal(isDeck({ name: 'TZ_Cole_north_addition_UNVERIFIED_1', mat: 'S03_Cole_addition_roof_tile_clay_UNVERIFIED' }), false);
  assert.equal(isDeck(null), false);
});

test('the walls and the ceiling line of a small room take its light, the outside of the house does not', () => {
  for (const ring of [[[0, 0], [10, 0], [10, 6], [0, 6]], [[0, 6], [10, 6], [10, 0], [0, 0]]]) {
    const room = roomVolume({ door: [5, 0, 0], ring, y0: 0, y1: 4.05, ceiling: 4 });
    for (const [x, z] of [[0, 3], [10, 3], [5, 0], [5, 6], [0, 0]]) assert.equal(interiorLit(room, x, 3.95, z, 0), true, `wall at ${x}, ${z}`);
    assert.equal(interiorLit(room, -0.3, 2, 3, 0), false); assert.equal(interiorLit(room, 5, 4.6, 3, 1), false, 'the roof'); assert.equal(interiorLit(room, 5, 4.4, 3, -1), false, 'what stands over the roof');
  }
  const house = { ring: [[0, 0], [1, 0], [1, 1]], y0: 0, y1: 3 }; assert.equal(roomVolume(house), house);
});

import { campusTiles } from './campus-tiles.mjs';
import { builtRooms } from './built-rooms.mjs';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  ease, glide, subjects, moveFor, walksFor, insideFor, poseAt, pathOf, spotsOf, viewsOf, idleBlock, restoreOf,
  resample, smooth, frameWalk, lightInstant, railFor,
} from '../viewer/cinema-math.js';
import { SHOTS, MONTCLAIR } from '../viewer/film-shots.js';
import { shotPose } from '../viewer/shot-math.js';
import { parsePaths, STREET, STEPS } from '../viewer/route-math.js';
import { parseRooms } from '../viewer/rooms-math.js';
import { flightLimit, clampToLimit } from '../viewer/flight-math.js';
import { clockText } from '../viewer/finds-math.js';
import { parseTracks, planDay, trainsOn } from '../viewer/trains-math.js';

const json = f => JSON.parse(readFileSync(new URL(`../viewer/${f}`, import.meta.url)));
const seeded = (seed = 1) => () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
/** The day's trains, as trains.js plans them (app.trains.plan). */
const RUNS = planDay(json('service.json').timetables[0], parseTracks(json('tracks.json')));
const clock = (h, m) => (h * 60 + m) * 60; // seconds after midnight

// a small campus: five buildings, a lawn, a car park, and a footway grid 10 m apart with one street row and one
// column of steps
const PLACES = [
  { name: 'Hall A', kind: 'building', x: 0, z: 0, r: 30 },
  { name: 'Hall B', kind: 'building', x: 200, z: 0, r: 25 },
  { name: 'Far Hall', kind: 'building', x: 1500, z: 0, r: 40 },
  { name: 'Hall C', kind: 'building', x: 100, z: -100, r: 20 },
  { name: 'Hall D', kind: 'building', x: 250, z: 200, r: 20 },
  { name: 'The Green', kind: 'landmark', x: 100, z: 60, r: 40 },
  { name: 'Lot 1', kind: 'parking', x: -100, z: 0, r: 50 },
  { name: 'Shed', kind: 'building', x: 50, z: 50, r: 5 },
];
function grid() {
  const N = 50, nodes = [], edges = [], id = (i, j) => i * (N + 1) + j;
  for (let i = 0; i <= N; i++) for (let j = 0; j <= N; j++) nodes.push(-150 + j * 10, -150 + i * 10);
  for (let i = 0; i <= N; i++) for (let j = 0; j <= N; j++) {
    if (j < N) edges.push([id(i, j), id(i, j + 1), i === 25 ? STREET : 0, 0]);
    if (i < N) edges.push([id(i, j), id(i + 1, j), j === 3 ? STEPS : 0, 0]);
  }
  return parsePaths({ nodes: nodes.flat(), edges });
}
const ROOM = { id: 'box', building: 'Hall A', ring: [[-20, -10], [20, -10], [20, 10], [-20, 10]], levels: [{ floor: 1, y: 140 }, { floor: 2, y: 144 }] };

test('glide: eased, with some speed left at each end for the cross-fade', () => {
  assert.equal(ease(0), 0); assert.equal(ease(1), 1); assert.equal(glide(0), 0); assert.equal(glide(1), 1); assert.equal(glide(2), 1);
  const d = 1e-4, v0 = (glide(d) - glide(0)) / d;
  assert.ok(v0 > 0.3 && v0 < 0.4, `end speed ${v0}`);
  for (let k = 0; k < 1; k += 0.05) assert.ok(glide(k + 0.05) > glide(k));
});

test('the train of the film: the through train from New York nearest to 45 minutes before sunset, shot by shot', () => {
  const rail = railFor(RUNS, clock(18, 54), MONTCLAIR.rail); // September 22
  assert.equal(clockText(rail.at / 60), '5:48 PM', 'not the 6:30: with the sun 5 degrees high the level ground gets hardly any of it');
  assert.equal(clockText(railFor(RUNS, clock(16, 50), MONTCLAIR.rail).at / 60), '4:18 PM'); // January 12
  assert.equal(clockText(railFor(RUNS, clock(20, 32), MONTCLAIR.rail).at / 60), '8:09 PM'); // June 21
  const late = railFor(RUNS, clock(16, 29), MONTCLAIR.rail); // December 7: the 4:18 comes 11 minutes before sunset
  assert.deepEqual([clockText(late.at / 60), late.light], ['4:18 PM', ['set', -14.2]], 'its light no later than shadows allow');
  assert.equal(railFor([], clock(18, 54), MONTCLAIR.rail), null); assert.equal(railFor(null, clock(18, 54), MONTCLAIR.rail), null);
  const on = t => trainsOn(RUNS, t).find(q => q.dir === 'west' && q.run.stops.some(s => s.name === 'msu' && s.from === rail.at));
  for (const id of ['line', 'approach']) for (const k of [0.1, 0.5, 0.9]) assert.ok(on(rail.at + SHOTS[id].train + k * SHOTS[id].seconds)?.speed > 2, `${id}: it runs`);
  for (const k of [1, SHOTS.platform.still]) {
    const t = on(rail.at + SHOTS.platform.train + k * SHOTS.platform.seconds);
    assert.equal(t.at, 'msu'); assert.equal(t.doors.open, 1, 'the doors stand open at the end, and in the one picture of reduced motion');
  }
});

test('the pose and the tiles of a library shot', () => {
  const s = { kind: 'keys', id: 'cole', ...SHOTS.cole };
  assert.deepEqual(poseAt(s, 3), shotPose(SHOTS.cole, 3)); assert.deepEqual(poseAt(s, 3, true), shotPose(SHOTS.cole, 0, true));
  const spots = spotsOf(s);
  const at = ([x, z], [kx, , kz]) => assert.ok(Math.hypot(x - kx, z - kz) < 1e-6, `${x} ${z}`);
  at(spots[0], SHOTS.cole.pos[0]); at(spots[2], SHOTS.cole.pos.at(-1)); at(spots.at(-1), SHOTS.cole.look.at(-1));
  assert.ok(spots.length >= 5 && spots.flat().every(Number.isFinite));
});

test('what a shot looks at from its start to its end, through its lens, also before its ground is known', () => {
  const s = { kind: 'keys', id: 'cole', ...SHOTS.cole }, views = viewsOf(s, { aspect: 16 / 9, later: 1 }); assert.equal(views.length, 5); assert.ok(views.every(v => v.later === 1 && v.fov > 1 && v.fov < 80));
  assert.deepEqual(views[0].position, shotPose(SHOTS.cole, 0).position); assert.deepEqual(views[4].target, shotPose(SHOTS.cole, SHOTS.cole.seconds).target);
  assert.ok(viewsOf(s, { aspect: 0.5 })[0].fov > views[0].fov, 'upright the lens is wider'); // as the player sets it (cinema.js apply)
  const arc = viewsOf({ kind: 'arc', cx: 5, cz: 6, seconds: 20, radius: 100, height: 60, look: 8, a0: 0, sweep: 1, shrink: 0, drop: 0 }, { aspect: 2, floor: 130 }); assert.deepEqual([arc[0].position, arc[0].target, arc[0].fov, arc[0].later], [[5, 190, 106], [5, 138, 6], 50, 0]);
});

test('walks follow footways toward their building and end near it, several to choose from', () => {
  const g = grid(), hall = PLACES[0];
  for (let seed = 1; seed < 6; seed++) {
    const ws = walksFor(g, hall, seeded(seed));
    assert.ok(ws.length >= 2 && ws.length <= 8, `seed ${seed}`);
    for (let i = 1; i < ws.length; i++) assert.ok(ws[i].len <= ws[i - 1].len, 'longest first');
    const w = ws[0];
    const first = w.line[0], last = w.line[w.line.length - 1];
    const d0 = Math.hypot(first[0] - hall.x, first[1] - hall.z), d1 = Math.hypot(last[0] - hall.x, last[1] - hall.z);
    assert.ok(d0 - hall.r >= 30 - 1e-6 && d1 < d0 - 20 && d1 - hall.r >= 15 - 1e-6, `from ${d0} to ${d1}`);
    for (let i = 1; i < w.line.length; i++) {
      const [ax, az] = w.line[i - 1], [bx, bz] = w.line[i];
      assert.ok(!(Math.abs(az - 100) < 1e-6 && Math.abs(bz - 100) < 1e-6), 'never along the street row');
    }
    assert.ok(w.seconds >= 22 && w.seconds <= 40);
    for (let i = 1; i < w.line.length; i++) assert.ok(Math.hypot(w.line[i][0] - w.line[i - 1][0], w.line[i][1] - w.line[i - 1][1]) <= 2 + 1e-6);
  }
  assert.deepEqual(walksFor(null, hall), []);
  assert.deepEqual(walksFor(g, { name: 'Off map', kind: 'building', x: 5000, z: 5000, r: 20 }), []);
});

test('a walk ends while the roof of its building is still in the frame, and looks up far enough to show it', () => {
  const DEG = Math.PI / 180, wall = height => ([, y, z]) => Math.atan2(height - y, z) / DEG; // seen from z metres before a face
  const walk = () => { const line = Array.from({ length: 38 }, (_, i) => [0, 90 - 2 * i]); return { kind: 'walk', seconds: 40, len: 74, subject: { r: 20 }, line, tx: 0, tz: -20 }; };
  for (const height of [8, 13, 20]) {
    const s = walk(), ground = s.line.map((_, i) => 100 + i / 20), roof = ([x, y, z]) => wall(100 + height)([x, y, z]);
    assert.equal(frameWalk(s, ground, roof), s.line.length, 'the points that are left');
    s.heights = ground.slice(0, s.line.length); s.subjectY = s.heights.at(-1);
    const { position: p, target: t } = poseAt(s, s.seconds), up = Math.atan2(t[1] - p[1], p[2] - t[2]) / DEG;
    assert.ok(roof(p) <= up + 25 - 4, `${height} m: the roof ${roof(p)} degrees up, the frame's middle ${up}`); // the lens is 50 degrees high
    assert.ok(up >= 0 && up <= 9, `${height} m: looks up ${up} degrees`);
    assert.ok(s.len === (s.line.length - 1) * 2 && s.seconds >= 22 && s.seconds <= 40);
    assert.ok(height > 8 || s.len === 74, 'a low building is walked at all the way');
  }
  assert.equal(frameWalk(walk(), Array(38).fill(0), wall(45)), 0, 'from no point of the way is all of a tower in the frame');
});

test('resample and smooth keep the ends', () => {
  const r = resample([[0, 0], [10, 0], [10, 5]], 2);
  assert.deepEqual(r[0], [0, 0]); assert.deepEqual(r[r.length - 1], [10, 5]);
  assert.equal(r.length, 9);
  const s = smooth(r, 2);
  assert.deepEqual(s[0], r[0]); assert.deepEqual(s[s.length - 1], r[r.length - 1]);
});

test('interior glide candidates: from rooms and a grid inside the walls, at eye height on their storey, room ahead in the plan', () => {
  const c = insideFor(ROOM, ROOM.levels[1]);
  assert.ok(c.length > 10);
  for (const s of c) {
    assert.equal(s.eyeY, 144 + 1.65); assert.equal(s.caption, 'Hall A, floor 2');
    assert.ok(Math.abs(Math.hypot(...s.dir) - 1) < 1e-9 && s.glide >= 4 && s.glide <= 16);
    const [x, z] = s.from;
    assert.ok(Math.abs(x) <= 17.5 + 1e-9 && Math.abs(z) <= 7.5 + 1e-9, `start ${s.from} 2.5 m inside the walls`);
    // the plan leaves at least 12 m ahead (the end of the glide plus 8 m stays inside)
    const end = [x + s.dir[0] * (s.glide + 8), z + s.dir[1] * (s.glide + 8)];
    assert.ok(Math.abs(end[0]) <= 20 + 1e-6 && Math.abs(end[1]) <= 10 + 1e-6, `${s.from} ${s.dir}`);
  }
  assert.equal(insideFor({ ...ROOM, ring: [[0, 0], [8, 0], [8, 8], [0, 8]] }, ROOM.levels[0]).length, 0, 'too small for a glide');
  const withRoom = insideFor(ROOM, ROOM.levels[0], [{ x: 10.3, z: 5.1 }]);
  assert.ok(withRoom.some(s => s.from[0] === 10.3 && s.from[1] === 5.1), 'glides from the room');
});

test('every frame of every generated shot: the subject in the middle of the frame, aerial and interior targets below the camera, inside the flight limit', () => {
  const limit = flightLimit(campusTiles(), { skirtHalf: 2000, floorY: 100 });
  const graph = parsePaths(json('paths.json')), rooms = parseRooms(builtRooms());
  const places = json('places.json').places;
  const made = subjects(places).flatMap((p, i) => { const m = moveFor(p, seeded(i + 1)); return [m, ...m.alternates]; }), walks = subjects(places).filter(p => p.kind === 'building').flatMap((p, i) => walksFor(graph, p, seeded(i + 1), 2));
  const inside = rooms.volumes.flatMap(v => v.levels.flatMap(l => insideFor(v, l, rooms.rooms.filter(r => r.building === v.building && r.floor === l.floor)).slice(0, 40)));
  assert.ok(made.length > 100 && walks.length > 20 && inside.length > 20, `${made.length} ${walks.length} ${inside.length}`);
  {
    for (const s of [...made, ...walks, ...inside]) {
      s.base = 130; if (s.kind === 'walk') { s.heights = s.line.map(() => 130); s.subjectY = 133; }
      assert.ok(spotsOf(s).length >= 2, `${s.caption} names its tiles`);
      for (const { position: p, target: t } of pathOf(s, 20)) {
        const d = Math.hypot(t[0] - p[0], t[2] - p[2]);
        if (s.kind === 'walk') assert.equal(t[1], 133 + 4, `${s.caption}: looks at the building's lower storeys`);
        else assert.ok(t[1] < p[1] - d * Math.tan(0.9 * Math.PI / 180), `${s.kind} ${s.caption}: target below the camera`);
        if (s.kind === 'arc' || s.kind === 'walk') assert.deepEqual([t[0], t[2]], [s.subject?.x ?? s.cx, s.subject?.z ?? s.cz], `${s.caption} looks at its subject`);
        if (s.kind === 'walk') assert.ok(d >= (s.subject.r || 0) + 10, `${s.caption}: never closer than 10 m to its edge (${d})`);
        const c = clampToLimit({ x: p[0], y: p[1], z: p[2] }, limit);
        assert.deepEqual([c.x, c.y, c.z], p, `${s.caption} inside the limit`);
      }
    }
  }
});

test('the instant of a light: minutes from sunrise or sunset, moving when the light has two of them', () => {
  const sun = { sunrise: 1e9, sunset: 2e9 }, at = (light, k) => (lightInstant(light, k, sun) - (light[0] === 'rise' ? 1e9 : 2e9)) / 60000;
  assert.equal(at(['set', -50], 0), -50); assert.equal(at(['set', -50], 1), -50);
  assert.equal(at(['rise', 4, 28], 0), 4); assert.equal(at(['rise', 4, 28], 0.5), 16); assert.equal(at(['rise', 4, 28], 1), 28);
});

test('idle start: blocked while anything else is going on', () => {
  const calm = { ready: true, hidden: false, owner: null, route: false, search: false, dialog: false, sheet: false, lowBattery: false, away: false };
  assert.equal(idleBlock(calm), null);
  for (const k of Object.keys(calm)) {
    const f = { ...calm, [k]: k === 'ready' ? false : true };
    assert.ok(idleBlock(f), `${k} blocks it`);
  }
});

test('stop gives back the time and the view it found', () => {
  const walker = { x: 1, y: 2, z: 3 };
  assert.deepEqual(restoreOf({ mode: 'orbit' }), { pose: 'orbit', walkAt: null });
  assert.deepEqual(restoreOf({ mode: 'walk', walker }), { pose: 'walk', walkAt: walker });
  assert.deepEqual(restoreOf({ mode: 'fly' }), { pose: 'fly', walkAt: null });
  assert.deepEqual(restoreOf({ mode: 'walk', walker }, true), { pose: null, walkAt: null }, 'a mode key keeps the view');
});


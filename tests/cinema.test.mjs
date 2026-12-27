import { campusTiles } from './campus-tiles.mjs';
import { builtRooms } from './built-rooms.mjs';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  ease, glide, planPlay, arcFor, walksFor, insideFor, poseAt, pathOf, spotsOf, viewsOf, idleBlock, restoreOf,
  resample, smooth, frameWalk, LITE_REACH, opening, closing, lightInstant, railFor, chosen, nextProgramme,
} from '../viewer/cinema-math.js';
import { SHOTS, PROGRAMMES, WALKS } from '../viewer/film-shots.js';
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

// A play was an opening, a generated middle and a closing under one running clock. It is now a programme of film-shots.js:
// rows with a light, a weather and a train of their own, some of them still generated. So these tests ask for the rows.
const CAMPUS_NOW = { places: PLACES, volumes: [ROOM], graph: grid() };
test('a programme: its shots in their order, each with a light, a weather and a join, the generated ones by their kind', () => {
  const rail = { ...railFor(RUNS, clock(18, 54)), caption: 'The 5:48 PM from New York' };
  for (const [id, programme] of Object.entries(PROGRAMMES)) {
    const rows = planPlay({ ...CAMPUS_NOW, id, rail, rng: seeded(3) });
    assert.equal(rows.length, programme.rows.length, id);
    rows.forEach((r, i) => {
      const want = programme.rows[i];
      if (want.shot) { assert.equal(r.shot.kind, 'keys'); assert.ok([want.shot].flat().includes(r.shot.id), `${id} row ${i}: ${r.shot.id}`); }
      else if (want.slot === 'walk') assert.ok(r.shot.kind === 'keys' && WALKS.includes(r.shot.id), `${id} row ${i}: one of the film's own walks`);
      else assert.equal(r.shot.kind, want.slot, `${id} row ${i}`);
      assert.ok(['set', 'rise'].includes(r.light[0]) && r.shot.seconds > 0 && r.weather.length >= 1 && r.join, id);
      assert.equal(r.train !== null, want.shot !== undefined && SHOTS[r.shot.id].light === 'train', `${id} ${want.shot}: a train`);
      const p = poseAt(r.shot, 1);
      assert.ok([...p.position, ...p.target].every(Number.isFinite));
      if (r.shot.subject?.name) assert.notEqual(r.shot.subject.kind, 'parking');
    });
    const names = rows.filter(r => r.shot.subject?.name).map(r => r.shot.subject.name);
    assert.equal(new Set(names).size, names.length, 'each place once');
  }
  const evening = planPlay({ ...CAMPUS_NOW, rail, rng: seeded(3) });
  assert.equal(evening[0].shot.caption, 'Montclair State University');
  assert.equal(evening.at(-1).shot.caption, 'The skyline after dark');
  const inside = evening.find(r => r.shot.kind === 'inside').shot;
  assert.ok(inside.fallbacks.length >= 1 && inside.fallbacks[0][0].eyeY !== inside.eyeY, 'the other storey is its fallback');
  const captions = seed => planPlay({ ...CAMPUS_NOW, rail, rng: seeded(seed) }).map(r => r.shot.caption).join();
  assert.equal(captions(3), captions(3), 'a seed gives the same play');
  assert.ok([4, 5, 6, 7].some(n => captions(n) !== captions(3)), 'plays differ');
});

test('what a programme shows with its own shots it does not make again: other buildings, and no second shot in the atrium', () => {
  const { volumes, rooms } = parseRooms(builtRooms()), campus = { places: json('places.json').places, volumes, rooms, graph: parsePaths(json('paths.json')) };
  const own = rows => new Set(rows.filter(r => r.shot.kind === 'keys').map(r => r.shot.caption)), built = r => r.shot.subject?.name ?? volumes.find(v => v.id === r.shot.volume)?.building;
  for (const id of Object.keys(PROGRAMMES)) for (let n = 1; n <= 40; n++) {
    const rows = planPlay({ ...campus, id, rng: seeded(n * 52000001) }), made = rows.filter(r => r.shot.kind !== 'keys').map(built);
    assert.ok(id !== 'evening' || made.length, `${id}: a flyover`); // the other programmes have only an interior to make
    for (const [i, name] of made.entries()) { assert.ok(name && !own(rows).has(name) && !made.slice(0, i).includes(name), `${id}: ${name} twice`); assert.doesNotMatch(name, /Plant|Maint/, 'nobody films the boiler house'); }
    // the campus has one interior and the atrium's own shot stands in it; a programme without that shot still goes in
    assert.ok(!rows.some(r => r.shot.id === 'atrium') || rows.every(r => r.shot.volume !== 'ccom'), id);
  }
  // another interior takes the row again, and a building that is all there is may come twice
  const more = planPlay({ ...campus, volumes: [...volumes, { ...ROOM, ring: ROOM.ring.map(([x, z]) => [x - 150, z + 60]) }], rng: seeded(1) });
  assert.equal(more.find(r => r.shot.kind === 'inside').shot.volume, 'box');
  assert.equal(planPlay({ ...campus, places: campus.places.filter(q => q.name === 'Life Hall'), rng: seeded(1) }).filter(r => r.shot.subject?.name === 'Life Hall').length, 1);
  assert.ok(planPlay({ ...campus, lite: true, focus: [-10, 0], rng: seeded(1) }).some(r => r.shot.volume === 'ccom'), 'the phone\'s film has no atrium shot');
});

test('weather, its turn and what lies from the weather before reach the rows', () => {
  const front = planPlay({ ...CAMPUS_NOW, id: 'front', rng: seeded(1) }), winter = planPlay({ ...CAMPUS_NOW, id: 'winter', rng: seeded(1) });
  assert.deepEqual(front[0].weather, ['cloudy', 'overcast']); assert.deepEqual(front[0].turn, [2, 12]);
  const portico = front.find(r => r.shot.id === 'portico'); assert.deepEqual([portico.weather, portico.turn], [['overcast', 'rain'], [1, 6]]);
  assert.deepEqual([winter[0].weather, winter[0].after], [['clear'], 'snow'], 'the sun rises over the night\'s snow');
  assert.ok(planPlay({ ...CAMPUS_NOW, rng: seeded(1) }).every(r => r.weather.join() === 'clear' && r.after === null), 'an evening is clear');
});

test('the train of the film: the through train from New York nearest to 45 minutes before sunset, shot by shot', () => {
  const rail = railFor(RUNS, clock(18, 54)); // September 22
  assert.equal(clockText(rail.at / 60), '5:48 PM', 'not the 6:30: with the sun 5 degrees high the level ground gets hardly any of it');
  assert.equal(clockText(railFor(RUNS, clock(16, 50)).at / 60), '4:18 PM'); // January 12
  assert.equal(clockText(railFor(RUNS, clock(20, 32)).at / 60), '8:09 PM'); // June 21
  const late = railFor(RUNS, clock(16, 29)); // December 7: the 4:18 comes 11 minutes before sunset
  assert.deepEqual([clockText(late.at / 60), late.light], ['4:18 PM', ['set', -14.2]], 'its light no later than shadows allow');
  assert.equal(railFor([], clock(18, 54)), null); assert.equal(railFor(null, clock(18, 54)), null);
  const on = t => trainsOn(RUNS, t).find(q => q.dir === 'west' && q.run.stops.some(s => s.name === 'msu' && s.from === rail.at));
  for (const id of ['line', 'approach']) for (const k of [0.1, 0.5, 0.9]) assert.ok(on(rail.at + SHOTS[id].train + k * SHOTS[id].seconds)?.speed > 2, `${id}: it runs`);
  for (const k of [1, SHOTS.platform.still]) {
    const t = on(rail.at + SHOTS.platform.train + k * SHOTS.platform.seconds);
    assert.equal(t.at, 'msu'); assert.equal(t.doors.open, 1, 'the doors stand open at the end, and in the one picture of reduced motion');
  }
  const rows = planPlay({ ...CAMPUS_NOW, rail: { ...rail, caption: 'The 5:48 PM from New York' }, rng: seeded(1) }), line = rows.find(r => r.shot.id === 'line');
  assert.equal(line.shot.caption, 'The 5:48 PM from New York'); assert.equal(line.train, rail.at + SHOTS.line.train); assert.deepEqual(line.light, rail.light);
  assert.equal(SHOTS.line.caption, 'train', 'the library itself is not written to');
  const without = planPlay({ ...CAMPUS_NOW, rng: seeded(1) });
  assert.equal(without.length, rows.length - 3, 'no timetable: the three shots of the train are left out'); assert.ok(without.every(r => r.train === null));
});

test('programmes take turns: each that can play once before one comes again; the first follows the weather that is on', () => {
  const all = ['clear', 'cloudy', 'overcast', 'rain', 'storm', 'snow', 'fog'], played = [], rng = seeded(5);
  const n = Object.keys(PROGRAMMES).length; for (let i = 0; i < 2 * n; i++) played.push(nextProgramme(played, { weathers: all }, rng));
  assert.equal(new Set(played.slice(0, n)).size, n); assert.deepEqual(played.slice(n), played.slice(0, n));
  const firsts = month => new Set(Array.from({ length: 40 }, () => nextProgramme([], { weathers: all, month }, rng)));
  assert.deepEqual([...firsts(10)].sort(), ['autumn', 'evening'], 'the evening or the season\'s own programme, not always the same'); assert.deepEqual([...firsts(4)].sort(), ['evening', 'spring']);
  assert.equal(nextProgramme([], { weathers: all, now: 'rain' }), 'front'); assert.equal(nextProgramme([], { weathers: all, now: 'fog' }), 'fog');
  // the second film of a page too: `lead` marks the first programme of each
  assert.equal(nextProgramme(['evening', 'front'], { weathers: all, now: 'rain', lead: true }), 'front');
  assert.notEqual(nextProgramme(['evening', 'front'], { weathers: all, now: 'rain' }), 'front');
  assert.deepEqual([...new Set(Array.from({ length: 40 }, () => nextProgramme(['evening'], {}, rng)))].sort(), ['autumn', 'spring'], 'without weather only the clear ones can play');
  for (let i = 0; i < 9; i++) assert.notEqual(nextProgramme(['evening'], { weathers: all, preset: false, month: 7 }, rng), 'winter', 'no snow for a user who set a day in July');
});

test('lite: shots near where the user was, day before night, the user\'s own weather, no train', () => {
  const places = json('places.json').places, graph = parsePaths(json('paths.json'));
  for (const focus of [null, [-60, -120], [-100, 40], [130, -500], [600, -1200]]) {
    const rows = planPlay({ places, volumes: [{ ...ROOM, ring: ROOM.ring.map(([x, z]) => [x - 60, z - 120]) }], graph, rng: seeded(3), lite: true, focus }), c = focus ?? [-60, -120];
    assert.deepEqual([rows[0].shot.kind, rows[0].shot.cx, rows[0].shot.cz], ['arc', ...c]);
    assert.deepEqual([rows.at(-1).shot.cx, rows.at(-1).shot.cz], c); assert.ok(rows.at(-1).light[2] > 60, 'night falls in the closing');
    let last = -Infinity;
    for (const r of rows) {
      assert.equal(r.weather, null); assert.equal(r.train, null); assert.ok(!r.shot.far, r.shot.id);
      assert.ok(r.light[1] >= last, 'the day only goes on'); last = r.light[1];
      const [x, z] = r.shot.kind === 'keys' ? spotsOf(r.shot)[0] : [r.shot.subject?.x ?? r.shot.cx, r.shot.subject?.z ?? r.shot.cz];
      assert.ok(Math.hypot(x - c[0], z - c[1]) <= LITE_REACH + 1, r.shot.id ?? r.shot.caption);
    }
    const i = rows.findIndex(r => r.join === 'match'); if (i >= 0) assert.equal(rows[i - 1].shot.id, 'pad');
  }
});

test('a walk is one of the film\'s own, not always the same one, at a place no other row shows; only far from them all it is made from the paths', () => {
  const places = json('places.json').places, graph = parsePaths(json('paths.json')), seen = new Set(), walk = rows => rows.find(r => WALKS.includes(r.shot.id) || r.shot.kind === 'walk').shot;
  assert.ok(WALKS.length >= 3);
  for (let n = 1; n <= 40; n++) {
    const rows = planPlay({ places, graph, rng: seeded(n * 52000001) }), s = walk(rows);
    assert.equal(s.kind, 'keys'); assert.equal(rows.filter(r => r.shot.caption === s.caption).length, 1, `${s.caption} twice`);
    seen.add(s.id);
  }
  assert.deepEqual([...seen].sort(), [...WALKS].sort(), 'each has its turn');
  // the phone's film goes no farther than LITE_REACH
  const [x, , z] = SHOTS[WALKS[0]].pos[0]; assert.equal(walk(planPlay({ places, graph, lite: true, focus: [x, z], rng: seeded(2) })).kind, 'keys');
  const made = walk(planPlay({ places, graph, lite: true, focus: [142, -520], rng: seeded(2) }));
  assert.equal(made.kind, 'walk'); assert.equal(made.subject.kind, 'building', 'it heads for a building');
});

test('no path network or no interiors: a walk far from the film\'s own becomes an arc, interiors are left out', () => {
  const rows = planPlay({ places: PLACES.map(p => ({ ...p, x: p.x + 5000 })), rng: seeded(1), lite: true, focus: [5000, 0] });
  assert.ok(rows.every(r => r.shot.kind === 'arc'));
  assert.equal(rows.filter(r => r.shot.subject).length, 2, 'the walk and the flyover');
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
  for (let seed = 1; seed <= 6; seed++) {
    // a phone at Blanton Hall is too far from the film's own walks: it makes some
    const rows = planPlay({ places, volumes: rooms.volumes, rooms: rooms.rooms, graph, rng: seeded(seed), lite: seed > 2, focus: seed > 4 ? [142, -520] : [-77, -32] });
    assert.ok(seed <= 4 || rows.some(r => r.shot.kind === 'walk'));
    for (const { shot: s } of rows.filter(r => r.shot.kind !== 'keys')) { // the library's own: tests/film-shots.test.mjs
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

test('the opening and the closing of the lite profile move, and hold one pose with reduced motion', () => {
  for (const s of [opening(), opening([0, 0]), closing(), closing([0, 0])]) {
    assert.ok(s.caption && s.seconds >= 20);
    const a = poseAt({ ...s, base: 100 }, 0), b = poseAt({ ...s, base: 100 }, s.seconds);
    assert.notDeepEqual(a.position, b.position, `${s.caption} moves`);
    assert.deepEqual(poseAt({ ...s, base: 100 }, 0, true), poseAt({ ...s, base: 100 }, s.seconds, true), 'reduced motion holds one pose');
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

test('a row with several shots takes the one shown longest ago, so the film shows all of them before one comes again', () => {
  const rows = [{ shot: ['a', 'b', 'c'] }, { shot: 'd' }, { slot: 'walk' }], rng = seeded(2), seen = [];
  for (let i = 0; i < 6; i++) { const [r, d, w] = chosen(rows, seen, rng); assert.equal(d.shot, 'd'); assert.equal(w.slot, 'walk'); seen.push(r.shot); }
  assert.equal(new Set(seen.slice(0, 3)).size, 3); assert.deepEqual(seen.slice(3), seen.slice(0, 3));
  // a phone's film too: its three groups of library shots are others the next time, while there are others near
  const lite = seen => planPlay({ places: json('places.json').places, lite: true, focus: [-130, 40], rng: seeded(1), seen }).filter(r => r.shot.id).map(r => r.shot.id), one = lite([]);
  assert.ok(lite(one).some(id => !one.includes(id)), one.join());
});

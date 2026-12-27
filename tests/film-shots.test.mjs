import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Euler, Vector3 } from '../vendor/three.module.js';
import { campusTiles } from './campus-tiles.mjs';
import { SHOTS, PROGRAMMES, LITE, WALKS } from '../viewer/film-shots.js';
import { shotPose } from '../viewer/shot-math.js';
import { lightInstant, railFor } from '../viewer/cinema-math.js';
import { sunTimes, sunPosition } from '../viewer/sun.js';
import { CAMPUS } from '../viewer/geo.js';
import { montclairClock } from '../viewer/finds-math.js';
import { parseTracks, planDay, trainsOn, consist, carPose } from '../viewer/trains-math.js';
import { flightLimit, clampToLimit } from '../viewer/flight-math.js';
import { NAMES, LOW_SUN, sunClear } from '../viewer/weather-math.js';

const json = f => JSON.parse(readFileSync(new URL(`../viewer/${f}`, import.meta.url)));
const D = Math.PI / 180;
const unit = v => { const l = Math.hypot(...v); return v.map(x => x / l); };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);

test('every shot of the library moves calmly: at most 15 % of the frame a second, no roll to speak of, inside the flight limit', () => {
  const limit = flightLimit(campusTiles(), { skirtHalf: 2000, floorY: 100 });
  for (const [id, s] of Object.entries(SHOTS)) {
    const N = 300, dt = s.seconds / N; let pan = 0, roll = 0;
    const frame = i => {
      const p = shotPose(s, dt * i), ahead = unit(p.target.map((v, k) => v - p.position[k])), right = unit(cross(ahead, [0, 1, 0]));
      return { ...p, ahead, right, up: cross(right, ahead) };
    };
    for (let i = 0; i < N; i++) {
      const a = frame(i), b = frame(i + 1), wide = 2 * Math.atan(Math.tan(a.fov / 2 * D) * 16 / 9) / D; // the frame's width, degrees
      pan = Math.max(pan, Math.acos(Math.min(1, dot(a.ahead, b.ahead))) / D / dt / wide);
      roll = Math.max(roll, Math.abs(Math.asin(Math.max(-1, Math.min(1, dot(a.right, b.up))))) / D / dt); // near straight down the frame turns on its axis
      for (const q of [a.position, a.target]) {
        const c = clampToLimit({ x: q[0], y: q[1], z: q[2] }, limit);
        assert.deepEqual([c.x, c.y, c.z], q, `${id}: inside the flight limit`);
      }
      assert.ok(Math.hypot(...a.target.map((v, k) => v - a.position[k])) > 3, `${id}: nearer than orbit mode lets the camera come`);
    }
    assert.ok(pan <= 0.15, `${id}: ${(100 * pan).toFixed(1)} % of the frame a second`);
    assert.ok(roll <= 10, `${id}: rolls ${roll.toFixed(1)} degrees a second`);
  }
});

test('the frames a shot rests on have the whole sky: no corner of its box lies in the plane of the camera', () => {
  // the sky is a box round the camera (look.js). With its sides along the campus grid, the last frame of the amphitheatre, which
  // looks along (18, -8, -26), had a corner where w is 0: that side was not drawn, and the cross-fade began with bare haze for a sky
  const turn = readFileSync(new URL('../look.js', import.meta.url), 'utf8').match(/\bsky\.rotation\.set\(([\d.]+), ([\d.]+), ([\d.]+)\)/)?.slice(1).map(Number) ?? [0, 0, 0];
  const corners = [-1, 1].flatMap(x => [-1, 1].flatMap(y => [-1, 1].map(z => new Vector3(x, y, z).applyEuler(new Euler(...turn)))));
  for (const [id, s] of Object.entries(SHOTS)) for (const k of [0, s.still ?? 0.5, 1]) {
    const p = shotPose(s, k * s.seconds), ahead = new Vector3(...p.target).sub(new Vector3(...p.position)).normalize();
    const least = Math.min(...corners.map(c => Math.abs(c.dot(ahead)))); assert.ok(least > 1e-3, `${id} at ${k}: ${least}`);
  }
});

test('every shot is whole: a lens, a light, keys for the camera and for what it looks at', () => {
  for (const [id, s] of Object.entries(SHOTS)) {
    assert.ok(s.seconds >= 10 && s.seconds <= 60, id);
    assert.ok((s.fov >= 8 && s.fov <= 60) !== (s.hold > 0), `${id}: a lens or a dolly zoom`);
    assert.ok(s.pos.length >= 1 && s.look.length >= 1 && [...s.pos, ...s.look].every(p => p.length === 3 && p.every(Number.isFinite)), id);
    if (s.light === 'train') assert.ok(Number.isFinite(s.train), `${id}: when the train comes`);
    else assert.ok(['set', 'rise'].includes(s.light[0]) && s.light.slice(1).every(Number.isFinite), id);
    // a far near plane only where nothing is near: from the lens it cuts a thing open
    assert.ok((s.near ?? 0.3) <= (s.far ? 10 : 3), id);
  }
});

test('captions are names of the campus, or say what is in view', () => {
  const names = new Set([...json('places.json').places.map(p => p.name), ...json('finds.json').finds.map(f => f.place)]);
  const others = new Set([
    'University Promenade', // docs/ROADMAP.md: the walk from the Science Quad to Morehead Hall
    'The Red Hawk', // the bronze hawk with its wings up beside the stairs to Cole Hall
    'Street Crossing', // George Segal's seven figures west of Cole Hall
    'Montclair State University station', // NJ Transit's name for it (njtransit.com, station list)
    'Toward Manhattan, 20 km east', 'The skyline after dark', 'Sunrise behind Manhattan',
    'train', // the planner writes the train's own time here
  ]);
  for (const [id, s] of Object.entries(SHOTS)) if (s.caption !== null) assert.ok(names.has(s.caption) || others.has(s.caption), `${id}: ${s.caption}`);
});

/** The rows of a programme, one for each shot that a row can take. */
const takes = p => p.rows.flatMap(r => [r.shot].flat().map(shot => ({ ...r, shot })));

test('programmes: every row is a shot of the library or a kind the planner can make, in weathers the programme asks for', () => {
  for (const [id, p] of Object.entries(PROGRAMMES)) {
    for (const r of takes(p)) {
      assert.ok(r.slot ? ['walk', 'inside', 'arc'].includes(r.slot) : SHOTS[r.shot], `${id}: ${r.shot ?? r.slot}`);
      for (const w of [r.weather ?? 'clear', r.after ?? 'clear'].flat()) {
        assert.ok(NAMES.includes(w), `${id}: no weather ${w}`);
        assert.ok(w === 'clear' || p.needs.includes(w), `${id} needs ${w} and does not say so`);
      }
      if (r.turn) assert.ok(r.weather.length === 2 && r.turn[0] + r.turn[1] < SHOTS[r.shot].seconds, `${id} ${r.shot}: the change ends inside the shot`);
    }
    // a match needs the frame before it: Life Hall's round paving becomes Cole Hall's brick ring
    p.rows.forEach((r, i) => { if (r.join === 'match') assert.deepEqual([p.rows[i - 1].shot, r.shot], ['pad', 'cole'], id); });
  }
  assert.ok(PROGRAMMES.evening.needs.length === 0, 'one programme always plays');
  for (const id of [...LITE.flat(), ...WALKS]) assert.ok(SHOTS[id] && !SHOTS[id].far, `${id} needs far more than a few squares`);
  // the pictures of a walk (poses/film.json) are in the light it plays in
  for (const id of WALKS) assert.deepEqual(SHOTS[id].light, PROGRAMMES.evening.rows.find(r => r.slot === 'walk').light, id);
});

test('a programme goes one way through the day: no row is earlier than the one before it, and no shot comes twice', () => {
  for (const [id, p] of Object.entries(PROGRAMMES)) {
    let last = -Infinity;
    for (const r of takes(p)) {
      const light = r.light ?? SHOTS[r.shot].light; if (light === 'train') continue; // the train comes when it comes
      const at = m => (light[0] === 'rise' ? m - 1440 : m); // minutes from sunset, the morning first
      assert.ok(at(light[1]) >= last, `${id} ${r.shot ?? r.slot}: ${light.join(' ')} is before the light of the row before it`);
      last = at(light.at(-1));
    }
    const shots = p.rows.flatMap(r => r.shot ?? []); assert.equal(new Set(shots).size, shots.length, `${id}: a shot twice`);
  }
});

test('on every day of the year the sun of a row that stands still is high enough for its shadows, or has gone', () => {
  const plan = planDay(json('service.json').timetables[0], parseTracks(json('tracks.json'))), seen = new Set();
  const height = ms => sunPosition(new Date(ms), CAMPUS.lat, CAMPUS.lon).elevation;
  for (let day = 0; day < 500; day++) { // to the middle of May 2027: some programmes play on a day of their own
    const noon = new Date(Date.UTC(2026, 0, 1 + day, 17)), t = sunTimes(noon, CAMPUS.lat, CAMPUS.lon), sun = { sunrise: +t.sunrise, sunset: +t.sunset };
    const rail = railFor(plan, montclairClock(t.sunset).minute * 60);
    assert.ok(rail, `a train on day ${day}`);
    for (const [id, p] of Object.entries(PROGRAMMES)) {
      if (p.date && p.date !== noon.toISOString().slice(0, 10)) continue;
      seen.add(id);
      for (const r of takes(p)) {
        const own = r.light ?? SHOTS[r.shot].light, light = own === 'train' ? rail.light : own, what = `${id} ${r.shot ?? r.slot}, day ${day}`;
        if (light.length > 2) continue; // a time lapse goes through sunset
        const up = height(lightInstant(light, 0, sun));
        assert.ok(sunClear(up) === 0 || Math.sin(up * D) > LOW_SUN, `${what}: the sun ${up.toFixed(1)} degrees up, too low for its shadows`);
      }
    }
  }
  assert.deepEqual([...seen].sort(), Object.keys(PROGRAMMES).sort());
});

test('the train is in each of its shots from the first seconds, whichever train of the year it is', () => {
  const plan = planDay(json('service.json').timetables[0], parseTracks(json('tracks.json'))), { routes } = parseTracks(json('tracks.json'));
  const ids = PROGRAMMES.evening.rows.map(r => r.shot).filter(id => SHOTS[id]?.train !== undefined);
  assert.deepEqual(ids, ['line', 'approach', 'platform'], 'in the order the train passes them');
  ids.slice(1).forEach((id, i) => assert.ok(SHOTS[id].train >= SHOTS[ids[i]].train + SHOTS[ids[i]].seconds, `${id} begins after ${ids[i]} ends`));
  const trains = new Set(); for (let set = 16.4; set < 20.6; set += 0.05) trains.add(railFor(plan, set * 3600).at);
  assert.ok(trains.size > 3);
  const loco = consist().cars[0];
  for (const at of trains) for (const id of ['line', 'approach']) {
    const s = SHOTS[id], seen = t => { // its locomotive inside the frame
      const q = trainsOn(plan, at + s.train + t).find(q => q.dir === 'west' && q.run.stops.some(w => w.name === 'msu' && w.from === at)), c = carPose(routes[q.route], q.s, loco);
      const p = shotPose(s, t), ahead = unit(p.target.map((v, k) => v - p.position[k])), right = unit(cross(ahead, [0, 1, 0])), v = [c.x, c.y + 2, c.z].map((w, k) => w - p.position[k]);
      const d = dot(v, ahead), h = Math.tan(p.fov / 2 * D) * d; return d > 0 && Math.abs(dot(v, right)) < h * 16 / 9 && Math.abs(dot(v, cross(right, ahead))) < h;
    };
    const times = Array.from({ length: s.seconds * 5 }, (_, i) => i / 5).filter(seen);
    assert.ok(times[0] <= 2 && times.length / 5 > s.seconds * 0.6, `${id}, the train of ${at / 3600}: in the frame from ${times[0]} s for ${times.length / 5} s`);
  }
});

test('the pose file of the film holds every row of every programme that shows a shot of the library, as it is, and every walk', () => {
  const poses = JSON.parse(readFileSync(new URL('../tools/viewer-test/poses/film.json', import.meta.url)));
  const rows = Object.entries(PROGRAMMES).flatMap(([id, p]) => takes(p).filter(r => r.shot)
    .map(({ shot, join, ...row }) => ({ name: `${id}_${shot}`, strip: { film: shot, ...row, ...(p.date && { date: p.date }) } })))
    .concat(WALKS.map(id => ({ name: `walk_${id}`, strip: { film: id } })));
  assert.deepEqual(poses, rows, 'write the rows of viewer/film-shots.js into it again');
});

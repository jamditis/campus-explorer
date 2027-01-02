import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Euler, Vector3 } from '../vendor/three.module.js';
import { campusTiles } from './campus-tiles.mjs';
import { SHOTS, PROGRAMMES, MONTCLAIR } from '../viewer/film-shots.js';
import { BLOOMFIELD } from '../viewer/film-bloomfield.js';
import { planTown } from '../viewer/town-trains.js';
import { HOURS, hoursOf, lightIn } from '../viewer/film-plan.js';
import { shotPose } from '../viewer/shot-math.js';
import { lightInstant, railFor } from '../viewer/cinema-math.js';
import { sunTimes, sunPosition } from '../viewer/sun.js';
import { CAMPUS } from '../viewer/geo.js';
import { montclairClock } from '../viewer/finds-math.js';
import { parseTracks, planDay, trainsOn, consist, carPose } from '../viewer/trains-math.js';
import { ceilingOver, flightLimit, clampToLimit } from '../viewer/flight-math.js';
import { heightsOf } from '../viewer/bloomfield-math.js';
import { NAMES, LOW_SUN, sunClear } from '../viewer/weather-math.js';

const json = f => JSON.parse(readFileSync(new URL(`../viewer/${f}`, import.meta.url)));
const D = Math.PI / 180;
/** What the tests need of each place: its record, how far its visitor may fly, its trains and what its captions may say. */
const town = json('bloomfield.json'), townTrains = parseTracks(town), campusTrains = parseTracks(json('tracks.json'));
const PLACES = {
  montclair: { place: MONTCLAIR, limit: flightLimit(campusTiles(), { skirtHalf: 2000, floorY: 100 }), routes: campusTrains.routes, plan: planDay(json('service.json').timetables[0], campusTrains), follow: ['line', 'approach', 'follow'] },
  bloomfield: { place: BLOOMFIELD, limit: { ...town.limit, y1: ceilingOver(heightsOf(town.ground).low, Math.max(...[0, 2].map(i => town.bounds.max[i] - town.bounds.min[i]))) }, // as viewer/away.js sets it
    routes: townTrains.routes, plan: planTown(json('bloomfield-trains.json').timetables[0], townTrains), follow: ['townline'] },
};
const ALL = Object.entries(PLACES).flatMap(([where, { place, limit }]) => Object.entries(place.shots).map(([id, s]) => [`${where} ${id}`, s, limit]));
const unit = v => { const l = Math.hypot(...v); return v.map(x => x / l); };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);

test('every shot of the library moves calmly: at most 15 % of the frame a second, no roll to speak of, inside the flight limit', () => {
  for (const [id, s, limit] of ALL) {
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
  for (const [id, s] of ALL) for (const k of [0, s.still ?? 0.5, 1]) {
    const p = shotPose(s, k * s.seconds), ahead = new Vector3(...p.target).sub(new Vector3(...p.position)).normalize();
    const least = Math.min(...corners.map(c => Math.abs(c.dot(ahead)))); assert.ok(least > 1e-3, `${id} at ${k}: ${least}`);
  }
});

test('every shot is whole: a lens, a light, keys for the camera and for what it looks at', () => {
  for (const [id, s] of ALL) {
    assert.ok(s.seconds >= 10 && s.seconds <= 60, id);
    assert.ok((s.fov >= 8 && s.fov <= 60) !== (s.hold > 0), `${id}: a lens or a dolly zoom`);
    assert.ok(s.fly ? s.fly.length > 2 && !s.pos && !s.look && [s.chase.from, s.chase.to].every(c => c.length === 3) : s.pos.length >= 1 && s.look.length >= 1, id);
    assert.ok([...s.pos ?? [], ...s.look ?? [], ...s.fly ?? []].every(p => p.length === 3 && p.every(Number.isFinite)), id);
    if (s.light === 'train') assert.ok(Number.isFinite(s.train), `${id}: when the train comes`);
    else assert.ok(['set', 'rise'].includes(s.light[0]) && s.light.slice(1).every(Number.isFinite), id);
    // a far near plane only where nothing is near: from the lens it cuts a thing open
    assert.ok((s.near ?? 0.3) <= (s.far ? 10 : 3), id);
  }
});

test('captions are names of the place, or say what is in view', () => {
  const streets = json('search.json').streets.filter(s => s.map === 1).map(s => s.name), names = {
    montclair: new Set([...json('places.json').places.map(p => p.name), ...json('finds.json').finds.map(f => f.place)]),
    bloomfield: new Set([...town.places.map(p => p.name), ...streets]),
  };
  const others = { montclair: new Set([
    'University Promenade', // docs/ROADMAP.md: the walk from the Science Quad to Morehead Hall
    'The Red Hawk', // the bronze hawk with its wings up beside the stairs to Cole Hall
    'Street Crossing', // George Segal's seven figures west of Cole Hall
    'Montclair State University station', // NJ Transit's name for it (njtransit.com, station list)
    'US 46', // the highway below Overlook Terrace, with its signs
    'Toward Manhattan, 20 km east', 'The skyline after dark', 'Sunrise behind Manhattan',
    'College Avenue', // it begins between the two gate houses on Normal Avenue (search.json)
    'The Village', 'Hawk Crossings', // the groups of halls by these names (AGENTS.md rule 16)
    'train', // the planner writes the train's own time here
  ]), bloomfield: new Set([
    'The skyline after dark', 'Bloomfield', 'Toward Manhattan, 18 km east', // from the Green to the Empire State Building: 18.6 km
    "Soldiers' and Sailors' Monument", // tools/town/bloomfield/monument.py
    'train',
  ]) };
  for (const [where, { place }] of Object.entries(PLACES)) for (const [id, s] of Object.entries(place.shots)) if (s.caption !== null) assert.ok(names[where].has(s.caption) || others[where].has(s.caption), `${where} ${id}: ${s.caption}`);
});

test('every shot says what it shows and when it may play, so that the planner can draw it', () => {
  const themes = new Set(['skyline', 'train', 'building', 'detail', 'art', 'stadium', 'lights', 'inside', 'place', 'plan', 'walk']);
  for (const [id, s] of ALL) {
    assert.ok(themes.has(s.theme), `${id}: ${s.theme}`); for (const h of s.hours?.split(' ') ?? []) assert.ok(HOURS[h], `${id}: ${h}`);
    for (const w of s.air ?? []) assert.ok(NAMES.includes(w), `${id}: ${w}`);
    assert.ok(!s.floods || hoursOf(s).every(h => h === 'dusk' || h === 'night'), `${id}: floodlights by day`);
  }
  for (const [where, { place: { shots } }] of Object.entries(PLACES)) for (const [id, s] of Object.entries(shots)) assert.ok(!s.then || shots[s.then], `${where} ${id}: then ${s.then}`);
  const count = t => Object.values(SHOTS).filter(s => s.theme === t).length; for (const t of themes) assert.ok(count(t) >= 1, t);
  for (const h of Object.keys(HOURS)) assert.ok(Object.values(SHOTS).filter(s => hoursOf(s).includes(h)).length >= 6, `${h}: too few to choose from`);
});

test('a programme goes one way through its day, in weathers that it asks for', () => {
  for (const { place } of Object.values(PLACES)) for (const [id, p] of Object.entries(place.programmes)) {
    const order = Object.keys(HOURS); let last = 0;
    for (const a of p.acts) {
      const at = order.indexOf(a.hour); assert.ok(at >= last, `${id}: ${a.hour}`); last = at; assert.ok(a.shots >= 1, id); assert.ok(!a.train || a.hour === 'gold', `${id}: the train comes before sunset`);
      for (const w of [a.weather ?? 'clear', a.after ?? 'clear'].flat()) { assert.ok(NAMES.includes(w), `${id}: no weather ${w}`); assert.ok(w === 'clear' || p.needs.includes(w), `${id} needs ${w} and does not say so`); }
    }
  }
  for (const { place } of Object.values(PLACES)) assert.ok(Object.values(place.programmes).filter(p => !p.needs.length && !p.months).length, 'one programme always plays');
});

test('on every day of the year the sun of a row that stands still is high enough for its shadows, or has gone', () => {
  const seen = new Set();
  const height = ms => sunPosition(new Date(ms), CAMPUS.lat, CAMPUS.lon).elevation;
  for (let day = 0; day < 500; day++) { // to the middle of May 2027: some programmes play on a day of their own
    const noon = new Date(Date.UTC(2026, 0, 1 + day, 17)), t = sunTimes(noon, CAMPUS.lat, CAMPUS.lon), sun = { sunrise: +t.sunrise, sunset: +t.sunset };
    for (const [where, { place, plan }] of Object.entries(PLACES)) for (const [id, p] of Object.entries(place.programmes)) {
      const rail = railFor(plan, montclairClock(t.sunset).minute * 60, place.rail); assert.ok(rail, `${where}: a train on day ${day}`);
      if (p.date && p.date !== noon.toISOString().slice(0, 10)) continue;
      seen.add(`${where} ${id}`);
      const lights = [['the train', rail.light], ...p.acts.flatMap(({ hour }) => [[hour, HOURS[hour]], ...Object.entries(place.shots).filter(([, s]) => s.light !== 'train' && hoursOf(s).includes(hour)).map(([name, s]) => [name, lightIn(s, hour)])])];
      for (const [name, light] of lights) {
        if (light.length > 2) continue; // a time lapse goes through sunset
        const up = height(lightInstant(light, 0, sun));
        assert.ok(sunClear(up) === 0 || Math.sin(up * D) > LOW_SUN, `${where} ${id} ${name}, day ${day}: the sun ${up.toFixed(1)} degrees up, too low for its shadows`);
      }
    }
  }
  assert.deepEqual([...seen].sort(), Object.entries(PLACES).flatMap(([where, { place }]) => Object.keys(place.programmes).map(id => `${where} ${id}`)).sort());
});

test('the train is in each of its shots from the first seconds, whichever train of the year it is', () => {
  const loco = consist().cars[0];
  for (const { place, plan, routes, follow } of Object.values(PLACES)) {
  const trains = new Set(); for (let set = 16.4; set < 20.6; set += 0.05) trains.add(railFor(plan, set * 3600, place.rail).at);
  assert.ok(trains.size > 3);
  for (const at of trains) for (const id of follow) {
    const s = place.shots[id], seen = t => { // its locomotive inside the frame
      const q = trainsOn(plan, at + s.train + t).find(q => q.dir === 'west' && q.run.stops.some(w => w.name === place.rail.stop && w.from === at)); if (!q) return false; const c = carPose(routes[q.route], q.s, loco),
        p = shotPose(s, t), ahead = unit(p.target.map((v, k) => v - p.position[k])), right = unit(cross(ahead, [0, 1, 0])), v = [c.x, c.y + 2, c.z].map((w, k) => w - p.position[k]);
      const d = dot(v, ahead), h = Math.tan(p.fov / 2 * D) * d; return d > 0 && Math.abs(dot(v, right)) < h * 16 / 9 && Math.abs(dot(v, cross(right, ahead))) < h;
    };
    const times = Array.from({ length: s.seconds * 5 }, (_, i) => i / 5).filter(seen);
    assert.ok(times[0] <= 2 && times.length / 5 > s.seconds * 0.6, `${id}, the train of ${at / 3600}: in the frame from ${times[0]} s for ${times.length / 5} s`);
  }
  }
});

test('the pose files of the film hold every shot of each place', () => {
  const poses = f => JSON.parse(readFileSync(new URL(`../tools/viewer-test/poses/${f}`, import.meta.url)));
  assert.deepEqual(poses('film.json'), Object.keys(SHOTS).map(id => ({ name: id, strip: { film: id } })), 'write the names of viewer/film-shots.js into it again');
  assert.deepEqual(poses('film-bloomfield.json'), Object.keys(BLOOMFIELD.shots).map(id => ({ name: id, away: 'bloomfield', strip: { film: id } })), 'write the names of viewer/film-bloomfield.js into it again');
});

test('no name of a shot is used in both places: a visitor has seen a shot by its name', () => {
  assert.deepEqual(Object.keys(BLOOMFIELD.shots).filter(id => id in SHOTS), []);
});

test('in Bloomfield a shot is made only about a place that is public by its kind, and nobody looks at a home after dark', () => {
  const some = town.places.filter(BLOOMFIELD.about).map(p => p.name), none = town.places.filter(p => !BLOOMFIELD.about(p)).map(p => p.name);
  for (const name of ['Bloomfield Public Library', 'Sacred Heart Church', 'College Hall', 'Westminster Arts Center', 'Bloomfield Town Green']) assert.ok(some.includes(name), name);
  for (const name of ['Franklin Street Residence Hall', 'Residence Hall', 'Clee Hall']) assert.ok(none.includes(name), name);
  for (const [id, p] of Object.entries(BLOOMFIELD.programmes)) assert.ok(['day', 'gold'].includes(p.acts[0].hour), `${id}: its first shot can be made about a place near the visitor, and is by day`);
});

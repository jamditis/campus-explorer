import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import {
  layerGains, roadDistance, streetSegments, loopBounds, joinSeam, smoothstep, season, indoorGains, muffled, throughWalls, roomSize, echoOf, fillEcho,
  CALLS, callsNow, pickCall, callGap, surfaceOf, STEPS, onsets, LAYERS, PONDS, pondDistance, loudestTrain,
} from '../viewer/sound-math.js';

const near = (a, b, eps = 1e-6) => assert.ok(Math.abs(a - b) <= eps, `${a} != ${b}`);

test('smoothstep clamps and eases', () => {
  near(smoothstep(0, 10, -5), 0); near(smoothstep(0, 10, 15), 1); near(smoothstep(0, 10, 5), 0.5);
});

const MAY = 142, JULY = 200, SEPT = 265, NOV = 318, JAN = 20, APRIL = 100;
const heard = (at, floor = 0.02) => Object.entries(layerGains({ height: 2, road: 500, ...at })).filter(([k, v]) => v > floor && k !== 'traffic' && k !== 'wind').map(([k]) => k).sort();

test('each season has its own day and its own night', () => {
  assert.deepEqual(heard({ day: APRIL, elevation: 30 }), ['birds', 'spring']);
  assert.deepEqual(heard({ day: MAY, elevation: 30 }), ['birds', 'leaves']);
  assert.deepEqual(heard({ day: JULY, elevation: 50 }), ['birds', 'cicadas', 'leaves']);
  assert.deepEqual(heard({ day: NOV, elevation: 20 }), ['birds', 'dry', 'winter'].filter(k => layerGains({ day: NOV, elevation: 20, height: 2, road: 500 })[k] > 0.02));
  assert.deepEqual(heard({ day: JAN, elevation: 20 }), ['winter']);
  assert.deepEqual(heard({ day: APRIL, elevation: -20, pond: 40 }), ['peepers']);
  assert.deepEqual(heard({ day: SEPT, elevation: -20 }), ['crickets', 'insects', 'leaves']);
  assert.deepEqual(heard({ day: JAN, elevation: -20 }), [], 'no insects on a winter night');
});

test('birds sing most round sunrise; day and night overlap at dusk; the frogs are at the ponds', () => {
  const at = more => layerGains({ height: 2, road: 500, day: MAY, ...more });
  assert.ok(at({ elevation: 6 }).birds > 1.4 * at({ elevation: 60 }).birds);
  const dusk = layerGains({ height: 2, road: 500, day: JULY, elevation: -3 });
  assert.ok(dusk.birds > 0.05 && dusk.insects > 0.05);
  const frogs = pond => layerGains({ height: 2, road: 500, day: APRIL, elevation: -20, pond }).peepers;
  assert.ok(frogs(30) > 0.45 && frogs(300) < 0.3 * frogs(30) && frogs(1500) < 0.04);
  near(pondDistance(PONDS[0][0] + 3, PONDS[0][1] + 4), 5);
});

test('a season goes over New Year, and is whole between its days', () => {
  near(season(1, 310, 340, 425, 445), 1); near(season(365, 310, 340, 425, 445), 1); near(season(180, 310, 340, 425, 445), 0);
  near(season(60, 310, 340, 425, 445), 1); assert.ok(season(75, 310, 340, 425, 445) < 0.7); near(season(100, 60, 90, 120, 140), 1);
});

test('nature layers fade with height; wind rises', () => {
  const low = layerGains({ elevation: 30, height: 2, road: 500 }), high = layerGains({ elevation: 30, height: 450, road: 500 });
  near(high.birds, 0); assert.ok(high.wind > low.wind); near(low.wind, 0.16);
});

test('people are heard inside while the buildings are open, the crowd only in a large room', () => {
  assert.deepEqual(indoorGains({ indoors: false, area: 500, hour: 12 }), { hall: 0, lobby: 0, tone: 0 });
  const noon = indoorGains({ indoors: true, area: 400, hour: 12 }), office = indoorGains({ indoors: true, area: 14, hour: 12 }), night = indoorGains({ indoors: true, area: 400, hour: 3 });
  assert.ok(noon.lobby > 0.3 && office.lobby === 0 && office.hall > 0.2 && night.lobby === 0 && night.hall < 0.1);
  assert.ok(indoorGains({ indoors: true, area: 400, hour: 12, weekday: 0 }).lobby < 0.5 * noon.lobby);
});

test('walls dull what is outside, an open door lets some of it in, a canopy hardly changes it', () => {
  const room = muffled({ indoors: true }), door = muffled({ indoors: true, door: 1 }), canopy = muffled({ roof: true, walls: 0.4 }), deck = muffled({ roof: true, walls: 1 });
  assert.equal(muffled({ indoors: false }), 0); assert.equal(room, 1); assert.ok(door < 0.5); assert.equal(canopy, 0); assert.ok(deck > 0.4 && deck < room);
  near(throughWalls(0).hertz, 20000); near(throughWalls(1).hertz, 420, 1e-3); assert.ok(throughWalls(1).gain < 0.3 && throughWalls(0).gain === 1);
});

test('a larger room rings longer, carpet shortens it', () => {
  const office = roomSize([2, 2, 2, 2], 2.7), lobby = roomSize([12, 9, 14, null], 7);
  near(office.area, Math.PI * 4); assert.equal(office.closed, 1); assert.equal(lobby.closed, 0.75);
  const seconds = more => echoOf({ indoors: true, ...more }).seconds;
  assert.ok(seconds({ volume: office.volume }) < seconds({ volume: 400 }) && seconds({ volume: 400 }) < seconds({ volume: lobby.volume }));
  assert.ok(seconds({ volume: 400, soft: true }) < 0.5 * seconds({ volume: 400 })); assert.equal(echoOf({ indoors: false }).name, 'open');
  const d = new Float32Array(4000); let k = 1; fillEcho([d], 4000, 1, () => (k = (k * 16807) % 2147483647) / 2147483647);
  const e = (a, b) => d.slice(a, b).reduce((s, v) => s + v * v, 0);
  near(e(0, 4000), 1, 1e-3); assert.ok(e(0, 1000) > 50 * e(2000, 3000), 'it dies away');
});

test('the calls of the moment: by day, sun and place, never indoors, from high up or in heavy rain', () => {
  const names = at => callsNow({ day: MAY, elevation: 15, height: 2, ...at }).map(c => c.name);
  assert.ok(names({}).includes('robin') && !names({}).includes('redwing') && !names({}).includes('owl'));
  assert.ok(names({ pond: 20 }).includes('redwing')); assert.deepEqual(names({ day: JAN, elevation: -30 }), ['owl']); assert.deepEqual(names({ elevation: -30 }), []);
  assert.ok(names({ day: JAN }).includes('jay') && names({ day: 364 }).includes('sparrow') && !names({ day: JAN }).includes('robin'));
  for (const off of [{ indoors: true }, { height: 200 }, { falling: 1 }]) assert.deepEqual(names(off), []);
  const list = callsNow({ day: MAY, elevation: 15, height: 2 });
  assert.equal(pickCall([], 0.5), null); assert.equal(pickCall(list, 0), list[0]); assert.equal(pickCall(list, 0.9999), list.at(-1));
  const winter = callsNow({ day: JAN, elevation: 15, height: 2 });
  assert.ok(callGap(list, 0.5) < callGap(winter, 0.5) && callGap(winter, 1) <= 67.5 && callGap(list, 0) > 1.5);
});

test('a step sounds of what the foot meets', () => {
  const on = (cat, mat, more) => surfaceOf({ cat, mat }, more);
  assert.equal(on('concrete', 'SW_concrete'), 'stone'); assert.equal(on('concrete', 'x', { wet: 1 }), 'wet'); assert.equal(on('concrete', 'x', { white: 1 }), 'snow');
  assert.equal(on('grass', 'SW_lawn'), 'grass'); assert.equal(on('', 'SW_carpet_navy', { indoors: true }), 'carpet'); assert.equal(on('stone', 'SW_terrazzo', { indoors: true, white: 1, wet: 1 }), 'floor');
  assert.equal(on('wood', 'SW_wood_stage', { indoors: true }), 'wood'); assert.equal(on('gravel', ''), 'gravel'); assert.equal(on(undefined, undefined), 'stone');
  for (const kind of ['stone', 'floor', 'wet', 'wood', 'carpet', 'grass', 'gravel']) assert.ok(STEPS[kind].length >= 2, kind);
});

test('the steps in a recording are found, not the pauses', () => {
  const rate = 1000, d = new Float32Array(5000).map((_, i) => (i % 700 >= 300 && i % 700 < 420 ? 0.8 : 0.01) * (i % 2 ? 1 : -1)), at = onsets(d, rate);
  assert.equal(at.length, 7); for (const [i, a] of at.entries()) near(a, 300 + 700 * i, 25);
});

test('every loop and clip is there in both formats, and every call has takes inside its file', () => {
  const dir = new URL('../viewer/sound/', import.meta.url), clips = JSON.parse(readFileSync(new URL('clips.json', dir)));
  for (const name of [...LAYERS, 'train', ...Object.keys(clips)]) for (const ext of ['webm', 'm4a']) assert.ok(existsSync(new URL(`${name}.${ext}`, dir)), `${name}.${ext}`);
  for (const c of CALLS) assert.ok(clips[c.name]?.length && clips[c.name].every(([a, s]) => a > 0 && s > 0.5), c.name);
  assert.equal(clips.door.length % 2, 0, 'as many doors that open as doors that shut');
  const credits = readFileSync(new URL('CREDITS.md', dir), 'utf8');
  for (const name of [...LAYERS, 'train', ...Object.keys(clips)]) assert.ok(credits.includes('`' + name + '`'), `${name} has its source in CREDITS.md`);
});

test('traffic rises near a street and is quieter at night', () => {
  const at = road => layerGains({ elevation: 30, height: 2, road }).traffic;
  near(at(5), 0.5); assert.ok(at(50) < at(5) && at(400) < at(50)); assert.ok(at(1e6) >= 0.05);
  near(layerGains({ elevation: -30, height: 2, road: 5 }).traffic, 0.25);
  near(at(Infinity), 0.05, 1e-3);
});

test('street segments and distance to them', () => {
  const paths = { nodes: [0, 0, 10, 0, 0, 50], edges: [[0, 1, 4, 0], [0, 2, 0, 0]], flags: { street: 4 } };
  const segs = streetSegments(paths);
  assert.deepEqual([...segs], [0, 0, 10, 0]);
  near(roadDistance(5, 3, segs), 3); near(roadDistance(13, 4, segs), 5);
  assert.equal(roadDistance(0, 0, new Float32Array(0)), Infinity);
});

test('loop bounds skip encoder silence at both ends only', () => {
  const d = new Float32Array([0, 0, 0.5, 0, -0.5, 0.2, 0, 0]);
  assert.deepEqual(loopBounds(d), { start: 2, end: 6 });
  assert.deepEqual(loopBounds(d, 1), { start: 1, end: 7 });
});

test('the seam ramp makes the last sample meet the first, leaving the rest', () => {
  const d = new Float32Array([0, 0.4, 0.1, 0.1, 0.1, 0.1, -0.5, 0]);
  joinSeam(d, { start: 1, end: 7 }, 2);
  near(d[6], 0.4); near(d[5], 0.1 + 0.45); near(d[4], 0.1); near(d[1], 0.4);
});

test('the train heard is the loudest one, so one that stands does not silence one that comes', () => {
  const stands = { speed: 0, d: 28 }, comes = { speed: 15.6, d: 189 }, far = { speed: 20, d: 600 };
  assert.equal(loudestTrain([stands, comes, far]).train, comes);
  assert.equal(loudestTrain([stands, far, comes]).train, comes, 'in any order');
  assert.ok(loudestTrain([{ speed: 3, d: 25 }, comes]).train.d === 25, 'a slow train beside the walker is louder than a fast one far off');
  assert.equal(loudestTrain([stands]), null, 'a train that stands makes no rolling sound');
  assert.equal(loudestTrain([{ speed: 20, d: 1000 }]), null, 'too far');
  assert.equal(loudestTrain([]), null);
});

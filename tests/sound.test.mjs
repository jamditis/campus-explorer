import test from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync, existsSync } from 'node:fs';
import {
  layerGains, roadDistance, streetSegments, loopBounds, smoothstep, season, indoorGains, muffled, throughWalls, roomSize,
  CALLS, callsNow, pickCall, callGap, INDOORS, LAYERS, PONDS, pondDistance, blows, engine, loudest, trainPhase, wheels, breath, passage, rainMix, waver, WATERS, HIGHWAYS, highwayLevel, absorption, echoSeconds, roomEcho,
} from '../viewer/sound-math.js';
import { parsePaths } from '../viewer/route-math.js';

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
  assert.ok(frogs(30) > 1.5 * dusk.insects && frogs(300) < 0.3 * frogs(30) && frogs(1500) < 0.06);
  near(pondDistance(PONDS[0][0] + 3, PONDS[0][1] + 4), 5);
});

test('a season goes over New Year, and is whole between its days', () => {
  near(season(1, 310, 340, 425, 445), 1); near(season(365, 310, 340, 425, 445), 1); near(season(180, 310, 340, 425, 445), 0);
  near(season(60, 310, 340, 425, 445), 1); assert.ok(season(75, 310, 340, 425, 445) < 0.7); near(season(100, 60, 90, 120, 140), 1);
});

test('nature layers fade with height; wind rises', () => {
  const low = layerGains({ elevation: 30, height: 2, road: 500 }), high = layerGains({ elevation: 30, height: 450, road: 500 });
  near(high.birds, 0); assert.ok(high.wind > 2 * low.wind && low.wind < 0.5 * low.birds);
});

test('a building that nobody is in has only its own air: the same by day and by night, more of it in a large room', () => {
  assert.deepEqual(INDOORS, ['room', 'vent']); assert.deepEqual(indoorGains({ indoors: false, area: 500 }), { room: 0, vent: 0 });
  const lobby = indoorGains({ indoors: true, area: 400 }), office = indoorGains({ indoors: true, area: 14 });
  assert.ok(lobby.room > 1.4 * office.room && office.vent > lobby.vent);
  for (const g of [lobby, office]) assert.ok(g.room + g.vent < 0.5 * layerGains({ elevation: 10, height: 2, road: 500, day: MAY }).birds, 'quiet: well under the birds outside');
});

test('every layer swells and falls on its own, smoothly, and what the wind moves does so together', () => {
  for (const name of LAYERS) {
    const v = Array.from({ length: 14400 }, (_, t) => breath(name, t / 4)), db = v.map(x => 20 * Math.log10(x));
    assert.ok(Math.max(...db) - Math.min(...db) > 1.2 && Math.max(...db) < 8 && Math.min(...db) > -8, name);
    assert.ok(v.every((x, i) => !i || Math.abs(db[i] - db[i - 1]) < 0.8), `${name} never jumps`);
    assert.ok(Math.abs(db.reduce((a, x) => a + x, 0) / db.length) < 1.2, `${name} stays round its own level`);
  }
  for (let t = 0; t < 90; t += 3) assert.equal(Math.sign(breath('wind', t) - 1), Math.sign(breath('leaves', t) - 1));
  assert.notEqual(breath('birds', 40), breath('winter', 40)); assert.equal(waver(7.3, 2), waver(7.3, 2));
});

test('the passages of a recording have no order: inside it, long enough to fade, never twice from the same place', () => {
  let before = null; const starts = new Set();
  for (let i = 0; i < 500; i++) {
    const [at, seconds] = passage(40, before, (i * 0.618034) % 1, (i * 0.41421) % 1);
    assert.ok(at >= 0 && at + seconds <= 40 + 1e-9 && seconds >= 14 && seconds <= 16, `${at} ${seconds}`);
    if (before != null) assert.ok(Math.abs(at - before) > 4, 'away from the last one'); before = at; starts.add(Math.round(at));
  }
  assert.ok(starts.size > 15); const [at, seconds] = passage(5, 1, 0.999, 1); assert.ok(at + seconds <= 5 + 1e-9);
});

test('the rain: soft at first, the heavy shower only when it falls hard; drops under a tree; taps on the window of a room', () => {
  const sum = m => Object.values(m).reduce((a, v) => a + v, 0), rain = rainMix({ level: 1 }), storm = rainMix({ level: 1.5 });
  assert.equal(sum(rainMix({ level: 0, sway: 1, trees: true, indoors: true })), 0);
  assert.ok(rain.rain > 5 * rain.downpour && storm.downpour > storm.rain); assert.ok(rainMix({ level: 1, sway: 1 }).downpour > 0.3, 'a swell of the rain turns into a shower');
  assert.ok(rainMix({ level: 1, sway: -1 }).rain < 0.4 * rain.rain, 'and it nearly stops');
  assert.ok(rainMix({ level: 1, trees: true }).drops > 2 * rain.drops && rainMix({ level: 1, height: 100 }).drops === 0);
  const canopy = rainMix({ level: 1, roof: true });
  assert.ok(sum(canopy) - canopy.pane < 0.7 * sum(rain), 'farther off under a roof'); assert.equal(rain.pane, 0);
  assert.ok(canopy.pane > 0.1 && rainMix({ level: 1, indoors: true }).pane > canopy.pane, 'it drums on a canopy, and on the window of a room');
});

test('walls dull what is outside, an open door lets some of it in, a canopy hardly changes it', () => {
  const room = muffled({ indoors: true }), door = muffled({ indoors: true, door: 1 }), canopy = muffled({ roof: true, walls: 0.4 }), deck = muffled({ roof: true, walls: 1 });
  assert.equal(muffled({ indoors: false }), 0); assert.equal(room, 1); assert.ok(door < 0.5); assert.equal(canopy, 0); assert.ok(deck > 0.4 && deck < room);
  near(throughWalls(0).hertz, 20000); near(throughWalls(1).hertz, 420, 1e-3); assert.ok(throughWalls(1).gain < 0.3 && throughWalls(0).gain === 1);
});

test('the size of a room comes from its walls', () => {
  const office = roomSize([2, 2, 2, 2]), lobby = roomSize([12, 9, 14, null]);
  near(office.area, Math.PI * 4); assert.equal(office.closed, 1); assert.equal(lobby.closed, 0.75); assert.ok(lobby.area > office.area);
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

test('every sound is a file: the viewer makes none itself, but for a card\'s hum and chime', () => {
  const dir = new URL('../viewer/', import.meta.url);
  const cards = readFileSync(new URL('cards.js', dir), 'utf8'); // one place for the hum, one for the chime, no more
  assert.equal(cards.match(/createOscillator|OscillatorNode/g).length, 1); assert.equal(cards.match(/createBuffer\(|new AudioBuffer\(/g).length, 1);
  for (const f of readdirSync(dir).filter(n => n.endsWith('.js') && n !== 'cards.js')) assert.doesNotMatch(readFileSync(new URL(f, dir), 'utf8'), /createOscillator|OscillatorNode|\.createBuffer\((?!\))|new AudioBuffer\(/, f); // WebGL's createBuffer() takes nothing, a sound's takes its length
});

test('every bed and clip is there in both formats, and every call has takes inside its file', () => {
  const dir = new URL('../viewer/sound/', import.meta.url), clips = JSON.parse(readFileSync(new URL('clips.json', dir)));
  for (const name of [...LAYERS, 'train', 'engine', 'rain', 'drops', 'downpour', 'pane', 'crowd', 'rink', ...Object.keys(clips)]) for (const ext of ['webm', 'm4a']) assert.ok(existsSync(new URL(`${name}.${ext}`, dir)), `${name}.${ext}`);
  for (const c of CALLS) assert.ok(clips[c.name]?.length && clips[c.name].every(([a, s]) => a > 0 && s > 0.5), c.name);
  for (const name of ['thunder', 'roll', 'rumble', 'bell', 'practice', 'singers', 'hawk', 'trainbell', 'trainbrake', 'trainhorn']) assert.ok(clips[name]?.length, name);
  assert.equal(clips.door.length % 2, 0, 'as many doors that open as doors that shut');
  const credits = readFileSync(new URL('CREDITS.md', dir), 'utf8');
  for (const name of [...LAYERS, 'train', 'engine', 'rain', 'drops', 'downpour', 'pane', 'crowd', 'rink', ...Object.keys(clips)]) assert.ok(credits.includes('`' + name + '`'), `${name} has its source in CREDITS.md`);
});

test('traffic rises near a street and is quieter at night', () => {
  const at = road => layerGains({ elevation: 30, height: 2, road }).traffic;
  assert.ok(at(50) < at(5) && at(400) < at(50) && at(5) > 2 * at(1e6)); near(at(5), at(0));
  assert.ok(layerGains({ elevation: -30, height: 2, road: 5 }).traffic < 0.65 * at(5));
  assert.ok(at(Infinity) > 0.05, 'a hum everywhere'); near(at(Infinity), at(1e6), 1e-3);
});

test('running water is heard near it: the brook all year, the fountain in the warm months, both only in Bloomfield', () => {
  const at = more => layerGains({ elevation: 30, height: 2, road: 500, day: JULY, ...more });
  assert.equal(at({}).brook + at({}).fountain, 0);
  assert.ok(at({ brook: 3 }).brook > 2 * at({ brook: 40 }).brook && at({ brook: 95 }).brook === 0);
  assert.ok(at({ fountain: 5 }).fountain > 0.4 && at({ fountain: 85 }).fountain === 0 && at({ fountain: 5, day: JAN }).fountain === 0);
  assert.equal(WATERS.campus, undefined);
  assert.ok(roadDistance(-307, 7187, WATERS.bloomfield.brook) < 12, 'the open run by the middle of the town');
  near(roadDistance(-133, 7148, WATERS.bloomfield.fountain), 3);
  assert.ok(roadDistance(-400, 6792, WATERS.bloomfield.brook) > 8, 'no line across a culvert');
});

test('leaves rustle where trees stand, and hardly in the open', () => {
  const at = trees => layerGains({ elevation: 30, height: 2, road: 500, day: JULY, trees }).leaves;
  assert.ok(at(8) > 4 * at(0) && at(0) > 0); near(at(8), at(undefined));
});

test('a highway hums far off: more at night, more downwind, and it adds to the traffic', () => {
  const at = more => highwayLevel({ x: -100, z: 7050, segs: HIGHWAYS.bloomfield, elevation: 30, ...more });
  const noon = at({}), night = at({ elevation: -20 }), down = at({ wind: { speed: 6, way: [-1, 0] } }), up = at({ wind: { speed: 6, way: [1, 0] } });
  assert.ok(noon > 20 && noon < 40 && night === noon + 3 && down > noon + 4 && up < noon - 4);
  assert.ok(at({ x: 450 }) > noon + 10); assert.equal(highwayLevel({ x: 0, z: 0, elevation: 0 }), null);
  const g = highway => layerGains({ elevation: 30, height: 2, road: 500, highway }).traffic;
  assert.ok(g(at({ x: 450 })) > 1.3 * g(null));
  for (const segs of Object.values(HIGHWAYS)) assert.ok(segs.length > 40);
});

test('each room has its own air, from its size and what its surfaces are made of', () => {
  const walls = name => Array(8).fill(name);
  const library = echoSeconds({ area: 430, height: 3.3, up: 'SW_stucco_interior_ceiling', down: 'SW_stone_carpet_interior', walls: walls('SW_stone_books_interior') });
  const hall = echoSeconds({ area: 190, height: 8.3, up: 'SW_coat_interior', down: 'SW_stone_terrazzo_interior', walls: walls('SW_glass_interior_partition') });
  const office = echoSeconds({ area: 17, height: 3.5, up: 'SW_stucco_interior_ceiling', down: 'SW_rubber_interior', walls: walls('SW_stucco_interior_wall') });
  const deck = echoSeconds({ area: 500, height: 4, up: 'SW_concrete_deck', down: 'SW_concrete_deck', walls: walls(undefined) });
  assert.equal(echoSeconds({ area: 0, height: 3, walls: Array(8).fill('wall') }), 0);
  assert.ok(library < 0.5 && office < 0.7 && hall > 2 && deck < library * 3 && absorption(undefined) === 1);
  const heard = (area, seconds) => indoorGains({ indoors: true, area, seconds });
  assert.ok(heard(190, hall).room > 1.5 * heard(430, library).room, 'a hall rings, a library is hushed');
  assert.ok(heard(17, office).vent > heard(190, hall).vent);
  const e = roomEcho({ indoors: true, area: 190, seconds: hall }), soft = roomEcho({ indoors: true, area: 430, seconds: library });
  assert.ok(e.wet > 0.4 && soft.wet === 0 && soft.hertz < 2000 && e.hertz > 5000 && e.back.every(b => b > 0 && b <= 0.85));
  assert.deepEqual(roomEcho(null).back, [0, 0, 0]); assert.equal(roomEcho(null).hertz, 20000);
});

test('street segments and distance to them', () => {
  const segs = streetSegments(parsePaths({ nodes: [0, 0, 10, 0, 0, 50], edges: [[0, 1, 4, 0], [0, 2, 0, 0]] })); assert.equal(streetSegments(null).length, 0);
  assert.deepEqual([...segs], [0, 0, 10, 0]);
  near(roadDistance(5, 3, segs), 3); near(roadDistance(13, 4, segs), 5);
  assert.equal(roadDistance(0, 0, new Float32Array(0)), Infinity);
});

test('loop bounds skip encoder silence at both ends only', () => {
  const d = new Float32Array([0, 0, 0.5, 0, -0.5, 0.2, 0, 0]);
  assert.deepEqual(loopBounds(d), { start: 2, end: 6 });
  assert.deepEqual(loopBounds(d, 1), { start: 1, end: 7 });
});

test('the train heard is the loudest one, so one that stands does not silence one that comes', () => {
  const rolls = (speed, d) => ({ db: wheels(speed), d }), stands = rolls(0, 28), comes = rolls(15.6, 189), far = rolls(20, 600);
  assert.equal(loudest([stands, comes, far]), comes);
  assert.equal(loudest([stands, far, comes]), comes, 'in any order');
  assert.equal(loudest([rolls(4, 25), comes]).d, 25, 'a slow train beside the walker is louder than a fast one far off');
  assert.equal(loudest([stands]), null, 'a train that stands makes no rolling sound');
  assert.equal(loudest([rolls(20, 1000)]), null, 'too far');
  assert.equal(loudest([]), null);
  assert.ok(engine(1) > engine(0) + 6 && engine(1) < wheels(15), 'a locomotive that pulls is louder than one that stands, and not over its wheels at speed');
});

test('a train comes to its stop in parts, and only some blow their horn there', () => {
  const parts = [900, 190, 100, 8].map(left => trainPhase(left, false)); assert.deepEqual(parts, ['runs', 'comes', 'slows', 'brakes']);
  assert.equal(trainPhase(0, true), 'stands'); assert.equal(trainPhase(Infinity, false), 'runs', 'no stop ahead');
  const read = f => JSON.parse(readFileSync(new URL(`../viewer/${f}`, import.meta.url)));
  for (const [file, stop] of [['service.json', 'msu'], ['bloomfield-trains.json', 'bloomfield']]) for (const dir of ['west', 'east']) {
    const numbers = read(file).timetables[0].trains[dir].map(([n]) => n), share = numbers.filter(n => blows(n, stop)).length / numbers.length;
    assert.ok(share > 0.25 && share < 0.75, `${file} ${dir}: ${share}`); assert.ok(!numbers.some(n => blows(n, 'heights')), 'the quiet zone');
  }
});

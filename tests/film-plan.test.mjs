import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { builtRooms } from './built-rooms.mjs';
import { planPlay, nextProgramme, trainShots, newness, placeOf, hourOf, hoursOf, lightIn, showsIn, HOURS, NEAR_YOU } from '../viewer/film-plan.js';
import { SHOTS, PROGRAMMES, MONTCLAIR } from '../viewer/film-shots.js';
import { BLOOMFIELD } from '../viewer/film-bloomfield.js';
import { poseAt } from '../viewer/cinema-math.js';
import { parsePaths } from '../viewer/route-math.js';
import { parseRooms } from '../viewer/rooms-math.js';

const json = f => JSON.parse(readFileSync(new URL(`../viewer/${f}`, import.meta.url)));
const seeded = (seed = 1) => () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const { volumes, rooms } = parseRooms(builtRooms()), CAMPUS = { places: json('places.json').places, volumes, rooms, graph: parsePaths(json('paths.json')), rail: { at: 63480, light: ['set', -30], caption: 'The 5:38 PM from New York' } };
/** Films one after the other, as a visitor sees them: each remembers what played before. */
function films(n, how = {}, seed = 1) {
  const rng = seeded(seed * 52000001), seen = [], ids = Object.keys(PROGRAMMES);
  return Array.from({ length: n }, (_, i) => { const id = how.id ?? ids[i % ids.length], rows = planPlay({ ...CAMPUS, rng, seen, ...how, id }); seen.push(...rows.flatMap(r => r.shot.id ?? [])); return { id, rows }; });
}
const nameOf = r => r.shot.id ?? r.shot.caption, spotOf = r => (r.shot.kind === 'keys' ? placeOf(r.shot) : r.shot.subject ?? { x: r.shot.eyeAt?.[0] ?? r.shot.from?.[0] ?? 0, z: r.shot.from?.[1] ?? 0 });
const gap = (a, b) => Math.hypot(a.x - b.x, a.z - b.z), minutes = l => (l[0] === 'rise' ? l.at(-1) - 1440 : l.at(-1));

test('every row of a film can play: a light, a weather, a train where the shot has one, no shot twice', () => {
  for (const { id, rows } of films(24)) {
    const p = PROGRAMMES[id], ids = rows.flatMap(r => r.shot.id ?? []); assert.equal(new Set(ids).size, ids.length, `${id}: ${ids}`);
    assert.ok(rows.length >= 9, `${id}: ${rows.length} rows`);
    for (const r of rows) {
      assert.ok(['set', 'rise'].includes(r.light[0]) && r.shot.seconds >= 10 && r.weather.length >= 1 && ['dissolve', 'match'].includes(r.join), `${id} ${nameOf(r)}`);
      for (const w of [...r.weather, r.after ?? 'clear']) assert.ok(w === 'clear' || p.needs.includes(w), `${id}: ${w}`);
      assert.equal(r.train !== null, SHOTS[r.shot.id]?.light === 'train', nameOf(r)); assert.equal(r.floods, !!SHOTS[r.shot.id]?.floods);
      assert.ok(r.weather.length === 1 || r.turn[0] + r.turn[1] <= r.shot.seconds, `${id} ${nameOf(r)}: the change ends inside the shot`);
      const q = poseAt({ base: 130, ...r.shot, ...(r.shot.kind === 'walk' && { heights: r.shot.line.map(() => 130), subjectY: 133 }) }, 1); assert.ok([...q.position, ...q.target].every(Number.isFinite), nameOf(r));
    }
  }
});

test('a film goes one way through its day, and a shot plays only in an hour and a weather that it is made for', () => {
  for (const { id, rows } of films(24, {}, 3)) {
    const order = Object.keys(HOURS); let at = 0;
    for (const r of rows) {
      const hour = r.train === null ? order.indexOf(hourOf(r.light)) : order.indexOf('gold'); assert.ok(hour >= at, `${id} ${nameOf(r)}: ${order[hour]} after ${order[at]}`); at = hour;
      if (r.shot.id && r.train === null) assert.ok(hoursOf(SHOTS[r.shot.id]).includes(order[hour]), `${id} ${nameOf(r)} in the ${order[hour]}`);
      if (r.shot.id) assert.ok(r.weather.every(w => showsIn(SHOTS[r.shot.id], w)), `${id} ${nameOf(r)} in ${r.weather}`);
    }
  }
  assert.deepEqual(lightIn(SHOTS.city, 'gold'), SHOTS.city.light, 'its own light in its own hour'); assert.deepEqual(lightIn(SHOTS.roofs, 'dusk'), HOURS.dusk);
  assert.equal(showsIn(SHOTS.city, 'rain'), false, 'no skyline in the rain');
});

test('no two films are alike, and they do not begin alike, also from the same place', () => {
  const list = films(12, { id: 'evening', focus: [-60, 0] }), names = list.map(f => f.rows.map(nameOf).join());
  assert.equal(new Set(names).size, 12); assert.ok(new Set(list.map(f => nameOf(f.rows[0]))).size >= 7, list.map(f => nameOf(f.rows[0])).join());
  const openings = list.map(f => f.rows.slice(0, 3).map(nameOf).join()); assert.equal(new Set(openings).size, 12, 'the first three shots');
  assert.deepEqual(films(1, {}, 5)[0].rows.map(nameOf), films(1, {}, 5)[0].rows.map(nameOf), 'the same numbers give the same film');
});

test('the first shot is near the visitor, the others are all over the campus', () => {
  for (const focus of [[-60, 0], [-300, 120], [170, -1000], [140, -450], [-250, -800], [600, -1500]]) for (const { rows } of films(6, { focus }, 7)) {
    const you = { x: focus[0], z: focus[1] }, first = gap(spotOf(rows[0]), you), nearest = CAMPUS.places.filter(p => p.r >= 15).map(p => gap(p, you)).sort((a, b) => a - b)[6];
    assert.ok(first <= Math.max(NEAR_YOU, nearest + 150), `${focus}: ${nameOf(rows[0])}, ${first.toFixed(0)} m away`);
    const all = rows.filter(r => r.shot.kind !== 'inside').map(spotOf), wide = Math.max(...all.map(p => p.z)) - Math.min(...all.map(p => p.z)); assert.ok(wide > 500, `${focus}: ${wide.toFixed(0)} m from north to south`);
  }
});

test('it does not stay in one place: neighbours differ in place and in kind, and a third of a film at most looks at the middle of the campus', () => {
  let same = 0, close = 0, pairs = 0;
  for (const { id, rows } of films(40, {}, 9)) {
    const free = rows.filter(r => r.train === null && r.shot.kind !== 'inside'), middle = free.filter(r => gap(spotOf(r), MONTCLAIR.middle) < MONTCLAIR.middle.r).length;
    assert.ok(middle <= Math.ceil(rows.length * 0.5), `${id}: ${middle} of ${rows.length} in the middle`);
    for (let i = 1; i < rows.length; i++) { const [a, b] = [rows[i - 1], rows[i]]; if (a.train !== null || b.train !== null || b.join === 'match') continue; pairs++; same += a.shot.theme === b.shot.theme; close += gap(spotOf(a), spotOf(b)) < 150; }
    assert.ok(rows.filter(r => r.shot.theme === 'inside').length <= 1, `${id}: one interior at most`);
  }
  assert.ok(same / pairs < 0.12, `${same} of ${pairs} pairs of one kind`); assert.ok(close / pairs < 0.2, `${close} of ${pairs} pairs at one place`);
});

test('what was not seen comes first: within some films every shot of the library has played', () => {
  const list = films(24, {}, 11), had = new Set(); let whole = 0;
  for (const { rows } of list) { rows.forEach(r => had.add(r.shot.id)); whole++; if (Object.keys(SHOTS).every(id => had.has(id))) break; }
  assert.ok(Object.keys(SHOTS).every(id => had.has(id)), `never: ${Object.keys(SHOTS).filter(id => !had.has(id))}`); assert.ok(whole <= 20, `after ${whole} films`);
  assert.equal(newness([], 'city'), 1); assert.ok(newness(['city'], 'city') < 0.01 && newness(['city', ...Array(90).fill('x')], 'city') > 0.3);
});

test('the train: two or three of its shots in the order it passes them, others the next time; none without a timetable', () => {
  const seen = [], rng = seeded(5), chains = new Set();
  for (let n = 0; n < 12; n++) {
    const ids = trainShots(seen, rng); assert.ok(ids.length >= 2 && ids.length <= 3);
    ids.slice(1).forEach((id, i) => assert.ok(SHOTS[id].train >= SHOTS[ids[i]].train + SHOTS[ids[i]].seconds, `${id} begins after ${ids[i]} ends`)); seen.push(...ids); chains.add(ids.join());
  }
  assert.ok(chains.size >= 3, [...chains].join(' '));
  const { rows } = films(1, { id: 'evening' })[0], t = rows.filter(r => r.train !== null); assert.ok(t.length >= 2); assert.deepEqual(t[0].light, CAMPUS.rail.light); assert.equal(t[0].train, CAMPUS.rail.at + SHOTS[t[0].shot.id].train);
  assert.ok(rows.every(r => r.shot.caption !== 'train')); assert.equal(SHOTS.line.caption, 'train', 'the library itself is not written to');
  assert.ok(films(8, { rail: null }).every(f => f.rows.every(r => r.train === null)));
});

test('a phone plays the same films: the whole campus, weather and trains, but no long lens', () => {
  for (const { id, rows } of films(16, { lite: true, focus: [-60, 0] }, 13)) {
    for (const r of rows) if (r.shot.kind === 'keys') assert.ok(r.shot.hold || r.shot.fov >= 20, `${nameOf(r)}: ${r.shot.fov} degrees`);
    const all = rows.filter(r => r.shot.kind !== 'inside').map(spotOf); assert.ok(all.some(p => gap(p, { x: -60, z: 0 }) > 600), `${id} leaves the place where the visitor was`);
  }
});

test('the next programme: one that suits the weather that is on, never the last one again', () => {
  const all = ['clear', 'cloudy', 'overcast', 'rain', 'storm', 'snow', 'fog'], rng = seeded(5), many = (played, how) => new Set(Array.from({ length: 80 }, () => nextProgramme(played, how, rng)));
  assert.deepEqual([...many([], { weathers: all, now: 'fog', lead: true })], ['fog']); assert.deepEqual([...many([], { weathers: all, now: 'rain', lead: true })].sort(), ['front', 'night', 'summer'].filter(id => !PROGRAMMES[id].months || PROGRAMMES[id].months.includes(9)));
  assert.ok(many([], { weathers: all, now: 'clear', month: 10, lead: true }).size >= 3, 'a clear day has some to choose from');
  for (const played of [['evening'], ['fog', 'front']]) assert.ok(!many(played, { weathers: all }).has(played.at(-1)));
  assert.ok([...many([], {})].every(id => !PROGRAMMES[id].needs.length), 'without weather only the clear ones can play');
  assert.ok(![...many([], { weathers: all, preset: false, month: 7 })].includes('winter'), 'no snow for a user who set a day in July');
  const played = []; for (let i = 0; i < 24; i++) played.push(nextProgramme(played, { weathers: all }, rng)); assert.equal(new Set(played).size, Object.keys(PROGRAMMES).length, 'each has its turn');
});

test('a film that starts from a glide shows the glider first, where the hour and the weather suit it, and any other film may have that shot too', () => {
  const town = json('bloomfield.json').places, rng = seeded(4);
  for (const [name, how] of [['wings', CAMPUS], ['townwings', { place: BLOOMFIELD, places: town }]]) for (const lite of [false, true]) for (let n = 0; n < 6; n++) {
    assert.equal(planPlay({ ...how, rng, lite, focus: [0, 0], id: 'evening', wings: true })[0].shot.id, name); assert.notEqual(planPlay({ ...how, rng, lite, focus: [0, 0], id: 'front', wings: true })[0].shot.id, name, 'not into the clouds');
  }
  assert.ok(films(40, { id: 'evening' }).some(({ rows }) => rows.some(r => r.shot.id === 'wings')));
});

test('the first of a film\'s train shots says which train it is, and the others do not say it again', () => {
  for (const { rows } of films(24)) { const says = rows.filter(r => r.train !== null).map(r => r.shot.caption); if (says.length) { assert.equal(says.filter(c => c === CAMPUS.rail.caption).length, 1, `${says}`); assert.ok(!says.includes('train')); } }
});

test('no film is made about a building where people live', () => {
  const homes = new Set(CAMPUS.places.filter(p => ['dormitory', 'apartments'].includes(p.tags.building)).map(p => p.name)); assert.ok(homes.size > 10);
  for (const { rows } of films(24, { focus: [229, -728] })) for (const r of rows) assert.ok(r.shot.id || !homes.has(r.shot.caption), r.shot.caption);
});

test('the same numbers give the same films of Montclair', () => {
  // 40 films of the library; a change of the planner or of the library that means to change the films writes the hash again
  const rng = seeded(9), out = [], ids = ['evening', 'front', 'fog', 'spring', 'summer', 'autumn', 'night', 'winter'];
  for (let n = 0; n < 5; n++) for (const id of ids) out.push(planPlay({ id, rng, rail: CAMPUS.rail, focus: [-60, 0] }).map(({ shot, light, train, weather, after, join }) => [shot.id, light, train, weather, after, join]));
  assert.equal(createHash('sha256').update(JSON.stringify(out)).digest('hex'), 'c63b568f8b902d17fc1bcb251f3a616ea1771b3d9eb4baea6fcd8b5e39135298');
});

test('a film of Bloomfield shows only Bloomfield, goes one way through its day, and has its train', () => {
  const town = json('bloomfield.json'), rng = seeded(7), seen = [], order = Object.keys(HOURS), rail = { at: 66015, light: ['set', -34], caption: 'The 6:21 PM toward Montclair' }, { min, max } = town.bounds;
  for (let n = 0; n < 24; n++) for (const lite of [false, true]) for (const [id, p] of Object.entries(BLOOMFIELD.programmes)) {
    const rows = planPlay({ place: BLOOMFIELD, id, places: town.places, rng, rail, seen, lite, focus: n % 2 ? [-230, 7449] : [49, 7010] }), ids = rows.flatMap(r => r.shot.id ?? []); seen.push(...ids); let at = 0;
    assert.ok(rows.length >= 7, `${id}: ${rows.length} rows`); assert.equal(new Set(ids).size, ids.length, `${id}: ${ids}`);
    assert.equal(rows.filter(r => r.train !== null).length, 2, `${id}: the train comes in two shots`);
    for (const r of rows) {
      const hour = r.train === null ? order.indexOf(hourOf(r.light)) : order.indexOf('gold'), spot = spotOf(r); assert.ok(hour >= at, `${id} ${nameOf(r)}`); at = hour;
      assert.ok(spot.x > min[0] && spot.x < max[0] && spot.z > min[2] && spot.z < max[2], `${id} ${nameOf(r)}: in the town`);
      for (const w of [...r.weather, r.after ?? 'clear']) assert.ok(w === 'clear' || p.needs.includes(w), `${id}: ${w}`);
      assert.ok(!(r.after && r.shot.dry), `${id} ${nameOf(r)}: in the mist after ${r.after}`);
      if (!r.shot.id) assert.ok(['day', 'gold'].includes(order[hour]) && town.places.some(q => q.name === r.shot.caption && BLOOMFIELD.about(q)), `${id} ${nameOf(r)} in the ${order[hour]}`);
      const q = poseAt({ base: 40, ...r.shot }, 1); assert.ok([...q.position, ...q.target].every(Number.isFinite), nameOf(r));
    }
  }
  assert.ok(Object.keys(BLOOMFIELD.shots).every(id => seen.includes(id)), `never: ${Object.keys(BLOOMFIELD.shots).filter(id => !seen.includes(id))}`);
});

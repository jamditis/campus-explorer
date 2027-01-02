import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { findAny, parseIndex, streetMiss } from '../viewer/find.js';

const json = f => JSON.parse(readFileSync(new URL(`../viewer/${f}.json`, import.meta.url)));
const data = json('search'), index = parseIndex(data);
const named = [...json('places').places.map(p => ({ ...p, map: null })), ...json('bloomfield').places.map(p => ({ ...p, map: 'bloomfield' }))];
const found = (q, opts) => findAny(index, named, q, opts), names = (q, opts) => found(q, opts).hits.map(h => h.place.name);

test('an address is found as people type it, from either place', () => {
  for (const q of ['55 Park Avenue, Bloomfield', '55 park ave', '55 PARK AVE.', '55 pakr avenue', '55 Park Av Bloomfield NJ 07003', '55 park avenue apt 3', '55 park ave bloomfeild']) {
    for (const here of [null, 'bloomfield']) {
      const [{ place }] = found(q, { here }).hits;
      assert.deepEqual([place.name, place.where, place.map], ['55 Park Avenue', 'Bloomfield', 'bloomfield'], q);
    }
  }
  assert.deepEqual(names('55 park').sort(), ['55 Park Avenue', '55 Park Street']);
  assert.equal(names('1 normal ave')[0], '1 Normal Avenue');
});

test('every address of the file is found by its own name, with the point of its street before it', () => {
  const rows = data.streets.flatMap(s => s.numbers.map(r => [`${r[0]} ${s.name}, ${data.towns[r[1]]}`, r]));
  assert.ok(rows.length > 1500);
  for (let i = 0; i < rows.length; i += 13) {
    const [name, [, , x, z, fx, fz]] = rows[i], { place } = found(name).hits[0];
    assert.equal(`${place.name}, ${place.where}`, name); assert.deepEqual([place.x, place.z, place.foot], [x, z, { x: fx, z: fz }]);
  }
});

test('a number that is not on the map gives the nearest ones of that street', () => {
  const { hits, near } = found('57 broad street');
  assert.deepEqual(near, { number: '57', street: 'Broad Street' }); assert.equal(hits.length, 3);
  for (const { place } of hits) assert.match(place.name, /^\d+ Broad Street$/);
  assert.deepEqual(found('5 elm grove road'), { hits: [], near: null });
});

test('the green and The Glen are found as parks', () => {
  const hits = names('park', { here: 'bloomfield' });
  for (const park of ['Bloomfield Town Green', 'The Glen']) assert.ok(hits.includes(park), hits.join());
});

test('Six Points is the crossing first, then the pub of that name', () => {
  for (const here of [null, 'bloomfield']) {
    const [crossing, pub] = found('six points', { here }).hits.map(h => h.place);
    assert.deepEqual([crossing.name, crossing.kind, pub.name, pub.what], ['Six Points', 'intersection', 'Six Points', 'Pub']);
  }
});

test('corners, streets and shops', () => {
  assert.ok(names('Broad and Park').includes('Broad Street and Park Avenue')); assert.ok(!names('Broad and Park').some(n => /Edgewood/.test(n)));
  assert.equal(names('valley rd & normal ave')[0], 'Normal Avenue and Valley Road');
  assert.equal(names('broad st')[0], 'Broad Street'); assert.equal(names('starbucks', { here: 'bloomfield' })[0], 'Starbucks');
  assert.ok(names('pizza').includes('Blue Steel Pizza')); assert.equal(names('college hall', { here: 'bloomfield' })[0], 'College Hall');
  assert.equal(names('college hall')[0], 'Susan A. Cole Hall');
});

test('streetMiss: words mistyped or left out cost, another street is null', () => {
  assert.equal(streetMiss(['park', 'ave'], ['park', 'avenue']), 0);
  assert.ok(streetMiss(['mountain', 'ave'], ['upper', 'mountain', 'avenue']) > 0);
  assert.equal(streetMiss(['avenue'], ['park', 'avenue']), null); assert.equal(streetMiss(['oak', 'street'], ['park', 'street']), null);
});

test('the file names no person: a number, a town and two points for each address', () => {
  for (const s of data.streets) for (const r of s.numbers) assert.ok(r.length === 6 && r.slice(1).every(Number.isFinite) && /^\d+[A-Z]?$/.test(r[0]));
});

test('a named place stands in the results once: search.json does not repeat it', () => {
  const key = s => s.toLowerCase().replace(/[^a-z0-9]/g, ''), maps = [null, 'bloomfield'];
  for (const p of data.places) {
    // (a shop can have the name of its corner: the pub at Six Points)
    const twin = named.find(n => n.kind !== 'intersection' && n.map === maps[p.map] && key(n.name) === key(p.name) && Math.hypot(n.x - p.x, n.z - p.z) < 60);
    assert.equal(twin, undefined, p.name);
  }
  assert.deepEqual(names("Children's Library"), ["Children's Library"]);
});

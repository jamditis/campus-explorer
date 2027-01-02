import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { nearPlaces, searchPlaces, nearestPlace, normalize, suggestPlaces } from '../viewer/places.js';

const place = (name, extra = {}) => ({
  name, kind: 'building', x: 0, z: 0, lat: 0, lon: 0, r: 10, osm: 'way/1', tags: {}, ...extra,
});

const places = [
  place('Susan A. Cole Hall', { tags: { short_name: 'Cole' } }),
  place('College Hall'),
  place('Cole'),
  place('Coleman House'),
  place('Café Diem'),
  place('University Hall', { tags: { alt_name: 'UN Hall;Uni' } }),
  place('Blanton Hall'),
  place('Nicholas Center'),
];

const top = (q, list = places) => searchPlaces(list, q).map((h) => h.place.name);

test('normalize folds case, diacritics and punctuation', () => {
  assert.equal(normalize('Café  Diem'), 'cafe diem');
  assert.equal(normalize('Susan A. Cole Hall'), 'susan a cole hall');
  assert.equal(normalize("O'Neil-Smith"), 'oneil smith');
  assert.equal(normalize('  ÅNGSTRÖM ﬁeld '), 'angstrom field');
  assert.equal(normalize(null), '');
});


test('empty query returns nothing', () => {
  assert.deepEqual(searchPlaces(places, ''), []);
  assert.deepEqual(searchPlaces(places, '   '), []);
  assert.deepEqual(searchPlaces(places, '...'), []);
  assert.deepEqual(searchPlaces([], 'cole'), []);
});

test('ranking: exact (name or other name) > prefix > word prefix > alt name', () => {
  // Cole: exact. Susan A. Cole Hall: its short name is exactly Cole, so it ties, after the shorter name.
  // Coleman House: starts with. College Hall with letters left out (c-o-l-l-e); in Nicholas Center they lie too far apart.
  assert.deepEqual(top('cole'), ['Cole', 'Susan A. Cole Hall', 'Coleman House', 'College Hall']);
  const scores = searchPlaces(places, 'cole').map((h) => h.score);
  assert.deepEqual([...scores].sort((a, b) => b - a), scores);
  assert.equal(scores[0], scores[1]);
  assert.equal(new Set(scores.slice(1, 4)).size, 3);
});

test('every query word as a word prefix, any order', () => {
  assert.equal(top('hall cole')[0], 'Susan A. Cole Hall');
  assert.equal(top('cole hall')[0], 'Susan A. Cole Hall');
});

test('substring below word matches', () => {
  // "olem" is inside Coleman but not at a word start.
  const hits = searchPlaces(places, 'olem');
  assert.equal(hits[0].place.name, 'Coleman House');
  assert.ok(hits[0].score < searchPlaces(places, 'coleman')[0].score);
});

test('diacritics insensitive both ways', () => {
  assert.equal(top('cafe')[0], 'Café Diem');
  assert.equal(top('CAFÉ DIEM')[0], 'Café Diem');
});

test('alt_name and short_name rank just below name matches', () => {
  assert.equal(top('uni')[0], 'University Hall');
  const altOnly = [place('Main Building', { tags: { alt_name: 'Old Hall;UN Hall' } })];
  const un = searchPlaces(altOnly, 'un hall');
  assert.equal(un[0].place.name, 'Main Building');
  const nameHit = searchPlaces([place('UN Hall Annex')], 'un hall')[0].score;
  // An exact alt name counts as an exact name: it outranks a name that only starts with the query.
  assert.ok(un[0].score > nameHit);
  // An alt name that only starts with the query ranks below any name match, a substring one too.
  const part = searchPlaces(altOnly, 'un ha')[0].score;
  const sub = searchPlaces([place('Xun hallway')], 'un ha')[0].score;
  assert.ok(sub > part);
});

test('subsequence is typo tolerant only for 3+ characters', () => {
  assert.equal(top('nchls')[0], 'Nicholas Center');
  assert.deepEqual(top('nc'), []);
  assert.deepEqual(top('zzz'), []);
});

test('ties: shorter name, then alphabetical', () => {
  const list = [place('Hall Beta'), place('Hall Zed'), place('Hall Alpha'), place('Hall Abc'), place('Hall B')];
  assert.deepEqual(top('hall', list), ['Hall B', 'Hall Abc', 'Hall Zed', 'Hall Beta', 'Hall Alpha']);
});

test('limit', () => {
  const list = Array.from({ length: 20 }, (_, i) => place(`Lot ${i}`));
  assert.equal(searchPlaces(list, 'lot').length, 8);
  assert.equal(searchPlaces(list, 'lot', 3).length, 3);
  assert.equal(searchPlaces(list, 'lot', 0).length, 0);
});

test('skips places without a name', () => {
  assert.deepEqual(top('hall', [{ kind: 'x' }, null, place('Hall')]), ['Hall']);
});

test('nearestPlace measures to the footprint circle', () => {
  const list = [place('A', { x: 0, z: 0, r: 50 }), place('B', { x: 30, z: 0, r: 0 })];
  // At (60, 0): A is 60 - 50 = 10 away, B is 30 away.
  assert.deepEqual(nearestPlace(list, 60, 0), { place: list[0], distance: 10 });
  assert.equal(nearestPlace(list, 10, 0).distance, 0);
  assert.equal(nearestPlace(list, 1000, 0, 100), null);
  assert.equal(nearestPlace(list, 150, 0, 100).distance, 100);
});

test('nearestPlace handles empty and bad input', () => {
  assert.equal(nearestPlace([], 0, 0), null);
  assert.equal(nearestPlace(null, 0, 0), null);
  assert.equal(nearestPlace([place('A')], NaN, 0), null);
  const list = [place('Bad', { x: NaN }), place('NoR', { x: 5, z: 0, r: undefined })];
  assert.deepEqual(nearestPlace(list, 0, 0), { place: list[1], distance: 5 });
});

test('the published places: each short name and alt name finds its own building first', () => {
  const published = JSON.parse(readFileSync(new URL('../viewer/places.json', import.meta.url))).places;
  const named = published.filter((p) => p.tags?.short_name || p.tags?.alt_name);
  assert.ok(named.length >= 6);
  for (const p of named) {
    for (const n of [p.tags.short_name, p.tags.alt_name].filter(Boolean).flatMap((v) => v.split(';'))) {
      assert.equal(searchPlaces(published, n)[0].place.osm, p.osm, `${n} finds ${p.name}`);
    }
  }
  for (const [q, name] of [['CCIS', 'Center for Computing and Information Science'], ['CELS', 'Center for Environmental and Life Sciences'],
    ['UH', 'University Hall'], ['SC', 'Student Center'], ['CCOM', 'College of Communication and Media'], ['Partridge', 'Partridge Hall'],
    ['Partridge Hall', 'Partridge Hall'], ['School of Nursing', 'Partridge Hall'], ['Graduate School', 'Partridge Hall'],
    // the names the university gives the building now (#589)
    ['Graduate Center', 'Partridge Hall'], ['The Graduate Center', 'Partridge Hall'], ['NURS', 'Partridge Hall'],
    ['School of Nursing / Graduate School', 'Partridge Hall'], ['The School of Nursing / The Graduate School', 'Partridge Hall']]) {
    assert.equal(searchPlaces(published, q)[0].place.name, name, q);
  }
});

test('an empty box offers the last places walked to, then the sought ones nearest first, never the one stood at', () => {
  const { places } = JSON.parse(readFileSync(new URL('../viewer/places.json', import.meta.url)));
  const by = name => places.find(p => p.name === name), cole = by('Susan A. Cole Hall');
  const all = suggestPlaces(places, 0, 0, [], 99).map(p => p.name);
  assert.equal(all.length, 8, `every sought name is a real place: ${all}`);
  const far = suggestPlaces(places, 0, 0, [], 99).map(p => Math.hypot(p.x, p.z));
  assert.deepEqual(far, [...far].sort((a, b) => a - b));
  const field = by('Sprague Field'), offer = suggestPlaces(places, cole.x, cole.z, [field, by('University Hall')]);
  assert.deepEqual(offer.slice(0, 2).map(p => p.name), ['Sprague Field', 'University Hall']);
  assert.equal(offer.length, 6); assert.equal(new Set(offer).size, 6);
  assert.ok(!offer.includes(cole));
});

test('other names in use find a place, and a kind of place finds all of it', () => {
  const read = f => JSON.parse(readFileSync(new URL(`../viewer/${f}.json`, import.meta.url), 'utf8')).places, campus = read('places'), town = read('bloomfield');
  assert.equal(top('School of Communication and Media', campus)[0], 'College of Communication and Media'); assert.equal(top('College Hall', campus)[0], 'Susan A. Cole Hall'); assert.equal(top('College Hall', town)[0], 'College Hall');
  assert.ok(searchPlaces(campus, 'parking').every(h => h.place.kind === 'parking')); assert.equal(top('library', campus)[0], 'Sprague Library'); assert.equal(top('library', town).length, 3);
});

test('a query that finds nothing gives the names close to it, three at the most, and none when nothing is close', () => {
  const near = q => nearPlaces(places, q).map(h => h.place.name);
  assert.deepEqual(searchPlaces(places, 'Univresity Hall'), []); assert.equal(near('Univresity Hall')[0], 'University Hall'); assert.equal(near('Blantin Hall')[0], 'Blanton Hall');
  assert.deepEqual(near('Starbucks'), []); assert.deepEqual(near(''), []); assert.ok(near('some hall').length <= 3);
});

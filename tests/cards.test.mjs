import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { countOf, dayOf, EVERY, finds, FOUND_AT, GLINT, glintAt, hasCard, HEARD_AT, lineFor, loudness, merged, parseCards, readRecord, walkedOn, withCard, wordsOf } from '../viewer/cards-math.js';
import { CHIME, chimeSamples } from '../viewer/chime-math.js';

const read = f => JSON.parse(readFileSync(new URL(`../${f}`, import.meta.url)));
const set = { id: 's', many: 'story cards', name: 'S', colour: '#000', icon: 'M0 0' }, card = id => ({ id, set: 's', room: 'r', title: 'T', text: 'X.', sources: [{ name: 'N', url: 'https://example.org/' }] });

test('a broken card, a second one of the same id, one without a source and an empty set are left out', () => {
  const sets = parseCards({ sets: [set, { ...set, id: 'empty' }, null], cards: [card('a'), card('a'), { ...card('b'), sources: [] }, { ...card('e'), sources: [{ name: 'N', url: 'javascript:x' }] }, { ...card('f'), sources: ['https://example.org/'] }, null, { ...card('c'), text: 3 }, card('d')] });
  assert.deepEqual(sets.map(s => [s.id, s.cards.map(c => c.id)]), [['s', ['a', 'd']]]);
  for (const broken of [null, {}, { sets: 'x' }]) assert.deepEqual(parseCards(broken), []);
});

test('the saved record: old, unknown and broken ones', () => {
  for (const broken of [null, '', '{"v":1,"fou', '[]', '7', '"x"', 'null', '{"v":1,"found":[]}', '{"found":"a"}', '{"v":1,"found":{"a":true,"b":"soon","c":["2027-01-03"]}}']) assert.deepEqual(readRecord(broken), { v: 1, found: {} }, String(broken));
  const later = readRecord('{"v":2,"found":{"gone":"2026-05-01"},"more":[1]}');
  assert.deepEqual(later, { v: 2, found: { gone: '2026-05-01' }, more: [1] });
  const now = withCard(later, 'a', '2027-01-03');
  assert.deepEqual(now, { v: 2, found: { gone: '2026-05-01', a: '2027-01-03' }, more: [1] }, 'an id nobody knows stays');
  assert.equal(withCard(now, 'a', '2028-01-01'), now, 'the first day stays');
  assert.equal(JSON.stringify(withCard(readRecord(null), 'a', '2027-01-03')), '{"v":1,"found":{"a":"2027-01-03"}}');
  assert.ok(!hasCard(readRecord(null), 'toString'));
  assert.deepEqual(merged(readRecord('{"found":{"a":"2027-01-01"}}'), now).found, { gone: '2026-05-01', a: '2027-01-01' });
  assert.equal(dayOf(new Date(2027, 0, 3, 23, 59)), '2027-01-03');
});

test('the line and the numbers of a set count its own cards alone', () => {
  const [s] = parseCards({ sets: [set], cards: [card('a'), card('b')] }), record = readRecord('{"found":{"a":"2027-01-03","other":"2027-01-03"}}');
  assert.equal(countOf(s, record), 1); assert.equal(lineFor(s, record), '1 of 2 story cards collected');
});

test('a card is found from near by one who looks its way', () => {
  const eye = { x: 0, y: 1.6, z: 0 }, at = d => ({ x: 0, y: 1.6, z: -d }), ahead = { x: 0, y: 0, z: -1 };
  assert.ok(finds(at(FOUND_AT - 0.1), eye, ahead)); assert.ok(!finds(at(FOUND_AT + 0.1), eye, ahead)); assert.ok(!finds(at(1), eye, { x: 0, y: 0, z: 1 }));
  assert.ok(finds({ x: 0, y: 1, z: -1 }, eye, ahead), 'it lies lower than the eye');
});

test('a large card stays for one who still walks up to it, and closes for one who walks on', () => {
  const go = (card, steps) => { const way = {}; return steps.map(([z, ms]) => walkedOn(way, { x: 0, z }, ms, card)); }, card = { x: 0, z: 0 };
  assert.deepEqual(go(card, [[1.8, 0], [1.5, 100], [1.2, 200], [0.7, 300]]), [false, false, false, false], 'up to the card');
  assert.deepEqual(go(card, [[1.8, 0], [1.2, 200], [1.1, 5000], [0.7, 5200]]), [false, false, false, true], 'a stop, then on');
  assert.deepEqual(go(card, [[1.8, 0], [2.3, 100], [2.5, 200]]), [false, false, true], 'too far away');
  assert.deepEqual(go(null, [[90, 0], [90.3, 2000], [90.6, 4000]]), [false, false, true], 'one frame in 2 s');
  assert.deepEqual(go(null, [[90, 0], [90.3, 100], [90.5, 200]]), [false, false, true], 'one from the panel closes with the first steps');
});

test('a screen reader hears both sides of a card', () => {
  assert.equal(wordsOf({ title: 'T', text: 'X.', when: 'W.', note: 'N.' }), 'T. X. W. N.'); assert.equal(wordsOf({ title: 'T', text: 'X.' }), 'T. X.');
});

test('a card is louder the nearer it is, and silent from far; its glint crosses and rests', () => {
  assert.equal(loudness(HEARD_AT), 0); assert.equal(loudness(50), 0); assert.ok(loudness(1) > loudness(3) && loudness(0) === 1);
  assert.equal(glintAt(0), 0); assert.equal(glintAt(GLINT / 2), 0.5); assert.equal(glintAt(GLINT + 0.1), null); assert.equal(glintAt(EVERY), 0);
});

test('the chime is two notes that rise, starts and ends in silence and never clips', () => {
  const rate = 24000, s = chimeSamples(CHIME, rate); assert.ok(CHIME.notes[1] > CHIME.notes[0]);
  assert.equal(s.length, CHIME.seconds * rate); assert.equal(s[0], 0); assert.ok(Math.abs(s.at(-1)) < 1e-3);
  const peak = s.reduce((m, v) => Math.max(m, Math.abs(v)), 0); assert.ok(peak > 0.2 && peak <= 1, `${peak}`);
});

test("each card of the list lies in a room that has a place for it", () => {
  const { rooms } = read('viewer/smallrooms.json'), json = read('viewer/cards.json'), sets = parseCards(json);
  assert.equal(sets.flatMap(s => s.cards).length, json.cards.length);
  for (const c of json.cards) assert.equal(rooms.find(r => r.id === c.room)?.card?.at.length, 3, c.id);
  assert.equal(new Set(json.cards.map(c => c.room)).size, json.cards.length, 'one card in a room');
});

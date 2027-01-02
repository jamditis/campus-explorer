import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { creditOf, MOTE_HIGH, MOTE_SECONDS, moteAt, MOTES, STRAY_FAR, STRAYS, dayOf, EVERY, finds, FOUND_AT, foundOf, GLINT, glintAt, glintClock, hasCard, HEARD_AT, loudness, merged, nameSize, parseCards, readRecord, walkedOn, withCard, wordsOf } from '../viewer/cards-math.js';
import { CHIME, chimeSamples } from '../viewer/chime-math.js';
import { joinedStyles } from '../tools/web-export/join_styles.mjs';
import { fileURLToPath } from 'node:url';

const read = f => JSON.parse(readFileSync(new URL(`../${f}`, import.meta.url)));
const set = { id: 's', sign: 'M1 1' }, kinds = [{ id: 'k', name: 'Kind', icon: 'M2 2' }];
const picture = { file: 'a.webp', alt: 'A', title: 'P', author: 'W', license: 'L', url: 'https://example.org/p' };
const card = id => ({ id, set: 's', kind: 'k', of: 'O', room: 'r', number: 'N-1', place: 'B', year: '1900', title: 'T', what: 'W.', picture, facts: [['F', 'V']], text: 'X.', sources: [{ name: 'N', url: 'https://example.org/' }] });

test('a broken card, a second one of the same id, one without a source and an empty set are left out', () => {
  const sets = parseCards({ kinds, sets: [set, { ...set, id: 'empty' }, null], cards: [card('a'), card('a'), { ...card('b'), sources: [] }, { ...card('e'), sources: [{ name: 'N', url: 'javascript:x' }] }, { ...card('f'), sources: ['https://example.org/'] }, null, { ...card('c'), text: 3 },
    { ...card('g'), kind: 'x' }, { ...card('h'), picture: { ...picture, license: '' } }, { ...card('i'), facts: [['F']] }, card('d')] });
  assert.deepEqual(sets.map(s => [s.id, s.cards.map(c => c.id)]), [['s', ['a', 'd']]]); assert.equal(sets[0].cards[0].kind.name, 'Kind');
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

test('the pile has the found cards alone, the newest first', () => {
  const all = ['a', 'b', 'c', 'd'].map(id => ({ card: card(id) })), record = readRecord('{"found":{"a":"2027-01-03","c":"2027-01-05","d":"2027-01-03","gone":"2027-02-01"}}');
  assert.deepEqual(foundOf(all, record).map(e => e.card.id), ['c', 'd', 'a']); assert.deepEqual(foundOf(all, readRecord(null)), []); assert.equal(all[0].card.id, 'a', 'the list itself stays');
});

test('a card can be picked up from near by one who looks its way', () => {
  const eye = { x: 0, y: 1.6, z: 0 }, at = d => ({ x: 0, y: 1.6, z: -d }), ahead = { x: 0, y: 0, z: -1 };
  assert.ok(finds(at(FOUND_AT - 0.1), eye, ahead)); assert.ok(!finds(at(FOUND_AT + 0.1), eye, ahead)); assert.ok(!finds(at(1), eye, { x: 0, y: 0, z: 1 }));
  assert.ok(finds({ x: 0, y: 1, z: -1 }, eye, ahead), 'it lies lower than the eye');
  assert.ok(finds(at(1), eye, ahead, { x: 0, y: 0, z: 1 })); assert.ok(!finds(at(1), eye, ahead, { x: 0, y: 0, z: -1 }), 'it hangs on the other side of a wall');
});

test('a card in the hand stays for one who still walks up to its place, and is put away for one who walks on', () => {
  const go = (card, steps) => { const way = {}; return steps.map(([z, ms]) => walkedOn(way, { x: 0, z }, ms, card)); }, card = { x: 0, z: 0 };
  assert.deepEqual(go(card, [[1.8, 0], [1.5, 100], [1.2, 200], [0.7, 300]]), [false, false, false, false], 'up to the card');
  assert.deepEqual(go(card, [[1.8, 0], [1.2, 200], [1.1, 5000], [0.7, 5200]]), [false, false, false, true], 'a stop, then on');
  assert.deepEqual(go(card, [[1.8, 0], [2.3, 100], [2.5, 200]]), [false, false, true], 'too far away');
  assert.deepEqual(go(null, [[90, 0], [90.3, 2000], [90.6, 4000]]), [false, false, true], 'one frame in 2 s');
  assert.deepEqual(go(null, [[90, 0], [90.3, 100], [90.5, 200]]), [false, false, true], 'one from the pile is put away with the first steps');
});

test('a screen reader hears both sides of a card', () => {
  assert.equal(wordsOf(card('a')), 'T. W. F: V. X.');
});

test('at rest a glint ends its way over the card and waits, and the first touch starts the next one at once', () => {
  const go = (t, seconds, rests) => { let seen = 0; for (let i = 0; i < seconds * 60; i++) { t = glintClock(t, 1 / 60, rests); seen += glintAt(t) !== null; } return [t, seen / 60]; };
  let [t, seen] = go(GLINT / 2, 60, true); assert.ok(Math.abs(seen - GLINT / 2) < 0.05, `${seen} s`); assert.equal(glintAt(t), null);
  assert.equal(go(GLINT + 1, 60, true)[1], 0, 'none starts'); t = glintClock(t, 1 / 60, false); assert.ok(glintAt(t) < 0.02);
  assert.ok(Math.abs(go(0, 10 * EVERY, false)[1] - 10 * GLINT) < 0.3);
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

test('a picture names its author and its license; one alone has none to name', () => {
  assert.equal(creditOf({ author: 'W', license: 'L', changes: 'C.' }), ' by W. L. C.'); assert.equal(creditOf({ author: 'W', license: 'L' }), ' by W. L.'); assert.equal(creditOf({ changes: 'C.' }), '. C.');
  assert.deepEqual(read('viewer/cards.json').cards.filter(c => !c.picture.author || !c.picture.license).map(c => c.id), ['joe-amditis'], 'README.md lists the exceptions');
});

test('the type has every letter that the cards use, and the files are those of the lists', () => {
  const { fonts: [text, display] } = read('viewer/card-type.json'), json = read('viewer/cards.json'), bytes = f => readFileSync(new URL(`../models/kit/${f}`, import.meta.url)), sha = b => createHash('sha256').update(b).digest('hex');
  for (const f of [text, display]) { const b = bytes(`fonts/${f.file}`); assert.equal(b.length, f.bytes); assert.equal(sha(b), f.sha256, f.file); }
  const lacks = (font, s) => [...s].filter(c => !font.letters.includes(c)).join('');
  for (const c of json.cards) {
    const p = c.picture, words = [c.place, c.number, c.year, c.what, c.of, c.text, p.title, p.author ?? '', p.license ?? '', p.changes ?? '', ...c.facts.flat(), ...c.sources.map(s => s.name), ...json.kinds.map(k => k.name)];
    assert.equal(lacks(text, words.join('')), '', c.id); assert.equal(lacks(display, c.title), '', c.id);
    const b = bytes(`cards/${p.file}`); assert.equal(sha(b), p.sha256, p.file); assert.ok(b.length < 200e3, `${p.file} ${b.length}`);
    for (const chunk of ['EXIF', 'XMP ', 'ICCP']) assert.ok(!b.subarray(0, 4096).includes(chunk) && !b.subarray(-4096).includes(chunk), `${p.file} holds ${chunk}`);
  }
  assert.deepEqual(readdirSync(new URL('../models/kit/cards/', import.meta.url)).sort(), json.cards.map(c => c.picture.file).sort(), 'a picture without its record');
});

test('a short name is large, a long one never smaller than the limit', () => {
  assert.equal(nameSize('Erie'), 3); assert.ok(nameSize('Morris Canal') < 3); assert.equal(nameSize('The Bloomfield Public Library and its readers'), 1.9);
});

test('beside a train, "Pick up" has its own place and its own key', () => {
  const css = joinedStyles(fileURLToPath(new URL('..', import.meta.url))), js = readFileSync(new URL('../viewer/cards.js', import.meta.url), 'utf8'), at = 'body:has(#card-near:not([hidden])) ';
  const lift = css.match(/body:has\(#card-near:not\(\[hidden\]\)\) #ride-next\{margin-bottom:(\d+)px\}/); assert.ok(+lift?.[1] >= 52 + 8, 'the line about the next train stands over the button, which is 52 px high on a phone');
  assert.ok(css.includes(`${at}#ride-board{display:none}`)); assert.match(js, /stopPropagation\(\); pick\(\); \} \}, \{ capture: true \}/);
});

test('the specks over a card rise from it, fade in and out, and stay near it', () => {
  for (let t = 0; t < 2 * MOTE_SECONDS; t += 0.13) for (let i = 0; i < MOTES; i++) {
    const [x, y, z, a] = moteAt(i, t);
    assert.ok(Math.hypot(x, z) <= 0.6 && y > 0 && y <= MOTE_HIGH + 0.11 && a >= 0 && a <= 1);
  }
  const round = [0, 0, 0, 0]; // the strays lie all round their card, so they do not point to it
  for (let i = MOTES; i < MOTES + STRAYS; i++) {
    const [x, y, z, a] = moteAt(i, 3), far = Math.hypot(x, z);
    assert.ok(far >= 1 && far <= STRAY_FAR && y > 0.2 && y < 2.1 && a >= 0.5 && a <= 1); round[(x > 0) + 2 * (z > 0)]++;
  }
  assert.ok(round.every(n => n >= STRAYS / 8), `${round}`);
  assert.ok(moteAt(0, 0)[3] === 0 && moteAt(0, MOTE_SECONDS / 2)[3] === 1 && moteAt(0, MOTE_SECONDS / 2)[1] > moteAt(0, MOTE_SECONDS / 4)[1]);
});

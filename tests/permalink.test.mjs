import test from 'node:test';
import assert from 'node:assert/strict';
import { encodeView, decodeView, lightFor, lightIn } from '../viewer/permalink.js';
import { NAMES } from '../viewer/weather-math.js';

const view = {
  mode: 'orbit',
  position: [181.94, 350.8, 410.6],
  target: [-45, 120, 60],
  time: '2026-09-22T14:40',
  labels: true,
};

test('encodes in fixed order with 0.1 m rounding', () => {
  assert.equal(
    encodeView(view),
    'v=1&m=orbit&c=181.9,350.8,410.6&t=-45.0,120.0,60.0&d=2026-09-22T14:40&l=1',
  );
});

test('omits time when null, and says that labels are off', () => {
  assert.equal(
    encodeView({ ...view, time: null, labels: false }),
    'v=1&m=orbit&c=181.9,350.8,410.6&t=-45.0,120.0,60.0&l=0',
  );
});

test('never writes -0.0', () => {
  assert.equal(encodeView({ position: [-0.01, 0, -0.04] }), 'v=1&c=0.0,0.0,0.0');
});

test('encode skips invalid fields', () => {
  assert.equal(encodeView({ mode: 'swim', position: [NaN, 0, 0], time: 'later' }), 'v=1');
  assert.equal(encodeView(null), 'v=1');
});

test('decodes with or without #', () => {
  const s = encodeView(view);
  const expected = { ...view, position: [181.9, 350.8, 410.6], target: [-45, 120, 60] };
  assert.deepEqual(decodeView(s), expected);
  assert.deepEqual(decodeView(`#${s}`), expected);
});

test('round trip is stable', () => {
  const samples = [
    encodeView(view),
    'v=1&m=walk&c=1.0,2.0,3.0',
    'v=1&m=fly&d=2024-02-29T00:00',
    'v=1&t=-19999.9,0.0,19999.9&l=1',
  ];
  for (const s of samples) {
    assert.equal(encodeView(decodeView(s)), s);
    assert.equal(encodeView(decodeView(encodeView(decodeView(s)))), s);
  }
});

test('accepts percent-encoded commas and colons', () => {
  const v = decodeView('c=1%2C2%2C3&d=2026-01-01T09%3A05');
  assert.deepEqual(v.position, [1, 2, 3]);
  assert.equal(v.time, '2026-01-01T09:05');
});

test('returns null for garbage', () => {
  for (const h of ['', '#', 'hello', '#%%%', '&&&', 'v=1', 'v=99', 'x=1&y=2', 's=moon', 'c=a,b,c', 'l=yes']) {
    assert.equal(decodeView(h), null, h);
  }
  for (const h of [null, undefined, 42, {}, []]) assert.equal(decodeView(h), null);
});

test('unknown mode is undefined, other fields survive', () => {
  const v = decodeView('m=swim&c=1,2,3');
  assert.equal(v.mode, undefined);
  assert.deepEqual(v.position, [1, 2, 3]);
});

test('rejects bad coordinates', () => {
  const bad = [
    'NaN,0,0', 'Infinity,0,0', '1,2', '1,2,3,4', '1,,3', ',,', '0x10,0,0',
    '20000.1,0,0', '0,-20001,0', '1e9,0,0', '1e400,0,0', '1 2 3', 'abc',
  ];
  for (const c of bad) {
    const v = decodeView(`c=${encodeURIComponent(c)}&m=orbit`);
    assert.equal(v.position, undefined, c);
    assert.equal(v.mode, 'orbit');
  }
});

test('accepts coordinates at the limit and rounds them', () => {
  const v = decodeView('c=20000,-20000,1.26&t=1e2,0,-.5');
  assert.deepEqual(v.position, [20000, -20000, 1.3]);
  assert.deepEqual(v.target, [100, 0, -0.5]);
  for (const n of [...v.position, ...v.target]) assert.ok(Number.isFinite(n));
});

test('rejects impossible dates and times', () => {
  const bad = [
    '2026-02-29T10:00', '2026-13-01T10:00', '2026-00-10T10:00', '2026-04-31T10:00',
    '2026-01-01T24:00', '2026-01-01T10:60', '2026-1-1T1:00', '2026-01-01 10:00',
    '2026-01-01T10:00:00', '0000-01-01T00:00', 'now',
  ];
  for (const d of bad) {
    const v = decodeView(`d=${encodeURIComponent(d)}&m=fly`);
    assert.equal(v.time, undefined, d);
  }
  assert.equal(decodeView('d=2000-02-29T23:59').time, '2000-02-29T23:59');
  assert.equal(decodeView('d=1900-02-29T12:00'), null);
});

test('an absent d gives null time, and an absent l leaves the labels as the visitor has them', () => {
  const v = decodeView('m=orbit');
  assert.equal(v.time, null);
  assert.equal(v.labels, undefined); assert.equal(decodeView('p=bloomfield').labels, undefined); assert.equal(decodeView('l=0').labels, false);
});

test('ignores unknown keys and decodes known fields of a later version', () => {
  const v = decodeView('v=7&zoom=3&s=north&q=hello&l=1');
  assert.equal(v.labels, true);
});

test('never throws on hostile input', () => {
  const inputs = ['%E0%A4%A', '#c=%', 'c=1,2,3&c=4,5,6', '='.repeat(1000), 'c=' + '9'.repeat(400) + ',0,0'];
  for (const h of inputs) assert.doesNotThrow(() => decodeView(h));
});

test('weather: every kind is in the link, clear too, last; anything else is left out', () => {
  for (const weather of NAMES) {
    const s = encodeView({ ...view, weather });
    assert.ok(s.endsWith(`&l=1&w=${weather}`)); assert.equal(decodeView(s).weather, weather); assert.equal(encodeView(decodeView(s)), s);
  }
  assert.equal(encodeView({ ...view, weather: 'hail' }), encodeView(view));
  assert.equal(decodeView('w=hail'), null);
});
test('a link to the campus as it is now holds no time and no weather, and opens as it is then', () => {
  assert.deepEqual(lightFor(null, 'rain', true), { time: null, weather: null }); assert.equal(encodeView({ ...view, ...lightFor(null, 'rain', true) }).includes('d='), false);
  assert.deepEqual(lightIn(decodeView(encodeView({ ...view, ...lightFor(null, 'rain', true) }))), { time: null, weather: null });
});
test('what someone chose is in the link, and a chosen time takes its weather with it', () => {
  const t = '2026-06-21T20:15';
  assert.deepEqual(lightFor(null, 'snow', false), { time: null, weather: 'snow' }); assert.deepEqual(lightFor(t, 'clear', true), { time: t, weather: 'clear' }); assert.deepEqual(lightFor(t, 'fog', false), { time: t, weather: 'fog' });
  for (const [time, weather, now] of [[null, 'clear', false], [t, 'rain', true], [t, 'clear', false]]) assert.deepEqual(lightIn(decodeView(encodeView({ ...view, ...lightFor(time, weather, now) }))), { time, weather });
});
test('a link from before there was weather opens under its clear sky, or as it is now when it holds no time', () => {
  assert.deepEqual(lightIn(decodeView('v=1&m=orbit&c=1.0,2.0,3.0&t=4.0,5.0,6.0&d=2026-06-21T20:15')), { time: '2026-06-21T20:15', weather: 'clear' });
  assert.deepEqual(lightIn(decodeView('v=1&m=orbit&c=1.0,2.0,3.0&t=4.0,5.0,6.0')), { time: null, weather: null }); assert.deepEqual(lightIn(null), { time: null, weather: null });
});

test('the link holds the trees only where they stand in summer green, and an old link says nothing of them', () => {
  assert.equal(encodeView({ mode: 'orbit', summer: true, weather: 'snow' }), 'v=1&m=orbit&w=snow&s=1'); assert.equal(encodeView({ mode: 'orbit', summer: false }), 'v=1&m=orbit');
  assert.equal(decodeView('v=1&m=orbit&s=1').summer, true); assert.equal(decodeView('v=1&m=orbit&s=0').summer, false); assert.equal('summer' in decodeView('v=1&m=orbit'), false); assert.equal('summer' in decodeView('v=1&m=orbit&s=yes'), false);
});

test('a link names Bloomfield, and one that names no place, or one nobody knows, is to the campus as before', () => {
  const s = encodeView({ ...view, place: 'bloomfield' }); assert.ok(s.startsWith('v=1&p=bloomfield&m=orbit&')); assert.equal(decodeView(s).place, 'bloomfield'); assert.equal(encodeView(decodeView(s)), s);
  assert.equal(encodeView({ ...view, place: null }), encodeView(view)); assert.equal('place' in decodeView(encodeView(view)), false); assert.equal('place' in decodeView('p=newark&m=orbit'), false);
  assert.equal(decodeView('p=bloomfield').place, 'bloomfield');
});

test('a link holds where the visitor wants to go, and an old one none', () => {
  const way = { name: 'Barnes & Noble, A+', at: [12.34, -56.78], from: [1, 2, 3], stepFree: true };
  const hash = encodeView({ mode: 'walk', way });
  assert.equal(hash, 'v=1&m=walk&to=Barnes%20%26%20Noble%2C%20A%2B&at=12.3,-56.8&f=1.0,2.0,3.0&sf=1');
  assert.deepEqual(decodeView(hash).way, { name: way.name, at: [12.3, -56.8], from: [1, 2, 3], stepFree: true });
  assert.deepEqual(decodeView('v=1&to=Gym&at=0,100').way, { name: 'Gym', at: [0, 100], stepFree: false });
  for (const bad of ['v=1&to=Gym', 'v=1&at=0,0', 'v=1&to=Gym&at=0', 'v=1&to=Gym&at=0,0,0', `v=1&to=${'a'.repeat(121)}&at=0,0`]) assert.equal(decodeView(bad), null, bad);
  assert.equal(decodeView('v=1&m=walk').way, undefined);
});

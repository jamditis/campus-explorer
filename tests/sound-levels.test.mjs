// One table of real loudness for every sound, and one law for distance (viewer/sound-levels.js): the mix is layered, not level.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { DEPTH, LEVELS, bedGain, clipGain, fromAfar, played, strikeLevel, together } from '../viewer/sound-levels.js';
import { CALLS, INDOORS, LAYERS, layerGains, rainMix } from '../viewer/sound-math.js';

const VIEWER = new URL('../viewer/', import.meta.url), dB = g => 20 * Math.log10(g);

test('every recording has a real loudness, and nothing else does', () => {
  const files = [...new Set(readdirSync(new URL('sound/', VIEWER)).filter(f => /\.(webm|m4a)$/.test(f)).map(f => f.split('.')[0]))].sort();
  assert.deepEqual(Object.keys(LEVELS).filter(n => n !== 'hum' && n !== 'highway').sort(), files); // `hum` and `highway`: the traffic recording, far off
  for (const n of [...LAYERS, ...INDOORS, ...CALLS.map(c => c.name)]) assert.ok(LEVELS[n] > 0, n);
  for (const n of Object.keys(DEPTH)) assert.ok(LEVELS[n] && DEPTH[n] > 0 && DEPTH[n] <= 15, n);
});

test('no module sets a loudness of its own', () => {
  for (const f of ['sound-life.js', 'sound-walk.js', 'weather-sound.js', 'finds-moments.js']) {
    const code = readFileSync(new URL(f, VIEWER), 'utf8');
    assert.deepEqual(code.match(/_LEVEL\b|gain\.value = [0-9.]*[1-9][0-9.]* ?\*/g), null, f);
  }
});

test('the sounds of the world keep their order: soft air, then birds, then a train, then thunder', () => {
  const order = ['wind', 'leaves', 'crickets', 'birds', 'wren', 'crow', 'train', 'thunder'].map(n => LEVELS[n]);
  assert.deepEqual(order, [...order].sort((a, b) => a - b));
  assert.ok(new Set(CALLS.map(c => LEVELS[c.name])).size >= 7, 'birds are not all as loud as each other');
  const may = layerGains({ elevation: 10, height: 2, road: 300, day: 135 });
  assert.ok(dB(may.birds) - dB(may.wind) > 8 && dB(may.birds) - dB(may.traffic) > 6, 'on a spring morning the birds stand in front');
  const heavy = rainMix({ level: 1, sway: 1, height: 2, trees: 0, roof: false, indoors: false }), light = rainMix({ level: 0.3, sway: 0, height: 2, trees: 0, roof: false, indoors: false });
  assert.ok(dB(heavy.downpour) - dB(light.rain) > 4, 'a shower is louder than drizzle');
});

test('a loudspeaker plays the order in less range, and never past what it plays cleanly', () => {
  for (let db = 20; db < 120; db++) assert.ok(played(db + 1) >= played(db) && played(db + 1) - played(db) <= 0.61, `${db}`);
  assert.equal(played(60), -20); assert.equal(played(50), -26); assert.equal(played(70), -17); assert.equal(played(130), -11);
  assert.ok(Math.abs(dB(bedGain(50)) - dB(bedGain(40)) - 6) < 1e-9); assert.ok(Math.abs(dB(clipGain(60))) < 1e-9);
});

test('one law of distance: 6 dB for each doubling, and the air beside it', () => {
  assert.equal(fromAfar(60, 10), 60 - 0.2);
  assert.ok(Math.abs(fromAfar(60, 20) - fromAfar(60, 40) - 6.02 - 0.4) < 0.01);
  assert.ok(isFinite(fromAfar(60, 0)), 'at the place itself');
  assert.ok(fromAfar(LEVELS.crow, 60) < fromAfar(LEVELS.wren, 15), 'a loud bird far off is softer than a small one near by');
  assert.ok(played(fromAfar(LEVELS.bell, 400)) > played(LEVELS.wind) + 6, 'the bell carries over the campus');
  assert.ok(strikeLevel(0.5) > strikeLevel(2) && strikeLevel(2) > strikeLevel(8) && strikeLevel(2, 1) > strikeLevel(2, 0.3));
  assert.ok(Math.abs(together(50, 50) - 53.01) < 0.01);
});

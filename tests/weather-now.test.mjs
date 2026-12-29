import test from 'node:test';
import assert from 'node:assert/strict';
import { ASK_MS, REPORTS, createWeatherNow, getReports, noteOf, readReports, windOf } from '../viewer/weather-now.js';
import { NAMES } from '../viewer/weather-math.js';

const NOW = Date.parse('2026-12-22T21:10:00Z'), MIN = 60000;
/** One report as api.weather.gov gives it (Caldwell, 22 Dec. 2026), `ago` minutes old. */
const report = (ago, { sky = ['CLR'], falls = [], temp = 8, sight = 16093.44 } = {}) => ({ properties: {
  stationId: 'KCDW', timestamp: new Date(NOW - ago * MIN).toISOString().replace('.000Z', '+00:00'), textDescription: 'x',
  presentWeather: falls.map(([intensity, weather, modifier = null, inVicinity]) => ({ intensity, modifier, weather, rawString: '', ...(inVicinity === undefined ? {} : { inVicinity }) })),
  temperature: { unitCode: 'wmoUnit:degC', value: temp }, visibility: { unitCode: 'wmoUnit:m', value: sight },
  cloudLayers: sky.map(amount => ({ base: { unitCode: 'wmoUnit:m', value: null }, amount })),
} });
const read = (...reports) => readReports({ type: 'FeatureCollection', features: reports }, NOW);
const name = o => read(report(5, o))?.name;

test('the cloud over the airport: a few clouds are our clear sky, broken ones show blue between them', () => {
  assert.deepEqual(['CLR', 'SKC', 'FEW', 'SCT', 'BKN', 'OVC', 'VV'].map(a => name({ sky: [a] })), ['clear', 'clear', 'clear', 'cloudy', 'cloudy', 'overcast', 'overcast']);
  assert.equal(name({ sky: ['FEW', 'SCT', 'OVC'] }), 'overcast', 'the thickest layer counts');
  assert.equal(read(report(5, { sky: ['BKN'] })).words, 'mostly cloudy');
});
test('what falls comes before the cloud, by the words of a METAR', () => {
  const falls = (...f) => name({ sky: ['OVC'], falls: f });
  assert.equal(falls(['light', 'rain']), 'rain'); assert.equal(falls([null, 'drizzle']), 'rain');
  assert.equal(falls(['light', 'snow']), 'snow'); assert.equal(falls([null, 'ice_pellets']), 'snow');
  assert.equal(falls(['heavy', 'rain'], [null, 'thunderstorms']), 'storm');
  assert.equal(falls([null, 'thunderstorms', null, true]), 'overcast', 'thunder miles away brings no storm here');
  assert.equal(falls([null, 'rain', 'showers', true]), 'overcast', 'nor a shower that passes by');
  assert.equal(falls([null, 'haze']), 'overcast');
});
test('rain and snow together: the thermometer decides', () => {
  const both = [['light', 'rain'], ['light', 'snow']];
  assert.equal(name({ sky: ['OVC'], falls: both, temp: 3 }), 'rain'); assert.equal(name({ sky: ['OVC'], falls: both, temp: 0 }), 'snow');
  assert.equal(name({ sky: ['OVC'], falls: [['light', 'unknown']], temp: -2 }), 'snow'); assert.equal(name({ sky: ['OVC'], falls: [['light', 'unknown']], temp: 6 }), 'rain');
});
test('fog is fog when one cannot see a kilometre; mist is only the sky over it', () => {
  assert.equal(name({ sky: ['VV'], falls: [[null, 'fog']], sight: 400 }), 'fog'); assert.equal(name({ sky: ['OVC'], falls: [[null, 'fog_mist']], sight: 800 }), 'fog');
  assert.equal(name({ sky: ['OVC'], falls: [[null, 'fog_mist']], sight: 9656 }), 'overcast'); assert.equal(name({ sky: ['CLR'], falls: [[null, 'fog', 'patches']], sight: 8000 }), 'clear');
  assert.equal(name({ sky: ['OVC'], falls: [['light', 'rain'], [null, 'fog_mist']], sight: 900 }), 'rain');
});
test('light rain falls lightly, and the words say so', () => {
  const r = f => read(report(5, { sky: ['OVC'], falls: [f] }));
  assert.ok(r(['light', 'drizzle']).amount < r(['light', 'rain']).amount && r(['light', 'rain']).amount < 1 && r([null, 'rain']).amount === 1 && r(['heavy', 'rain']).amount > 1);
  assert.deepEqual([r(['light', 'rain']), r([null, 'snow']), r(['heavy', 'snow']), r([null, 'thunderstorms'])].map(x => x.words), ['light rain', 'snow', 'heavy snow', 'thunderstorm']);
  assert.equal(r(['light', 'rain']).temp, 46, 'degrees Fahrenheit');
});
test('the newest report that says something counts, and none that is three hours old', () => {
  const empty = report(2, { sky: [] });
  assert.equal(read(empty, report(7, { sky: ['OVC'] }), report(12)).name, 'overcast'); assert.equal(read(report(12), report(7, { sky: ['OVC'] })).name, 'overcast', 'whatever their order');
  assert.equal(read(report(7, { sky: ['OVC'] })).at, NOW - 7 * MIN);
  assert.equal(read(report(181)), null); assert.equal(read(), null); assert.equal(read(empty), null);
});
test('an answer that is not what it should be is no report, and no error', () => {
  for (const bad of [null, undefined, 'x', {}, { features: 'x' }, { features: [null, {}, { properties: null }, { properties: { timestamp: 'x', cloudLayers: 'x', presentWeather: 7 } }] }]) assert.equal(readReports(bad, NOW), null);
  const odd = report(5, { sky: ['OVC'], falls: [['light', 'rain']] }); delete odd.properties.temperature; delete odd.properties.visibility; odd.properties.presentWeather.push(null, 'x');
  const r = read(odd); assert.deepEqual([r.name, r.temp], ['rain', null]);
});
test('rain that has just stopped leaves a wet campus; an hour later it is dry', () => {
  const rain = ago => report(ago, { sky: ['OVC'], falls: [['light', 'rain']] }), snow = ago => report(ago, { sky: ['OVC'], falls: [['light', 'snow']], temp: 0 });
  assert.equal(read(report(5), report(10), rain(20)).after, 'rain'); assert.equal(read(report(5), snow(20)).after, 'snow');
  assert.equal(read(report(5), rain(50)).after, null); assert.equal(read(report(5)).after, null); assert.equal(read(rain(5), rain(20)).after, null, 'it still rains');
});
test('every report becomes a weather the viewer has', () => {
  for (const w of ['fog_mist', 'dust_storm', 'dust', 'drizzle', 'funnel_cloud', 'fog', 'smoke', 'hail', 'snow_pellets', 'haze', 'ice_crystals', 'ice_pellets', 'dust_whirls', 'spray', 'rain', 'sand', 'snow_grains', 'snow', 'squalls', 'sand_storm', 'thunderstorms', 'unknown', 'volcanic_ash', '__proto__'])
    for (const i of ['light', null, 'heavy']) { const r = read(report(5, { sky: ['BKN'], falls: [[i, w]] })); assert.ok(NAMES.includes(r.name), w); assert.ok(r.amount > 0 && r.amount <= 1.5 && typeof r.words === 'string'); }
});

test('the request is a plain public address: no cookie, no page address, nothing about the visitor', async () => {
  let seen = null; const was = globalThis.fetch;
  globalThis.fetch = async (url, options) => { seen = { url, options }; return { ok: true, json: async () => ({ features: [] }) }; };
  try { await getReports(); } finally { globalThis.fetch = was; }
  assert.equal(seen.url, REPORTS); assert.match(REPORTS, /^https:\/\/api\.weather\.gov\/stations\/KCDW\/observations\?limit=\d+$/);
  assert.equal(seen.options.credentials, 'omit'); assert.equal(seen.options.referrerPolicy, 'no-referrer'); assert.equal(seen.options.headers, undefined); assert.ok(seen.options.signal, 'it does not wait for ever');
  globalThis.fetch = async () => ({ ok: false, status: 503 }); try { await assert.rejects(getReports()); } finally { globalThis.fetch = was; }
});

/** The app as weather-now.js sees it: a clock, a weather that only remembers, and an answer to give by hand. */
function stage({ shown = false } = {}) {
  const on = new Map(), a = {
    covered: !shown, state: { ready: shown }, t: NOW, sets: [], told: [], asks: 0,
    on(k, f) { (on.get(k) ?? on.set(k, []).get(k)).push(f); }, emit(k, d) { if (k === 'weather:now') a.told.push(d); for (const f of on.get(k) ?? []) f(d); },
    weather: { name: 'clear', set(n, o = {}) { a.sets.push({ n, ...o }); a.weather.name = n; a.emit('weather', { name: n, by: o.by ?? null }); return true; } },
    frame() { a.emit('frame', {}); },
  };
  a.live = createWeatherNow(a, { now: () => a.t, get: () => { a.asks++; return new Promise((ok, no) => { a.answer = async d => { ok({ features: d }); await tick(); }; a.fail = async () => { no(new Error('offline')); await tick(); }; }); } });
  return a;
}
const tick = () => new Promise(f => setTimeout(f));
const RAIN = [report(5, { sky: ['OVC'], falls: [['light', 'rain']] })];

test('nobody is asked until someone follows', () => { const a = stage(); a.frame(); assert.equal(a.asks, 0); assert.equal(a.live.on, false); });
test('under the loading screen the actual weather is there at once; over a view it comes as a change', async () => {
  const a = stage(); a.live.follow(); await a.answer(RAIN); assert.deepEqual([a.sets[0].n, a.sets[0].by, a.sets[0].seconds], ['rain', 'live', 0]); assert.ok(a.sets[0].amount < 1);
  const b = stage({ shown: true }); b.live.follow(); await b.answer(RAIN); assert.equal(b.sets[0].seconds, 6);
  const c = stage(); c.live.follow(); await c.answer([report(5), RAIN[0]].map((r, i) => (i ? report(20, { sky: ['OVC'], falls: [[null, 'rain']] }) : r))); assert.deepEqual([c.sets[0].n, c.sets[0].after], ['clear', 'rain']);
});
test('no answer is a clear sky, said so, and asked again later', async () => {
  const a = stage(); a.live.follow(); assert.equal(a.told.at(-1).asking, true); await a.fail();
  assert.deepEqual([a.sets.at(-1).n, a.live.on, a.live.asking, a.live.report], ['clear', true, false, null]); assert.deepEqual(a.told.at(-1), { on: true, asking: false, report: null });
  a.frame(); assert.equal(a.asks, 1); a.t += ASK_MS; a.frame(); a.frame(); assert.equal(a.asks, 2, 'one question at a time');
  await a.answer([report(-5, { sky: ['OVC'] })]); assert.equal(a.sets.at(-1).n, 'overcast');
});
test('a report stands while the next one fails, until it is three hours old', async () => {
  const a = stage(); a.live.follow(); await a.answer(RAIN);
  a.t += ASK_MS; a.frame(); await a.fail(); assert.equal(a.sets.at(-1).n, 'rain');
  a.t += 180 * MIN; a.frame(); await a.fail(); assert.equal(a.sets.at(-1).n, 'clear');
});
test('a weather someone chooses ends it, and a late answer does not take it away', async () => {
  const a = stage({ shown: true }); a.live.follow(); a.weather.set('snow'); assert.equal(a.live.on, false); assert.equal(a.told.at(-1).on, false);
  await a.answer(RAIN); assert.equal(a.weather.name, 'snow'); a.t += 5 * ASK_MS; a.frame(); assert.equal(a.asks, 1, 'and nobody is asked any more');
});
test('back to now: the report in hand at once, a new question only when it is old', async () => {
  const a = stage({ shown: true }); a.live.follow(); await a.answer(RAIN); a.weather.set('snow', { by: 'film' });
  a.live.follow({ seconds: 0 }); assert.deepEqual([a.sets.at(-1).n, a.sets.at(-1).seconds, a.asks], ['rain', 0, 1]); a.live.follow(); assert.equal(a.sets.length, 3, 'twice is once');
  a.weather.set('snow'); a.t += ASK_MS; a.live.follow(); assert.deepEqual([a.weather.name, a.asks], ['rain', 2]);
});

test('back to now without a report: a clear sky at once, not the weather made up before, and no new question', async () => {
  const a = stage({ shown: true }); a.live.follow(); await a.fail(); a.weather.set('storm');
  a.live.follow({ seconds: 0 }); assert.deepEqual([a.weather.name, a.sets.at(-1).by, a.sets.at(-1).seconds, a.asks], ['clear', 'live', 0, 1]);
});
test('back to now while the answer is on its way: the weather chosen stays until it is there', async () => {
  const a = stage({ shown: true }); a.live.follow(); a.weather.set('storm'); a.live.follow(); assert.deepEqual([a.weather.name, a.asks], ['storm', 1]);
  await a.answer(RAIN); assert.equal(a.weather.name, 'rain');
});

test('the panel says what it is and whose word it is', () => {
  const at = '4:05 pm', r = { name: 'rain', words: 'light rain', temp: 46, at: NOW };
  assert.equal(noteOf({ on: true, asking: false, report: r }, at), 'Light rain, 46 °F at 4:05 pm. National Weather Service, Caldwell airport.');
  assert.equal(noteOf({ on: true, asking: true, report: r }, at), 'Light rain, 46 °F at 4:05 pm. National Weather Service, Caldwell airport.', 'a report in hand stands while the next is asked for');
  assert.equal(noteOf({ on: true, asking: false, report: { ...r, temp: null } }, at), 'Light rain at 4:05 pm. National Weather Service, Caldwell airport.');
  assert.equal(noteOf({ on: true, asking: false, report: { ...r, wind: { speed: 3.1, gust: 9.3, from: 30 } } }, at), 'Light rain, 46 °F, wind 7 mph at 4:05 pm. National Weather Service, Caldwell airport.');
  assert.match(noteOf({ on: true, asking: false, report: { ...r, wind: { speed: 0, gust: 0, from: 0 } } }, at), /, no wind at/);
  assert.match(noteOf({ on: true, asking: true, report: null }), /^Asking the National Weather Service/); assert.match(noteOf({ on: true, asking: false, report: null }), /no report/i);
  assert.match(noteOf({ on: false, asking: false, report: r }, at), /made up/i);
});
test('the wind of a report: metres a second, its gusts and its bearing, as far as the instrument tells', () => {
  const q = (unit, value) => ({ unitCode: `wmoUnit:${unit}`, value }), wind = (speed, from, gust) => windOf({ windSpeed: q('km_h-1', speed), windDirection: q('degree_(angle)', from), windGust: q('km_h-1', gust) });
  assert.deepEqual(wind(18, 30, 36), { speed: 5, gust: 10, from: 30 }); assert.deepEqual(wind(18, null, null), { speed: 5, gust: 7.5, from: null }, 'it shifts, and names no gust'); assert.deepEqual(wind(0, 0, null), { speed: 0, gust: 0, from: 0 });
  assert.equal(wind(null, 30, 36), null); assert.equal(windOf({}), null); assert.equal(read(report(5)).wind, null);
  const r = report(5); r.properties.windSpeed = q('km_h-1', 36); assert.equal(read(r).wind.speed, 10);
});

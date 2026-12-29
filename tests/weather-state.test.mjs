import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { NAMES, STATES, SURFACE, front } from '../viewer/weather-math.js';
import { joinChunks, SKY_OUT } from '../viewer/weather-glsl.js';

const near = (a, b, by = 0.002) => assert.ok(Math.abs(a - b) <= by, `${a} is not ${b}`);
let still = false; const listens = [];
globalThis.matchMedia = () => ({ get matches() { return still; }, addEventListener(k, f) { listens.push(f); } });
const { createWeather } = await import('../viewer/weather.js');

/** The app as weather.js sees it, with a clock of 60 loops a second. */
function stage({ profile = 'full', precip = null, wood = async () => {} } = {}) {
  const on = new Map(), a = {
    seen: [], events: [], bare: [], grown: 0, warmed: 0, thunder: [], rested: 0, frames: 0, t: 0, idle: 0, pulses: false,
    look: { setWeather(w, settled) { a.seen.push({ cover: w.cover, front: w.front, wet: w.wet, white: w.white, sun: w.s.sun, top: w.s.top, flash: w.flash, bow: w.bow, settled }); }, get pulses() { return a.pulses; } },
    camera: { position: { x: 0, y: 121, z: 0 } }, sun: { elevation: 9 }, batteryLow: false, covered: false, state: { complete: true }, world: { profile }, view: { owner: null },
    on(k, f) { (on.get(k) ?? on.set(k, []).get(k)).push(f); }, emit(k, d) { if (k === 'weather') a.events.push(d); for (const f of on.get(k) ?? []) f(d); },
    hushed: 0, said: [], toast(t) { a.said.push(t); }, redraw() { a.frames++; return true; }, invalidate() {}, sinceInput: () => a.idle,
    run(seconds) { const n = a.frames; for (let i = 0; i < Math.round(seconds * 60); i++) { a.t += 1000 / 60; a.idle += 1 / 60; a.emit('frame', { dt: 1 / 60, time: a.t }); a.emit('drawn'); } return (a.frames - n) / seconds; },
  };
  const drops = { createPrecip: async () => ({ advance() {}, update(w, share) { a.share = share; }, show() {} }) };
  a.weather = createWeather(a, {
    trees: { setBare(v, on) { a.cold = on; if (v !== (a.bare.at(-1) ?? 0)) a.bare.push(v); }, bareTrees: async () => { a.grown++; await wood(); return a.twigs = { busy: false, warm() { a.warmed++; } }; } },
    precip: precip ? async n => precip(n, drops) : async () => drops, sound: async () => ({ createWeatherSound: () => ({ update(level) { a.heard = level; }, thunder: b => a.thunder.push(b), hush() { a.hushed++; } }) }),
  });
  return a;
}

test('clear and dry: nothing is worked out and nothing is drawn', () => {
  const a = stage(); assert.equal(a.run(10), 0); assert.equal(a.seen.length, 0);
});
test('a change says so once, eases without a jump and ends settled', () => {
  const a = stage(); assert.equal(a.weather.set('hail'), false); assert.equal(a.weather.set('rain', { by: 'film' }), true);
  assert.deepEqual(a.events, [{ name: 'rain', by: 'film' }]); assert.equal(a.weather.by, 'film');
  const rate = a.run(6.1); assert.ok(rate > 27 && rate <= 31, `${rate} frames a second`); assert.equal(a.weather.changing, false);
  assert.equal(a.seen.filter(w => w.settled).length, 1);
  a.seen.forEach((w, i) => { if (i) assert.ok(Math.abs(w.cover - a.seen[i - 1].cover) < 0.02, 'the cloud jumps'); assert.ok(!(w.sun > 0 && w.top > 0), 'two key lights'); });
});
test('a cloud that is leaving turns back without a jump', () => {
  const a = stage(); a.weather.set('rain', { seconds: 0 }); a.weather.set('clear'); a.run(20); const n = a.seen.length;
  assert.equal(a.seen.at(-1).front, -1); a.weather.set('storm'); a.run(7);
  a.seen.slice(n - 1).forEach((w, i, l) => { assert.equal(w.front, -1); if (i) assert.ok(Math.abs(w.cover - l[i - 1].cover) < 0.02); });
});
test('a still view under drifting clouds: 4 draws a second under loose ones, one under a closed sheet, 8 in the film', () => {
  for (const [name, owner, least, most] of [['cloudy', null, 3.5, 4.2], ['overcast', null, 0.9, 1.1], ['overcast', 'film', 7, 8.4]]) {
    const a = stage(); a.view.owner = owner; a.weather.set(name, { seconds: 0 }); a.run(1); const rate = a.run(20);
    assert.ok(rate >= least && rate <= most, `${name}, ${owner}: ${rate} a second`);
  }
  // after dark New York's red lights pulse with the frames that are drawn: at one a second they would jump on and off
  const a = stage(); a.pulses = true; a.weather.set('overcast', { seconds: 0 }); a.run(1); const rate = a.run(20); assert.ok(rate >= 7 && rate <= 8.4, `${rate} a second`);
  a.pulses = false; assert.ok(a.run(20) <= 1.1, 'the view turned away from them');
});
test('a change of mind sends the front back the way it came: no part of the sky jumps', () => {
  // the sheet's share upwind and downwind, as the shader draws it
  const sides = w => [-0.9, 0.9].map(d => front(w.cover, 0.5 + 0.5 * w.front * d));
  const smoothly = (a, from, what) => a.seen.slice(from).forEach((w, i, l) => { if (i) sides(w).forEach((v, k) => assert.ok(Math.abs(v - sides(l[i - 1])[k]) < 0.08, `${what}: ${sides(l[i - 1])} to ${sides(w)}`)); });
  for (const after of [0.5, 1.5, 2, 3, 3.5, 4.5]) { const a = stage(); a.weather.set('rain'); a.run(after); a.weather.set('clear'); a.run(8); smoothly(a, 0, `rain, clear after ${after} s`); }
  const b = stage(); b.weather.set('fog', { seconds: 0 }); b.camera.position.y = 250.7; b.run(1); const n = b.seen.length; b.weather.set('clear'); b.run(8); smoothly(b, n - 1, 'leaving the fog from above');
  const c = stage(); for (const name of [...NAMES.slice(1), 'clear']) { c.weather.set(name); c.run(1); } smoothly(c, 0, 'round the weathers, one a second');
});
test('fog seen from above it never clouds the sky over', () => {
  for (const [y, most] of [[350, 0.001], [300, 0.001], [250.7, 0.29]]) for (const [a, b] of [['clear', 'fog'], ['fog', 'clear']]) {
    const s = stage(); s.camera.position.y = y; s.weather.set(a, { seconds: 0 }); s.run(1); const n = s.seen.length; s.weather.set(b); s.run(8);
    const cover = Math.max(...s.seen.slice(n).map(w => w.cover)); assert.ok(cover <= most, `${a} to ${b} at ${y} m: ${cover}`);
  }
  // the clouds that rain leaves lie above the fog and above the eye: they do not come and go with it
  const r = stage(); r.camera.position.y = 350; for (const w of ['rain', 'fog', 'clear']) { r.weather.set(w); r.run(8); } r.run(5);
  r.seen.forEach((w, i, l) => { if (i) assert.ok(Math.abs(w.cover - l[i - 1].cover) < 0.03, `${l[i - 1].cover} to ${w.cover}`); });
});
test('an eye that climbs out of the fog has the sky light baked when it rests, not at every half metre', () => {
  const a = stage(); a.weather.set('fog', { seconds: 0 }); a.run(1); const n = a.seen.length;
  for (let i = 0; i < 20 * 60; i++) { a.camera.position.y += 0.2; a.run(1 / 60); } assert.equal(a.seen.slice(n).filter(w => w.settled).length, 0, 'while it climbs'); a.run(1); assert.equal(a.seen.slice(n).filter(w => w.settled).length, 1); assert.equal(a.run(5), 0);
});
test('when the ground has come to rest the sky light is baked once more: a clear campus gets its own back', () => {
  for (const [name, seconds] of [['snow', 10], ['snow', 20], ['rain', 5], ['storm', 30]]) {
    const a = stage(); a.weather.set(name); a.run(seconds); a.weather.set('clear'); a.run(400);
    const last = a.seen.at(-1); assert.deepEqual([last.settled, last.wet, last.white, last.cover], [true, 0, 0, 0], `${name} for ${seconds} s`); assert.equal(a.run(5), 0);
  }
});
test('rain is heard while it falls, with reduced motion too, and never under a clear sky', async () => {
  const wait = () => new Promise(f => setTimeout(f)), a = stage(); a.weather.set('rain', { seconds: 0 }); await wait(); a.run(1); assert.equal(a.heard, 1);
  a.weather.set('clear', { seconds: 0 }); a.run(1); assert.equal(a.heard, 0);
  still = true; try { const b = stage(); b.weather.set('rain'); await wait(); b.run(1); assert.equal(b.heard, 1); } finally { still = false; }
});
test('reduced motion switched on in the rain takes the falling drops away at once', async () => {
  const a = stage(); a.weather.set('rain', { seconds: 0 }); await new Promise(f => setTimeout(f)); a.run(1); assert.equal(a.share, 1);
  still = true; try { for (const f of listens) f(); assert.equal(a.share, 0); } finally { still = false; }
});
test('rain that did not load says so, and the next press loads it', async () => {
  const wait = () => new Promise(f => setTimeout(f, 5)), asked = [], a = stage({ precip: (n, drops) => { asked.push(n); if (asked.length === 1) throw new Error('offline'); return drops; } });
  const warn = console.warn; console.warn = () => {}; try { a.weather.set('rain', { seconds: 0 }); await wait(); } finally { console.warn = warn; }
  assert.equal(a.weather.ready, false); assert.match(a.said.join(), /did not load/); a.weather.set('rain'); await wait(); assert.equal(a.weather.ready, true); assert.deepEqual(asked, [0, 1], 'under a new address: a browser may remember the one that failed');
});
test('a still shows the fog of its own pose, whatever the pose before', () => {
  for (const before of [2, 200, 350]) { const a = stage(); a.camera.position.y = before; a.weather.set('fog', { seconds: 0 }); a.weather.hold(8); a.camera.position.y = 250.7; assert.equal(a.run(1), 0); assert.ok(Math.abs(a.seen.at(-1).cover - 0.27) < 0.02, `after ${before} m: ${a.seen.at(-1).cover}`); }
});
test('the view rests: 2 minutes without input, a held clock, a battery that is low', () => {
  const a = stage(); a.weather.set('rain', { seconds: 0 }); assert.ok(a.run(10) > 27); a.run(115); a.run(1); assert.equal(a.run(20), 0);
  a.view.owner = 'film'; assert.ok(a.run(5) > 27, 'but not while a film plays'); a.view.owner = null;
  a.idle = 0; a.weather.hold(4); assert.equal(a.run(5), 0); a.weather.hold(null); a.batteryLow = true; assert.ok(a.run(5) <= 1);
  const b = stage({ profile: 'lite' }); b.weather.set('snow', { seconds: 0 }); const r = b.run(10); assert.ok(r > 13 && r <= 15.1, `lite draws ${r}`); b.run(40); assert.ok(b.run(10) <= 2);
});
test('rain leaves a wet campus under a bow, then nothing; `after` cuts straight to it', () => {
  const a = stage(); a.weather.set('rain', { seconds: 0 }); a.weather.set('clear'); a.run(8);
  const w = a.seen.at(-1); assert.ok(w.wet > 0.85 && w.bow > 0.9 && w.cover > 0.35); a.run(100); assert.equal(a.run(5), 0); assert.deepEqual([a.seen.at(-1).wet, a.seen.at(-1).bow], [0, 0]);
  const b = stage(); b.weather.set('clear', { seconds: 0, after: 'rain' }); const v = b.seen.at(-1); assert.deepEqual([v.wet, v.front, v.sun], [1, -1, 1]); assert.ok(v.bow > 0.9);
  b.weather.set('clear', { seconds: 0 }); assert.equal(b.seen.at(-1).wet, 0);
});
test('keep puts the weather back as it was: a change half way, the snow that still lies, the campus that still dries, a storm', () => {
  // the film cuts from weather to weather. After it, snow that lay under a clear sky was gone and a wet campus was dry
  const ways = [w => w.set('clear'), (w, a) => { w.set('snow', { seconds: 0, by: 'user' }); w.set('clear', { by: 'user' }); a.run(20); }, (w, a) => { w.set('rain', { seconds: 0 }); w.set('clear', { by: 'link' }); a.run(30); },
    (w, a) => { w.set('storm', { by: 'user' }); a.run(3); }, w => w.set('fog', { seconds: 0 })];
  for (const [i, way] of ways.entries()) {
    const film = stage(), none = stage(); for (const a of [film, none]) way(a.weather, a);
    const back = film.weather.keep();
    for (const n of ['snow', 'rain', 'storm', 'clear']) { film.weather.set(n, { seconds: 0, by: 'film' }); film.run(9); }
    film.weather.set('fog', { seconds: 4, by: 'film' }); film.run(2); film.events.length = 0; back();
    const now = a => { a.weather.hold(null); const { flash, settled, ...w } = a.seen.at(-1); return { ...w, name: a.weather.name, by: a.weather.by, changing: a.weather.changing }; };
    assert.deepEqual(film.events, [{ name: none.weather.name, by: none.weather.by }], `${i}: says so`);
    assert.equal(film.seen.at(-1).settled, true, 'and the sky light is baked for it');
    for (const t of [0, 4, 40, 90]) { film.run(t); none.run(t); assert.deepEqual(now(film), now(none), `${i}, ${t} s on`); }
  }
});
test('frame by frame: steps film the change itself, as the clock would, and the wall clock moves nothing', () => {
  const a = stage(), b = stage(); for (const x of [a, b]) x.weather.set('rain', { seconds: 0 });
  for (const x of [a, b]) x.weather.set('clear', { seconds: 4 }); b.weather.step(1 / 60, 120); a.run(2);
  const u = a.seen.at(-1), v = b.seen.at(-1); for (const f of ['cover', 'wet', 'sun', 'bow']) assert.ok(Math.abs(u[f] - v[f]) < 1e-9, f);
  assert.equal(b.run(5), 0); assert.equal(b.seen.at(-1), v); assert.ok(Math.abs(b.weather.sway(1e6) - 2) < 1.5, 'the trees follow the film');
  b.weather.hold(null); assert.ok(b.run(3) > 20); assert.equal(b.weather.changing, false);
});
const soon = () => new Promise(r => setImmediate(r)); // the loaders have come
test('snow bares the trees once and gives the leaves back once', async () => {
  const a = stage(); a.weather.set('rain'); a.run(10); await soon(); assert.equal(a.grown, 0, 'rain takes no leaves'); assert.ok(a.weather.ready);
  a.weather.set('snow'); assert.equal(a.weather.ready, false); await soon(); assert.ok(a.weather.ready); a.run(60); assert.equal(a.bare.at(-1), 1);
  a.bare.forEach((v, i) => { if (i) assert.ok(v > a.bare[i - 1] && v - a.bare[i - 1] < 0.02, 'the leaves come down one way, a few at a time'); });
  const n = a.bare.length; a.weather.set('clear'); a.run(200); assert.equal(a.bare.at(-1), 0); a.bare.slice(n).forEach((v, i, l) => { if (i) assert.ok(v < l[i - 1]); });
  a.weather.set('snow'); assert.equal(a.grown, 1, 'they grow once'); assert.equal(a.warmed, 1);
});
test('the leaves stay on until the bare trees have grown, then come down in no less than 4 s; a still takes them at once', async () => {
  let done; const wood = () => new Promise(r => { done = r; });
  const a = stage({ wood }); a.weather.set('snow', { seconds: 0 }); await soon(); a.run(20); assert.deepEqual(a.bare, []); assert.equal(a.weather.ready, false);
  done(); await soon(); assert.ok(a.weather.ready); a.run(2); assert.ok(Math.abs(a.bare.at(-1) - 0.5) < 0.02); a.run(3); assert.equal(a.bare.at(-1), 1);
  const b = stage({ wood }); b.weather.set('snow', { seconds: 0 }); await soon(); b.weather.hold(12); assert.deepEqual(b.bare, []); done(); await soon(); assert.deepEqual(b.bare, [1]);
  b.weather.set('clear', { seconds: 0 }); assert.equal(b.bare.at(-1), 0); b.weather.set('snow', { seconds: 0 }); assert.equal(b.bare.at(-1), 1, 'a cut is a cut');
});
test('a clear day after snow grows them too; a still waits while they are looked for in tiles that have just come', async () => {
  const a = stage(); a.weather.set('clear', { seconds: 0, after: 'snow' }); assert.equal(a.weather.ready, false); a.weather.hold(12); await soon();
  assert.deepEqual([a.grown, a.weather.ready, a.bare.at(-1), a.seen.at(-1).white], [1, true, 1, 1]);
  a.twigs.busy = true; assert.equal(a.weather.ready, false); a.twigs.busy = false; assert.ok(a.weather.ready);
  const b = stage(); b.weather.set('clear', { seconds: 0, after: 'rain' }); b.weather.set('fog'); b.run(10); await soon(); assert.equal(b.grown, 0, 'nothing grows without snow');
});
test('a storm flashes and thunders, ends with it, and leaves no lit frame behind', async () => {
  const a = stage(); a.weather.set('storm'); a.run(1); await new Promise(f => setTimeout(f)); a.run(60);
  assert.ok(a.seen.some(w => w.flash > 0.5)); assert.ok(a.thunder.length >= 2 && a.thunder.length <= 9, `${a.thunder.length} in a minute`);
  a.weather.set('overcast'); a.run(7); const n = a.thunder.length; a.run(60); assert.equal(a.thunder.length, n); assert.equal(a.seen.at(-1).flash, 0);
  const b = stage(); b.redraw = () => { b.left = b.seen.at(-1).flash; return true; }; b.weather.set('storm', { seconds: 0 }); b.run(5.1); assert.ok(b.left > 0.5, 'the first strike, 5 s in');
  b.idle = 120; b.run(3); assert.equal(b.left, 0, 'a view that comes to rest in a flash stays lit');
});
test('a cut into a storm starts it at its beginning, and a cut out of it leaves no thunder on its way', async () => {
  const a = stage(), first = () => { const n = a.seen.length; a.run(12); return +((a.seen.slice(n).findIndex(w => w.flash > 0.5) + 1) / 60).toFixed(1); };
  a.weather.set('storm', { seconds: 0 }); await new Promise(f => setTimeout(f)); const one = first(); assert.ok(one > 4 && one < 6, `${one}`);
  a.run(20); assert.equal(a.hushed, 0); a.weather.set('clear', { seconds: 0 }); assert.equal(a.hushed, 1); a.run(5); a.weather.set('storm', { seconds: 0 }); assert.equal(first(), one);
});
test('the same rain at another strength is a change, and at the same strength it is none', () => {
  const a = stage(); a.weather.set('rain', { seconds: 0, amount: 0.5 }); assert.equal(a.weather.amount, 0.5); a.weather.set('rain', { amount: 0.5 }); assert.equal(a.weather.changing, false);
  a.weather.set('rain', { amount: 1.5 }); assert.equal(a.weather.changing, true); a.run(7); assert.equal(a.weather.changing, false); assert.ok(a.weather.state.s.rain > 1);
  a.weather.set('rain'); assert.equal(a.weather.amount, 1); a.run(7); assert.equal(a.weather.state.s.rain, 1);
});
test('reduced motion: every weather is there at once and nothing moves', async () => {
  let done; still = true; try { const b = stage({ wood: () => new Promise(r => { done = r; }) }); b.weather.set('snow'); await soon(); done(); await soon(); assert.deepEqual(b.bare, [1], 'nor do the leaves fall when the bare trees come late');
    const a = stage(); for (const n of NAMES) { a.weather.set(n); assert.equal(a.weather.changing, false); assert.equal(a.run(5), 0, n); assert.equal(a.seen.at(-1)?.flash ?? 0, 0); } } finally { still = false; }
});
test('the shader text finds its places in the vendored three.js, and every surface is known', async () => {
  const { ShaderChunk } = await import('../vendor/three.module.js'), look = readFileSync(new URL('../look.js', import.meta.url), 'utf8');
  const chunk = { ...ShaderChunk };
  // look.js writes the haze chunks itself: its own text stands in for them here
  for (const k of ['fog_pars_fragment', 'fog_fragment']) { const i = look.indexOf(`THREE.ShaderChunk.${k} = \``); assert.ok(i > 0); chunk[k] = look.slice(i, look.indexOf('`;', i)); }
  assert.deepEqual(joinChunks(chunk), []);
  const sky = readFileSync(new URL('../vendor/addons/objects/Sky.js', import.meta.url), 'utf8');
  assert.ok(sky.includes('uniform vec3 up;') && look.includes(`${SKY_OUT}, 1.0 )`));
  const i = look.indexOf('const CATS = {'), cats = [...look.slice(i, look.indexOf('\n};', i)).matchAll(/^ {2}(\w+): \{/gm)].map(m => m[1]);
  assert.ok(cats.includes('asphalt')); assert.deepEqual(cats.filter(c => !/^(herringbone|flagstone|octagon|square_block)$/.test(c) && !SURFACE[c]), [], 'no row of its own (herringbone, flagstone and octagon are laid as pavers, square_block as brick)'); for (const c of Object.values(SURFACE)) assert.equal(c.length, 4);
  assert.deepEqual(Object.keys(STATES), NAMES);
});
test('one pause does not end the rain, and a new weather is a new try', async () => {
  const wait = () => new Promise(f => setTimeout(f)), frames = (a, fps, seconds) => { for (let i = 0; i < fps * seconds; i++) { a.t += 1000 / fps; a.emit('frame', { dt: Math.min(1 / fps, 0.1), time: a.t }); a.emit('drawn'); } };
  for (let phase = 0; phase < 4; phase += 0.5) for (const pauses of [[2.5], [1.5, 1.5], [2.9], [1.6, 1.6, 1.6, 1.6]]) {
    const a = stage({ profile: 'lite' }); a.weather.set('rain', { seconds: 0 }); await wait(); frames(a, 11, 5 + phase);
    for (const p of pauses) { a.t += p * 1000; frames(a, 11, 2.4); } frames(a, 11, 10); assert.equal(a.share, 1, `${pauses} s at ${phase}`);
  }
  const b = stage(); b.weather.set('rain', { seconds: 0 }); await wait(); frames(b, 3, 20); assert.equal(b.share, 0); b.weather.set('snow', { seconds: 0 }); frames(b, 20, 1); assert.equal(b.share, 1);
});
test('a GPU under 8 frames a second is spared the rain, though app.js caps the step at 0.1 s', async () => {
  for (const [fps, share] of [[2, 0], [6, 0], [12, 1]]) {
    const a = stage(); a.weather.set('rain', { seconds: 0 }); await new Promise(f => setTimeout(f));
    for (let i = 0; i < fps * 12; i++) { a.t += 1000 / fps; a.emit('frame', { dt: Math.min(1 / fps, 0.1), time: a.t }); a.emit('drawn'); }
    assert.equal(a.share, share, `${fps} frames a second`);
  }
});
test('the wind: each weather has its own, and a report brings its strength and its bearing', () => {
  const a = stage(), at = () => a.weather.wind(a.t); near(at().steady.speed, STATES.clear.blow); near(at().steady.way[0], 0.94);
  a.weather.set('storm'); a.run(7); near(at().steady.speed, STATES.storm.blow);
  a.weather.set('clear', { wind: { speed: 6, gust: 9, from: 180 } }); a.run(3); const half = at().steady.way; assert.ok(half[1] < 0.3 && half[1] > -0.99 && half[0] > 0.1, `it goes round: ${half}`);
  a.run(4); near(at().steady.speed, 6); near(at().steady.way[0], 0, 1e-6); near(at().steady.way[1], -1, 1e-6); // from the south
  a.weather.set('clear', { wind: { speed: 2, gust: 3, from: null } }); a.run(7); near(at().steady.way[0], 0.94);
});
test('the air that has gone by never jumps while the wind blows, and a still made twice is the same', () => {
  const a = stage(); let gone = a.weather.wind(a.t).gone; for (let i = 0; i < 300; i++) { a.t += 33; const w = a.weather.wind(a.t); assert.ok(w.gone > gone && w.gone - gone < 0.4, `${w.gone - gone}`); gone = w.gone; }
  a.weather.hold(12); const first = a.weather.wind(a.t); a.weather.hold(3); a.weather.wind(a.t); a.weather.hold(12); assert.deepEqual(a.weather.wind(a.t + 5000), first);
});
test('the film gives the wind back as it was', () => {
  const a = stage(); a.weather.set('clear', { seconds: 0, wind: { speed: 6, gust: 9, from: 90 } }); const back = a.weather.keep(), was = a.weather.wind(a.t).steady; a.weather.set('storm', { seconds: 0 }); assert.notDeepEqual(a.weather.wind(a.t).steady, was); back(); assert.deepEqual(a.weather.wind(a.t).steady, was);
});

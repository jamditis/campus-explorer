// Follow me (viewer/follow.js) on the campus and in Bloomfield, on a page of stand-ins: where a fix puts the walker, the button that goes to the
// place where the visitor is, and the privacy of a view that shows it. What a real browser draws is not tested here.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
const THREE = await import('three'), { localToLatLon } = await import('../viewer/geo.js');

const node = () => ({ style: {}, hidden: false, textContent: '', kids: new Map(), classList: { add() {}, remove() {}, toggle() {} }, setAttribute() {}, append() {}, querySelector(s) { return this.kids.get(s) ?? this.kids.set(s, node()).get(s); }, getBoundingClientRect: () => ({ bottom: 60 }) });
let made = [], on = null; const asked = [];
const stand = {
  window: {}, document: { body: node(), getElementById: node, createElement: () => { const n = node(); made.push(n); return n; } }, location: { search: '' }, screen: {}, ResizeObserver: class { observe() {} }, addEventListener() {}, removeEventListener() {},
  navigator: { userAgent: '', platform: '', maxTouchPoints: 0, geolocation: { watchPosition(f) { on = f; return 1; }, clearWatch() { on = null; } } }, fetch: url => { asked.push(url); throw new Error('no request'); },
};
for (const [k, value] of Object.entries(stand)) Object.defineProperty(globalThis, k, { value, configurable: true, writable: true });
const { createFollow } = await import('../viewer/follow.js'); const { createViewOwner } = await import('../viewer/view-owner.js');

const CAMPUS = { min: { x: -460, z: -1520 }, max: { x: 590, z: 470 } }, TOWN = { min: { x: -720, z: 6480 }, max: { x: 560, z: 7600 } };
/** A page on foot in `place` (null: the campus), on flat open ground. */
function page(place = null) {
  made = []; on = null; asked.length = 0;
  const heard = new Map(), trips = [];
  const app = {
    route: { graph: null, async loadGraph() {} }, away: place, bounds: place ? TOWN : CAMPUS, state: { mode: 'walk' }, scene: new THREE.Group(), rooms: { volumes: [] }, trips, out: { add() {}, show() {} },
    landing: { bring: () => app.route.loadGraph(), stands: () => true, passes: () => false, aim: (x, z) => { let at = z; while (app.world.groundsAt(x, at).length > 1) at++; return { x, z: at }; } }, // the rule itself: landing.test.mjs
    world: { isReady: () => true, groundsAt: () => [40], groundAt: (x, z, from = Infinity) => app.world.groundsAt(x, z).find(y => y <= from) ?? null, topAt: () => null, raycast: () => null }, view: createViewOwner(), toast() {}, invalidate() {},
    player: { position: new THREE.Vector3(), moveSeq: 0, guide: null, cancelMove() {}, faceToward() {}, async teleport(x, z, y, { outside } = {}) { const to = await outside?.() ?? { x, z }; this.position.set(to.x, 40, to.z); return true; } },
    on(k, f) { (heard.get(k) ?? heard.set(k, []).get(k)).push(f); }, emit(k, d = {}) { for (const f of heard.get(k) ?? []) f(d); },
    async setMode(mode, { put }) { app.state.mode = mode; await put(); },
    // each trip stops follow me first (viewer/bloomfield.js go and leave)
    async toBloomfield({ at, stand }) { app.follow.stop(); trips.push(['bloomfield', at]); app.away = 'bloomfield'; app.bounds = TOWN; await stand(); },
    async toMontclair(stop, stand, at) { app.follow.stop(); trips.push(['campus', at]); app.away = null; app.bounds = CAMPUS; await stand(); },
  };
  app.follow = createFollow(app); const [box, go] = made, button = box.querySelector('button'), label = box.querySelector('b'), info = box.querySelector('.follow-info');
  let t = 0; const settle = () => new Promise(r => setTimeout(r));
  const fix = async (x, z, accuracy = 5) => { const { lat, lon } = localToLatLon(x, z); on({ timestamp: t += 1000, coords: { latitude: lat, longitude: lon, accuracy, altitude: null, altitudeAccuracy: null, heading: null, speed: null } }); await settle(); };
  return { app, fix, button, label, info, go, settle };
}

test('in Bloomfield a fix puts the walker at its spot in the town, and the next ones lead on', async () => {
  const { app, fix, info } = page('bloomfield'); await app.follow.start(); await fix(-21, 7385);
  assert.ok(Math.hypot(app.player.position.x + 21, app.player.position.z - 7385) < 0.01); assert.equal(info.textContent, '±20 ft');
  for (let i = 1; i <= 20; i++) await fix(-21, 7385 - 1.4 * i); app.emit('frame', { dt: 0.016 });
  assert.ok(Math.hypot(app.player.guide.x + 21, app.player.guide.z - 7357) < 0.5, 'the point to walk to is the last fix');
});

test('a visitor in the other place is offered it, and only the tap goes there, to their own spot', async () => {
  for (const [from, there, x, z, text, leads] of [[null, 'bloomfield', -21, 7385, 'You are in Bloomfield', 'Go to Bloomfield'], ['bloomfield', 'campus', -168, 78, 'You are on the campus', 'Go to the campus']]) {
    const { app, fix, label, info, go } = page(from); assert.ok(go.hidden); await app.follow.start(); await fix(x, z);
    assert.deepEqual([label.textContent, go.hidden, go.textContent, app.trips.length, app.away], [text, false, leads, 0, from]);
    await go.onclick(); const [[to, at]] = app.trips; assert.equal(to, there); assert.ok(Math.hypot(at.x - x, at.z - z) < 0.01);
    assert.ok(app.follow.active && go.hidden, 'it goes on there'); await fix(x, z); assert.equal(info.textContent, '±20 ft');
  }
});

test('a second press on My location on the way down ends it', async () => {
  const { app } = page(); app.state.mode = 'orbit'; let land; app.setMode = mode => new Promise(r => { land = () => { app.state.mode = mode; r(); }; });
  const first = app.follow.toggle(); app.follow.toggle(); land(); await first; assert.deepEqual([app.follow.active, on], [false, null]);
});

test('a tour that starts on the way down to the ground keeps the view', async () => {
  for (const [starts, active] of [[false, true], [true, false]]) {
    const { app } = page(); app.state.mode = 'orbit'; app.view.define('tour', { stop() {}, mode: 'orbit' });
    app.setMode = async mode => { app.view.mode(mode); app.state.mode = mode; if (starts) app.view.take('tour'); };
    await app.follow.start(); assert.deepEqual([app.follow.active, app.view.owner], [active, active ? 'follow' : 'tour']);
  }
});

test('a trip that is called off or fails leaves follow me on in the place where the visitor still is', async () => {
  for (const [what, trip] of [['called off', async () => false], ['failed', async () => { throw new Error('no download'); }]]) {
    const { app, fix, label, go } = page(); app.toBloomfield = () => { app.follow.stop(); return trip(); }; await app.follow.start(); await fix(-21, 7385); await go.onclick().catch(() => {});
    assert.ok(app.follow.active, what); await fix(-21, 7385); assert.deepEqual([label.textContent, go.hidden], ['You are in Bloomfield', false], what);
    await go.onclick().catch(() => {}); await fix(-168, 78); assert.ok(Math.hypot(app.player.position.x + 168, app.player.position.z - 78) < 0.01, what);
  }
  const { app, fix, go } = page(); app.toBloomfield = async () => { app.follow.stop(); app.state.mode = 'orbit'; }; await app.follow.start(); await fix(-21, 7385); await go.onclick(); assert.ok(!app.follow.active, 'not where the visitor has left the walk');
});

test('a visitor under a bridge stays on the walk that passes there, and is not put beside it', async () => {
  const { app, fix } = page('bloomfield'), bridge = (x, z) => Math.abs(z - 7378) < 10; app.world.groundsAt = (x, z) => (bridge(x, z) ? [43, 37] : [37]);
  const walk = await import('../viewer/route-math.js').then(m => m.parsePaths({ nodes: [-253, 7300, -253, 7450, -300, 7380, -200, 7380], edges: [[0, 1, 0, 0], [2, 3, 4, 0]], entrances: [] }));
  const under = async graph => { app.route.graph = graph; app.follow.stop(); await app.follow.start(); await fix(-250, 7378); await fix(-250, 7378); app.emit('frame', { dt: 0.016 }); return app.player.guide; };
  const on = await under(walk); assert.ok(Math.hypot(on.x + 253, on.z - 7378) < 0.1, 'on the walk, not on the roadway that is nearer');
  // the walks come after the first fix
  app.route.graph = null; app.follow.stop(); let come; app.route.loadGraph = () => (come ??= new Promise(r => setTimeout(r, 20)).then(() => { app.route.graph = walk; })); await app.follow.start(); await fix(-250, 7378);
  await new Promise(r => setTimeout(r, 40)); app.emit('frame', { dt: 0.016 }); assert.ok(Math.hypot(app.player.guide.x + 253, app.player.guide.z - 7378) < 0.1, 'on the walk also when the paths come after the fix');
  app.route.loadGraph = async () => {}; const off = await under(null); assert.ok(!bridge(off.x, off.z), 'without a walk: outside');
});

test('a spot that does not load is asked for at each fix, and only what stands on the view says so', async () => {
  const { app, fix } = page('bloomfield'), how = []; let there = false;
  app.player.teleport = async (x, z, y, o) => { how.push([o?.quiet, o?.repeat]); if (!there) return null; app.player.position.set(x, 40, z); return true; };
  await app.follow.start(); for (let i = 0; i < 3; i++) await fix(-21, 7385); assert.deepEqual(how, [[true, false], [true, true], [true, true]]); assert.equal(app.player.guide, null);
  there = true; await fix(-21, 7385); assert.ok(app.player.guide, 'it goes on when the spot is in');
  there = false; app.follow.stop(); await app.follow.start(); await fix(-21, 7385); assert.deepEqual(how.at(-1), [true, false], 'a new start does not leave it to its wait');
});

test('what stands on the view says why the walker is not at the visitor\'s spot, in both places', async () => {
  for (const [place, x, z] of [[null, -168, 78], ['bloomfield', -21, 7385]]) for (const [ok, ready, text] of [[false, true, 'Your place is not in the model yet'], [null, false, place ? 'Your place did not load' : 'Going to where you are']]) {
    const { app, fix, label, info } = page(place), put = app.player.teleport; app.world.isReady = () => ready; if (!ready) app.world.groundsAt = () => []; app.player.teleport = async () => ok;
    await app.follow.start(); for (let i = 0; i < 3; i++) { await fix(x, z); assert.deepEqual([label.textContent, info.textContent], [text, '']); }
    app.world.isReady = () => true; app.world.groundsAt = () => [40]; app.player.teleport = put; await fix(x, z); assert.deepEqual([label.textContent, info.textContent], ['Following you', '±20 ft']);
  }
});

test('a later fix where the ground of the town has left the page keeps the walker until it is back', async () => {
  const { app, fix } = page('bloomfield'), at = [-21, 6985], out = (x, z) => !there && Math.hypot(x - at[0], z - at[1]) < 90; let there = true, asks = 0;
  app.world.isReady = (x, z) => !out(x, z); app.world.groundsAt = (x, z) => (out(x, z) ? [] : [40]); app.player.teleport = async (x, z) => { asks++; if (out(x, z)) return null; app.player.position.set(x, 40, z); return true; };
  await app.follow.start(); await fix(-21, 7385); there = false; for (let i = 0; i < 40; i++) await fix(...at); app.emit('frame', { dt: 0.016 });
  assert.ok(asks > 1, 'it is asked for'); const P = app.player.position; assert.ok(P.z > at[1] + 90); assert.deepEqual([app.player.guide.x, app.player.guide.z], [P.x, P.z], 'the walker stays');
  there = true; await fix(...at); app.emit('frame', { dt: 0.016 }); assert.ok(Math.hypot(app.player.position.x - at[0], app.player.position.z - at[1]) < 5);
});

test('a fix during the first placement, on ground of the town that is out, is brought before the walker is led there', async () => {
  const { app, fix, label, info, settle } = page('bloomfield'), b = [-21, 6985], lands = []; let back = false;
  const out = (x, z) => !back && Math.hypot(x - b[0], z - b[1]) < 90;
  app.world.isReady = (x, z) => !out(x, z); app.world.groundsAt = (x, z) => (out(x, z) ? [] : [40]);
  app.player.teleport = (x, z) => new Promise(r => lands.push(() => { app.player.position.set(x, 40, z); r(true); }));
  await app.follow.start(); await fix(-21, 7385); for (let i = 0; i < 40; i++) await fix(...b); assert.equal(lands.length, 1, 'one placement at a time');
  assert.equal(label.textContent, 'Going to where you are'); assert.equal(info.textContent, '');
  lands[0](); await settle(); app.emit('frame', { dt: 0.016 }); assert.equal(label.textContent, 'Going to where you are', 'the last fix is elsewhere');
  assert.equal(app.player.guide, null, 'it is not led over ground that is out'); assert.equal(lands.length, 2, 'the last fix is asked for with no new fix');
  back = true; lands[1](); await settle(); app.emit('frame', { dt: 0.016 }); assert.equal(lands.length, 2); assert.deepEqual([label.textContent, info.textContent], ['Following you', '±20 ft']); assert.ok(Math.hypot(app.player.guide.x - b[0], app.player.guide.z - b[1]) < 5);
});

test('far from both places, or with a weak fix, no place is offered', async () => {
  for (const from of [null, 'bloomfield']) {
    const { app, fix, label, go } = page(from); await app.follow.start(); await fix(-3000, 3000); assert.ok(go.hidden); assert.match(label.textContent, from ? /^You are .* mi from Bloomfield$/ : /^You are .* mi from the campus$/);
    await fix(from ? -168 : -21, from ? 78 : 7385, 900); assert.ok(go.hidden, 'a fix of 900 m says nothing about the place');
  }
});

test('in both places the view is private from the first fix until it moves on, and nothing is asked for', async () => {
  for (const [place, x, z] of [[null, -168, 78], ['bloomfield', -21, 7385]]) {
    const { app, fix } = page(place); assert.equal(app.follow.private, false); await app.follow.start(); await fix(x, z); assert.ok(app.follow.private);
    app.follow.stop(); assert.ok(app.follow.private, 'off, the view still shows the spot'); app.emit('fly'); assert.equal(app.follow.private, false); assert.deepEqual(asked, []);
  }
  const { app, fix, go } = page(); await app.follow.start(); await fix(-21, 7385); await go.onclick(); app.follow.stop();
  assert.ok(app.follow.private, 'after the trip the view is at the visitor\'s spot before a fix there'); app.emit('fly'); assert.equal(app.follow.private, false);
});

test('another view chosen while the iPhone asks for motion access ends the start, also when the visitor comes back from it', async () => {
  const granted = async during => {
    const { app, settle } = page(), go = async mode => { app.view.mode(mode); app.state.mode = mode; }; app.state.mode = 'orbit'; app.setMode = go; app.view.define('tour', { stop() {}, mode: 'orbit' });
    let answer; globalThis.DeviceOrientationEvent = window.DeviceOrientationEvent = { requestPermission: () => new Promise(r => { answer = r; }) };
    try { const started = app.follow.start(); during(app, go); answer('granted'); await started; await settle(); } finally { delete globalThis.DeviceOrientationEvent; delete window.DeviceOrientationEvent; }
    return [app.state.mode, app.follow.active, on !== null, app.view.owner];
  };
  assert.deepEqual(await granted((app, go) => go('fly')), ['fly', false, false, null]);
  assert.deepEqual(await granted((app, go) => { go('fly'); go('orbit'); }), ['orbit', false, false, null]);
  assert.deepEqual(await granted(app => app.view.take('tour')), ['orbit', false, false, 'tour']);
  assert.deepEqual(await granted(app => { app.view.take('tour'); app.view.release('tour'); }), ['orbit', false, false, null]);
  assert.deepEqual(await granted(() => {}), ['walk', true, true, 'follow']);
});

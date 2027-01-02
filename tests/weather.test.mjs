import test from 'node:test'; import assert from 'node:assert/strict';
import * as W from '../viewer/weather-math.js';
const near = (a, b, e, m) => assert.ok(Math.abs(a - b) <= e, `${m ?? ''} ${a} is not within ${e} of ${b}`);
test('every state has every field, and clear is the viewer as it is', () => {
  assert.deepEqual(Object.keys(W.STATES), W.NAMES);
  for (const n of W.NAMES) for (const f of W.FIELDS) assert.equal(typeof W.STATES[n][f], 'number', `${n}.${f}`);
  const c = W.STATES.clear; assert.deepEqual([c.near, c.far, c.len, c.cu0, c.cu1, c.cug, c.cua, c.sun, c.shadow], [0.00012, 0.95, 60000, 0.6, 0.86, 0.15, 0.8, 1, 1]);
  for (const f of ['cover', 'shade', 'fill', 'env', 'fog', 'wet', 'white', 'rain', 'snow', 'top', 'disc']) assert.equal(c[f], 0, f);
});
test('clear gives today\'s light at every sun height', () => {
  for (let el = -20; el <= 75; el += 0.5) {
    const l = W.light(W.STATES.clear, el), s = W.smooth;
    near(l.key, 3.5 * s(-1.5, 10, el) + 0.3 * (1 - s(-8, -1.5, el)), 1e-12); assert.equal(l.env, 0.34);
    if (el >= 1.5 || el <= -9) near(l.hemi, 0.32 + 0.38 * (1 - s(-5, 8, el)) + 0.4 * (1 - s(-8, 0, el)), 1e-12); // between them the blue hour
  }
});
test('every change starts at the old state, ends at the new one, and stays between them', () => {
  for (const a of W.NAMES) for (const b of W.NAMES) {
    const A = W.STATES[a], B = W.STATES[b];
    const s0 = W.between(A, B, 0), s1 = W.between(A, B, 1);
    for (const f of W.FIELDS) { if (!/^(z|h)[rgb]$|^(wet|white|slant|tex|low)$/.test(f)) near(s0[f], A[f], 1e-12, `${a}>${b} ${f} start`); near(s1[f], B[f], 1e-12, `${a}>${b} ${f} end`); }
    let was = null;
    for (let k = 0; k <= 1.0001; k += 0.005) {
      const s = W.between(A, B, Math.min(1, k));
      assert.ok(!(s.sun > 1e-9 && s.top > 1e-9), `${a}>${b} at ${k}: two key lights`);
      for (const f of W.FIELDS) { const lo = Math.min(A[f], B[f]), hi = Math.max(A[f], B[f]); if (!/^(sun|top)$/.test(f)) assert.ok(s[f] >= lo - 1e-9 && s[f] <= hi + 1e-9, `${a}>${b} ${f} leaves its range`); }
      if (was) { const l = W.light(s, 41.5).hemi, m = W.light(was, 41.5).hemi; near(l, m, 0.03, `${a}>${b} the light jumps at ${k}`); }
      was = s;
    }
  }
});
test('rain comes last and stops first', () => {
  assert.equal(W.between(W.STATES.clear, W.STATES.rain, 0.5).rain, 0);
  assert.ok(W.between(W.STATES.clear, W.STATES.rain, 0.5).cover > 0.7);
  assert.equal(W.between(W.STATES.rain, W.STATES.clear, 0.36).rain, 0);
  assert.ok(W.between(W.STATES.rain, W.STATES.clear, 0.36).cover > 0.75);
});
test('the front crosses the sky from upwind', () => {
  for (const c of [0.2, 0.4, 0.6, 0.8]) assert.ok(W.front(c, 0) >= W.front(c, 0.5) && W.front(c, 0.5) >= W.front(c, 1));
  assert.deepEqual([W.front(0, 0), W.front(1, 1), W.front(1, 0)], [0, 1, 1]);
  near(W.DOWNWIND[0], 0.940, 0.001); near(W.DOWNWIND[1], 0.342, 0.001);
});
test('ground: wet in 8 s, dry in 90; snow lies a minute, then melts; rain washes it off', () => {
  const run = (g, s, t) => { for (let i = 0; i < t * 20; i++) W.stepGround(g, s, 0.05); return g; }, S = W.STATES;
  let g = run({ wet: 0, white: 0, lie: 0, air: 0 }, S.rain, 8.1); near(g.wet, 1, 1e-9); run(g, S.clear, 45); near(g.wet, 0.5, 0.01); run(g, S.clear, 46); assert.equal(g.wet, 0);
  g = run({ wet: 0, white: 0, lie: 0, air: 0 }, S.snow, 21); near(g.white, 1, 1e-9); assert.equal(g.wet, 0);
  run(g, S.clear, 59); near(g.white, 1, 1e-9); run(g, S.clear, 31); near(g.white, 0.5, 0.03); assert.ok(g.wet > 0.7, 'melts wet'); assert.equal(g.air, 0, 'but leaves no clouds, mist or rainbow'); run(g, S.clear, 150); assert.deepEqual([g.wet, g.white], [0, 0]);
  g = run({ wet: 0, white: 1, lie: 60, air: 0 }, S.rain, 12.2); assert.equal(g.white, 0);
});
test('the layer is the integral of its density', () => {
  const L = { d: 0.012, y: 95, h: 40 };
  for (const [a, b, d] of [[128, 127, 100], [250.7, 75, 1100], [330, 145, 500], [128, 400, 19000], [60, 60, 300]]) {
    let sum = 0; const n = 20000; for (let i = 0; i < n; i++) sum += Math.exp(-(a + (b - a) * (i + 0.5) / n - L.y) / L.h);
    near(W.layerDepth(a, b, d, L) / (L.d * sum / n * d), 1, 1e-4);
  }
});
test('fog grows out of the mist that rain leaves: the layer rises, nothing is swapped', () => {
  // the share of a view at 300 m and 1 km that the layer hides, for a walker and from the arrival view, while the change runs
  const hidden = (s, y, d) => 1 - Math.exp(-W.layerDepth(y, 118, d, W.layerOf(s, 0.9)));
  for (const [a, b] of [['rain', 'fog'], ['clear', 'fog'], ['fog', 'clear'], ['fog', 'rain']]) for (const [y, d] of [[128, 300], [128, 1000], [250.7, 1000]]) {
    let was = null; for (let k = 0; k <= 1.0001; k += 0.004) { const v = hidden(W.between(W.STATES[a], W.STATES[b], Math.min(1, k)), y, d); if (was !== null) near(v, was, 0.03, `${a}>${b} at ${k.toFixed(3)}, ${d} m`); was = v; }
  }
  assert.deepEqual(W.layerOf(W.STATES.fog, 0), { d: W.STATES.fog.fog, y: W.FOG_Y, h: W.FOG_H }); assert.deepEqual(W.layerOf(W.STATES.clear, 1), { d: W.MIST.d, y: W.MIST.y, h: W.MIST.h });
  for (const [n, air] of [['fog', 0], ['clear', 1]]) assert.equal(W.layerOf(W.STATES[n], air, 40).y, W.layerOf(W.STATES[n], air).y - 55, 'as high over a town on lower land');
});
test('the sky light tells one closed sky from another, and from an open one', () => {
  const sky = n => { const s = W.STATES[n]; return W.skyOf({ cover: s.cover, white: s.white, zen: [s.zr, s.zg, s.zb], hor: [s.hr, s.hg, s.hb] }); }, far = (a, b) => Math.max(...a.map((v, i) => Math.abs(v - b[i])));
  for (const a of W.NAMES) for (const b of W.NAMES) if (a !== b && W.STATES[a].cover) assert.ok(far(sky(a), sky(b)) > 0.01, `${a} and ${b} would share one sky light`);
  assert.deepEqual([sky('clear'), sky('cloudy')], [[0, 0, 0], [0, 0, 0]], 'fair-weather clouds do not dim the sky light');
});
test('the far haze follows the cloud that is drawn', () => {
  const s = W.STATES.cloudy; assert.equal(W.hazeBlue(s), W.hazeBlue(s, s.cover)); assert.ok(W.hazeBlue(s, 1) < W.hazeBlue(s, 0));
});
test('a map seen from above is wide for an eye in the air, and does not flip at the border', () => {
  let m = 240; const at = up => (m = W.mapSize(up, m, 240, 960)); assert.deepEqual([3, 150, 255, 270, 220, 205, 190, 230].map(at), [240, 240, 240, 960, 960, 960, 240, 240]);
});
test('a drop keeps its place in the world while the eye moves', () => {
  const box = W.RAIN.box, gone = [1.7, -93.2, 0.4], seed = [0.13, 0.77, 0.42];
  const at = eye => W.dropAt(seed, W.shiftOf(gone, eye, box), eye, box);
  const a = at([-168, 120, 78]);
  for (const eye of [[-167, 120.3, 78.5], [-150, 121, 90], [300, 80, -900]]) at(eye).forEach((v, i) => { const m = (v - a[i]) / box[i]; near(m, Math.round(m), 1e-9); near(v, eye[i], box[i] / 2 + 1e-9); });
});
test('strikes: seeded, 7 to 30 s apart, at most two pulses, never faster than three a second', () => {
  const a = W.storm(7), b = W.storm(7); a.upTo(4000); b.upTo(4000); assert.deepEqual(a.list, b.list); assert.ok(a.list[0].at >= 5);
  const gaps = a.list.slice(1).map((s, i) => s.at - a.list[i].at); assert.ok(Math.min(...gaps) >= 7 && Math.max(...gaps) <= 30.001); near(gaps.reduce((x, y) => x + y) / gaps.length, 14, 1.2);
  let rises = [], was = 0, up = false; for (let t = 0; t < 600; t += 1 / 60) { const l = a.at(t).light; assert.ok(l <= 1); if (l > was + 0.02 && !up) { rises.push(t); up = true; } if (l < was) up = false; was = l; }
  for (let i = 3; i < rises.length; i++) assert.ok(rises[i] - rises[i - 3] > 1);
});
test('nothing is drawn for ever', () => {
  const o = { falls: true, clouds: true, ground: true, rests: false, lite: false, owner: null };
  assert.equal(W.drawRate(o), 30); assert.equal(W.drawRate({ ...o, lite: true }), 15); assert.equal(W.drawRate({ ...o, rests: true }), 2); assert.equal(W.drawRate({ ...o, owner: 'film' }), 30);
  assert.equal(W.drawRate({ ...o, rests: true, ground: false }), 0);
});
test('clouds are drawn as often as one can tell: a closed sheet drifts by under a step of the screen a second', () => {
  assert.deepEqual(W.NAMES.filter(n => W.closedSheet(W.STATES[n])).sort(), ['fog', 'overcast', 'rain', 'snow'], 'not the storm: its underside is torn, and fast');
  assert.equal(W.closedSheet({ ...W.STATES.overcast, cover: 0.9 }), false, 'its edge is in the sky');
  const o = { falls: false, clouds: true, sheet: false, ground: false, rests: false, lite: false, owner: null };
  assert.equal(W.drawRate(o), 4); assert.equal(W.drawRate({ ...o, lite: true }), 4); assert.equal(W.drawRate({ ...o, sheet: true }), 1); assert.equal(W.drawRate({ ...o, sheet: true, lite: true }), 1);
  assert.equal(W.drawRate({ ...o, sheet: true, ground: true }), 2, 'a wet ground dries under it'); assert.equal(W.drawRate({ ...o, sheet: true, rests: true }), 0);
  assert.equal(W.drawRate({ ...o, sheet: true, owner: 'film' }), 8, 'the film keeps its own'); assert.equal(W.drawRate({ ...o, falls: true, sheet: true }), 30);
  assert.equal(W.drawRate({ ...o, pulses: true }), 8); assert.equal(W.drawRate({ ...o, sheet: true, pulses: true }), 8); assert.equal(W.drawRate({ ...o, sheet: true, pulses: true, lite: true }), 4);
  assert.equal(W.drawRate({ ...o, clouds: false, pulses: true }), 0, 'under a clear sky they ask for nothing'); assert.equal(W.drawRate({ ...o, pulses: true, rests: true }), 0);
});
test('rainbow: a low sun after rain, none at night, at noon in June or in falling rain', () => {
  const S = W.STATES; assert.ok(W.bowOf(S.clear, 1, 9.3) > 0.9); assert.equal(W.bowOf(S.clear, 1, 60), 0); assert.equal(W.bowOf(S.clear, 1, -3), 0); assert.equal(W.bowOf(S.rain, 1, 9.3), 0); assert.equal(W.bowOf(S.clear, 0, 9.3), 0);
});
test('at sunset the grey sky fades with the light on the ground: it does not go out', () => {
  for (let el = 4; el > -4; el -= 0.25) assert.ok(W.daylight(el - 1) > 0.7 * W.daylight(el), `from ${el} degrees: ${W.daylight(el)} to ${W.daylight(el - 1)}`);
  assert.equal(W.daylight(-10), 0); near(W.daylight(41.5), 1, 1e-12);
});
test('a fold of the lawn that shows its back is lit as the lawn: no black line in the grass, and no other surface changes', async () => {
  const { SURFACE_MAIN } = await import('../viewer/weather-glsl.js'), line = SURFACE_MAIN.split('\n').find(l => l.includes('normal = - normal'));
  const [, mark] = line.match(/wxMat\.w > ([\d.]+) &&/), lawns = Object.keys(W.SURFACE).filter(k => W.SURFACE[k][3] > Number(mark)).sort();
  assert.deepEqual(lawns, ['grass', 'turf']); assert.ok(line.includes('nonPerturbedNormal = - nonPerturbedNormal'), 'snow and puddles mix the plain normal in again'); assert.ok(SURFACE_MAIN.indexOf(line) < SURFACE_MAIN.indexOf('if ( wxGround.x'), 'in every weather');
});
test('snow lies on no water', () => { assert.equal(W.SURFACE.water[3], 0); });
test('from below one sees the dark side of the snowy boughs, from above their snow', () => {
  assert.equal(W.boughSnow(1), 1); assert.ok(W.boughSnow(0) > 0.9, 'across the lawn they are white'); let last = 0;
  for (let up = -1; up <= 1; up += 0.05) { const b = W.boughSnow(up); assert.ok(b >= last && b <= 1); last = b; }
  assert.ok(W.boughSnow(-1) > 0.3 && W.boughSnow(-0.85) < 0.6, `from under the crown some of it between the needles: ${W.boughSnow(-1)}, ${W.boughSnow(-0.85)}`);
});

test('needles hold more snow than leaves, and hold it on top of the boughs', () => {
  const [n, c] = [W.SURFACE.needle, W.SURFACE.crown]; assert.equal(n.length, 4); assert.ok(n[3] > c[3], 'more white'); assert.ok(n[2] >= 1, 'on what looks up');
});
test('the shadows are drawn again as the leaves fall, at the last one, and as they come back', () => {
  const steps = list => list.map(W.shadeStep).reduce((n, v, i, a) => n + (i > 0 && v !== a[i - 1]), 0), way = Array.from({ length: 101 }, (_, i) => i / 100);
  assert.notEqual(W.shadeStep(0.99), W.shadeStep(1), 'the last leaf'); assert.notEqual(W.shadeStep(0.01), W.shadeStep(0), 'the first one back');
  assert.ok(steps(way) >= 3 && steps(way) <= 6, 'a few times on the way'); assert.equal(steps([...way].reverse()), steps(way));
  assert.equal(W.shadeStep(0.3), W.shadeStep(0.31), 'not at every frame');
});
test('the height map lies over an eye near the ground, whatever it looks at', () => {
  for (const [size, d] of [[240, 5], [240, 120], [240, 900], [128, 60]]) { const [x, z] = W.mapFocus({ x: 10, y: 2, z: -4 }, { x: 10 + d, y: 6, z: -4 }, size); assert.ok(Math.abs(x - 10) <= size / 2 - 40 && z === -4); }
  assert.deepEqual(W.mapFocus({ x: 0, y: 300, z: 0 }, { x: 400, y: 100, z: 5 }, 240), [400, 5]); // from the air: what is looked at
});
test('cloud and water in the air grey the haze: a far ridge is blue on a clear day, grey in rain and snow', () => {
  for (const [name, from, to] of [['clear', 1, 1], ['cloudy', 1, 1], ['overcast', 0.2, 0.5], ['storm', 0.05, 0.4], ['rain', 0, 0], ['snow', 0, 0]]) {
    const k = W.hazeBlue(W.STATES[name]); assert.ok(k >= from && k <= to, `${name}: ${k}`);
  }
});
test('light rain lies between an overcast sky and rain, heavy rain on the way to the storm but without its lightning', () => {
  const o = W.STATES.overcast, r = W.STATES.rain, light = W.stateAt('rain', 0.5), heavy = W.stateAt('rain', 1.5), storm = W.STATES.storm;
  assert.equal(W.stateAt('rain'), r); assert.equal(W.stateAt('fog', 0.5), W.STATES.fog); assert.equal(W.stateAt('storm', 0.5), storm);
  for (const f of ['rain', 'rainS', 'near', 'zr']) { assert.ok((light[f] - o[f]) * (light[f] - r[f]) < 0, `light ${f}`); assert.ok((heavy[f] - r[f]) * (heavy[f] - storm[f]) <= 0, `heavy ${f}`); }
  assert.deepEqual([light.wet, heavy.wet, light.slant, heavy.bolts, light.sun], [1, 1, r.slant, 0, 0]); assert.ok(heavy.rain > 1 && heavy.rain <= W.HEAVY);
  assert.deepEqual(Object.keys(light), W.FIELDS); for (const a of [0, 0.3, 0.9, 1.2, 1.5, 9]) for (const n of ['rain', 'snow']) for (const f of W.FIELDS) assert.ok(Number.isFinite(W.stateAt(n, a)[f]), `${n} ${a} ${f}`);
});
test('heavy snow hides more, and no more flakes are asked for than there are', () => {
  const s = W.STATES.snow, light = W.stateAt('snow', 0.5), heavy = W.stateAt('snow', 1.5);
  assert.ok(light.near < s.near && s.near < heavy.near && heavy.len < s.len && s.len < light.len); assert.deepEqual([light.white, heavy.white, heavy.snow], [1, 1, 1]); assert.ok(light.snow < 1);
});

test('one key light at every hour: the sun, then the light of the night, turned from one to the other while it is dark', () => {
  const at = el => { const e = el * Math.PI / 180; return [Math.cos(e) * -0.8, Math.sin(e), Math.cos(e) * 0.6]; };
  for (const name of W.NAMES) {
    const s = W.STATES[name], top = s.top > 0; let was = null;
    for (let el = 12; el > -20; el -= 0.05) {
      const k = W.light(s, el).key, d = W.keyDirection(at(el), el, top), n = Math.hypot(...d); near(n, 1, 1e-9); assert.ok(k >= 0);
      // what it gives to the ground and to walls on four sides
      const lit = [[0, 1, 0], [1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1]].map(f => k * Math.max(0, d[0] * f[0] + d[1] * f[1] + d[2] * f[2]));
      if (was) lit.forEach((v, i) => near(v, was[i], 0.03, `${name} at ${el.toFixed(2)} degrees, face ${i}`)); was = lit;
    }
    assert.ok(W.light(s, -12).key > 0.05 && W.light(s, -12).key <= 0.3, `${name}: shapes stay readable at night`);
  }
  assert.deepEqual(W.keyDirection(at(30), 30, false).map(v => +v.toFixed(6)), at(30).map(v => +v.toFixed(6))); assert.ok(W.keyDirection(at(30), 30, true)[1] > 0.95); assert.ok(W.keyDirection(at(-9), -9, false)[1] > 0.5);
});

test('the light on the ground only falls from sunset into the night: no dark gap after the sun has gone', () => {
  const of = (name, el) => { const L = W.light(W.STATES[name], el); return L.hemi + L.key; };
  for (const name of ['clear', 'cloudy']) for (let el = -4; el > -14; el -= 0.5) assert.ok(of(name, el - 0.5) <= of(name, el) + 1e-9, `${name} at ${el - 0.5}`);
  for (const name of W.NAMES) assert.ok(of(name, -12) < 1.06 * of(name, -4), `${name}: the night is no lighter than the dusk`);
  assert.ok(of('clear', -4) > 1.4 * of('clear', -12), 'the blue hour is clearly lighter than the night');
  assert.ok(of('storm', -4) < of('clear', -4), 'and darker under cloud');
});

test('a low sun and a storm leave the ground its light from above, and it only falls from there into the night', () => {
  const day = el => W.smooth(-5, 8, el), ground = el => { const L = W.light(W.STATES.clear, el); return L.hemi * L.up * (0.153 + 0.694 * day(el)); }; // look.js: the sky's color goes from the night's to the day's
  for (let el = 5; el > -12; el -= 0.5) assert.ok(ground(el - 0.5) <= ground(el) + 1e-9, `${el - 0.5}`);
  assert.ok(W.light(W.STATES.clear, 3).up > 3); assert.ok(W.light(W.STATES.storm, 20).up > 3); for (const el of [41.5, 60, -8]) assert.equal(W.light(W.STATES.clear, el).up, 1, `${el}: as it was`);
});
test('dark clouds bring the evening on sooner', () => {
  const S = W.STATES; assert.equal(W.duskAt(S.clear, 3), 3); assert.ok(W.duskAt(S.storm, 6) < 1); assert.ok(W.duskAt(S.storm, 3) < W.duskAt(S.rain, 3) && W.duskAt(S.rain, 3) < W.duskAt(S.overcast, 3)); assert.ok(W.duskAt(S.storm, 20) > 10, 'at noon the lamps stay off');
});

test('the trees move in a storm and in the film, and stand still in all other weather', () => {
  for (const [name, s] of Object.entries(W.STATES)) {
    assert.equal(W.treeWind(s.sway, true), s.sway, `${name}, in the film`);
    assert.equal(W.treeWind(s.sway, false), name === 'storm' ? s.sway : 0, name);
  }
});
test('the wind goes round the shorter side, and north is no jump', () => {
  near(W.veer(350, 20, 0.5), 365, 1e-9); near(W.veer(20, 350, 0.5), 5, 1e-9); near(W.veer(290, 290, 0.3), 290, 1e-9); assert.deepEqual(W.veer(10, 200, 0), 10);
  const [x, z] = W.downwind(0); near(x, 0, 1e-9); near(z, 1, 1e-9); // from the north it blows south: +z in the viewer
});
test('gusts swell to what the report names and fall off no further than a third under the mean', () => {
  let lo = Infinity, hi = 0, sum = 0, n = 0, was = W.windAt(0, 4, 10).speed;
  for (let t = 0; t < 600; t += 0.05) { const { speed, turn } = W.windAt(t, 4, 10); lo = Math.min(lo, speed); hi = Math.max(hi, speed); sum += speed; n++; assert.ok(Math.abs(speed - was) < 0.25, 'a gust comes on, it does not jump'); was = speed; assert.ok(Math.abs(turn) <= 11); }
  assert.ok(lo > 2.6 && hi > 8.5 && hi <= 10, `${lo} to ${hi}`); assert.ok(sum / n > 3.6 && sum / n < 5.5, `${sum / n}`); assert.equal(W.windAt(5, 0, 0).speed, 0);
});

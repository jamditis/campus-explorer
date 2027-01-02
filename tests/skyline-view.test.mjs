import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { register } from 'node:module';
import { AIR, airPower, smooth, melt, litAt, WINDOWS, windowPixels, mixFor, pane, LIT_PANE, litPane, mastWidth, mirrored, MIRROR, aureole, sunUp, gather, lampSize, lampGain, redGain, pulse, GROUND, aloft, grounded } from '../viewer/skyline-math.js';
import { HAZE_CUT, HAZE_AT, towerFog } from '../viewer/skyline-glsl.js';
import { transmittance, transmittanceRgb, HAZE_RGB, HAZE_END } from '../viewer/haze-math.js';
import { STATES } from '../viewer/weather-math.js';

const near = (a, b, tol) => assert.ok(Math.abs(a - b) <= tol, `${a} is not within ${tol} of ${b}`);

test('a tower\'s top stands clearer in the haze than its foot, without a step', () => {
  assert.equal(airPower(-20), AIR.foot);
  assert.equal(airPower(900), AIR.top);
  for (let h = 0; h < 400; h += 5) assert.ok(airPower(h + 5) <= airPower(h) && airPower(h) - airPower(h + 5) < 0.02);
  // over the 21.8 km to the Empire State Building on a clear day: half of its light comes through at the top, a little
  // over a third at the foot, and of blue less than of red
  const { near: density, far: amount, len: far } = STATES.clear, W = [0.2126, 0.7152, 0.0722];
  const base = transmittanceRgb(21800, { density, amount, far }, HAZE_RGB).map(t => t / (1 - smooth(...HAZE_END, 21800)));
  const through = p => base.reduce((s, t, i) => s + W[i] * t ** p, 0);
  near(through(AIR.top), 0.51, 0.03); near(through(AIR.foot), 0.39, 0.03);
  assert.ok(base[2] ** AIR.top < 0.7 * base[0] ** AIR.top);
});

test('in rain and snow the city is gone, in dry weather it stands', () => {
  const through = s => transmittance(20000, { density: s.near, amount: s.far, far: s.len });
  for (const k of ['rain', 'snow']) assert.ok(melt(through(STATES[k])) < 0.03, k);
  for (const k of ['clear', 'cloudy', 'overcast', 'storm']) assert.equal(melt(through(STATES[k])), 1, k);
  assert.equal(melt((STATES.clear.far * Math.exp(-25000 / STATES.clear.len)) ** AIR.foot), 1, 'the farthest towers on a clear day');
});

test('the towers take the haze of every other surface, without its end and with a power by height', () => {
  const chunk = `#ifdef USE_FOG
    vec3 fogT = max( a, b * ( 1.0 - smoothstep( 21000.0, 29000.0, fogDist ) ) );
    vec3 fogW = d; vec3 fogTint = e; gl_FragColor.rgb = mix( c, gl_FragColor.rgb, fogT );
  #endif`;
  const mine = towerFog(chunk);
  assert.ok(!HAZE_CUT.test(mine) && !mine.includes('21000'));
  assert.ok(mine.indexOf('pow( fogT') < mine.indexOf(HAZE_AT) && mine.indexOf(HAZE_AT) < mine.indexOf('gl_FragColor.a *='));
  assert.throws(() => towerFog(chunk.replace('21000.0, 29000.0', 'near, far')), /changed/);
  assert.throws(() => towerFog(chunk.replace('vec3 fogTint', 'vec3 tint')), /changed/);
});

test('offices are lit through the working evening, homes until people sleep, and the hours join up at midnight', () => {
  const [office, home, hotel] = litAt(19);
  assert.ok(office > 0.9 && home > 0.9 && hotel > 0.9);
  assert.ok(litAt(3)[1] < 0.25 && litAt(3)[0] > litAt(3)[1], 'at three, offices and few homes');
  assert.ok(litAt(22)[1] > litAt(22)[0], 'at ten, homes more than offices');
  for (let k = 0; k < 3; k++) {
    near(litAt(0)[k], litAt(23.999)[k], 0.01);
    for (let h = 0; h < 24; h += 0.25) assert.ok(Math.abs(litAt(h + 0.25)[k] - litAt(h)[k]) < 0.16 && litAt(h)[k] <= 1 && litAt(h)[k] > 0);
  }
  assert.deepEqual(litAt(-1), litAt(23));
});

const { data, mean } = windowPixels(), px = WINDOWS.px;
const at = (x, y, c) => data[(y * px + x) * 4 + c];

test('the pictures hold the shares of lit windows they say, the second one with all of the first', () => {
  const shares = [...WINDOWS.office, ...WINDOWS.home];
  for (let c = 0; c < 4; c++) {
    let on = 0, sum = 0;
    for (let i = c; i < data.length; i += 4) { on += data[i] > 0; sum += data[i]; }
    near(on / px / px, shares[c], 0.001);
    near(sum / px / px / 255, shares[c] * mean[c < 2 ? 'office' : 'home'], 0.03); // the texture's mean, seen from afar
  }
  for (let i = 0; i < data.length; i += 4) {
    if (data[i]) assert.equal(data[i + 1], data[i]);
    if (data[i + 2]) assert.equal(data[i + 3], data[i + 2]);
  }
});

test('offices light long runs of a floor, homes a flat here and there', () => {
  const run = c => { // mean length of a lit run along a floor
    let runs = 0, on = 0;
    for (let y = 0; y < px; y++) for (let x = 0; x < px; x++) if (at(x, y, c)) { on++; if (!at((x + 1) % px, y, c)) runs++; }
    return on / Math.max(runs, 1);
  };
  assert.ok(run(0) > 12, `offices ${run(0)}`);
  assert.ok(run(2) > 1.5 && run(2) < 4, `homes ${run(2)}`);
  // a tower's thirds differ even where a pixel spans a few floors: the picture's smaller levels keep some life
  const blocks = [];
  for (let y = 0; y < px; y += 8) for (let x = 0; x < px; x += 16) { let s = 0; for (let j = 0; j < 8; j++) for (let i = 0; i < 16; i++) s += at(x + i, y + j, 0); blocks.push(s / 128 / 255); }
  const m = blocks.reduce((s, b) => s + b, 0) / blocks.length, sd = Math.sqrt(blocks.reduce((s, b) => s + (b - m) ** 2, 0) / blocks.length);
  assert.ok(sd / m > 0.25 && sd / m < 0.9, `spread ${sd / m}`);
});

test('mixed pictures light any share, evenly', () => {
  for (const pair of [WINDOWS.office, WINDOWS.home]) {
    for (let s = 0; s <= 1; s += 0.05) {
      const [a, b, all] = mixFor(s, pair);
      near(a * pair[0] + b * pair[1] + all, s, 1e-9);
      assert.ok(a >= 0 && b >= 0 && all >= 0 && a + b + all <= 1 + 1e-9);
    }
  }
});

test('a wall\'s windows take the share of it that is glass', () => {
  for (let a = 0.05; a < 0.96; a += 0.05) { const [w, h] = pane(a); near(w * h, a, 0.01); assert.ok(w < 1 && h < 1); }
  assert.deepEqual(pane(0), [0, 0]);
  assert.ok(pane(0.92)[0] > 0.95, 'a glass wall has ribbons from corner to corner');
  assert.ok(pane(0.25)[0] < 0.65, 'a stone one has holes');
});

test('after dark the ceiling shines in the upper half of a pane', () => {
  for (let a = 0.05; a < 0.96; a += 0.05) {
    const [w, h] = pane(a), [lw, lh] = litPane(a);
    assert.ok(lw < w && lh <= h && lh <= LIT_PANE.tall && lw * lh > 0.4 * w * h, `share ${a}`);
  }
  assert.ok(0.5 + LIT_PANE.lift + LIT_PANE.tall / 2 < 0.99, 'it does not reach the floor above');
});

test('a mast never falls between two pixels: it is drawn wider and as much paler', () => {
  assert.deepEqual(mastWidth(4, 6), { half: 4, alpha: 1 });
  const m = mastWidth(0.5, 16);
  assert.ok(m.half > 0.4 * 16 && Math.abs(m.half * m.alpha - 0.5) < 1e-9);
});

test('a west face blazes for the campus when the sun goes down behind it, and only then', () => {
  const dir = (bearing, el) => { const b = bearing * Math.PI / 180, e = el * Math.PI / 180; return [Math.sin(b) * Math.cos(e), Math.sin(e), -Math.cos(b) * Math.cos(e)]; };
  const west = dir(299, 0), campus = dir(304, -0.5); // Manhattan's avenues front, and the way from there to the campus
  assert.ok(mirrored(west, dir(299, 1.5), campus) > 0.3, 'mid June, before sunset');
  assert.ok(mirrored(west, dir(299, 25), campus) < 1e-6, 'the sun still high: the glint falls on the ground');
  assert.ok(mirrored(west, dir(245, 2), campus) < 1e-6, 'December: it goes south of the campus');
  assert.ok(mirrored(west, dir(299, 1.5), campus) > mirrored(west, dir(299 + 3 * MIRROR * 57, 1.5), campus));
  assert.equal(sunUp(-1), 0); assert.equal(sunUp(1), 1);
  // an autumn evening: no disc in the glass of the west faces, but the bright sky round the low sun is
  const autumn = dir(251, 5), north = dir(29, 0);
  assert.ok(mirrored(west, autumn, campus) < 1e-6);
  assert.ok(aureole(west, autumn, campus) > 0.03 && aureole(west, autumn, campus) < 0.1);
  assert.ok(aureole(north, autumn, campus) < 0.01, 'a north face does not see it');
  assert.equal(aureole(west, dir(251, 40), campus), 0, 'nor does any with the sun high');
});

test('a wide view gathers less of a small light: it is drawn a little brighter there', () => {
  const zoom = fov => 1 / Math.tan(fov / 2 * Math.PI / 180);
  assert.ok(gather(zoom(68)) > 1.4 && gather(zoom(50)) > 1.3);
  assert.equal(gather(zoom(9)), 1); assert.equal(gather(zoom(2.8)), 1);
});

test('lamps shrink with distance within bounds, and the red lights breathe without going out', () => {
  assert.equal(lampSize(12000), 1);
  assert.ok(lampSize(4000) > 1.2 && lampSize(4000) < 1.5 && lampSize(30000) >= 0.6);
  assert.ok(lampSize(300) > 1.5 * lampSize(2000) && lampSize(50) <= 2.6, 'the town round the campus has its own near by');
  const v = []; for (let t = 0; t < 2.5; t += 0.05) v.push(pulse(t, 0.3));
  near(Math.max(...v), 1, 0.01); near(Math.min(...v), 0.35, 0.01); near(pulse(0.7), pulse(3.2), 1e-9);
});

test('in a wide view the crowd of lamps at the towers\' feet fades, a single lamp on the plain stays, and only the highest red lights show', () => {
  const zoom = deg => 1 / Math.tan(deg * Math.PI / 360);
  assert.equal(lampGain(17000, zoom(2.776)), 1); // the long lens of the night photograph
  for (const [deg, most] of [[9, 0.35], [20, 0.12], [50, 0.03], [68, 0.03]]) assert.ok(lampGain(17000, zoom(deg)) < most, `${deg} degrees`);
  assert.ok(lampGain(6000, zoom(50)) > 0.3 && lampGain(6000, zoom(9)) === 1);
  for (let d = 500; d < 16000; d += 500) assert.ok(lampGain(d + 500, 2) <= lampGain(d, 2));
  assert.ok(lampGain(500, zoom(50)) === 1, 'a street lamp close by has a pixel of its own in every view');
  near(redGain(1, zoom(50)) / redGain(0.5, zoom(50)), 2 ** (1 + 2.6 / 0.3574 - 2.6), 1);
  assert.equal(redGain(0.5, zoom(9)), 0.5); // through a long lens every one shows
  assert.ok(redGain(0.5, zoom(50)) < 0.01 && redGain(1, zoom(50)) > 0.3);
});

test('a tower past the end of the model\'s ground stands on the horizon from the campus and goes before it hangs in the air', () => {
  const whole = (x, y, high) => grounded(x, y, high) > 0.9, gone = (x, y, high) => grounded(x, y, high) === 0;
  const empire = [17905, -12305], brooklyn = [18220, -18748], narrows = [13535, -27855], orange = [-6600, -23000], past = [-44000, 0];
  for (const high of [130, 600, 2400]) assert.ok(grounded(...empire, high) === 1 && aloft(...empire, high) === 0, 'ground under it');
  for (const at of [brooklyn, narrows, orange]) assert.equal(grounded(...at, 2600), 1, 'the net of heights lies under it');
  assert.ok(whole(...past, 165) && gone(...past, 800), '12 km past the end of the net');
  for (let high = 100; high < 2400; high += 10) { const step = grounded(...past, high) - grounded(...past, high + 10); assert.ok(step >= 0 && step < 0.12); }
});

test('the end of the ground is where the net of heights ends', () => {
  const { xs, zs } = JSON.parse(readFileSync(new URL('../viewer/horizon.json', import.meta.url), 'utf8'));
  assert.deepEqual([-xs[0], xs.at(-1), zs.at(-1), -zs[0]], [GROUND.west, GROUND.east, GROUND.south, GROUND.north]);
});

test('the country west and north of the campus has lamps, fewer the farther out, and the phone\'s file some of them', async () => {
  const file = readFileSync(new URL('../models/main/plain.glb', import.meta.url)), gltf = JSON.parse(file.subarray(20, 20 + file.readUInt32LE(12)));
  const node = gltf.nodes.find(n => n.name === 'BD_plain_lamps_wide'), [prim] = gltf.meshes[node.mesh].primitives, { count, min, max } = gltf.accessors[prim.attributes.POSITION];
  assert.equal(prim.mode, 0); assert.ok(prim.attributes._LAMP !== undefined && count > 3000 && count < 6000, `${count} lamps`);
  const at = (v, k) => node.translation[k] + node.scale[k] * v[k]; assert.ok(at(min, 0) < -15000 && at(min, 2) < -15000 && at(max, 2) > 20000);
  for (const [v, k] of [[min, 0], [max, 0], [min, 2], [max, 2]]) assert.ok(at(v, k) > -GROUND.west && at(v, k) < GROUND.south, 'on the net');
});

test('the red lights pulse in a night view that is not turned away from the city', async () => {
  register('./three-hook.mjs', import.meta.url);
  const THREE = await import('three'), { createSkyline } = await import('../viewer/skyline.js'), sky = createSkyline({}, { through: {}, layer: '' }), camera = new THREE.PerspectiveCamera();
  const at = bearing => { const b = bearing * Math.PI / 180; camera.lookAt(Math.sin(b), 0, -Math.cos(b)); return sky.pulses(camera); };
  const night = city => sky.light({ sun: new THREE.Vector3(0, 1, 0), el: 40, color: new THREE.Color(), clear: 1, city, hour: 21 });
  night(0); assert.equal(at(124), false, 'by day they are off'); night(1);
  for (const b of [30, 75, 124, 180, 225]) assert.equal(at(b), true, `bearing ${b}: one stands within 50 degrees of the middle of the view`);
  for (const b of [260, 307, 350]) assert.equal(at(b), false, `bearing ${b}`);
});

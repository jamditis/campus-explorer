import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { CANOPY, FARCOVER, canopyUv, crownShare, crownNoise, NOISE_Q, LANDMARKS, towerTop, TOWER, FACADES, towerFace } from '../viewer/farview-math.js';

test('the canopy box is canopy.json\'s Blender box in the viewer frame', () => {
  const meta = JSON.parse(readFileSync(new URL('../viewer/canopy.json', import.meta.url)));
  const [x0, y0, x1, y1] = meta.box; // Blender x east, y north; rows run north to south
  assert.deepEqual(CANOPY.box, [x0, -y1, x1, -y0]);
  assert.deepEqual(meta.size, [(x1 - x0) / meta.cell, (y1 - y0) / meta.cell]);
});

test('the land cover box and mean are farcover.json\'s, in the viewer frame', () => {
  const meta = JSON.parse(readFileSync(new URL('../viewer/farcover.json', import.meta.url)));
  const [x0, y0, x1, y1] = meta.box;
  assert.deepEqual(FARCOVER.box, [x0, -y1, x1, -y0]);
  assert.deepEqual(meta.size, [(x1 - x0) / meta.cell, (y1 - y0) / meta.cell]);
  assert.equal(FARCOVER.mean.built, meta.mean.built);
});

test('map coordinates: row 0 is the north edge, outside is null', () => {
  assert.deepEqual(canopyUv(-10000, -10000), [0, 0]);
  assert.deepEqual(canopyUv(21980, 20000), [1, 1]);
  assert.equal(canopyUv(-10001, 0), null);
  const [u, v] = canopyUv(0, 0); // the campus origin
  assert.ok(Math.abs(u - 10000 / 31980) < 1e-12 && Math.abs(v - 10000 / 30000) < 1e-12);
});

test('the noise quantiles match the noise, and crowns over it cover the map\'s share near and far', () => {
  const v = [];
  for (let x = 3000; x < 9000; x += 7.3) for (let z = -4000; z < 2000; z += 7.9) v.push(crownNoise(x, z));
  const sorted = [...v].sort((a, b) => a - b);
  for (let k = 1; k < 20; k++) assert.ok(Math.abs(sorted[Math.round((k / 20) * (sorted.length - 1))] - NOISE_Q[k]) < 0.01, `quantile ${k * 5} %`);
  for (const cover of [0.05, 0.2, 0.5, 0.8, 0.95]) {
    const near = v.reduce((s, n) => s + crownShare(cover, n, 1), 0) / v.length;
    assert.ok(Math.abs(near - cover) < 0.02, `cover ${cover}: crowns ${near.toFixed(3)}`);
    assert.equal(crownShare(cover, 0.3, 0), cover, 'far: the share itself');
  }
});

test('a tower top is the highest skyline point along its bearing', () => {
  // three columns at bearings 120, 124.5 and 130 degrees, 17 km out
  const col = (deg, h) => { const r = deg * Math.PI / 180; return [17000 * Math.sin(r), h, -17000 * Math.cos(r)]; };
  const pos = new Float32Array([...col(120, 300), ...col(124.5, 0), ...col(124.5, 420), ...col(124.52, 380), ...col(130, 500)]);
  assert.deepEqual([...towerTop(pos, 124.5)].map(v => Math.round(v)), col(124.5, 420).map(v => Math.round(v)));
  assert.equal(towerTop(pos, 140), null);
  for (const l of LANDMARKS) assert.ok(l.name && l.lat > 40.7 && l.lat < 40.8 && l.lon > -74.1 && l.lon < -73.9);
});

test('a skyline tower shows two faces toward the campus, each over the share of the cell it covers', () => {
  const picked = FACADES.map(() => 0);
  let cells = 0;
  for (let cell = 700; cell < 1100; cell++) { // bearings 104 to 164 degrees: Newark to past Manhattan
    const at = f => towerFace((cell + f) * TOWER);
    const a = at(0.001), b = at(0.999);
    assert.equal(a.cell, cell); assert.equal(b.cell, cell);
    assert.ok(a.left && !b.left, 'left face first');
    for (const [p, f] of [[a, 0.001], [b, 0.999]]) {
      const bRad = (cell + f) * TOWER, toward = [-Math.sin(bRad), 0, Math.cos(bRad)], right = [Math.cos(bRad), 0, Math.sin(bRad)];
      const dot = (u, v) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2];
      assert.ok(Math.abs(Math.hypot(...p.normal) - 1) < 1e-9 && p.normal[1] === 0, 'level unit normal');
      assert.ok(dot(p.normal, toward) > 0.08, 'faces the campus'); // within 85 degrees (turn up to 40, face 45)
      assert.ok(p.left ? dot(p.normal, right) < 0 : dot(p.normal, right) > 0, 'the left face turns left');
    }
    // the split is where the left face's width seen from the campus ends: cos of each face's angle to the view
    const l = a.normal, r = b.normal, t = [-Math.sin(cell * TOWER), 0, Math.cos(cell * TOWER)];
    const wl = l[0] * t[0] + l[2] * t[2], wr = r[0] * t[0] + r[2] * t[2];
    assert.ok(Math.abs(a.split - wl / (wl + wr)) < 0.01);
    assert.ok(a.split > 0.05 && a.split < 0.95); // a face turned 85 degrees away still shows 8 %
    picked[a.facade]++; cells++;
  }
  FACADES.forEach((d, i) => {
    const want = d.upTo - (i ? FACADES[i - 1].upTo : 0);
    assert.ok(Math.abs(picked[i] / cells - want) < 0.08, `${d.name}: ${picked[i]} of ${cells}`);
  });
});

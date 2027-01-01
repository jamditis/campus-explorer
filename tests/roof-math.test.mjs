import test from 'node:test';
import assert from 'node:assert/strict';
import { TILE, tilePixels, tileNormals, slopes, flatRoofs } from '../viewer/roof-math.js';

const lin = v => (v /= 255, v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
/** Mean light of each column (axis 0) or row (axis 1) of the tile's picture. */
function profile(px, axis) {
  const { px: w, py: h } = TILE, out = new Float64Array(axis ? h : w);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) out[axis ? y : x] += lin(px[4 * (y * w + x) + 1]) / (axis ? w : h);
  return out;
}

test('a tile has the size measured on the roof of Cole Hall', () => {
  assert.ok(Math.abs(TILE.across - 0.21) < 0.004);
  assert.ok(Math.abs(TILE.course - 0.29) < 0.004);
  assert.ok(Math.abs(TILE.across / TILE.px - TILE.course / TILE.py) < 0.0003, 'square pixels');
});

test('the picture of a tile keeps the mid-grey mean that look.js expects of every texture', () => {
  const p = tilePixels(); let sum = 0;
  assert.equal(p.length, TILE.px * TILE.py * 4);
  for (let i = 0; i < p.length; i += 4) sum += 0.2126 * lin(p[i]) + 0.7152 * lin(p[i + 1]) + 0.0722 * lin(p[i + 2]);
  assert.ok(Math.abs(sum / (p.length / 4) * 2.7 - 1) < 0.02, `mean ${sum / (p.length / 4) * 2.7}`);
});

test('the body of a tile is evenly lit beside a dark pan, and its foot is a dark round edge, as the photographs show', () => {
  const p = tilePixels(), { px: w, py: h } = TILE, at = (x, y) => lin(p[4 * (Math.floor(y * h) * w + Math.floor(x * w)) + 1]) * 2.7;
  const across = profile(p, 0), mean = across.reduce((a, b) => a + b) / w, dark = across.filter(v => v < 0.7 * mean).length / w;
  assert.ok(dark > 0.2 && dark < 0.42, `the pan takes ${dark} of the width`);
  assert.ok(Math.max(...across) > 1.15 * mean && Math.min(...across) < 0.55 * mean);
  const body = [0.35, 0.45, 0.55, 0.65].flatMap(x => [0.25, 0.4, 0.55, 0.7].map(y => at(x, y)));
  assert.ok(Math.max(...body) < 1.25 * Math.min(...body), 'the body');
  const edge = x => { let best = 0; for (let i = 0; i < h; i++) if (at(x, (((i / h + 0.5) % 1) + 0.5 / h) % 1) < at(x, (((best / h + 0.5) % 1) + 0.5 / h) % 1)) best = i; return best / h - 0.5; }; // from the line where two courses meet
  assert.ok(at(0.5, (edge(0.5) + 1) % 1) < 0.45 * at(0.5, 0.45), 'the mouth of the barrel');
  assert.ok(edge(0.5) < edge(0.3) - 0.01 && edge(0.3) < edge(0.05) - 0.03, 'it stands highest in the middle');
});

test('the relief: a round barrel, steep at its flanks, level on its back, and it repeats without a seam', () => {
  const n = tileNormals(), { px: w, py: h } = TILE, at = (x, y) => [0, 1, 2].map(k => n[4 * (y * w + x) + k] / 127.5 - 1);
  let left = 0, right = 0, sum = 0;
  for (let x = 0; x < w; x++) { const [a] = at(x, h >> 1); sum += a; left = Math.min(left, a); right = Math.max(right, a); }
  assert.ok(left < -0.5 && right > 0.5, 'both flanks');
  assert.ok(Math.abs(sum / w) < 0.05, 'a tile leans to neither side');
  for (let i = 0; i < n.length; i += 4) { const l = Math.hypot(n[i] / 127.5 - 1, n[i + 1] / 127.5 - 1, n[i + 2] / 127.5 - 1); assert.ok(Math.abs(l - 1) < 0.02 && n[i + 2] > 127); }
});

/** Two triangles of a slope: the eave from (0, y0) to (len, y0) along `way` (degrees, 0 = the slope falls to the south), `deep` metres up at `pitch`. */
function slope(way, pitch, { y0 = 10, len = 20, deep = 8, at = [0, 0], jog = 0 } = {}) {
  const a = way * Math.PI / 180, p = pitch * Math.PI / 180, dn = [Math.sin(a), Math.cos(a)], al = [Math.cos(a), -Math.sin(a)];
  const P = (u, v) => [at[0] + al[0] * u - dn[0] * v * Math.cos(p), y0 + v * Math.sin(p) + (u && v ? jog : 0), at[1] + al[1] * u - dn[1] * v * Math.cos(p)];
  return [P(0, 0), P(len, 0), P(len, deep), P(0, 0), P(len, deep), P(0, deep)];
}
const flat = rows => Float32Array.from(rows.flat());
const uv = (r, i) => [r.at[3 * i], r.at[3 * i + 1]];

test('courses run along the eave and channels straight down, whatever way the slope looks', () => {
  for (const way of [0, 90, 180, 270, 14, 194, 104, -76]) {
    const pts = slope(way, 24), r = slopes(flat(pts), null);
    for (let i = 0; i < 6; i++) assert.equal(r.at[3 * i + 2], 1, `a slope of ${way}`);
    const [a, b, c, , , d] = pts.map((_, i) => uv(r, i));
    assert.ok(Math.abs(a[1] - b[1]) < 0.002, `${way}: the eave is one course`);
    assert.ok(Math.abs(d[1] - c[1]) < 0.002, `${way}: so is the ridge`);
    assert.ok(Math.abs(a[1] - d[1] - 8) < 0.005, `${way}: metres are measured on the slope, down is more: ${a[1] - d[1]}`);
    assert.ok(Math.abs(Math.abs(b[0] - a[0]) - 20) < 0.005 && Math.abs(a[0] - d[0]) < 0.002, `${way}: across`);
    assert.ok(Math.abs(a[1] / TILE.course - Math.round(a[1] / TILE.course)) < 0.01, `${way}: a whole tile ends at the eave`);
  }
});

test('a roof measured with noise keeps one pattern over each slope', () => {
  const near = slope(14, 24), next = slope(14.6, 23.4, { at: [Math.cos(0.244) * 20, -Math.sin(0.244) * 20] }), other = slope(104, 24.3, { at: [300, 40] });
  next[0] = next[3] = near[1]; next[5] = near[2]; // they share an edge
  const r = slopes(flat([...near, ...next, ...other]), null);
  const [b, c] = [uv(r, 1), uv(r, 2)], [b2, c2] = [uv(r, 6), uv(r, 11)];
  for (const [p, q] of [[b, b2], [c, c2]]) assert.ok(Math.hypot(p[0] - q[0], p[1] - q[1]) < 1e-4, 'the edge between two faces of a slope has one place in the pattern');
});

test('a corner that two slopes share is there for each of them, with that slope\'s own light', () => {
  // a hip: south slope and east slope over one ridge point, corners shared, as a smoothed mesh has it
  const xyz = flat([[0, 0, 10], [10, 0, 10], [10, 0, 0], [0, 4, 0]]), index = [0, 1, 3, 1, 2, 3];
  const r = slopes(xyz, index);
  assert.ok(r.from.length > 4 && r.index.length === 6);
  for (let i = 0; i < 6; i++) assert.equal(r.from[r.index[i]], index[i], 'every corner keeps its place');
  assert.equal(r.nrm.length, 3 * r.from.length);
  const [a, b] = [0, 3].map(k => r.index[k]);
  assert.ok(r.nrm[3 * a + 2] > 0.3 && Math.abs(r.nrm[3 * a]) < 0.05, 'the south slope looks south');
  assert.ok(r.nrm[3 * b] > 0.3 && Math.abs(r.nrm[3 * b + 2]) < 0.05, 'the east slope looks east');
});

test('a roof whose slopes share no corner stays as it is', () => {
  const r = slopes(flat(slope(0, 24)), [0, 1, 2, 3, 4, 5]);
  assert.equal(r.from, null); assert.equal(r.nrm, null);
});

test('small parts with a shape of their own and level roofs carry no drawn tiles', () => {
  const barrel = []; // a barrel tile modelled in six facets, 5 cm wide
  for (let k = 0; k < 6; k++) {
    const P = (j, z) => [0.08 * Math.cos(Math.PI * j / 6), 5 + 0.08 * Math.sin(Math.PI * j / 6), z];
    barrel.push(P(k, 0), P(k + 1, 0), P(k + 1, 0.4), P(k, 0), P(k + 1, 0.4), P(k, 0.4));
  }
  const level = [[0, 9, 0], [0, 9, 10], [10, 9, 10]], r = slopes(flat([...barrel, ...level]), null);
  for (let i = 0; i < barrel.length + 3; i++) assert.equal(r.at[3 * i + 2], 0);
  assert.ok(r.at.every(Number.isFinite));
});

test('a face with no area does no harm', () => {
  const r = slopes(flat([[0, 0, 0], [0, 0, 0], [1, 0, 0], ...slope(30, 40)]), null);
  assert.ok(r.at.every(Number.isFinite)); assert.equal(r.at[3 * 4 + 2], 1);
});

/** The porch roof of a theatre: quads between two radii round (cx, cz), from `a` to `b` degrees, falling outward (`out` 1) or inward (-1). */
function curved({ a = -18, b = 18, step = 1.5, inner = 64, outer = 70, rise = 1.4, out = 1, c = [40, -25] } = {}) {
  const P = (deg, r) => [c[0] + r * Math.sin(deg * Math.PI / 180), 10 + rise * (out > 0 ? outer - r : r - inner) / (outer - inner), c[1] + r * Math.cos(deg * Math.PI / 180)], pts = [];
  for (let d = a; d < b - 1e-9; d += step) pts.push(P(d, inner), P(d, outer), P(d + step, outer), P(d, inner), P(d + step, outer), P(d + step, inner));
  return pts;
}

test('on a curved roof the channels run down every part of it and the courses follow its eave', () => {
  for (const out of [1, -1]) {
    const pts = curved({ out }), r = slopes(flat(pts), null), low = out > 0 ? 70 : 64, slant = Math.hypot(6, 1.4);
    assert.equal(r.from, null, 'one slope');
    const at = new Map();
    pts.forEach(([x, , z], i) => {
      const radius = Math.hypot(x - 40, z + 25), bearing = Math.atan2(x - 40, z + 25), [u, v] = uv(r, i);
      assert.equal(r.at[3 * i + 2], 1);
      // the facets are flat, so a course may stand off its arc by the arrow of one facet: under a centimetre here
      assert.ok(Math.abs(v - (Math.abs(radius - low) < 1 ? 0 : -slant)) < 0.01, `a course keeps its distance from the eave: ${v}`);
      assert.ok(Math.abs(u - out * low * bearing) < 0.01, `along the eave in metres: ${u} at ${bearing}`);
      const key = bearing.toFixed(4); if (at.has(key)) assert.ok(Math.abs(at.get(key) - u) < 1e-3, 'a channel runs straight down'); at.set(key, u);
    });
  }
});

test('two slopes that meet at a slight angle keep straight courses: only a steady bend makes a curved roof', () => {
  const near = slope(14, 24), next = slope(17, 24, { at: [Math.cos(14 * Math.PI / 180) * 20, -Math.sin(14 * Math.PI / 180) * 20] });
  const r = slopes(flat([...near, ...next]), null), eave = i => { const [p, q] = [uv(r, i), uv(r, i + 1)]; return (q[1] - p[1]) / (q[0] - p[0]); };
  assert.ok(Math.abs(Math.abs(eave(6) - eave(0)) - Math.tan(3 * Math.PI / 180)) < 0.005, `the bend of the eaves shows in the courses: ${eave(0)}, ${eave(6)}`);
});

test('a tower turned a little against its hall keeps the direction of its own roof', () => {
  const hall = [0, 90, 180, 270].flatMap((w, i) => slope(14 + w, 20, { len: 30, deep: 10, at: [100 * i, 0] })), tower = [0, 90, 180, 270].flatMap((w, i) => slope(23 + w, 14, { len: 8, deep: 5, y0: 30, at: [100 * i, 200] }));
  const r = slopes(flat([...hall, ...tower]), null);
  for (let i = 0; i < 48; i += 6) assert.ok(Math.abs(uv(r, i)[1] - uv(r, i + 1)[1]) < 0.01, `${i < 24 ? 'the hall' : 'the tower'}: the eave is one course`);
});

test('the sheets of a flat roof lie along its longest edge, a slope is no flat roof, and each roof has one number of its own', () => {
  const turn = (x, z, a) => [x * Math.cos(a) + z * Math.sin(a), -x * Math.sin(a) + z * Math.cos(a)], xyz = [], index = [];
  const quad = (x, z, w, d, a, y = [9, 9, 9, 9]) => { // two triangles with corners of their own, as the tiles have them
    const at = [[0, 0], [0, d], [w, d], [w, 0]].map(([u, v], i) => { const [p, q] = turn(u, v, a); return [x + p, y[i], z + q]; });
    for (const i of [0, 1, 2, 0, 2, 3]) { index.push(xyz.length / 3); xyz.push(...at[i]); }
  };
  quad(0, 0, 20, 8, 30 * Math.PI / 180); quad(100, 40, 6, 15, 0); quad(200, 0, 10, 10, 0, [9, 12, 12, 9]);
  const { way, seed } = flatRoofs(new Float32Array(xyz), index), of = i => [...new Set(way.slice(6 * i, 6 * i + 6))];
  assert.deepEqual([of(0), of(1), of(2)], [[30], [90], [255]]);
  assert.equal(new Set(seed.slice(0, 6)).size, 1); assert.equal(new Set(seed.slice(6, 12)).size, 1); assert.notEqual(seed[0], seed[6]);
});

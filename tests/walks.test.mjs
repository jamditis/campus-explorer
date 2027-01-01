import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { kind, TopIndex } from '../tools/web-export/pave.mjs';
import { cutVolume, region } from '../tools/web-export/volume.mjs';
import { apron, CELL, closings, corners, DROP, faces, lawn, leftovers, ring, routes, seam, section, setStrip, sourceOf, stations, strips } from '../tools/web-export/walks.mjs';

const owner = (source, more = {}) => ({ key: source, source, cat: 'concrete', road: false, osm: false, brick: false, ...more });
const CORE = owner('core'), PLAZA = owner('plaza'), OSM = owner('osm', { osm: true }), ROAD = owner('road', { road: true, cat: 'asphalt' }), BRICK = owner('brick', { brick: true, cat: 'brick' });

// paving from boxes [x0, x1, y0, y1, z, owner], z a number or a function of x
const paved = boxes => {
  const p = new TopIndex();
  for (const [x0, x1, y0, y1, z, o] of boxes) {
    const h = typeof z === 'number' ? () => z : z, q = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(([x, y]) => [x, y, h(x)]);
    p.add(q[0], q[1], q[2], o);
    p.add(q[0], q[2], q[3], o);
  }
  return p;
};
// the strips along a route from (0, 0) to (30, 0)
const run = (boxes, line = [[0, 0.03], [30, 0.03]]) => {
  const p = paved(boxes), S = stations(line);
  return { p, ...strips(S, S.map(s => section(s, (x, y) => p.at(x, y)))) };
};
const area = r => Math.abs(r.reduce((s, [x, y], i) => { const [u, v] = r[(i + 1) % r.length]; return s + (x * v - u * y) / 2; }, 0));

test('two walks that stop short of each other, half a metre apart sideways, are joined edge to edge', () => {
  const { strips: s, p } = run([[0, 12, -1.5, 1.5, 10, PLAZA], [17, 30, -1, 2, 10.1, CORE]]);
  assert.equal(s.length, 1);
  assert.equal(s[0].why, 'gap');
  const r = region(ring(s[0]));
  for (let x = 12.1; x < 17; x += 0.2) assert.ok(r.within(x, 0.2), `open at ${x}`);
  // it starts and ends on the two walks, at their heights and sides
  for (const side of [s[0].lo, s[0].hi]) for (const [x, y, z] of [side[0], side.at(-1)]) {
    assert.ok(Math.abs(p.top(x, y < 0 ? y + 0.1 : y - 0.1) - z) < 0.01);
  }
});

test('an old walk left in the gap between two better ones, narrower than both, is rebuilt', () => {
  const { strips: s } = run([[0, 12, -1.5, 1.5, 10, PLAZA], [12, 17, -1.5, 0, 10, OSM], [17, 30, -1.5, 1.5, 10, CORE]]);
  assert.equal(s.length, 1);
  assert.equal(s[0].owner.osm, false);
});

test('walks that meet cleanly, and a walk whose own width changes, are left alone', () => {
  assert.equal(run([[0, 15, -1.5, 1.5, 10, PLAZA], [15, 30, -1.5, 1.5, 10, CORE]]).strips.length, 0);
  assert.equal(run([[0, 15, -1.5, 1.5, 10, CORE], [15, 30, -1.5, 2.5, 10, CORE]]).strips.length, 0);
});

test('a step between two sources becomes a ramp no steeper than a ramp may be', () => {
  const { strips: s } = run([[0, 15, -1.5, 1.5, 10, PLAZA], [15, 30, -1.5, 1.5, 10.2, CORE]]);
  assert.equal(s.length, 1);
  assert.equal(s[0].why, 'step');
  const [a, b] = [s[0].lo[0], s[0].lo.at(-1)];
  assert.ok(Math.abs(b[2] - a[2]) / Math.hypot(b[0] - a[0], b[1] - a[1]) <= 0.125);
});

test('a road between two walks is not bridged; each walk is carried to its edge', () => {
  const { strips: s } = run([[0, 10, -1.5, 1.5, 10, PLAZA], [11, 17, -4, 4, 9.85, ROAD], [18, 30, -1.5, 1.5, 10, CORE]]);
  assert.equal(s.length, 2);
  assert.ok(!s.some(({ lo }) => lo[0][0] < 14 && lo.at(-1)[0] > 14));
});

test("a drop, and a gap past a strip's reach, are listed, not bridged", () => {
  for (const [boxes, why] of [
    [[[0, 12, -1.5, 1.5, 10, PLAZA], [15, 30, -1.5, 1.5, 10 + DROP + 0.1, CORE]], /drop/],
    [[[0, 5, -1.5, 1.5, 10, PLAZA], [25, 30, -1.5, 1.5, 10, CORE]], /longer/],
  ]) {
    const { strips: s, left } = run(boxes);
    assert.equal(s.length, 0);
    assert.ok(left.some(l => why.test(l.why)), `${why}: ${left.map(l => l.why)}`);
  }
});

test('two rims with the route between them are one walk', () => {
  const { strips: s } = run([[0, 30, -2, -1.6, 10, OSM], [0, 30, 1.6, 2, 10, OSM]]);
  assert.equal(s.length, 1);
  assert.equal(s[0].why, 'rims');
  assert.ok(area(ring(s[0])) > 29 * 3.8);
});

test('the gap between a walk and the brick band along it closes; a walk at a plaza stops at its edge', () => {
  assert.equal(run([[0, 30, -1.5, 1, 10, CORE], [0, 30, 1.5, 1.8, 10, BRICK]]).strips[0].why, 'slit');
  const { strips: s } = run([[0, 12, -1.5, 1.5, 10, CORE], [14, 30, -6, 6, 10, { ...PLAZA, cat: 'pavers' }]]);
  assert.equal(s.length, 1);
  assert.ok(Math.max(...s[0].lo.map(p => p[0])) < 15.1);
});

test('a strip covers exactly what it takes out, faces up, and carries the brick edge of the walk it goes on from', () => {
  const { strips: s } = run([[0, 12, -1.5, 1.5, 10, PLAZA], [0, 12, 1.5, 1.8, 10, BRICK], [16, 30, -1.5, 1.8, 10, CORE]]);
  const f = faces(s[0]), outline = ring(s[0]);
  assert.ok(f.has(BRICK));
  let sum = 0;
  for (const tris of f.values()) for (const [a, b, c] of tris) {
    const n = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
    assert.ok(n > 0);
    sum += n / 2;
  }
  assert.ok(Math.abs(sum - area(outline)) < 1e-6);
  // paving under it is cut away to its outline
  const pts = { X: [0, 30, 30, 0], Y: [-5, -5, 5, 5], Z: [10, 10, 10, 10] };
  const { keep } = cutVolume(pts, [], [0, 1, 2, 0, 2, 3], region(outline));
  let left = 0;
  for (let t = 0; t < keep.length; t += 3) { const [a, b, c] = keep.slice(t, t + 3); left += Math.abs((pts.X[b] - pts.X[a]) * (pts.Y[c] - pts.Y[a]) - (pts.Y[b] - pts.Y[a]) * (pts.X[c] - pts.X[a])) / 2; }
  assert.ok(Math.abs(left + sum - 300) < 0.1, `${left} + ${sum}`);
});

test('a thin band of old walk is boxed as a leftover, a whole old walk is not', () => {
  const cells = new Set();
  for (let i = 0; i < 50; i++) for (let j = 0; j < 12; j++) cells.add(`${i},${j}`); // 10 x 2.4 m
  for (let i = 0; i < 50; i++) for (let j = 20; j < 22; j++) cells.add(`${i},${j}`); // 10 x 0.4 m
  const boxes = leftovers(cells).map(b => region(b));
  for (let i = 0; i < 50; i++) {
    assert.ok(boxes.some(b => b.within((i + 0.5) * CELL, 20.5 * CELL)));
    assert.ok(!boxes.some(b => b.within((i + 0.5) * CELL, 5.5 * CELL)));
  }
});

test('a small pad of old walk alone in the ground goes whole; one that other paving holds stays', () => {
  const box = (i0, i1, j0, j1) => { const s = new Set(); for (let i = i0; i < i1; i++) for (let j = j0; j < j1; j++) s.add(`${i},${j}`); return s; };
  const pad = box(0, 10, 0, 10);
  assert.equal(leftovers(pad).length, 1);
  assert.equal(leftovers(pad, pad, () => true).length, 0);
  assert.equal(leftovers(pad, pad, undefined, (i, j) => j === 5).length, 0); // the way to a door
  const band = box(0, 20, 0, 2);
  assert.equal(leftovers(band).length, 1);
  // a nick at the end of old walk that stays
  const walk = box(0, 60, 0, 10), nick = box(60, 62, 4, 6);
  assert.equal(leftovers(nick, new Set([...walk, ...nick])).length, 0);
});

test('brick the route only crosses gives a strip no edge, and a crowned end gives it a raised middle', () => {
  // a promenade's brick band across the route's end
  const cross = run([[0, 12, -1.5, 1.5, 10, PLAZA], [17, 17.6, -1.5, 1.5, 10, BRICK], [17.6, 30, -1.5, 1.5, 10, CORE]]);
  assert.ok(cross.strips.every(s => s.edge.every(e => e === null)));
  const crown = run([[0, 12, -1.5, -0.3, 10, PLAZA], [0, 12, -0.3, 0.3, 10.05, PLAZA], [0, 12, 0.3, 1.5, 10, PLAZA], [17, 30, -1.5, 1.5, 10, CORE]]);
  assert.equal(crown.strips.length, 1);
  const { mid } = crown.strips[0];
  assert.ok(Math.abs(mid[0][1] - 0.05) < 1e-6 && mid[0][0] === 0 && Math.abs(mid.at(-1)[1]) < 1e-6, `${mid}`);
  assert.equal([...faces(crown.strips[0]).values()].flat().every(([a, b, c]) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0), true);
});

test('routes leave streets, stairs and crossings out and carry on past a junction', () => {
  const nodes = [0, 0, 10, 0, 20, 0, 10, -10, 30, 0], edges = [[0, 1, 0, 0], [1, 2, 0, 0], [1, 3, 0, 0], [2, 4, 4, 0]];
  const lines = routes({ nodes, edges });
  assert.equal(lines.length, 3);
  assert.ok(lines.some(l => l[0][0] === 0 && l.at(-1)[0] === 20), JSON.stringify(lines));
  assert.ok(lines.some(l => l.at(-1)[0] === 30)); // a walk that ends at a street looks on to it
});

test('a walk whose own side jumps tapers along its narrower part, over all of the wider', () => {
  // two walks of one plan laid over each other: 2 m wide, then 1.5 m
  const { strips: s } = run([[0, 15, -1, 1, 10, CORE], [15, 30, -1, 0.5, 10, CORE]]);
  assert.deepEqual(s.map(x => x.why), ['jog']);
  const x = s[0].hi.map(p => p[0]);
  assert.ok(Math.min(...x) > 14.5 && Math.max(...x) > 16, `${x}`);
});

test('a walk that stops short of the side of another walk is joined to it', () => {
  // the route ends on the middle of a walk across it
  const { strips: s, p } = run([[0, 22, -1, 1, 10, CORE], [28.7, 31.3, -20, 20, 10, CORE]]);
  assert.deepEqual(s.map(x => x.why), ['gap']);
  for (const [x, y] of [s[0].lo.at(-1), s[0].hi.at(-1)]) assert.ok(p.top(x + 0.05, y) !== null);
});

test('corners gives the way round each corner of a junction, and none at a bend', () => {
  const paths = { nodes: [0, 0, 5, 0, 10, 0, 5, 5], edges: [[0, 1, 0], [1, 2, 0], [1, 3, 0]] };
  assert.equal(corners(paths).length, 3);
  assert.deepEqual(corners(paths)[0][0], [5, -0]);
  assert.equal(corners({ ...paths, edges: paths.edges.slice(0, 2) }).length, 0);
  assert.equal(corners({ ...paths, edges: [...paths.edges.slice(0, 2), [1, 3, 1]] }).length, 0); // a stair
});

test('a strip has a face down along its sides, turned outwards', () => {
  const s = run([[0, 12, -1.5, 1.5, 10, PLAZA], [17, 30, -1.5, 1.5, 10, CORE]]).strips[0], r = region(ring(s));
  const walls = apron(s);
  assert.equal(walls.length, 2 * (ring(s).length - 2));
  for (const [, [a, b, c]] of walls) {
    const u = b.map((v, k) => v - a[k]), v = c.map((w, k) => w - a[k]), n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2]], l = Math.hypot(...n);
    assert.ok(!r.within((a[0] + c[0]) / 2 + 0.01 * n[0] / l, (a[1] + c[1]) / 2 + 0.01 * n[1] / l));
  }
});

test('two walks that lean opposite ways are not joined by a strip with a steep side, though their middles agree', () => {
  const p = new TopIndex(), lean = (x0, x1, k) => { const q = [[x0, -1.5], [x1, -1.5], [x1, 1.5], [x0, 1.5]].map(([x, y]) => [x, y, 10 + k * y]); p.add(q[0], q[1], q[2], k > 0 ? PLAZA : CORE); p.add(q[0], q[2], q[3], k > 0 ? PLAZA : CORE); };
  lean(0, 14, 0.15); lean(15, 30, -0.15);
  const S = stations([[0, 0.03], [30, 0.03]]), { strips: s, left } = strips(S, S.map(q => section(q, (x, y) => p.at(x, y))));
  assert.equal(s.length, 0);
  assert.ok(left.length > 0);
});

test('a strip that meets a road goes no further than its edge', () => {
  const { strips: s } = run([[0, 12, -3.9, 3.9, 10, ROAD], [15, 30, -1.5, 1.5, 10, CORE]]);
  assert.equal(s.length, 1);
  assert.ok(Math.min(...s[0].lo.map(q => q[0])) > 11.7, JSON.stringify(s[0].lo[0]));
});

test('a hand-set strip follows its corners, at the height of the walk inside its edges', () => {
  const height = (x, y) => (Math.abs(y) < 1 ? 10 + 0.02 * x : 10.4); // a raised rim along both sides
  const s = setStrip({ name: 'bend', right: [[0, -1.5], [4, -1.5], [8, -1.5]], left: [[0, 1.5], [4, 1.5], [8, 1.5]] }, CORE, height);
  assert.equal(s.lo.length, 9); // every metre
  assert.deepEqual(s.lo[4], [4, -1.5, 10.08]);
  assert.deepEqual(s.hi[8], [8, 1.5, 10.16]);
  assert.equal(s.owner, CORE);
  // a walk 3 cm higher along its middle keeps that shape; a curb in its middle does not count
  const top = z => faces(setStrip({ name: 'crown', right: [[0, -1.5], [4, -1.5]], left: [[0, 1.5], [4, 1.5]] }, CORE, (x, y) => (Math.abs(y) < 0.1 ? z : 10))).get(CORE).flat().filter(p => p[1] === 0).map(p => p[2]);
  assert.ok(top(10.03).length && top(10.03).every(z => Math.abs(z - 10.03) < 1e-9));
  assert.ok(top(10.3).every(z => z === 10));
  // an old slab 3 cm higher at the start, between the points the strip follows: a face closes the step there only
  const bent = (x, y) => (x < 0.5 && y > 0.1 && y < 0.6 ? 10.03 : 10);
  const shut = closings(setStrip({ name: 'bent', right: [[0, -1.5], [4, -1.5]], left: [[0, 1.5], [4, 1.5]] }, CORE, bent), bent).map(([, t]) => t);
  assert.ok(shut.length && shut.flat().every(([x, y, z]) => x === 0 && y > -0.2 && y < 0.9 && z >= 10 && z <= 10.03));
  assert.ok(shut.flat().some(p => p[2] === 10.03));
  // new paving where there is none: at its own height, its sides down to lower ground
  const pad = setStrip({ name: 'pad', right: [[0, -1.5, 10], [4, -1.5, 9.8]], left: [[0, 1.5, 10], [4, 1.5, 9.8]], skirt: 0.4 }, CORE, () => null);
  assert.deepEqual([pad.lo[2][2], pad.hi[4][2]], [9.9, 9.8]);
  assert.ok(apron(pad).some(([, t]) => t.some(p => Math.abs(p[2] - 9.4) < 1e-9)));
  const f = { name: 'x', right: [[0, -1.5], [4, -1.5]], left: [[0, 1.5], [4, 1.5]] };
  assert.throws(() => setStrip({ ...f, right: f.left, left: f.right }, CORE, height), /swapped/);
  assert.throws(() => setStrip(f, CORE, () => null), /no walk/);
  assert.throws(() => setStrip({ ...f, left: [[0, 1.5]] }, CORE, height), /same corners/);
});

test('every strip in walk_strips.json has a name, a reason and sides that face the right way', () => {
  const { strips: list, clears, lawns } = JSON.parse(readFileSync(new URL('../tools/web-export/walk_strips.json', import.meta.url), 'utf8'));
  assert.ok(list.length);
  for (const f of list) { assert.ok(f.name && f.why); setStrip(f, CORE, () => 0); }
  for (const l of lawns) {
    assert.ok(l.name && l.why && l.into.split('|').length === 3);
    // the new lawn covers the outline that is cut out, all of it and nothing past it
    const flat = t => area(t.map(([x, y]) => [x, y])), tris = lawn(l);
    assert.ok(Math.abs(tris.reduce((s, t) => s + flat(t), 0) - area(l.ring)) < 0.01, `${l.name}: not the area of its outline`);
    const r = region(l.ring);
    for (const t of tris) assert.ok(r.within(...[0, 1].map(k => (t[0][k] + t[1][k] + t[2][k]) / 3)), `${l.name}: lawn past its outline`);
    assert.ok(l.heights.slice(1).every((row, j) => row.every((z, i) => z === null || l.heights[j][i] === null || Math.abs(z - l.heights[j][i]) < 0.5 * l.step)), `${l.name}: a step in the lawn`);
  }
  for (const { name, why, ring: r } of clears) {
    assert.ok(name && why);
    assert.ok(r.reduce((a, [x, y], i) => a + x * r[(i + 1) % r.length][1] - r[(i + 1) % r.length][0] * y, 0) > 0, `${name}: clockwise`);
  }
});

test('the site build makes the ground steps again when a hand-set strip changes', () => {
  // the key has the text of every file that the ground steps are made of (tool-files.test.mjs: a change in one shows)
  const site = readFileSync(new URL('../tools/web-export/site.sh', import.meta.url), 'utf8');
  const steps = /^ground_steps\(\) \{\n([\s\S]*?)\n\}$/m.exec(site)[1], scripts = [...new Set(steps.match(/[\w-]+\.mjs/g))];
  assert.match(site, /^ground_tools=\$\(node .*tool_files\.mjs \$\(declare -f ground_steps /m);
  assert.match(site, /^ground=\$CACHE\/.*echo "\$ground_tools"/m);
  const { status, stdout, stderr } = spawnSync(process.execPath, ['--experimental-vm-modules', '--no-warnings', fileURLToPath(new URL('../tools/web-export/tool_files.mjs', import.meta.url)), '--names', ...scripts], { encoding: 'utf8' });
  assert.equal(status, 0, stderr);
  assert.ok(stdout.split('\n').includes('walk_strips.json'), stdout);
});

test('the seam round a lawn piece closes small steps, not where paving covers it or the ground is another level', () => {
  const ring = [[0, 0], [2, 0], [2, 2], [0, 2]], fresh = () => 10, count = (old, covered = () => false) => seam(ring, fresh, old, covered).length;
  const all = seam(ring, fresh, () => 10.02, () => false);
  assert.equal(all.length, 4 * 10 * 4); // four sides, every 0.2 m, two triangles seen from both sides
  assert.ok(all.flat().every(p => p[2] === 10 || p[2] === 10.02));
  assert.equal(count(() => 10), 0);
  assert.equal(count(() => 11), 0);
  assert.equal(count(() => null), 0);
  assert.equal(count(() => 10.02, () => true), 0);
});

test('one scripted area is one source, whatever its paving is made of', () => {
  const quad = ['concrete', 'concrete_worn', 'brick', 'asphalt', 'pavers', 'brick_pavers'].map(k => sourceOf('sw_quadplazambpb_t_-1_1.glb', `SW_ground_quadplaza_${k}_-1_1`));
  assert.deepEqual([...new Set(quad)], ['sw_SW_ground_quadplaza']);
  assert.equal(sourceOf('sw_t_0_1.glb', 'SW_ground_core_concrete_0_1_UNVERIFIED'), 'sw_SW_ground_core');
  assert.equal(sourceOf('t_-1_1.glb', 'QXP_footway_313026396_UNVERIFIED'), 'QXP_footway_313026396');
});

// the exporter gives equal materials one name: steps in the concrete of the court beside them once turned that court
// into "tread", so the walk pass saw no walk there and laid a strip over it
test('the paving of every scripted ground mesh counts as paving', () => {
  const dir = new URL('../models/main/', import.meta.url), bad = [];
  for (const f of readdirSync(dir).filter(n => /^sw_.*\.glb$/.test(n))) {
    const b = readFileSync(new URL(f, dir)), g = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString());
    for (const m of g.meshes ?? []) {
      if (!/^SW_ground_\w+?_(concrete_worn|concrete|brick_pavers|pavers|brick|asphalt)_/.test(m.name)) continue;
      for (const p of m.primitives) {
        const mat = g.materials[p.material];
        if (mat.name === 'SW_lawn_bank_edge') continue; // the grass bank down from a paving's edge
        if (kind(m.name, mat.name, mat.extras?.cat ?? '') !== 'paving') bad.push(`${f} ${m.name} ${mat.name}`);
      }
    }
  }
  assert.deepEqual(bad, []);
});

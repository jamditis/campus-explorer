import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { parseIndex } from '../viewer/find.js';
import { parsePaths, snap, route, tracksBar, approach, goalsFor, frontsOf, walkMinutes, asWalked, STEPS, STEEP, STREET, CROSSING } from '../viewer/route-math.js';
import { walkedLine } from '../viewer/walk-line.js';
import { polyline, turns } from '../viewer/nav-math.js';

const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg}: ${a} vs ${b}`);

// A square block, 100 m a side, with stairs as a short cut across the middle:
//   0 (0,0) --- 1 (100,0)
//   |            |
//   3 (0,100) - 2 (100,100)      steps: 0 -> 2 (141 m)
const block = parsePaths({
  nodes: [0, 0, 100, 0, 100, 100, 0, 100],
  edges: [[0, 1, 0, 0], [1, 2, 0, 0], [2, 3, 0, 0], [3, 0, 0, 0], [0, 2, STEPS, 0]],
  entrances: [{ osm: 'way/1', node: 2, mapped: false }],
});
const target = { osm: 'way/1', name: 'Hall', x: 110, z: 110, r: 5 };

test('stairs are the short cut unless step-free', () => {
  const r = route(block, { x: 0, z: -5 }, target);
  near(r.length, Math.hypot(100, 100), 1e-9, 'diagonal');
  assert.equal(r.steps, true);
  const f = route(block, { x: 0, z: -5 }, target, { stepFree: true });
  near(f.length, 200, 1e-9, 'round the block');
  assert.equal(f.steps, false);
  assert.deepEqual(f.points.at(-1), [100, 100]);
});

test('a mapped door ends a route; a step-free route goes to the other entrances when the door is up a steep stretch', () => {
  // the block, with a door (mapped, node 4) off corner 1 up a steep stretch, and the guessed entrance at corner 2
  const g = parsePaths({
    nodes: [0, 0, 100, 0, 100, 100, 0, 100, 110, 0],
    edges: [[0, 1, 0, 0], [1, 2, 0, 0], [2, 3, 0, 0], [3, 0, 0, 0], [1, 4, STEEP, 10]],
    entrances: [{ osm: 'way/1', node: 4, mapped: true }, { osm: 'way/1', node: 2, mapped: false }],
  });
  // from corner 3 the guess (100 m) is nearer than the door (210 m): the door still ends a route that can take it
  assert.deepEqual(route(g, { x: 0, z: 105 }, target).points.at(-1), [110, 0]);
  assert.deepEqual(route(g, { x: 0, z: 105 }, target, { stepFree: true }).points.at(-1), [100, 100]);
});

test('a blocked edge (a bank on the model) is not taken the way it is shut', () => {
  const json = {
    nodes: [0, 0, 100, 0, 100, 100, 0, 100],
    edges: [[0, 1, 0, 0], [1, 2, 0, 0], [2, 3, 0, 0], [3, 0, 0, 0], [0, 2, STEPS, 0]],
    entrances: [{ osm: 'way/1', node: 2, mapped: false }],
  };
  const g = parsePaths(json, { edges: [[100, 100, 0, 0, STEPS], [0, 0, 100, 100, STEPS]] }); // shut from both ends
  const r = route(g, { x: 0, z: -5 }, target);
  near(r.length, 200, 1e-9, 'round the block');
  assert.equal(r.steps, false);
  assert.equal(snap(g, 50, 50).edge === 4, false, 'a route starts on a blocked edge');
  // named one way only (from (0, 0), the climb): the stairs still serve the way down
  const one = parsePaths(json, { edges: [[0, 0, 100, 100, STEPS]] });
  near(route(one, { x: 0, z: -5 }, target).length, 200, 1e-9, 'up: round the block');
  const g2 = parsePaths({ ...json, entrances: [{ osm: 'way/2', node: 0, mapped: false }] }, { edges: [[0, 0, 100, 100, STEPS]] });
  const down = route(g2, { x: 105, z: 100 }, { osm: 'way/2', x: -10, z: -10, r: 5 });
  assert.ok(down.length < 150, `down: the stairs, not round the block (${down.length} m)`);
  assert.equal(down.steps, true);
  // a start part way up the shut edge goes back down it, not on up (and round the block)
  const mid = route(one, { x: 25, z: 25 }, target);
  near(mid.length, Math.hypot(25, 25) + 200, 1e-9, 'back down and round');
  // a goal at the shut end itself is no step up the edge: reached there, not from the far end and down
  const atEnd = route(one, { x: 0, z: -5 }, null, { goals: [{ edge: 4, t: 0, x: 0, z: 0, mapped: false }] });
  assert.ok(atEnd.length < 1, `a goal at the bottom of the stairs (${atEnd.length} m)`);
  // the same ends with other flags (a ramp beside the stairs) stay open
  const twin = parsePaths({ ...json, edges: [...json.edges, [0, 2, 0, 0]] }, { edges: [[0, 0, 100, 100, STEPS]] });
  near(route(twin, { x: 0, z: -5 }, target).length, Math.hypot(100, 100), 1e-9, 'the ramp');
});

test('the start snaps onto the nearest edge part way along', () => {
  const s = snap(block, 50, -3);
  assert.equal(s.edge, 0); near(s.t, 0.5, 1e-9, 't'); near(s.distance, 3, 1e-9, 'distance');
  const r = route(block, { x: 50, z: -3 }, target, { stepFree: true });
  near(r.length, 150, 1e-9, 'half the top edge, then down the side');
  assert.deepEqual(r.points[0], [50, 0]);
  near(r.offPath, 3, 1e-9, 'off path');
});

test('no route far from every path or with no way in', () => {
  assert.equal(route(block, { x: 1000, z: 1000 }, target), null);
  const island = parsePaths({ nodes: [0, 0, 10, 0, 500, 0, 510, 0], edges: [[0, 1, 0, 0], [2, 3, 0, 0]], entrances: [{ osm: 'way/9', node: 3 }] });
  assert.equal(route(island, { x: 0, z: 0 }, { osm: 'way/9', x: 510, z: 0 }), null);
});

test('streets cost more than footways of the same length', () => {
  const g = parsePaths({
    nodes: [0, 0, 100, 0, 50, 10],
    edges: [[0, 1, STREET, 0], [0, 2, 0, 0], [2, 1, 0, 0]],
    entrances: [{ osm: 'way/2', node: 1 }],
  });
  // street 100 m costs 125; the footway detour is 2 * hypot(50, 10) = 102 m
  const r = route(g, { x: 0, z: 0 }, { osm: 'way/2', x: 100, z: 0 });
  near(r.length, 2 * Math.hypot(50, 10), 1e-9, 'footway'); near(r.street, 0, 1e-9, 'no street');
});

test('a place without entrances routes to the nearest path', () => {
  const goals = goalsFor(block, { osm: 'node/5', x: 95, z: 45, r: 0 });
  assert.equal(goals.length, 1); assert.equal(goals[0].mapped, false);
  assert.deepEqual([goals[0].x, goals[0].z], [100, 45]);
});

test('a scrap of path nearer than the connected one does not hide the route', () => {
  // a 10 m scrap at z = 1 next to the walker, and the real path at z = 5 leading to the hall
  const g = parsePaths({
    nodes: [0, 1, 10, 1, 0, 5, 100, 5],
    edges: [[0, 1, 0, 0], [2, 3, 0, 0]],
    entrances: [{ osm: 'way/3', node: 3 }],
  });
  const r = route(g, { x: 5, z: 0 }, { osm: 'way/3', x: 100, z: 5 });
  assert.ok(r); near(r.offPath, 5, 1e-9, 'starts on the connected path'); near(r.length, 95, 1e-9, 'length');
});

test('a place with no entrance ends at the nearest point on the path, not a far node', () => {
  // the path runs 0 -> 100 along z = 0; the lot sits beside x = 70
  const g = parsePaths({ nodes: [0, 0, 100, 0], edges: [[0, 1, 0, 0]] });
  const r = route(g, { x: 0, z: 0 }, { osm: 'way/7', x: 70, z: 10, r: 5 });
  near(r.length, 70, 1e-9, 'stops beside the lot');
  assert.deepEqual(r.points.at(-1), [70, 0]);
  // walker already beside it: nothing to walk
  near(route(g, { x: 70, z: 1 }, { osm: 'way/7', x: 70, z: 10, r: 5 }).length, 0, 1e-9, 'there');
});

test('stairs on an edge the start only touches are not reported', () => {
  // stairs 0 -> 1 listed first; the route from node 0 takes the level footway 0 -> 2
  const g = parsePaths({ nodes: [0, 0, 0, -50, 50, 0], edges: [[0, 1, STEPS, 0], [0, 2, 0, 0]], entrances: [{ osm: 'way/4', node: 2 }] });
  const r = route(g, { x: 0, z: 0 }, { osm: 'way/4', x: 50, z: 0 });
  near(r.length, 50, 1e-9, 'footway'); assert.equal(r.steps, false);
});

test('walking minutes', () => {
  assert.equal(walkMinutes(10), 1);
  assert.equal(walkMinutes(780), 10);
});

test('the published paths reach every campus building in places.json, Student Center to CCOM', () => {
  const g = parsePaths(JSON.parse(readFileSync(new URL('../viewer/paths.json', import.meta.url))));
  const places = JSON.parse(readFileSync(new URL('../viewer/places.json', import.meta.url))).places;
  const sc = places.find(p => p.name === 'Student Center'), ccom = places.find(p => p.name === 'College of Communication and Media');
  const r = route(g, { x: sc.x, z: sc.z + sc.r }, ccom);
  assert.ok(r, 'a route');
  // never shorter than the straight line between the two outlines
  assert.ok(r.length >= Math.hypot(sc.x - ccom.x, sc.z - ccom.z) - sc.r - ccom.r);
  // off campus past the path graph's south end: the office park and the two businesses on Route 46
  const OFF = new Set(['Overlook Corporate Center', 'Exxon', "McDonald's"]);
  const unrouted = places.filter(p => p.kind === 'building' && !OFF.has(p.name) && !route(g, { x: sc.x, z: sc.z + sc.r }, p));
  assert.deepEqual(unrouted.map(p => p.name), []);
});

test('a step-free route falls back to the other entrances when the mapped door is cut off by a steep stretch', () => {
  // level 0-1 and 2-3, steep 1-2; the mapped door at 3, a guessed entrance at 1
  const g = parsePaths({
    nodes: [0, 0, 100, 0, 200, 0, 300, 0],
    edges: [[0, 1, 0, 0], [1, 2, STEEP, 10], [2, 3, 0, 0]],
    entrances: [{ osm: 'way/9', node: 3, mapped: true }, { osm: 'way/9', node: 1, mapped: false }],
  });
  const place = { osm: 'way/9', x: 300, z: 0 };
  assert.deepEqual(route(g, { x: 0, z: 0 }, place).points.at(-1), [300, 0]);
  const r = route(g, { x: 0, z: 0 }, place, { stepFree: true });
  assert.ok(r, 'a step-free route is found');
  assert.deepEqual(r.points.at(-1), [100, 0]);
});

test('a step-free route ends at the other entrance from the nearest start, not at the door from a farther one', () => {
  const g = parsePaths({
    nodes: [0, 0, 10, 0, 20, 0, 30, 0],
    edges: [[0, 1, 0, 0], [1, 2, STEEP, 10], [2, 3, 0, 0]],
    entrances: [{ osm: 'way/9', node: 3, mapped: true }, { osm: 'way/9', node: 1, mapped: false }],
  });
  const r = route(g, { x: 0, z: 0 }, { osm: 'way/9', x: 30, z: 0 }, { stepFree: true });
  assert.deepEqual([r.points[0], r.points.at(-1)], [[0, 0], [10, 0]]);
});

test('the published graph takes a step-free walker over the bridge to the other side of the railway', () => {
  // the known walk on the bridge has bare-earth heights under it (the cut): it must not count as steep
  const json = f => JSON.parse(readFileSync(new URL(`../viewer/${f}`, import.meta.url), 'utf8'));
  const g = parsePaths(json('paths.json'), json('paths-blocked.json'));
  const off = i => Math.hypot(g.x[i] + 295.5, g.z[i] + 484.2);
  const node = g.x.reduce((best, _, i) => (off(i) < off(best) ? i : best), 0);
  g.entrances.set('way/bridge-end', [{ node, mapped: false }]);
  const r = route(g, { x: -209, z: -452 }, { osm: 'way/bridge-end', name: 'End', x: -295.5, z: -484.2, r: 5 }, { stepFree: true });
  assert.ok(r && r.length < 110, `straight over the bridge, not round: ${r?.length}`);
});

test('the graph of Bloomfield leads from the station to each of its entrances, mostly off the roadway', () => {
  const json = f => JSON.parse(readFileSync(new URL(`../viewer/${f}`, import.meta.url), 'utf8'));
  const g = parsePaths(json('paths-bloomfield.json'), json('paths-blocked-bloomfield.json')), open = parsePaths(json('paths-bloomfield.json')), { places } = json('bloomfield.json');
  const from = places.find(p => p.name === 'Bloomfield station'), to = places.filter(p => p !== from && g.entrances.has(p.osm));
  assert.ok(to.length > 30, `${to.length} places with an entrance`);
  let all = 0, street = 0;
  const go = p => route(g, from, p, { goals: frontsOf(g, p) }) ?? route(open, from, p, { goals: frontsOf(open, p) }); // (over a blocked edge where no other way is left, as route.js does)
  for (const p of to) { const r = go(p); assert.ok(r, p.name);
    all += r.length; street += r.street; }
  assert.ok(street < all * 0.1, `${Math.round(street)} of ${Math.round(all)} m along a street`);
  const limit = json('bloomfield.json').limit, index = parseIndex(json('search.json'), [null, 'bloomfield']), lost = [];
  for (const road of index.roads.filter(r => r.map === 'bloomfield')) for (const [number, , x, z, fx, fz] of road.numbers.filter((_, i) => i % 5 === 0)) {
    if (x < limit.x0 || x > limit.x1 || z < limit.z0 || z > limit.z1) continue;
    const r = go({ x, z, r: 8, foot: { x: fx, z: fz } }); if (!r || g.edges[r.goal.edge].flags & (STREET | CROSSING)) lost.push(`${number} ${road.name}`);
  }
  assert.deepEqual(lost, [], 'an address with no route, or with one that ends on a roadway');
});

test('a route to a place whose door is not known ends on the walk before it', () => {
  // a street (z 0) with a walk on each side (z 6 and -6), and a path of 20 m from the near walk to a building at (50, 30)
  const json = { nodes: [0, 0, 100, 0, 0, 6, 50, 6, 100, 6, 0, -6, 100, -6, 50, 26], edges: [[0, 1, STREET, 0], [2, 3, 0, 0], [3, 4, 0, 0], [5, 6, 0, 0], [3, 7, 0, 0], [2, 5, CROSSING, 0]] };
  const hall = { osm: 'way/1', x: 50, z: 30, r: 5 }, at = (g, p) => frontsOf(g, p).map(o => [o.x, o.z]), guess = parsePaths({ ...json, entrances: [{ osm: 'way/1', node: 7, mapped: false }] });
  assert.deepEqual(at(guess, hall), [[50, 18]], 'eight metres before the end of the path');
  const known = parsePaths({ ...json, entrances: [{ osm: 'way/1', node: 7, mapped: true }] }); assert.deepEqual(frontsOf(known, hall), [{ node: 7, mapped: true }]);
  // a house on a street: the walk on its side, also where the other one or the street is as near to its middle
  assert.deepEqual(at(guess, { x: 80, z: -20, r: 8, foot: { x: 80, z: 0 } }), [[80, -6]]);
  assert.deepEqual(at(guess, { x: 20, z: 0, r: 8, foot: { x: 20, z: 0 } }).map(([x, z]) => [x, Math.abs(z)]), [[20, 6]], 'a corner has a walk beside it');
});

test('a walk begins on the way to the door, eight metres before it, and looks at it', () => {
  // the building's middle at (0, 0), its door at (0, 10), one path along the wall and one away from it
  const g = parsePaths({ nodes: [0, 10, 20, 10, 0, 40, 0, -30], edges: [[0, 1, 0, 0], [0, 2, 0, 0]], entrances: [{ osm: 'b', node: 0, mapped: true }, { osm: 'b', node: 3, mapped: false }] });
  const place = { osm: 'b', x: 0, z: 0, r: 10 }; assert.deepEqual(approach(g, goalsFor(g, place), place, { x: 0, z: 100 }), { x: 0, z: 18, face: { x: 0, z: 10 } });
  assert.equal(approach(g, [], place, { x: 0, z: 0 }), null);
});

// how many times a line turns over 20 degrees to one side and then to the other within 6 m
const jogs = pts => {
  const bends = [], dir = k => Math.atan2(pts[k + 1][1] - pts[k][1], pts[k + 1][0] - pts[k][0]); let s = 0;
  for (let k = 1; k < pts.length - 1; k++) {
    s += Math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]);
    const a = Math.atan2(Math.sin(dir(k) - dir(k - 1)), Math.cos(dir(k) - dir(k - 1))) * 180 / Math.PI, last = bends.at(-1);
    if (last && last.a * a > 0 && s - last.end < 3) { last.at = (last.at * last.a + s * a) / (last.a + a); last.a += a; last.end = s; } else bends.push({ at: s, end: s, a });
  }
  const big = bends.filter(b => Math.abs(b.a) > 20);
  return big.filter((b, k) => k && b.a * big[k - 1].a < 0 && b.at - big[k - 1].at < 6).length;
};
const beside = (pts, [x, z]) => Math.min(...pts.slice(1).map((b, k) => { // metres from a point to a line
  const a = pts[k], dx = b[0] - a[0], dz = b[1] - a[1], t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1)));
  return Math.hypot(x - a[0] - t * dx, z - a[1] - t * dz);
}));
const WIDE = 15 * 16 + 15; // 1.5 m to either side

test('a jog at a crossing goes: the walked line is straight, inside its room, and no turn is told', () => {
  const pts = [[0, 0], [20, 0], [21, 1.5], [40, 1.5]], line = walkedLine(pts, [[1.5, 1.5], [1.2, 1.2], [1.5, 1.5]]);
  assert.equal(jogs(pts), 1); assert.equal(jogs(line), 0); assert.deepEqual(turns(polyline(line)), []);
  assert.ok(turns(polyline(pts)).length > 0, 'the graph itself has turns there');
  assert.deepEqual([line[0], line.at(-1)], [pts[0], pts.at(-1)]);
  for (const p of line) assert.ok(beside(pts, p) < 1.53, `${p} lies ${beside(pts, p)} m off`);
});

test('a real corner is one turn in a curve that stays on the walk', () => {
  for (const r of [1.5, 0.75, 0.3]) {
    const pts = [[0, 0], [30, 0], [30, 30]], line = walkedLine(pts, [[r, r], [r, r]]), told = turns(polyline(line));
    assert.equal(told.length, 1, `one turn with ${r} m`); near(told[0].angle, 90, 12, 'its angle');
    for (const p of line) assert.ok(beside(pts, p) < r + 0.03, `${p} lies off a walk of ${r} m`);
  }
  const wide = walkedLine([[0, 0], [30, 0], [30, 30]], [[1.5, 1.5], [1.5, 1.5]]);
  assert.ok(wide.filter(([x, z]) => Math.hypot(x - 30, z) < 6).length > 4, 'the corner is a curve');
});

test('the room on each side counts: a line goes only to the side that is paved', () => {
  const pts = [[0, 0], [20, 0], [20.5, 2], [40, 2]]; // right of the way east is south, +z
  for (const [x, z] of walkedLine(pts, [[1.5, 0], [1.5, 1.5], [0, 1.5]])) assert.ok(z > -0.03 && z < 2.03, `${x}, ${z}`);
  for (const [, z] of walkedLine([[0, 0], [20, 0], [20, -20]], [[1.5, 0], [0, 1.5]]).filter(p => p[0] < 15)) near(z, 0.75, 0.8, 'no step to the left');
});

test('asWalked: shorter than the graph, its steps indoors keep their places, and stairs are walked as they lie', () => {
  const g = parsePaths({ nodes: [0, 0, 20, 0, 21, 1.5, 40, 1.5, 40, 30], edges: [[0, 1, 0, 0, WIDE], [1, 2, CROSSING, 0, WIDE], [2, 3, 0, 0, WIDE], [3, 4, STEPS, 0]], entrances: [{ osm: 'way/1', node: 4, mapped: true }] });
  const r = route(g, { x: 0, z: 0 }, { osm: 'way/1', x: 40, z: 31, r: 1 }), w = asWalked(r);
  assert.ok(w.length < r.length && w.length > 65); near(w.length, polyline(w.points).length, 1e-6, 'its length');
  for (const p of w.points.filter(p => p[1] > 3)) near(p[0], 40, 0.11, 'on the stairs');
  const inside = { ...r, points: [...r.points, [41, 31, 5], [45, 31, 5]], indoor: { events: [{ index: r.points.length - 1, to: r.points.length }] } }, v = asWalked(inside), e = v.indoor.events[0];
  assert.deepEqual([v.points[e.index], v.points[e.to]], [[40, 30], [41, 31, 5]]);
  const indoors = { points: [[0, 0, 1], [5, 0, 1], [5, 5, 1]], length: 10 }; assert.deepEqual(asWalked(indoors), indoors);
});

test('the room of an edge turns round with the way along it', () => {
  const g = parsePaths({ nodes: [0, 0, 50, 0], edges: [[0, 1, 0, 0, 12 * 16 + 3]], entrances: [] }), to = (x, z) => ({ goals: [{ edge: 0, t: x / 50, x, z }] });
  assert.deepEqual(route(g, { x: 5, z: 0 }, { x: 40, z: 0, r: 1 }, to(40, 0)).room, [[1.2, 0.3]]);
  assert.deepEqual(route(g, { x: 40, z: 0 }, { x: 5, z: 0, r: 1 }, to(5, 0)).room, [[0.3, 1.2]]);
});

test('the walked lines of the town have few jogs', () => {
  const read = f => JSON.parse(readFileSync(new URL(`../viewer/${f}.json`, import.meta.url))), town = parsePaths(read('paths-bloomfield'), read('paths-blocked-bloomfield'));
  const places = read('bloomfield').places; let before = 0, after = 0, n = 0;
  for (const a of places) for (const b of places.filter((_, i) => i % 7 === 0)) {
    if (a === b) continue; const r = route(town, a, b, { goals: frontsOf(town, b) }); if (!r || r.points.length < 3) continue;
    const w = asWalked(r); n++; before += jogs(r.points); after += jogs(w.points); assert.ok(w.length <= r.length + 0.01, `${a.name} to ${b.name} is no longer`);
  }
  assert.ok(n > 50 && after < before / 4, `${n} routes: ${before} jogs on the graph, ${after} on the walked line`);
});

test('the room of the campus comes from the walk on the model, one number for each edge', () => {
  const read = f => JSON.parse(readFileSync(new URL(`../viewer/${f}.json`, import.meta.url))), paths = read('paths'), list = read('paths-blocked');
  assert.equal(list.rooms.length, paths.edges.length, 'run routecheck.mjs again');
  paths.edges.forEach(([, , flags], i) => assert.equal(list.rooms[i] < 0, !!(flags & (STEPS | STREET)), `edge ${i}`));
  const json = { nodes: [0, 0, 50, 0], edges: [[0, 1, 0, 0]], entrances: [] };
  assert.deepEqual(parsePaths(json, { edges: [], rooms: [12 * 16 + 3] }).edges[0].room, [1.2, 0.3]);
  assert.deepEqual(parsePaths(json, { edges: [], rooms: [1, 2] }).edges[0].room, parsePaths(json).edges[0].room, 'rooms of another graph are left');
});

test('a place whose guessed door lies at a parking aisle has the nearest walk as its end', () => {
  const g = parsePaths({ nodes: [0, 0, 60, 0, 30, 0, 30, 25, 50, 25], edges: [[0, 2, 0, 0], [2, 1, 0, 0], [2, 3, STREET, 0], [3, 4, STREET, 0]], entrances: [{ osm: 'way/1', node: 4, mapped: false }] });
  const [end] = frontsOf(g, { osm: 'way/1', x: 50, z: 30, r: 5 }); near(end.x, 50, 1e-9, 'before it'); near(end.z, 0, 1e-9, 'on the walk');
});

test('a walker on a station platform starts on the paths of their side of the tracks', () => {
  // paths along both sides of a track at x = 0, joined by a crossing at z = 100; stairs lead down on the west side
  const g = parsePaths({
    nodes: [10, -20, 10, 100, -18, 100, -18, 24, -12, 14.4],
    edges: [[0, 1, 0, 0], [1, 2, 0, 0], [2, 3, 0, 0], [3, 4, STEPS, 0]],
    entrances: [{ osm: 'way/1', node: 0, mapped: true }],
  });
  const tracks = { main: { points: [0, 42, -50, 0, 42, 150] } }, place = { osm: 'way/1', name: 'Hall', x: 20, z: -20, r: 5 }, from = { x: -3, z: 0 };
  const over = route(g, from, place); // without the tracks, the nearest path is the one across them
  assert.deepEqual(over.points[0], [10, 0]);
  const bar = tracksBar(tracks, from.x, 42.2, from.z), kept = route(g, from, place, { bar });
  assert.ok(kept.points[0][0] < 0, 'starts on the west side');
  assert.equal(kept.steps, true, 'down the stairs');
  const free = route(g, from, place, { stepFree: true, bar });
  assert.ok(free.points[0][0] < 0);
  assert.equal(free.steps, true, 'step-free says so when the way to the first path runs down the stairs');
  assert.equal(tracksBar(tracks, from.x, 38, from.z), null, 'from the street under the bridge there is nothing to keep off');
  // a short flight counts too: from the top of 10 m of stairs, the way to the path at their foot is down them
  const short = parsePaths({ nodes: [0, 0, 10, 0, 10, 50], edges: [[0, 1, STEPS, 0], [1, 2, 0, 0]], entrances: [{ osm: 'way/1', node: 2, mapped: true }] });
  assert.equal(route(short, { x: 0, z: 0 }, place, { stepFree: true }).steps, true);
  // with no path on this side that leads there, the other side's is better than no way
  const one = parsePaths({ nodes: [10, -20, 10, 100], edges: [[0, 1, 0, 0]], entrances: [{ osm: 'way/1', node: 0, mapped: true }] });
  assert.deepEqual(route(one, from, place, { bar }).points[0], [10, 0]);
});

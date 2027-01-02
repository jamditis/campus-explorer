import { test } from 'node:test';
import assert from 'node:assert/strict';
import { DEPTH, DROP, FEATHER, FLUSH, REACH, SLOPE, sinksAsTerrain, TERRAIN_REACH, inBand, kind, lowered, lowPoints, normals, OUTWARD, overPaving, Points, reach, refine, settle, TopIndex, topsOnly, under } from '../tools/web-export/pave.mjs';

// a 2 m wide walk along x at height 10, as two triangles
const walk = () => {
  const p = new TopIndex();
  p.add([-50, -1, 10], [50, -1, 10], [50, 1, 10]);
  p.add([-50, -1, 10], [50, 1, 10], [-50, 1, 10]);
  return p;
};

test('paving and soft ground are told by category and name', () => {
  assert.equal(kind('QXP_footway_313026396_UNVERIFIED', 'OV_Paving_concrete_walk_tone', 'concrete'), 'paving');
  assert.equal(kind('SW_curbs_northeast_concrete', 'SW_curb', 'concrete'), null);
  assert.equal(kind('SW_ground_childrensground_concrete_-2_4_UNVERIFIED', 'SW_concrete_wall_b9b6ad', 'concrete'), 'paving'); // equal materials get one name
  assert.equal(kind('North_terrain_LiDAR_1m.001', 'North_road_tone', 'asphalt'), null); // ground with a road's colour
  // terrain under the aerial photo is ground, though its image's name made the exporter call it asphalt (#590)
  assert.equal(kind('M3b_north_LiDAR_DTM_1m_west_rail_corridor_UNVERIFIED_seam_mesh', 'North_ground_ortho2020.001', 'asphalt'), 'soft');
  assert.equal(kind('WS268_W72_CollegeAve_Lot33_paving', 'North_ground_ortho2020.001', 'asphalt'), 'paving');
  assert.equal(kind('MID_streets_far_20261015ag_me', 'MID_street_asphalt', 'asphalt'), null);
  assert.equal(kind('Terrain_LiDAR_DTM_1m_pf', 'Ground_ortho_grass', 'grass'), 'soft');
  assert.equal(kind('SA_ground_lower_patch_UNVERIFIED', 'OW2_Context_skirt_ortho_strip_tone', ''), 'soft');
  assert.equal(kind('QP_Richardson_ground_storey_glass_piers', 'QP_Richardson_mullion_bronze', ''), null);
  assert.equal(kind('Ballast 0 (Montclair Line)', 'Ballast', 'gravel'), null);
  assert.equal(kind('BD_farfield_west_3DEP', 'BD_farfield_ortho_haze_bm', 'grass'), null); assert.equal(kind('BD_farfield_3DEP_ortho', 'BD_farfield_ortho_haze_bm', 'grass'), 'soft');
  assert.equal(kind('WS159_PanzerE_bank_toe_edge', 'WS159_bed_edge_concrete_curb', 'mulch'), null); // a built part
  assert.equal(kind('WS73_curb_back_lawn_verge_UNVERIFIED', 'COLE_lawn_post2020_bs', 'grass'), 'soft');
  assert.equal(kind('SW_TV_mast_UNVERIFIED', 'SW_concrete_footing', 'concrete'), null); // a fixture's footing, a built part
});

test('soft ground a little over the paving goes under it; ground flush with it, under it or well over it stays', () => {
  assert.equal(under(10.1, 10), 10 - DEPTH);
  assert.equal(under(10 + FLUSH / 2, 10), 10 + FLUSH / 2); // the seam of one ground mesh
  assert.equal(under(9.9, 10), 9.9);
  assert.equal(under(10 + REACH + 0.1, 10), 10 + REACH + 0.1); // a raised bed
  assert.equal(under(10.1, null), 10.1);
});

test('terrain goes under paving it stands well over; a bed keeps its height', () => {
  assert.equal(reach('WS60_terrain_edge_apron_LiDAR_to_skirt', 'grass'), TERRAIN_REACH);
  assert.equal(reach('SA_ground_lower_patch_UNVERIFIED', ''), TERRAIN_REACH);
  assert.equal(reach('WS159_PanzerE_bank_mulch_bed_LiDAR2023', 'mulch'), REACH);
  assert.equal(reach('SW_ground_core_lawn_-2_1', 'grass'), TERRAIN_REACH); // the scripted ground, LiDAR heights
  assert.equal(reach('SW_ground_raised_Seam_between_two_terrains_UNVERIFIED', 'grass'), REACH); // laid to the paving it meets (raise_ground.mjs)
  assert.equal(reach('WS73_curb_back_lawn_verge_UNVERIFIED', 'grass'), REACH);
  const r = reach('Terrain_LiDAR_DTM_1m', 'grass');
  assert.equal(under(10.7, 10, r), 10 - DEPTH);
  assert.equal(under(10.7, 10), 10.7);
  assert.equal(under(10 + TERRAIN_REACH + 0.1, 10, r), 10 + TERRAIN_REACH + 0.1);
  assert.equal(overPaving(walk(), new TopIndex(0), [-2, -0.5, 10.7], [2, -0.5, 10.7], [0, 0.5, 10.7], r), true);
  assert.equal(overPaving(walk(), new TopIndex(0), [-2, -0.5, 10.7], [2, -0.5, 10.7], [0, 0.5, 10.7]), false);
});

test('ground under other soft ground is split only where that ground goes under too, by its own reach', () => {
  const tri = [[-2, -0.5, 10.4], [2, -0.5, 10.4], [0, 0.5, 10.4]], r = TERRAIN_REACH;
  const cover = (h, reachOf) => { const s = new TopIndex(0); s.add([-3, -1, h], [3, -1, h], [0, 1, h], reachOf); return s; };
  assert.equal(overPaving(walk(), cover(10.5, REACH), ...tri, r), false); // a bed 0.5 m over the walk stays: terrain under it does not show
  assert.equal(overPaving(walk(), cover(10.5, TERRAIN_REACH), ...tri, r), true); // terrain over it goes under too: this shows
});

test("the scripted ground's walks go under other paving as terrain; its lots and the other sources' paving do not", () => {
  assert.ok(sinksAsTerrain('SW_ground_blanton_concrete_0_2_UNVERIFIED', 'concrete'));
  assert.ok(!sinksAsTerrain('SW_ground_west_asphalt_-3_-1_UNVERIFIED', 'asphalt')); // lot paving is only raised
  assert.ok(!sinksAsTerrain('TU_Blanton_entrance_0_landing_UNVERIFIED', 'concrete'));
  assert.ok(!sinksAsTerrain('SW_ground_raised_Plaza_UNVERIFIED', 'concrete')); // laid at its real height over the old, sunk walks (raise_ground.mjs)
});

test("a building part's underside is not paving; a slab keeps its top, and a mesh wound the other way stays whole", () => {
  const quad = (x0, y0, x1, y1, z) => [[[x0, y0, z], [x1, y0, z], [x1, y1, z]], [[x0, y0, z], [x1, y1, z], [x0, y1, z]]];
  const flip = list => list.map(([a, b, c]) => [a, c, b]);
  // Life Hall's stone base: a sill on top, open where the plaster goes on, and a floor 1 m under the brick before it
  const sill = quad(0, 0, 4, 1, 138), base = flip(quad(0, 0, 1, 3, 136.4));
  assert.deepEqual(topsOnly([...sill, ...base]), sill);
  const slab = quad(0, 0, 2, 2, 10), under = flip(quad(0, 0, 2, 2, 9.8));
  assert.deepEqual(topsOnly([...slab, ...under]), slab);
  const turned = [...flip(slab), ...flip(under)];
  assert.deepEqual(topsOnly(turned), turned, 'a closed slab wound inside out');
  assert.deepEqual(topsOnly(flip(slab)), flip(slab), 'a sheet wound downward');
  // a band of stone whose top is another material, at the foot of a scripted building's wall: its underside alone went for
  // paving, and the ramp beside Memorial Auditorium was pushed 0.8 m down to it
  assert.deepEqual(topsOnly(under), under);
  assert.deepEqual(topsOnly(under, true), [], 'an underside where every face is known to look out');
  assert.deepEqual(topsOnly([...slab, ...under], true), slab);
  const side = [[0, 0, 0], [1, 0, 0], [1, 0, 1]];
  assert.deepEqual(topsOnly([side, ...slab]), [side, ...slab]);
  assert.ok(OUTWARD.test('SW_Life_Hall_links_north') && !OUTWARD.test('QXP_footway_313026396_UNVERIFIED'));
});

test('the index gives the top paving under a point', () => {
  const p = walk();
  assert.equal(p.top(0, 0), 10);
  assert.equal(p.top(0, 3), null);
  p.add([-50, -1, 10.2], [50, -1, 10.2], [50, 1, 10.2], 'deck');
  assert.deepEqual(p.at(0, -0.5), [10.2, 'deck']);
});

test('a big lawn triangle over a narrow walk is split, but not under soft ground that stays over the walk', () => {
  const p = walk(), soft = new TopIndex(0);
  const [a, b, c] = [[-20, -10, 10.1], [20, -10, 10.1], [0, 10, 10.1]];
  soft.add(a, b, c);
  assert.ok(overPaving(p, soft, a, b, c));
  soft.add([-20, -10, 10.25], [20, -10, 10.25], [0, 10, 10.25]); // a lawn over this one, which goes under the walk too
  assert.ok(overPaving(p, soft, a, b, c));
  soft.add([-20, -10, 10.5], [20, -10, 10.5], [0, 10, 10.5]); // a bank over both, which stays
  assert.ok(!overPaving(p, soft, a, b, c));
});

test('refine splits wanted triangles on shared edges, so the mesh stays closed', () => {
  // two triangles sharing the edge (1, 2); only the first is wanted
  const P = { X: [0, 4, 0, 4], Y: [0, 0, 4, 4], Z: [0, 0, 0, 0] };
  const { tris, added } = refine(P, [0, 1, 2, 2, 1, 3], a => a[0] === 0 && a[1] === 0);
  assert.equal(P.X.length, 4 + added.length);
  for (const w of added) near(w.reduce((s, [, f]) => s + f, 0), 1);
  // every edge inside the square is shared by exactly two triangles, every edge on its outline by one
  const edges = new Map();
  for (let t = 0; t < tris.length; t += 3) {
    for (const [i, j] of [[tris[t], tris[t + 1]], [tris[t + 1], tris[t + 2]], [tris[t + 2], tris[t]]]) {
      const k = i < j ? `${i},${j}` : `${j},${i}`;
      edges.set(k, (edges.get(k) ?? 0) + 1);
    }
  }
  for (const [k, n] of edges) {
    const [i, j] = k.split(',').map(Number);
    const mx = (P.X[i] + P.X[j]) / 2, my = (P.Y[i] + P.Y[j]) / 2;
    const outline = mx === 0 || mx === 4 || my === 0 || my === 4;
    assert.equal(n, outline ? 1 : 2, `edge ${k}`);
  }
  // the split covers the square once: total area 16
  let area = 0;
  for (let t = 0; t < tris.length; t += 3) {
    const [a, b, c] = [tris[t], tris[t + 1], tris[t + 2]];
    area += Math.abs((P.X[b] - P.X[a]) * (P.Y[c] - P.Y[a]) - (P.X[c] - P.X[a]) * (P.Y[b] - P.Y[a])) / 2;
  }
  near(area, 16);
});

// a terrain strip from y -1 to 12 on a 1 m grid, height z(x, y), over the walk (y -1 to 1), split and settled the
// way pave_ground does it
const strip = (z, r = TERRAIN_REACH) => {
  const p = walk(), P = { X: [], Y: [], Z: [] }, tris = [], W = 9, H = 14;
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { P.X.push(i - 4); P.Y.push(j - 1); P.Z.push(z(i - 4, j - 1)); }
  for (let j = 0; j < H - 1; j++) for (let i = 0; i < W - 1; i++) {
    const q = j * W + i;
    tris.push(q, q + 1, q + W + 1, q, q + W + 1, q + W);
  }
  const pt = k => [P.X[k], P.Y[k], P.Z[k]], low = new Points();
  if (r === TERRAIN_REACH) for (let t = 0; t < tris.length; t += 3) for (const q of lowPoints(p, pt(tris[t]), pt(tris[t + 1]), pt(tris[t + 2]), r, DROP)) low.add(...q);
  const split = refine(P, tris, (a, b, c) => overPaving(p, new TopIndex(0), a, b, c, r) || inBand(p, new TopIndex(0), low, a, b, c));
  const tops = P.X.map((x, k) => p.top(x, P.Y[k]));
  return { P, tops, tris: split.tris, Z: settle(P.X, P.Y, P.Z, tops, r) };
};

test('terrain that goes under a walk rises from its edge as a bank no steeper than SLOPE', () => {
  const { P, tops, tris, Z } = strip(() => 11.5); // 1.5 m over the walk
  const low = P.X.map((_, k) => k).filter(k => Z[k] !== P.Z[k] && tops[k] !== null);
  assert.ok(low.length);
  for (let k = 0; k < Z.length; k++) {
    assert.ok(Z[k] <= P.Z[k], 'nothing goes up');
    if (tops[k] !== null) continue;
    const d = Math.min(...low.map(q => Math.hypot(P.X[q] - P.X[k], P.Y[q] - P.Y[k])));
    assert.ok(Z[k] <= 10 - DEPTH + SLOPE * d + 1e-9, `vertex ${P.X[k]}, ${P.Y[k]} at ${Z[k]}`);
    if (d > FEATHER) assert.equal(Z[k], P.Z[k], 'ground away from the lowered ground stays');
  }
  // the band is split fine, so no triangle beside the walk is steeper than the bank
  for (let t = 0; t < tris.length; t += 3) {
    const [a, b, c] = [tris[t], tris[t + 1], tris[t + 2]];
    if ([a, b, c].some(k => tops[k] !== null)) continue;
    for (const [i, j] of [[a, b], [b, c], [c, a]]) {
      assert.ok(Math.abs(Z[i] - Z[j]) <= SLOPE * Math.hypot(P.X[i] - P.X[j], P.Y[i] - P.Y[j]) + 1e-9, `edge ${i}-${j}`);
    }
  }
  // and the ground 1.5 m up meets the bank about 3 m out
  assert.ok(Z.every((z, k) => P.Y[k] < 1 + (11.5 - 10 + DEPTH) / SLOPE || z === 11.5));
});

test('a bank beside a walk that nothing went under, and a bed beside one, stay as they are', () => {
  const bank = strip((x, y) => (y <= 1 ? 12.5 : 12.5 + y)); // 2.5 m over the walk: a built bank, not lowered
  assert.deepEqual(bank.Z, bank.P.Z);
  const bed = strip(() => 10.2, REACH); // a bed goes under, but its ground beside the walk stays
  for (let k = 0; k < bed.Z.length; k++) near(bed.Z[k], bed.tops[k] === null ? 10.2 : 10 - DEPTH);
});

test('the band of lowered ground is split only beside it, where the bank comes down', () => {
  const p = walk(), low = new Points(), none = new TopIndex(0);
  low.add(0, 0.9, 9.97);
  assert.ok(inBand(p, none, low, [0, 1, 11], [1, 2, 11], [0, 2, 11]));
  assert.ok(!inBand(p, none, low, [0, 1, 10.1], [1, 2, 10.1], [0, 2, 10.1])); // flat ground: nothing comes down
  assert.ok(!inBand(p, none, low, [0, 2 + FEATHER, 11], [1, 3 + FEATHER, 11], [0, 3 + FEATHER, 11])); // too far
  assert.ok(!inBand(p, none, low, [0, -0.5, 11], [1, 0.5, 11], [0, 0.5, 11])); // all over the walk
  const cover = new TopIndex(0);
  cover.add([-5, 1, 12], [5, 1, 12], [0, 6, 12]);
  assert.ok(!inBand(p, cover, low, [0, 1, 11], [1, 2, 11], [0, 2, 11])); // under a bank that stays: it does not show
  assert.equal(low.cap(0, 2.9), 9.97 + SLOPE * 2);
  assert.equal(low.cap(0, 1 + FEATHER), Infinity);
  for (const q of lowPoints(p, [0, 0, 10.5], [1, 0, 10.5], [0, 0.5, 10.5], TERRAIN_REACH)) near(q[2], 10 - DEPTH); // at the height they go to
  assert.deepEqual(lowPoints(p, [0, 0, 10.2], [1, 0, 10.2], [0, 0.5, 10.2], TERRAIN_REACH, DROP), []); // a small drop: no band split
});

test('a terrain mesh split by material is feathered across the seam of its primitives', () => {
  // two primitives of one terrain mesh, 1.5 m over the walk, on a 1 m grid sharing the row y = 2: A from y -1 to 2
  // (over the walk), B from y 2 to 6 (none of it over the walk)
  const p = walk(), grid = (y0, y1) => {
    const X = [], Y = [];
    for (let y = y0; y <= y1; y++) for (let x = -4; x <= 4; x++) { X.push(x); Y.push(y); }
    return { X, Y, Z: X.map(() => 11.5), tops: X.map((x, k) => p.top(x, Y[k])) };
  };
  const A = grid(-1, 2), B = grid(2, 6);
  assert.ok(B.tops.every(t => t === null));
  assert.deepEqual(settle(B.X, B.Y, B.Z, B.tops, TERRAIN_REACH), B.Z); // on its own, B has nothing lowered to feather to
  const low = lowered(A.X, A.Y, A.Z, A.tops, TERRAIN_REACH);
  lowered(B.X, B.Y, B.Z, B.tops, TERRAIN_REACH, low);
  const ZA = settle(A.X, A.Y, A.Z, A.tops, TERRAIN_REACH, low), ZB = settle(B.X, B.Y, B.Z, B.tops, TERRAIN_REACH, low);
  for (let k = 0; k < ZB.length; k++) {
    near(ZB[k], Math.min(11.5, 10 - DEPTH + SLOPE * (B.Y[k] - 1)), 1e-9);
    const j = A.X.findIndex((x, q) => x === B.X[k] && A.Y[q] === B.Y[k]);
    if (j >= 0) assert.equal(ZB[k], ZA[j], `seam vertex ${B.X[k]}, ${B.Y[k]}`); // no step at the seam
  }
  assert.ok(ZB[B.Y.indexOf(3)] < 11.5);
});

test('terrain under a deck beside a sunk walk comes down with the bank, not left high', () => {
  // two vertices over a walk at 10 go under it; the third, 0.5 m north under a deck whose top is 11.5, was 0.8 m over
  // the walk and below the deck, so under() keeps it: the feather still brings it to SLOPE * 0.5 over the lowered ground
  const X = [0, 1, 0], Y = [0, 0, 0.5], Z = [10.8, 10.8, 10.8], tops = [10, 10, 11.5];
  const out = settle(X, Y, Z, tops, TERRAIN_REACH);
  assert.equal(out[0], 10 - DEPTH);
  assert.ok(out[2] < 10.8 && out[2] <= 10 - DEPTH + 0.5 * SLOPE + 1e-9);
});

test('normals of moved vertices are the area-weighted face normals round their position, across primitives', () => {
  // a dip: the centre (0, 0, -1) of a fan of four triangles, two in each primitive; only A's centre moved
  const ring = [[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0]];
  const A = { P: [0, 0, -1, ...ring[0], ...ring[1], ...ring[2]], tris: [0, 1, 2, 0, 2, 3], moved: [1, 0, 0, 0] };
  const B = { P: [0, 0, -1, ...ring[2], ...ring[3], ...ring[0]], tris: [0, 1, 2, 0, 2, 3], moved: [0, 0, 0, 0] };
  const [na, nb] = normals([A, B]);
  assert.deepEqual([...na.keys()], [0]); // the ring did not move and keeps its normals
  assert.deepEqual([...nb.keys()], [0]); // B's centre is at the moved position: the seam stays smooth
  for (const n of [na.get(0), nb.get(0)]) { near(n[0], 0); near(n[1], 0); near(n[2], 1); }
  // a corner of a flat triangle of area 2 and an upright one of area 0.5: weighted 4 to 1
  const [nc] = normals([{ P: [0, 0, 0, 2, 0, 0, 0, 2, 0, 0, 0, 1, 0, -1, 0], tris: [0, 1, 2, 0, 3, 4], moved: [1, 0, 0, 0, 0] }]);
  const n = nc.get(0);
  near(n[0], 1 / Math.hypot(1, 4)); near(n[1], 0); near(n[2], 4 / Math.hypot(1, 4));
});

const near = (a, b, tol = 1e-9) => assert.ok(Math.abs(a - b) <= tol, `${a} vs ${b}`);

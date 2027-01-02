import test from 'node:test';
import assert from 'node:assert/strict';
import { TILE_SIZE, orderTiles, nearestTiles, reachesTooFar, firstBatch, tileAt, boundsOf, inFrame, squareDistance, tilesInView, missingSquares, waitingTiles, shownInView, clearOf, underfoot, inFront } from '../viewer/schedule.js';

const tile = (i, j) => ({ file: `t_${i}_${j}.glb`, bytes: 1, center: [i * TILE_SIZE, j * TILE_SIZE] });
const skirt = { file: 'skirt.glb', bytes: 1 };
const context = { file: 'context.glb', bytes: 1, center: null };

function grid(n) {
  const out = [];
  for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) out.push(tile(i, j));
  return out;
}

const names = (tiles) => tiles.map((t) => t.file);

test('tile size is 160 m', () => {
  assert.equal(TILE_SIZE, 160);
});

test('squareDistance is 0 inside and on the edge', () => {
  const t = tile(0, 0);
  assert.equal(squareDistance(t, 0, 0), 0);
  assert.equal(squareDistance(t, 80, -80), 0);
  assert.equal(squareDistance(t, 90, 0), 10);
  assert.equal(squareDistance(t, 83, 84), 5);
  assert.equal(squareDistance(skirt, 0, 0), Infinity);
});

test('no-centre tiles come first in manifest order', () => {
  const tiles = [tile(1, 0), context, tile(0, 0), skirt];
  const out = orderTiles(tiles, { x: 0, z: 0 });
  assert.deepEqual(names(out), ['context.glb', 'skirt.glb', 't_0_0.glb', 't_1_0.glb']);
  assert.notEqual(out, tiles);
  assert.deepEqual(names(tiles), ['t_1_0.glb', 'context.glb', 't_0_0.glb', 'skirt.glb']);
});

test('nearest square first, focus tile first', () => {
  const out = orderTiles(grid(2), { x: 170, z: 10 });
  assert.equal(out[0].file, 't_1_0.glb');
  for (let k = 1; k < out.length; k++) {
    assert.ok(
      Math.round(squareDistance(out[k - 1], 170, 10) * 100) <= Math.round(squareDistance(out[k], 170, 10) * 100),
    );
  }
});

test('focus on a shared edge: the containing tiles sort first', () => {
  const out = orderTiles(grid(1), { x: 80, z: 0 });
  assert.deepEqual(names(out.slice(0, 2)).sort(), ['t_0_0.glb', 't_1_0.glb']);
});

test('tiles ahead win ties over tiles behind', () => {
  const tiles = [tile(-1, 0), tile(0, -1), tile(0, 0), tile(0, 1), tile(1, 0)];
  // Looking grid north (-z).
  const north = orderTiles(tiles, { x: 0, z: 0 }, { x: 0, z: -1 });
  assert.deepEqual(names(north), ['t_0_0.glb', 't_0_-1.glb', 't_-1_0.glb', 't_1_0.glb', 't_0_1.glb']);
  const east = orderTiles(tiles, { x: 0, z: 0 }, { x: 1, z: 0 });
  assert.equal(east[1].file, 't_1_0.glb');
  assert.equal(east[4].file, 't_-1_0.glb');
});

test('direction does not override a nearer tile', () => {
  const tiles = [tile(3, 0), tile(-1, 0)];
  const out = orderTiles(tiles, { x: 0, z: 0 }, { x: 1, z: 0 });
  assert.deepEqual(names(out), ['t_-1_0.glb', 't_3_0.glb']);
});

test('a tile containing the focus sorts first even when behind', () => {
  const tiles = [tile(1, 0), tile(0, 0)];
  const out = orderTiles(tiles, { x: 10, z: 0 }, { x: -1, z: 0 });
  assert.equal(out[0].file, 't_0_0.glb');
});

test('unnormalised or zero direction is handled', () => {
  const tiles = [tile(-1, 0), tile(1, 0)];
  assert.deepEqual(names(orderTiles(tiles, { x: 0, z: 0 }, { x: 5, z: 0 })), ['t_1_0.glb', 't_-1_0.glb']);
  assert.deepEqual(names(orderTiles(tiles, { x: 0, z: 0 }, { x: 0, z: 0 })), ['t_-1_0.glb', 't_1_0.glb']);
});

test('stable for equal keys', () => {
  const a = { ...tile(1, 0), file: 'a.glb' };
  const b = { ...tile(1, 0), file: 'b.glb' };
  assert.deepEqual(names(orderTiles([b, a], { x: 0, z: 0 })), ['b.glb', 'a.glb']);
  assert.deepEqual(names(orderTiles([a, b], { x: 0, z: 0 })), ['a.glb', 'b.glb']);
});

test('empty and bad input', () => {
  assert.deepEqual(orderTiles([], { x: 0, z: 0 }), []);
  assert.deepEqual(orderTiles(null, { x: 0, z: 0 }), []);
  assert.deepEqual(firstBatch([], { x: 0, z: 0 }, 4), []);
  assert.equal(tileAt([], 0, 0), null);
  assert.equal(boundsOf([]), null);
  assert.equal(boundsOf([skirt, context]), null);
});

test('firstBatch: skirt plus the nearest tiles, focus tile first, no context', () => {
  const tiles = [context, ...grid(2), skirt];
  const out = firstBatch(tiles, { x: 5, z: -5 }, 3);
  assert.equal(out.length, 4);
  assert.equal(out[0].file, 'skirt.glb');
  assert.equal(out[1].file, 't_0_0.glb');
  assert.ok(!out.includes(context));
  assert.deepEqual(names(firstBatch(tiles, { x: 0, z: 0 }, 0)), ['skirt.glb']);
  assert.equal(firstBatch(tiles, { x: 0, z: 0 }, 1000).length, 26);
  // the lite profile's light version of the skirt comes first too
  assert.deepEqual(names(firstBatch([context, { file: 'lite/skirt.glb', bytes: 1 }], { x: 0, z: 0 }, 0)), ['lite/skirt.glb']);
});

test('nearestTiles: interior tiles ride with their square and never count', () => {
  const inner = (i, j) => ({ ...tile(i, j), file: `sw_in_a${i}_t_${i}_${j}.glb`, interior: true });
  const tiles = [inner(0, 0), inner(2, 0), ...grid(2)];
  assert.deepEqual(names(nearestTiles(tiles, { x: 0, z: 0 }, 1)), ['t_0_0.glb', 'sw_in_a0_t_0_0.glb']);
  const all = nearestTiles(tiles, { x: 0, z: 0 }, Infinity);
  assert.equal(all.length, 27);
  assert.equal(all.indexOf(tiles[1]), all.findIndex((t) => t.file === 't_2_0.glb') + 1);
  assert.deepEqual(names(firstBatch([skirt, ...tiles], { x: 0, z: 0 }, 1)), ['skirt.glb', 't_0_0.glb', 'sw_in_a0_t_0_0.glb']);
  // a building that crosses into the next square rides with that square too, once
  const across = { ...inner(1, 1), squares: [tile(1, 1).center, tile(2, 1).center] };
  assert.deepEqual(names(nearestTiles([across, ...grid(2)], { x: 2 * TILE_SIZE, z: TILE_SIZE }, 1)), ['t_2_1.glb', 'sw_in_a1_t_1_1.glb']);
  assert.equal(nearestTiles([across, ...grid(2)], { x: 0, z: 0 }, Infinity).filter((t) => t === across).length, 1);
  assert.equal(squareDistance(across, 2 * TILE_SIZE, TILE_SIZE), 0);
});

test('nearestTiles keeps coincident base tiles when exterior overlays reach their square', () => {
  const main = tile(0, 0);
  const north = { ...main, file: 'n_t_0_0.glb' };
  const scripted = { ...main, file: 'sw_t_0_0.glb' };
  const rail = { ...main, file: 'sw_rail_t_0_0.glb', overlay: true };
  const figures = { ...main, file: 'sw_figures_t_0_0.glb', overlay: true, squares: [main.center, tile(1, 0).center] };
  const out = nearestTiles([north, rail, figures, scripted, main, tile(1, 0)], { x: 0, z: 0 }, 3);
  assert.deepEqual(out, [north, rail, figures, scripted, main]);
  assert.deepEqual(nearestTiles([main, rail, figures, tile(1, 0)], { x: TILE_SIZE, z: 0 }, 1), [tile(1, 0), figures]);
});

test('nearestTiles: an exterior overlay past the campus tiles is the ground of its square', () => {
  // the US 46 interchange: no base tile lies there, so nothing else would bring its tiles in on a phone
  const main = tile(0, 0), out = (i) => ({ ...tile(i, 0), file: `sw_road_t_${i}_0.glb`, overlay: true });
  const across = { ...out(3), squares: [tile(2, 0).center, tile(3, 0).center, main.center] };
  const tiles = [main, out(2), across];
  assert.deepEqual(names(nearestTiles(tiles, { x: 3 * TILE_SIZE, z: 0 }, 1)), ['sw_road_t_3_0.glb']);
  assert.deepEqual(names(nearestTiles(tiles, { x: 3 * TILE_SIZE, z: 0 }, 2)), ['sw_road_t_3_0.glb', 'sw_road_t_2_0.glb']);
  assert.deepEqual(names(nearestTiles(tiles, { x: 0, z: 0 }, Infinity)), ['t_0_0.glb', 'sw_road_t_3_0.glb', 'sw_road_t_2_0.glb']); // each once
});

test('reachesTooFar names a tile that claims squares far from its own: a phone would hold it, 0 m away, all over campus', () => {
  const rider = (far) => ({ ...tile(0, 12), file: `sw_far${far}_t_0_12.glb`, overlay: true, squares: Array.from({ length: far + 1 }, (_, k) => [0, (12 - k) * TILE_SIZE]) });
  assert.deepEqual(reachesTooFar([...grid(1), skirt, rider(0), rider(1), rider(2)]), []); // a long hall stands in three squares
  assert.deepEqual(reachesTooFar([...grid(1), rider(1), rider(12)]), ['sw_far12_t_0_12.glb']);
});

test('tileAt finds the containing tile', () => {
  const tiles = [skirt, ...grid(1)];
  assert.equal(tileAt(tiles, 0, 0).file, 't_0_0.glb');
  assert.equal(tileAt(tiles, 200, -200).file, 't_1_-1.glb');
  assert.equal(tileAt(tiles, 241, 0), null);
  assert.equal(tileAt(tiles, NaN, 0), null);
});

test('the highway beyond the campus streams in but does not widen the campus box', () => {
  const campus = [{ file: 'a', center: [-560, -1520] }, { file: 'b', center: [1040, 560] }];
  const highway = [{ file: 'c', center: [1200, -1200] }, { file: 'd', center: [-560, -1920] }];
  assert.deepEqual(boundsOf([...campus, ...highway]), boundsOf(campus));
  assert.ok(campus.every(inFrame) && !highway.some(inFrame) && !inFrame({ file: 'skirt.glb' }));
  assert.equal(nearestTiles([...campus, ...highway], { x: 1200, z: -1200 }, 1)[0].file, 'c');
});

test('boundsOf is the union of squares', () => {
  const tiles = [skirt, tile(0, 0), tile(2, -1)];
  assert.deepEqual(boundsOf(tiles), { minX: -80, maxX: 400, minZ: -240, maxZ: 80 });
});

test('tilesInView: centred tiles with a square in view, without interiors', () => {
  const H = TILE_SIZE / 2;
  const tiles = [
    { file: 'a', center: [0, 0] },
    { file: 'b', center: [TILE_SIZE * 3, 0] },
    { file: 'c', center: [TILE_SIZE * 3, 0], squares: [[TILE_SIZE * 3, 0], [0, TILE_SIZE]] },
    { file: 'room', center: [0, 0], interior: 'library' },
    { file: 'skirt.glb' },
  ];
  // sees only boxes that touch x in [-H, H]
  const seen = [];
  const sees = (x0, z0, x1, z1) => { seen.push([x0, z0, x1, z1]); return x0 <= H && x1 >= -H; };
  assert.deepEqual(tilesInView(tiles, sees).map(t => t.file), ['a', 'c']);
  assert.deepEqual(seen[0], [-H, -H, H, H], 'a square is its centre plus and minus half a tile');
});

test('a square\'s shrub leaves (late) ride with it but stay out of the first batch', () => {
  const leaves = { ...tile(0, 0), file: 'leaves_t_0_0.glb', late: true };
  const tiles = [leaves, ...grid(2), skirt];
  const near = nearestTiles(tiles, { x: 5, z: -5 }, 1);
  assert.deepEqual(names(near), ['t_0_0.glb', 'leaves_t_0_0.glb']); // it follows its square and does not count
  const first = firstBatch(tiles, { x: 5, z: -5 }, 1);
  assert.deepEqual(names(first), ['skirt.glb', 't_0_0.glb']);
});

test('missingSquares: each missing ground square once, none for tiles without one, interiors or leaves', () => {
  const tiles = [
    { center: [80, 80], in: true }, { center: [240, 80] }, { center: [240, 80] }, { center: [400, 80], squares: [[400, 80], [560, 80]] },
    { center: [720, 80], interior: true }, { center: [880, 80], late: true }, { file: 'town' },
  ];
  assert.deepEqual(missingSquares(tiles, t => t.in), [[240, 80], [400, 80], [560, 80]]);
  assert.deepEqual(missingSquares(tiles, () => true), []);
});

test('waitingTiles names each tile in view that holds the first view, with its load state', () => {
  const a = { ...tile(0, 0), state: 'ready', fails: 0, got: 1 };
  const square = { rough: 7, files: [{ k: 1, fails: 2 }, { k: 2 }, { k: 3, root: {} }] };
  const b = { ...tile(1, 0), bytes: 400, state: 'loading', fails: 2, got: 120, square, root: {} };
  const c = { ...tile(2, 0), state: 'queued', got: 0, square: { rough: 1, files: [] } };
  const shown = t => t.state === 'ready' || t.square?.rough < 2;
  assert.deepEqual(waitingTiles([a, b, c], shown, t => t === b), [
    { file: 't_1_0.glb', state: 'loading', fails: 2, got: 120, bytes: 400, urgent: true, square: { off: 7, in: [3], fails: 2 } },
  ]);
  assert.deepEqual(waitingTiles([a, c], shown), []);
  // a tile never tried has no counters yet: they read as 0
  assert.deepEqual(waitingTiles([{ ...tile(3, 0), state: 'queued' }], shown),
    [{ file: 't_3_0.glb', state: 'queued', fails: 0, got: 0, bytes: 1, urgent: false, square: null }]);
});

test('shownInView: a square\'s shrub leaves (late) never hold the first view; other tiles hold it until in or settled', () => {
  const t = (o) => ({ ...tile(0, 0), state: 'loading', ...o });
  assert.equal(shownInView(t({ late: true }), 3), true); // #620: the leaves file loads last and can take 30 s on a slow page
  assert.equal(shownInView(t({}), 3), false);
  assert.equal(shownInView(t({ state: 'ready' }), 3), true);
  const square = (rough, fails) => ({ square: { rough, files: [{}, { fails }] } });
  assert.equal(shownInView(t(square(1.4)), 3), true); // a level stands in that is nearly as good from here
  assert.equal(shownInView(t(square(5)), 3), false); // one that is not
  assert.equal(shownInView(t({ ...square(5), state: 'ready' }), 3), false); // it is in, but the rest of its square is not
  assert.equal(shownInView(t({ state: 'error', fails: 3 }), 3), true); // settled after its retries
  assert.equal(shownInView(t({ state: 'error', fails: 2 }), 3), false);
  assert.equal(shownInView(t(square(Infinity, 3)), 3), true);
});

test('what is not seen from the start (clear) is left out of the first batch there, and only there', () => {
  const rest = { ...tile(0, 0), file: 'rest_t_0_0.glb', overlay: true, clear: [5, -5, 10] };
  const tiles = [rest, ...grid(2), skirt];
  assert.deepEqual(names(firstBatch(tiles, { x: 5, z: -5 }, 1)), ['skirt.glb', 't_0_0.glb']);
  assert.equal(firstBatch(tiles, { x: 5, z: -5 }, 1, { stay: true }).length, 3); // data saver: the view from above stays on it
  assert.deepEqual(names(firstBatch(tiles, { x: 30, z: -5 }, 1)), ['skirt.glb', 't_0_0.glb', 'rest_t_0_0.glb']);
  assert.equal(clearOf(rest, 15, -5), true);
  assert.equal(clearOf(rest, 16, -5), false);
  assert.equal(clearOf(tile(0, 0), 5, -5), false);
});

test('the first step waits for the tiles of its own square and for what comes near it, not for all that reach the square', () => {
  const at = { x: 60, z: 0 }, hall = (name, i, box) => ({ ...tile(i, 0), file: `sw_${name}_t_${i}_0.glb`, overlay: true, squares: [tile(0, 0).center, tile(1, 0).center], box });
  const deck = hall('deck', 0, [-90, -60, -50, 0]), near = hall('near', 1, [70, -20, 200, 60]), far = hall('far', 1, [79, 70, 200, 90]), old = hall('old', 1);
  const tiles = [skirt, tile(0, 0), deck, near, far, old];
  assert.deepEqual(names(firstBatch(tiles, at, 4)), ['skirt.glb', 't_0_0.glb', 'sw_deck_t_0_0.glb', 'sw_near_t_1_0.glb', 'sw_old_t_1_0.glb']);
  assert.deepEqual(firstBatch(tiles, at, 4, { stay: true }), tiles); // data saver: nothing comes after it
  assert.equal(underfoot(far, 75, 40), true); // the walker has come nearer
});

test('the first picture of a walk shows what stands before the walker, not what stands beside or behind', () => {
  const at = { x: 0, z: 0, face: { x: -10, z: 0 } }, box = (...b) => inFront({ box: b }, at, 0.5);
  assert.ok(box(-60, -5, -40, 5)); assert.ok(box(-60, -80, -40, 0)); assert.ok(!box(-10, -80, 10, -40)); assert.ok(!box(40, -5, 60, 5)); assert.ok(box(25, -5, 60, 5)); // within 30 m
  assert.ok(box(-30, -30, 30, 30)); assert.ok(inFront({}, at, 0.5)); assert.ok(inFront({ box: [40, -5, 60, 5] }, { x: 0, z: 0 }, 0.5)); assert.ok(inFront({ box: [40, -5, 60, 5] }, at, 1.5));
});

// Pure. The lighter versions of a bed plant for the distance (viewer/plants.js), without three.js.
//
// A plant (blender/scripted/plants.py) is a closed core and many small pieces round it: twig cards, blades,
// blossoms. A lighter version keeps the core and one piece in `keep`, taken evenly from the foot to the top, and
// grows each so that the plant covers what it covered: a card by sqrt(keep) both ways, a blade `keep` times as wide
// and no longer, a solid flower head by sqrt(keep) across. Then the pieces are fitted to the box they filled, so the
// plant keeps its outline.

/** Distances (m) from which a plant is drawn as its first and its second lighter version, per quality level. */
export const PLANT_BANDS = { low: [30, 80], medium: [40, 110], high: [60, 160] };
/** One piece in this many stays in the first and in the second lighter version. */
export const PLANT_KEEP = [2, 6];
/** A plant is drawn out to this many times its radius: a plant 1 m high is a pixel there. */
export const PLANT_SEEN = 1000;
const CORE = 12; // a piece with more triangles than this is the core and stays whole
const WIDEST = 4; // a blade grows at most this many times as wide

/**
 * Which version of a plant of radius `r` draws at distance `d`: 0 whole, 1 or 2 lighter, -1 none. The bands hold for a
 * plant up to 1 m in radius; a larger one (a tall evergreen) changes farther off, at the same size on the screen.
 */
export const plantBand = (d, r, [mid, far]) => { const near = d / Math.max(1, r); return d > r * PLANT_SEEN ? -1 : near < mid ? 0 : near < far ? 1 : 2; };

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dist = (a, b) => Math.hypot(...sub(a, b));

/** Closed, with a volume: a flower head. A blade with a front and a back is closed too, but flat. */
function solid(tris, at, size) {
  const edges = new Set(); let volume = 0;
  const key = (a, b) => `${at[a]}|${at[b]}`;
  for (const [a, b, c] of tris) {
    for (const [p, q] of [[a, b], [b, c], [c, a]]) edges.add(key(p, q));
    const [p, q, r] = [a, b, c].map(i => sub(at[i], at[tris[0][0]]));
    volume += (p[0] * (q[1] * r[2] - q[2] * r[1]) + p[1] * (q[2] * r[0] - q[0] * r[2]) + p[2] * (q[0] * r[1] - q[1] * r[0])) / 6;
  }
  return Math.abs(volume) > 1e-3 * size ** 3 && tris.every(([a, b, c]) => [[a, b], [b, c], [c, a]].every(([p, q]) => edges.has(key(q, p))));
}

/** Move the vertices `own` of one piece, in place in `at`. */
function grow(tris, own, at, keep) {
  const mid = [0, 1, 2].map(k => own.reduce((s, i) => s + at[i][k], 0) / own.length);
  const size = Math.max(...own.map(i => Math.max(...own.map(j => dist(at[i], at[j])))));
  const f = Math.sqrt(keep), was = new Map(own.map(i => [i, at[i]]));
  if (solid(tris, at, size)) { for (const i of own) at[i] = [mid[0] + (at[i][0] - mid[0]) * f, at[i][1], mid[2] + (at[i][2] - mid[2]) * f]; return; }
  // a blade: its vertices stand in pairs much nearer to each other than the blade is long
  const other = i => own.filter(j => dist(was.get(i), was.get(j)) > 1e-4 * size).sort((p, q) => dist(was.get(i), was.get(p)) - dist(was.get(i), was.get(q)))[0];
  const pairs = own.map(i => [i, other(i)]).filter(([i, j]) => j !== undefined && dist(was.get(i), was.get(j)) < 0.35 * size && dist(was.get(other(j)), was.get(i)) < 1e-4 * size);
  if (pairs.length) { for (const [i, j] of pairs) { const w = (Math.min(keep, WIDEST) - 1) / 2, d = sub(was.get(i), was.get(j)); at[i] = was.get(i).map((v, k) => v + d[k] * w); } return; }
  for (const i of own) at[i] = at[i].map((v, k) => mid[k] + (v - mid[k]) * f);
}

/**
 * The lighter version of a plant's mesh (y up) with one piece in `keep`.
 * @returns {{ vertices: Uint32Array, index: Uint32Array, position: Float32Array }} the old places of the vertices
 * that stay, the triangles over them, and where they stand now
 */
export function thinPlant(position, index, keep) {
  const at = Array.from({ length: position.length / 3 }, (_, i) => [position[i * 3], position[i * 3 + 1], position[i * 3 + 2]]);
  const parent = at.map((_, i) => i), first = new Map();
  const find = i => { while (parent[i] !== i) i = parent[i] = parent[parent[i]]; return i; };
  at.forEach((p, i) => { const k = p.join(); if (first.has(k)) parent[find(i)] = find(first.get(k)); else first.set(k, i); });
  for (let t = 0; t < index.length; t += 3) for (const k of [1, 2]) parent[find(index[t + k])] = find(index[t]);
  const pieces = new Map();
  for (let t = 0; t < index.length; t += 3) {
    const r = find(index[t]);
    if (!pieces.has(r)) pieces.set(r, []);
    pieces.get(r).push([index[t], index[t + 1], index[t + 2]]);
  }
  const kinds = new Map(), stay = [], small = [];
  for (const tris of pieces.values()) {
    if (tris.length > CORE) { stay.push(...tris); continue; }
    if (!kinds.has(tris.length)) kinds.set(tris.length, []);
    const own = [...new Set(tris.flat())];
    kinds.get(tris.length).push({ tris, own, high: own.reduce((s, i) => s + at[i][1], 0) / own.length });
  }
  const box = lists => [0, 1, 2].map(k => { let lo = Infinity, hi = -Infinity; for (const p of lists) for (const i of p.own) { lo = Math.min(lo, at[i][k]); hi = Math.max(hi, at[i][k]); } return [lo, hi]; });
  const all = [...kinds.values()].flat(), before = box(all);
  // from the foot to the top: the pieces were set in a spiral, so each part of that order goes all round the plant
  for (const list of kinds.values()) small.push(...list.sort((a, b) => a.high - b.high).filter((_, i) => i % keep === 0));
  for (const p of small) grow(p.tris, p.own, at, keep);
  const now = box(small);
  for (const i of new Set(small.flatMap(p => p.own))) at[i] = at[i].map((v, k) => {
    const [lo, hi] = now[k], [a, b] = before[k];
    return hi - lo > 1e-6 ? a + (v - lo) * (b - a) / (hi - lo) : v;
  });
  for (const p of small) stay.push(...p.tris);
  const vertices = [...new Set(stay.flat())], place = new Map(vertices.map((v, i) => [v, i]));
  return {
    vertices: Uint32Array.from(vertices),
    index: Uint32Array.from(stay.flat(), v => place.get(v)),
    position: Float32Array.from(vertices.flatMap(v => at[v])),
  };
}
/** Every lighter version of each of some shapes { position, index }. */
export const thinPlants = shapes => shapes.map(({ position, index }) => PLANT_KEEP.map(keep => thinPlant(position, index, keep)));

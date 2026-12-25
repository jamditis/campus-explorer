// Which tiles a phone holds in full (the lite profile): those near the visitor, by distance, and no more than its memory
// takes. The levels of their squares stand for the rest (viewer/square-math.js). Pure: viewer/world.js asks again as the
// visitor moves. docs/STATE-MACHINES.md "Tile loading"
import { hasCentre, squareDistance } from './schedule.js';
import { joinSquares, squareAway, ROUGH } from './square-math.js';

/**
 * `ring`: metres round the visitor within which the tiles are in full. `cap`: what all of them together may hold in memory
 * (contentsOf), bytes. SMALL is for 4 GB, for less, and for a browser that does not say, as on every iPhone, where Safari
 * reloads a page that holds too much. Its cap is less than the rule before this one came to, the nine nearest files (321 MB
 * at the worst place, 329 with the two more that it left there); on a walk round the campus the nearest tile that it leaves out is 76 m away (docs/VIEWER.md
 * "Tiles on a phone"). `levels`: the same for the levels of the squares (viewer/levels.js), the last one of the whole campus with them.
 */
export const SMALL = { ring: 120, cap: 300e6, levels: 200e6 }, LARGE = { ring: 200, cap: 600e6, levels: 260e6 };
/** `memory`: navigator.deviceMemory, GB. */
export const nearFor = memory => (memory >= 8 ? LARGE : SMALL);

export const KEEP = 1.5;      // a tile in memory stays until it is so many rings away, over the ground; so many times `reach` from an eye it is asked for (nearness)
export const ASK_M = 10;      // metres the visitor goes before the question is asked again
export const AHEAD_S = 5;     // the tiles are asked for where the visitor will be so many seconds on, too
const STEADY = 25;            // metres by which a tile in memory counts as nearer: at the cap two of them do not take turns
const JUMP = 60, SETTLE_S = 0.4; // metres in one step that are no way, but another place; time in which the speed follows

/** The way of the visitor: add(x, z, now) where they are, ms; lead(most): where they will be, at most `most` metres on. */
export function createWay() {
  let x = NaN, z = NaN, at = 0, vx = 0, vz = 0;
  return {
    add(x1, z1, now) {
      const dt = (now - at) / 1000, dx = x1 - x, dz = z1 - z;
      if (!(Math.hypot(dx, dz) <= JUMP)) vx = vz = 0;
      else if (dt > 0) { const k = 1 - Math.exp(-dt / SETTLE_S); vx += (dx / dt - vx) * k; vz += (dz / dt - vz) * k; } else return;
      x = x1; z = z1; at = now;
    },
    lead(most) { const s = Math.min(AHEAD_S, most / Math.max(1e-6, Math.hypot(vx, vz))); return { x: x + vx * s, z: z + vz * s }; },
  };
}

/** Metres from a point to what a tile is part of: the cells of its square, which are drawn in full all together, or its own squares. */
const awayFrom = (tile, p) => (tile.square ? squareAway(tile.square, p) : squareDistance(tile, p.x, p.z));
/**
 * Metres from the nearest of `points` to a tile's square: `ground` over the ground alone, `far` what counts for the ring. A point is { x, z },
 * with `y` where the height of the eye counts (in flight), or with `eye` ({ x, y, z }) and `reach` where the visitor looks at it
 * from there (in orbit): more than `reach` metres from the eye a level is as good as the full tile. That one is asked for a half
 * more away, so it is in when an eye that comes nearer gets there.
 */
export function nearness(tile, points) {
  let ground = Infinity, far = Infinity;
  for (const p of points) {
    const d = awayFrom(tile, { x: p.x, z: p.z }); ground = Math.min(ground, d);
    if (p.eye && tile.square && awayFrom(tile, p.eye) > KEEP * p.reach) continue;
    far = Math.min(far, p.y === undefined ? d : awayFrom(tile, p));
  }
  return { ground, far };
}

/**
 * The choice among the centred `tiles` for a visitor at `points`: { want: a Set of what is to be in memory, drop: what is
 * in memory and is to go, the first first, cut: what is near enough and finds no place under the cap }. The tiles of a square come and go
 * together, its shrub leaves last. `has(t)`: in memory or on its way; `asked(t)`: someone waits for it by name, so it comes whatever the cap
 * says; `parts(t)`: what it holds, [[key, bytes]], where a picture that tiles share has one key; `bare(square)`: how many pixels it
 * would be off without its full tiles.
 */
export function chooseTiles(tiles, points, { ring, cap }, { has, asked = () => false, parts, bare = () => 0 }) {
  const list = [], drop = [], want = new Set(), cut = [], seen = new Set(), groups = new Map();
  for (const tile of tiles) {
    if (!hasCentre(tile)) continue;
    if (asked(tile) || tile.alone) { list.push({ tiles: [tile], rank: -1 }); continue; } // nothing stands in for one that is alone
    const of = tile.square ?? tile; let g = groups.get(of); if (!g) groups.set(of, g = { ...nearness(tile, points), base: [], late: [] });
    (tile.late ? g.late : g.base).push(tile);
  }
  for (const [of, { ground, far, base, late }] of groups) for (const some of [base, late]) {
    if (!some.length) continue;
    const here = some.some(has), near = far <= ring;
    // one whose square would be too rough without it stays
    if (near || (here && (ground <= KEEP * ring || (of !== base[0] && bare(of) > ROUGH)))) list.push({ tiles: some, near, rank: Math.max(0, (near ? far : ground) - (here ? STEADY : 0)) + (some === late ? 0.5 : 0) });
    else for (const tile of some) if (has(tile)) drop.push({ tile, rank: ground });
  }
  list.sort((a, b) => a.rank - b.rank); drop.sort((a, b) => b.rank - a.rank);
  let bytes = 0, full = false; const over = [];
  for (const { tiles: some, near, rank } of list) {
    const here = some.filter(has), all = near || rank < 0 ? some : here, skip = full && !here.length, mine = []; let more = 0; // past the ring nothing new comes
    if (!skip) for (const tile of all) for (const [key, n] of parts(tile)) if (!seen.has(key)) { seen.add(key); mine.push(key); more += n; }
    // the first that finds no place is the last to be asked for: a small one farther off would come and go. What is in memory stays while it fits
    if (rank >= 0 && (skip || bytes + more > cap)) { full = true; for (const k of mine) seen.delete(k); over.unshift(...here); if (near) cut.push(...some); continue; }
    for (const tile of all) want.add(tile); bytes += more;
  }
  return { want, drop: [...drop.map(d => d.tile), ...over], cut };
}

const ASKED_MS = 60000;  // how long a tile stays that someone asked for by name and has not asked for again
const WAITING_MS = 2000; // who waits for one asks again sooner than this
/**
 * The tiles that someone asked for by name: the ground of a landing, of a walk to a place, of a shot of the film. They stay till ASKED_MS
 * after the last ask, and after the last file of them came in: a walker who goes to a place waits until all of its files are in and
 * its collision is built, on a slow network for more than a minute (#639), and stands somewhere else till then.
 */
export function createAsks() {
  const at = new Map(); let busy = -Infinity; // tile -> ms of the last ask, the oldest first; when one was last on its way
  return {
    add(tile, now) { at.delete(tile); at.set(tile, now); }, delete(tile) { at.delete(tile); }, clear() { at.clear(); busy = -Infinity; },
    has: tile => at.has(tile),
    /** The first for which `f` holds, the last ask first: the place that someone waits for now comes before one they have given up. */
    find: f => [...at.keys()].reverse().find(f), filter: f => [...at.keys()].filter(f),
    /**
     * Let go of those in memory (`isIn`) whose time is over, and of the oldest while they alone come to more than `cap` (`bytes(list)`).
     * `gaveUp(tile)`: it failed so often that nobody waits for it. True when one went: the ring and the cap decide about it again.
     */
    letGo(now, cap, { isIn, gaveUp, bytes }) {
      let held = [...at.keys()].filter(isIn); const n = held.length;
      if ([...at.keys()].some(t => !isIn(t) && !gaveUp(t))) busy = now;
      if (now - busy >= ASKED_MS) held = held.filter(t => now - at.get(t) < ASKED_MS || !at.delete(t));
      while (held.length && now - at.get(held[0]) > WAITING_MS && bytes(held) > cap) at.delete(held.shift());
      return held.length < n;
    },
  };
}

/** What `tiles` hold together, bytes: what they share counts once. */
export function bytesOf(tiles, parts) {
  const all = new Map(); for (const t of tiles) for (const [key, n] of parts(t)) all.set(key, n);
  let sum = 0; for (const n of all.values()) sum += n; return sum;
}

/** What a picture holds on the graphics chip, bytes, with its smaller copies. The page lets it go once it is there (pictures.js). */
export const pictureBytes = im => (im?.width && im.height ? im.width * im.height * 4 * 4 / 3 : 0);
/**
 * What a tile holds, [[key, bytes]]: its geometry, which stays in the page beside the chip's, under `file`, and its pictures.
 * `textures`: those of its materials; `keyOf(texture)`: the same for every tile that shows the picture; `sizes` (key -> bytes)
 * remembers the pictures, for one that has gone to the chip shows no size any more. `copies`: 1 for geometry that leaves the page.
 */
export function contentsOf(root, file, textures, keyOf, sizes, copies = 2) {
  const arrays = new Set();
  root.traverse(o => {
    if (!o.isMesh) return; const g = o.geometry;
    for (const a of [g.index, ...Object.values(g.attributes), o.instanceMatrix, o.instanceColor]) if (a) arrays.add(a.isInterleavedBufferAttribute ? a.data.array : a.array);
  });
  let bytes = 0; for (const a of arrays) bytes += copies * a.byteLength;
  const out = [[file, bytes]];
  for (const t of textures) { const key = keyOf(t); if (!sizes.has(key)) sizes.set(key, pictureBytes(t.image)); out.push([key, sizes.get(key)]); }
  return out;
}
// what a byte of a tile's file comes to in memory, and a shared picture that nobody has seen yet: the means of the campus's tiles
const UNPACKED = 7.5, PICTURE = 2.5e6;
/** What a tile that was never in memory may hold, as contentsOf says it. `files`: the sizes of the shared files (manifest `tex`); `keyOf(file)` and `sizes`: as above. */
export function guessContents(tile, files, keyOf, sizes) {
  const out = []; let bytes = tile.bytes;
  for (const f of tile.tex ?? []) if (f.startsWith('geo/')) bytes += files[f] ?? 0; else out.push([keyOf(f), sizes.get(keyOf(f)) ?? PICTURE]);
  return [[tile.file, bytes * UNPACKED], ...out];
}

/**
 * The files a phone never loads although the visitor stands on them: in the middle of their square, or of another that they reach into, what
 * is there comes to more than SMALL holds. `manifest`: the site's, with its `levels`. CI holds this at none (tools/ci/phone_tiles.mjs).
 */
export function unreachableOnLite({ tiles: all, tex = {}, levels }) {
  const tiles = all.map(t => ({ ...t })), parts = t => guessContents(t, tex, f => f, new Map()), none = { has: () => false, parts };
  joinSquares(tiles, levels);
  const left = (t, [x, z]) => !chooseTiles(tiles, [{ x, z }], SMALL, none).want.has(t), under = (t, [x, z]) => awayFrom(t, { x, z }) === 0;
  return tiles.filter(t => hasCentre(t) && [t.center, ...(t.squares ?? []).filter(c => under(t, c))].some(c => left(t, c))).map(t => t.file);
}

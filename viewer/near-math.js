// Which tiles the page holds in full: those near the visitor, by distance, and no more than its memory takes, on a phone
// (the lite profile) and on a computer (the full one). The levels of their squares stand for the rest
// (viewer/square-math.js). Pure: viewer/world.js asks again as the visitor moves. docs/STATE-MACHINES.md "Tile loading"
import { hasCentre, squareDistance, orderTiles, boxAway, UNDERFOOT } from './schedule.js';
import { joinSquares, squareAway, ROUGH } from './square-math.js';

/**
 * `ring`: metres round the visitor within which the tiles are in full. `cap`: what all of them together may hold in memory
 * (contentsOf), bytes. SMALL is for 4 GB, for less, and for a browser that does not say, as on every iPhone, where Safari
 * reloads a page that holds too much. `jobs`: files on their way at once. Its cap is less than the rule before this one came to, the nine nearest files (321 MB
 * at the worst place, 329 with the two more that it left there); on a walk round the campus the nearest tile that it leaves out is 76 m away (docs/VIEWER.md
 * "Tiles near the visitor"). `levels`: the same for the levels of the squares (viewer/levels.js), the last one of the whole campus with them.
 */
export const SMALL = { ring: 120, cap: 300e6, levels: 200e6, jobs: 3 }, LARGE = { ...SMALL, ring: 200, cap: 600e6, levels: 260e6 };
/**
 * The same for a computer: DESK where the browser does not say how much memory there is (Safari, Firefox), ROOMY where it reports 8 GB or more.
 * `byEye`: the ring lies round the eye, and it is as wide as a square is drawn in full from on this screen with this lens (viewer/levels.js
 * `usual`: 240 m for a walker on 1350 pixels of height), and `margin` metres more: what stands inside is what the eye needs, and nothing of it
 * waits. `begin`: metres round the start of the walk while the opening view stands. A ring of 260 m comes to 618 MB at half of all places on the campus, to 1031 MB at nine of ten and to 1305 MB at the worst;
 * the whole campus to 2949 MB (tools/viewer-test/nearcount.mjs counts it again when the campus has grown). Six files at once, for a flight at 120 m/s asks for some 14 of them a second (docs/VIEWER.md "Tiles near the visitor").
 */
export const DESK = { byEye: true, margin: 20, begin: 120, cap: 900e6, levels: 400e6, jobs: 6 }, ROOMY = { ...DESK, cap: 1350e6, levels: 500e6 };
/** `memory`: navigator.deviceMemory, GB; `full`: the full profile. */
export const nearFor = (memory, full = false) => (full ? memory >= 8 ? ROOMY : DESK : memory >= 8 ? LARGE : SMALL);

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
 * Where the visitor is and will be, as the points that `nearness` and `chooseTiles` take. `focus`: what the view turns round, the walker or the
 * camera in flight; `eye`: the camera; `lead`: the place ahead on the way ({ x, z }, createWay). `byEye`: in orbit the eye counts (a computer),
 * not what it looks at (a phone: there `reach` says from how far off a level is as good). `lens`: { zoom, sees, only } of a long lens;
 * `begin`: the start of the walk, while the opening view stands; `views`: what the film or the tour is about to show.
 */
export function pointsOf({ mode, focus, eye, lead, reach, byEye = false, lens = null, begin = null, views = [] }) {
  const at = ({ x, z }) => (mode === 'walk' ? { x, z } : mode === 'fly' ? { x, y: focus.y, z } : byEye ? { x, y: eye.y, z } : { x, z, eye, reach });
  const out = [{ ...at(mode === 'orbit' && byEye ? eye : focus), ...lens }]; if (!lens?.only) out.push(at(lead));
  if (begin) out.push(begin);
  return [...out, ...views];
}

/** What a view that is to come needs counts as so many metres farther than all that is needed now (chooseTiles `rank`), and once more for each view after it. */
export const LATER = 1e5;
/**
 * Metres from the nearest of `points` to a tile's square: `ground` over the ground alone, `far` what counts for the ring, `later` the rank of what
 * only comes next, Infinity where that is past the ring too (`later` on the point: 1 for the film's next shot, 2 for what comes after). A point is { x, z },
 * with `y` where the height of the eye counts (in flight), or with `eye` ({ x, y, z }) and `reach` where the visitor looks at it
 * from there (in orbit): more than `reach` metres from the eye a level is as good as the full tile. That one is asked for a half
 * more away, so it is in when an eye that comes nearer gets there. `sees(box)` with `zoom`: a long lens, which brings what it looks at so many times nearer;
 * with `only`: nothing beside the picture counts. `ring`: metres that count as the whole `ring` for this point.
 */
export function nearness(tile, points, ring = Infinity) {
  let ground = Infinity, far = Infinity, later = Infinity;
  for (const p of points) {
    const over = awayFrom(tile, { x: p.x, z: p.z }), seen = !p.sees || !tile.square || tile.square.cells.some(c => p.sees(c.box));
    if (!p.later) ground = Math.min(ground, over);
    if ((p.only && !seen) || (p.eye && tile.square && awayFrom(tile, p.eye) > KEEP * p.reach)) continue;
    const d = (p.y === undefined ? over : awayFrom(tile, p)) / (seen && p.zoom ? p.zoom : 1) * (p.ring ? ring / p.ring : 1);
    if (!p.later) far = Math.min(far, d); else if (d <= ring) later = Math.min(later, p.later * LATER + d);
  }
  return { ground, far, later };
}

/**
 * The choice among the centred `tiles` for a visitor at `points`: { want: a Set of what is to be in memory, what is needed most first, drop: what is
 * in memory and is to go, the first first, cut: what is near enough and finds no place under the cap, rank: tile -> metres, by what it is needed }. The tiles of a square come and go
 * together, its shrub leaves last. `has(t)`: in memory or on its way; `asked(t)`: someone waits for it by name, so it comes whatever the cap
 * says; `parts(t)`: what it holds, [[key, bytes]], where a picture that tiles share has one key; `bare(square)`: how many pixels it
 * would be off without its full tiles.
 */
export function chooseTiles(tiles, points, { ring, cap }, { has, asked = () => false, parts, bare = () => 0 }) {
  const list = [], drop = [], want = new Set(), cut = [], seen = new Set(), groups = new Map(), ranks = new Map(), rest = points.some(p => p.later) ? 10 * LATER : 0;
  for (const tile of tiles) {
    if (!hasCentre(tile)) continue;
    if (asked(tile) || tile.alone) { list.push({ tiles: [tile], rank: -1 }); continue; } // nothing stands in for one that is alone
    const of = tile.square ?? tile; let g = groups.get(of); if (!g) groups.set(of, g = { ...nearness(tile, points, ring), base: [], late: [] });
    (tile.late ? g.late : g.base).push(tile);
  }
  for (const [of, { ground, far, later, base, late }] of groups) for (const some of [base, late]) {
    if (!some.length) continue;
    const here = some.some(has), now = far <= ring, near = now || later < Infinity, away = now ? far : near ? later : rest + ground;
    // one whose square would be too rough without it stays
    if (near || (here && (ground <= KEEP * ring || (of !== base[0] && bare(of) > ROUGH)))) list.push({ tiles: some, near, rank: Math.max(0, away - (here ? STEADY : 0)) + (some === late ? 0.5 : 0) });
    else for (const tile of some) if (has(tile)) drop.push({ tile, rank: ground });
  }
  list.sort((a, b) => a.rank - b.rank); drop.sort((a, b) => b.rank - a.rank);
  let bytes = 0, full = false; const over = [];
  for (const { tiles: some, near, rank } of list) {
    const here = some.filter(has), all = near || rank < 0 ? some : here, skip = full && !here.length, mine = []; let more = 0; // past the ring nothing new comes
    if (!skip) for (const tile of all) for (const [key, n] of parts(tile)) if (!seen.has(key)) { seen.add(key); mine.push(key); more += n; }
    // the first that finds no place is the last to be asked for: a small one farther off would come and go. What is in memory stays while it fits
    if (rank >= 0 && (skip || bytes + more > cap)) { full = true; for (const k of mine) seen.delete(k); over.unshift(...here); if (near) cut.push(...some); continue; }
    for (const tile of all) { want.add(tile); ranks.set(tile, rank); } bytes += more;
  }
  return { want, drop: [...drop.map(d => d.tile), ...over], cut, rank: ranks };
}

/**
 * The order in which the tiles of a choice load: by their `rank` in it (chooseTiles), so by what is nearest to the visitor or to the place ahead, and what a view
 * to come needs after that; of two as near the one nearer to `at` ({ x, z }), the place ahead, and to the side `dir` (schedule.js orderTiles). The town, which has no square, comes last.
 * `walker` ({ x, z }): one who walks needs the ground before they reach it. So what its own meshes (`box`) bring within UNDERFOOT of the way from there to `at` comes
 * first, in the order in which they reach it: a square is 160 m wide, and its files go in by what is behind them too.
 */
export function loadOrder(tiles, rank, at, dir = null, walker = null) {
  const last = 20 * LATER, key = new Map(tiles.map(t => [t, rank.get(t) ?? last]));
  if (walker) for (const t of tiles) if (t.box && !t.late) for (let k = 0; k <= 4; k++) { // four steps of the way: 9 m each at a run
    if (boxAway(t.box, walker.x + (at.x - walker.x) * k / 4, walker.z + (at.z - walker.z) * k / 4) <= UNDERFOOT) { key.set(t, Math.min(key.get(t), k - 5)); break; }
  }
  return orderTiles(tiles, at, dir).sort((a, b) => key.get(a) - key.get(b));
}

/** What is left of the tile files on the way to the visitor: GitHub Pages sends them packed (gzip), 50.7 of 100.8 MB on 28 December 2026. */
const PACKED = 0.5;
/** The download of `bytes` of tiles, in words. */
export const downloadOf = bytes => `${Math.max(1, Math.round(bytes * PACKED / 1e6))} MB`;

/**
 * The menu's button for the whole campus: { text, busy }, null when there is nothing left to load. `lite`: the profile; `whole`: every tile is asked for;
 * `paused`: data saver holds the rest back; `share`: of the bytes that are in, 0 to 1; `left`: megabytes to come, as words; `done`: every tile is in; `what`: the place.
 */
export function detailWords({ lite, whole, paused, share, left, done, what = 'campus' }) {
  if (paused && lite) return { text: 'Load more detail', busy: false };
  const all = { text: `Load full ${what} · ${left}`, busy: false };
  if (paused) return all;
  if (done && (whole || !lite)) return null;
  return whole ? { text: `Loading full ${what} · ${Math.round(share * 100)}%`, busy: true } : all;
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

/** What a picture holds on the graphics chip, bytes, with its smaller copies. A sheet of blocks (blocks.js) counts by its pixels too: a phone that reads blocks keeps the same tiles and levels as one that does not, and has the rest free. The page lets it go once it is there (pictures.js). */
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
// what a byte of a tile's file comes to in memory, and a shared picture that nobody has seen yet: the means of the campus's tiles, with their
// pictures as small as a phone's (viewer/fit.js), and as they are
const LEAN = { byte: 7.5, picture: 2.5e6 }, SHARP = { byte: 14.4, picture: 8.5e6 };
/**
 * What a tile that was never in memory may hold, as contentsOf says it. `files`: the sizes of the shared files (manifest `tex`); `keyOf(file)` and
 * `sizes`: as above; `small`: the pictures are a phone's.
 */
export function guessContents(tile, files, keyOf, sizes, small = true) {
  const out = [], mean = small ? LEAN : SHARP; let bytes = tile.bytes;
  for (const f of tile.tex ?? []) if (f.startsWith('geo/')) bytes += files[f] ?? 0; else out.push([keyOf(f), sizes.get(keyOf(f)) ?? mean.picture]);
  return [[tile.file, bytes * mean.byte], ...out];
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

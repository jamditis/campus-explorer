// The lighter levels of the campus's squares (tools/web-export/levels.mjs) in memory, and what each square draws: its full tiles as a
// whole, or in each of its cells of 80 m the coarsest level that nobody can tell from them on this screen. viewer/square-math.js
// says which and what comes next, viewer/world.js brings the files and holds the full tiles. docs/STATE-MACHINES.md "Detail levels"
import * as THREE from 'three';
import { pixelAngle } from './level-math.js';
import { ROUGH, joinSquares, boxAway, pixelsOf, reachOf, drawIn, bareOf, roughOf, asksOf, stepsOf, chooseFiles, comesFirst } from './square-math.js';
import { bytesOf } from './near-math.js';
import { zoomOf } from './shot-math.js';
import { retryWait } from './fetching.js';

const PARALLEL = 3;    // files on their way at once
const UNPACKED = [0, 11, 8, 5]; // what a byte of a file of each level comes to in memory, picture and all, before the file is in: the means of the campus's levels
const DROPS = 4;       // files that leave the memory in one go: all at once after a jump is a long frame

/**
 * @param app the shared app object
 * @param from what world.js does for the levels: `take(f, wanted)` brings file `f` to the chip and resolves with { root, holds }, or with null when nobody waits
 *   for it any more; `add(root)` and `drop(root)`: into the scene, out of the memory; `allIn(square)`: whether its full tiles can stand; `stays(square)`: whether
 *   those that are in stay there; `may()`: whether anything may load now; `cap()`: the bytes that the levels may hold
 */
export function createLevels(app, { take, add, drop, allIn, stays, may, cap }) {
  const { camera, renderer } = app, frustum = new THREE.Frustum(), m4 = new THREE.Matrix4(), box = new THREE.Box3();
  let squares = [], files = [], jobs = new Set(), timer = 0, steps = 0; // steps: how much coarser than what the eye needs the levels are asked for, at the cap (stepsOf)
  /** The angle of a pixel of the picture as it is drawn now, and at the full resolution, which a slow GPU leaves while the view moves (pace.js). */
  const drawn = () => pixelAngle(camera.fov, renderer.domElement.height || 800), full = () => drawn() * (app.look?.scale ?? 1);
  const isIn = s => k => (k ? !!s.files[k - 1].root : allIn(s)), awayOf = s => s.cells.map(c => boxAway(c.box, camera.position));
  const see = () => { camera.updateMatrixWorld(); frustum.setFromProjectionMatrix(m4.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)); };
  const seenOf = s => s.cells.map(({ box: b }) => frustum.intersectsBox(box.set(box.min.set(b[0], b[1], b[2]), box.max.set(b[3], b[4], b[5]))));

  /** Show in each cell what is right for the eye as it is now, of what is in memory. True when something changed. */
  function update() {
    const angle = drawn(), zoom = zoomOf(camera.fov); if (zoom > 1) see(); // a long lens brings only what it looks at nearer
    let changed = false; const show = (o, on) => { if (o && o.visible !== on) { o.visible = on; changed = true; } };
    for (const s of squares) {
      const now = drawIn(s, awayOf(s), zoom > 1 && !seenOf(s).includes(true) ? angle * zoom : angle, isIn(s)); s.cells.forEach((c, i) => { c.now = now[i]; });
      for (const t of s.tiles) show(t.root, now[0] <= 0); // -1, no level is in: the tiles that are, also when some are missing
      for (const f of s.files) if (f.root) { f.root.visible = now.includes(f.k); for (const c of s.cells) show(f.parts.get(c.q), c.now === f.k); }
    }
    return changed;
  }

  /** Which files are to be in memory, seen from here (square-math.js stepsOf, chooseFiles). */
  function plan() {
    see(); const sharp = full(), usual = sharp * zoomOf(camera.fov), most = cap();
    const views = squares.map(s => ({ s, away: awayOf(s), seen: seenOf(s), stays: allIn(s) && stays(s) })), asks = n => views.map(v => asksOf(v.s, v.away, v.seen.includes(true) ? sharp : usual, n, v.stays));
    for (const f of files) f.holds = f.weight ?? [[f.file, f.bytes * UNPACKED[f.k]]];
    steps = most < Infinity ? stepsOf(steps, n => { const a = asks(n); return bytesOf(views.flatMap(({ s }, i) => s.files.filter(f => f.base || a[i].includes(f.k))), f => f.holds); }, most) : 0;
    asks(steps).forEach((levels, i) => {
      const { s, away, seen } = views[i], isThere = isIn(s); s.cells.forEach((c, j) => { c.want = levels[j]; });
      for (const f of s.files) {
        // what a cell draws while the one it asks for is still to come counts as asked for
        const cells = s.cells.flatMap((c, j) => (c.want === f.k ? [j] : [])), used = s.cells.flatMap((c, j) => (c.want === f.k || (c.now === f.k && c.want && !isThere(c.want)) ? [away[j]] : []));
        Object.assign(f, { away: Math.min(...used), spare: Math.min(...away), here: !!(f.root || f.job), seen: f.base ? seen.includes(true) : cells.some(j => seen[j]),
          off: Math.max(0, ...cells.map(j => pixelsOf(s.errors[s.cells[j].now], away[j], sharp))) });
      }
    });
    return chooseFiles(files, most);
  }
  const holdsView = f => f.seen && (f.base || f.off > ROUGH);
  const missing = want => [...want].filter(f => !f.root && !f.job);

  /** Let go of what is to go, and keep PARALLEL files on their way while something is asked for. A failed one waits (fetching.js) and comes again. */
  function pump() {
    clearTimeout(timer); timer = 0; if (!files.length || !may()) return;
    const { want, drop: out } = plan(), now = performance.now(), go = out.filter(f => f.root), next = missing(want), again = Math.min(...next.map(f => f.wait ?? 0).filter(at => at > now));
    for (const f of go.slice(0, DROPS)) { const { root } = f; f.root = f.parts = null; if (update()) app.look?.mapChanged?.(true); drop(root); }
    for (const f of next.filter(f => !(f.wait > now)).sort(comesFirst).slice(0, Math.max(0, PARALLEL - jobs.size))) bring(f);
    if (go.length > DROPS || again < Infinity) timer = setTimeout(pump, go.length > DROPS ? 16 : again - now);
  }
  function bring(f) {
    const mine = jobs, job = f.job = take(f, () => mine === jobs).then(got => {
      if (mine !== jobs || !got) return;
      f.root = got.root; f.weight = got.holds; f.fails = 0; f.parts = new Map(f.root.children.map(o => [+o.name.split('_').pop(), o]));
      for (const o of f.parts.values()) o.visible = false;
      add(f.root);
    }, e => {
      if (mine !== jobs || e.name === 'AbortError') return;
      f.fails = (f.fails ?? 0) + 1; f.wait = performance.now() + retryWait(f.fails); console.warn('level did not load', f.file, e);
    }).then(() => {
      mine.delete(job); if (mine !== jobs) return; f.job = null;
      if (update()) app.invalidate(true); // lazy, so on a slow GPU drawing each level does not hold up the ones behind it
      app.emit('level', { square: f.square, level: f.k }); pump();
    });
    mine.add(job);
  }

  return {
    /** The squares of a new run, from the manifest's `levels`. */
    start(tiles, levels) { squares = joinSquares(tiles, levels); files = squares.flatMap(s => s.files); jobs = new Set(); steps = 0; },
    stop() { clearTimeout(timer); timer = 0; squares = []; files = []; jobs = new Set(); },
    update, pump,
    /** The WebGL context is back, and empty: the files whose shapes had left the page (world.js lendShapes) come again, and the last level stands meanwhile. */
    restore() {
      for (const f of files) { const { root } = f; f.job = null; if (root && !f.base) { f.root = f.parts = null; drop(root); } }
      jobs = new Set(); update(); pump();
    },
    /** Resolves when no file that the view waits for is still to come: each has had its try. `alive()`: whether the run goes on. */
    async viewed(alive) {
      for (; alive(); await (jobs.size ? Promise.race(jobs) : new Promise(r => setTimeout(r, 100)))) {
        pump(); if (may() && !files.some(f => f.job && holdsView(f)) && !missing(plan().want).some(f => holdsView(f) && !f.fails)) return;
      }
    },
    /** Reckon for each square how rough it looks from here (`square.rough`, viewer/schedule.js shownInView): 0 for one that stands and that no file is still to come for, as under the cap of a phone. */
    look() {
      const { want } = plan(), angle = full(), comes = s => s.files.some(f => !f.root && want.has(f)) || s.cells.some(c => c.now < 0);
      for (const s of squares) s.rough = comes(s) ? roughOf(s, awayOf(s), angle, seenOf(s)) : 0;
    },
    /** How many pixels a square would be off from here without its full tiles. */
    bare: s => bareOf(s, awayOf(s), full(), isIn(s)),
    /** Whether something stands in every cell of a square. */
    stands: s => s.cells.every(c => c.now >= 0),
    /** From so many metres on the first level is as good as the full tiles. */
    get reach() { return squares.length ? reachOf(squares[0].errors[1], full()) : 0; },
    get squares() { return squares; },
    /** `in`: files in memory; `loading`: on their way; `waiting`: asked for and not in; `cut`: those that find no place under the `cap`; `held`: bytes. */
    get stats() { const { want, cut } = plan(), here = files.filter(f => f.root); return { in: here.length, loading: jobs.size, waiting: [...want].filter(f => !f.root).map(f => f.file), cut: cut.map(f => f.file), held: chooseFiles(here.map(f => ({ ...f, base: true }))).held, cap: cap() }; },
  };
}

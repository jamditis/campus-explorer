// The lighter levels of the campus's squares (tools/web-export/levels.mjs) in memory, and what each square draws: its full tiles as a
// whole, or in each of its cells of 80 m the coarsest level that nobody can tell from them on this screen. viewer/square-math.js
// says which and what comes next, viewer/world.js brings the files and holds the full tiles. docs/STATE-MACHINES.md "Detail levels"
import * as THREE from 'three';
import { pixelAngle, levelFor } from './level-math.js';
import { ROUGH, joinSquares, boxAway, pixelsOf, reachOf, drawIn, bareOf, roughOf, asksOf, stepsOf, chooseFiles, comesFirst } from './square-math.js';
import { bytesOf, LATER } from './near-math.js';
import { dropOn, isDrop } from './drop.js';
import { zoomOf } from './shot-math.js';
import { retryWait } from './fetching.js';

const PARALLEL = 3, COVERED = 8; // files on their way at once, and while nothing is drawn yet: no frame can be late then, and the line is to be full while the page unpacks
const UNPACKED = [0, 11, 8, 5]; // what a byte of a file of each level comes to in memory, picture and all, before the file is in: the means of the campus's levels
const DROPS = 4;       // files that leave the memory in one go: all at once after a jump is a long frame

/**
 * @param app the shared app object
 * @param from what world.js does for the levels: `take(f, wanted)` brings file `f` to the chip and resolves with { root, holds }, or with null when nobody waits
 *   for it any more; `add(root)` and `drop(root)`: into the scene, out of the memory; `allIn(square)`: whether its full tiles can stand; `stays()`: which
 *   squares keep those that are in, as a function of the square; `may()`: whether anything may load now; `cap()`: the bytes that the levels may hold;
 *   `spare()`: whether something waits for the line, so that no file comes but those that the view on the screen is held for;
 *   `views()`: what is about to be shown (world.js foresee), [{ x, y, z, fov, sees(box), later }]; `only()`: nothing beside the picture and those views counts
 */
export function createLevels(app, { take, add, drop, allIn, stays, may, cap, spare = () => false, views = () => [], only = () => false }) {
  const { camera, renderer } = app, frustum = new THREE.Frustum(), m4 = new THREE.Matrix4(), box = new THREE.Box3();
  let squares = [], files = [], jobs = new Set(), timer = 0, steps = 0; // steps: how much coarser than what the eye needs the levels are asked for, at the cap (stepsOf)
  /** The angle of a pixel of the picture as it is drawn now, and at the full resolution, which a slow GPU leaves while the view moves (pace.js). */
  const angleAt = fov => pixelAngle(fov, renderer.domElement.height || 800), sharpAt = fov => angleAt(fov) * (app.look?.scale ?? 1), drawn = () => angleAt(camera.fov), full = () => sharpAt(camera.fov);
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
    const keeps = stays(), narrow = only(), coming = views().map(v => ({ ...v, angle: sharpAt(v.fov) })), none = s => s.cells.map(() => s.files.at(-1).k);
    const looks = squares.map(s => ({ s, away: awayOf(s), seen: seenOf(s), stays: allIn(s) && keeps(s) }));
    const asks = n => looks.map(v => (narrow && !v.seen.includes(true) ? none(v.s) : asksOf(v.s, v.away, v.seen.includes(true) ? sharp : usual, n, v.stays)));
    for (const f of files) f.holds = f.weight ?? [[f.file, f.bytes * UNPACKED[f.k]]];
    steps = most < Infinity ? stepsOf(steps, n => { const a = asks(n); return bytesOf(looks.flatMap(({ s }, i) => s.files.filter(f => f.base || a[i].includes(f.k))), f => f.holds); }, most) : 0;
    asks(steps).forEach((levels, i) => {
      const { s, away, seen } = looks[i], isThere = isIn(s); s.cells.forEach((c, j) => { c.want = levels[j]; });
      for (const f of s.files) {
        // what a cell draws while the one it asks for is still to come counts as asked for
        // Nobody sees a stand-in while the view is covered: there the last level holds it only where it is the right one, or the right one failed
        const cells = s.cells.flatMap((c, j) => (c.want === f.k ? [j] : [])), used = s.cells.flatMap((c, j) => (c.want === f.k || (c.now === f.k && c.want && !isThere(c.want)) ? [away[j]] : []));
        Object.assign(f, { away: Math.min(...used), later: Infinity, shown: false, spare: Math.min(...away), here: !!(f.root || f.job), seen: f.base ? s.cells.some((c, j) => seen[j] && !(app.covered && c.want && c.want !== f.k && !s.files[c.want - 1].fails)) : cells.some(j => seen[j]),
          off: Math.max(0, ...cells.map(j => pixelsOf(s.errors[s.cells[j].now], away[j], sharp))) });
      }
      for (const v of coming) foresee(s, v);
    });
    return chooseFiles(files, most);
  }
  /**
   * What a view that is about to be shown asks for in square `s`. Where it needs the full tiles those are on their way (near-math.js), and no level is asked for.
   * But round the place the user comes back to (`around`), the last to get room, the first level is, until they are in.
   */
  function foresee(s, v) {
    if (!s.cells.some(c => v.sees(c.box))) return;
    const away = s.cells.map(c => boxAway(c.box, v)), needs = away.map(d => levelFor(d, s.errors, v.angle)); if (needs.includes(0) && (!v.around || allIn(s))) return;
    needs.forEach((k, j) => { const f = s.files[Math.max(1, k) - 1]; if (v.later) f.later = Math.min(f.later, (v.later - 1) * LATER + away[j]); else { f.away = Math.min(f.away, away[j]); f.shown = true; } });
  }
  const holdsView = f => f.seen && (f.base || f.off > ROUGH);
  const lacking = needs => { const { want } = plan(); return files.some(f => !f.root && !f.fails && want.has(f) && needs(f)); };
  const missing = want => [...want].filter(f => !f.root && !f.job);

  /** Let go of what is to go, and keep PARALLEL files on their way while something is asked for. A failed one waits (fetching.js) and comes again. */
  function pump() {
    clearTimeout(timer); timer = 0; if (!files.length || !may()) return;
    const { want, drop: out } = plan(), now = performance.now(), go = out.filter(f => f.root), next = missing(want), again = Math.min(...next.map(f => f.wait ?? 0).filter(at => at > now));
    for (const f of go.slice(0, DROPS)) { const { root } = f; f.root = f.parts = f.letGo = null; if (update()) app.look?.mapChanged?.(true); drop(root); }
    const due = next.filter(f => !(f.wait > now)), most = app.covered ? COVERED : PARALLEL;
    for (const f of (spare() ? due.filter(holdsView) : due).sort(comesFirst).slice(0, Math.max(0, most - jobs.size))) bring(f);
    if (go.length > DROPS || again < Infinity) timer = setTimeout(pump, go.length > DROPS ? 16 : again - now);
  }
  function bring(f) {
    const mine = jobs, job = f.job = take(f, () => mine === jobs).then(got => {
      if (mine !== jobs || !got) return;
      f.root = got.root; f.letGo = got.letGo; f.weight = got.holds; f.fails = 0; f.parts = new Map(f.root.children.map(o => [+o.name.split('_').pop(), o]));
      for (const o of f.parts.values()) o.visible = false;
      add(f.root); if (f.square.files.at(-1).root) for (const g of f.square.files) { g.letGo?.(); g.letGo = null; }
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
      for (const f of files) { const { root } = f; f.job = null; if (root && !f.base) { f.root = f.parts = f.letGo = null; drop(root); } }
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
    /** How many pixels a square would be off from here without its full tiles; beside the picture of a long lens, as with the usual one. */
    bare(s) { const zoom = zoomOf(camera.fov); if (zoom > 1) see(); return bareOf(s, awayOf(s), zoom > 1 && !seenOf(s).includes(true) ? full() * zoom : full(), isIn(s)); },
    /**
     * The first surface of the last level that the ray `caster` (THREE.Raycaster) meets nearer than `far`, in the squares whose full tiles are not all in, or null.
     * Within 1 m of the real one. Until that level is in, a finer one tells: it keeps its shapes in the page so long (`letGo`).
     */
    meet(caster, far) {
      let best = null;
      for (const s of squares) {
        const { parts } = s.files.findLast(f => f.parts && (f.base || f.letGo)) ?? {}; if (!parts || allIn(s)) continue;
        for (const { q, box: b } of s.cells) {
          const o = parts.get(q); if (!o || !caster.ray.intersectsBox(box.set(box.min.set(b[0], b[1], b[2]), box.max.set(b[3], b[4], b[5])).expandByScalar(1))) continue;
          caster.near = 0; caster.far = best?.distance ?? far; const hit = isDrop(caster.ray) ? dropOn(o, caster) : caster.intersectObject(o, true)[0]; if (hit) best = hit;
        }
      }
      return best;
    },
    /** Whether something stands in each square that `sees` (a function of a box) finds, or its last level failed; what is missing is asked for, that level alone, also while `may` holds the others back. */
    ground(sees) {
      const out = squares.filter(s => s.cells.some(c => c.now < 0 && sees(c.box))).map(s => s.files.at(-1)).filter(f => !f.root && !f.fails);
      for (const f of out.filter(f => !f.job).slice(0, Math.max(0, PARALLEL - jobs.size))) bring(f);
      return !out.length;
    },
    /** Whether something stands in every cell of a square. */
    stands: s => s.cells.every(c => c.now >= 0),
    /** From so many metres on the first level is as good as the full tiles; `reachAt(fov)`: with another lens. */
    get reach() { return squares.length ? reachOf(squares[0].errors[1], full()) : 0; },
    reachAt: fov => (squares.length ? reachOf(squares[0].errors[1], sharpAt(fov)) : 0),
    /** Whether a level that a view about to be shown needs (`views`, not the later ones) is still to come. */
    get lacks() { return lacking(f => f.shown); },
    /** The same with the views that come next. */
    get lacksNext() { return lacking(f => f.shown || f.later < LATER); },
    get squares() { return squares; },
    /** `in`: files in memory; `loading`: on their way; `waiting`: asked for and not in; `cut`: those that find no place under the `cap`; `held`: bytes. */
    get stats() { const { want, cut } = plan(), here = files.filter(f => f.root); return { in: here.length, loading: jobs.size, waiting: [...want].filter(f => !f.root).map(f => f.file), cut: cut.map(f => f.file), held: chooseFiles(here.map(f => ({ ...f, base: true }))).held, cap: cap() }; },
  };
}

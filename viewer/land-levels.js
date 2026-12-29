// Lighter levels of the ground round the campus (tools/web-export/land_levels.mjs), on the full profile: each piece of it, a `cell`, is drawn as the
// coarsest one whose bumps nobody can see on this screen (level-math.js). The pieces of the tile itself stay in the scene: a walker stands on
// them, rays and the grass read them, and the minimap shows them. They are drawn where no level is as good, and until one is in.
// Whatever is not drawn is on a layer that no camera shows; its own `visible` is look.js's. docs/STATE-MACHINES.md "Detail levels"
import { levelFor, pixelAngle, landErrors } from './level-math.js';
import { boxAway } from './square-math.js';
import { retryWait } from './fetching.js';

const UNSEEN = 2; // the layer
const show = (parts, on) => { for (const o of parts ?? []) o.layers.set(on ? 0 : UNSEEN); };
/** The meshes under `root` by the number of their cell. What has none is drawn always. */
function byCell(root) {
  const out = new Map();
  root.traverse(o => { const { cell } = o.userData; if (cell === undefined) return; if (!out.has(cell)) out.set(cell, []); o.traverse(m => { if (m.isMesh) out.get(cell).push(m); }); });
  return out;
}

/**
 * @param app the shared app object
 * @param from what world.js does for the land: `tiles()`: those in memory that have levels; `take(tile, f, wanted)` brings file `f` to the chip and resolves with its scene,
 *   or with null when nobody waits for it any more; `add(root)` and `drop(root)`: into the scene, out of the memory; `may()`: whether anything may load now
 */
export function createLand(app, { tiles, take, add, drop, may }) {
  const { camera, renderer } = app;
  const lands = new Map(); let job = null, timer = 0; // lands: tile -> { root, cells, files }
  const angle = () => pixelAngle(camera.fov, renderer.domElement.height || 800), away = c => boxAway(c.box, camera.position);
  const landOf = ({ root, cells, levels }) => {
    const own = byCell(root), files = levels.map(({ file, bytes }, i) => ({ file, bytes, k: i + 1 }));
    return { root, files, cells: cells.map((box, i) => ({ box, errors: landErrors(levels, i), now: 0, want: 0, parts: [own.get(i)] })) }; // parts: the meshes of each level that is in, first the tile's own
  };
  /** What has left the memory takes its levels with it (Load full campus never brings a tile twice, a new run all). */
  function follow() {
    const here = tiles();
    for (const [tile, l] of lands) if (!here.includes(tile) || tile.root !== l.root) { lands.delete(tile); for (const f of l.files) if (f.root) drop(f.root); }
    for (const tile of here) if (!lands.has(tile)) lands.set(tile, landOf(tile));
  }

  /** Draw each piece as is right for the eye as it is now, of what is in memory: one level, always. True when something changed. */
  function update() {
    follow(); const a = angle(); let changed = false;
    for (const { cells } of lands.values()) for (const c of cells) {
      const now = levelFor(away(c), c.errors, a, c.now, k => !!c.parts[k]); if (now === c.now) continue;
      show(c.parts[c.now], false); show(c.parts[now], true); c.now = now; changed = true;
    }
    if (changed) app.look?.landSwapped?.();
    return changed;
  }
  /** The files that some piece asks for, at the full resolution, and that are not in: those that the most pieces ask for first. */
  function missing() {
    const a = angle() * (app.look?.scale ?? 1), out = new Map();
    for (const { cells, files } of lands.values()) for (const c of cells) {
      c.want = levelFor(away(c), c.errors, a, c.want); const f = files[c.want - 1]; if (f && !f.root) out.set(f, (out.get(f) ?? 0) + 1);
    }
    return [...out.keys()].sort((p, q) => out.get(q) - out.get(p));
  }
  /** One file at a time while something is asked for. A failed one waits (fetching.js) and comes again. */
  function pump() {
    clearTimeout(timer); timer = 0; if (job || !may()) return;
    const all = missing(), now = performance.now(), next = all.find(f => !(f.wait > now));
    if (next) bring(next); else if (all.length) timer = setTimeout(pump, Math.min(...all.map(f => f.wait)) - now);
  }
  function bring(f) {
    const [tile, l] = [...lands].find(([, l]) => l.files.includes(f)), wanted = () => lands.get(tile) === l && tile.root === l.root;
    const mine = job = take(tile, f, wanted).then(root => {
      if (!root) return; if (!wanted()) { drop(root); return; }
      for (const [i, parts] of byCell(root)) { show(parts, false); if (l.cells[i]) l.cells[i].parts[f.k] = parts; }
      f.root = root; f.fails = 0; add(root); if (update()) app.invalidate(true);
    }, e => {
      if (e.name === 'AbortError' || !wanted()) return;
      f.fails = (f.fails ?? 0) + 1; f.wait = performance.now() + retryWait(f.fails); console.warn('level of the land did not load', f.file, e);
    }).then(() => { if (mine !== job) return; job = null; pump(); });
  }

  return {
    update, pump,
    stop() { clearTimeout(timer); timer = 0; job = null; lands.clear(); },
    /** For a picture that is kept (the minimap): the tiles' own pieces all over, until the function that this gives is called. */
    whole() {
      const shown = [...lands.values()].flatMap(l => l.cells.filter(c => c.now)), turn = on => { for (const c of shown) { show(c.parts[c.now], !on); show(c.parts[0], on); } };
      turn(true); return () => turn(false);
    },
    /** `cells`: how many pieces draw each level, the tiles' own first; `loading`: files on their way; `waiting`: asked for and not in. */
    get stats() {
      const cells = []; for (const l of lands.values()) for (const c of l.cells) cells[c.now] = (cells[c.now] ?? 0) + 1;
      return { cells: Array.from(cells, n => n ?? 0), loading: job ? 1 : 0, waiting: may() ? missing().map(f => f.file) : [] };
    },
  };
}

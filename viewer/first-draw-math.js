// What is drawn ahead (first-draw.js), and when. No three import, so node --test can run it.
/** What a chip prepares for: the program, the layout of the shape, and how it covers what lies under it. Two things with the same words need one draw. Pure. */
export function kindOf(o, m, program) {
  const g = o.geometry, layout = Object.keys(g.attributes).sort().map(k => { const a = g.attributes[k], d = a.data ?? a; return [k, a.itemSize, a.normalized, d.array?.constructor.name, d.stride ?? 0, a.offset ?? 0]; });
  return [program, layout, g.index && (g.index.array?.constructor.name ?? g.index.type), !!o.isInstancedMesh, !!o.instanceColor, !!o.receiveShadow, o.type, m.side, m.blending, m.transparent, m.depthWrite, m.depthTest, m.depthFunc, m.polygonOffset, m.polygonOffsetFactor, m.polygonOffsetUnits, m.colorWrite, m.alphaToCoverage].join();
}

/** How many kinds go in the next step, after one of `n` that took `ms`: one alone that is slow holds no others up. Pure. */
export const nextStep = (n, ms) => (ms > 60 ? 1 : ms > 30 ? n : Math.min(16, n * 2));

const REST = 0.7;
/**
 * While the cover hides the view no picture is drawn. Each time a tile or a level is in, its kinds are drawn ahead then, beside the downloads. `draw`: createFirstDraw's. Returns drawn(), which the cover asks before
 * it lifts: whether all that was there at its first call has been drawn. True once; the next call is that of the next cover.
 * After that it goes on whenever the walker has stood still for REST seconds, for what came later or stood elsewhere: the next step, or the view from above, then finds it done.
 */
export function drawUnderCover(app, draw) {
  let line = Promise.resolve(), tiles = 0, fresh = false, busy = false, last = null;
  const rests = () => !app.away && app.sinceInput() > REST && !app.gliding && !app.travelling && !app.view.owner;
  const ahead = () => line = line.then(() => draw(() => app.covered || rests()));
  app.on('progress', p => { if (p.tiles !== tiles) { tiles = p.tiles; fresh = true; } });
  app.on('level', () => { fresh = true; });
  app.on('frame', () => { if (!app.covered) last = null; if (!fresh || busy || app.away || !(app.covered || rests())) return; fresh = false; busy = true; ahead().then(all => { busy = false; if (!all) fresh = true; }); });
  return function drawn() {
    if (!last) { const own = last = { done: false }; ahead().then(() => { own.done = true; }); }
    if (!last.done) return false;
    last = null; return true;
  };
}

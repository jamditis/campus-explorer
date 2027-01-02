// The first draw of each kind of thing, out of sight. A shader that is built is not all that a graphics chip needs: its driver puts a program together with
// the layout of a shape and the way it is laid over the picture when the two are first drawn, and the picture waits for that. Here one thing of each kind is drawn
// into a target of one pixel that is like the page's, a few at a time, while the view stands still under a film (ride-film.js hold).
import * as THREE from 'three';

/** What a chip prepares for: the program, the layout of the shape, and how it covers what lies under it. Two things with the same words need one draw. Pure. */
export function kindOf(o, m, program) {
  const g = o.geometry, layout = Object.keys(g.attributes).sort().map(k => { const a = g.attributes[k], d = a.data ?? a; return [k, a.itemSize, a.normalized, d.array?.constructor.name, d.stride ?? 0, a.offset ?? 0]; });
  return [program, layout, g.index && (g.index.array?.constructor.name ?? g.index.type), !!o.isInstancedMesh, !!o.instanceColor, !!o.receiveShadow, o.type, m.side, m.blending, m.transparent, m.depthWrite, m.depthTest, m.depthFunc, m.polygonOffset, m.colorWrite, m.alphaToCoverage].join();
}

/** How many kinds go in the next step, after one of `n` that took `ms`: one alone that is slow holds no others up. Pure. */
export const nextStep = (n, ms) => (ms > 60 ? 1 : ms > 30 ? n : Math.min(16, n * 2));

/** `next()`: a promise of the next picture's turn. Returns draw(wanted): all kinds that show in the scene now and were not drawn before. */
export function createFirstDraw(app, next) {
  const { renderer, scene } = app, gl = renderer.getContext(); let known = new Set();
  renderer.domElement.addEventListener('webglcontextrestored', () => { known = new Set(); });
  /** One pixel that makes the programs the real target makes: three.js gives one for a headset the colours of the page's canvas. */
  function dot() {
    const real = app.look.drawTarget; if (real) { const t = real.clone(); t.setSize(1, 1); return t; }
    return Object.assign(new THREE.WebGLRenderTarget(1, 1, { samples: gl.getParameter(gl.SAMPLES), colorSpace: renderer.outputColorSpace, generateMipmaps: false }), { isXRRenderTarget: true });
  }
  function fresh() {
    const kinds = new Map();
    scene.traverseVisible(o => {
      if (!o.geometry || o.isSprite || o.count === 0) return;
      for (const m of [].concat(o.material)) { if (!m?.visible) continue; const k = kindOf(o, m, renderer.properties.get(m).currentProgram?.id); if (!known.has(k) && !kinds.has(k)) kinds.set(k, o); }
    });
    return kinds;
  }
  function put(things, target) {
    const { children, background, matrixWorldAutoUpdate } = scene, sun = app.look.sun, late = sun.shadow.needsUpdate, was = renderer.getRenderTarget(), lights = [], culled = things.map(o => o.frustumCulled);
    const { calls, triangles, points, lines } = renderer.info.render, kids = things.map(o => o.children);
    scene.traverseVisible(o => { if (o.isLight) lights.push(o); });
    for (const o of things) { o.frustumCulled = false; o.children = []; }
    Object.assign(scene, { children: [...things, ...lights.filter(l => !things.includes(l))], background: null, matrixWorldAutoUpdate: false }); sun.shadow.needsUpdate = false; // the lights stay the scene's own: others would have every program looked up again
    try { renderer.setRenderTarget(target); renderer.render(scene, app.camera); } finally {
      renderer.setRenderTarget(was); Object.assign(scene, { children, background, matrixWorldAutoUpdate }); sun.shadow.needsUpdate = late;
      things.forEach((o, i) => { o.frustumCulled = culled[i]; o.children = kids[i]; }); Object.assign(renderer.info.render, { calls, triangles, points, lines });
    }
  }
  /** When the chip is through with what it was given. */
  async function through() {
    const sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); if (!sync) return;
    const end = performance.now() + 5000;
    do await next(); while (!gl.isContextLost() && gl.getSyncParameter(sync, gl.SYNC_STATUS) !== gl.SIGNALED && performance.now() < end);
    gl.deleteSync(sync);
  }
  return async function draw(wanted = () => true) {
    const kinds = [...fresh()], target = dot(); let n = 4;
    try {
      for (let i = 0; i < kinds.length && wanted() && !gl.isContextLost();) {
        const some = kinds.slice(i, i += n), from = performance.now();
        put([...new Set(some.map(([, o]) => o))], target); for (const [k] of some) known.add(k);
        await through(); n = nextStep(n, performance.now() - from);
      }
    } catch (e) { console.warn('not drawn ahead', e); } finally { target.dispose(); }
    return kinds.length;
  };
}

/** While the cover hides the view nothing is drawn (app.covered). Each time a tile or a level is in, its kinds are drawn ahead then, beside the downloads. Returns ahead(): all that is there now, a promise. */
export function drawUnderCover(app) {
  const draw = createFirstDraw(app, () => new Promise(done => { requestAnimationFrame(done); setTimeout(done, 100); })); let line = Promise.resolve(), tiles = 0, fresh = false, waits = false;
  const ahead = () => line = line.then(() => draw(() => app.covered));
  app.on('progress', p => { if (p.tiles !== tiles) { tiles = p.tiles; fresh = true; } }); app.on('level', () => { fresh = true; });
  app.on('frame', () => { if (!app.covered || !fresh || waits || app.away) return; fresh = false; waits = true; ahead().then(() => { waits = false; }); });
  return ahead;
}

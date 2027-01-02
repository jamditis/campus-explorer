// The first draw of each kind of thing, out of sight. A shader that is built is not all that a graphics chip needs: its driver puts a program together with
// the layout of a shape and the way it is laid over the picture when the two are first drawn, and the picture waits for that. Here one thing of each kind is drawn
// into a target of one pixel that is like the page's, a few at a time, while the cover hides the view (app.covered).
import * as THREE from 'three';
import { kindOf, nextStep } from './first-draw-math.js';

/** The next picture's turn; a hidden tab has none, and goes on by the clock. */
const soonest = () => new Promise(done => { requestAnimationFrame(done); setTimeout(done, 100); });

/** Returns draw(wanted): all kinds that show in the scene now and were not drawn before. Never rejects. */
export function createFirstDraw(app) {
  const { renderer, scene } = app, gl = renderer.getContext(); let known = new Set();
  renderer.domElement.addEventListener('webglcontextrestored', () => { known = new Set(); });
  /** One pixel that makes the programs the real target makes: three.js gives one for a headset the colours of the page's canvas. */
  function dot() {
    const real = app.look.drawTarget; if (real) { const t = real.clone(); t.setSize(1, 1); return t; }
    return Object.assign(new THREE.WebGLRenderTarget(1, 1, { samples: gl.getParameter(gl.SAMPLES), colorSpace: renderer.outputColorSpace, internalFormat: 'RGBA8', generateMipmaps: false }), { isXRRenderTarget: true }); // the format by its name: three.js gives the picture and its samples two different ones else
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
    do await soonest(); while (!gl.isContextLost() && gl.getSyncParameter(sync, gl.SYNC_STATUS) !== gl.SIGNALED && performance.now() < end);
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

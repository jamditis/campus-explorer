// Shader compiles that always settle. three.js renderer.compileAsync polls each material's currentProgram.isReady()
// from a timer; a material whose program is gone by then (its tile unloaded, its material disposed) throws in that
// timer, outside any caller's try, and the promise never settles (#222). Every compile in the viewer goes through
// compileReady instead. No three import: it takes the renderer, so node --test can run it with a stand-in.
import { sliceFor } from './pace.js';

/** Longest wait for a parallel compile, in milliseconds. After it the promise settles anyway: the first draw compiles what is left. */
export const COMPILE_LIMIT = 30000;

/**
 * Compile `scene`'s materials for `camera` (renderer.compile, with the lights of `target` when given) and resolve
 * once every program is ready, has gone, or COMPILE_LIMIT has passed. Never rejects: a failed compile is left to
 * the first draw. Resolves with the number of materials still compiling when it gave up (0 when all were ready).
 * `into`: the render target the scene will be drawn into (null: the page's canvas), because three.js makes a program of
 * its own for a target; left out, the one set now counts.
 */
export function compileReady(renderer, scene, camera, target = null, {
  wait = f => setTimeout(f, 10), now = () => performance.now(), limit = COMPILE_LIMIT, into = undefined,
} = {}) {
  const old = into === undefined ? null : renderer.getRenderTarget(), held = new Map(); // material -> its program
  try {
    if (into !== undefined) renderer.setRenderTarget(into);
    // this compile's own programs: a later compile or draw for another set of lights puts its program in currentProgram
    for (const m of renderer.compile(scene, camera, target)) held.set(m, renderer.properties.get(m).currentProgram);
  } catch { return Promise.resolve(0); } finally { if (into !== undefined) renderer.setRenderTarget(old); }
  const end = now() + limit;
  return new Promise(resolve => {
    const check = () => {
      for (const [material, program] of held) {
        let ready = true;
        // no program, or one three.js has freed (usedTimes 0): nothing to wait for
        try { ready = !program || !renderer.properties.get(material).currentProgram || program.usedTimes === 0 || program.isReady(); } catch { /* gone */ }
        if (ready) held.delete(material);
      }
      if (held.size === 0 || now() >= end) resolve(held.size);
      else wait(check);
    };
    check();
  });
}

/**
 * compileReady for everything under `root` while a film plays: a dozen new shaders asked for at once hold the next picture. One kind of material after
 * the other, and after `most` new shaders (more in a long slice), or a slice of work (pace.js sliceFor), it waits for `pause()`. The browser builds shaders side by side: no more than
 * `flight` kinds are on their way at a time, and all are ready at the end; a caller that gives `flying`, the set of those on their way, waits for it itself. `known`: the kinds that have been asked for; they come together at the end. A kind: a material's type and
 * name, and whether its mesh has copies. `pause` may throw to end it.
 */
export async function compileGently(renderer, root, camera, target, { into, known = new Set(), pause, most = 2, flight = 6, flying = null, now = () => performance.now(), ...rest }) {
  const fresh = new Map(), old = [];
  root.traverse(o => {
    if (!o.material) return;
    const kind = [].concat(o.material).map(m => `${m.type}:${m.name}`).join() + !!o.isInstancedMesh + !!o.instanceColor;
    if (known.has(kind)) old.push(o); else if (fresh.has(kind)) fresh.get(kind).push(o); else fresh.set(kind, [o]);
  });
  const count = () => renderer.info.programs.length, compile = meshes => {
    if (target) target.traverseVisible = f => lights.forEach(f); // three.js walks the whole scene for its lights in each compile; one that stands in for the scene would make it look up every program again
    try { return compileReady(renderer, listOf(meshes), camera, target, { into, now, ...rest }); } finally { if (target) target.traverseVisible = walk; }
  };
  const walk = target?.traverseVisible, lit = () => { const list = []; target?.traverseVisible(o => { if (o.isLight) list.push(o); }); return list; };
  const under = flying ?? new Set(), ask = meshes => { const job = compile(meshes).then(() => under.delete(job)); under.add(job); };
  const room = async () => { if (under.size < flight) return; while (under.size >= flight) await Promise.race(under); lights = lit(); };
  let had = count(), began = now(), slice = sliceFor(0), lights = lit();
  for (const [kind, meshes] of fresh) {
    await room(); ask(meshes); known.add(kind);
    if (count() - had < most + Math.floor(slice / 20) && now() - began < slice) continue;
    const from = now(); await pause(); had = count(); began = now(); slice = sliceFor(began - from); lights = lit();
  }
  if (old.length) { await room(); ask(old); }
  if (!flying) await Promise.all(under);
}
/** What renderer.compile reads of an object: the meshes stay where they are. */
const listOf = meshes => ({ traverse: f => meshes.forEach(f), traverseVisible() {} });

/** `scene` as its shadow map sees it, the `target` of a compile of shadow materials: three.js counts the lights for them too, but knows no fog and no sky there. */
export const shadeOf = scene => Object.assign(Object.create(scene), { fog: null, environment: null });

/**
 * Draws each look under `roots` once, out of sight, while a film plays: a graphics chip makes the last part of a shader, its pipeline, at the first draw, and at a cut to a new
 * place dozens of them hold the picture. One triangle of one mesh for each program and way of drawing it, into one pixel of `into` (null: the page's canvas, which the next picture
 * covers), with the lights of `scene`; `most` draws, then `pause()`, which may throw to end it. `known`: the looks that are drawn already. To be called when their shaders are ready.
 */
export async function drawAhead(renderer, roots, camera, scene, { into = null, known = new Set(), pause, most = 2 }) {
  const list = [], lights = [], keep = { copy({ x, y, z, w }) { this.at = [x, y, z, w]; return this; } }; let n = 0;
  for (const root of roots) root.traverse(o => { if (o.isMesh && o.material && o.geometry?.attributes.position?.count > 2 && !(o.isInstancedMesh && !o.instanceMatrix.count)) list.push(o); });
  for (const mesh of list) {
    const materials = [].concat(mesh.material), groups = Array.isArray(mesh.material) ? mesh.geometry.groups : [{ start: 0, materialIndex: 0 }];
    for (const { start, materialIndex } of groups) {
      const m = materials[materialIndex], program = m && renderer.properties.get(m).currentProgram; if (!program) continue;
      const look = [program.cacheKey, m.side, m.transparent, m.blending, m.depthWrite, m.depthTest, m.alphaToCoverage, m.polygonOffset, mesh.matrixWorld.determinant() < 0].join();
      if (known.has(look)) continue; known.add(look);
      if (n && n % most === 0) await pause(); n++;
      lights.length = 0; scene.traverseVisible(o => { if (o.isLight) lights.push(o); });
      // stand-ins that take all but these from what they stand for: nothing of the scene changes
      const one = Object.create(mesh, { visible: { value: true }, frustumCulled: { value: false }, castShadow: { value: false }, children: { value: [] }, ...(mesh.isInstancedMesh && { count: { value: 1, writable: true } }) });
      const still = { value() {} }, stage = Object.create(scene, { children: { value: [...lights, one] }, background: { value: null }, matrixWorldAutoUpdate: { value: false }, onBeforeRender: still, onAfterRender: still });
      const { autoClear, shadowMap } = renderer, { autoUpdate, needsUpdate } = shadowMap, was = renderer.getRenderTarget(), range = { ...mesh.geometry.drawRange };
      const hole = into?.scissor.toArray(), holed = into ? into.scissorTest : renderer.getScissorTest(); if (!into) renderer.getScissor(keep);
      try {
        renderer.autoClear = false; shadowMap.autoUpdate = shadowMap.needsUpdate = false; mesh.geometry.setDrawRange(start, 3);
        if (into) { into.scissor.set(0, 0, 1, 1); into.scissorTest = true; } else { renderer.setScissor(0, 0, 1, 1); renderer.setScissorTest(true); }
        renderer.setRenderTarget(into); renderer.render(stage, camera);
      } catch (e) { console.warn('not drawn ahead', m.name, e); } finally {
        if (into) { into.scissor.fromArray(hole); into.scissorTest = holed; } else { renderer.setScissor(...keep.at); renderer.setScissorTest(holed); }
        mesh.geometry.setDrawRange(range.start, range.count); renderer.autoClear = autoClear; Object.assign(shadowMap, { autoUpdate, needsUpdate }); renderer.setRenderTarget(was);
      }
    }
  }
  return n;
}

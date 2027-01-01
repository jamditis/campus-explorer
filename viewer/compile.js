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
 * the other, and after `most` new shaders (more in a long slice), or a slice of work (pace.js sliceFor), it waits for them and for `pause()`. `known`: the kinds that have their shaders; they come
 * together at the end. A kind: a material's type and name, and whether its mesh has copies. `pause` may throw to end it.
 */
export async function compileGently(renderer, root, camera, target, { into, known = new Set(), pause, most = 2, now = () => performance.now(), ...rest }) {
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
  let under = [], had = count(), began = now(), slice = sliceFor(0), lights = lit();
  for (const [kind, meshes] of fresh) {
    under.push(compile(meshes)); known.add(kind);
    if (count() - had < most + Math.floor(slice / 20) && now() - began < slice) continue;
    await Promise.all(under); const from = now(); await pause(); under = []; had = count(); began = now(); slice = sliceFor(began - from); lights = lit();
  }
  if (old.length) under.push(compile(old));
  await Promise.all(under);
}
/** What of `root` may need a shader that nothing in `seen` asked for, one mesh for each: all that decides on a shader of ours is in the key. `seen` learns them. */
export function unseen(root, seen) {
  const out = [];
  root.traverse(o => {
    if (!o.material) return;
    const key = [].concat(o.material).map(m => `${m.type}:${m.name}:${m.customProgramCacheKey()}:${m.side}${m.transparent}${m.alphaTest > 0}${m.vertexColors}${m.flatShading}${['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'alphaMap'].map(k => +!!m[k]).join('')}`).join() + !!o.isInstancedMesh + !!o.instanceColor + o.geometry.attributes.color?.itemSize;
    if (!seen.has(key)) { seen.add(key); out.push(o); }
  });
  return listOf(out);
}
/** What renderer.compile reads of an object: the meshes stay where they are. */
const listOf = meshes => ({ size: meshes.length, traverse: f => meshes.forEach(f), traverseVisible() {} });

/** `scene` as its shadow map sees it, the `target` of a compile of shadow materials: three.js counts the lights for them too, but knows no fog and no sky there. */
export const shadeOf = scene => Object.assign(Object.create(scene), { fog: null, environment: null });

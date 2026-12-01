// Shader compiles that always settle. three.js renderer.compileAsync polls each material's currentProgram.isReady()
// from a timer; a material whose program is gone by then (its tile unloaded, its material disposed) throws in that
// timer, outside any caller's try, and the promise never settles (#222). Every compile in the viewer goes through
// compileReady instead. No three import: it takes the renderer, so node --test can run it with a stand-in.

/** Longest wait for a parallel compile, in milliseconds. After it the promise settles anyway: the first draw compiles what is left. */
export const COMPILE_LIMIT = 30000;

/**
 * Compile `scene`'s materials for `camera` (renderer.compile, with the lights of `target` when given) and resolve
 * once every program is ready, has gone, or COMPILE_LIMIT has passed. Never rejects: a failed compile is left to
 * the first draw. Resolves with the number of materials still compiling when it gave up (0 when all were ready).
 */
export function compileReady(renderer, scene, camera, target = null, {
  wait = f => setTimeout(f, 10), now = () => performance.now(), limit = COMPILE_LIMIT,
} = {}) {
  let pending;
  try { pending = renderer.compile(scene, camera, target); } catch { return Promise.resolve(0); }
  const end = now() + limit;
  return new Promise(resolve => {
    const check = () => {
      for (const material of pending) {
        let ready = true;
        try { ready = renderer.properties.get(material).currentProgram?.isReady() ?? true; } catch { /* gone: nothing to wait for */ }
        if (ready) pending.delete(material);
      }
      if (pending.size === 0 || now() >= end) resolve(pending.size);
      else wait(check);
    };
    check();
  });
}

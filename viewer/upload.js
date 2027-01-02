// New things go to the graphics chip in steps. three.js sends a mesh and its pictures in the first frame that draws them: a turn toward squares
// that nobody has seen yet sent 40 MB in one frame, and the view stood still for it. Here all of a tile goes there before the tile joins the scene
// (world.js), a little after each picture. A picture goes by renderer.initTexture, a mesh by one draw out of sight, with one plain material, into
// a target of one pixel: three.js has no other way to send it, and so no shader of the tile is built for it.
import * as THREE from 'three';
import { compileReady } from './compile.js';

/** Bytes after a picture of a view that moves: one picture of 1024 x 1024. In a view that rests a halt is hardly seen: REST. Under a cover (app.covered) and in a hidden tab everything goes at once. */
export const STEP = 4 * 2 ** 20, REST = 4 * STEP;
const STILL_MS = 100;  // so long after a picture the view counts as at rest
const PAUSE_MS = 8;    // between two steps then, so that the page can answer a touch
const LEAST = 2 ** 15, SMALL = 2 ** 12; // what a mesh counts at the least: a thousand little ones are few bytes and much work; SMALL: a part of a page (parts.js), which is less

/** Things wait in line, a job of them at a time, and leave it in steps by size: `costOf(thing)`, 0 for what need not go; `send(things)` sends one step. Pure. */
export function createLine(costOf, send) {
  let jobs = [];
  return {
    get length() { return jobs.length; },
    /** Resolves when all `things` are through, or when `wanted()` says no at their turn. */
    add(things, wanted = () => true) { return new Promise(done => { jobs.push({ things, at: 0, wanted, done }); }); },
    /** The next things in their order, `most` in all; one that is larger goes alone. */
    step(most) {
      const now = new Set(), through = []; let sum = 0;
      for (const job of jobs) {
        for (const wanted = job.wanted(); wanted && job.at < job.things.length; job.at++) {
          const thing = job.things[job.at], cost = now.has(thing) ? 0 : costOf(thing);
          if (now.size && sum + cost > most) break;
          if (cost) { now.add(thing); sum += cost; }
        }
        if (job.wanted() && job.at < job.things.length) break;
        through.push(job);
      }
      jobs = jobs.slice(through.length);
      try { if (now.size) send([...now]); } catch (e) { console.warn('not sent ahead', e); } // the first draw sends it
      for (const { done } of through) done();
    },
    /** Nobody waits any more. */
    clear() { const all = jobs; jobs = []; for (const { done } of all) done(); },
  };
}

/** All that three.js sends for a mesh beside its pictures: the attributes of its shape, its index, the places and colours of its copies. */
const partsOf = o => new Set([...Object.values(o.geometry.attributes), o.geometry.index, o.instanceMatrix, o.instanceColor].filter(Boolean).map(a => a.data ?? a));

/** The line to the chip of `app.renderer`: { send(root, textures, wanted) }, a promise that never rejects. */
export function createUpload(app) {
  const { renderer } = app, canvas = renderer.domElement;
  let there = new WeakSet(); // what this has sent
  // reads what a tile's own material reads, so that a chip that puts an attribute in order at its first use does it now; past the far end of the view, so no pixel is drawn
  const plain = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, vertexShader: `void main() {
    vec4 p = vec4(position + normal + vec3(uv, 0.0), 1.0);
    #ifdef USE_INSTANCING
      p = instanceMatrix * p;
    #endif
    gl_Position = vec4(p.xyz * 1e-9 + vec3(0.0, 0.0, 2.0), 1.0);
  }`, fragmentShader: 'void main() { gl_FragColor = vec4(1.0); }' });
  const room = Object.assign(new THREE.Scene(), { overrideMaterial: plain, matrixWorldAutoUpdate: false }), eye = new THREE.Camera(); eye.layers.enableAll();
  const dot = new THREE.WebGLRenderTarget(1, 1, { depthBuffer: false });
  // its shader is built now: behind those of the first tiles it would wait for 2 s on some drivers, and the page with it
  const one = new THREE.PlaneGeometry(); room.children = [new THREE.Mesh(one, plain), new THREE.InstancedMesh(one, plain, 1)]; compileReady(renderer, room, eye, null, { into: dot }); room.children = [];

  function costOf(o) {
    if (o.run) return o.bytes;
    if (o.userData?.part) { const n = app.parts.costOf(o); return n && Math.max(SMALL, n); }
    if (o.isTexture) return !o.version || !o.image?.width || renderer.properties.get(o).__version === o.version ? 0 : o.image.bytes ?? o.image.width * o.image.height * 4;
    let n = 0; for (const a of partsOf(o)) if (!there.has(a)) n += a.array?.byteLength ?? 0;
    return n && Math.max(LEAST, n);
  }
  function send(things) {
    const meshes = [];
    for (const t of things) if (t.run) t.run(); else if (t.isTexture) renderer.initTexture(t); else if (t.userData.part) app.parts.put(t); else { meshes.push(t); for (const a of partsOf(t)) there.add(a); }
    if (!meshes.length) return;
    const into = renderer.getRenderTarget(), { calls, triangles, points, lines } = renderer.info.render, was = meshes.map(o => [o, o.visible, o.frustumCulled]);
    for (const o of meshes) { o.visible = true; o.frustumCulled = false; }
    room.children = meshes; // not add(): they stay in their tile
    try { renderer.setRenderTarget(dot); renderer.render(room, eye); } finally {
      renderer.setRenderTarget(into); room.children = [];
      for (const [o, visible, culled] of was) { o.visible = visible; o.frustumCulled = culled; }
      Object.assign(renderer.info.render, { calls, triangles, points, lines }); // the counts are the last picture's
    }
  }

  const line = createLine(costOf, send), unseen = () => app.covered || globalThis.document?.hidden;
  let timer = 0, drawnAt = -Infinity;
  function turn(most) {
    if (renderer.getContext().isContextLost()) line.clear(); else line.step(most); // lost: when it is back, the first draw sends everything
    next();
  }
  /** After the next picture (`drawn`), or by the clock when none comes: the loop sleeps, or the tab is hidden. */
  function next() {
    clearTimeout(timer); timer = 0;
    if (line.length) timer = setTimeout(() => turn(unseen() ? Infinity : REST), Math.max(PAUSE_MS, drawnAt + STILL_MS - performance.now()));
  }
  // pictures so far apart that the clock had its turn between two, but for the page, which drew: on a slow machine a tile would wait for a dozen of them
  app.on('drawn', () => { const now = performance.now(), slow = now - drawnAt >= STILL_MS; drawnAt = now; if (line.length) turn(slow ? REST : STEP); });
  canvas.addEventListener('webglcontextrestored', () => { there = new WeakSet(); });

  return {
    /** Everything under `root` and its `textures`, in that order: resolves when the chip has it, or when `wanted()` says that nobody waits for it. */
    send(root, textures = [], wanted) {
      const things = [...textures]; root.traverse(o => { if (o.isMesh) things.push(o); });
      return this.pass(things, wanted);
    },
    /** `things` in the same steps: meshes, textures, and pieces of other work with the chip, { bytes, run }. */
    pass(things, wanted) { const through = line.add(things, wanted); if (unseen()) turn(Infinity); else if (!timer) next(); return through; },
    /** The turn of other work on what arrives, in the same line: after a picture that nothing is sent in, so that no picture waits for both; under a cover and in a hidden tab at once. */
    turn() { return this.pass([{ bytes: REST, run() {} }]); },
    /** `things` now, for one who shares out the time. */
    put(things) { const left = things.filter(costOf); if (left.length) send(left); },
    /** The chip no longer has the shape of mesh `o`. */
    gone(o) { for (const a of partsOf(o)) there.delete(a); },
  };
}

// What of the far country stands outside the land of a place (horizon.js). Pure.

/** The meshes of the far land in context.glb. The full file has it as one mesh of two parts, which three.js names after the shape (TS_), the light one as squares named after their node (BD_). */
export const LAND_NAME = /^(BD|TS)_farfield_/;
/** The names that three.js gives the far land's meshes in the glTF document `gltf` (GLTFLoader: a mesh of one part takes its node's name, the parts of a larger one the shape's), as far as the viewer finds them. */
export const landIn = ({ nodes, meshes }) => nodes.filter(n => n.mesh !== undefined).flatMap(n => { const { name = '', primitives } = meshes[n.mesh]; return primitives.length > 1 ? primitives.map((_, i) => (i ? `${name}_${i}` : name)) : [n.name ?? name]; }).filter(n => LAND_NAME.test(n));

/** Whether (x, z) lies in `box` { x0, z0, x1, z1 }, or within `reach` metres of it (the land of a place goes on that far round it, with round corners: tools/town/far.py). */
export const within = ({ x0, z0, x1, z1, reach = 0 }, x, z) => { const a = Math.max(x0 - x, x - x1), b = Math.max(z0 - z, z - z1); return reach ? Math.hypot(Math.max(a, 0), Math.max(b, 0)) < reach : a < 0 && b < 0; };

/**
 * The corners `index`, `n` to a face, less the faces that reach into `box` (within), or with `over` less those that lie in it altogether, in
 * the same order; `at(i)`: { x, z } of corner i.
 */
export function outside(index, n, at, box, { over = false } = {}) {
  const seen = new Map(), out = new index.constructor(index.length); let k = 0;
  const isIn = i => { let v = seen.get(i); if (v === undefined) { const { x, z } = at(i); seen.set(i, v = within(box, x, z)); } return v; };
  for (let i = 0; i + n <= index.length; i += n) {
    let c = 0; for (let q = 0; q < n; q++) if (isIn(index[i + q])) c++; if (over ? c === n : c) continue;
    for (let q = 0; q < n; q++) out[k++] = index[i + q];
  }
  return out.slice(0, k);
}

/** Where the model's far land lies (context.glb, BD_farfield_3DEP_ortho), and the hole in it where the campus stands: metres of the campus's frame. */
export const LAND = { x0: -1414, z0: -3330, x1: 23336, z1: 17910 }, CAMPUS = { x0: -1950, z0: -1950, x1: 1950, z1: 1950 };
/** The campus's own ground (skirt.glb): while the campus is shown the net keeps out of it, or its wide steps would come up through the ridge. */
export const SKIRT = { x0: -1970, z0: -1970, x1: 1970, z1: 1970 };
/**
 * The net of heights `{ xs, zs, y }` (rows from the north, tools/town/horizon.py) as points and faces, for what the far land leaves open round land of its own
 * in `box` (a place's, or the campus's: SKIRT): a cell that lies in the box, or on the far land, has no faces. It lies `under` metres lower, so that it goes on below the edges of both.
 */
export function netOf({ xs, zs, y }, box, under = 6) {
  const W = xs.length, position = new Float32Array(3 * y.length), index = [], there = (x, z) => within(LAND, x, z) && !within(CAMPUS, x, z);
  y.forEach((h, k) => position.set([xs[k % W], h - under, zs[Math.floor(k / W)]], 3 * k));
  for (let j = 0; j + 1 < zs.length; j++) for (let i = 0; i + 1 < W; i++) {
    const at = [[i, j], [i + 1, j], [i, j + 1], [i + 1, j + 1]].map(([a, b]) => [xs[a], zs[b]]); if (at.every(p => within(box, ...p)) || at.every(p => there(...p))) continue;
    const a = j * W + i, c = a + W; index.push(a, c, a + 1, a + 1, c, c + 1); // seen from above
  }
  return { position, index: new Uint16Array(index) };
}

// Where a visitor on foot sees into nothing. From spots along the walking paths, rays go down from eye height; a ray
// that meets no surface has found a hole: ground that was cut and not put back, a wall that stops short over a void.
// An arch, a fence, a bridge or an open door still ends on ground or a wall. Triangles are in the model frame
// (x east, y north, z up); a path graph is viewer/paths*.json, whose nodes are the viewer's x and z (z = -north).
// Needs the page's import map (tests/three-hook.mjs).
import * as THREE from '../../vendor/three.module.js';
import { MeshBVH } from '../../vendor/three-mesh-bvh.module.js';

export const EYE = 1.65;
const SPOT = 4; // metres: one spot in each square of this side along the paths
const HEAD = 2; // metres clear over a floor that somebody stands on
const STEEP = 5, FLAT = 59, TURN = 3, DIP = 2; // degrees: rays from 5 to 59 below level, every 2, all round every 3
const NEAR = 0.3; // metres: a ray that stops this soon starts inside a thing
const ONE = 3; // metres: rays that end on nothing this near each other are one hole

/** [x, north] of one spot in each square along the walks (the middle of a street is not walked). */
export function spots(graph) {
  const n = graph.nodes, cells = new Map();
  for (const [a, b, flags] of graph.edges) {
    if (flags & 4 && !(flags & 8)) continue;
    const ax = n[2 * a], ay = -n[2 * a + 1], bx = n[2 * b], by = -n[2 * b + 1], k = Math.max(1, Math.floor(Math.hypot(bx - ax, by - ay)));
    for (let i = 0; i <= k; i++) {
      const x = ax + (bx - ax) * i / k, y = ay + (by - ay) * i / k, key = `${Math.floor(x / SPOT)},${Math.floor(y / SPOT)}`;
      if (!cells.has(key)) cells.set(key, [x, y]);
    }
  }
  return [...cells.values()];
}

/** The triangles (9 numbers each) ready for rays. */
export function world(positions) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  return new MeshBVH(g, { indirect: true, verbose: false });
}

const ray = new THREE.Ray(), DOWN = new THREE.Vector3(0, 0, -1);

/** The heights at [x, y] where somebody stands: ground that looks up with headroom, each with its triangle. */
export function floors(bvh, ground, [x, y]) {
  ray.origin.set(x + 0.0013, y + 0.0017, 1000); ray.direction.copy(DOWN); // off the seams of the tiles
  const hits = bvh.raycast(ray, THREE.DoubleSide).sort((a, b) => a.distance - b.distance), out = [];
  hits.forEach((h, i) => {
    const z = h.point.z;
    if (!ground[h.faceIndex] || h.face.normal.z < 0.5 || (out.length && out.at(-1).z - z < 0.5)) return;
    if (!hits.slice(0, i).some(q => q.point.z > z + 0.1 && q.point.z < z + HEAD)) out.push({ z, face: h.faceIndex });
  });
  return out;
}

const DIRS = [];
for (let turn = 0; turn < 360; turn += TURN) for (let dip = STEEP; dip <= FLAT; dip += DIP) {
  const a = turn * Math.PI / 180, q = dip * Math.PI / 180, far = EYE / Math.tan(q);
  DIRS.push([new THREE.Vector3(Math.cos(q) * Math.cos(a), Math.cos(q) * Math.sin(a), -Math.sin(q)), Math.cos(a) * far, Math.sin(a) * far]);
}

/** The holes seen from `at` (spots): {x, y, z (where the floor would be), rays, spots, eye, face}, most rays first.
 * `eye` and `face` are those of the spot that saw the most of the hole. */
export function holes(bvh, ground, at) {
  const cells = new Map(), out = [];
  const join = (x, y) => {
    const i = Math.round(x / ONE), j = Math.round(y / ONE);
    for (let di = -1; di <= 1; di++) for (let dj = -1; dj <= 1; dj++) {
      for (const h of cells.get(`${i + di},${j + dj}`) ?? []) if (Math.hypot(h.x - x, h.y - y) <= ONE) return h;
    }
    const h = { x, y, rays: 0, spots: 0, best: 0 };
    (cells.get(`${i},${j}`) ?? cells.set(`${i},${j}`, []).get(`${i},${j}`)).push(h);
    out.push(h);
    return h;
  };
  for (const spot of at) for (const floor of floors(bvh, ground, spot)) {
    ray.origin.set(spot[0], spot[1], floor.z + EYE);
    let inside = 0;
    const open = [];
    for (const [d, dx, dy] of DIRS) {
      ray.direction.copy(d);
      const h = bvh.raycastFirst(ray, THREE.DoubleSide);
      if (!h) open.push([spot[0] + dx, spot[1] + dy]);
      else if (h.distance < NEAR) inside++;
    }
    if (inside > DIRS.length / 10) continue; // the eye is inside a thing
    const here = new Map();
    for (const [x, y] of open) { const h = join(x, y); here.set(h, (here.get(h) ?? 0) + 1); }
    for (const [h, n] of here) {
      h.rays += n; h.spots++;
      if (n > h.best) Object.assign(h, { best: n, z: floor.z, eye: [spot[0], spot[1], floor.z + EYE], face: floor.face });
    }
  }
  return out.map(({ best, ...h }) => h).sort((a, b) => b.rays - a.rays || a.x - b.x);
}

// A hole of SEEN rays or more is new when no known one lies within SAME metres. A known one is gone when fewer than
// KNOWN rays end there: between the two counts a hole at the limit neither fails a build nor leaves the list.
export const SEEN = 12, KNOWN = 4, SAME = 4;

/** {fresh, gone}: `found` from holes(), `known` [[x, north], ...]. */
export function judge(found, known) {
  const near = (h, [x, y]) => Math.hypot(h.x - x, h.y - y) <= SAME;
  return {
    fresh: found.filter(h => h.rays >= SEEN && !known.some(k => near(h, k))),
    gone: known.filter(k => !found.some(h => h.rays >= KNOWN && near(h, k))),
  };
}

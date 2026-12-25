// Whether a detail level of a square is as near to the full tiles as it says (levels.mjs): the distance from points on one to the other, both ways,
// and the vertices on the lines between the cells, which the cells on both sides must have. The rays for the windows are here too. Needs three.js
// and three-mesh-bvh, both the viewer's own copies.
import { register } from 'node:module';
import { GRID, Places, dot, grid, normal, piecesOf, sets } from './level_geom.mjs';

register('../../tests/three-hook.mjs', import.meta.url); // the page's import map
const THREE = await import('three'), { MeshBVH } = await import('../../vendor/three-mesh-bvh.module.js');

const SURE = 0.3; // the cosine between two normals from which on one can stand for the other

/** The triangles of some meshes { P, I } as one flat list of corners. */
export function soup(meshes) {
  const out = new Float32Array(meshes.reduce((s, m) => s + m.I.length, 0) * 3); let n = 0;
  for (const { P, I } of meshes) for (const v of I) { out[n++] = P[v * 3]; out[n++] = P[v * 3 + 1]; out[n++] = P[v * 3 + 2]; }
  return out;
}
/**
 * A search tree over a soup: `near(p, far)` the distance from a place, `ray(from, to, far)` the distance to the first triangle that way, `hit` the same
 * as { distance, corner }, `corner` the number of a corner of it in the soup, or null, and `facing(p, own, far)` the normal of the nearest triangle, as
 * long as `own` and to the same side, or `own` where the two differ too much to say.
 */
export function treeOf(corners) {
  if (!corners.length) return { near: (p, far) => far, ray: (from, to, far) => far, hit: () => null, facing: (p, own) => own };
  const geometry = new THREE.BufferGeometry(); geometry.setAttribute('position', new THREE.BufferAttribute(corners, 3));
  const tree = new MeshBVH(geometry), found = {}, p = new THREE.Vector3(), ray = new THREE.Ray();
  const hit = (from, to, far) => {
    ray.origin.fromArray(from); ray.direction.fromArray(to); const h = tree.raycastFirst(ray, THREE.DoubleSide, 0, far);
    return h && { distance: h.distance, corner: geometry.index.array[h.faceIndex * 3] };
  };
  return {
    near: (at, far) => tree.closestPointToPoint(p.fromArray(at), found, 0, far)?.distance ?? far,
    facing(at, own, far) {
      const face = tree.closestPointToPoint(p.fromArray(at), found, 0, far)?.faceIndex; if (face === undefined) return own;
      const [a, b, c] = [0, 1, 2].map(k => { const v = geometry.index.array[face * 3 + k] * 3; return [corners[v], corners[v + 1], corners[v + 2]]; }),
        n = normal(a, b, c);
      const d = dot(n, own), long = Math.hypot(...n), size = Math.hypot(...own);
      return Math.abs(d) > SURE * long * size ? n.map(v => v * size / long * Math.sign(d)) : own;
    },
    hit, ray: (from, to, far) => hit(from, to, far)?.distance ?? far,
  };
}

const SKIN = { size: 1, deep: 0.15, tone: 0.1, share: 0.4, looks: 8 }; // metres; metres; a step of tone; of the area looked at; triangles
/**
 * Marks the pieces that lie as a skin on something of another colour (the tiles of a roof on their white body, 3 cm apart): `skin`, true or false.
 * `toneAt(corner)` is the tone at a corner of the soup that `hit` looks at; pieces smaller than `least` metres are none.
 */
export function skins({ P, A }, pieces, hit, toneAt, least = SKIN.size) {
  for (const q of pieces) {
    if (q.size < least) { q.skin = false; continue; }
    const at = [0, 1, 2], faces = Array.from({ length: q.I.length / 3 }, (_, t) => at.map(k => q.I[t * 3 + k])).map(v => {
      const p = v.map(i => [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]]), n = normal(...p); return { v: v[0], p, n, area: Math.hypot(...n) };
    }).sort((a, b) => b.area - a.area).slice(0, SKIN.looks);
    let all = 0, on = 0;
    for (const { v, p, n, area } of faces) {
      const mid = at.map(k => (p[0][k] + p[1][k] + p[2][k]) / 3), to = n.map(x => x / (area || 1)); all += area;
      const under = [1, -1].some(s => {
        const h = hit(mid.map((x, k) => x + to[k] * s * 0.003), to.map(x => x * s), SKIN.deep), other = h && toneAt(h.corner);
        return other && at.some(k => Math.abs(other[k] - A[v * 3 + k]) > SKIN.tone);
      });
      if (under) on += area;
    }
    q.skin = on >= SKIN.share * all && all > 0;
  }
}

/**
 * A mark for each vertex of the sheets that belong to a skin: 1, or 0. Pieces that touch have one mark, 0 if one of them is no skin, for two
 * marks are simplified apart and a gap could open between them.
 */
export function skinMarks(sheet, cells, hit, toneAt) {
  const { P } = sheet, pieces = cells.flatMap(I => piecesOf(sheet, I)), places = new Places(P.length / 3); skins(sheet, pieces, hit, toneAt);
  const at = Uint32Array.from({ length: P.length / 3 }, (_, v) => places.of(grid(P[v * 3]), grid(P[v * 3 + 1]), grid(P[v * 3 + 2]))), touch = sets(places.n);
  for (const { I } of pieces) for (const v of I) touch.join(at[I[0]], at[v]);
  const none = new Set(pieces.filter(q => !q.skin).map(q => touch.find(at[q.I[0]]))), out = new Uint8Array(P.length / 3);
  for (const { I } of pieces) if (!none.has(touch.find(at[I[0]]))) for (const v of I) out[v] = 1;
  return out;
}

/** `n` places spread evenly over the surface of a soup, the same ones for the same soup. */
export function spread(corners, n) {
  const nt = corners.length / 9, sum = new Float64Array(nt + 1), out = []; let seed = 1;
  const next = () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 4294967296; };
  for (let t = 0; t < nt; t++) {
    const o = t * 9, u = [0, 1, 2].map(k => corners[o + 3 + k] - corners[o + k]), v = [0, 1, 2].map(k => corners[o + 6 + k] - corners[o + k]);
    sum[t + 1] = sum[t] + Math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]);
  }
  for (let i = 0; nt && i < n; i++) {
    const a = next() * sum[nt]; let lo = 0, hi = nt; while (lo < hi - 1) { const m = (lo + hi) >> 1; if (sum[m] <= a) lo = m; else hi = m; }
    let r = next(), s = next(); if (r + s > 1) { r = 1 - r; s = 1 - s; }
    const o = lo * 9; out.push([0, 1, 2].map(k => corners[o + k] + r * (corners[o + 3 + k] - corners[o + k]) + s * (corners[o + 6 + k] - corners[o + k])));
  }
  return out;
}
/** The share of `n` places on a soup that are farther than `err` from a tree's triangles. */
export function shareFar(corners, tree, err, n = 30000) {
  const points = spread(corners, n); return points.length ? points.filter(p => tree.near(p, err * 1.01 + 0.001) > err).length / points.length : 0;
}

const keyOf = (P, v) => [0, 1, 2].map(k => Math.round(P[v * 3 + k] / GRID)).join();
/** The places on the line where the coordinate `axis` is 0, of the meshes of one side, as a set of keys. */
export function rim(meshes, axis) {
  const out = new Set();
  for (const { P, I } of meshes) for (const v of I) if (Math.abs(P[v * 3 + axis]) < GRID / 2) out.add(keyOf(P, v));
  return out;
}
const LINES = [[0, 0, 1], [0, 2, 3], [2, 0, 2], [2, 1, 3]]; // the axis across each line between two cells, and those cells
/**
 * The places on the lines between the cells that a level lost: what two cells of the full tiles share there (`was`), each of the two must have
 * in the level too (`is`), or a gap opens between them. Both are lists of four lists of meshes, by cell.
 */
export function lostRims(was, is) {
  const out = [];
  for (const [axis, a, b] of LINES) {
    const other = rim(was[b], axis), shared = [...rim(was[a], axis)].filter(k => other.has(k));
    for (const cell of [a, b]) { const have = rim(is[cell], axis); for (const k of shared) if (!have.has(k)) out.push([cell, k]); }
  }
  return out;
}
/** The places of the vertices `ends` of a mesh that the level `is`, four lists of meshes, lost: the next square has them at its side of the outer line. */
export function lostEnds({ P }, ends, is) {
  const have = new Set(); for (const m of is.flat()) for (const v of m.I) have.add(keyOf(m.P, v));
  return ends.map(v => keyOf(P, v)).filter(k => !have.has(k)).map(k => ['end', k]);
}

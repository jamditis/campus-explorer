// What farcut.mjs drops: pure rules, no dependencies, unit-tested from node --test. build_web.sh copies this file next
// to farcut.mjs before it runs it. Frame: model metres, x east, y grid north, z up.

/**
 * True when every corner of the triangles (9 numbers each, model frame) lies farther than `dist` from the
 * origin in plan. Corners, not the bounding box: a mesh of towers joined along an arc has a box that
 * reaches far nearer the campus than any of its parts.
 */
export function beyond(tris, dist) {
  if (!tris.length) return false;
  for (let i = 0; i < tris.length; i += 3) if (Math.hypot(tris[i], tris[i + 1]) <= dist) return false;
  return true;
}

/** The flat stand-in of the city that farcut.mjs made until December 2026. */
export const OLD = 'BD_skyline_silhouette_STANDIN';
const GROUND = /terrain|DTM|ground|farfield|3DEP|skirt|apron|ortho|road|street/i;
/** Whether a mesh (its node's name, its own, its triangles) goes, now that the city has a file of its own. */
export function goes(node, mesh, tris, dist) {
  return node === OLD || (!GROUND.test(node) && !GROUND.test(mesh) && beyond(tris, dist));
}

/**
 * What models/main/plain.glb (tools/skyline/plain.py) draws from the real outlines and heights: the four radio masts, the
 * two apartment towers at the edge of the campus square, and past that square (EDGE metres from the middle, plain.py)
 * every house, of which the context tile has plain boxes along a few bearings (instanced boxes and roofs that the
 * export names `Cube.005`, `HG2_roof_fixed`: isProxy, by mesh name, for instanced meshes only).
 */
export const EDGE = 1985;
export const replaced = name => /^MID_(WPAT_tower|Country_Club_Towers)/.test(name);
export const isProxy = name => /^(Cube(\.?\d{3})?$|H[A-Z]\d?_roof_fixed)/.test(name);
/**
 * The larger of those two apartment towers stands in far_houses.glb too, as one plain house: its outline with a metre round it,
 * model metres [x0, y0, x1, y1]. `clearOf`: the index (three corners a triangle) without the triangles that lie in it whole;
 * `at` gives a corner's place [x, y].
 */
export const TWICE = [1793, -1209, 1888, -1173];
export function clearOf(index, at, [x0, y0, x1, y1] = TWICE) {
  const out = [], inside = i => { const [x, y] = at(i); return x > x0 && x < x1 && y > y0 && y < y1; };
  for (let t = 0; t < index.length; t += 3) if (![0, 1, 2].every(k => inside(index[t + k]))) out.push(index[t], index[t + 1], index[t + 2]);
  return out;
}
/** Which instances of the plain boxes stay: those in the campus square. `at`: their places, model metres [x, y]. */
export const inSquare = at => at.flatMap(([x, y], i) => (Math.max(Math.abs(x), Math.abs(y)) <= EDGE ? [i] : []));

/**
 * Far-field filler the viewer never draws: `look.js` (FILLER) hides these meshes when they come from the
 * context tile, because they float above the exported skirt (the canopy carpet, its trunks, the 1,300-triangle
 * street-tree crowns). Same rule, by glTF mesh name (three.js drops the dot from `Icosphere.001`).
 */
export function isFiller(name) {
  return /^(WS62_crown_|MID_street_trunk|Icosphere\.?001$)/.test(name);
}

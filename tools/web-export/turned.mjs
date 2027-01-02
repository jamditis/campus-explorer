// Pure part of turn_ground.mjs: no triangle of the ground is black because its corners' light directions (normals) look
// away from the side it shows. The renderer turns the normal of a back that it sees, so a triangle stored the other way
// round than its normals say is black from both sides. Unit-tested from node --test.

/** A triangle is turned round when its corners' normals look away from it by more than this on the mean (a cosine: about a degree past its plane). */
export const AWAY = 0.02;
/** Square metres: a smaller triangle is under a pixel, and not worth a corner of its own. */
export const LEAST = 1e-4;

const dot = (u, v) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2];

/**
 * Points P in metres, their unit normals N in the same frame, and the triangles `tris` over them (corner indices). Each triangle
 * that faces against its normals is stored the other way round; a corner that still looks away from its triangle gets
 * the mean of that triangle's other normals, as a copy. Returns the triangles, how many were `turned`, and the
 * `copies`, numbered from P.length on: { from, of }, the corner each stands for and the corners whose normals it means.
 */
export function turned(P, N, tris) {
  const out = [...tris], copies = [], at = new Map(); let n = 0;
  for (let t = 0; t < out.length; t += 3) {
    const [a, b, c] = [out[t], out[t + 1], out[t + 2]], u = [0, 1, 2].map(k => P[b][k] - P[a][k]), v = [0, 1, 2].map(k => P[c][k] - P[a][k]);
    const f = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], size = Math.hypot(...f); if (!size) continue;
    let to = [a, b, c].map(i => dot(f, N[i]) / size);
    if (to[0] + to[1] + to[2] < -3 * AWAY) { out[t + 1] = c; out[t + 2] = b; to = [-to[0], -to[2], -to[1]]; n++; }
    const own = [out[t], out[t + 1], out[t + 2]], good = own.filter((_, k) => to[k] > 0); if (good.length === 3 || !good.length || size / 2 < LEAST) continue;
    to.forEach((d, k) => {
      if (d > 0) return; const key = [own[k], ...good].join();
      if (!at.has(key)) { at.set(key, P.length + copies.length); copies.push({ from: own[k], of: good }); }
      out[t + k] = at.get(key);
    });
  }
  return { tris: out, turned: n, copies };
}

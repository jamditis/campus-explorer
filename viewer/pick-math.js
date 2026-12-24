// Pure. How far past the edges of the picture a pick of trees and plants looks (trees.js), and until when it holds.
//
// The meshes near the eye are picked by the view, for they are the triangles; writing them again for each picture would be dear. So a pick takes
// what stands in a view opened wider to all sides, and more the way the camera turns, and some metres round that; it holds as long as the picture lies inside. The moment
// a part of the picture leaves it, and before that picture is drawn, comes the next one: nothing at the edge is ever missing.
// A view is { l, r, u, d }: how far it opens to the left, right, up and down, as tangents. `e`, `was`, `now`: the elements of three.js matrices.

/** So far past every edge (rad); so long ahead of a turn (s): what the camera turns until about the next pick. */
export const EDGE = 3 * Math.PI / 180;
/** So far beside the view a pick still takes what stands there (m), for an eye that goes sideways or back: some steps, and more where the nearest of all that it picks from is `near` metres off. */
export const spareOf = near => 1.5 + 0.05 * Math.min(100, Math.max(0, near));
const AHEAD_S = 0.25, STEPS = 4, TURN = Math.PI / 4, MOST = 80 * Math.PI / 180; // the lead goes in so many steps, no farther than TURN, and ends where a corner of the picture would come MOST off the middle

/** The view of a projection matrix, null for a parallel one. */
export const openOf = e => (e[15] ? null : { l: (1 - e[8]) / e[0], r: (1 + e[8]) / e[0], u: (1 + e[9]) / e[5], d: (1 - e[9]) / e[5] });
const corners = o => [[-o.l, -o.d], [o.r, -o.d], [-o.l, o.u], [o.r, o.u]].map(([x, y]) => [x, y, -1]);
/** Row `i`, column `j` of the turn from a camera at `was` to one at `now`: it takes a way in the new frame to the old one. */
const turn = (was, now, i, j) => was[i * 4] * now[j * 4] + was[i * 4 + 1] * now[j * 4 + 1] + was[i * 4 + 2] * now[j * 4 + 2];

/** How a camera turned from the world matrix `was` to `now`: the axis in its own frame, as long as the angle (rad). To the left and up are positive (y, x). */
export function turnOf(was, now) {
  const R = (i, j) => turn(was, now, i, j), a = [R(2, 1) - R(1, 2), R(0, 2) - R(2, 0), R(1, 0) - R(0, 1)], s = Math.hypot(...a) / 2, angle = Math.atan2(s, (R(0, 0) + R(1, 1) + R(2, 2) - 1) / 2);
  return s < 1e-9 ? [0, 0, 0] : a.map(v => v / 2 / s * angle);
}
/** `v` turned about the axis `w`, by its length. */
function turned(v, w) {
  const a = Math.hypot(...w); if (a < 1e-9) return v;
  const k = w.map(c => c / a), c = Math.cos(a), s = Math.sin(a), d = (k[0] * v[0] + k[1] * v[1] + k[2] * v[2]) * (1 - c);
  return [v[0] * c + (k[1] * v[2] - k[2] * v[1]) * s + k[0] * d, v[1] * c + (k[2] * v[0] - k[0] * v[2]) * s + k[1] * d, v[2] * c + (k[0] * v[1] - k[1] * v[0]) * s + k[2] * d];
}
/** `open` made wider for a camera that turns at `rate` (turnOf, a second): it holds every picture on the way that is still to come. */
export function widen(open, rate) {
  const ahead = Math.min(AHEAD_S, TURN / Math.max(1e-9, Math.hypot(...rate))), out = { ...open }, far = Math.tan(MOST), wider = t => Math.tan(Math.min(MOST, Math.atan(t) + EDGE));
  for (let i = 1; i <= STEPS; i++) {
    const at = corners(open).map(c => turned(c, rate.map(v => v * ahead * i / STEPS))), t = at.map(([x, y, z]) => [x / -z, y / -z]);
    if (at.some(([, , z]) => z >= 0) || t.some(([x, y]) => Math.abs(x) > far || Math.abs(y) > far)) break;
    for (const [x, y] of t) { out.l = Math.max(out.l, -x); out.r = Math.max(out.r, x); out.d = Math.max(out.d, -y); out.u = Math.max(out.u, y); }
  }
  return { l: wider(out.l), r: wider(out.r), u: wider(out.u), d: wider(out.d) };
}
/**
 * Whether the picture of a camera at `now` that opens `open` shows nothing that a pick from one at `was` for the view `wide` has left out. That pick took what stands up to `spare` metres beside
 * the view too, and nothing that it picked from stood nearer to its eye than `near` metres. An eye that goes the way it looks takes its picture along inside the old one.
 */
export function holds(wide, was, now, open, near = 0, spare = 0) {
  const d = [12, 13, 14].map(i => now[i] - was[i]), clear = Math.max(0, Math.min(1e6, near) - Math.hypot(...d)), gone = [0, 1, 2].map(i => was[i * 4] * d[0] + was[i * 4 + 1] * d[1] + was[i * 4 + 2] * d[2]);
  const at = corners(open).map(c => { const n = Math.hypot(...c); return [0, 1, 2].map(i => (turn(was, now, i, 0) * c[0] + turn(was, now, i, 1) * c[1] + turn(was, now, i, 2) * c[2]) / n); });
  // each side of the old view, by its normal outward, and its back: no corner of the picture may lead out of it, and what the eye itself has gone past it is made up for `clear` metres on
  return [[1, 0, wide.r], [-1, 0, wide.l], [0, 1, wide.u], [0, -1, wide.d], [0, 0, 1]].every(([x, y, z]) => {
    const n = Math.hypot(x, y, z), out = ([a, b, c]) => (x * a + y * b + z * c) / n, most = Math.max(...at.map(out));
    return most <= 0 && out(gone) + most * clear <= spare;
  });
}

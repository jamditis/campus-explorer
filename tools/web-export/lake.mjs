// Pure geometry for lakes.mjs: the shore and the dam of a lake as one strip along its outline, its surface, and the gatehouse that stands in the
// reservoir. Model frame: x east, y north, z up, metres. Unit-tested in tests/lake.test.mjs.
import { triangulate } from './raise.mjs';

/** The shore where there is no dam: metres out from the water's edge and metres over the water. A low rim, so the water never hangs over lower land; land that is higher hides it. */
export const SHORE = [[0, 0.2], [0.6, 0.25], [1.2, 0.25], [1.6, 0.15], [2.2, -0.15], [3, -0.6], [5, -1.6]];
const STEP = 5, UNDER = 0.4, LEAN = 1.8, REACH = 1.5, SINK = 0.03, DEEPER = 0.09; // metres along the shore between two rows; how far the bank goes on under the water; its run for each metre up, and the most (more would fold over at a corner); how far its top lies under the land that it meets, and each row behind it more

const at = (ring, i) => ring[(i + ring.length) % ring.length];
const smooth = t => { const x = Math.min(1, Math.max(0, t)); return x * x * (3 - 2 * x); };

/** Points along the closed, anticlockwise `ring`, at every corner and at most `step` apart: { x, y, s (metres from the start), n: [x, y] (out of the ring, long enough to keep a parallel line parallel at a corner) }. */
export function along(ring, step = STEP) {
  const out = []; let s = 0;
  ring.forEach((a, i) => {
    const b = at(ring, i + 1), z = at(ring, i - 1), len = Math.hypot(b[0] - a[0], b[1] - a[1]), n = [(b[1] - a[1]) / len, -(b[0] - a[0]) / len];
    const back = Math.hypot(a[0] - z[0], a[1] - z[1]), m = [(a[1] - z[1]) / back, -(a[0] - z[0]) / back], q = [n[0] + m[0], n[1] + m[1]], k = Math.min(1.5, 2 / Math.max(0.5, q[0] ** 2 + q[1] ** 2));
    out.push({ x: a[0], y: a[1], s, n: [q[0] * k, q[1] * k] });
    const parts = Math.ceil(len / step); for (let j = 1; j < parts; j++) out.push({ x: a[0] + (b[0] - a[0]) * j / parts, y: a[1] + (b[1] - a[1]) * j / parts, s: s + len * j / parts, n });
    s += len;
  });
  return out;
}

/** How much of the dam stands at each of `points` (along): 1 on it, falling to 0 over its `taper` inside both ends. */
export function damAt(points, dam, length) {
  if (!dam) return points.map(() => 0);
  const near = p => points.reduce((m, q) => (Math.hypot(q.x - p[0], q.y - p[1]) < Math.hypot(m.x - p[0], m.y - p[1]) ? q : m)).s, [a, b] = [near(dam.from), near(dam.to)];
  const span = (from, to) => (to - from + length) % length, whole = Math.min(span(a, b), span(b, a)), start = span(a, b) <= span(b, a) ? a : b; // the shorter way round
  return points.map(p => { const d = span(start, p.s); return d > whole ? 0 : smooth(Math.min(d, whole - d) / dam.taper); });
}

/**
 * The bank round a lake, one strip: { P: [[x, y, z]], tris } (facing up). From under the water it climbs to the land at the outline (`land(x, y)`: the
 * height there, or null), and goes on outward as the shore's low rim or the dam, whose foot runs in under the land.
 * Behind the outline the strip follows the land from below, so that no gap between the two shows what is behind.
 */
export function bank({ ring, level, dam }, land) {
  const pts = along(ring), length = pts.at(-1).s + Math.hypot(ring[0][0] - pts.at(-1).x, ring[0][1] - pts.at(-1).y), share = damAt(pts, dam, length), rows = SHORE.length + 1, P = [], tris = [];
  pts.forEach((p, i) => {
    const h = land(p.x, p.y), k = share[i], out = SHORE.map(([d, up], j) => { const [e, high] = dam?.profile[j] ?? [d, up]; return [d + (e - d) * k, level + up + (high - up) * k]; }).map(([d, z], j) => { const g = d ? land(p.x + p.n[0] * d, p.y + p.n[1] * d) : h; return [d, g === null ? z : Math.max(z, g - SINK - DEEPER * j)]; });
    const top = out[0][1], run = Math.min(REACH, LEAN * (top - level + UNDER));
    P.push([p.x - p.n[0] * run, p.y - p.n[1] * run, level - UNDER], [p.x, p.y, top], ...out.slice(1).map(([d, z]) => [p.x + p.n[0] * d, p.y + p.n[1] * d, z]));
  });
  for (let i = 0; i < pts.length; i++) for (let j = 0; j + 1 < rows; j++) { const a = i * rows + j, b = ((i + 1) % pts.length) * rows + j; tris.push(a, a + 1, b, b, a + 1, b + 1); }
  return { P, tris };
}

/** The flat sheet inside `ring` at the height z. */
export const surface = (ring, z) => ({ P: ring.map(([x, y]) => [x, y, z]), tris: triangulate(ring) });

/** The gatehouse of `plan` (lakes.json) in the model frame: { material: [[corner, corner, corner, ...], ...] }, flat faces, their corners anticlockwise from outside. */
export function gatehouse(plan) {
  const a = plan.turn * Math.PI / 180, [c, s] = [Math.cos(a), Math.sin(a)], put = ([u, v, z]) => [plan.at[0] + u * c - v * s, plan.at[1] + u * s + v * c, z], parts = {};
  const face = (m, ...f) => (parts[m] ??= []).push(f.map(put));
  /** A straight wall or block: the plan's corners anticlockwise, from z0 to z1. */
  const block = (m, q, z0, z1) => { q.forEach((p, i) => { const r = q[(i + 1) % q.length]; face(m, [...p, z0], [...r, z0], [...r, z1], [...p, z1]); }); face(m, ...q.map(p => [...p, z1])); face(m, ...[...q].reverse().map(p => [...p, z0])); };
  const box = (m, [u0, u1], [v0, v1], z0, z1) => block(m, [[u0, v0], [u1, v0], [u1, v1], [u0, v1]], z0, z1);
  const { roof, walls, base, bridge, wings } = plan, T = 0.3;
  // the base in the water, and the terrace on the lake side with its parapet
  box('concrete', [base.u[0], walls.half + 0.9], base.v, base.bottom, walls.floor); box('concrete', [walls.half + 0.9, base.u[1]], base.terrace_v, base.bottom, walls.floor);
  const rail = walls.floor + base.parapet, end = base.u[1], [low, high] = base.terrace_v;
  box('concrete', [end - T, end], [low, high], walls.floor, rail); box('concrete', [walls.half + 0.9, end - T], [low, low + T], walls.floor, rail);
  // walls with a door to the bridge and two tall windows on every other side
  const H = walls.half, top = roof.eaves; box('wall', [-H, H], [-H, H], walls.floor, top);
  const open = (side, at_, w, z0, h, m) => { // an opening on the side (0: toward the bridge, then anticlockwise from above), at_ metres from the middle of it
    const turn = ([out, t]) => [[-out, -t], [t, -out], [out, t], [-t, out]][side], quad = (d, t0, t1, y0, y1, k) => face(k, [...turn([d, t0]), y0], [...turn([d, t1]), y0], [...turn([d, t1]), y1], [...turn([d, t0]), y1]);
    quad(H + 0.02, at_ - w / 2, at_ + w / 2, z0, z0 + h, m);
    const bar = (t0, t1, y0, y1) => { const q = [turn([H, t0]), turn([H + 0.09, t0]), turn([H + 0.09, t1]), turn([H, t1])]; block('trim', q, y0, y1); };
    bar(at_ - w / 2 - 0.14, at_ - w / 2, z0, z0 + h); bar(at_ + w / 2, at_ + w / 2 + 0.14, z0, z0 + h); bar(at_ - w / 2 - 0.2, at_ + w / 2 + 0.2, z0 + h, z0 + h + 0.2); if (m === 'glass') bar(at_ - w / 2 - 0.2, at_ + w / 2 + 0.2, z0 - 0.12, z0);
  };
  open(0, -bridge.v, 1.5, walls.floor, 2.4, 'door');
  for (const side of [1, 2, 3]) for (const t of [-2, 2]) open(side, t, 1.0, walls.floor + 0.95, 2.0, 'glass');
  // the pyramid roof with its eaves
  const R = roof.half, E = [[-R, -R], [R, -R], [R, R], [-R, R]]; E.forEach((p, i) => { const q = E[(i + 1) % 4]; face('roof', [...p, top], [...q, top], [0, 0, roof.peak]); face('trim', [...p, top - 0.18], [...q, top - 0.18], [...q, top], [...p, top]); });
  face('trim', ...[...E].reverse().map(p => [...p, top - 0.18]));
  // the footbridge: deck, parapets, piers; and the walls that hold the bank where it lands
  const [v0, v1] = [bridge.v - bridge.width / 2, bridge.v + bridge.width / 2]; box('concrete', bridge.u, [v0, v1], bridge.deck - bridge.thick, bridge.deck);
  for (const v of [[v0, v0 + 0.25], [v1 - 0.25, v1]]) box('concrete', [wings[0][0][0], bridge.u[1]], v, bridge.deck, bridge.deck + bridge.parapet);
  for (const u of bridge.piers) box('concrete', [u - 0.45, u + 0.45], [v0 + 0.2, v1 - 0.2], base.bottom, bridge.deck - bridge.thick);
  for (const [[p, q], [r, t]] of wings) { const l = Math.hypot(r - p, t - q), n = [-(t - q) / l * T / 2, (r - p) / l * T / 2]; block('concrete', [[p - n[0], q - n[1]], [r - n[0], t - n[1]], [r + n[0], t + n[1]], [p + n[0], q + n[1]]], base.bottom + 3, bridge.deck + bridge.parapet); }
  return parts;
}

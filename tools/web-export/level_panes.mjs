// The windows of the detail levels of a square (levels.mjs). A window is two or four triangles, dark by day and lit at
// night, and a facade is made of them, so they are not simplified with the walls: each pane stays the flat shape it is. At the second and third
// level the panes of one window are one pane, frames and all. Where a simplified wall closed over a pane, the pane comes forward to it.
// A blind or a door in an opening is a pane too, with a colour of its own: without it a visitor would look through the hole into a lit hall. So is a
// coloured panel on a front (red between the windows of a tower), which is smaller than what the walls keep far away.
// The light of the room behind a pane is worked out here, on the full tiles, by the viewer's own rule
// (viewer/window-math.js), and goes with each vertex, so a window that is lit at night is lit at every distance.
// Pure: rays are functions that the caller gives.
import { hull, normal, piecesOf } from './level_geom.mjs';

const THIN = 0.12; // metres: a piece of glass no thicker than this is a pane
const FRAME = 0.3; // metres: the frame between two panes of one window (window-math.js GAP)
const FULL = 0.93, COVER = 0.8; // how much of the shape round it a flat pane covers, and how much the panes joined to one must cover
const TINY = [0, 0.18, 0.35, 0.5]; // metres, by level: smaller panes go
const FAR = 3; // metres: a side of a pane with this much room before it is outside, unless the other side has as much
const HALL = 40, SKY = 100; // metres: how far to look for the other side of a hollow building, and up for its roof
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const placeOf = ({ P }, i) => [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]];
const unit = a => { const l = Math.hypot(...a) || 1; return a.map(v => v / l); };

/** Two directions along a plane with the unit normal `n`. */
export function along(n) {
  const u = unit(Math.abs(n[1]) > 0.9 ? [1, 0, 0] : [n[2], 0, -n[0]]);
  return [u, [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]]];
}
const areaOf = h => Math.abs(h.reduce((s, a, i) => { const b = h[(i + 1) % h.length]; return s + a[0] * b[1] - a[1] * b[0]; }, 0)) / 2;

/** The shape round some vertices in the plane of `n`: { ring: vertices, area }. */
function outline(mesh, vertices, n) {
  const [u, v] = along(n), ring = hull(vertices.map(i => { const p = placeOf(mesh, i); return [dot(p, u), dot(p, v), i]; }));
  return { ring: ring.map(q => q[2]), area: areaOf(ring) };
}

/**
 * The panes of a mesh of glass: { ring, n, d, area, lo, hi, key } for a flat one (its corners in order, its normal, its place along that normal, the glass
 * in it, its box, and which room and tile it belongs to), { I, ... } for glass of another shape, whose triangles stay. `keyOf(vertex)` names the room.
 */
export function panesOf(mesh, keyOf) {
  return piecesOf(mesh, mesh.I).map(q => {
    const at = i => placeOf(mesh, i), faces = [];
    for (let t = 0; t < q.I.length; t += 3) faces.push(normal(at(q.I[t]), at(q.I[t + 1]), at(q.I[t + 2])));
    const n = unit(faces.reduce((s, f) => (dot(f, f) > dot(s, s) ? f : s))), cover = faces.reduce((s, f) => s + Math.abs(dot(f, n)), 0) / (q.open ? 2 : 4);
    const V = [...new Set(q.I)], d = V.map(v => dot(at(v), n)), low = Math.min(...d), high = Math.max(...d);
    const base = { lo: q.lo, hi: q.hi, size: q.size, n, d: (low + high) / 2, thick: high - low, key: keyOf(q.I[0]) };
    if (high - low <= THIN) { const o = outline(mesh, V, n); if (cover > FULL * o.area) return { ...base, ring: o.ring, area: cover, vertices: o.ring }; }
    return { ...base, I: q.I, area: cover, vertices: V };
  });
}

/** Places on a pane from which to look out: its middle, and points between the middle and its corners. */
export function lookouts({ P }, pane) {
  const at = i => [0, 1, 2].map(k => P[i * 3 + k]), step = Math.ceil(pane.vertices.length / 12), v = pane.vertices.filter((_, i) => i % step === 0);
  const mid = [0, 1, 2].map(k => v.reduce((s, i) => s + P[i * 3 + k], 0) / v.length), out = [mid];
  for (const i of v) out.push(at(i).map((c, k) => mid[k] + (c - mid[k]) * 0.85), at(i).map((c, k) => mid[k] + (c - mid[k]) * 0.45));
  return out;
}

/** The room before a side of a pane: the mean of the best third of its ways, for the bars of a window stand close before the others. */
function room(ways) {
  const best = [...ways].sort((a, b) => b - a).slice(0, Math.ceil(ways.length / 3));
  return best.reduce((s, v) => s + v, 0) / best.length;
}
/** How much a side of a pane is like the outside: the way to the next solid, and more than any way with the sky over it, past the eaves. */
function outside(from, to, ray) {
  const before = from.map((v, k) => v + to[k] * FAR * 0.9); return ray(before, to, HALL) + (ray(before, [0, 1, 0], SKY) < SKY ? 0 : 2 * HALL);
}
/**
 * Finds the outer side of each pane and turns its normal that way. `ray(from, to, far)` gives the distance to the first solid of the full tiles, or `far`.
 * A pane with a solid close on both sides everywhere is seen by nobody and goes. With room on both sides the outer one has the sky over it, or the longer
 * view; a rail of glass has the sky on both and no outer side (`free`).
 */
export function faced(mesh, panes, ray) {
  return panes.flatMap(pane => {
    const { n } = pane, back = n.map(v => -v), skin = pane.thick / 2 + 0.004, side = (p, to) => ray(p.map((v, k) => v + to[k] * skin), to, FAR);
    const on = lookouts(mesh, pane).map(p => {
      const base = p.map((v, k) => v + n[k] * (pane.d - dot(p, n)) * (pane.ring ? 1 : 0)); return [side(base, n), side(base, back)];
    });
    const front = room(on.map(a => a[0])), rear = room(on.map(a => a[1])); if (Math.max(front, rear) < 0.03) return [];
    const wide = Math.min(front, rear) >= FAR * 0.95, [a, b] = wide ? [n, back].map(to => outside(lookouts(mesh, pane)[0], to, ray)) : [front, rear];
    const turn = b > a; return [{ ...pane, n: turn ? back : n, d: turn ? -pane.d : pane.d, free: wide && Math.min(a, b) > HALL }];
  });
}

export const BLIND = { from: 0.5, to: 3, behind: 0.5 }; // metres: how large a blind or a door is, and the least room behind it
/** Whether glass stands right before or behind most of a flat thing (`glass`: a ray at the glass alone): the plate of a window's frame, no blind. */
const glazed = (mesh, pane, glass) => {
  const on = lookouts(mesh, pane), near = p => [1, -1].some(turn => glass(p, pane.n.map(v => v * turn), BLIND.behind) < BLIND.behind);
  return on.filter(near).length > on.length / 2;
};
/**
 * Whether a flat thing closes an opening: it stands, it has the sky over one side, and room under a roof on the other. The plate that the panes of a
 * window stand on closes it too, but a pane may come forward to its wall, and this one would come before the glass: it stays with the walls.
 */
export function closes(mesh, pane, ray, glass) {
  if (!pane.ring || Math.abs(pane.n[1]) > 0.3 || pane.size < BLIND.from || pane.size > BLIND.to || glazed(mesh, pane, glass)) return false;
  const on = lookouts(mesh, pane), skin = pane.thick / 2 + 0.004;
  const sides = [1, -1].map(turn => {
    const to = pane.n.map(v => v * turn), way = room(on.map(p => ray(p.map((v, k) => v + to[k] * skin), to, FAR)));
    return { way, sky: ray(on[0].map((v, k) => v + to[k] * (skin + way * 0.9)), [0, 1, 0], SKY) >= SKY };
  });
  return sides[0].sky !== sides[1].sky && sides.every(s => s.way >= BLIND.behind);
}

/**
 * Whether a flat thing is a panel of a facade: it stands, and it lies on a wall of another colour (`skin`, level_check.mjs), with no glass right before or
 * behind it (`glass`, a ray at the glass alone). A front of red panels between its windows would turn as pale as the wall behind them without this.
 */
export function isPanel(mesh, pane, skin, glass) {
  return skin && !!pane.ring && Math.abs(pane.n[1]) <= 0.3 && pane.size >= BLIND.from && pane.size <= BLIND.to && !glazed(mesh, pane, glass);
}

const beside = (a, b) => [0, 1, 2].every(k => a.lo[k] - b.hi[k] <= FRAME && b.lo[k] - a.hi[k] <= FRAME);
/**
 * How far the plane of a pane lies along another pane's normal `n`, at the pane's own place. Their two `d` cannot be compared: with normals 0.3 degrees apart
 * they are 15 cm apart where a window stands 30 m from the middle of its square.
 */
function planeOf(mesh, pane, n) {
  const at = i => { const p = placeOf(mesh, i), off = pane.d - dot(p, pane.n); return dot(p.map((v, k) => v + pane.n[k] * off), n); };
  return pane.ring.reduce((s, i) => s + at(i), 0) / pane.ring.length;
}
/** Lists of panes that belong to one window: of one room, in one plane, with no more than a frame between them. */
function windows(mesh, panes) {
  const rooms = new Map(), flush = (a, b) => Math.abs(planeOf(mesh, a, a.n) - planeOf(mesh, b, a.n)) < 0.15;
  const one = (w, p) => dot(w[0].n, p.n) > 0.99 && flush(w[0], p) && w.some(o => beside(o, p));
  for (const p of panes) {
    const near = rooms.get(p.key) ?? rooms.set(p.key, []).get(p.key), mine = near.filter(w => one(w, p));
    const all = [...mine.flat(), p]; rooms.set(p.key, [...near.filter(w => !mine.includes(w)), all]);
  }
  return [...rooms.values()].flat();
}
/** Panes as one pane, or null where they cover too little of the shape round them. */
function asOne(mesh, w) {
  const o = outline(mesh, w.flatMap(p => p.ring), w[0].n), area = w.reduce((s, p) => s + p.area, 0); if (area < COVER * o.area) return null;
  const lo = [0, 1, 2].map(k => Math.min(...w.map(p => p.lo[k]))), hi = [0, 1, 2].map(k => Math.max(...w.map(p => p.hi[k])));
  return { ...w[0], ring: o.ring, vertices: o.ring, area, d: Math.max(...w.map(p => planeOf(mesh, p, w[0].n))), thick: Math.max(...w.map(p => p.thick)), lo, hi,
    size: Math.max(...hi.map((v, k) => v - lo[k])) };
}
/**
 * The panes of one window as one. Where that would cover too much of what is not glass (a grid of panes with coloured panels here and there), the panes of
 * each row become one as far as they go, and then the rows over each other.
 */
function joinedWindow(mesh, w) {
  if (w.length === 1) return w; const all = asOne(mesh, w); if (all) return [all];
  const [u, v] = along(w[0].n), at = (p, to) => dot(p.lo.map((c, k) => (c + p.hi[k]) / 2), to), step = (p, to) => Math.round(at(p, to) / FRAME);
  const sweep = (list, line, on) => list.sort((a, b) => step(a, line) - step(b, line) || at(a, on) - at(b, on)).reduce((out, p) => {
    const last = out.at(-1), both = last && beside(last, p) ? asOne(mesh, [last, p]) : null; if (both) out.pop(); out.push(both ?? p); return out;
  }, []);
  return sweep(sweep([...w], v, u), u, v);
}
/** The panes of a level: from the second level on those of one window are one, and then the tiny ones go. */
export function panesAt(mesh, panes, level) {
  const large = p => p.size >= TINY[level]; if (level < 2) return panes.filter(large);
  const flat = panes.filter(p => p.ring), rest = panes.filter(p => !p.ring);
  const joined = windows(mesh, flat).flatMap(w => joinedWindow(mesh, w));
  return [...joined, ...rest].filter(large);
}

/** The way from a place to the last solid before `reach`, or 0: behind a frame that came to the pane there can be the wall that closed over both. */
function lastWall(ray, from, to, reach) {
  let last = 0;
  for (let i = 0, on = 0; i < 8 && on < reach; i++) {
    const d = on + ray(from.map((v, k) => v + to[k] * on), to, reach - on); if (d >= reach) break;
    last = d; on = d + 0.002;
  }
  return last;
}
const STILL = 0.6; // of its distance from the pane: a bar that is still so far before it is the bar of the full tiles
const BAR = { deep: 0.3, near: 0.03, cell: 4 }; // metres: a frame is no deeper than this, touches its pane, and the pigeonholes panes are looked up in
/**
 * Marks the pieces that hold a pane, as the frame and the bars of a window do: `glass` is the pane that stands in the piece or just behind its face. What
 * is simplified must stay before that glass (level_simplify.mjs, level_geom.mjs strips), or the window would lose its white bars.
 */
export function glassIn(mesh, pieces, panes) {
  const holes = new Map(), each = ({ lo, hi }, by, fn) => {
    const [a, b] = [lo.map(v => Math.floor((v - by) / BAR.cell)), hi.map(v => Math.floor((v + by) / BAR.cell))];
    for (let x = a[0]; x <= b[0]; x++) for (let y = a[1]; y <= b[1]; y++) for (let z = a[2]; z <= b[2]; z++) if (fn(`${x},${y},${z}`)) return;
  };
  for (const pane of panes) each(pane, 0, k => { if (holes.has(k)) holes.get(k).push(pane); else holes.set(k, [pane]); });
  const holds = (q, pane) => {
    if ([0, 1, 2].some(k => q.lo[k] > pane.hi[k] + BAR.near || q.hi[k] < pane.lo[k] - BAR.near)) return false;
    let low = Infinity, high = -Infinity; // of the piece along the pane's normal, from the pane
    for (const v of q.I) { const d = dot(placeOf(mesh, v), pane.n) - pane.d; low = Math.min(low, d); high = Math.max(high, d); }
    return high - low < BAR.deep && high > 0 && low < BAR.near;
  };
  for (const q of pieces) each(q, BAR.near, k => { q.glass = holes.get(k)?.find(pane => holds(q, pane)); return q.glass; });
}

/**
 * How far a pane must come forward so that the walls of a level do not cover it: 0, or the distance to the wall before it and `gap` more, at most `most`.
 * `was` looks at the full tiles and `is` at the level: what stood before the pane from the start may stay there, but where the bars of the window are gone
 * a wall that now lies on the pane covers it. With `still` = 0 nothing before the pane is looked at where something stood: at the first level the panes of a
 * window are apart and its thin bars lie closer on them than before.
 */
export function forward(mesh, pane, was, is, gap, most, still = STILL) {
  if (pane.free) return 0; const reach = most * 1.3, skin = pane.thick / 2 + 0.004, hits = []; let clear = 0;
  for (const p of lookouts(mesh, pane)) {
    const from = p.map((v, k) => v + pane.n[k] * ((pane.ring ? pane.d - dot(p, pane.n) : 0) + skin)), stood = was(from, pane.n, reach);
    const back = from.map((v, k) => v - pane.n[k] * 2 * skin), d = lastWall(is, back, pane.n, reach);
    if (stood < reach && d >= stood * still) continue; // the bar of the window is still there
    clear++; if (d) hits.push(Math.max(0, d - 2 * skin));
  }
  return hits.length < Math.max(1, 0.12 * clear) ? 0 : Math.min(most, Math.max(...hits) + gap);
}

const JAMB = 0.6; // metres: how far a pane stands back in its wall at most
/**
 * How far the corners of a pane go outward along its plane, to close the gap that the frame left, as a function of the vertex. To each side a corner goes `by`
 * metres where the wall of the level, seen by `is`, stands before that place and hides it, half of it in the opening, towards the next pane, and stays
 * where it lies on a wall.
 */
export function widened(mesh, pane, is, by) {
  if (!by || !pane.ring || pane.free) return () => [0, 0, 0];
  const { n, ring } = pane, back = n.map(v => -v), ways = along(n), mid = [0, 1, 2].map(k => ring.reduce((s, i) => s + mesh.P[i * 3 + k], 0) / ring.length);
  return i => {
    const p = placeOf(mesh, i), base = p.map((v, k) => v + n[k] * (pane.d + pane.thick / 2 + 0.004 - dot(p, n))), out = [0, 0, 0];
    for (const way of ways) {
      const to = Math.sign(dot(way, p.map((v, k) => v - mid[k]))), place = far => base.map((v, k) => v + way[k] * to * far);
      const far = !to ? 0 : is(place(by), n, JAMB) < JAMB ? by : is(place(by / 2), back, pane.thick + 0.1) < pane.thick + 0.1 ? 0 : by / 2;
      way.forEach((v, k) => { out[k] += v * to * far; });
    }
    return out;
  };
}

/**
 * The panes as a mesh whose triangles face outward, each pane moved forward by `shift(pane)`, or widened by `widen(pane)` where it stays. A flat pane
 * lies at its own outer face.
 */
export function paneMesh(mesh, panes, shift, widen = () => () => [0, 0, 0]) {
  const out = { P: [], A: [], T: [], G: [], R: [], I: [] };
  for (const pane of panes) {
    const by = shift(pane), { n } = pane, to = new Map(), wide = by ? () => [0, 0, 0] : widen(pane);
    const vertex = i => {
      if (to.has(i)) return to.get(i);
      const p = placeOf(mesh, i), off = by + (pane.ring ? pane.d + pane.thick / 2 - dot(p, n) : 0), more = wide(i), j = out.G.length; to.set(i, j);
      for (let k = 0; k < 3; k++) { out.P.push(p[k] + n[k] * off + more[k]); out.A.push(mesh.A[i * 3 + k]); }
      out.T.push(0, 0); out.G.push(mesh.G[i]); for (let k = 0; k < 4; k++) out.R.push(mesh.R[i * 4 + k]);
      return j;
    };
    if (!pane.ring) { for (const i of pane.I) out.I.push(vertex(i)); continue; }
    const turn = dot(normal(...pane.ring.slice(0, 3).map(i => placeOf(mesh, i))), n) < 0, ring = turn ? [...pane.ring].reverse() : pane.ring;
    for (let k = 2; k < ring.length; k++) out.I.push(vertex(ring[0]), vertex(ring[k - 1]), vertex(ring[k]));
  }
  return { ...out, P: Float32Array.from(out.P) };
}

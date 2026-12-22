// Narrow gaps between two road surfaces (road_gaps.mjs). Pure, model frame (x east, y north, z up), unit tested in
// tests/gaps.test.mjs.
/** metres: a gap this narrow is a fault between two sources' asphalt; a real verge or median is wider. UNVERIFIED: a choice */
export const WIDE = 0.6;
export const LEVEL = 0.15; // metres: the two surfaces' heights at a gap agree within this, or it is a step, not a gap
const ALONG = 0.1, ACROSS = 0.05; // metres between two looks across a gap, and between two points of one look
const HAIR = 0.004; // metres: the first point of a look, so a slit as thin as this counts
const LAP = 0.05, UNDER = 0.008; // metres the fill runs on under each surface, and how far under it
const FLUSH = 0.003; // metres: a straight fill that rises this little in its laps still lies under both (UNDER)
const SPECK = 0.4; // metres: the shortest gap worth filling

/** The edges [a, b] that only one triangle has, with the surface on their left. Points at one place count as one. */
export function openEdges(P, ix) {
  const at = new Map(), id = P.map(p => { const k = p.map(v => Math.round(v * 200)).join(); if (!at.has(k)) at.set(k, at.size); return at.get(k); });
  const seen = new Map();
  for (let t = 0; t < ix.length; t += 3) {
    const [a, b, c] = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]];
    const left = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0; // else it is wound the other way
    for (let k = 0; k < 3; k++) {
      let i = ix[t + k], j = ix[t + (k + 1) % 3];
      if (!left) [i, j] = [j, i];
      if (id[i] === id[j]) continue;
      const key = id[i] < id[j] ? `${id[i]} ${id[j]}` : `${id[j]} ${id[i]}`;
      seen.set(key, seen.has(key) ? null : [P[i], P[j]]);
    }
  }
  return [...seen.values()].filter(Boolean);
}

/**
 * Quads [p, q, r, s], facing up, over the gaps between the surfaces in `top` (pave.mjs TopIndex): from every open edge
 * straight across to the next surface. `blocked(x, y, z)`: something else stands there (a curb, a bank).
 */
export function gapQuads(edges, top, blocked = () => false) {
  const out = [], done = covers();
  const lerp = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
  for (const [a, b] of edges) {
    const l = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (l < 1e-6) continue;
    const out2 = [(b[1] - a[1]) / l, -(b[0] - a[0]) / l]; // away from the surface
    const look = t => {
      const p = lerp(a, b, t), pts = [];
      for (let d = HAIR; d <= WIDE + ACROSS; d = d === HAIR ? ACROSS / 2 : d + ACROSS) {
        const x = p[0] + out2[0] * d, y = p[1] + out2[1] * d, z = top.top(x, y);
        if (z !== null) {
          if (!pts.length || Math.abs(z - p[2]) > LEVEL) return null; // another surface joins here, or a step
          if (pts.some(q => blocked(...q, p[2]))) return null;
          let lo = pts.length > 1 ? d - ACROSS : HAIR, hi = d; // back to where the other surface starts
          for (let i = 0; i < 5; i++) { const m = (lo + hi) / 2; if (top.top(p[0] + out2[0] * m, p[1] + out2[1] * m) === null) lo = m; else hi = m; }
          const at = (s, h) => [p[0] + out2[0] * s, p[1] + out2[1] * s, h - UNDER];
          return { line: [at(-LAP, p[2]), at(0, p[2]), at(hi, z), at(hi + LAP, z)], rise: Math.abs(z - p[2]) * LAP / (hi + 2 * LAP), mid: at(hi / 2, z) };
        }
        pts.push([x, y]);
      }
      return null;
    };
    const n = Math.max(1, Math.ceil(l / ALONG));
    let last = look(1e-3 / l);
    for (let i = 1; i <= n; i++) {
      const next = look(i === n ? 1 - 1e-3 / l : i / n);
      if (last && next) {
        // the edge across the gap looks back at the same place: only the first of the two fills it
        if (!(done.has(last.mid, out2) && done.has(next.mid, out2))) {
          const [p, q] = [last.line, next.line], cuts = Math.max(last.rise, next.rise) > FLUSH ? [0, 1, 2, 3] : [0, 3]; // level in the laps where the two differ
          done.add([p[0], p[3], q[3], q[0]], out2);
          for (let c = 1; c < cuts.length; c++) out.push([p[cuts[c - 1]], p[cuts[c]], q[cuts[c]], q[cuts[c - 1]]]);
        }
      }
      last = next;
    }
  }
  return long(out);
}

/** The fills so far: whether one laid from the other side (its look the opposite way) covers a point. */
function covers() {
  const cell = 0.5, at = new Map(), k = (x, y) => `${Math.floor(x / cell)} ${Math.floor(y / cell)}`;
  return {
    add(q, look) {
      const xs = q.map(p => p[0]), ys = q.map(p => p[1]), seen = new Set();
      for (const x of [Math.min(...xs), (Math.min(...xs) + Math.max(...xs)) / 2, Math.max(...xs)]) for (const y of [Math.min(...ys), (Math.min(...ys) + Math.max(...ys)) / 2, Math.max(...ys)]) seen.add(k(x, y));
      for (const s of seen) at.has(s) ? at.get(s).push([q, look]) : at.set(s, [[q, look]]);
    },
    has: ([x, y], look) => (at.get(k(x, y)) ?? []).some(([q, l]) => l[0] * look[0] + l[1] * look[1] < 0 && q.every((a, i) => {
      const b = q[(i + 1) % 4], d = Math.hypot(b[0] - a[0], b[1] - a[1]);
      return (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) >= -2e-3 * d; // on its edge counts as in it
    })),
  };
}

/** The quads of gaps at least SPECK long: groups of quads whose middles lie within two steps of each other. */
function long(quads) {
  const mid = quads.map(q => [0, 1].map(k => q.reduce((s, p) => s + p[k], 0) / 4)), cell = 0.3, at = new Map();
  mid.forEach(([x, y], i) => { const k = `${Math.floor(x / cell)} ${Math.floor(y / cell)}`; at.has(k) ? at.get(k).push(i) : at.set(k, [i]); });
  const seen = new Uint8Array(quads.length), out = [];
  for (let s = 0; s < quads.length; s++) {
    if (seen[s]) continue;
    const group = [s]; seen[s] = 1;
    for (let g = 0; g < group.length; g++) {
      const [x, y] = mid[group[g]].map(v => Math.floor(v / cell));
      for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (const o of at.get(`${x + i} ${y + j}`) ?? []) if (!seen[o]) { seen[o] = 1; group.push(o); }
    }
    const xs = group.map(i => mid[i][0]), ys = group.map(i => mid[i][1]);
    if (Math.hypot(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) >= SPECK - ALONG) out.push(...group.map(i => quads[i]));
  }
  return out;
}

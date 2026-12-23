// Pure geometry for join_walks.mjs: one walking surface along every route (#582). The campus's walks come from several
// sources, each cut at its own area's edge, so a walk could stop short of the next one, narrow to a leftover sliver,
// jump sideways or step. Every such fault is the same thing: a bad stretch between two good cross-sections of one walk.
// Walk the route graph, take the walk's cross-section every STEP, find the stretches where it holds its line, and lay
// one ruled strip from the end of one to the start of the next. No dependencies; unit-tested from node --test.

export const STEP = 0.25; // metres along a route between cross-sections
export const HALF = 3.75, ACROSS = 0.15; // metres: a cross-section's reach each side of the route, and its spacing
const OFF = 1.2; // a walk lies at most this far off its route line
const KERB = 0.05; // a rise between two points ACROSS apart that ends a walk sideways (a curb)
const MIN_WIDTH = 0.9; // narrower paving is a rim or a leftover, not a walk
const GOOD = 1.5; // metres a cross-section must hold to be a good end to join
const MEETS = 0.5; // metres a route's end must stand on a crossing walk to join it
const WIDE = 5.5; // a wider section is a plaza: a walk ends at its edge
const DRIFT = 0.2; // how far a good walk's edge moves per STEP at most
const FILLER = 12; // an OSM walk shorter than this between two better ones is a leftover in their gap
export const REACH = 12; // the longest stretch a strip covers
const OFFSET = 0.35, RISE = 0.03, NECK = 0.75; // a join is bad with edges this far apart, a step this high, or this share of the width
export const DROP = 0.6, SLOPE = 0.1; // a strip never climbs more than DROP, nor steeper than SLOPE
const JOG = 2, TAPER = 8, JOGS = 1; // cross-sections within which a side that jumps is a jog, and its taper's; metres: a longer jump is a pad's side
const INSIDE = 0.6; // metres in from a hand-set strip's side that its height is read
const SLIT = 0.75; // a gap this narrow between a walk and the brick band along it is closed
const RIMS = 3, RIM = 1.5; // two rims no wider than RIM along at least RIMS metres, with the route between them, are one walk

/** Routes as polylines [[x, y], ...]: the walk edges of paths.json (not streets, stairs or crossings) joined through
 * their nodes of two edges, and carried on past each end by REACH along the straightest edge there, streets and
 * crossings included, so a walk that stops short of a road is seen to. */
export function routes({ nodes, edges }) {
  const pt = i => [nodes[2 * i], -nodes[2 * i + 1]], at = new Map();
  const use = edges.filter(e => !(e[2] & 13));
  use.forEach(([a, b], k) => { for (const n of [a, b]) at.set(n, [...(at.get(n) ?? []), k]); });
  const on = new Map();
  for (const [a, b, flags] of edges) if (!(flags & 1)) for (const [n, m] of [[a, b], [b, a]]) on.set(n, [...(on.get(n) ?? []), m]);
  const other = (k, n) => (use[k][0] === n ? use[k][1] : use[k][0]);
  const done = new Set(), out = [];
  const follow = (k, n, stop) => { // from node n along edge k to the next node that is a junction or an end
    const line = [n];
    while (true) {
      done.add(k); n = other(k, n); line.push(n);
      const l = at.get(n);
      if (l.length !== 2 || n === stop) return line;
      const next = l[0] === k ? l[1] : l[0];
      if (next === k || done.has(next)) return line;
      k = next;
    }
  };
  const starts = [...at].filter(([, l]) => l.length !== 2).map(([n]) => n);
  for (const n of [...starts, ...at.keys()]) for (const k of at.get(n)) if (!done.has(k)) out.push(follow(k, n, n));
  const unit = (p, q) => { const l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1; return [(q[0] - p[0]) / l, (q[1] - p[1]) / l]; };
  const carry = line => { // the points past the line's last node
    const n = line.at(-1), u = unit(pt(line.at(-2)), pt(n));
    let best = null;
    for (const m of on.get(n)) {
      const v = unit(pt(n), pt(m)), c = u[0] * v[0] + u[1] * v[1];
      if (m !== line.at(-2) && c > 0.7 && (!best || c > best[0])) best = [c, v, Math.hypot(pt(m)[0] - pt(n)[0], pt(m)[1] - pt(n)[1])];
    }
    if (!best) return [];
    const l = Math.min(REACH, best[2]);
    return [[pt(n)[0] + best[1][0] * l, pt(n)[1] + best[1][1] * l]];
  };
  return out.map(line => [...carry([...line].reverse()).reverse(), ...line.map(pt), ...carry(line)]);
}

/** The ways through each node where three or more walks meet, from one walk round the corner into another, as [node, line]:
 * a walk that stops short of such a node may go on only round that corner, which no line of routes() does. */
export function corners({ nodes, edges }) {
  const pt = i => [nodes[2 * i], -nodes[2 * i + 1]], at = new Map(), out = [];
  for (const [a, b, flags] of edges) if (!(flags & 13)) for (const [n, m] of [[a, b], [b, a]]) at.set(n, [...(at.get(n) ?? []), m]);
  for (const [n, l] of at) if (l.length > 2) for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) out.push([pt(n), [pt(l[i]), pt(n), pt(l[j])]]);
  return out;
}

/** Points every STEP along a polyline with the unit normal (to the left) there, turned smoothly through its bends. */
export function stations(line) {
  const P = [];
  let rest = 0;
  for (let i = 1; i < line.length; i++) {
    const [a, b] = [line[i - 1], line[i]], l = Math.hypot(b[0] - a[0], b[1] - a[1]);
    for (; rest < l; rest += STEP) P.push([a[0] + (b[0] - a[0]) * rest / l, a[1] + (b[1] - a[1]) * rest / l]);
    rest -= l;
  }
  return P.map(([x, y], i) => {
    const a = P[Math.max(0, i - 4)], b = P[Math.min(P.length - 1, i + 4)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    return { x, y, nx: -(b[1] - a[1]) / l, ny: (b[0] - a[0]) / l };
  });
}

/** The walk's cross-section at station s: { lo, hi } (metres left of the route), its heights { zlo, zhi }, what it is
 * made of { owner } at its middle and { elo, ehi } at its edges; `rims` when only two rims of it are paved. Null with
 * no walk there. `at(x, y)` gives [height, owner] of the top paving, [null, null] where there is none. */
export function section(s, at) {
  const n = Math.round(HALF / ACROSS), Z = [], O = [];
  for (let i = -n; i <= n; i++) { const [z, o] = at(s.x + s.nx * i * ACROSS, s.y + s.ny * i * ACROSS); Z.push(z); O.push(o); }
  const runsOf = osm => {
    const runs = [], on = i => Z[i] !== null && (osm || !O[i].osm);
    for (let i = 0; i < Z.length; i++) {
      if (!on(i)) continue;
      let j = i;
      while (j + 1 < Z.length && on(j + 1) && Math.abs(Z[j + 1] - Z[j]) < KERB) j++;
      runs.push([i, j]);
      i = j;
    }
    return runs;
  };
  const off = ([i, j]) => Math.max(0, i - n, n - j) * ACROSS, width = ([i, j]) => (j - i + 1) * ACROSS;
  // the gaps between the walk and the brick band along it, [lo, hi, zlo, zhi, owner]
  const slits = ([i, j]) => {
    const l = [], own = runsOf(false), band = r => r && width(r) <= SLIT && O[r[0]].brick;
    const b = own.filter(r => r[1] < i).at(-1), c = own.find(r => r[0] > j), k = Math.ceil(SLIT / ACROSS);
    if (band(b) && i - b[1] - 1 <= k && Math.abs(Z[i] - Z[b[1]]) < 0.1) l.push([(b[1] - n + 0.2) * ACROSS, (i - n + 0.2) * ACROSS, Z[b[1]], Z[i], O[i]]);
    if (band(c) && c[0] - j - 1 <= k && Math.abs(Z[j] - Z[c[0]]) < 0.1) l.push([(j - n - 0.2) * ACROSS, (c[0] - n - 0.2) * ACROSS, Z[j], Z[c[0]], O[j]]);
    return l;
  };
  const kerb = i => Z[i] !== null && !O[i].osm;
  const make = (i, j, rims) => ({
    lo: (i - n - 0.5) * ACROSS, hi: (j - n + 0.5) * ACROSS, zlo: rims ? Z[i] : 1.5 * Z[i] - 0.5 * Z[i + 1], zhi: rims ? Z[j] : 1.5 * Z[j] - 0.5 * Z[j - 1], elo: O[i], ehi: O[j],
    owner: O[rims ? i : (i + j) >> 1], rims,
    top: o => { const t = Math.max(i, Math.min(j, o / ACROSS + n)), k = Math.min(j - 1, Math.floor(t)); return Z[k] + (Z[k + 1] - Z[k]) * (t - k); },
    // a side that runs on past the reach, or ends at other paving a curb higher or lower, is not the walk's own edge
    openLo: i === 0 || kerb(i - 1), openHi: j === Z.length - 1 || kerb(j + 1),
  });
  const pick = l => l.filter(r => width(r) >= MIN_WIDTH && off(r) <= OFF).sort((a, b) => off(a) - off(b) || width(b) - width(a))[0];
  const runs = runsOf(true), near = pick(runsOf(false)) ?? pick(runs);
  if (near) return { ...make(...near, false), slits: O[near[0]].osm ? [] : slits(near) };
  const left = runs.filter(([, j]) => j < n).at(-1), right = runs.find(([i]) => i > n);
  if (left && right && width(left) <= RIM && width(right) <= RIM && Math.abs(Z[left[1]] - Z[right[0]]) < 0.15) return make(left[0], right[1], true);
  return null;
}

const LIFT = 0.012; // metres: between its ends a strip lies this much over a straight line, clear of lawn left flush with it (pave.FLUSH)
const BULGE = 0.004, ACROSS_AT = [0.25, 0.5, 0.75]; // metres: a strip follows the surface it meets at these shares of its width when that is crowned or dished more than this
const walk = c => !c.openLo && !c.openHi && c.hi - c.lo <= WIDE; // a walk, not a plaza
const level = c => (c.zlo + c.zhi) / 2;
const holds = (a, b) => a && b && a.rims === b.rims && a.owner.soft === b.owner.soft && a.owner.road === b.owner.road
  && (a.openLo || b.openLo || Math.abs(a.lo - b.lo) <= DRIFT) && (a.openHi || b.openHi || Math.abs(a.hi - b.hi) <= DRIFT)
  && Math.abs(level(a) - level(b)) <= RISE + STEP * 0.12;

/** The stretches [first, last] of cross-sections that hold their line for GOOD metres, leftovers (FILLER) taken out. */
export function goodRuns(C) {
  const out = [];
  for (let i = 0; i < C.length; i++) {
    if (!C[i]) continue;
    let j = i;
    while (j + 1 < C.length && holds(C[j], C[j + 1]) && (C[j].owner === C[j + 1].owner || !(C[j].owner.osm || C[j + 1].owner.osm))) j++;
    // (a route that ends on the walk it meets stands on it for half that walk's width only)
    const meets = (i === 0 || j === C.length - 1) && !walk(C[i]) && (j - i) * STEP >= MEETS;
    if ((j - i) * STEP >= GOOD || meets) out.push([i, j]);
    i = j;
  }
  return out.filter(([i, j], k) => !(C[i].owner.osm && k > 0 && k < out.length - 1 && (j - i) * STEP < FILLER
    && !C[out[k - 1][1]].owner.osm && !C[out[k + 1][0]].owner.osm));
}

/** Why the stretch between good cross-sections i and j must be rebuilt: 'gap', 'neck', 'offset', 'jog' or 'step'; null when it is
 * one surface already. */
export function fault(C, i, j) {
  const a = C[i], b = C[j], w = Math.min(a.hi - a.lo, b.hi - b.lo);
  for (let k = i + 1; k < j; k++) if (!C[k] || C[k].rims) return 'gap';
  const alike = walk(a) && walk(b) && a.owner.cat === b.owner.cat;
  // within one source a walk's width and height are its design; only where two sources meet are they a fault, and where
  // its side jumps from one cross-section to the next
  if (C.slice(i, j + 1).every(c => c.owner.source === a.owner.source)) {
    const p = a.lo - b.lo, q = b.hi - a.hi, jump = Math.max(Math.abs(p), Math.abs(q)); // both one way: one section holds the other
    return alike && j - i <= JOG && jump > OFFSET && jump < JOGS && (p * q >= 0 || Math.min(Math.abs(p), Math.abs(q)) < DRIFT) ? 'jog' : null;
  }
  if (alike) for (let k = i + 1; k < j; k++) if (C[k].hi - C[k].lo < NECK * w) return 'neck';
  if (alike && (Math.abs(a.lo - b.lo) > OFFSET || Math.abs(a.hi - b.hi) > OFFSET)) return 'offset';
  if (walk(a) && walk(b)) for (let k = i; k < j; k++) if (Math.abs(level(C[k]) - level(C[k + 1])) > RISE + STEP * SLOPE) return 'step';
  return null;
}

/** The strips to lay along a route with stations S and cross-sections C, and the stretches left alone with the reason:
 * { strips: [{ why, owner, lo, hi, edge }], left: [{ why, at }] }. A strip's `lo` and `hi` are its two sides,
 * [[x, y, z], ...]; `edge` the owners of the bands (EDGE wide) along them, null for none. */
export function strips(S, C) {
  const out = { strips: [], left: [] };
  const point = (k, o, z) => [S[k].x + S[k].nx * o, S[k].y + S[k].ny * o, z];
  const lay = (why, i, j, ends) => {
    const [a, b] = ends, ks = [];
    let lo = [], hi = [], mid = [];
    // how far the surface at each end stands over a straight line from side to side, across it
    const bulge = c => ACROSS_AT.map(t => (why === 'rims' || !c.top ? 0 : c.top(c.lo + (c.hi - c.lo) * t) - c.zlo - (c.zhi - c.zlo) * t)), [ba, bb] = [bulge(a), bulge(b)];
    const bent = t => ba.map((v, q) => v + (bb[q] - v) * t);
    for (let k = i; k < j; k += 4) ks.push(k);
    if (ks.length > 1 && j - ks.at(-1) < 2) ks.pop();
    if (why !== 'rims' && j - i > 4) { ks.splice(1, 0, i + 1); if (ks.at(-1) < j - 1) ks.push(j - 1); }
    for (const k of [...ks, j]) {
      const t = (k - i) / (j - i), m = (p, q) => p + (q - p) * t, up = why === 'rims' || k === i || k === j ? 0 : LIFT, c = why === 'rims' ? C[k] : null;
      lo.push(point(k, c?.lo ?? m(a.lo, b.lo), c?.zlo ?? m(a.zlo, b.zlo) + up));
      hi.push(point(k, c?.hi ?? m(a.hi, b.hi), c?.zhi ?? m(a.zhi, b.zhi) + up));
      mid.push(bent(t));
    }
    const worse = c => (c.owner.road ? 4 : 0) + (walk(c) ? 0 : 2) + (c.owner.osm ? 1 : 0), main = worse(a) > worse(b) ? b : a;
    const band = (p, q) => (p.brick && p !== main.owner ? p : q.brick && q !== main.owner ? q : null);
    if (!ring({ lo, hi })) { // the route turns sharply: straight from one end to the other
      const line = l => [0, 1, 2, 3, 4].map(q => l[0].map((v, k) => v + (l.at(-1)[k] - v) * q / 4));
      [lo, hi] = [line(lo), line(hi)];
      mid = lo.map((_, q) => bent(q / 4));
    }
    const edge = [band(a.elo, b.elo), band(a.ehi, b.ehi)];
    out.strips.push({ why, owner: main.owner, lo, hi, edge, ...(Math.max(...[...ba, ...bb].map(Math.abs)) > BULGE ? { mid } : {}) });
  };
  for (let i = 0; i < C.length; i++) {
    if (!C[i]?.rims) continue;
    let j = i;
    while (C[j + 1]?.rims) j++;
    if ((j - i) * STEP >= RIMS) lay('rims', i, j, [C[i], C[j]]);
    i = j;
  }
  for (const right of [true, false]) {
    let run = [];
    const end = () => {
      if (run.length > 2) {
        const [f, l] = [run[0], run.at(-1)], all = [[f[0] - 1, f[1]], ...run, [l[0] + 1, l[1]]].filter(([k]) => S[k]);
        out.strips.push({ why: 'slit', owner: f[1][4], lo: all.map(([k, w]) => point(k, w[0], w[2])), hi: all.map(([k, w]) => point(k, w[1], w[3])), edge: [null, null] });
      }
      run = [];
    };
    C.forEach((c, k) => {
      const w = c?.slits?.find(w => (w[1] <= (c.lo + c.hi) / 2) === right);
      if (!w || (run.length && w[4] !== run[0][1][4])) end();
      if (w) run.push([k, w]);
    });
    end();
  }
  const runs = goodRuns(C);
  for (let r = 1; r < runs.length; r++) {
    let i = runs[r - 1][1], j = runs[r][0];
    // a plaza's section changes all along its slanting edge: it begins where the route first stands on it
    const onto = (k, d, end) => { let q = k; while (q + d !== end && C[q + d]?.owner === C[k].owner) q += d; return d < 0 ? Math.min(k, q + 3) : Math.max(k, q - 3); };
    if (!walk(C[j])) j = onto(j, -1, i);
    if (!walk(C[i])) i = onto(i, 1, j);
    if (j <= i) continue;
    const why = fault(C, i, j);
    if (!why) continue;
    const a0 = C[i], b0 = C[j], skip = w => out.left.push({ why: `${why}: ${w}`, at: [S[i].x, S[i].y], length: (j - i) * STEP });
    if (a0.rims || b0.rims) continue;
    if (a0.owner.road && b0.owner.road) { skip('road on both sides'); continue; }
    if ((a0.owner.road || b0.owner.road) && why !== 'gap') continue; // a walk meets a road at a curb
    if ((j - i) * STEP > REACH) { skip('longer than a strip reaches'); continue; }
    if (C.slice(i + 1, j).some(c => c?.owner.road)) { skip('a road between'); continue; }
    // into the good stretches: far enough for a step to ramp, never past their middles
    const rise = Math.abs(level(a0) - level(b0)), want = Math.max(2, Math.ceil((rise / SLOPE / STEP - (j - i)) / 2));
    // but a plaza, or other paving (brick against concrete), is met at its edge, and a road is left whole
    const other = a0.owner.cat !== b0.owner.cat, into = (c, n) => (c.owner.road ? 0 : !walk(c) || (other && c.owner.cat !== 'concrete') ? 1 : n);
    let i1 = Math.max(Math.ceil((runs[r - 1][0] + i) / 2), i - into(a0, want)), j1 = Math.min(Math.floor((runs[r][1] + j) / 2), j + into(b0, want));
    if (why === 'jog') { // the wider side tapers along the narrower: nothing of it is left standing out beside the strip
      const wide = a0.hi - a0.lo > b0.hi - b0.lo;
      [i1, j1] = wide ? [i, Math.min(runs[r][1], j + TAPER)] : [Math.max(runs[r - 1][0], i - TAPER), j];
    }
    if (rise > DROP) { skip('a drop'); continue; }
    // a side that runs on past the section's reach (a plaza) takes the other walk's side
    const a = { ...C[i1] }, b = { ...C[j1] }, side = (p, q, lo) => {
      const [k, z, open] = lo ? ['lo', 'zlo', 'openLo'] : ['hi', 'zhi', 'openHi'];
      if (p[open] && !q[open]) { p[k] = lo ? Math.max(p[k], Math.min(q[k], p.hi - MIN_WIDTH)) : Math.min(p[k], Math.max(q[k], p.lo + MIN_WIDTH)); p[z] = null; }
    };
    for (const lo of [true, false]) { side(a, b, lo); side(b, a, lo); }
    const A = heights(a, C[i1]), B = heights(b, C[j1]);
    // both sides, not their mean: two walks that lean opposite ways can agree in the middle
    const sides = Math.max(Math.abs(A.zlo - B.zlo), Math.abs(A.zhi - B.zhi));
    if (sides > DROP) { skip('a drop'); continue; }
    if (sides > SLOPE * 1.25 * (j1 - i1) * STEP) { skip('too steep'); continue; }
    // a brick edge is the walk's own when it runs on beside it, not when the route crosses another walk's
    for (const [c, k, d] of [[A, i1, -1], [B, j1, 1]]) for (const e of ['elo', 'ehi']) {
      if (c[e].brick && (c.owner.brick || !walk(C[k]) || Array.from({ length: 7 }, (_, q) => C[k + d * q]).some(x => !x?.[e].brick))) c[e] = { ...c[e], brick: false };
    }
    lay(why, i1, j1, [A, B]);
  }
  return out;
}

// a side moved in from the section's own takes the height between the section's two sides there
function heights(c, from) {
  const f = o => from.zlo + (from.zhi - from.zlo) * (o - from.lo) / (from.hi - from.lo);
  return { ...c, zlo: c.zlo ?? c.top?.(c.lo) ?? f(c.lo), zhi: c.zhi ?? c.top?.(c.hi) ?? f(c.hi) };
}

export const EDGE = 0.3; // metres: the brick band a walk carries along its side

/** A strip's outline in plan, anticlockwise, or null when it folds over itself (a route that turns back). */
export function ring({ lo, hi }) {
  for (let k = 1; k < lo.length; k++) for (const [a, b, c] of [[hi[k - 1], lo[k - 1], lo[k]], [hi[k - 1], lo[k], hi[k]]]) {
    if ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-4) return null;
  }
  return [...lo, ...[...hi].reverse()].map(p => [p[0], p[1]]);
}

/** A strip's triangles by owner: Map owner -> [[a, b, c], ...] facing up; its sides' brick bands are their own. */
export function faces({ owner, lo, hi, edge, mid }) {
  const out = new Map(), mix = (p, q, t) => p.map((v, i) => v + (q[i] - v) * t);
  const lane = (o, L, R) => {
    const l = out.get(o) ?? [];
    for (let k = 1; k < L.length; k++) l.push([L[k - 1], R[k - 1], R[k]], [L[k - 1], R[k], L[k]]);
    out.set(o, l);
  };
  const inner = (P, Q, on) => P.map((p, k) => (on ? mix(p, Q[k], Math.min(0.25, EDGE / Math.hypot(Q[k][0] - p[0], Q[k][1] - p[1]))) : p));
  const l1 = inner(lo, hi, edge[0]), h1 = inner(hi, lo, edge[1]);
  if (edge[0]) lane(edge[0], l1, lo);
  if (mid) {
    const rows = [l1, ...ACROSS_AT.map((t, q) => l1.map((p, k) => { const m = mix(p, h1[k], t); m[2] += mid[k][q]; return m; })), h1];
    for (let q = 1; q < rows.length; q++) lane(owner, rows[q], rows[q - 1]);
  } else lane(owner, h1, l1);
  if (edge[1]) lane(edge[1], hi, h1);
  return out;
}

const APRON = 0.05; // metres
/** A short face down from a strip's two sides, as [owner, triangle], so they never show an opening under them. */
export function apron({ owner, lo, hi, edge, skirt = APRON }) {
  const side = (o, l) => l.slice(1).flatMap((q, k) => {
    const p = l[k], [p0, q0] = [p, q].map(([x, y, z]) => [x, y, z - skirt]);
    return [[o, [p, p0, q0]], [o, [p, q0, q]]];
  });
  return [...side(edge[0] ?? owner, lo), ...side(edge[1] ?? owner, [...hi].reverse())];
}

const STEP_SEEN = 0.003, CLOSED_EVERY = 0.2; // metres
/** Upright faces, seen from both sides, between two heights along a line of { at, old } points. */
function between(line) {
  const out = [];
  for (let i = 1; i < line.length; i++) {
    const [p, q] = [line[i - 1], line[i]];
    if (Math.max(Math.abs(p.old[2] - p.at[2]), Math.abs(q.old[2] - q.at[2])) < STEP_SEEN) continue;
    for (const t of [[p.at, q.at, q.old], [p.at, q.old, p.old]]) out.push(t, [t[0], t[2], t[1]]);
  }
  return out;
}

const SEAM = 0.3; // metres: a step wider than this along a lawn piece's outline is another level, not a seam
/**
 * The seam round a lawn piece: faces between its edge and the old ground's, so a centimetre between them is no crack.
 * `fresh` and `old` give the two heights at a point, or null; where `covered` there is nothing to see.
 */
export function seam(ring, fresh, old, covered) {
  return ring.flatMap((p, k) => {
    const q = ring[(k + 1) % ring.length], n = Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / CLOSED_EVERY), runs = [[]];
    for (let i = 0; i <= n; i++) {
      const [x, y] = [0, 1].map(j => p[j] + (q[j] - p[j]) * i / n), z = fresh(x, y), w = old(x, y);
      if (z === null || w === null || Math.abs(z - w) > SEAM || covered(x, y)) runs.push([]); else runs.at(-1).push({ at: [x, y, z], old: [x, y, w] });
    }
    return runs.flatMap(between);
  });
}

/**
 * Upright faces at a hand-set strip's two ends, from its surface to the old walk's (`height`), seen from both sides, as
 * [owner, triangle]: the old slab bends where it likes, so even a close fit leaves slivers to look through.
 */
export function closings({ owner, lo, hi, mid }, height) {
  const out = [], rows = [0, ...ACROSS_AT, 1];
  for (const k of [0, lo.length - 1]) {
    const bump = [0, ...mid[k], 0], n = Math.ceil(Math.hypot(hi[k][0] - lo[k][0], hi[k][1] - lo[k][1]) / CLOSED_EVERY);
    const line = Array.from({ length: n + 1 }, (_, i) => {
      const t = i / n, q = Math.min(rows.length - 2, rows.findLastIndex(r => r <= t)), u = (t - rows[q]) / (rows[q + 1] - rows[q]);
      const [x, y, z] = lo[k].map((v, j) => v + (hi[k][j] - v) * t), own = z + bump[q] + (bump[q + 1] - bump[q]) * u, old = height(x, y);
      return { at: [x, y, own], old: [x, y, old !== null && Math.abs(old - own) < BUMP ? old : own] };
    });
    out.push(...between(line).map(t => [owner, t]));
  }
  return out;
}

const turn = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
/** A closed outline as anticlockwise triangles (ears cut off one by one). */
function ears(ring) {
  const r = ring.reduce((s, p, k) => s + turn([0, 0], p, ring[(k + 1) % ring.length]), 0) > 0 ? [...ring] : [...ring].reverse(), out = [];
  while (r.length > 2) {
    const k = r.findIndex((b, i) => {
      const a = r.at(i - 1), c = r[(i + 1) % r.length];
      return turn(a, b, c) > 0 && !r.some(p => p !== a && p !== b && p !== c && turn(a, b, p) >= 0 && turn(b, c, p) >= 0 && turn(c, a, p) >= 0);
    });
    if (k < 0) throw new Error('an outline crosses itself');
    out.push([r.at(k - 1), r[k], r[(k + 1) % r.length]]);
    r.splice(k, 1);
  }
  return out;
}

/**
 * A lawn piece of walk_strips.json as triangles facing up: each grid cell with a height at all four corners, cut off at
 * the outline `ring`, so it never lies over the lawn that stays round it.
 */
export function lawn({ name, x, y, step, heights, ring }) {
  const at = (i, j) => [x + step * i, y + step * j, heights[j]?.[i] ?? null], out = [], parts = ears(ring);
  const within = (poly, [a, b]) => poly.flatMap((p, k) => { // the part left of a to b
    const q = poly[(k + 1) % poly.length], u = turn(a, b, p), v = turn(a, b, q), cross = p.map((c, i) => c + (q[i] - c) * u / (u - v));
    return u >= 0 ? (v >= 0 ? [p] : [p, cross]) : v > 0 ? [cross] : [];
  });
  heights.forEach((row, j) => row.forEach((_, i) => {
    const [a, b, c, d] = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)];
    if (![a, b, c, d].every(p => p[2] !== null)) return;
    for (const t of [[a, b, c], [a, c, d]]) {
      const cut = parts.flatMap(e => {
        const poly = e.reduce((s, p, k) => within(s, [p, e[(k + 1) % 3]]), t);
        return poly.slice(2).map((p, k) => [poly[0], poly[k + 1], p]).filter(q => turn(...q) > 1e-6);
      });
      const whole = cut.reduce((s, q) => s + turn(...q), 0) > turn(...t) - 1e-6;
      out.push(...(whole ? [t] : cut));
    }
  }));
  if (!out.length) throw new Error(`${name}: no lawn in its grid`);
  return out;
}

export const CELL = 0.2, WASTE = 1.2; // metres: the grid leftovers are found on; an old walk showing no wider than this is one
const CHUNK = 6; // metres: a leftover is boxed in pieces this long, so a bent one keeps a close fit

const PAD = 8, ALONE = 0.6, JOINED = 0.1, NICK = 12, CROSSED = 3; // square metres; shares of a piece's outline with no paving beside it, and with old walk going on; cells; cells of route

/** Boxes [[x, y] x4] round the leftovers among `cells` (Set of `i,j`, CELL wide: where the old OSM walks are the top
 * paving with ground close under them): the cells that no square of them WASTE wide covers. Whole pieces under PAD of all
 * the cells `old` where an old walk shows go too, when mostly ground lies round them (`paved(i, j)`: other paving). What
 * stays: a piece that a route runs on (`onRoute(i, j)`: the way to a door), and a NICK at the end of old walk that stays. */
export function leftovers(cells, old = cells, paved = () => false, onRoute = () => false) {
  const n = Math.round(WASTE / CELL) + 1, wide = new Set(), groups = new Map();
  cells = new Set(cells);
  for (const c of cells) {
    const [i, j] = c.split(',').map(Number);
    let full = true;
    for (let a = 0; full && a < n; a++) for (let b = 0; full && b < n; b++) full = cells.has(`${i + a},${j + b}`);
    if (full) for (let a = 0; a < n; a++) for (let b = 0; b < n; b++) wide.add(`${i + a},${j + b}`);
  }
  const seen = new Set();
  for (const first of old) { // the pieces, and which of them are pads left alone
    if (seen.has(first)) continue;
    const q = [first];
    seen.add(first);
    let out = 0, bare = 0, k = 0;
    for (; k < q.length; k++) {
      const [i, j] = q[k].split(',').map(Number);
      for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const c = `${i + a},${j + b}`;
        if (old.has(c)) { if (!seen.has(c)) { seen.add(c); q.push(c); } } else { out++; if (!paved(i + a, j + b)) bare++; }
      }
    }
    if (k * CELL * CELL < PAD && bare >= ALONE * out && q.filter(c => onRoute(...c.split(',').map(Number))).length < CROSSED) for (const c of q) { wide.delete(c); cells.add(c); }
  }
  for (const c of cells) if (!wide.has(c)) {
    const [i, j] = c.split(',').map(Number), k = `${Math.floor(i * CELL / CHUNK)},${Math.floor(j * CELL / CHUNK)}`;
    groups.set(k, [...(groups.get(k) ?? []), [(i + 0.5) * CELL, (j + 0.5) * CELL]]);
  }
  const out = [];
  for (const g of groups.values()) {
    // pieces that touch, each in a box along its own long axis
    const left = new Set(g);
    while (left.size) {
      const [first] = left, part = [first];
      left.delete(first);
      for (let q = 0; q < part.length; q++) for (const p of left) if (Math.hypot(p[0] - part[q][0], p[1] - part[q][1]) < 1.5 * CELL) { part.push(p); left.delete(p); }
      if (part.filter(([x, y]) => onRoute(Math.round(x / CELL - 0.5), Math.round(y / CELL - 0.5))).length >= CROSSED) continue;
      const round = part.length > NICK ? [] : part.flatMap(([x, y]) => [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([a, b]) => `${Math.round(x / CELL - 0.5) + a},${Math.round(y / CELL - 0.5) + b}`)).filter(c => !cells.has(c));
      if (round.filter(c => old.has(c)).length > JOINED * round.length) continue;
      const m = [0, 1].map(k => part.reduce((s, p) => s + p[k], 0) / part.length), c = (a, b) => part.reduce((s, p) => s + (p[a] - m[a]) * (p[b] - m[b]), 0);
      const t = 0.5 * Math.atan2(2 * c(0, 1), c(0, 0) - c(1, 1)), u = [Math.cos(t), Math.sin(t)], v = [-u[1], u[0]];
      const span = d => { const l = part.map(p => p[0] * d[0] + p[1] * d[1]); return [Math.min(...l) - 0.75 * CELL, Math.max(...l) + 0.75 * CELL]; };
      const [u0, u1] = span(u), [v0, v1] = span(v), at = (a, b) => [a * u[0] + b * v[0], a * u[1] + b * v[1]];
      out.push([at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)]);
    }
  }
  return out;
}

const BUMP = 0.1; // metres: more than this off the line between the sides is not the walk's own shape
/**
 * A hand-set strip of walk_strips.json ({ right, left }: the same number of [x, y] corners along each side, walking
 * forward) as a strip: cross-sections every metre at most, each at the height `height(x, y)` gives INSIDE metres in from
 * the side, so a raised rim or curb along the edge does not count. Throws where there is no walk to take a height from. Corners given as
 * [x, y, z] are new paving at that height; `skirt` is how far its sides reach down, where the ground lies lower.
 */
export function setStrip({ name, right, left, skirt }, owner, height) {
  if (right.length !== left.length || right.length < 2) throw new Error(`${name}: right and left need the same corners, two or more`);
  const lo = [], hi = [], mid = [], mix = (p, q, t) => p.map((v, k) => v + (q[k] - v) * t);
  const side = (p, q) => {
    if (p.length > 2) return p; // new paving, at the height it is given
    const t = Math.min(0.5, INSIDE / Math.hypot(q[0] - p[0], q[1] - p[1])), at = mix(p, q, t);
    // the middle's, then the far side's, where a notch is cut in this deep
    const z = height(...at) ?? height(...mix(p, q, 0.5)) ?? height(...mix(p, q, 1 - t));
    if (z === null) throw new Error(`${name}: no walk at ${at.map(v => v.toFixed(2))}`);
    return [...p, z];
  };
  for (let k = 1; k < right.length; k++) {
    const n = Math.ceil(Math.max(...[right, left].map(l => Math.hypot(l[k][0] - l[k - 1][0], l[k][1] - l[k - 1][1]))));
    for (let i = k > 1 ? 1 : 0; i <= n; i++) {
      const r = mix(right[k - 1], right[k], i / n), l = mix(left[k - 1], left[k], i / n);
      const a = side(r, l), b = side(l, r);
      lo.push(a); hi.push(b);
      // the old walk is not flat from side to side: follow it, or a crack opens where the strip ends on it
      mid.push(ACROSS_AT.map(t => { const z = r.length > 2 ? null : height(...mix(r, l, t)), d = z === null ? 0 : z - a[2] - (b[2] - a[2]) * t; return Math.abs(d) < BUMP ? d : 0; }));
    }
  }
  if (!ring({ lo, hi })) throw new Error(`${name}: its sides cross or are swapped`);
  return { why: 'set', owner, lo, hi, mid, skirt, edge: [null, null] };
}

/** The source a paving mesh came from: its build (the tile's prefix) and the name less its cell and its material, so the
 * kinds of paving one scripted area lays (concrete, pavers) count as one walk and get no strip between them. */
export const sourceOf = (file, mesh) => /^(sw_|n_)?/.exec(file)[0] + mesh
  .replace(/(_-?\d+_-?\d+)?(_UNVERIFIED)?(\.\d+)?$/, '').replace(/_(concrete_worn|concrete|brick_pavers|pavers|brick|flagstone|asphalt)$/, '');

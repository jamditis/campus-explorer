// Pure routing for viewer/route.js: the walkable graph from viewer/paths.json and A* over it.
// It imports only pure modules, so node --test can run it without three or a DOM.

import { STAIRS_M, walkedLine } from './walk-line.js';

export const STEPS = 1, STEEP = 2, STREET = 4, CROSSING = 8;
const STREET_COST = 1.25; // walking along a street counts a quarter longer than a footway
const SNAP_M = 120;       // farther than this from any path, there is no route

// [right, left]: metres that a walker may leave the middle of an edge on the way from its a to its b. Measured
// (decimetres to the edge of the paving, 16 times the right and the left) in the town's graph, and for the campus in the `rooms` of
// paths-blocked.json; else a walk has a little, a crossing hardly more, a street much more, and stairs are walked as they lie
const roomOf = (flags, measured) => {
  if (measured >= 0) return [(measured >> 4) / 10, (measured & 15) / 10];
  const m = flags & STEPS ? STAIRS_M : flags & CROSSING ? 0.4 : flags & STREET ? 1.5 : 0.3; return [m, m];
};

/**
 * An edge's key by its two ends to 0.1 m, either way round, and its flags: paths-blocked.json names edges so. The
 * flags tell apart two ways between the same junctions (stairs beside a ramp).
 */
export const edgeKey = (ax, az, bx, bz, flags) => {
  const p = `${ax.toFixed(1)},${az.toFixed(1)}`, q = `${bx.toFixed(1)},${bz.toFixed(1)}`;
  return `${p < q ? `${p} ${q}` : `${q} ${p}`} ${flags}`;
};

/**
 * Graph from paths.json: { x, z (Float64Array), edges [{ a, b, flags, grade, length }], adj [[edge index]], entrances }.
 * `blocked` (viewer/paths-blocked.json): edges the walker cannot follow on the model one way, from (fx, fz) to
 * (tx, tz), with the edge's flags: a rise higher than a step, ground too steep, or no ground ([[fx, fz, tx, tz, flags,
 * ...], ...]), and the `rooms` of the edges where the graph has none. Going down the
 * same edge is fine (`oneWay`: the end no route leaves by it); an edge blocked both ways (`blocked`) takes no route.
 */
export function parsePaths(json, blocked = null) {
  const n = (json?.nodes?.length ?? 0) >> 1;
  const x = new Float64Array(n), z = new Float64Array(n);
  for (let i = 0; i < n; i++) { x[i] = json.nodes[2 * i]; z[i] = json.nodes[2 * i + 1]; }
  const adj = Array.from({ length: n }, () => []);
  const end = (px, pz) => `${px.toFixed(1)},${pz.toFixed(1)}`, shut = new Map(); // edge -> the ends it is shut from
  for (const [fx, fz, tx, tz, flags] of blocked?.edges ?? []) {
    const k = edgeKey(fx, fz, tx, tz, flags);
    if (!shut.has(k)) shut.set(k, new Set());
    shut.get(k).add(end(fx, fz));
  }
  const rooms = blocked?.rooms?.length === json?.edges?.length ? blocked.rooms : null; // of the graph as it was walked
  const edges = (json?.edges ?? []).map(([a, b, flags, grade, room], i) => {
    const from = shut.get(edgeKey(x[a], z[a], x[b], z[b], flags)), offA = !!from?.has(end(x[a], z[a])), offB = !!from?.has(end(x[b], z[b]));
    if (!(offA && offB)) { adj[a].push(i); adj[b].push(i); }
    return {
      a, b, flags, grade, length: Math.hypot(x[b] - x[a], z[b] - z[a]), room: roomOf(flags, room ?? rooms?.[i]),
      ...(offA && offB ? { blocked: true } : offA || offB ? { oneWay: offA ? a : b } : {}),
    };
  });
  const entrances = new Map();
  for (const e of json?.entrances ?? []) {
    if (!entrances.has(e.osm)) entrances.set(e.osm, []);
    entrances.get(e.osm).push({ node: e.node, mapped: !!e.mapped, ...(e.out && { door: e.door, out: e.out }), ...(e.from && { from: e.from }) });
  }
  return { x, z, edges, adj, entrances, steepPct: json?.steep_pct ?? 8.33 };
}

const usable = (edge, stepFree) => !edge.blocked && (!stepFree || !(edge.flags & (STEPS | STEEP)));
const cost = edge => edge.length * (edge.flags & STREET ? STREET_COST : 1);

/**
 * The nearest points on usable edges to (x, z), nearest first, at most `limit`, within `reach` metres:
 * [{ edge, t, x, z, distance }]. `t` runs from the edge's a (0) to b (1).
 */
export function snaps(g, x, z, { stepFree = false, reach = SNAP_M, limit = 6, bar = null } = {}) {
  const out = [];
  g.edges.forEach((e, i) => {
    if (!usable(e, stepFree)) return;
    const ax = g.x[e.a], az = g.z[e.a], dx = g.x[e.b] - ax, dz = g.z[e.b] - az;
    const len2 = dx * dx + dz * dz;
    const t = len2 > 0 ? Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / len2)) : 0;
    const px = ax + t * dx, pz = az + t * dz, d = Math.hypot(x - px, z - pz);
    if (d <= reach && !bar?.(px, pz)) out.push({ edge: i, t, x: px, z: pz, distance: d });
  });
  return out.sort((p, q) => p.distance - q.distance).slice(0, limit);
}

/**
 * A test for snaps' `bar`: whether the straight way from the feet (x, y, z) to (tx, tz) crosses a railway at their level.
 * `routes`: the parsed tracks (trains-math.js; points flat [x, y, z, ...], y the top of the rails). Null with no track near.
 */
export function tracksBar(routes, x, y, z, reach = SNAP_M) {
  const near = [];
  for (const { points: p } of Object.values(routes ?? {})) for (let i = 3; i < p.length; i += 3) {
    if (Math.abs(p[i + 1] - y) > 2.5) continue; // a bridge, or a track below: no way to walk into it
    if (Math.min(p[i - 3], p[i]) > x + reach || Math.max(p[i - 3], p[i]) < x - reach || Math.min(p[i - 1], p[i + 2]) > z + reach || Math.max(p[i - 1], p[i + 2]) < z - reach) continue;
    near.push([p[i - 3], p[i - 1], p[i], p[i + 2]]);
  }
  if (!near.length) return null;
  const side = (ax, az, bx, bz, cx, cz) => (bx - ax) * (cz - az) - (bz - az) * (cx - ax);
  return (tx, tz) => near.some(([ax, az, bx, bz]) => side(x, z, tx, tz, ax, az) * side(x, z, tx, tz, bx, bz) < 0 && side(ax, az, bx, bz, x, z) * side(ax, az, bx, bz, tx, tz) < 0);
}

/** Whether the way from `from` to its start on a path runs down a whole flight of stairs. */
function downStairs(g, from, start) {
  const dx = start.x - from.x, dz = start.z - from.z, len2 = dx * dx + dz * dz;
  if (len2 < 2 * 2) return false; // the walker stands on the path
  const on = i => { const t = Math.max(0, Math.min(1, ((g.x[i] - from.x) * dx + (g.z[i] - from.z) * dz) / len2)); return Math.hypot(g.x[i] - from.x - t * dx, g.z[i] - from.z - t * dz) < 1.5; };
  return g.edges.some(e => e.flags & STEPS && on(e.a) && on(e.b));
}

/** The nearest point of a walk (no roadway) to (x, z), or null past `reach` metres. */
export function walkNear(g, x, z, reach) {
  return snaps(g, x, z, { reach, limit: Infinity }).find(s => !(g.edges[s.edge].flags & STREET)) ?? null;
}

/** The nearest point on a usable edge, or null past `reach` metres. */
export function snap(g, x, z, opts = {}) {
  return snaps(g, x, z, { ...opts, limit: 1 })[0] ?? null;
}

/**
 * Where a place's route may end: its mapped entrances the request can use, else (or with `any`, as well) its other
 * usable entrances ({ node, mapped }), else the nearest point on a path to it
 * ({ edge, t, x, z, mapped: false }).
 */
export function goalsFor(g, place, { stepFree = false, any = false } = {}) {
  const ent = g.entrances.get(place.osm);
  if (ent?.length) {
    // a mapped entrance (OSM's, or a door the model has: tools/places/known_doors.json) where the request can reach
    // one, else the building's other entrances (a step-free route when the door is up a steep stretch)
    const ok = ent.filter(e => g.adj[e.node].some(i => usable(g.edges[i], stepFree))), mapped = ok.filter(e => e.mapped);
    return mapped.length && !any ? mapped : ok;
  }
  const s = snap(g, place.x, place.z, { stepFree, reach: (place.r ?? 0) + SNAP_M });
  return s ? [{ edge: s.edge, t: s.t, x: s.x, z: s.z, mapped: false }] : [];
}

const BEFORE_M = 8; // metres before the door: the building is in view, not only its wall

/**
 * Where to stand on the way to a place's entrance, a few metres before it, looking at it: { x, z, face }. Of several
 * `goals` (goalsFor) the one nearest `from`. Null without any.
 */
export function approach(g, goals, place, from) {
  const at = o => (o.node !== undefined ? { x: g.x[o.node], z: g.z[o.node] } : { x: o.x, z: o.z });
  const far = (p, q) => Math.hypot(p.x - q.x, p.z - q.z);
  const goal = goals.map(o => ({ o, ...at(o) })).sort((a, b) => far(a, from) - far(b, from))[0];
  if (!goal) return null;
  if (goal.o.node === undefined) return { x: goal.x, z: goal.z, face: { x: place.x, z: place.z } }; // a path beside it: no door is known
  const door = { x: goal.x, z: goal.z };
  // back along the path that leads away from the building
  const ways = g.adj[goal.o.node].map(i => g.edges[i]).map(e => at({ node: e.a === goal.o.node ? e.b : e.a })).filter(p => far(p, door) > 0.5);
  const out = p => (far(p, place) - far(door, place)) / far(p, door), back = ways.sort((a, b) => out(b) - out(a))[0];
  if (!back) return { ...door, face: { x: place.x, z: place.z } };
  const t = Math.min(1, BEFORE_M / far(back, door));
  return { x: door.x + (back.x - door.x) * t, z: door.z + (back.z - door.z) * t, face: door };
}

const FRONT_M = 6, HOUSE_R = 20; // metres from the middle of a street to its walk, about; a place wider than this is no house

/**
 * Where a route to a place may end when its door is not known: on the walk before it, as goals for `route`. What stands on
 * a street (`foot`: the point of the street nearest to it, viewer/search.json) has the walk on its side of that street. A
 * path that ends at the building is left BEFORE_M from its end, and a guess that only a drive leads to gives way to the
 * nearest walk. A mapped entrance stays the goal.
 */
export function frontsOf(g, place, { stepFree = false } = {}) {
  const ends = goalsFor(g, place, { stepFree }); if (ends.some(o => o.mapped)) return ends;
  const walk = (x, z, reach) => { const s = snaps(g, x, z, { stepFree, reach, limit: Infinity }).find(s => !(g.edges[s.edge].flags & (STEPS | STREET | CROSSING)) && !g.edges[s.edge].oneWay); return s ? [{ edge: s.edge, t: s.t, x: s.x, z: s.z, mapped: false }] : null; };
  const { foot, x, z, r = 0 } = place, far = foot ? Math.hypot(x - foot.x, z - foot.z) : 0;
  const k = far ? Math.min(FRONT_M, far) / far : 0;
  if (foot && r <= HOUSE_R) return walk(foot.x + (x - foot.x) * k, foot.z + (z - foot.z) * k, SNAP_M) ?? ends;
  if (!g.entrances.get(place.osm)?.length) return walk(x, z, r + SNAP_M) ?? ends;
  // (a guess at a drive or an aisle of a parking lot is no way in)
  const paths = ends.filter(o => g.adj[o.node].some(i => !(g.edges[i].flags & STREET))); if (!paths.length) return walk(x, z, r + SNAP_M) ?? ends;
  return paths.map(o => {
    if (g.adj[o.node].length !== 1) return o;
    const edge = g.adj[o.node][0], e = g.edges[edge], back = Math.min(1, BEFORE_M / e.length), t = e.a === o.node ? back : 1 - back;
    return { edge, t, x: g.x[e.a] + (g.x[e.b] - g.x[e.a]) * t, z: g.z[e.a] + (g.z[e.b] - g.z[e.a]) * t, mapped: false };
  });
}

// a small binary heap of [priority, value]
function heap() {
  const h = [];
  return {
    get size() { return h.length; },
    push(p, v) {
      h.push([p, v]); let i = h.length - 1;
      while (i > 0) { const j = (i - 1) >> 1; if (h[j][0] <= h[i][0]) break; [h[i], h[j]] = [h[j], h[i]]; i = j; }
    },
    pop() {
      const top = h[0], last = h.pop();
      if (h.length) {
        h[0] = last; let i = 0;
        for (;;) {
          const l = 2 * i + 1, r = l + 1; let m = i;
          if (l < h.length && h[l][0] < h[m][0]) m = l;
          if (r < h.length && h[r][0] < h[m][0]) m = r;
          if (m === i) break; [h[i], h[m]] = [h[m], h[i]]; i = m;
        }
      }
      return top;
    },
  };
}

/**
 * A walking route from (x, z) to a place. Returns null when there is none, else
 * { points: [[x, z], ...] from the start to the goal, length (metres walked), goal: { mapped, ... },
 *   steps (true if any stairs on the way), steep (true if any stretch steeper than the ramp limit),
 *   street (metres along streets), offPath (metres from (x, z) to where the route starts) }.
 * stepFree: no stairs and nothing steeper than paths.json's steep_pct. The start snaps to the nearest
 * usable path that reaches the place (up to six nearby edges are tried), so an unconnected scrap of
 * path next to the walker does not hide a route.
 * `goals`: where the route may end instead of the place's own (goalsFor); a goal's `extra` (metres) is
 * added to the cost of ending there, so the search weighs what lies beyond it (indoor-math.js: the walk
 * from an entrance to a room).
 * `bar` (tracksBar): a path on the other side of a railway is a start only when none on this side leads there.
 */
export function route(g, from, place, { stepFree = false, goals: given = null, bar = null } = {}) {
  // from each start, nearest first: the place's mapped entrances, and when the request cannot reach one from
  // there, any of its entrances, so a farther start is not taken for the door when a nearer one reaches the others
  const first = given ?? goalsFor(g, place, { stepFree });
  const all = given ? first : goalsFor(g, place, { stepFree, any: true });
  const tiers = (all.length > first.length ? [first, all] : [first]).filter(t => t.length);
  if (!tiers.length) return null;
  const near = snaps(g, from.x, from.z, { stepFree, bar });
  if (bar) near.push(...snaps(g, from.x, from.z, { stepFree }).filter(s => bar(s.x, s.z)));
  for (const start of near) {
    for (const goals of tiers) {
      const r = search(g, start, goals, stepFree);
      if (r) return stepFree && downStairs(g, from, start) ? { ...r, steps: true } : r;
    }
  }
  return null;
}

function search(g, start, goals, stepFree) {
  const n = g.x.length, G = n; // G: one extra node that every goal leads to
  const at = o => (o.node !== undefined ? [g.x[o.node], g.z[o.node]] : [o.x, o.z]);
  const h = i => {
    if (i === G) return 0;
    let m = Infinity; for (const o of goals) { const [gx, gz] = at(o); m = Math.min(m, Math.hypot(g.x[i] - gx, g.z[i] - gz)); }
    return m;
  };
  // links into G: [node, cost, goal]
  const toGoal = new Map(), link = (i, c, o) => { if (!toGoal.has(i)) toGoal.set(i, []); toGoal.get(i).push([c, o]); };
  for (const o of goals) {
    const x = o.extra ?? 0;
    if (o.node !== undefined) link(o.node, x, o);
    else {
      // onto a goal part way along an edge from either end, but not up the edge the way it is shut (oneWay); a goal
      // at the end itself is no step along it
      const e = g.edges[o.edge];
      if (e.oneWay !== e.a || o.t <= 1e-9) link(e.a, cost(e) * o.t + x, o);
      if (e.oneWay !== e.b || o.t >= 1 - 1e-9) link(e.b, cost(e) * (1 - o.t) + x, o);
    }
  }
  const dist = new Float64Array(n + 1).fill(Infinity), via = new Int32Array(n + 1).fill(-1);
  let goalVia = null; // { node, goal } or { direct: goal }
  const se = g.edges[start.edge], q = heap();
  // the start lies on an edge: both its ends are reachable for part of its cost
  for (const [node, part] of [[se.a, start.t], [se.b, 1 - start.t]]) {
    // toward the far end of a shut edge is the climb; a start at that end itself is no step along it
    if (se.oneWay !== undefined && se.oneWay !== node && part > 1e-9) continue;
    const d = cost(se) * part;
    if (d < dist[node]) { dist[node] = d; via[node] = -2; q.push(d + h(node), node); }
  }
  // a goal on the start's own edge: walk straight along it
  for (const o of goals) {
    if (o.edge === start.edge && !(se.oneWay === se.a && o.t > start.t) && !(se.oneWay === se.b && o.t < start.t)) {
      const d = cost(se) * Math.abs(o.t - start.t) + (o.extra ?? 0);
      if (d < dist[G]) { dist[G] = d; goalVia = { direct: o }; q.push(d, G); }
    }
  }
  while (q.size) {
    const [, i] = q.pop();
    if (i === G) break;
    for (const [c, o] of toGoal.get(i) ?? []) {
      const d = dist[i] + c;
      if (d < dist[G]) { dist[G] = d; goalVia = { node: i, goal: o }; q.push(d, G); }
    }
    for (const ei of g.adj[i]) {
      const e = g.edges[ei];
      if (!usable(e, stepFree) || e.oneWay === i) continue; // oneWay: the walker cannot climb it from this end
      const j = e.a === i ? e.b : e.a, d = dist[i] + cost(e);
      if (d < dist[j]) { dist[j] = d; via[j] = ei; q.push(d + h(j), j); }
    }
  }
  if (!goalVia) return null;
  const goal = goalVia.direct ?? goalVia.goal;
  const end = at(goal);
  let points, used = [];
  if (goalVia.direct) points = [[start.x, start.z], end];
  else {
    const nodes = [goalVia.node];
    for (let i = goalVia.node; via[i] >= 0;) { const e = g.edges[via[i]]; used.push(e); i = e.a === i ? e.b : e.a; nodes.push(i); }
    nodes.reverse(); used.reverse();
    points = [[start.x, start.z], ...nodes.map(i => [g.x[i], g.z[i]])];
    if (goal.node === undefined) points.push(end);
  }
  const ge = goal.edge !== undefined ? g.edges[goal.edge] : null;
  // the start and goal edges count only when part of them is walked (a start on a junction walks none)
  const walked = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]) > 0.01;
  const legs = [...(walked(points[0], points[1] ?? points[0]) ? [se] : []), ...used,
    ...(ge && walked(points.at(-1), points.at(-2) ?? points.at(-1)) ? [ge] : [])];
  let length = 0, street = 0, steps = false, steep = false;
  for (let k = 1; k < points.length; k++) length += Math.hypot(points[k][0] - points[k - 1][0], points[k][1] - points[k - 1][1]);
  for (const e of used) if (e.flags & STREET) street += e.length;
  for (const e of legs) { steps ||= !!(e.flags & STEPS); steep ||= !!(e.flags & STEEP); }
  // drop repeated points (a start or goal exactly on a node)
  const same = k => k > 0 && points[k][0] === points[k - 1][0] && points[k][1] === points[k - 1][1];
  const along = goalVia.direct ? [se] : [se, ...used, ...(goal.node === undefined ? [ge] : [])]; // the edge of each leg
  const room = along.map((e, k) => { // as the leg runs
    const [p, q] = [points[k], points[k + 1]], back = (q[0] - p[0]) * (g.x[e.b] - g.x[e.a]) + (q[1] - p[1]) * (g.z[e.b] - g.z[e.a]) < 0;
    return back ? [e.room[1], e.room[0]] : e.room;
  }).filter((_, k) => !same(k + 1));
  points = points.filter((_, k) => !same(k));
  return { points, room, length, goal, steps, steep, street, offPath: start.distance };
}

/** A route (also roomRoute's, whose points go on indoors) along the line that a person walks (walk-line.js). */
export function asWalked({ room, ...r }) {
  const n = room?.length ?? 0; if (n < 2) return r;
  const line = walkedLine(r.points.slice(0, n + 1), room), more = line.length - n - 1;
  const metres = pts => pts.reduce((m, p, k) => (k ? m + Math.hypot(p[0] - pts[k - 1][0], p[1] - pts[k - 1][1]) : 0), 0);
  return {
    ...r, points: [...line, ...r.points.slice(n + 1)], length: r.length + metres(line) - metres(r.points.slice(0, n + 1)),
    ...(r.indoor ? { indoor: { ...r.indoor, events: r.indoor.events.map(e => ({ ...e, index: e.index + more, to: e.to + more })) } } : {}),
  };
}

/** Walking time in whole minutes at 1.3 m/s (a relaxed pace), at least 1. */
export function walkMinutes(metres) {
  return Math.max(1, Math.round(metres / 1.3 / 60));
}

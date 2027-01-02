// Pure. Walking directions to a room: the indoor graphs of viewer/indoor.json (built by
// tools/places/build_indoor.py from the interior plans) and a route that joins the outdoor path network
// (route-math.js) to them at the building's entrances. No imports of three or the DOM.
// Points are [x, z] outdoors and [x, z, y] indoors (y: the floor's height), viewer metres.
import { route as outdoorRoute, snap } from './route-math.js';

export const WALK = 0, STAIR = 1, LIFT = 2;
/** Metres of walking a floor change counts as: a flight of stairs, and a lift (with its wait). */
export const STAIR_COST = 12, LIFT_COST = 30;
/** An entrance joins the path network within this many metres of its outside point. */
export const ENTRANCE_REACH = 40;
/** A walker this near an indoor node on their floor, inside the building, starts the route there. */
export const INSIDE_REACH = 15;

const num = Number.isFinite;

/** indoor.json as a Map from building name to { id, building, short, osm, levels Map floor -> y, x, z, floor
 * (arrays by node), edges [{ a, b, kind, length }], adj, entrances [{ name, node, x, z, cut }], rooms Map name -> { node, door } }.
 * Broken buildings are dropped; edges and entrances that name a missing node are dropped. */
export function parseIndoor(json) {
  const out = new Map();
  for (const b of Array.isArray(json?.buildings) ? json.buildings : []) {
    if (!b || typeof b.building !== 'string' || !Array.isArray(b.nodes) || b.nodes.length % 3) continue;
    const n = b.nodes.length / 3, x = new Float64Array(n), z = new Float64Array(n), floor = new Int32Array(n);
    if (!b.nodes.every(num)) continue;
    for (let i = 0; i < n; i++) { x[i] = b.nodes[3 * i]; z[i] = b.nodes[3 * i + 1]; floor[i] = b.nodes[3 * i + 2]; }
    const ok = i => Number.isInteger(i) && i >= 0 && i < n;
    const adj = Array.from({ length: n }, () => []);
    const edges = [];
    for (const e of Array.isArray(b.edges) ? b.edges : []) {
      if (!Array.isArray(e) || !ok(e[0]) || !ok(e[1]) || ![WALK, STAIR, LIFT].includes(e[2])) continue;
      const [a, c, kind] = e;
      adj[a].push(edges.length); adj[c].push(edges.length);
      edges.push({ a, b: c, kind, length: Math.hypot(x[c] - x[a], z[c] - z[a]) });
    }
    const levels = new Map((Array.isArray(b.levels) ? b.levels : []).filter(l => l && num(l.floor) && num(l.y)).map(l => [l.floor, l.y]));
    const entrances = (Array.isArray(b.entrances) ? b.entrances : []).filter(e => e && ok(e.node) && num(e.x) && num(e.z))
      .map(e => ({ name: String(e.name ?? ''), node: e.node, x: e.x, z: e.z, cut: e.cut === true, stairs: e.stairs === true }));
    const rooms = new Map((Array.isArray(b.rooms) ? b.rooms : []).filter(r => r && typeof r.name === 'string' && ok(r.node))
      .map(r => [r.name, { node: r.node, door: r.door !== false }]));
    out.set(b.building, { id: String(b.id ?? ''), building: b.building, short: String(b.short ?? ''), osm: String(b.osm ?? ''), levels, x, z, floor, edges, adj, entrances, rooms });
  }
  return out;
}

const edgeCost = (e, stepFree) => e.kind === WALK ? e.length : e.kind === LIFT ? LIFT_COST : stepFree ? Infinity : STAIR_COST;

/**
 * The cheapest walk inside building `b` from node `from` to node `to`: { nodes, cost, length (metres walked
 * on the floors), changes: [{ at (index in nodes), kind STAIR | LIFT, from floor, to floor }] }, or null.
 * Step-free leaves out stairs. Dijkstra: the graphs are a few hundred nodes.
 */
export function indoorPath(b, from, to, { stepFree = false } = {}) {
  const n = b.x.length, dist = new Float64Array(n).fill(Infinity), via = new Int32Array(n).fill(-1), done = new Uint8Array(n);
  dist[from] = 0;
  for (;;) {
    let i = -1, best = Infinity;
    for (let k = 0; k < n; k++) if (!done[k] && dist[k] < best) { best = dist[k]; i = k; }
    if (i < 0 || i === to) break;
    done[i] = 1;
    for (const ei of b.adj[i]) {
      const e = b.edges[ei], j = e.a === i ? e.b : e.a, d = dist[i] + edgeCost(e, stepFree);
      if (d < dist[j]) { dist[j] = d; via[j] = ei; }
    }
  }
  if (!Number.isFinite(dist[to])) return null;
  const nodes = [to], used = [];
  for (let i = to; via[i] >= 0;) { const e = b.edges[via[i]]; used.push(e); i = e.a === i ? e.b : e.a; nodes.push(i); }
  nodes.reverse(); used.reverse();
  let length = 0; const changes = [];
  used.forEach((e, k) => {
    if (e.kind === WALK) length += e.length;
    else changes.push({ at: k + 1, kind: e.kind, from: b.floor[nodes[k]], to: b.floor[nodes[k + 1]] });
  });
  return { nodes, cost: dist[to], length, changes };
}

/** The indoor node nearest (x, z) on `floor`, within `reach` metres, or -1. */
export function nearestNode(b, x, z, floor, reach = INSIDE_REACH) {
  let best = -1, bd = reach;
  for (let i = 0; i < b.x.length; i++) {
    if (b.floor[i] !== floor) continue;
    const d = Math.hypot(b.x[i] - x, b.z[i] - z);
    if (d <= bd) { bd = d; best = i; }
  }
  return best;
}

/** Words for a floor change: 'Take the stairs to floor 2', 'Take the lift down to floor 1'. */
export function changeWords(kind, from, to) {
  const way = kind === LIFT ? 'the lift' : 'the stairs';
  return `Take ${way} ${to < from ? 'down ' : ''}to floor ${to}`;
}

/**
 * A walking route to a room (`room`: a room place, rooms-math roomPlaces: { name, building, floor, ... } and
 * `number`, its number in the building). `g`: the outdoor graph (route-math parsePaths); `indoor`: parseIndoor.
 * `inside`: { floor, room, same } when the walker stands inside the room's building (`room`: the number of the room
 * they stand in, or null; `same(x, z)`: whether a point lies in that room too), else null.
 *
 * From outside: the outdoor route to the entrance whose walk to the room, added to the walk there, is
 * shortest. Only entrances cut into the model count while there is one; when none is cut, the route ends
 * at the entrance (`cut: false`) and the walk inside is told, not drawn. From inside: the walk from the
 * node of the room the walker stands in (when the plan draws a door into it, and the nearest node is not in that room), else the nearest node on their floor; the graph knows no walls, so the
 * route starts at that node, not with a line from the walker to it.
 *
 * An entrance with `stairs` lies above steps outdoors that the paths do not know: a step-free route never takes it.
 * Returns null when there is no route, { missing: true } when the building has no indoor graph, { stairsOnly: true }
 * when a step-free route finds stairs before each entrance, else the
 * outdoor route's fields (route-math route; `steps` and `steep` are outdoors only, the floor changes are in
 * `indoor.events`) with points that run on indoors ([x, z, y]) and `indoor`:
 * { building, short, floor, door (the plan draws a way into the room), cut, entrance, length (metres inside),
 *   events: [{ index (of the point where it happens), text, kind: 'enter' | STAIR | LIFT, to (index) }] }.
 */
export function roomRoute(g, indoor, from, room, { stepFree = false, inside = null } = {}) {
  const b = indoor.get(room.building);
  const target = b?.rooms.get(room.number);
  if (!b || !target) return { missing: true };
  const yOf = i => b.levels.get(b.floor[i]) ?? null;
  const indoorPts = path => path.nodes.map(i => [b.x[i], b.z[i], yOf(i)]);
  const common = { building: b.building, short: b.short || b.building, floor: b.floor[target.node], door: target.door };

  if (inside) {
    // a room with no door on the plan has its node outside its walls: that is no start for a walker inside it
    const mine = inside.room != null ? b.rooms.get(inside.room) : undefined;
    const own = mine?.door ? mine.node : undefined;
    // the node of a hall can lie far behind the walker: the nearest one starts the route when it is in the same room
    const near = nearestNode(b, from.x, from.z, inside.floor);
    const start = own !== undefined && b.floor[own] === inside.floor && !(near >= 0 && inside.same?.(b.x[near], b.z[near])) ? own : near;
    const p = start >= 0 && indoorPath(b, start, target.node, { stepFree });
    if (p) {
      const points = indoorPts(p);
      // a route of one node (the walker's own room) still needs a line to draw and follow
      if (points.length === 1) points.unshift([from.x, from.z, points[0][2]]);
      return {
        points, length: p.length, goal: { mapped: true }, steps: false, steep: false, street: 0, offPath: 0,
        indoor: { ...common, cut: true, entrance: null, length: p.length, events: changeEvents(p, points.length - p.nodes.length) },
      };
    }
  }
  const options = b.entrances.map(e => ({ e, p: indoorPath(b, e.node, target.node, { stepFree }) })).filter(o => o.p);
  if (!options.length) return null;
  const open = stepFree ? options.filter(o => !o.e.stairs) : options;
  if (!open.length) return { stairsOnly: true };
  const cut = open.filter(o => o.e.cut);
  const goals = [];
  for (const o of cut.length ? cut : open) {
    const s = snap(g, o.e.x, o.e.z, { stepFree, reach: ENTRANCE_REACH });
    if (s) goals.push({ edge: s.edge, t: s.t, x: s.x, z: s.z, mapped: true, extra: s.distance + o.p.cost, option: o });
  }
  const r = goals.length && outdoorRoute(g, from, room, { stepFree, goals });
  if (!r) return null;
  const { e, p } = r.goal.option;
  const gap = Math.hypot(e.x - r.points.at(-1)[0], e.z - r.points.at(-1)[1]);
  const points = [...r.points, [e.x, e.z]];
  const outdoor = r.length + gap;
  if (!e.cut) {
    return { ...r, steps: r.steps || e.stairs, points, length: outdoor, indoor: { ...common, cut: false, entrance: e.name, length: p.length, events: [] } };
  }
  const at = points.length;
  points.push(...indoorPts(p));
  const length = outdoor + Math.hypot(points[at][0] - e.x, points[at][1] - e.z) + p.length;
  const events = [{ index: at - 1, text: `Go in to ${common.short}`, kind: 'enter', to: at - 1 }, ...changeEvents(p, at)];
  return {
    ...r, steps: r.steps || e.stairs, points, length,
    indoor: { ...common, cut: true, entrance: e.name, length: p.length, events },
  };
}

// floor changes of an indoor path whose first node is point `offset` of the route
function changeEvents(p, offset) {
  return p.changes.map(c => ({ index: offset + c.at - 1, to: offset + c.at, kind: c.kind, text: changeWords(c.kind, c.from, c.to) }));
}

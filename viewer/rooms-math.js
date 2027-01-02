// Pure. Buildings with a real interior (viewer/rooms.json, built by tools/places/build_rooms.py):
// their volumes, which floor the camera is on, which room labels show, and rooms as search places.
// No DOM and no three. Coordinates are viewer metres: x east, y up, -z grid north.

/** Within this many metres of a volume its interior is drawn whatever its screen size (look.js). */
export const INTERIOR_REACH = 40;
/** Room labels show within this many metres. */
export const ROOM_REACH = 20;
/** Glass this close to a volume (metres) belongs to its building and is drawn see-through. */
export const GLASS_GROW = 1;

const num = Number.isFinite;
const point = p => Array.isArray(p) && p.length >= 2 && num(p[0]) && num(p[1]);

/** Check and normalise rooms.json. Broken volumes and rooms are dropped; levels sorted bottom up. */
export function parseRooms(data) {
  const volumes = [], rooms = [];
  for (const v of Array.isArray(data?.volumes) ? data.volumes : []) {
    if (!v || !Array.isArray(v.ring) || v.ring.length < 3 || !v.ring.every(point) || !num(v.y0) || !num(v.y1)) continue;
    const levels = (Array.isArray(v.levels) ? v.levels : []).filter(l => l && num(l.floor) && num(l.y)).sort((a, b) => a.y - b.y);
    const blocks = (Array.isArray(v.blocks) ? v.blocks : []).filter(b => b && Array.isArray(b.ring) && b.ring.length >= 3 && b.ring.every(point) && num(b.y0) && num(b.y1))
      .map(b => ({ ring: b.ring.map(p => [p[0], p[1]]), y0: b.y0, y1: b.y1 }));
    volumes.push({ id: String(v.id ?? ''), building: String(v.building ?? ''), short: String(v.short ?? ''), ring: v.ring.map(p => [p[0], p[1]]), y0: v.y0, y1: v.y1, ceiling: num(v.ceiling) ? v.ceiling : v.y1, edge: num(v.edge) && v.edge > 0 ? v.edge : EDGE, rough: v.rough === true, levels, blocks });
  }
  for (const r of Array.isArray(data?.rooms) ? data.rooms : []) {
    if (!r || typeof r.name !== 'string' || !r.name || ![r.x, r.y, r.z, r.floor].every(num)) continue;
    rooms.push({ name: r.name, x: r.x, y: r.y, z: r.z, floor: r.floor, building: String(r.building ?? ''), unverified: r.unverified !== false, face: Array.isArray(r.face) && point(r.face) ? r.face : null });
  }
  // closed buildings (blender/scripted/closed.json): an outline to keep the walker out of, and its door
  const closed = [];
  for (const c of Array.isArray(data?.closed) ? data.closed : []) {
    if (!c || !Array.isArray(c.ring) || c.ring.length < 3 || !c.ring.every(point) || !Array.isArray(c.door) || c.door.length !== 3 || !c.door.every(num)) continue;
    closed.push({ id: String(c.id ?? ''), building: String(c.building ?? ''), ring: c.ring.map(p => [p[0], p[1]]), door: { x: c.door[0], y: c.door[1], z: c.door[2] } });
  }
  return { volumes, rooms, closed };
}

/** The door of the closed building whose outline holds (x, z), or null: a walk that would start inside one (an old share
 * link, a pick through its glass) starts at its door instead, facing the nearest point of its outline (the wall that holds
 * the door: `face`). */
export function closedDoor(rooms, x, z) {
  const c = (rooms?.closed ?? []).find(b => inRing(b.ring, x, z));
  if (!c) return null;
  const { x: dx, z: dz } = c.door;
  let face = null, best = Infinity;
  c.ring.forEach(([ax, az], i) => {
    const [bx, bz] = c.ring[(i + 1) % c.ring.length], ux = bx - ax, uz = bz - az;
    const t = Math.max(0, Math.min(1, ((dx - ax) * ux + (dz - az) * uz) / (ux * ux + uz * uz || 1)));
    const px = ax + ux * t, pz = az + uz * t, d = (px - dx) ** 2 + (pz - dz) ** 2;
    if (d < best) { best = d; face = { x: px, z: pz }; }
  });
  return { ...c.door, face };
}

/**
 * Whether a closed building stops the walker's step from (x0, z0) to (x1, z1): the step ends within `radius` of a closed
 * outline and nearer to it than it began. Its doors and glass are shut, whatever the tile under them holds (a doorway
 * that an older export left open, glass a capsule slips past). A walker already inside one may walk out.
 */
export function closedStops(closed, x0, z0, x1, z1, radius) {
  return (closed ?? []).some(c => {
    const after = ringGap(c.ring, x1, z1);
    return after < radius && after < ringGap(c.ring, x0, z0);
  });
}

/** Is (x, z) inside the ring [[x, z], ...]? Even-odd rule. */
export function inRing(ring, x, z) {
  let hit = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [ax, az] = ring[i], [bx, bz] = ring[j];
    if ((az > z) !== (bz > z) && x < ax + (z - az) * (bx - ax) / (bz - az)) hit = !hit;
  }
  return hit;
}

/** Horizontal distance from (x, z) to the ring: 0 inside. */
export function ringGap(ring, x, z) {
  return inRing(ring, x, z) ? 0 : edgeGap(ring, x, z);
}

/** Horizontal distance from (x, z) to the nearest edge of the ring, inside or out. */
export function edgeGap(ring, x, z) {
  let best = Infinity;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [ax, az] = ring[j], [bx, bz] = ring[i], ux = bx - ax, uz = bz - az, l2 = ux * ux + uz * uz;
    const t = l2 ? Math.max(0, Math.min(1, ((x - ax) * ux + (z - az) * uz) / l2)) : 0;
    best = Math.min(best, Math.hypot(x - ax - ux * t, z - az - uz * t));
  }
  return best;
}

/** Is the point inside the volume grown by `grow` metres (sideways, up and down)? */
export function inVolume(v, x, y, z, grow = 0) {
  return y >= v.y0 - grow && y <= v.y1 + grow && ringGap(v.ring, x, z) <= grow;
}

/** Straight-line distance from the point to the volume: 0 inside. */
export function volumeGap(v, x, y, z) {
  return Math.hypot(ringGap(v.ring, x, z), Math.max(0, v.y0 - y, y - v.y1));
}

/** Indices of the volumes within `reach` metres of `p` ({x, y, z}). */
export function nearVolumes(volumes, p, reach = INTERIOR_REACH) {
  const out = [];
  volumes.forEach((v, i) => { if (volumeGap(v, p.x, p.y, p.z) <= reach) out.push(i); });
  return out;
}

/** Index of the volume `p` is inside, or -1. */
export function volumeAt(volumes, p) {
  return volumes.findIndex(v => inVolume(v, p.x, p.y, p.z));
}

/** Floor number for a camera at height `y`: the highest level at least half a metre below it. */
export function floorAt(levels, y) {
  if (!levels.length) return null;
  let f = levels[0].floor;
  for (const l of levels) if (l.y <= y - 0.5) f = l.floor;
  return f;
}

/**
 * Indices of the rooms whose labels show for a camera at `cam` in `mode`: only rooms on the floor the
 * camera is on (by its height against the room's building levels), within `reach` metres (level
 * distance), and only in walk mode or with the camera inside that building's volume.
 */
export function visibleRooms(data, cam, mode, { reach = ROOM_REACH } = {}) {
  const out = [], state = new Map();
  for (const v of data.volumes) {
    const s = state.get(v.building) ?? { levels: [], ok: mode === 'walk' }; // a building may have rooms in more than one volume
    s.levels = [...s.levels, ...v.levels].sort((a, b) => a.y - b.y); s.ok ||= inVolume(v, cam.x, cam.y, cam.z);
    state.set(v.building, s);
  }
  for (const s of state.values()) s.floor = floorAt(s.levels, cam.y);
  data.rooms.forEach((r, i) => {
    const s = state.get(r.building);
    if (s?.ok && s.floor === r.floor && Math.hypot(r.x - cam.x, r.z - cam.z) <= reach) out.push(i);
  });
  return out;
}

/** Rooms as places for search and app.goToPlace: "CCOM 2007", kind `room`, with their floor height. */
export function roomPlaces(data) {
  const short = new Map(data.volumes.map(v => [v.building, v.short || v.building]));
  return data.rooms.map(r => ({
    name: `${short.get(r.building) ?? r.building} ${r.name}`, kind: 'room', x: r.x, z: r.z, y: r.y, r: 3,
    face: r.face, floor: r.floor, building: r.building, number: r.name, unverified: r.unverified, tags: { alt_name: `Room ${r.name};${r.name}` },
  }));
}

/** What a search looks through: rooms with only a number join the places only when the query has a digit; a room with a name is a place like the others. */
export function searchPool(places, rooms, query) {
  return places.concat(/\d/.test(query ?? '') ? rooms : rooms.filter(r => /[a-z]{3}/i.test(r.number)));
}

/** Height to start walking from when walk mode starts: the storey the camera is on (orbit, fly), else none. */
export function walkStartY(from, y) {
  return (from === 'orbit' || from === 'fly') && num(y) ? y : null;
}

/**
 * Height to give player.teleport for a walker sent to (x, z) with no height of its own (small map, follow me).
 * Inside a building with an interior: the walker's own height when it already stands in that building (it
 * stays on its floor), else the building's ground floor. Elsewhere null: the top surface, which is the ground
 * in the open and the roof of a building with no interior (there is no inside to stand in; the walker can
 * walk off the roof). A spot inside a closed block (a stair or lift core) at that height is null too: the top
 * surface, so the walker stands on the block, never inside it. `from`: the walker's position, or null.
 */
export function standY(volumes, x, z, from = null) {
  const v = volumes.find(v => inRing(v.ring, x, z));
  if (!v) return null;
  const y = from && num(from.y) && inVolume(v, from.x, from.y, from.z) ? from.y : v.levels[0]?.y ?? v.y0;
  return inBlock(v, x, y, z) ? null : y;
}
/** Whether someone with the feet at (x, y, z) would stand inside a closed block of the volume `v`: a stair or lift core. */
export const inBlock = (v, x, y, z) => v.blocks.some(b => y + 0.5 >= b.y0 && y + 0.5 <= b.y1 && inRing(b.ring, x, z));

/** Fragments nearer than this (metres) to the outline are the shell's outer face: no interior light. A volume's own
 * `edge` (rooms.json: the plan's wall, outline to the shell's inner line) takes its place. */
export const EDGE = 0.2;
/** Room points nearer than this (metres) to the camera, on its floor, mark the room it stands in. */
export const ROOM_HERE = 5;

/**
 * Does the point (with world normal y `ny`) take the interior light (look.js, same rule in GLSL)? Inside
 * the outline and more than its edge (EDGE when it has none) from it, from just below the lowest floor to the top of the shell (in its
 * top half metre only surfaces facing down: the roof's underside, not the parapets), and not a surface
 * facing up above the interior ceiling (the roof). A surface facing down takes it up to the outline: a
 * ceiling reaches a wall that is thinner than the edge.
 */
export function interiorLit(v, x, y, z, ny) {
  if (y < v.y0 - 0.3 || y > v.y1) return false;
  if (y > v.y1 - 0.5 && ny > -0.5) return false; // the top half metre: parapets, but the roof's underside is lit
  if (ny > 0.5 && y > v.ceiling + 0.5 || ny < -0.5 && y > (v.under ?? v.y1)) return false; // `under`: no ceiling is higher
  return inRing(v.ring, x, z) && (ny < -0.5 || edgeGap(v.ring, x, z) > (v.edge ?? EDGE));
}

/** The volume of a small room (smallrooms.js) for that light: its outline is the inner face of its walls and its top the ceiling, so both go out
 * by the edge, or the walls themselves stay as dark as the night outside. A building's volume, which has no `door`, stays as it is. */
export function roomVolume(v) {
  if (!v.door) return v;
  const n = v.ring.length, g = (v.edge ?? EDGE) + 0.09, // as far as the boards of its door, not as far as the outer face
     turn = Math.sign(v.ring.reduce((s, [x, z], i) => { const [a, b] = v.ring[(i + 1) % n]; return s + x * b - a * z; }, 0));
  const out = i => { const [a, b] = [v.ring[i % n], v.ring[(i + 1) % n]], d = Math.hypot(b[0] - a[0], b[1] - a[1]); return [turn * (b[1] - a[1]) / d, turn * (a[0] - b[0]) / d]; }; // the way out of its side i
  const ring = v.ring.map(([x, z], i) => { const a = out(i + n - 1), b = out(i), k = g / (1 + a[0] * b[0] + a[1] * b[1]); return [x + k * (a[0] + b[0]), z + k * (a[1] + b[1])]; });
  return { ...v, ring, y1: Math.max(v.y1, (v.ceiling ?? v.y1) + 0.55), under: v.y1 };
}

/** How far (metres) a point that takes the interior light (interiorLit) lies in from the rooms' edge (the outline moved
 * its edge inward), or -1 where it takes none: a rough interior's sky light falls off with it (look.js, same in GLSL). */
export function interiorDepth(v, x, y, z, ny) {
  return interiorLit(v, x, y, z, ny) ? Math.max(edgeGap(v.ring, x, z) - (v.edge ?? EDGE), 0) : -1;
}

/** Sky light left in a rough interior at `depth` metres in from its edge: the full outdoor sky light at the edge,
 * falling to `deep` of it over `fall` metres (look.js IN_DAY, IN_FALL). */
export function roughDaylight(depth, deep, fall) {
  return deep + (1 - deep) * Math.exp(-Math.max(depth, 0) / fall);
}

/** Back faces this near (metres) outside the outline still belong to the shell (a wall's outer face on it). */
export const SHELL_GRACE = 0.5;

/**
 * Is the point inside the building's shell, for a back face (look.js, same rule in GLSL)? A shell drawn as
 * single faces (the scripted buildings' walls and roofs) shows its outer face from inside: such a face gets
 * no sun (the outside's sunlight and leaf shadows read as holes) and the interior light instead. Inside the
 * outline or within SHELL_GRACE of it, from just below the lowest floor to the top of the shell.
 */
export function shellInside(v, x, y, z) {
  if (y < v.y0 - 0.3 || y > v.y1) return false;
  return inRing(v.ring, x, z) || edgeGap(v.ring, x, z) <= SHELL_GRACE;
}

/** The share of the sky's colour that its light keeps inside a room. */
export const ROOM_BLUE = 0.2;
/** The sky's light under a ceiling: in by the windows and off white walls, as strong, without most of its blue. */
export function roomSky(rgb) {
  const lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2];
  return rgb.map(c => lum + (c - lum) * ROOM_BLUE);
}

/** Share of the interior light a surface takes by its world normal y: ceilings all, walls 0.8, floors 0.55. */
export function ambientFactor(ny) {
  return ny < -0.5 ? 1 : ny > 0.5 ? 0.55 : 0.8;
}

/** Index of the room the camera stands in: the nearest room point on its floor within ROOM_HERE, inside the building; else -1. */
export function roomHere(data, cam) {
  let best = -1, bd = ROOM_HERE;
  for (const v of data.volumes) {
    if (!inVolume(v, cam.x, cam.y, cam.z)) continue;
    const f = floorAt(v.levels, cam.y);
    data.rooms.forEach((r, i) => {
      if (r.building !== v.building || r.floor !== f) return;
      const d = Math.hypot(r.x - cam.x, r.z - cam.z);
      if (d <= bd) { bd = d; best = i; }
    });
  }
  return best;
}

/**
 * Room labels by line of sight. `ids`: the rooms that may show; `memo`: Map id -> { clear, pass } kept between
 * passes; `cast(id)`: true when nothing solid lies between the camera and that room's label point. Casts at most
 * `budget` rays, rooms never checked first, then the longest unchecked; returns the Set of rooms to show: those
 * last seen clear, and always `here`, the room the camera stands in.
 */
export function sightPass(ids, memo, cast, { budget = 12, here = -1 } = {}) {
  const pass = (memo.pass = (memo.pass ?? 0) + 1);
  const order = ids.filter(id => id !== here).sort((a, b) => (memo.get(a)?.pass ?? -1) - (memo.get(b)?.pass ?? -1));
  for (const id of order.slice(0, budget)) memo.set(id, { clear: !!cast(id), pass });
  const shown = new Set(ids.filter(id => memo.get(id)?.clear));
  if (here >= 0) shown.add(here);
  return shown;
}

/** True while a room that may show still waits for its ray since pass `from`. The room the camera stands in
 * never gets a ray (sightPass), so it never counts: else the label pass would not settle while you stand in a room. */
export function sightPending(ids, memo, from, here = -1) {
  return ids.some(id => id !== here && (memo.get(id)?.pass ?? 0) < from);
}

/** Texels per row of the volume texture (packVolumes); also the most volumes it holds. */
export const VOL_TEX_W = 256;

/**
 * Every volume packed for the shaders (look.js), as RGBA float texels in rows of VOL_TEX_W, so the count is limited
 * only by the texture (256 volumes, any number of ring points), not by shader uniform slots. Texel index i lies at
 * (i % W, floor(i / W)). Texel v: ring start, ring length, y0, y1. Texel W + v: the ring's box grown by `grow`
 * (x0, z0, x1, z1). Texel 2W + v: ceiling, edge, rough (1 for a rough interior). Texel 3W + k: ring point k (x, z). Returns { data, width, height, n }.
 */
export function packVolumes(volumes, grow = GLASS_GROW, W = VOL_TEX_W) {
  const vs = volumes.slice(0, W), points = vs.reduce((s, v) => s + v.ring.length, 0);
  const height = 3 + Math.max(1, Math.ceil(points / W)), data = new Float32Array(W * height * 4);
  const put = (i, a, b, c, d) => data.set([a, b, c, d], i * 4);
  let at = 0;
  vs.forEach((v, k) => {
    const xs = v.ring.map(p => p[0]), zs = v.ring.map(p => p[1]);
    put(k, at, v.ring.length, v.y0, v.y1);
    put(W + k, Math.min(...xs) - grow, Math.min(...zs) - grow, Math.max(...xs) + grow, Math.max(...zs) + grow);
    put(2 * W + k, v.ceiling ?? v.y1, v.edge ?? EDGE, v.rough ? 1 : 0, v.under ?? v.y1);
    v.ring.forEach((p, j) => put(3 * W + at + j, p[0], p[1], 0, 0));
    at += v.ring.length;
  });
  return { data, width: W, height, n: vs.length };
}

/** A covered spot: a surface more than this (metres) over the lowest one there is a roof or a deck over the ground. */
export const ROOFED_M = 2.5;
/** True when `surfaces` (walkable heights at a spot, highest first: world.groundsAt) has a roof over the ground. */
export function roofed(surfaces) {
  return surfaces.length > 1 && surfaces[0] - surfaces.at(-1) > ROOFED_M;
}

/**
 * The nearest open ground round (x, z) for a walker sent into a building with no inside to stand in (small map,
 * follow me): rings `step`..`max` metres out, `bearings` points each, the first point with ground and no roof over
 * it (`surfacesAt(x, z)`: walkable heights, highest first), on the bearing whose edge is nearest. A further `clear` metres out on the same bearing when that
 * is open too, so the walker sees the building, not only its wall. With `toward` (a bearing, radians: 0 north, -z),
 * only bearings within `spread` of it, nearest it first: the same side of the building as before.
 * Returns { x, z, side } (side: the bearing taken) or null (none within `max`).
 */
export function openGroundNear(x, z, surfacesAt, { max = 40, step = 2, bearings = 16, clear = 3, toward = null, spread = Math.PI / 3 } = {}) {
  const open = (px, pz) => { const s = surfacesAt(px, pz); return s.length > 0 && !roofed(s); };
  const turn = a => Math.abs(Math.atan2(Math.sin(a - toward), Math.cos(a - toward)));
  let dirs = Array.from({ length: bearings }, (_, i) => (i / bearings) * 2 * Math.PI);
  if (toward !== null) dirs = dirs.filter(a => turn(a) <= spread + 1e-9).sort((a, b) => turn(a) - turn(b));
  // per bearing the first open ring, then the edge to 1/32 of a step: the nearest edge wins, not the first bearing
  let best = null;
  for (const a of dirs) {
    const dx = Math.sin(a), dz = -Math.cos(a);
    for (let r = step; r <= Math.min(max, best ? best.r + step : max) + 1e-9; r += step) {
      if (!open(x + dx * r, z + dz * r)) continue;
      let lo = r - step, hi = r;
      for (let i = 0; i < 5; i++) { const m = (lo + hi) / 2; if (m > 0 && open(x + dx * m, z + dz * m)) hi = m; else lo = m; }
      if (!best || hi < best.r - 1e-9) best = { r: hi, a, dx, dz };
      break;
    }
  }
  if (!best) return null;
  const { r, a, dx, dz } = best, fx = x + dx * (r + clear), fz = z + dz * (r + clear);
  return open(fx, fz) ? { x: fx, z: fz, side: a } : { x: x + dx * r, z: z + dz * r, side: a };
}

/** A top surface that is a parking deck's level or ramp, which a walker may stand on (world.topAt: names). */
export const isDeck = hit => !!hit && /deck|ramp|parking|garage/i.test(`${hit.name ?? ''} ${hit.mat ?? ''}`);

/** Metres the other side of a building must be nearer before a redirected follow me target moves to it (`keepAim`). */
export const AIM_SLACK = 10;
/**
 * The outside point for a fix at (x, z): `kept`, the nearest on the side taken before, while it is no more than
 * `slack` metres further than the nearest anywhere, `next`; so GPS jitter in the middle of a roof never swaps the
 * target to the far side, and the target still moves along its side with the fix.
 */
export function keepAim(kept, next, x, z, slack = AIM_SLACK) {
  if (!kept || !next) return next;
  return Math.hypot(kept.x - x, kept.z - z) <= Math.hypot(next.x - x, next.z - z) + slack ? kept : next;
}

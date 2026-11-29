// Film: the idle screensaver's plan. A play is a hand-made opening, a middle generated from the place list
// (viewer/places.json), the interiors (viewer/rooms.json) and the path network (viewer/paths.json), and a
// hand-made closing after dark. Pure, no imports from three: viewer/cinema.js plays it and checks each shot
// against the built collision before it shows it. Positions are viewer metres (x east, y up, -z grid north).
import { STEPS, STREET } from './route-math.js';
import { inRing, edgeGap } from './rooms-math.js';

const DEG = Math.PI / 180;
/** Seconds with no input before the film starts by itself. */
export const IDLE_SECONDS = 30;
/** The generated middle of a play runs until this many seconds have played (the opening included). */
export const MIDDLE_END = 190;
/** The lite profile keeps nine tiles near the orbit target: its shots stay this close to where the user was. */
export const LITE_REACH = 350;
/** Eye height of the ground-level and interior shots. */
export const EYE = 1.65;

/**
 * The clock through a play, minutes from the real sunset of the date shown: golden hour through the middle to
 * dusk, then night falls over the closing and the lamps, windows and the skyline's lights come on.
 */
export const LIGHT = { start: -50, dusk: 5, end: 90 };

/**
 * Minutes from sunset `t` seconds into a play. Before the closing the clock runs from LIGHT.start to
 * LIGHT.dusk by the time MIDDLE_END is reached; the closing (starting at `closingAt`, `closingSeconds` long)
 * takes it on to LIGHT.end.
 */
export function lightMinutes(t, closingAt = Infinity, closingSeconds = 1) {
  if (t >= closingAt) return LIGHT.dusk + (LIGHT.end - LIGHT.dusk) * Math.min(1, (t - closingAt) / closingSeconds);
  return LIGHT.start + (LIGHT.dusk - LIGHT.start) * Math.min(1, Math.max(0, t / MIDDLE_END));
}

/** Smootherstep: starts and ends at rest, no jolt. */
export function ease(t) {
  const x = Math.min(1, Math.max(0, t));
  return x * x * x * (x * (x * 6 - 15) + 10);
}
/** A screensaver move: mostly eased, with a third of its mean speed left at each end so a cross-fade carries it. */
export const glide = t => 0.35 * Math.min(1, Math.max(0, t)) + 0.65 * ease(t);

// a horizontal unit vector `deg` degrees clockwise from grid north (-z)
const heading = deg => [Math.sin(deg * DEG), 0, -Math.cos(deg * DEG)];
// a target `d` metres ahead along `dir`, `drop` metres lower per kilometre: 120 m keeps the lite profile's tiles
// under the camera (they follow the orbit target)
const toward = (p, dir, drop, d = 120) => [p[0] + dir[0] * d, p[1] - drop * d / 1000, p[2] + dir[2] * d];
const EAST = heading(124); // Midtown Manhattan from the campus, 20 km

/**
 * The big views: eased moves from one pose to another, heights above the ground at `ground` [x, z]. They look
 * out past the 4 km skirt, which the lite profile does not load, so they are `far`.
 */
export const VIEWS = [
  {
    kind: 'view', far: true, caption: 'Toward Manhattan, 20 km east', seconds: 26, ground: [150, -300],
    from: { position: [100, 70, -330], target: toward([100, 70, -330], EAST, 30) },
    to: { position: [190, 92, -270], target: toward([190, 92, -270], EAST, 36) },
  },
  {
    kind: 'view', far: true, caption: 'The ridges to the west', seconds: 26, ground: [-336, 157],
    // north-west, clear of the setting sun (west-south-west to west through the year's golden hours)
    from: { position: [-300, 80, 130], target: toward([-300, 80, 130], heading(325), 40) },
    to: { position: [-340, 105, 70], target: toward([-340, 105, 70], heading(350), 40) },
  },
];

/** The campus centre the opening circles. */
const CENTRE = [-60, -120];

/**
 * The hand-made opening: a slow high arc over the campus at golden hour. In the lite profile it circles `focus`
 * (where the user was) lower down, so the tiles it needs are the ones already in.
 */
export function opening(lite = false, focus = null) {
  const [cx, cz] = lite && focus ? focus : CENTRE;
  return lite
    ? { kind: 'arc', caption: 'Montclair State University', seconds: 30, cx, cz, radius: 360, height: 210, look: 10, a0: -25 * DEG, sweep: 40 * DEG, shrink: 0.12, drop: 0.15 }
    : { kind: 'arc', caption: 'Montclair State University', seconds: 32, cx, cz, radius: 640, height: 330, look: 20, a0: -30 * DEG, sweep: 45 * DEG, shrink: 0.12, drop: 0.18 };
}

/** The hand-made closing after dark: the skyline lit up, or in the lite profile the lamp-lit campus from the air. */
export function closing(lite = false, focus = null) {
  if (lite) {
    const [cx, cz] = focus ?? CENTRE;
    return { kind: 'arc', caption: 'Montclair State University after dark', seconds: 30, cx, cz, radius: 260, height: 140, look: 8, a0: 20 * DEG, sweep: -40 * DEG, shrink: 0.1, drop: 0.1 };
  }
  return {
    kind: 'view', caption: 'The skyline after dark', seconds: 30, ground: [150, -300],
    from: { position: [190, 92, -270], target: toward([190, 92, -270], EAST, 36) },
    to: { position: [110, 150, -370], target: toward([110, 150, -370], EAST, 40) },
  };
}

// ---- generated shots ----

/** Places a shot may be about: buildings, landmarks and sports grounds big enough to fill a frame. */
export const subjects = places => (places ?? []).filter(p => ['building', 'landmark', 'sports'].includes(p.kind) && p.r >= 15);

/**
 * A landmark flyover: a slow arc round the place, sun side first (the camera south to south-west of it at golden
 * hour, the sun in the west). Radius and height grow with the place.
 */
export function arcFor(place, rng = Math.random) {
  const radius = Math.min(220, Math.max(80, place.r * 2.4 + 30));
  const dir = rng() < 0.5 ? 1 : -1;
  return {
    kind: 'arc', caption: place.name, seconds: 26, subject: place, cx: place.x, cz: place.z,
    radius, height: radius * (0.55 + 0.15 * rng()), look: Math.min(12, place.r * 0.2),
    a0: (-50 + 50 * rng()) * DEG - dir * 18 * DEG, sweep: dir * 36 * DEG, shrink: 0.1, drop: 0.12,
  };
}

const usable = e => !(e.flags & (STEPS | STREET)); // footways, no steps: a glide does not climb stairs
const dist = (g, n, p) => Math.hypot(g.x[n] - p.x, g.z[n] - p.z);

/**
 * Ground-level walks toward a place along the path network (route-math parsePaths), at most `n`, longest first:
 * each from a different footway node 30 to 120 m out from the place's edge, each step the footway edge that heads
 * most directly at it, until 60 m are walked or the walker is 25 m from its edge; the line ends before it comes
 * within 15 m (`r` is a rough radius, so the walk stops well short of the wall). The camera looks at the place all
 * the way. The player uses the first that passes its checks (another building in the way fails one). Empty when
 * no start gives 30 m of walk.
 */
export function walksFor(g, place, rng = Math.random, n = 8) {
  if (!g?.edges?.length) return [];
  const starts = [];
  for (let k = 0; k < g.x.length; k++) {
    const d = dist(g, k, place) - place.r;
    if (d >= 30 && d <= 120 && g.adj[k].some(i => usable(g.edges[i]))) starts.push(k);
  }
  const out = [];
  for (let tries = 0; tries < 4 * n && starts.length && out.length < n; tries++) {
    let line = resample(greedyWalk(g, starts.splice(Math.floor(rng() * starts.length), 1)[0], place), 2);
    const close = line.findIndex(([x, z]) => Math.hypot(x - place.x, z - place.z) - place.r < 15);
    if (close >= 0) line = line.slice(0, close);
    const len = (line.length - 1) * 2;
    if (len < 30) continue;
    // two walks that end at the same spot show the same view
    const end = line[line.length - 1];
    if (out.some(w => Math.hypot(w.line[w.line.length - 1][0] - end[0], w.line[w.line.length - 1][1] - end[1]) < 10)) continue;
    out.push({ kind: 'walk', caption: place.name, seconds: Math.min(40, Math.max(22, len / 1.3)), subject: place, line: smooth(line, 4), tx: place.x, tz: place.z, len });
  }
  return out.sort((a, b) => b.len - a.len);
}

function greedyWalk(g, start, place) {
  const pts = [[g.x[start], g.z[start]]], seen = new Set([start]);
  let n = start, walked = 0;
  while (walked < 60 && dist(g, n, place) - place.r > 25) {
    let next = -1, score = 0.4;
    for (const i of g.adj[n]) {
      const e = g.edges[i], m = e.a === n ? e.b : e.a;
      if (!usable(e) || seen.has(m) || e.length < 0.01) continue;
      const ux = (g.x[m] - g.x[n]) / e.length, uz = (g.z[m] - g.z[n]) / e.length, d = dist(g, n, place);
      const s = (ux * (place.x - g.x[n]) + uz * (place.z - g.z[n])) / d;
      if (s > score) { score = s; next = m; }
    }
    if (next < 0) break;
    walked += Math.hypot(g.x[next] - g.x[n], g.z[next] - g.z[n]);
    seen.add(next); pts.push([g.x[next], g.z[next]]); n = next;
  }
  return pts;
}

const length = pts => pts.reduce((s, p, i) => (i ? s + Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) : 0), 0);

/** Points every `step` metres along a polyline, both ends kept. */
export function resample(pts, step) {
  const out = [pts[0]];
  let carry = 0;
  for (let i = 1; i < pts.length; i++) {
    const [ax, az] = pts[i - 1], [bx, bz] = pts[i], l = Math.hypot(bx - ax, bz - az);
    let s = step - carry;
    for (; s <= l; s += step) out.push([ax + (bx - ax) * s / l, az + (bz - az) * s / l]);
    carry = l - (s - step);
  }
  const last = pts[pts.length - 1], end = out[out.length - 1];
  if (Math.hypot(last[0] - end[0], last[1] - end[1]) > 1e-6) out.push(last);
  return out;
}

/** Moving average over `w` points each side (ends kept): a path's corners become curves. */
export function smooth(pts, w) {
  return pts.map((p, i) => {
    if (i === 0 || i === pts.length - 1) return p;
    const k = Math.min(w, i, pts.length - 1 - i);
    let x = 0, z = 0;
    for (let j = i - k; j <= i + k; j++) { x += pts[j][0]; z += pts[j][1]; }
    return [x / (2 * k + 1), z / (2 * k + 1)];
  });
}

/**
 * Interior glide candidates for one storey of a volume (rooms.json): from each room on that floor (`points`,
 * rooms.json rooms) and from a `step` metre grid over the plan, kept 2.5 m inside the outer wall, in 16
 * directions (22.5 degree steps from the plan's long axis), wherever the plan leaves at least 12 m ahead. The
 * camera glides at most 16 m at eye height, looking along the line. The partitions are not in the plan: the
 * player measures the clear distance ahead of each with two rays, shortens the glide to stop 8 m short of the first
 * wall, and fully checks the longest clear ones (cinema.js): a look along a blank room, a wall beside the frame or
 * a line through a double-height hall fails there.
 */
export function insideFor(volume, level, points = [], step = 4) {
  const ring = volume.ring, n = ring.length;
  const cx = ring.reduce((s, p) => s + p[0], 0) / n, cz = ring.reduce((s, p) => s + p[1], 0) / n;
  let sxx = 0, szz = 0, sxz = 0;
  for (const [x, z] of ring) { sxx += (x - cx) ** 2; szz += (z - cz) ** 2; sxz += (x - cx) * (z - cz); }
  const axis = 0.5 * Math.atan2(2 * sxz, sxx - szz), out = [];
  const xs = ring.map(p => p[0]), zs = ring.map(p => p[1]), starts = points.map(p => [p.x, p.z]);
  for (let x = Math.min(...xs) + step / 2; x < Math.max(...xs); x += step) {
    for (let z = Math.min(...zs) + step / 2; z < Math.max(...zs); z += step) starts.push([x, z]);
  }
  for (const [px, pz] of starts) {
    if (!inRing(ring, px, pz) || edgeGap(ring, px, pz) < 2.5) continue;
    for (let k = 0; k < 16; k++) {
      const a = axis + k * 22.5 * DEG, dir = [Math.cos(a), Math.sin(a)];
      const ahead = rayToRing(ring, px, pz, dir[0], dir[1]) - 2.5;
      if (!(ahead >= 12)) continue;
      const glide = Math.min(16, ahead - 8);
      out.push({
        kind: 'inside', caption: `${volume.building}, floor ${level.floor}`, seconds: Math.min(30, Math.max(20, glide / 0.5)),
        subject: { x: cx, z: cz, r: 0 }, volume: volume.id, from: [px, pz], dir, glide, eyeY: level.y + EYE,
      });
    }
  }
  return out;
}

// distance from (x, z) along the unit direction to the nearest crossing of the ring's edges (Infinity: none)
function rayToRing(ring, x, z, dx, dz) {
  let best = Infinity;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [ax, az] = ring[j], [bx, bz] = ring[i], ex = bx - ax, ez = bz - az;
    const den = dx * ez - dz * ex; if (Math.abs(den) < 1e-9) continue;
    const t = ((ax - x) * ez - (az - z) * ex) / den, u = ((ax - x) * dz - (az - z) * dx) / den;
    if (t > 1e-6 && u >= 0 && u <= 1) best = Math.min(best, t);
  }
  return best;
}

/** The order of shot kinds in a play's middle: arcs and walks between interiors, the big views while there is light. */
export const PATTERN = ['arc', 'view', 'walk', 'inside', 'arc', 'view', 'walk', 'arc', 'inside', 'walk', 'arc'];

/**
 * One play. Each slot of PATTERN takes a place of its kind near the last one (a random one of the three nearest
 * not used yet), so the camera moves round the campus by neighbours and no two plays are the same.
 * `lite`: only places within LITE_REACH of `focus`, no big views, and the opening and closing circle `focus`.
 * The middle lists more shots than MIDDLE_END leaves time for: the player skips a shot that fails its checks and
 * goes to the closing once MIDDLE_END has played.
 * @returns {{ opening: object, middle: object[], closing: object }}
 */
export function planPlay({ places = [], volumes = [], rooms: roomList = [], graph = null, rng = Math.random, lite = false, focus = null } = {}) {
  const near = p => !lite || !focus || Math.hypot(p.x - focus[0], p.z - focus[1]) <= LITE_REACH;
  const pool = subjects(places).filter(near);
  const rooms = volumes.flatMap(v => v.levels.map(l => ({ v, l, x: ringMid(v.ring, 0), z: ringMid(v.ring, 1) }))).filter(near);
  const views = lite ? [] : VIEWS.map(v => ({ ...v })); // the player writes the ground height into its copy
  const used = new Set(), middle = [];
  let at = lite && focus ? { x: focus[0], z: focus[1] } : { x: CENTRE[0], z: CENTRE[1] };
  const pick = list => {
    const free = list.filter(p => !used.has(p)).sort((a, b) => Math.hypot(a.x - at.x, a.z - at.z) - Math.hypot(b.x - at.x, b.z - at.z));
    return free.length ? free[Math.floor(rng() * Math.min(3, free.length))] : null;
  };
  for (const kind of PATTERN) {
    let shot = null;
    if (kind === 'view') {
      const v = views.splice(Math.floor(rng() * views.length), 1)[0];
      if (v) shot = v;
    } else if (kind === 'inside') {
      const r = pick(rooms);
      if (r) {
        used.add(r); at = r;
        // the other storeys not used yet, nearest first, are its fallbacks: a storey with nothing to show (no glass,
        // void or opening in view) is skipped for the next
        const lists = [r, ...rooms.filter(q => !used.has(q)).sort((a, b) => Math.hypot(a.x - r.x, a.z - r.z) - Math.hypot(b.x - r.x, b.z - r.z))]
          .map(q => insideFor(q.v, q.l, roomList.filter(p => p.building === q.v.building && p.floor === q.l.floor))).filter(c => c.length);
        if (lists.length) shot = { ...lists[0][0], alternates: lists[0].slice(1), fallbacks: lists.slice(1) };
      }
    } else {
      // walks head for a building, a face to look at; an arc may circle a quad or a field with its buildings round it
      const p = pick(kind === 'walk' ? pool.filter(q => q.kind === 'building') : pool);
      if (p) {
        used.add(p); at = p;
        const walks = kind === 'walk' ? walksFor(graph, p, rng) : [];
        shot = walks.length ? { ...walks[0], alternates: walks.slice(1) } : arcFor(p, rng);
      }
    }
    if (shot) middle.push(shot);
  }
  return { opening: opening(lite, focus), middle, closing: closing(lite, focus) };
}

const ringMid = (ring, k) => ring.reduce((s, p) => s + p[k], 0) / ring.length;

// ---- poses ----

const lerp3 = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
const lift = (p, y) => [p[0], p[1] + y, p[2]];

/**
 * The camera pose `t` seconds into a shot. Heights the player looked up before the shot started: `shot.base`
 * (arc: ground at its centre; view: ground at shot.ground), `shot.heights` (walk: smoothed ground under each
 * point of the line) and `shot.subjectY` (walk: the ground where it ends; it looks at the building's middle 4 m
 * above that, its lower storeys). `still` (reduced motion) holds the middle of the move. The film plays in orbit mode with the polar
 * limit lifted (cinema.js), so an eye-level camera may look up at a building on higher ground.
 * @returns {{ position: number[], target: number[] }}
 */
export function poseAt(shot, t, still = false) {
  const k = still ? 0.5 : glide(t / shot.seconds), base = shot.base ?? 0;
  if (shot.kind === 'arc') {
    const a = shot.a0 + shot.sweep * k, r = shot.radius * (1 - shot.shrink * k);
    return {
      position: [shot.cx + Math.sin(a) * r, base + shot.height * (1 - shot.drop * k), shot.cz + Math.cos(a) * r],
      target: [shot.cx, base + shot.look, shot.cz],
    };
  }
  if (shot.kind === 'walk') {
    const line = shot.line, s = k * (line.length - 1), i = Math.min(line.length - 2, Math.floor(s)), f = s - i;
    const x = line[i][0] + (line[i + 1][0] - line[i][0]) * f, z = line[i][1] + (line[i + 1][1] - line[i][1]) * f;
    const h = shot.heights ? shot.heights[i] + (shot.heights[i + 1] - shot.heights[i]) * f : base;
    return { position: [x, h + EYE, z], target: [shot.tx, (shot.subjectY ?? h) + 4, shot.tz] };
  }
  if (shot.kind === 'inside') {
    const s = shot.glide * k, x = shot.from[0] + shot.dir[0] * s, z = shot.from[1] + shot.dir[1] * s;
    return { position: [x, shot.eyeY, z], target: [x + shot.dir[0] * 10, shot.eyeY - 0.5, z + shot.dir[1] * 10] };
  }
  return { position: lift(lerp3(shot.from.position, shot.to.position, k), base), target: lift(lerp3(shot.from.target, shot.to.target, k), base) };
}

/** Points of a shot's camera path (`n` + 1 samples, ends included) for the player's checks. */
export function pathOf(shot, n = 8) {
  return Array.from({ length: n + 1 }, (_, i) => poseAt(shot, (shot.seconds * i) / n));
}

/** The [x, z] spots whose tiles a shot needs: its subject or centre and the camera path's start, middle and end. */
export function spotsOf(shot) {
  const s = [];
  if (shot.kind === 'arc') s.push([shot.cx, shot.cz]);
  else if (shot.ground) s.push(shot.ground);
  else if (shot.subject) s.push([shot.subject.x, shot.subject.z]);
  if (shot.kind === 'walk') s.push(shot.line[0], shot.line[shot.line.length >> 1], shot.line[shot.line.length - 1]);
  if (shot.kind === 'inside') s.push(shot.from);
  if (shot.kind === 'view') s.push([shot.from.position[0], shot.from.position[2]], [shot.to.position[0], shot.to.position[2]]);
  if (shot.kind === 'arc') for (const k of [0, 0.5, 1]) { const a = shot.a0 + shot.sweep * k; s.push([shot.cx + Math.sin(a) * shot.radius, shot.cz + Math.cos(a) * shot.radius]); }
  return s;
}

// ---- idle start and stop ----

/**
 * Why the film may not start by itself now, or null when it may. `f`: facts the viewer gathers (viewer/ui.js).
 * Order is only the order of the reasons reported.
 */
export function idleBlock(f) {
  if (!f.ready) return 'loading';
  if (f.hidden) return 'hidden tab';
  if (f.follow) return 'follow me';
  if (f.route) return 'route';
  if (f.tour) return 'tour';
  if (f.hunt) return 'hunt';
  if (f.measure) return 'measure';
  if (f.search) return 'search';
  if (f.dialog) return 'dialog';
  if (f.sheet) return 'panel';
  if (f.lowBattery) return 'low battery';
  return null;
}

/**
 * What stopping gives back, from the state saved at the start: the time shown (the default light, or the
 * date the user had), and the mode with where to stand. `keepView`: the user took the view with a mode key,
 * so only the light comes back.
 */
export function restoreOf(before, keepView = false) {
  return {
    time: before.preset ? 'preset' : 'date',
    pose: keepView ? null : before.mode,
    walkAt: !keepView && before.mode === 'walk' ? before.walker : null,
  };
}

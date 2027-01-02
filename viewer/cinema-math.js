// Film: the shots made from the campus data, round a place of viewer/places.json, in an interior of viewer/rooms.json or
// along the paths of viewer/paths.json, the poses of every shot, the film's train, and when the film may start by itself.
// viewer/film-plan.js draws a film from them and the library (film-shots.js). Pure, no imports from three:
// viewer/cinema.js plays the rows and checks each made shot against the built collision before it shows it. Positions are viewer metres (x east, y up, -z grid north).
import { STEPS, STREET } from './route-math.js';
import { inRing, edgeGap } from './rooms-math.js';
import { shotPose, lensFor, BASE_FOV } from './shot-math.js';

const DEG = Math.PI / 180;
/** Seconds with no input before the film starts by itself. */
export const IDLE_SECONDS = 30;
/** Eye height of the ground-level and interior shots. */
export const EYE = 1.65;

/** The instant (ms) of a light at share `k` of its shot: `sun` holds the sunrise and the sunset (ms) of the film's day. */
export const lightInstant = ([from, a, b = a], k, sun) => (from === 'rise' ? sun.sunrise : sun.sunset) + (a + (b - a) * k) * 60000;

/** Smootherstep: starts and ends at rest, no jolt. */
export function ease(t) {
  const x = Math.min(1, Math.max(0, t));
  return x * x * x * (x * (x * 6 - 15) + 10);
}
/** A screensaver move: mostly eased, with a third of its mean speed left at each end so a cross-fade carries it. */
export const glide = t => 0.35 * Math.min(1, Math.max(0, t)) + 0.65 * ease(t);

// ---- generated shots ----

/** Places a shot may be about: buildings, landmarks and sports grounds big enough to fill a frame, but not where the campus is heated, repaired and run. */
export const subjects = places => (places ?? []).filter(p => ['building', 'landmark', 'sports'].includes(p.kind) && p.r >= 15 && !/\b(Plant|Maint\w*|Facilities|Police|Yard)\b/.test(p.name));

/**
 * Camera moves round a place, each a part of a circle whose radius and height change: `orbit` round it, `rise` up and away from it until its
 * neighbours are in the picture, `dive` down to it from high up, `plan` from straight above, turning. They stay on the side of the sun: south to
 * west of it, in the morning south to east. Radius and height grow with the place.
 */
const MOVES = {
  orbit: (r, u) => ({ seconds: 26, radius: Math.min(220, Math.max(80, r * 2.4 + 30)), high: 0.5 + 0.2 * u, sweep: 56, shrink: 0.12, drop: 0.12 }),
  rise: (r, u) => ({ seconds: 24, radius: r * 1.5 + 40, high: 0.55, sweep: 14 + 16 * u, shrink: -1.1, drop: -1.7 }),
  dive: (r, u) => ({ seconds: 24, radius: r * 3 + 120, high: 0.75, sweep: 20 + 20 * u, shrink: 0.5, drop: 0.55 }),
  plan: (r, u) => ({ seconds: 22, radius: 22, high: Math.max(110, r * 3) / 22, sweep: 50 + 20 * u, shrink: 0.2, drop: 0.3 }),
};
/** A move round a place: one of MOVES, the others its alternates, should something stand in its way. */
export function moveFor(place, rng = Math.random, { morning = false } = {}) {
  const side = morning ? 1 : -1, list = Object.values(MOVES).map(m => [rng(), m]).sort((a, b) => a[0] - b[0]).map(([, move]) => {
    const { high, sweep, ...m } = move(place.r, rng()), dir = rng() < 0.5 ? 1 : -1;
    return { kind: 'arc', theme: 'made', caption: place.name, subject: place, cx: place.x, cz: place.z, ...m, height: m.radius * high,
      look: Math.min(12, place.r * 0.2), a0: (side * 50 * rng() - dir * sweep / 2) * DEG, sweep: dir * sweep * DEG };
  });
  return { ...list[0], alternates: list.slice(1) };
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
    out.push({ kind: 'walk', caption: place.name, seconds: pace(len), subject: place, line: smooth(line, 4), tx: place.x, tz: place.z, len });
  }
  return out.sort((a, b) => b.len - a.len);
}
const pace = len => Math.min(40, Math.max(22, len / 1.3)); // seconds for `len` metres of a walk

/** Where the roof line may stand in the last frame of a walk, degrees over its middle (5 under its upper edge), and how far the camera looks up for it. */
const ROOF_AT = 20, LOOK_UP = 8;
/**
 * Ends a walk where all of its building's height is still in the frame (any nearer the picture is a piece of wall) and sets how
 * high the camera looks (`shot.lift`), so that its roof is in it. `ground`: the height under each point of its line;
 * `rise(position)`: degrees from the eye there up to the roof line. Returns how many points of the line are left, 0 when
 * less than 20 m of the walk are.
 */
export function frameWalk(shot, ground, rise) {
  const eye = i => [shot.line[i][0], ground[i] + EYE, shot.line[i][1]];
  let n = shot.line.length, up = 0;
  while (n > 10 && (up = rise(eye(n - 1))) > ROOF_AT + LOOK_UP) n--;
  if (n <= 10) return 0;
  const [x, , z] = eye(n - 1);
  if (n < shot.line.length) { shot.line = shot.line.slice(0, n); shot.len = (n - 1) * 2; shot.seconds = pace(shot.len); }
  shot.lift = Math.max(4, EYE + Math.tan(Math.max(0, up - ROOF_AT) * DEG) * Math.hypot(shot.tx - x, shot.tz - z));
  return n;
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

// ---- a play ----

/**
 * The train of the film: of the trains that go `dir` and stand at the `stop` of a place (film-shots.js `rail`) 10 minutes or more before
 * `sunset` (seconds after midnight), the one nearest to 45 minutes before it, when the sun is low but still lights the
 * level ground; or null. `through`: only one that goes on past the last station. `at`: when it arrives; `time`: its listed second; `light`: the moment
 * when it arrives, but no later than 14.2 minutes before sunset, after which the sun is too low for its shadows.
 */
export function railFor(runs, sunset, { stop, dir, through = false }) {
  let at = null, time = null;
  for (const r of runs ?? []) {
    if (r.dir !== dir || through && !r.through) continue;
    const comes = r.stops.find(s => s.name === stop)?.from ?? Infinity, off = t => Math.abs(sunset - 2700 - t);
    if (comes <= sunset - 600 && (at === null || off(comes) < off(at))) { at = comes; time = r.time; }
  }
  return at === null ? null : { at, time, light: ['set', Math.min(-14.2, (at - sunset) / 60)] };
}

// ---- the pace of a shot ----

const SLOW_S = 6, CRAWL = 0.15, PACE_S = 0.8; // seconds of a shot before its end in which it slows down, its least pace, and the time in which the pace follows
/**
 * The pace of a shot one step of `dt` seconds on, as a share of its own: 1, but while it `waits` for the next one to be ready it gets slower toward its
 * end (`left`: seconds of it that are still to come). So a wait is a slow move and no still: the last 6 s take up to 18. Ready, it takes up its pace again.
 */
export function paceOn(pace, { left, waits, dt }) {
  const goal = waits ? Math.min(1, Math.max(CRAWL, left / SLOW_S)) : 1;
  return pace + (goal - pace) * (1 - Math.exp(-dt / PACE_S));
}

// ---- poses ----

/**
 * The camera pose `t` seconds into a shot. A library shot (kind 'keys') brings its own lens and near plane. Heights the
 * player looked up before a generated shot started: `shot.base` (arc: ground at its centre), `shot.heights` (walk:
 * smoothed ground under each point of the line) and `shot.subjectY` (walk: the ground where it ends; it looks at the
 * building's middle 4 m above that, its lower storeys, or `shot.lift` for a high one: frameWalk). `still` (reduced motion) holds one pose of the move. The film
 * plays in orbit mode with the polar limit lifted (cinema.js), so an eye-level camera may look up at a building on higher ground.
 * @returns {{ position: number[], target: number[], fov?: number, near?: number }}
 */
export function poseAt(shot, t, still = false) {
  if (shot.kind === 'keys') return shotPose(shot, t, still);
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
    return { position: [x, h + EYE, z], target: [shot.tx, (shot.subjectY ?? h) + (shot.lift ?? 4), shot.tz] };
  }
  const s = shot.glide * k, x = shot.from[0] + shot.dir[0] * s, z = shot.from[1] + shot.dir[1] * s; // inside
  return { position: [x, shot.eyeY, z], target: [x + shot.dir[0] * 10, shot.eyeY - 0.5, z + shot.dir[1] * 10] };
}

/** Points of a shot's camera path (`n` + 1 samples, ends included) for the player's checks. */
export function pathOf(shot, n = 8) {
  return Array.from({ length: n + 1 }, (_, i) => poseAt(shot, (shot.seconds * i) / n));
}

/**
 * What a shot looks at from its start to its end, for world.foresee: its pose at the start and after each quarter, with the lens for a picture of this
 * `aspect`. `floor`: the height of the ground under a shot that has not looked it up yet; `later`: as world.foresee takes it.
 */
export const viewsOf = (shot, { aspect, floor = 0, later = 0 }) => pathOf({ ...shot, base: shot.base ?? floor }, 4)
  .map(({ position, target, fov }) => ({ position, target, fov: fov ? lensFor(fov, aspect) : BASE_FOV, later }));

/** The [x, z] spots whose tiles a shot needs: the camera path's start, middle and end, and what it looks at (a library shot: at the start and the end). */
export function spotsOf(shot) {
  if (shot.kind === 'keys') {
    const xz = p => [p[0], p[2]];
    return [...[0, 0.5, 1].map(k => xz(shotPose(shot, k * shot.seconds).position)), xz(shot.look[0]), xz(shot.look.at(-1))];
  }
  if (shot.kind === 'arc') return [[shot.cx, shot.cz], ...[0, 0.5, 1].map(k => { const a = shot.a0 + shot.sweep * k; return [shot.cx + Math.sin(a) * shot.radius, shot.cz + Math.cos(a) * shot.radius]; })];
  const subject = [shot.subject.x, shot.subject.z];
  if (shot.kind === 'walk') return [subject, shot.line[0], shot.line[shot.line.length >> 1], shot.line[shot.line.length - 1]];
  return [subject, shot.from]; // inside
}

// ---- idle start and stop ----

/**
 * Why the film may not start by itself now, or null when it may. `f`: facts the viewer gathers (viewer/ui.js).
 * Order is only the order of the reasons reported.
 */
export function idleBlock(f) {
  if (!f.ready) return 'loading';
  if (f.hidden) return 'hidden tab';
  if (f.owner) return f.owner; // the tour, measure or follow me drives the view (app.view)
  if (f.route) return 'route';
  if (f.search) return 'search';
  if (f.dialog) return 'dialog';
  if (f.sheet) return 'panel';
  if (f.lowBattery) return 'low battery';
  if (f.away) return 'away';
  return null;
}

/**
 * What stopping gives back of the view, from the state saved at the start: the mode with where to stand. `keepView`:
 * the user took the view with a mode key, so only the light comes back.
 */
export function restoreOf(before, keepView = false) {
  return {
    pose: keepView ? null : before.mode,
    walkAt: !keepView && before.mode === 'walk' ? before.walker : null,
  };
}

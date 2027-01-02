// Film: an idle screensaver. A slow camera plays films that film-plan.js draws anew each time from the library of the
// place shown (PLACES) and from its map: the first shot near the visitor, then the whole place. Each row of a plan is
// one shot with its own lens, light and weather, some with a train, some with the floodlights of a field on. It starts from the Film button (N) or by
// itself after IDLE_SECONDS with no input; any input stops it and gives back the view, the mode, the time, the weather
// and the trains. A shot made while the film runs is checked against the built collision before it shows and skipped
// when it fails; the library's own are checked in CI (tools/viewer-test/smoke.mjs).
// Joins are cross-fades: the last frame of a shot is copied to a page canvas and dissolves into the next. All that
// changes between two shots (light, weather, train, shadow box, lens) changes behind it.
import { CAMPUS } from './geo.js';
import { compileReady } from './compile.js';
import { sunTimes } from './sun.js';
import { squareDistance } from './schedule.js';
import { inRing, ringGap } from './rooms-math.js';
import { planPlay, nextProgramme } from './film-plan.js';
import { railFor, lightInstant, paceOn, poseAt, pathOf, spotsOf, viewsOf, frameWalk, idleBlock, restoreOf, IDLE_SECONDS, EYE } from './cinema-math.js';
import { MONTCLAIR } from './film-shots.js';
import { lensFor } from './shot-math.js';
import { montclairClock, clockText } from './finds-math.js';

const LOAD_WAIT_MS = 8000;      // longest wait for the tiles under a shot; a generated shot whose tiles are not in is skipped
const AGAIN_WAIT_MS = 2000;     // the same for what a shot will show, once one of the shots before it has waited in vain
const READY_WAIT_MS = 300;      // the same for one that was got ready while the last one played: a level of each square stands, and the finer tiles come as it starts
const LEAD_MS = 12000;          // longest time that the user's own view goes on before the first shot
const LEAD_TURN = 0.6, LEAD_IN_S = 3; // degrees a second that it turns meanwhile, and how long it takes to begin
const FADE_MS = 1400;           // the dissolve from one shot into the next
const MATCH_MS = 2200;          // a match: the old frame gives way evenly to a frame of the same shape
const DRAW_WAIT_MS = 2000;      // longest wait for a shot's first two frames behind the still
const STILL_PX = 2560;          // the still's width at most: on a large screen a smaller one shows a drop in sharpness at every join
const PLAY_LIMIT_MS = 20 * 60000; // after this the film stops and waits for input before it starts again by itself
const MOVE_GRACE_MS = 2000;     // pointer moves this soon after the start do not stop it (the hand leaving the button)
const MOVE_PX = 12;             // a pointer move stops it only past this many pixels

/** What the film is made of in each other place (film-shots.js says how). Its file comes when a film starts there, by another address after a failure (fetching.js `bring`). */
let fails = 0;
const PLACES = { bloomfield: () => (fails ? import(`${import.meta.resolve('./film-bloomfield.js')}?${fails}`) : import('./film-bloomfield.js')).then(m => m.BLOOMFIELD, e => { fails++; throw e; }) };

const STORE = 'campus-film', SEEN = 200, PLAYED = 16; // how much of what played is remembered
/** What played on this device before: { seen, played }, names only. */
function recall() {
  const names = (list, most) => (Array.isArray(list) ? list.filter(n => typeof n === 'string').slice(-most) : []);
  try { const { seen, played } = JSON.parse(localStorage.getItem(STORE)) ?? {}; return { seen: names(seen, SEEN), played: names(played, PLAYED) }; } catch { return { seen: [], played: [] }; }
}

/**
 * @param app the shared app object (see docs/VIEWER.md)
 * @returns {{ start(options?: { programme?: string }): void, stop(): void, watchIdle(facts: () => object): void, readonly running: boolean, readonly phase: string }}
 */
export function createCinema(app) {
  const { THREE, camera, controls, canvas } = app;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const params = new URLSearchParams(location.search);
  // seconds before the idle start; 0 turns it off. Automated browsers (screenshots, smoke test) get 0 unless ?idle= says.
  const idleSeconds = params.has('idle') ? Number(params.get('idle')) || 0 : navigator.webdriver ? 0 : IDLE_SECONDS;

  // phase: 'off' | 'starting' (waiting for a walker to land) | 'joining' (frozen frame, next shot loading) | 'playing'
  let phase = 'off', token = 0, asked = 0, shot = null, row = null, rowsNow = [], t0 = 0, before = null, startedAt = 0, turned = false;
  let at = 0, beat = 0, pace = 1, waits = false, leads = 0; // seconds into the shot, when that was reckoned, its pace, whether the next one is still to get ready; since when the user's own view goes on (0: it does not)
  const skips = [], joins = []; // the last shots that failed their checks, with the reason, and the last joins in ms (tests read them)
  // the library's shots and the programmes that played, in order, kept on the device so that the next film, today or next week, shows what is new to this visitor first
  const { seen, played } = recall();
  function keep() {
    seen.splice(0, seen.length - SEEN); played.splice(0, played.length - PLAYED);
    try { localStorage.setItem(STORE, JSON.stringify({ seen, played })); } catch { /* private mode */ }
  }
  // who flies through a shot with `fly` (flier.js): a promise of it, by another address after a failure; and whether the visitor is on open wings now
  let flier = null, flew = null, flierFails = 0, gliding = false;
  app.on('glide', ({ on }) => { gliding = on; });
  /** It is ready to fly. False when its file does not come, or not within LOAD_WAIT_MS: then its shot is skipped. */
  async function brings() {
    flew ??= (flierFails ? import(`${import.meta.resolve('./flier.js')}?${flierFails}`) : import('./flier.js')).then(m => (flier = m.createFlier(app)));
    try { return await Promise.race([flew.then(f => f.bring()).then(() => true), sleep(LOAD_WAIT_MS).then(() => false)]); } catch (e) { console.warn('film:', e); if (!flier) { flew = null; flierFails++; } return false; }
  }
  let came = 0, compiled = -1; // counts what joins the campus, and how much of it had come by the last compile (compileNew)
  for (const e of ['tile', 'level', 'scene:complete', 'ground']) app.on(e, () => { came++; });
  let sun = null, gaveUp = false, moveFrom = null, polar = controls.maxPolarAngle, graph = null, wanted = null, place = MONTCLAIR;

  const root = document.createElement('div');
  root.className = 'cine'; root.hidden = true;
  root.innerHTML = `<canvas class="cine-still"></canvas><p class="cine-name" aria-live="polite"></p>`;
  (document.getElementById('overlay') || document.body).appendChild(root);
  const still = root.querySelector('.cine-still'), stillCtx = still.getContext('2d');
  const name = root.querySelector('.cine-name');

  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const floor = () => (isFinite(app.bounds.min.y) ? app.bounds.min.y : 120);
  const running = () => phase === 'joining' || phase === 'playing';
  const replay = el => { el.classList.remove('show'); void el.offsetWidth; el.classList.add('show'); };

  function apply(p) {
    app.setLens(p.fov ? lensFor(p.fov, camera.aspect) : 50, { near: p.near ?? 0.5 });
    camera.position.set(...p.position); controls.target.set(...p.target); camera.lookAt(controls.target);
  }

  /** Hold the frame on screen: draw it now and copy it to the page canvas (same task, so the buffer is still there). */
  function freeze() {
    app.look.update(controls.target, false); app.look.render(false);
    const k = Math.min(1, STILL_PX / canvas.width);
    still.width = Math.max(1, Math.round(canvas.width * k)); still.height = Math.max(1, Math.round(canvas.height * k));
    stillCtx.drawImage(canvas, 0, 0, still.width, still.height);
    still.style.transition = 'none'; still.style.opacity = '1';
    hide(true);
  }
  // Under the still nothing is drawn (app.covered): frames of rain that nobody sees would hold up the tiles, the collision
  // and the compile of the next shot. The loading overlay has the same flag (viewer/ui.js) and keeps it while it is up.
  let hidden = false;
  function hide(on) {
    if (on ? app.covered : !hidden) return;
    app.covered = hidden = on;
    if (!on) app.invalidate();
  }
  function dissolve(join) {
    void still.offsetWidth;
    // ease-out: the old frame is mostly gone in the first half second, so a dark frame over a bright sky does not
    // linger as a pale double image
    const ms = (join === 'match' ? MATCH_MS : FADE_MS) * (calm ? 1.4 : 1);
    still.style.transition = `opacity ${ms}ms ${join === 'match' ? 'linear' : 'cubic-bezier(0.05, 0.8, 0.2, 1)'}`; still.style.opacity = '0';
  }

  // ---- checks against the built collision ----
  const _o = new THREE.Vector3(), _d = new THREE.Vector3();
  /** Distance to the first surface from a to b, or Infinity when the line is clear. */
  function blocked(a, b) {
    _o.set(...a); _d.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
    const len = _d.length(); if (len < 1e-3) return Infinity;
    const hit = app.world.raycast(_o, _d.divideScalar(len), len, { builtOnly: true });
    return hit ? hit.distance : Infinity;
  }
  // collision for the shot is built first (show: world.warm, 6 ms in a task, so input still stops the film
  // at once); the checks use only built collision and never stall a frame
  const groundAt = (x, z, fromY = null) => app.world.groundAt(x, z, fromY, { builtOnly: true });

  /**
   * Squares ({ x, z, r }) whose collision a shot's checks use. Ground-level shots: one round the whole path and its
   * subject. Aerial shots: a small one under each camera point and one round the subject and its neighbours (an arc
   * 600 m across would otherwise build collision for most of the campus).
   */
  function areas(s) {
    const path = pathOf(s, s.kind === 'keys' ? 24 : 8);
    if (s.kind === 'keys') return path.map(({ position: p }) => ({ x: p[0], z: p[2], r: Math.max(12, gapOf(s) + 4) }));
    if (s.kind === 'arc') {
      const out = path.map(({ position: p }) => ({ x: p[0], z: p[2], r: 10 }));
      if (s.subject) out.push({ x: s.subject.x, z: s.subject.z, r: s.subject.r + 60 });
      return out;
    }
    const pts = [...spotsOf(s), ...path.flatMap(p => [[p.position[0], p.position[2]], [p.target[0], p.target[2]]])];
    const xs = pts.map(p => p[0]), zs = pts.map(p => p[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), z0 = Math.min(...zs), z1 = Math.max(...zs);
    return [{ x: (x0 + x1) / 2, z: (z0 + z1) / 2, r: Math.max(x1 - x0, z1 - z0) / 2 + 20 }];
  }

  /** Sets the heights the shot needs (shot.base, shot.heights); returns why its camera path fails, or null. */
  function settle(s) {
    if (s.kind === 'keys') return hits(s);
    if (s.kind === 'arc') s.base = groundAt(s.cx, s.cz) ?? floor();
    if (s.kind === 'walk') {
      const all = s.line.map(([x, z]) => groundAt(x, z));
      if (all.some(h => h === null)) return 'no ground under the walk';
      const raw = all.slice(0, frameWalk(s, all, p => rise(s, p)));
      if (!raw.length) return 'too near for the whole building';
      // a covered walk or a bridge overhead gives a roof, not the path: such a jump fails the shot
      for (let i = 1; i < raw.length; i++) if (Math.abs(raw[i] - raw[i - 1]) > 1.5) return 'a roof over the walk';
      // the ground where the walk ends: a lookup at the building's middle would give its roof
      s.subjectY = raw[raw.length - 1];
      s.heights = raw.map((h, i) => {
        const w = raw.slice(Math.max(0, i - 3), i + 4);
        return Math.max(h - 0.2, w.reduce((a, b) => a + b, 0) / w.length);
      });
    }
    return clear(s);
  }

  /** Degrees from `p` up to the roof line of the building a walk heads for: the highest ray toward it that meets a wall. */
  function rise(s, p) {
    const level = { position: p, target: [s.tx, p[1], s.tz] }, far = Math.hypot(s.tx - p[0], s.tz - p[2]) + s.subject.r;
    for (let up = 57; up > 0; up -= 3) if ([-12, 0, 12].some(yaw => probe(p, aim(level, yaw, up), far).d < Infinity)) return up;
    return 0;
  }

  /** Metres a library shot keeps from every surface: 0.6, or half as much again as its near plane, which would cut it open. */
  const gapOf = s => Math.max(0.6, (s.near ?? 0.3) * 1.5);
  /** Why a shot of the library fails, or null. For the smoke test: the library is checked in CI, not while a visitor watches. */
  function hits(s) {
    const path = pathOf(s, 24), dirs = [], gap = gapOf(s); crowns = treesFor(s);
    for (const x of [-1, 0, 1]) for (const y of [-1, 0, 1]) for (const z of [-1, 0, 1]) if (x || y || z) dirs.push([x, y, z].map(v => v / Math.hypot(x, y, z)));
    for (let i = 0; i < path.length; i++) {
      const p = path[i].position;
      if (i && blocked(path[i - 1].position, p) < Infinity) return `something across the path at ${i}/24`;
      if (dirs.some(d => blocked(p, p.map((v, k) => v + d[k] * gap)) < Infinity)) return `a surface within ${gap} m at ${i}/24`;
      if (treeHit(p, aim(path[i], 0, 0), 3) < Infinity) return `a tree within 3 m of the lens at ${i}/24`;
    }
    for (const pose of [poseAt(s, 0), poseAt(s, s.seconds), poseAt(s, 0, true)]) {
      const d = pose.target.map((v, k) => v - pose.position[k]), l = Math.hypot(...d), far = s.ahead ?? 10;
      if (blocked(pose.position, pose.position.map((v, k) => v + d[k] / l * far)) < Infinity) return `a surface within ${far} m of the lens`;
    }
    return null;
  }

  const _up = new THREE.Vector3(0, 1, 0), DEG = Math.PI / 180, _r = new THREE.Vector3(), _q = new THREE.Vector3();
  /** The view direction of a pose turned `yaw` degrees right and `pitch` degrees up. */
  function aim({ position: p, target: t }, yaw, pitch) {
    const fx = t[0] - p[0], fz = t[2] - p[2], a = Math.atan2(fx, fz) - yaw * DEG;
    const e = Math.atan2(t[1] - p[1], Math.hypot(fx, fz)) + pitch * DEG;
    return _r.set(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e));
  }
  /**
   * The first opaque surface along a ray from `p`, through up to three panes of glass (see-through materials):
   * { d, point, glass } with `glass` the distance to the first pane (Infinity: none). d Infinity: nothing within `far`.
   */
  function probe(p, dir, far = 80) {
    _q.set(...p); let gone = 0, glass = Infinity;
    for (let i = 0; i < 4; i++) {
      const hit = app.world.raycast(_q, dir, far - gone, { builtOnly: true });
      if (!hit) return { d: Infinity, point: null, glass };
      const m = Array.isArray(hit.object.material) ? hit.object.material[0] : hit.object.material;
      if (!m?.transparent) return { d: gone + hit.distance, point: hit.point.clone(), glass };
      glass = Math.min(glass, gone + hit.distance);
      gone += hit.distance + 0.05; _q.addScaledVector(dir, hit.distance + 0.05);
    }
    return { d: Infinity, point: null, glass };
  }
  // the nearest surface along a ray, glass included: a pane at 2 m fills the frame as much as a wall does
  // trees are not in the collision: their crowns (and trunks) near a ground-level shot, looked up once per check
  // (app.treesNear, trees.js crownsNear), each an ellipsoid of its half-size
  let crowns = [];
  function treesFor(s) {
    if (s.kind !== 'walk' && s.kind !== 'inside' && s.kind !== 'keys') return [];
    const own = s.kind === 'keys', e = own ? { ...areas(s)[12], r: 60 } : areas(s)[0];
    // a tree that is no instance comes as the ball round its mesh, trunk and all: its crown is about 0.7 of that, and a
    // ball over 20 m holds a whole group of trees. A walk keeps out of both; a shot of the library was looked at
    const trees = (app.treesNear?.(e.x, e.z, e.r) ?? []).filter(t => !own || t.base || t.s.x < 20);
    return trees.map(t => (own && !t.base ? { c: t.c, s: t.s.clone().multiplyScalar(0.7) } : t)).flatMap(t => (t.base
      ? [t, { c: new THREE.Vector3(t.base.x, t.base.y + t.trunkH / 2, t.base.z), s: new THREE.Vector3(0.5, t.trunkH / 2 + 0.2, 0.5) }]
      : [t]));
  }
  /** Distance along a ray from `p` to the first crown or trunk, 0 from inside one, Infinity when none is within `far`. */
  function treeHit(p, dir, far) {
    let best = Infinity;
    for (const { c, s } of crowns) {
      const ox = (p[0] - c.x) / s.x, oy = (p[1] - c.y) / s.y, oz = (p[2] - c.z) / s.z;
      const dx = dir.x / s.x, dy = dir.y / s.y, dz = dir.z / s.z;
      const a = dx * dx + dy * dy + dz * dz, b = 2 * (ox * dx + oy * dy + oz * dz), k = ox * ox + oy * oy + oz * oz - 1;
      if (k <= 0) return 0;
      const disc = b * b - 4 * a * k; if (disc < 0) continue;
      const t = (-b - Math.sqrt(disc)) / (2 * a);
      if (t > 0 && t < best && t <= far) best = t;
    }
    return best;
  }
  // the nearest surface along a ray, a pane of glass included (it fills the frame as much as a wall does)
  const near = (p, dir, far) => { const r = probe(p, dir, far); return Math.min(r.d, r.glass); };
  // a tree is let closer than a wall: campus paths are lined with them, and a crown at the side of the frame is a
  // view; one filling the frame is not
  const TREE_SIDE = 4, TREE_AHEAD = 6;
  const FAN = [-38, -25, -12, 12, 25, 38]; // degrees off the view, to the edges of a 16:9 frame (about 40 degrees each side)
  const WALK_SIDE = 7, ROOM_SIDE = 2.5, ROOM_AHEAD = 8;

  /**
   * An interior pose has a subject when it looks at something with depth: glass within 30 m (a glass wall, the
   * newsroom's glazing, windows out), a void or stair ahead (a ray 25 degrees down finds no floor at the storey),
   * or an opening out of the building (a ray that leaves the volume's plan). A grey room ending in plain walls has none.
   */
  function roomSubject(pose, level, ring) {
    for (const yaw of [0, -20, 20, -35, 35]) {
      const flat = probe(pose.position, aim(pose, yaw, 0));
      if (flat.glass <= 30) return true;
      if (flat.point && ring && !inRing(ring, flat.point.x, flat.point.z) && ringGap(ring, flat.point.x, flat.point.z) > 1) return true;
      const down = probe(pose.position, aim(pose, yaw, -25), 15);
      if (!down.point || down.point.y < level - 1.5) return true;
    }
    return false;
  }

  function clear(s) {
    crowns = treesFor(s);
    // a tree within `side` along a frame ray, and in front of the first opaque surface (a wall hides what is behind it)
    const treeNear = (pose, yaw, pitch, side) => {
      const dir = aim(pose, yaw, pitch).clone(), t = treeHit(pose.position, dir, side);
      return t < side && t < probe(pose.position, dir, side).d;
    };
    if (s.kind === 'inside') {
      const level = s.eyeY - EYE, a = poseAt(s, 0).position;
      // the glide fits the room: it stops 8 m short of the first wall ahead (eye or knee height), at least 4 m long,
      _o.set(s.dir[0], 0, s.dir[1]);
      const free = Math.min(...[a[1], level + 0.5].map(y => probe([a[0], y, a[2]], _o.clone(), s.glide + ROOM_AHEAD).d));
      // and 1.5 m short of where the storey's floor ends (a ledge over a double-height hall looks out over it)
      let floorRun = 0;
      for (; floorRun < s.glide + 1.5; floorRun += 1) {
        const g = groundAt(a[0] + s.dir[0] * floorRun, a[2] + s.dir[1] * floorRun, s.eyeY);
        if (g === null || Math.abs(g - level) > 0.6) break;
      }
      const glide = Math.min(s.glide, free - ROOM_AHEAD, floorRun - 1.5);
      if (glide < 4) return free - ROOM_AHEAD < 4 ? 'a wall across the glide' : 'no floor';
      s.glide = glide; s.seconds = Math.min(30, Math.max(20, s.glide / 0.5));
      const path = pathOf(s), end = path[path.length - 1].position;
      // a floor under the start and the end of the glide, a ceiling over the start
      for (const p of [a, end]) { const g = groundAt(p[0], p[2], p[1]); if (g === null || Math.abs(g - level) > 0.6) return 'no floor'; }
      if (blocked(a, [a[0], a[1] + 8, a[2]]) === Infinity) return 'no ceiling';
      // at the start, the middle and the end: no wall within 8 m ahead or 2.5 m at the sides of the frame, and a subject
      const ring = app.rooms.volumes.find(v => v.id === s.volume)?.ring;
      for (const pose of [path[0], path[path.length >> 1], path[path.length - 1]]) {
        if (near(pose.position, aim(pose, 0, 0), ROOM_AHEAD) < ROOM_AHEAD) return 'a wall ahead';
        if (FAN.some(yaw => near(pose.position, aim(pose, yaw, 0), ROOM_SIDE) < ROOM_SIDE)) return 'a wall at the side';
        if ([0, ...FAN].some(yaw => treeNear(pose, yaw, 0, TREE_AHEAD))) return 'a tree in the frame'; // through the glass
        // a wall or pane running beside the glide (the frame's side rays meet it only far ahead)
        if ([-90, -60, 60, 90].some(yaw => near(pose.position, aim(pose, yaw, 0), 2) < 2)) return 'along a wall';
        if (!roomSubject(pose, level, ring)) return 'nothing with depth in view';
      }
      return null;
    }
    const path = pathOf(s, s.kind === 'walk' ? 12 : 8);
    let misses = 0;
    for (let i = 0; i < path.length; i++) {
      const { position: p, target: t } = path[i];
      const g = groundAt(p[0], p[2]);
      if (s.kind !== 'walk' && g !== null && p[1] - g < 25) return 'too near a roof'; // aerial shots stay well clear of roofs
      if (s.kind === 'walk') {
        if (i && blocked(path[i - 1].position, p) !== Infinity) return 'a wall across the walk';
        // the camera's own path between the points checked: no crown or trunk across it
        if (i) {
          const a = path[i - 1].position, seg = new THREE.Vector3(p[0] - a[0], p[1] - a[1], p[2] - a[2]), len = seg.length();
          if (len > 1e-6 && treeHit(a, seg.divideScalar(len), len + 0.5) <= len + 0.5) return 'through a tree';
        }
        // nothing within 7 m in the frame's sides: a wall or a building corner beside the path, 8 degrees down (low
        // things: a bin, a wall), level and 12 degrees up
        for (const pitch of [-8, 0, 12]) if (FAN.some(yaw => near(p, aim(path[i], yaw, pitch), WALK_SIDE) < WALK_SIDE)) return 'a wall beside the walk';
        // trees: no crown or trunk within 4 m in the frame's sides (up to its top corners), or 6 m ahead and overhead
        if (FAN.some(yaw => [0, 12, 25].some(pitch => treeNear(path[i], yaw, pitch, TREE_SIDE)))) return 'a tree beside the walk';
        if ([0, -12, 12].some(yaw => [0, 12, 20].some(pitch => treeNear(path[i], yaw, pitch, TREE_AHEAD)))) return 'a tree ahead';
      }
      if (!s.subject) continue;
      // the subject in sight: the first surface toward it is the subject itself (within its radius). An arc looks at
      // the roof, so nothing in the way passes; a walk looks at the lower storeys, so it must reach a wall.
      const d = Math.hypot(t[0] - p[0], t[1] - p[1], t[2] - p[2]), hit = blocked(p, t);
      if (hit < Math.max(8, d - s.subject.r - 15) || (s.kind === 'walk' && hit === Infinity)) misses++;
    }
    return misses <= 1 ? null : 'the subject hidden';
  }

  // ---- the play ----
  /**
   * The interior candidates worth a full check: those that start over the storey's floor, the 40 with the most clear
   * space ahead (two rays each, at eye and knee height; collision round the volume built first), at least 12 m.
   * Yields every 100 candidates.
   */
  async function roomy(list, over) {
    const v = app.rooms.volumes.find(q => q.id === list[0].volume);
    if (v) {
      const xs = v.ring.map(p => p[0]), zs = v.ring.map(p => p[1]);
      const r = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...zs) - Math.min(...zs)) / 2 + 10;
      await app.world.warm((Math.max(...xs) + Math.min(...xs)) / 2, (Math.max(...zs) + Math.min(...zs)) / 2, r);
      if (over()) return [];
    }
    const out = [], d = new THREE.Vector3();
    for (let i = 0; i < list.length; i++) {
      if (i % 100 === 99) { await sleep(0); if (over()) return []; }
      const c = list[i], y0 = c.eyeY - EYE; d.set(c.dir[0], 0, c.dir[1]);
      // a start over the storey's floor (not over a double-height hall or the void beside a ledge)
      const g = groundAt(c.from[0], c.from[1], c.eyeY);
      if (g === null || Math.abs(g - y0) > 0.6) continue;
      const free = Math.min(probe([c.from[0], c.eyeY, c.from[1]], d, 30).d, probe([c.from[0], y0 + 0.5, c.from[1]], d, 30).d);
      if (free >= 12) out.push({ c, free });
    }
    return out.sort((a, b) => b.free - a.free).slice(0, 40).map(o => o.c);
  }

  /**
   * Show a row's shot (a generated one: or one of its alternates) after a cross-fade. `next`: the shot after it, for what that one needs (expect).
   * `made`: what getReady found for the row, which needs no more checks. Returns the shot that plays, or null when none can.
   */
  async function show(r, next, my, made = null) {
    const s = r.shot, from = performance.now();
    phase = 'joining'; shot = null; leads = 0;
    freeze();
    // a shot that fails leaves the camera at the frame on screen, so the next freeze copies that frame again
    const held = { position: camera.position.toArray(), target: controls.target.toArray() }, lens = [camera.fov, { near: camera.near }];
    const lists = made ? [[made]] : triesOf(s);
    for (const list of lists) {
      const tries = s.kind === 'inside' && !made ? await roomy(list, () => my !== token) : list;
      if (my !== token) return null; // also when none of them is any good: the view is the user's again
      for (const c of tries) {
        // the camera goes to the shot behind the frozen frame: a phone keeps the tiles near the orbit target, and those asked for below
        c.base ??= floor(); apply(poseAt(c, 0)); app.invalidate(); expect(c, next);
        const missing = await tilesOf(c, my, c === made); if (my !== token) return null;
        if (c.fly && !await brings()) { skip(c, 'nobody to fly'); continue; } if (my !== token) return null;
        // the candidates on an interior's storey all stand in one building: without its tile none of them can play
        if (missing) { skip(c, 'tiles not in'); if (s.kind === 'inside') break; continue; }
        if (c === made && c.kind !== 'keys') { /* getReady has checked it */ } else if (c.kind !== 'keys') { // the library's own shots are checked in CI: no collision is built for them
          for (const e of areas(c)) { await app.world.warm(e.x, e.z, e.r); if (my !== token) return null; }
          const why = settle(c);
          if (why) { skip(c, why); continue; }
        } else if (!c.far && app.world.profile !== 'lite' && app.look.quality !== 'low') { // but the grass stands only on built ground (scenery.js checkGrass)
          for (const k of [0, 0.5, 1]) { const [x, , z] = poseAt(c, k * c.seconds).position; await app.world.warm(x, z, 15); if (my !== token) return null; }
        }
        stage(r, c); flier?.hide(); if (c.fly) flier.show(c, calm ? (c.still ?? 0.5) * c.seconds : 0); apply(poseAt(c, 0, calm)); app.refreshView();
        await compileNew(); if (my !== token) return null; // no longer than compile.js COMPILE_LIMIT
        const until = performance.now() + LOAD_WAIT_MS; // the rain's and the snow's own file, once a page
        while (app.weather?.ready === false && performance.now() < until) { await sleep(50); if (my !== token) return null; }
        hide(false); await draws(2); if (my !== token) return null;
        shot = c; row = r; turned = false; t0 = beat = performance.now(); at = 0; pace = 1; waits = true; phase = 'playing';
        if (r.train !== null && !calm) app.trains?.film(r.train, { clock: now => (shot ? clock(now) : at) }); // in step with the shot, also where it goes slower
        if (c.id) { seen.push(c.id); keep(); } // what played, not what was planned: a stop leaves the rest new
        joins.push(Math.round(t0 - from)); if (joins.length > 20) joins.shift();
        name.textContent = c.caption ?? ''; if (c.caption) replay(name); else name.classList.remove('show');
        dissolve(r.join);
        return c;
      }
    }
    apply(held); app.setLens(...lens);
    return null;
  }

  /** The shots a row can play, in lists: an interior falls back to the other storeys the play has not used when none of its own passes. */
  const triesOf = s => [[s, ...(s.alternates ?? [])], ...(s.fallbacks ?? [])];
  /** How many quarters of the shot that plays are over. */
  const quarter = () => (shot ? Math.min(4, Math.floor(4 * at / shot.seconds)) : 0);
  /**
   * Ask for all that shot `c` still looks at to its end (null: for what the user looks at, whose view goes on before the first shot), while it plays for what
   * `next` does, then for the place the user comes back to.
   */
  function expect(c, next) {
    const how = { aspect: camera.aspect, floor: floor() }, { position, target, fov } = before, now = c ? viewsOf(c, how).slice(c === shot ? quarter() : 0) : [{ position: position.toArray(), target: target.toArray(), fov, later: 0 }];
    app.world.foresee([...now, ...(next ? viewsOf(next, { ...how, later: 1 }) : []), { position: position.toArray(), target: target.toArray(), fov, later: 2, around: true }], { only: true });
  }
  /**
   * Gets ready what follows `c` while `c` plays (null: while the view of the user goes on): the tiles come, and a shot that is made while the film runs is
   * checked. It takes the rows of `line` in turn until one can play, to the end of a programme at most: `made` is then its shot, or null where none of its shots can.
   * True when that is done, false when it was `over()` before.
   */
  async function getReady(c, line, over) {
    for (const item of line) {
      const made = await make(item.r.shot, c, over); if (over()) return false;
      item.made = made; if (made || item.last) break;
    }
    return true;
  }
  /** The first of the shots for `s` that can play, or null. Nothing here moves the camera: another shot is on the screen. */
  async function make(s, c, over) {
    const comes = async q => { // what it will show is in, and the tiles that its checks need
      q.base ??= floor(); let from = quarter(); expect(c, q);
      const spots = spotsOf(q);
      while (!over()) { // what it is about comes whatever else is in memory: the rest, where it has no room beside the shot that plays, comes as it starts
        for (const [x, z] of spots) app.world.prioritize(x, z);
        if ((app.world.paused || app.world.foreseen(1)) && spots.every(([x, z]) => app.world.isLoaded(x, z))) return;
        await sleep(250); if (!over() && quarter() !== from) { from = quarter(); expect(c, q); } // what has been shown gives its room to what comes
      }
    };
    for (const list of triesOf(s)) {
      const inside = s.kind === 'inside'; if (inside) await comes(list[0]);
      for (const q of inside ? await roomy(list, over) : list) {
        if (!inside) await comes(q);
        if (over()) return null;
        if (q.fly && !await brings()) { skip(q, 'nobody to fly'); return null; }
        if (q.kind === 'keys') return q; // the library's own shots are checked in CI
        for (const e of areas(q)) { await app.world.warm(e.x, e.z, e.r); if (over()) return null; }
        const why = settle(q); if (!why) return q;
        skip(q, why); await sleep(0); if (over()) return null;
      }
      if (over()) return null;
    }
    return null;
  }

  /** Waits for the tiles a shot needs (LOAD_WAIT_MS at most; `made`: it was got ready, and for the rest it waits READY_WAIT_MS). True when it cannot do without one that is not there. */
  async function tilesOf(c, my, made) {
    // all that the shot will show is to be in before it starts (world.foresee). Where nothing is foreseen, with every tile asked for, the big views, which
    // look over the whole campus, wait for all that is asked for. But once a film, and not while data saver holds the rest back: they show without it too
    const { world } = app, big = c.far || !(c.subject || c.kind === 'keys'), ahead = !world.whole, waits = (ahead || big && !gaveUp) && !world.paused;
    const all = () => !waits || (ahead ? world.foreseen() : app.state.complete), soon = performance.now() + (made ? READY_WAIT_MS : gaveUp ? AGAIN_WAIT_MS : LOAD_WAIT_MS);
    const spots = spotsOf(c), until = performance.now() + LOAD_WAIT_MS, loaded = () => spots.every(([x, z]) => app.world.isLoaded(x, z)), stands = () => app.world.paused || !!app.away || app.world.viewState().ready; // in a town plain ground stands where a square is still to come
    for (;;) {
      for (const [x, z] of spots) app.world.prioritize(x, z);
      app.world.updateLevels(); // the campus as this shot sees it
      const now = performance.now(), is = all();
      if (now >= until || loaded() && stands() && (is || now >= soon)) { if (waits && !made) gaveUp = !is; break; }
      await sleep(made ? 100 : 250); if (my !== token) return true;
    }
    // isLoaded also counts a tile that failed 3 times in a row: its building is missing, so a shot of one place goes too.
    // Every tile over a spot counts (the source models overlap: Sprague Library is in sw_t_-1_0 and t_-1_0)
    const failed = ([x, z]) => app.world.tiles.some(t => t.state === 'error' && squareDistance(t, x, z) === 0);
    return !big && (!loaded() || spots.some(failed));
  }

  /** One step of a time lapse: `light` at share `k` of its shot. */
  const lapseTo = (light, k) => app.setTime(new Date(lightInstant(light, k, sun)), { step: true });
  /** The row's weather, light, shadow box and train for its shot `s`, all in one task behind the still, so nothing in between is drawn. */
  function stage(r, s) {
    const k = calm ? s.still ?? 0.5 : 0; // reduced motion: all of it as at the one moment it shows
    if (r.weather) app.weather?.set(r.weather.at(calm ? -1 : 0), { seconds: 0, by: 'film', after: r.after });
    app.look.setFilm(true);
    app.look.setLapse(r.light.length === 3 && !calm ? q => lapseTo(r.light, q) : null);
    app.setTime(new Date(lightInstant(r.light, k, sun)));
    app.look.setShadowHalf(s.shadow ?? null); app.look.setFloods(!!r.floods);
    app.trains?.film(r.train === null ? null : r.train + k * s.seconds, { held: calm });
  }
  /** Resolves after `n` drawn frames, or after DRAW_WAIT_MS. */
  const draws = n => new Promise(done => {
    const end = () => { app.off('drawn', on); clearTimeout(timer); done(); };
    const on = () => { if (--n > 0) app.invalidate(); else end(); };
    const timer = setTimeout(end, DRAW_WAIT_MS); app.on('drawn', on); app.invalidate();
  });

  function skip(s, why) { skips.push(`${s.id ?? s.kind} ${s.caption}: ${why}`); if (skips.length > 20) skips.shift(); }

  /** Seconds into the shot at `now`, at its pace (cinema-math.js paceOn). */
  function clock(now) {
    for (let left = Math.max(0, now - beat) / 1000; left > 1e-6;) { const dt = Math.min(0.1, left); left -= dt; pace = paceOn(pace, { left: shot.seconds - at, waits, dt }); at += pace * dt; }
    beat = Math.max(beat, now); return at;
  }
  /** Until the shot is over. It gets slower toward its end while what follows (`line`) is not ready, and then the next one waits no longer than it must. */
  async function hold(s, line, my) {
    let done = false; const over = () => done || my !== token;
    getReady(s, line, over).then(is => { if (is) waits = false; }, e => { console.warn('film:', e); waits = false; });
    for (let left; my === token && (left = s.seconds - clock(performance.now())) > 1e-3;) await sleep(Math.min(500, Math.max(10, left / pace * 1000)));
    done = true; if (waits) gaveUp = true;
  }
  /** Until the first shot is ready, LEAD_MS at most: the view of the user goes on and turns a little (onFrame), and the film begins out of it. */
  async function lead(line, my) {
    let done = false; leads = performance.now(); const over = () => done || my !== token;
    const is = await Promise.race([getReady(null, line, over), sleep(LEAD_MS).then(() => false)]); done = true;
    if (my === token && !is) gaveUp = true;
  }

  /** Compile what has come to the campus since the last time, in parallel and behind the still: the first draw of a shot would do it in one go, with no input handled. */
  function compileNew() {
    if (compiled === came) return null;
    compiled = came; return compileReady(app.renderer, app.parts.toCompile(app.scene), camera, app.scene, { into: app.look.drawTarget });
  }

  /** A film of programme `id` on its own day, or on the day shown, and that day's sun: { rows, sun }. */
  function plan(id, last, first) { // `last`: the shot that plays while this is planned; `first`: the film that begins near the visitor
    const own = place.programmes[id].date, day = own ? new Date(`${own}T17:00:00Z`) : before.time.date, t = sunTimes(day, CAMPUS.lat, CAMPUS.lon);
    const c = montclairClock(t.sunset), rail = railFor(app.trains?.weekday(), c.minute * 60, place.rail);
    // its train is an ordinary weekday's: on a day it does not run the caption names no train
    if (rail) rail.caption = app.trains.timetable(c.date)?.[place.rail.dir].includes(rail.time / 60) ? place.rail.says(clockText(rail.time / 60)) : place.rail.line;
    const rows = planPlay({ place, id, places: app.places, volumes: place.rooms ? app.rooms.volumes : [], rooms: app.rooms.rooms, graph, lite: app.world.profile === 'lite', focus: first ? before.focus : null, rail, seen: last ? [...seen, last] : seen, wings: first && before.wings });
    return { rows, sun: { sunrise: t.sunrise.getTime(), sunset: t.sunset.getTime() } };
  }

  async function run(my) {
    const date = montclairClock(before.time.date).date;
    const paths = await app.route?.loadGraph?.() ?? null; if (my !== token) return;
    graph = paths;
    // the trains load last (app.js): a film in the page's first seconds waits a little, or it plays without its own
    for (let i = 0; i < 20 && app.trains === undefined && my === token; i++) await sleep(100);
    if (my !== token) return;
    const choose = (lead, last) => { // the first programme of each film follows the user's weather
      const id = wanted ?? (lead && before.wings ? 'evening' : null) ?? nextProgramme(played, { programmes: place.programmes, weathers: app.weather?.names, now: before.weather?.name, lead, preset: before.time.preset || before.time.live, month: Number(date.slice(5, 7)) });
      wanted = null; played.push(id); keep();
      return plan(id, last, lead);
    };
    const line = [], load = play => line.push(...play.rows.map((r, i) => ({ r, play, first: i === 0, last: i === play.rows.length - 1 }))); // what is still to come
    load(choose(true)); rowsNow = line[0].play.rows; let shown = 0;
    await lead(line, my); if (my !== token) return;
    for (;;) {
      const item = line.shift(), { r, made } = item;
      if (item.first) { rowsNow = item.play.rows; sun = item.play.sun; shown = 0; }
      if (item.last) load(choose(false, r.shot.id)); // before the last shot plays, which brings what the first one after it needs
      // one that is made now and did not get ready in time would hold up the picture with its checks: the film goes on to the next
      const late = made === undefined && r.shot.kind !== 'keys' && !item.last; if (late) skip(r.shot, 'not ready in time');
      const s = late || made === null ? null : await show(r, line[0].r.shot, my, made);
      if (s) { shown++; await hold(s, line, my); }
      if (my !== token) return;
      if (!item.last) continue;
      if (!shown) { app.toast('The film could not load'); stop({ rest: true }); return; }
      if (performance.now() - startedAt > PLAY_LIMIT_MS) { stop({ rest: true }); return; }
    }
  }

  function onFrame({ time }) {
    if (!running()) return;
    // orbit mode does not read the gamepad (app.input.update runs in fly and walk only): a stick or button stops it here
    for (const pad of navigator.getGamepads?.() ?? []) {
      if (pad && (pad.buttons.some(b => b.pressed) || pad.axes.some(a => Math.abs(a) > 0.3))) { stop(); return; }
    }
    if (leads && before.mode === 'orbit' && !calm) { // a turn round what the user looks at, which begins softly
      const t = Math.max(0, time - leads) / 1000, turn = LEAD_TURN * DEG * (t < LEAD_IN_S ? t * t / (2 * LEAD_IN_S) : t - LEAD_IN_S / 2);
      camera.position.copy(before.position).sub(before.target).applyAxisAngle(_up, turn).add(before.target); camera.lookAt(before.target); app.invalidate();
    }
    if (phase !== 'playing' || !shot) return;
    const t = clock(time);
    if (row.light.length === 3 && !calm) lapseTo(row.light, Math.min(1, t / shot.seconds));
    if (row.weather?.[1] && !turned && !calm && t >= row.turn[0]) { turned = true; app.weather?.set(row.weather[1], { seconds: row.turn[1], by: 'film' }); }
    if (shot.fly && !calm) flier.show(shot, t);
    apply(poseAt(shot, t, calm)); // the loop redraws because the camera moved
  }

  /** Start. `programme`: one of the place's programmes to begin with (?film=); without it they take turns. A place without a record has no film. */
  async function start({ programme = null } = {}) {
    if (phase !== 'off' || app.away && !PLACES[app.away]) return;
    const my = ++asked, wings = gliding; // before the film takes the view, which closes them
    phase = 'starting';
    // the film takes the view (app.view): the tour, measure or follow me stops, and so does a move or landing under way
    app.view.take('film');
    // a walk still finding its ground has no place to come back to yet (player.position is stale until it lands);
    // input, a move another module asks for or a mode change while waiting cancels the start (stop)
    while (app.state.mode === 'walk' && app.player.busy) { await sleep(200); if (my !== asked) return; }
    let record; try { record = app.away ? await PLACES[app.away]() : MONTCLAIR; } catch (e) { console.warn(e); if (my === asked) { stop(); app.toast('The film could not load'); } return; }
    if (my !== asked) return;
    place = record; // not before: another film may have begun meanwhile, in the other place
    wanted = Object.hasOwn(place.programmes, programme ?? '') ? programme : null;
    if (!app.state.ready) { stop(); app.toast('The campus is still loading'); return; }
    const focus = app.focus();
    before = {
      position: camera.position.clone(), quaternion: camera.quaternion.clone(), target: controls.target.clone(), fov: camera.fov,
      time: app.time, mode: app.state.mode, wings,
      walker: app.state.mode === 'walk' ? app.player.position.clone() : null, // the feet, not the eye or a third-person camera
      focus: [focus.x, focus.z], weather: app.weather && { name: app.weather.name, live: !!app.weatherNow?.on, back: app.weather.keep() },
    };
    const go = () => {
      if (my !== asked) return;
      root.hidden = false;
      document.body.classList.add('cinema'); controls.enabled = false;
      // an eye-level shot may look up at a building on higher ground: orbit's polar limit is lifted while the film plays
      polar = controls.maxPolarAngle; controls.maxPolarAngle = Math.PI - 0.01;
      startedAt = performance.now(); gaveUp = false; moveFrom = null;
      const my2 = ++token;
      phase = 'joining';
      app.emit('cinema', { running: true });
      run(my2).catch(e => { console.error(e); if (my2 === token) stop(); });
    };
    if (app.state.mode !== 'orbit') app.setMode('orbit').then(go); else go();
  }

  /**
   * Stop and give back what the film changed. `keepView`: the user took the view with a mode key, so only the light
   * and the menu come back. `rest`: the play limit ran out; the idle start waits for input before it fires again.
   */
  function stop({ keepView = false, rest = false } = {}) {
    if (phase === 'starting') { asked++; phase = 'off'; app.view.release('film'); return; }
    if (!running()) return;
    phase = 'off'; token++; shot = row = null; leads = 0; rowsNow = []; flier?.hide(); hide(false);
    app.setLens(null, { ease: keepView }); // a mode key keeps the view, so its lens eases to the mode's
    app.look.setLapse(null); app.look.setShadowHalf(null); app.look.setFloods(false); app.look.setFilm(false); app.trains?.film(null);
    app.view.release('film'); // before the restore below switches the mode back
    root.hidden = true; still.style.opacity = '0'; name.classList.remove('show');
    document.body.classList.remove('cinema'); controls.enabled = app.state.mode === 'orbit'; controls.maxPolarAngle = polar;
    if (rest) armed = false;
    const b = before; before = null;
    if (b) {
      const r = restoreOf(b, keepView);
      app.putTime(b.time);
      // not over a weather the user has just chosen. Live weather goes on from where it was, to the newest report
      if (b.weather && app.weather.by === 'film') { b.weather.back(); if (b.weather.live) app.weatherNow.follow(); }
      if (r.pose) {
        camera.position.copy(b.position); controls.target.copy(b.target);
        if (r.pose === 'orbit') controls.update();
        else {
          // fly and walk: the camera as it was, not passed through orbit's limits (it may have looked up at the
          // target); setMode switches before the next frame, so orbit never applies them
          camera.quaternion.copy(b.quaternion);
          if (r.pose === 'fly') app.setMode('fly');
          else app.setMode('walk', { at: r.walkAt }); // where the walker stood (third person: not the camera)
        }
      }
    }
    app.world.foresee(); // now that the camera is back: it asks for what is near at once
    lastInput = performance.now();
    app.invalidate(); app.emit('cinema', { running: false });
  }

  // ---- input: any of it stops the film; it also restarts the idle wait ----
  let lastInput = performance.now(), armed = true, facts = null;
  const touched = () => { lastInput = performance.now(); armed = true; };
  const userStop = () => { if (phase !== 'off') stop(); };
  for (const type of ['pointerdown', 'wheel', 'touchstart']) addEventListener(type, () => { userStop(); touched(); }, { capture: true, passive: true });
  addEventListener('pointermove', e => {
    touched();
    if (!running() || performance.now() - startedAt < MOVE_GRACE_MS) return;
    if (!moveFrom) { moveFrom = [e.clientX, e.clientY]; return; }
    if (Math.hypot(e.clientX - moveFrom[0], e.clientY - moveFrom[1]) > MOVE_PX) stop();
  }, { capture: true, passive: true });
  // N is the Film toggle (viewer/ui.js), which stops it itself
  addEventListener('keydown', e => { touched(); if (e.code !== 'KeyN') userStop(); }, { capture: true });
  document.addEventListener('visibilitychange', () => { if (document.hidden) userStop(); else touched(); });
  app.on('frame', onFrame);
  // camera moves no event reports (a gamepad, the tour) restart the wait but do not arm it: the restore after the play
  // limit moves the camera too (the field of view eases for over a second on a slow GPU), and must not start it again
  app.on('camera', () => { if (phase === 'off') lastInput = performance.now(); });
  // the view owner (app.view): input on the view gives the user back their own view; a move another module asks for
  // (search, a label, a share link), a mode switch, or the tour, measure or follow me taking the view stops the film
  // where the view now is, and only the light is given back
  app.view.define('film', { stop: reason => stop({ keepView: reason !== 'input' }), mode: 'orbit' });

  setInterval(() => {
    if (!idleSeconds || phase !== 'off' || !armed || !facts) return;
    if (performance.now() - lastInput < idleSeconds * 1000 || idleBlock(facts())) return;
    start();
  }, 1000);

  return {
    start, stop: () => stop(),
    /** Turn on the idle start. `fn` returns the facts idleBlock reads (viewer/ui.js gathers them). */
    watchIdle(fn) { facts = fn; },
    get running() { return phase !== 'off'; },
    get phase() { return phase; },
    get skips() { return [...skips]; },
    /** How long the last joins took, ms: from the frozen frame to the next shot's start. */
    get joins() { return [...joins]; },
    /** The library's shots that played, in order: a row that names several takes the one shown longest ago. */
    get seen() { return [...seen]; },
    /** The row that plays, or null: { shot, light, train, weather, ... } (film-plan.js planPlay), for tests. */
    get row() { return row; },
    /** All rows of the film that plays, for tests. */
    get rows() { return [...rowsNow]; },
    /**
     * Run a shot's checks (tiles asked for, collision built): null when it passes, else the reason. A generated shot's as
     * a play would; a library shot's ({ kind: 'keys', id, ...SHOTS[id] }) for the smoke test.
     */
    async check(s) {
      for (const [x, z] of spotsOf(s)) app.world.prioritize(x, z);
      for (const e of areas(s)) await app.world.warm(e.x, e.z, e.r);
      return settle(s);
    },
    /** The interior candidates a play would check (the capture script uses it). */
    roomy: list => roomy(list, token),
  };
}

// Film: an idle screensaver. A slow camera plays the shots of cinema-math.js (a hand-made opening, a middle
// generated from the places, interiors and paths, a hand-made closing after dark) while the clock runs from
// golden hour into night, then plans the next play. It starts from the Film button (N) or by itself after
// IDLE_SECONDS with no input; any input stops it and gives back the view, the mode and the time.
// Each shot is checked against the built collision before it shows; a shot that fails is skipped.
// Joins are cross-fades: the last frame of a shot is copied to a page canvas and dissolves into the next.
import { CAMPUS } from './geo.js';
import { compileReady } from './compile.js';
import { sunTimes } from './sun.js';
import { squareDistance } from './schedule.js';
import { inRing, ringGap } from './rooms-math.js';
import { planPlay, poseAt, pathOf, spotsOf, lightMinutes, idleBlock, restoreOf, IDLE_SECONDS, MIDDLE_END, LIGHT, EYE } from './cinema-math.js';

const LOAD_WAIT_MS = 8000;      // longest wait for the tiles under a shot; a generated shot whose tiles are not in is skipped
const FADE_MS = 1400;           // the dissolve from one shot into the next
const CLOCK_MS = 1000;          // the light moves on this often (look.js bakes the sky again only every 1.7 degrees of sun)
const PLAY_LIMIT_MS = 20 * 60000; // after this the film stops and waits for input before it starts again by itself
const MOVE_GRACE_MS = 2000;     // pointer moves this soon after the start do not stop it (the hand leaving the button)
const MOVE_PX = 12;             // a pointer move stops it only past this many pixels

/**
 * @param app the shared app object (see docs/VIEWER.md)
 * @returns {{ start(): void, stop(): void, watchIdle(facts: () => object): void, readonly running: boolean, readonly phase: string }}
 */
export function createCinema(app) {
  const { THREE, camera, controls, canvas } = app;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const params = new URLSearchParams(location.search);
  // seconds before the idle start; 0 turns it off. Automated browsers (screenshots, smoke test) get 0 unless ?idle= says.
  const idleSeconds = params.has('idle') ? Number(params.get('idle')) || 0 : navigator.webdriver ? 0 : IDLE_SECONDS;

  // phase: 'off' | 'starting' (waiting for a walker to land) | 'joining' (frozen frame, next shot loading) | 'playing'
  let phase = 'off', token = 0, asked = 0, shot = null, t0 = 0, before = null, startedAt = 0, playAt = 0;
  const skips = []; // the last shots that failed their checks, with the reason (tests and the capture script read them)
  let closingAt = Infinity, closingSeconds = 1, sunset = null, clockAt = 0, moveFrom = null, polar = controls.maxPolarAngle, graph;

  const root = document.createElement('div');
  root.className = 'cine'; root.hidden = true;
  root.innerHTML = `<canvas class="cine-still"></canvas><p class="cine-name" aria-live="polite"></p>
    <p class="cine-hint">Any key, click or touch stops the film</p>`;
  (document.getElementById('overlay') || document.body).appendChild(root);
  const still = root.querySelector('.cine-still'), stillCtx = still.getContext('2d');
  const name = root.querySelector('.cine-name'), hint = root.querySelector('.cine-hint');

  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const floor = () => (isFinite(app.bounds.min.y) ? app.bounds.min.y : 120);
  const running = () => phase === 'joining' || phase === 'playing';
  const replay = el => { el.classList.remove('show'); void el.offsetWidth; el.classList.add('show'); };

  function apply(p) {
    camera.position.set(...p.position); controls.target.set(...p.target); camera.lookAt(controls.target);
  }

  /** Hold the frame on screen: draw it now and copy it to the page canvas (same task, so the buffer is still there). */
  function freeze() {
    app.look.update(controls.target, false); app.look.render(false);
    const k = Math.min(1, 1280 / canvas.width);
    still.width = Math.max(1, Math.round(canvas.width * k)); still.height = Math.max(1, Math.round(canvas.height * k));
    stillCtx.drawImage(canvas, 0, 0, still.width, still.height);
    still.style.transition = 'none'; still.style.opacity = '1';
  }
  function dissolve() {
    void still.offsetWidth;
    // ease-out: the old frame is mostly gone in the first half second, so a dark frame over a bright sky does not
    // linger as a pale double image
    still.style.transition = `opacity ${calm ? FADE_MS * 1.4 : FADE_MS}ms cubic-bezier(0.05, 0.8, 0.2, 1)`; still.style.opacity = '0';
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
  // collision for the shot is built first (show: world.warm, one mesh per task, so input still stops the film
  // at once); the checks use only built collision and never stall a frame
  const groundAt = (x, z, fromY = null) => app.world.groundAt(x, z, fromY, { builtOnly: true });

  /**
   * Squares ({ x, z, r }) whose collision a shot's checks use. Ground-level shots: one round the whole path and its
   * subject. Aerial shots: a small one under each camera point and one round the subject and its neighbours (an arc
   * 600 m across would otherwise build collision for most of the campus).
   */
  function areas(s) {
    const path = pathOf(s);
    if (s.kind === 'arc' || s.kind === 'view') {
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
    if (s.kind === 'arc') s.base = groundAt(s.cx, s.cz) ?? floor();
    if (s.kind === 'view') s.base = groundAt(...s.ground) ?? floor();
    if (s.kind === 'walk') {
      const raw = s.line.map(([x, z]) => groundAt(x, z));
      if (raw.some(h => h === null)) return 'no ground under the walk';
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

  const DEG = Math.PI / 180, _r = new THREE.Vector3(), _q = new THREE.Vector3();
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
    if (s.kind !== 'walk' && s.kind !== 'inside') return [];
    const e = areas(s)[0];
    return (app.treesNear?.(e.x, e.z, e.r) ?? []).flatMap(t => (t.base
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
  async function roomy(list, my) {
    const v = app.rooms.volumes.find(q => q.id === list[0].volume);
    if (v) {
      const xs = v.ring.map(p => p[0]), zs = v.ring.map(p => p[1]);
      const r = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...zs) - Math.min(...zs)) / 2 + 10;
      await app.world.warm((Math.max(...xs) + Math.min(...xs)) / 2, (Math.max(...zs) + Math.min(...zs)) / 2, r);
    }
    const out = [], d = new THREE.Vector3();
    for (let i = 0; i < list.length; i++) {
      if (i % 100 === 99) { await sleep(0); if (my !== token) return []; }
      const c = list[i], y0 = c.eyeY - EYE; d.set(c.dir[0], 0, c.dir[1]);
      // a start over the storey's floor (not over a double-height hall or the void beside a ledge)
      const g = groundAt(c.from[0], c.from[1], c.eyeY);
      if (g === null || Math.abs(g - y0) > 0.6) continue;
      const free = Math.min(probe([c.from[0], c.eyeY, c.from[1]], d, 30).d, probe([c.from[0], y0 + 0.5, c.from[1]], d, 30).d);
      if (free >= 12) out.push({ c, free });
    }
    return out.sort((a, b) => b.free - a.free).slice(0, 40).map(o => o.c);
  }

  /** Show `s` or one of its alternates after a cross-fade. Returns the shot that plays, or null when none passes. */
  async function show(s, my) {
    phase = 'joining'; shot = null;
    freeze();
    // a shot that fails leaves the camera at the frame on screen, so the next freeze copies that frame again
    const held = { position: [...camera.position.toArray()], target: [...controls.target.toArray()] };
    // an interior falls back to the other storeys the play has not used when none of its own passes
    const lists = [[s, ...(s.alternates ?? [])], ...(s.fallbacks ?? [])];
    for (const list of lists) for (const c of s.kind === 'inside' ? await roomy(list, my) : list) {
      if (my !== token) return null;
      // the camera goes to the shot behind the frozen frame: the lite profile keeps the tiles near the orbit target
      c.base ??= floor(); apply(poseAt(c, 0)); app.invalidate();
      const spots = spotsOf(c), until = performance.now() + LOAD_WAIT_MS;
      for (;;) {
        for (const [x, z] of spots) app.world.prioritize(x, z);
        // the opening, the views and the closing look over the whole campus: they wait for all of it too (within the limit)
        if (spots.every(([x, z]) => app.world.isLoaded(x, z)) && (c.subject || app.state.complete)) break;
        if (performance.now() >= until) break;
        await sleep(250); if (my !== token) return null;
      }
      // a generated shot needs its tiles: without them there is nothing to check it against
      // isLoaded also counts a tile that failed 3 times in a row: its building is missing, so the shot goes too. Every tile
      // over a spot counts (the source models overlap: Sprague Library is in sw_t_-1_0 and t_-1_0)
      const failed = ([x, z]) => app.world.tiles.some(t => t.state === 'error' && squareDistance(t, x, z) === 0);
      if (c.subject && (!spots.every(([x, z]) => app.world.isLoaded(x, z)) || spots.some(failed))) {
        skip(c, 'tiles not in'); continue;
      }
      for (const e of areas(c)) { await app.world.warm(e.x, e.z, e.r); if (my !== token) return null; }
      const why = settle(c);
      if (why) { skip(c, why); continue; }
      shot = c; t0 = performance.now(); phase = 'playing';
      apply(poseAt(c, 0, calm)); app.invalidate();
      name.textContent = c.caption; replay(name);
      dissolve();
      return c;
    }
    apply(held);
    return null;
  }

  function skip(s, why) { skips.push(`${s.kind} ${s.caption}: ${why}`); if (skips.length > 20) skips.shift(); }

  async function hold(s, my) {
    const end = t0 + s.seconds * 1000;
    while (performance.now() < end) { await sleep(Math.min(500, end - performance.now())); if (my !== token) return false; }
    return true;
  }

  /**
   * Around sunset the lamp lights come on and the sun's shadow goes off, each a different set of lights, and three.js
   * compiles every material again for a new set: on a desktop GPU 10 s or more with nothing drawn and no input
   * handled. Each play starts by stepping the clock through its range and, for each light set not seen yet, starting
   * a parallel compile (compileReady, KHR_parallel_shader_compile), then puts the time back in the same
   * task, so nothing is drawn in between. The compiles finish while the opening plays.
   */
  function prewarm() {
    if (!sunset) return;
    const keep = app.time, key = () => {
      let k = '';
      app.scene.traverseVisible(o => { if (o.isLight) k += `${o.type}${o.castShadow ? 's' : ''},`; });
      return k;
    };
    const seen = new Set([key()]);
    for (let m = LIGHT.start; m <= LIGHT.end; m += 2) {
      app.setTime(new Date(sunset + m * 60000));
      const k = key();
      if (!seen.has(k)) { seen.add(k); compileReady(app.renderer, app.scene, camera); }
    }
    app.setTime(keep.date, keep.preset);
  }

  async function run(my) {
    graph ??= await app.route?.loadGraph?.() ?? null;
    if (my !== token) return;
    const f = before.focus;
    for (;;) {
      prewarm();
      const plan = planPlay({ places: app.places, volumes: app.rooms.volumes, rooms: app.rooms.rooms, graph, lite: app.world.profile === 'lite', focus: f });
      playAt = performance.now(); closingAt = Infinity; clockAt = 0;
      for (const s of [plan.opening, ...plan.middle]) {
        if (s !== plan.opening && (performance.now() - playAt) / 1000 >= MIDDLE_END) break;
        const played = await show(s, my); // an alternate has its own length
        if (played) await hold(played, my);
        if (my !== token) return;
      }
      closingAt = (performance.now() - playAt) / 1000; closingSeconds = plan.closing.seconds;
      if (await show(plan.closing, my)) await hold(plan.closing, my);
      if (my !== token) return;
      if (performance.now() - startedAt > PLAY_LIMIT_MS) { stop({ rest: true }); return; }
    }
  }

  function onFrame() {
    if (!running()) return;
    // orbit mode does not read the gamepad (app.input.update runs in fly and walk only): a stick or button stops it here
    for (const pad of navigator.getGamepads?.() ?? []) {
      if (pad && (pad.buttons.some(b => b.pressed) || pad.axes.some(a => Math.abs(a) > 0.3))) { stop(); return; }
    }
    const now = performance.now();
    if (sunset && now - clockAt >= CLOCK_MS) {
      clockAt = now;
      app.setTime(new Date(sunset + lightMinutes((now - playAt) / 1000, closingAt, closingSeconds) * 60000));
    }
    if (phase === 'playing' && shot) apply(poseAt(shot, (now - t0) / 1000, calm)); // the loop redraws because the camera moved
  }

  async function start() {
    if (phase !== 'off') return;
    const my = ++asked;
    phase = 'starting';
    // the film takes the view (app.view): the tour, measure or follow me stops, and so does a move or landing under way
    app.view.take('film');
    // a walk still finding its ground has no place to come back to yet (player.position is stale until it lands);
    // input, a move another module asks for or a mode change while waiting cancels the start (stop)
    while (app.state.mode === 'walk' && app.player.busy) { await sleep(200); if (my !== asked) return; }
    if (my !== asked) return;
    if (!app.state.ready) { stop(); app.toast('The campus is still loading'); return; }
    const focus = app.focus();
    before = {
      position: camera.position.clone(), quaternion: camera.quaternion.clone(), target: controls.target.clone(),
      date: app.time.date, preset: app.time.preset, mode: app.state.mode,
      walker: app.state.mode === 'walk' ? app.player.position.clone() : null, // the feet, not the eye or a third-person camera
      focus: [focus.x, focus.z],
    };
    const { sunset: s } = sunTimes(app.time.date, CAMPUS.lat, CAMPUS.lon);
    sunset = s ? s.getTime() : null;
    const go = () => {
      if (my !== asked) return;
      freeze(); // the user's own view, to dissolve from
      root.hidden = false; replay(hint);
      document.body.classList.add('cinema'); controls.enabled = false;
      // an eye-level shot may look up at a building on higher ground: orbit's polar limit is lifted while the film plays
      polar = controls.maxPolarAngle; controls.maxPolarAngle = Math.PI - 0.01;
      startedAt = playAt = performance.now(); clockAt = 0; moveFrom = null;
      const my2 = ++token;
      phase = 'joining';
      app.emit('cinema', { running: true });
      run(my2);
    };
    if (app.state.mode !== 'orbit') app.setMode('orbit').then(go); else go();
  }

  /**
   * Stop and give back what the film changed. `keepView`: the user took the view with a mode key, so only the light
   * and the panel come back. `rest`: the play limit ran out; the idle start waits for input before it fires again.
   */
  function stop({ keepView = false, rest = false } = {}) {
    if (phase === 'starting') { asked++; phase = 'off'; app.view.release('film'); return; }
    if (!running()) return;
    phase = 'off'; token++; shot = null;
    app.view.release('film'); // before the restore below switches the mode back
    root.hidden = true; still.style.opacity = '0'; name.classList.remove('show'); hint.classList.remove('show');
    document.body.classList.remove('cinema'); controls.enabled = app.state.mode === 'orbit'; controls.maxPolarAngle = polar;
    if (rest) armed = false;
    const b = before; before = null;
    if (b) {
      const r = restoreOf(b, keepView);
      if (r.time === 'preset') app.resetTime(); else app.setTime(b.date);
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
  addEventListener('resize', () => { if (running()) { still.style.opacity = '0'; } });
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
    /** Run a shot's checks as a play would (tiles asked for, collision built): null when it passes, else the reason. The capture script uses it. */
    async check(s) {
      for (const [x, z] of spotsOf(s)) app.world.prioritize(x, z);
      for (const e of areas(s)) await app.world.warm(e.x, e.z, e.r);
      return settle(s);
    },
    /** The interior candidates a play would check (the capture script uses it). */
    roomy: list => roomy(list, token),
  };
}

// Fly and walk movement. Reads one intent per frame from viewer/input.js and moves the camera.
// Walking: a capsule slides along walls, a ground ray follows the surface, steps up curbs and stairs,
// and refuses to step where the model has no ground (the model is a work in progress and has gaps).
import * as THREE from 'three';
import { groundAhead, glideFrom } from './ground-math.js';
import { limitVelocity } from './flight-math.js';
import { createUnstick } from './unstick-math.js';
import { closedStops } from './rooms-math.js';

const EYE = 1.65, RADIUS = 0.3, STEP = 0.5, HEIGHT = 1.75;
const WALK = 2.8, RUN = 7, GRAVITY = 16, JUMP = 5.6, SUBSTEP = 0.2;
// Easing out never quite arrives. With nothing pushed, a flight or a walk slower than this (m/s) has ended, and so has the
// eye's way up a step (m): the rest moves the picture less than anyone can see, and each of its frames would be drawn.
const FLY_END = 0.05, WALK_END = 0.01, EYE_END = 2e-4;
const WALL_S = 0.25; // seconds between two looks for a wall behind a walker who stands: a tile with one may have come in
const DOWN = new THREE.Vector3(0, -1, 0);
const sleep = ms => new Promise(r => setTimeout(r, ms));

export function createPlayer(app) {
  const { camera, scene, world } = app;
  const position = new THREE.Vector3(), vel = new THREE.Vector3(), flyVel = new THREE.Vector3();
  let yaw = 0, pitch = 0, grounded = false, eyeY = 0, busy = false, flySpeed = 40, stride = 0, seq = 0;
  let guide = null;   // { x, z, look, y } while viewer/follow.js steers: walk to (x, z) on the level near y (null: its own); `look` lets the user turn
  let placed = false; // true once a teleport has put the walker on the ground; until then `position` is stale
  const going = new THREE.Vector3(); // where a teleport in progress is heading
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const unstick = createUnstick(); let clock = 0; // a walker wedged for 2 s goes back to its last open spot (unstick-math.js)

  const avatar = new THREE.Group(); avatar.name = 'avatar'; avatar.visible = false; avatar.userData.noShelter = true;
  {
    const coat = new THREE.MeshStandardMaterial({ color: '#b3282d', roughness: 0.6 });
    const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.26, 0.95, 4, 12), coat); body.position.y = 0.78;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.17, 16, 12), new THREE.MeshStandardMaterial({ color: '#e8c9a8', roughness: 0.8 })); head.position.y = 1.6;
    const cap = new THREE.Mesh(new THREE.SphereGeometry(0.18, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), coat); cap.position.y = 1.63;
    const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.02, 12), coat); brim.position.set(0, 1.64, -0.2);
    for (const m of [body, head, cap, brim]) { m.castShadow = true; avatar.add(m); }
  }
  scene.add(avatar);

  const fwd = new THREE.Vector3(), right = new THREE.Vector3(), look = new THREE.Vector3();
  const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _o = new THREE.Vector3(), _out = new THREE.Vector3(), _next = new THREE.Vector3(), _want = new THREE.Vector3();
  const BACK = 4.5, rayFrom = new THREE.Vector3(), rayAlong = new THREE.Vector3(); let back = BACK, wallIn = 0; // the camera behind the walker, and its last look for a wall
  const status = text => app.emit('player:status', { text });

  function basis() {
    fwd.set(-Math.sin(yaw), 0, -Math.cos(yaw)); right.set(-fwd.z, 0, fwd.x);
    look.set(Math.cos(pitch) * fwd.x, Math.sin(pitch), Math.cos(pitch) * fwd.z);
  }
  /** Take yaw and pitch from wherever the camera points now. */
  function lookFromCamera() {
    camera.getWorldDirection(_a);
    yaw = Math.atan2(-_a.x, -_a.z); pitch = Math.asin(THREE.MathUtils.clamp(_a.y, -1, 1));
  }
  function turn(intent) {
    yaw -= intent.lookX; pitch = THREE.MathUtils.clamp(pitch + intent.lookY, -1.45, 1.45);
  }

  function fly(dt, intent) {
    if (intent.zoom) { flySpeed = THREE.MathUtils.clamp(flySpeed * Math.pow(1.12, intent.zoom), 2, 400); app.emit('player:speed', { speed: flySpeed }); }
    _want.set(0, 0, 0).addScaledVector(look, intent.moveZ).addScaledVector(right, intent.moveX);
    _want.y += intent.rise;
    if (_want.lengthSq() > 1) _want.normalize();
    _want.multiplyScalar(flySpeed * (intent.run ? 3 : 1));
    flyVel.lerp(_want, 1 - Math.exp(-dt * 8)); // ease in and out instead of stopping dead
    if (_want.lengthSq() === 0 && flyVel.lengthSq() < FLY_END ** 2) flyVel.set(0, 0, 0);
    // the soft flight limit: the outward part slows over its last stretch; sliding along it and coming back are free
    if (app.limit) Object.assign(flyVel, limitVelocity(camera.position, flyVel, app.limit));
    camera.position.addScaledVector(flyVel, dt);
    camera.lookAt(_a.copy(camera.position).add(look));
  }

  function tryStep(dx, dz) {
    _next.set(position.x + dx, position.y, position.z + dz);
    _a.set(_next.x, _next.y + STEP + RADIUS, _next.z); _b.set(_next.x, _next.y + HEIGHT - RADIUS, _next.z);
    _out.set(0, 0, 0);
    if (world.pushOut(_a, _b, RADIUS, _out)) { _next.x += _out.x; _next.z += _out.z; }
    // a closed building's doors and glass are shut (rooms-math.js closedStops; app.rooms starts empty, rooms.json comes first)
    if (!app.away && closedStops((app.roomsLoaded ?? app.rooms)?.closed, position.x, position.z, _next.x, _next.z, RADIUS)) return false;
    const hit = world.raycast(_o.set(_next.x, _next.y + STEP, _next.z), DOWN, STEP + 60);
    if (!hit) return !grounded && (position.copy(_next), true); // never walk off the model; mid-air keeps drifting
    if (grounded) {
      const g = hit.point.y;
      if (g > _next.y + 0.02 && hit.normal.y < 0.45) return false; // too steep to climb
      if (g >= _next.y - 0.6) _next.y = g; else grounded = false;  // follow the ground, or step off a ledge
    }
    position.copy(_next); return true;
  }

  function walk(dt, intent) {
    if (busy) return;
    const speed = intent.run ? RUN : WALK;
    _want.set(0, 0, 0).addScaledVector(fwd, intent.moveZ).addScaledVector(right, intent.moveX).multiplyScalar(speed);
    const k = 1 - Math.exp(-dt * (grounded ? 12 : 3));
    vel.x += (_want.x - vel.x) * k; vel.z += (_want.z - vel.z) * k;
    if (grounded && _want.lengthSq() === 0 && Math.hypot(vel.x, vel.z) < WALK_END) vel.x = vel.z = 0;
    if (intent.jump && grounded) { vel.y = JUMP; grounded = false; }
    const dx = vel.x * dt, dz = vel.z * dt, d = Math.hypot(dx, dz);
    if (d > 1e-5) {
      const n = Math.ceil(d / SUBSTEP);
      for (let i = 0; i < n; i++) {
        if (tryStep(dx / n, dz / n)) continue;
        // blocked head on (a corner, a kerb end, a gap in the ground): slide along whichever axis still goes, so a
        // walker who brushes an obstacle keeps moving instead of stopping dead
        if (tryStep(dx / n, 0)) { vel.z = 0; continue; }
        if (tryStep(0, dz / n)) { vel.x = 0; continue; }
        vel.x = vel.z = 0; break;
      }
      if (grounded) stride += d;
    }
    if (!grounded) {
      const y0 = position.y;
      vel.y -= GRAVITY * dt; position.y += vel.y * dt;
      // sweep the whole fall since the last frame, so a slow frame cannot carry the feet through a landing
      const top = Math.max(y0, position.y);
      const hit = vel.y <= 0 && world.raycast(_o.set(position.x, top + STEP, position.z), DOWN, top - position.y + STEP + 0.05);
      if (hit) { position.y = hit.point.y; vel.y = 0; grounded = true; }
      if (position.y < app.bounds.min.y - 60) respawn();
    }
    clock += dt;
    const back = unstick.update(clock, position.x, position.y, position.z, { pushing: Math.hypot(intent.moveX, intent.moveZ) > 0.3, grounded });
    if (back) { position.set(back.x, back.y, back.z); vel.set(0, 0, 0); grounded = true; eyeY = position.y + EYE; app.emit('player:unstuck', back); }
    place(dt);
  }

  /** Follow me: ease toward the guide point and stay on the ground there, without collision (GPS walks through what the model gets wrong). */
  function glide(dt) {
    if (busy) return;
    const dx0 = guide.x - position.x, dz0 = guide.z - position.z, far = Math.hypot(dx0, dz0);
    const k = far > 40 ? 1 : 1 - Math.exp(-dt * 3);
    const nx = position.x + dx0 * k, nz = position.z + dz0 * k;
    // from the level follow me chose (guide.y: a floor or deck by the phone's altitude), else from the walker's feet
    const g = groundAhead(top => world.groundAt(nx, nz, top), glideFrom(position.y, guide.y ?? null), Math.hypot(nx - position.x, nz - position.z)); // never a tree's branches
    if (g !== null && g > position.y - 60) position.set(nx, g, nz);
    else { world.prioritize(nx, nz); position.x = nx; position.z = nz; } // tile not in yet: keep the height
    const d = Math.hypot(dx0, dz0) * k;
    vel.set(dt > 0 && far <= 40 ? dx0 * k / dt : 0, 0, dt > 0 && far <= 40 ? dz0 * k / dt : 0);
    grounded = true; if (far <= 40) stride += d;
    place(dt);
  }

  function place(dt) {
    // smooth the eye over stairs and curbs; follow exactly in the air
    const target = position.y + EYE;
    eyeY = grounded && dt > 0 ? eyeY + (target - eyeY) * (1 - Math.exp(-dt * 16)) : target;
    const off = Math.abs(target - eyeY); if (off > 1.2 || off < EYE_END) eyeY = target;
    if (app.state.view === 'first') {
      const bob = calm || !grounded ? 0 : Math.sin(stride * 4.2) * 0.022 * Math.min(1, Math.hypot(vel.x, vel.z) / WALK);
      camera.position.set(position.x, eyeY + bob, position.z);
      camera.lookAt(_a.copy(camera.position).add(look));
    } else {
      // the avatar casts a shadow: when it moves, the shadow map must follow (look.js redraws it only on request)
      if (avatar.visible && (!avatar.position.equals(position) || avatar.rotation.y !== yaw)) app.look.invalidateShadows();
      avatar.position.copy(position); avatar.rotation.y = yaw;
      const head = _a.set(position.x, eyeY - 0.15, position.z);
      wallIn -= dt;
      if (!(dt > 0 && wallIn > 0 && head.equals(rayFrom) && look.equals(rayAlong))) { // keep the camera out of walls
        wallIn = WALL_S; rayFrom.copy(head); rayAlong.copy(look);
        const hit = world.raycast(head, _b.copy(look).negate(), BACK + 0.3, { builtOnly: true });
        back = hit ? Math.max(0.8, hit.distance - 0.3) : BACK;
      }
      camera.position.copy(head).addScaledVector(look, -back);
      camera.lookAt(head);
    }
  }

  /**
   * Put the player on the ground at (x, z). Waits for the tile there and prepares collision first.
   * `y` picks a storey: the surface at or just below that height. `outside()`: asked once the tile there is in, for only then
   * is there a roof to see: another place { x, z } to stand at instead, on its ground, or null.
   * Resolves true on arrival, false if there is nothing to stand on, null if something else cancelled it.
   */
  async function teleport(x, z, y = null, { outside = null } = {}) {
    const my = ++seq; busy = true;
    const cancelled = () => my !== seq || app.state.mode !== 'walk';
    /** The tile at (x, z) in and its collision built: false when the walk was cancelled meanwhile. */
    const ready = async () => {
      going.set(x, y ?? 0, z);
      if (!world.isLoaded(x, z)) {
        status('Loading…'); world.prioritize(x, z);
        while (!world.isLoaded(x, z)) { await sleep(150); if (cancelled()) return false; }
      }
      status('Loading…');
      await world.warm(x, z, 45); return !cancelled();
    };
    try {
      if (!await ready()) return null;
      const out = outside?.(); if (out) { ({ x, z } = out); y = null; if (!await ready()) return null; }
      const g = world.groundAt(x, z, y === null ? null : y + 1.2);
      if (g === null) { status('Nothing to stand on there'); return false; }
      position.set(x, g + 0.02, z); vel.set(0, 0, 0); grounded = true; eyeY = position.y + EYE; placed = true; unstick.reset();
      basis(); place(0); app.invalidate();
      status('');
      return true;
    } finally { if (my === seq) busy = false; }
  }

  /** Turn to look level toward (x, z). */
  function faceToward(x, z) {
    yaw = Math.atan2(-(x - position.x), -(z - position.z)); pitch = 0; basis(); place(0); app.invalidate();
  }
  /** Back to the start: the spawn facing its landmark (app.walkIn), else where loading began, else the middle. */
  async function respawn() {
    const spawn = app.spawn?.() ?? null;
    for (const start of [spawn, app.home, app.bounds.getCenter(new THREE.Vector3())]) {
      if (!start) continue;
      for (const [dx, dz] of [[0, 0], [12, 0], [-12, 0], [0, 12], [0, -12], [30, 30], [-30, -30]]) {
        const ok = await teleport(start.x + dx, start.z + dz, start === spawn ? start.y ?? null : null); // home and the middle know no height
        if (ok && start === spawn) faceToward(spawn.face.x, spawn.face.z);
        if (ok !== false) return ok; // arrived, or cancelled
      }
    }
    return false;
  }

  function step(dt, intent) {
    if (guide && app.state.mode === 'walk') { if (guide.look) turn(intent); basis(); glide(dt); return; }
    turn(intent); basis();
    if (app.state.mode === 'fly') fly(dt, intent); else walk(dt, intent);
  }

  return {
    position, step, teleport, respawn, lookFromCamera, faceToward,
    jump() { if (grounded && !busy) { vel.y = JUMP; grounded = false; } },
    /** The current move's number: read it right after calling teleport to cancel that move later. */
    get moveSeq() { return seq; },
    /** Cancel the teleport numbered `n` if it is still the current one, without touching the walker (it resolves null). */
    cancelMove(n) { if (n === seq) { seq++; busy = false; status(''); } },
    stop() { vel.set(0, 0, 0); flyVel.set(0, 0, 0); seq++; busy = false; placed = false; status(''); },
    refresh() { basis(); if (app.state.mode === 'walk') place(0); },
    get guide() { return guide; }, set guide(g) { guide = g; if (!g) vel.set(0, 0, 0); },
    get yaw() { return yaw; }, set yaw(v) { yaw = v; },
    get pitch() { return pitch; }, set pitch(v) { pitch = v; },
    get grounded() { return grounded; }, get busy() { return busy; },
    /** False from a mode change until the walker stands on the ground: `position` is not valid yet. */
    get placed() { return placed; },
    /** The point tiles should load around: the destination while a teleport waits for it, else the feet. */
    get focus() { return busy ? going : position; },
    get flySpeed() { return flySpeed; }, set flySpeed(v) { flySpeed = v; },
    get moving() { return vel.lengthSq() > 1e-4 || flyVel.lengthSq() > 1e-4 || !grounded && app.state.mode === 'walk' && !busy; },
    avatar,
  };
}

// Fly and walk movement. Reads one intent per frame from viewer/input.js and moves the camera.
// Walking: a capsule slides along walls, a ground ray follows the surface, steps up curbs and stairs,
// and refuses to step where the model has no ground (the model is a work in progress and has gaps).
import * as THREE from 'three';
import { TOWN_LAND, groundAhead, glideFrom } from './ground-math.js';
import { limitVelocity } from './flight-math.js';
import { createUnstick, createWays } from './unstick-math.js';
import { roundTrunks, trunkAt, waysRound } from './trunks-math.js';
import { closedDoor, closedStops } from './rooms-math.js';
import { BEYOND, LATER, clamp, createDrift, createReach, createRoom, ease, half, solidity } from './avatar-math.js';
import { createWings } from './wings-math.js';

const EYE = 1.65, RADIUS = 0.3, STEP = 0.5, HEIGHT = 1.75;
const WALK = 2.8, RUN = 7, GRAVITY = 16, JUMP = 5.6, SUBSTEP = 0.2;
const TRACK = /track(?!_edge)|ballast|(^|[ _])rail(_|$|s)/i; // a railway's bed, by the name of the mesh or its material
const WAYS_MS = 2; // of a frame for the look for a way out of a pocket
// Easing out never quite arrives. With nothing pushed, a flight or a walk slower than this (m/s) has ended, and so has the
// eye's way up a step (m): the rest moves the picture less than anyone can see, and each of its frames would be drawn.
const FLY_END = 0.05, WALK_END = 0.01, EYE_END = 2e-4;
const RISE = 0.4, FLY_BACK = 5.2, HOVER_S = 3; // the share of the flight's speed that the buttons for up and down have: the ground stays in sight
const SPAN = 0.95, FAR_BACK = 5.2; // m: half the open wings with room to spare, and how far behind a glider the camera is
const WALL_S = 0.25; // seconds between two looks for a wall behind a walker who stands: a tile with one may have come in
const DOWN = new THREE.Vector3(0, -1, 0), UP = new THREE.Vector3(0, 1, 0);
const GOING = 'Going there', GOING_MS = 1000; // what a visitor reads who still waits for a place after so long: a far tap in Bloomfield took 527 ms at most on a phone's profile, and a message on each would only flash
const ROUND_M = 45, LOOK_M = 120; // metres round a spot to walk from, and round one where the place to stand is looked for (landing.js): what is there in a town has to be in the page
const sleep = ms => new Promise(r => setTimeout(r, ms));

export function createPlayer(app) {
  const { camera, scene, world } = app;
  const position = new THREE.Vector3(), vel = new THREE.Vector3(), flyVel = new THREE.Vector3();
  let yaw = 0, pitch = 0, grounded = false, eyeY = 0, busy = false, flySpeed = 40, stride = 0, seq = 0, level = 0; // `level`: the height of the last ground flat enough to stand on
  let guide = null;   // { x, z, look, y } while viewer/follow.js steers: walk to (x, z) on the level near y (null: its own); `look` lets the user turn
  let placed = false; // true once a teleport has put the walker on the ground; until then `position` is stale
  const going = new THREE.Vector3(); // where a teleport in progress is heading
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const unstick = createUnstick(); let clock = 0, ways = null; // nobody is held by the model (unstick-math.js); `ways`: the look for a way out that is under way
  let asOf = -1; const pockets = []; // the looks that found none, until the next teleport

  const wings = createWings(); let under = 0, soft = 0, hands = 0; // `under`: m to the ground below a glider; s left of a soft landing, and since the visitor turned the view

  const avatar = new THREE.Group(); avatar.name = 'avatar'; avatar.visible = false; avatar.userData.noShelter = true;
  let figure = null; // who stands there in third person (avatar.js), once app.js has loaded it
  scene.add(avatar);

  const fwd = new THREE.Vector3(), right = new THREE.Vector3(), look = new THREE.Vector3();
  const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _o = new THREE.Vector3(), _out = new THREE.Vector3(), _next = new THREE.Vector3(), _want = new THREE.Vector3();
  // the camera behind the walker: over the right shoulder, trailing a little, nearer where a wall is in the way
  const TRUNK = 0.6, grove = { x: Infinity, z: 0, t: 0, list: [], stems: [] }, BODY = { radius: RADIUS, height: HEIGHT }; // m from a trunk's middle that the camera keeps
  const BACK = 3.6, SHOULDER = 0.45; let back = BACK; const trail = new THREE.Vector3(), seat = new THREE.Vector3(), rayFrom = new THREE.Vector3(), rayTo = new THREE.Vector3();
  const reach = createReach(); let open = 1, side = 1, sideFree = true, clear = 1, wallIn = 0; // shares of the way back and of the shoulder; what the last look for a wall found
  // the tops under the lens: a grid of looks over the picture, some of them each frame, from the camera and then from a little further out
  const ACROSS = 6, DOWN_ROWS = 4, LOOKS = 6, LEAD = 0.4, room = createRoom(), drift = createDrift(), lens = new THREE.Vector3(), from = new THREE.Vector3(), beam = new THREE.Vector3(), seen = [0, 0]; let roomy = 1, nth = 0, met = 0, later = 1, laterIn = 0, soons = [], calmFor = 0, lastPitch = 0;
  const SOON = 0.3, SOON_EVERY = 0.05, rest = new THREE.Vector3(); let soon = 1, soonIn = 0, yawWas = 0, pitchWas = 0, hover = 0, tilt = 0; // s that the camera looks ahead, and how often

  function basis() {
    fwd.set(-Math.sin(yaw), 0, -Math.cos(yaw)); right.set(-fwd.z, 0, fwd.x);
    look.set(Math.cos(pitch) * fwd.x, Math.sin(pitch), Math.cos(pitch) * fwd.z);
  }
  /** Take yaw and pitch from wherever the camera points now, and not further down than `lowest` (radians). */
  function lookFromCamera(lowest = -Infinity) {
    camera.getWorldDirection(_a);
    yaw = Math.atan2(-_a.x, -_a.z); pitch = Math.max(lowest, Math.asin(THREE.MathUtils.clamp(_a.y, -1, 1)));
  }
  function turn(intent) {
    yaw -= intent.lookX; pitch = THREE.MathUtils.clamp(pitch + intent.lookY, -1.45, 1.45);
  }

  function fly(dt, intent) {
    if (intent.zoom) { flySpeed = THREE.MathUtils.clamp(flySpeed * Math.pow(1.12, intent.zoom), 2, 400); app.emit('player:speed', { speed: flySpeed }); }
    _want.set(0, 0, 0).addScaledVector(look, intent.moveZ).addScaledVector(right, intent.moveX);
    _want.y += intent.rise * RISE;
    if (_want.lengthSq() > 1) _want.normalize();
    _want.multiplyScalar(flySpeed * (intent.run ? 3 : 1));
    flyVel.lerp(_want, 1 - Math.exp(-dt * 8)); // ease in and out instead of stopping dead
    if (_want.lengthSq() === 0 && flyVel.lengthSq() < FLY_END ** 2) flyVel.set(0, 0, 0);
    // the soft flight limit: the outward part slows over its last stretch; sliding along it and coming back are free
    if (app.limit) Object.assign(flyVel, limitVelocity(camera.position, flyVel, app.limit));
    camera.position.addScaledVector(flyVel, dt);
    camera.lookAt(_a.copy(camera.position).add(look));
  }
  /** The character of third person flies ahead of the camera, on open wings: after app.js has held the camera over the land. It rests with the view: after HOVER_S without a movement it keeps its pose. */
  function soars(dt) {
    if (app.state.view !== 'third' || !figure) return;
    const turned = dt > 0 ? half(yaw - yawWas) / dt : 0; yawWas = yaw;
    hover = turned || pitch !== pitchWas || flyVel.lengthSq() ? 0 : hover + dt; pitchWas = pitch; if (hover > HOVER_S) return;
    tilt += (turned - tilt) * ease(5, dt);
    figure.step(dt, { at: _next.copy(camera.position).addScaledVector(look, FLY_BACK).setY(camera.position.y + look.y * FLY_BACK - EYE), yaw, grounded: false, glide: { heading: yaw, turning: clamp(tilt, -1.2, 1.2), over: Infinity } });
    figure.solid = 1;
  }

  /** Whether the body at (x, y, z) stands in a wall. */
  function walled(x, y, z) {
    _a.set(x, y + STEP + RADIUS, z); _b.set(x, y + HEIGHT - RADIUS, z); return world.pushOut(_a, _b, RADIUS, _out.set(0, 0, 0)) && _out.length() > 0.02;
  }
  /** Whether a closed building's outline is in the way from (x, z) to (tx, tz). */
  const shut = (x, z, tx, tz) => !app.away && closedStops((app.roomsLoaded ?? app.rooms)?.closed, x, z, tx, tz, RADIUS);
  /** One step of a walker. `through`: what the body passes, as in world.pushOut. */
  function tryStep(dx, dz, through = null) {
    _next.set(position.x + dx, position.y, position.z + dz);
    _a.set(_next.x, _next.y + STEP + RADIUS, _next.z); _b.set(_next.x, _next.y + HEIGHT - RADIUS, _next.z);
    _out.set(0, 0, 0);
    if (world.pushOut(_a, _b, RADIUS, _out, through)) { _next.x += _out.x; _next.z += _out.z; }
    const { x, z } = _next; if (!roundTrunks(grove.stems, _next, BODY, dx, dz) || (_next.x !== x || _next.z !== z) && walled(_next.x, _next.y, _next.z)) return false;
    // High in a jump the capsule passes over the side of a low car while the ray to the ground still starts under its roof: it would land in the car.
    // And a push out of one car can end in the next one.
    if (!grounded && world.raycast(_o.set(_next.x, _next.y + HEIGHT, _next.z), DOWN, HEIGHT - STEP)) return false;
    if (app.props?.boxes?.holding(_next.x, _next.y, _next.z)) return false;
    // a closed building's doors and glass are shut (rooms-math.js closedStops; app.rooms starts empty, rooms.json comes first)
    if (shut(position.x, position.z, _next.x, _next.z)) return false;
    const hit = world.raycast(_o.set(_next.x, _next.y + STEP, _next.z), DOWN, STEP + 60);
    if (!hit) return !grounded && !wings.used && (position.copy(_next), true); // never walk or glide off the model; a fall keeps drifting
    under = _next.y - hit.point.y;
    if (grounded) {
      const g = hit.point.y;
      const steep = hit.normal.y < 0.45;
      if (g > _next.y + 0.02 && steep && !overFace(hit)) return false; // too steep to climb
      if (g >= _next.y - 0.6) { _next.y = g; if (!steep) level = g; } else grounded = false; // follow the ground, or step off a ledge
    }
    position.copy(_next); return true;
  }

  /** Whether a steep face is only the front of a curb or a step, or a thin ridge: up its slope, within a foot's length, lies ground to stand on, one step at most over the last. */
  function overFace({ point, normal }) {
    const flat = Math.hypot(normal.x, normal.z), from = Math.min(level, position.y); if (flat < 0.1) return false;
    for (const far of [0.08, 0.2, 0.32]) {
      const top = world.raycast(_o.set(point.x - normal.x / flat * far, from + STEP + 0.01, point.z - normal.z / flat * far), DOWN, 2 * STEP);
      if (top && top.normal.y >= 0.45) return true;
    }
    return false;
  }

  /**
   * A walker who stands in the box of a prop or in a trunk (a link, a trip or follow me put them there, or its square came in round them) goes to the nearest free
   * ground at once: no wall there and none on the way, no closed building, on this level. With none in reach, onto the prop; beside a trunk they stay.
   */
  function outOfProp() {
    const { x, y, z } = position, boxes = app.props?.boxes, p = boxes?.holding(x, y, z); trunks(); const stem = p ? null : trunkAt(grove.stems, x, y, z, BODY, 0.05); if (!p && !stem) return false;
    let to = null;
    for (const [px, pz] of p ? boxes.waysOut(p, x, z, RADIUS + 0.05) : waysRound(stem, x, z, RADIUS + 0.05)) {
      const g = world.groundAt(px, pz, y + 1.2); if (g === null || Math.abs(g - y) > 1 || boxes?.holding(px, g, pz) || boxes?.crossed(x, y, z, px, g, pz) || trunkAt(grove.stems, px, g, pz, BODY) || shut(x, z, px, pz)) continue;
      _a.set(px, g + STEP + RADIUS, pz); _b.set(px, g + HEIGHT - RADIUS, pz); if (world.pushOut(_a, _b, RADIUS, _out.set(0, 0, 0))) continue;
      const far = Math.hypot(x - px, z - pz), wall = world.raycast(_o.set(px, g + 1, pz), _want.set((x - px) / far, 0, (z - pz) / far), far);
      if (wall && wall.object?.name !== 'prop_solids') continue;
      to = [px, g, pz]; break;
    }
    if (!to && stem) return false;
    to ??= [x, world.groundAt(x, z, y + 6) ?? y, z];
    position.set(...to); level = position.y; vel.set(0, 0, 0); grounded = true; fold(); wings.landed(); eyeY = position.y + EYE; unstick.reset(); app.emit('player:unstuck', { x: to[0], y: to[1], z: to[2] }); app.invalidate();
    return true;
  }

  function putAt(p) { position.copy(p); level = p.y; vel.set(0, 0, 0); grounded = true; fold(); wings.landed(); eyeY = p.y + EYE; app.emit('player:unstuck', { x: p.x, y: p.y, z: p.z }); app.invalidate(); }
  /** Where a step of the walker from `from` ends, on the ground, with doors that open for them open; null: nowhere. */
  function stepFrom(from, dx, dz) {
    const at = position.clone(), was = level; position.copy(from); level = from.y; grounded = true;
    const n = Math.ceil(Math.hypot(dx, dz) / SUBSTEP); let gone = false;
    for (let i = 0; i < n && grounded && tryStep(dx / n, dz / n, mesh => app.doors?.opens(mesh)); i++) gone = true;
    const y = grounded ? position.y : world.groundAt(position.x, position.z, position.y), to = gone && y !== null ? { x: position.x, y, z: position.z } : null;
    position.copy(at); level = was; grounded = true; return to;
  }
  /** A little more of the look whether the ground here leads anywhere. From a pocket the walker goes to the last spot outside it, else to open ground near by, else to the start. */
  function lookForWays() {
    const now = world.changes + (app.doors?.changes ?? 0); if (now !== asOf) { asOf = now; ways = null; pockets.length = 0; } // a way can have come or gone: the look begins again
    ways ??= createWays(position, stepFrom);
    const end = performance.now() + WAYS_MS, out = ways.look(() => performance.now() >= end); if (out === null) return;
    const here = ways; ways = null; unstick.settled(); if (out || !here.holds(position.x, position.y, position.z)) return;
    pockets.push(here); const held = (x, y, z) => pockets.some(p => p.holds(x, y, z)), to = unstick.out(position.y, held) ?? openNear(held);
    if (to) putAt(to); else respawn();
  }
  /** Whether (x, z) at height `g` is a place for a walker to go on from: not in a closed building, not on the track, and under something only where a public way passes (landing.js). */
  function goesOn(x, g, z) {
    if (!app.away && closedDoor(app.roomsLoaded ?? app.rooms, x, z)) return false;
    const on = world.raycast(_o.set(x, g + 0.5, z), DOWN, 1)?.object; if (on && TRACK.test(`${on.name} ${[].concat(on.material)[0]?.name}`)) return false;
    if (!(world.groundsAt(x, z)[0] > g + 0.3)) return true;
    const over = world.raycast(_o.set(x, g + 0.1, z), UP, 60); return over?.normal.y < 0 && over.distance > HEIGHT && !!app.landing?.passes(x, g, z); // the underside of a roof; a wall has none over who stands in it
  }
  /** Ground with room for the body within 12 m, the nearest first, the level of the feet before others; `held`: not there. */
  function openNear(held) {
    const { x, y, z } = position;
    for (const top of [y + 1.2, y + 6]) for (let r = 1; r <= 12; r++) for (let k = 0; k < 16; k++) {
      const px = x + Math.cos(k * Math.PI / 8) * r, pz = z + Math.sin(k * Math.PI / 8) * r, g = world.groundAt(px, pz, top); if (g === null || held(px, g, pz) || app.props?.boxes?.holding(px, g, pz) || trunkAt(grove.stems, px, g, pz, BODY)) continue;
      _a.set(px, g + STEP + RADIUS, pz); _b.set(px, g + HEIGHT - RADIUS, pz); if (!world.pushOut(_a, _b, RADIUS, _out.set(0, 0, 0)) && goesOn(px, g, pz)) return { x: px, y: g, z: pz };
    }
    return null;
  }

  /** Off the ground, once: event `jump`. */
  function leap() { if (!grounded) return; vel.y = JUMP; grounded = false; app.emit('jump', {}); }
  /** A press of jump in the air, in third person: the wings open, or close again. Event `glide`. */
  function spread() {
    if (wings.on) { fold(); return; }
    if (app.state.view !== 'third' || !figure) return;
    wings.open(app.walker, vel, position.y, yaw); hands = 0; app.emit('glide', { on: true });
  }
  function fold() { if (!wings.on) return; wings.close(); app.emit('glide', { on: false }); }
  /** Where the open wings would touch something the glider moves off it, as far as there is room. */
  function aside(dt) {
    _a.set(position.x, position.y + 0.8 + SPAN, position.z); _b.copy(_a); if (!world.pushOut(_a, _b, SPAN, _out.set(0, 0, 0))) return;
    const k = ease(8, dt); tryStep(_out.x * k, _out.z * k);
  }

  function walk(dt, intent) {
    if (busy) return;
    outOfProp();
    const speed = intent.run ? RUN : WALK;
    _want.set(0, 0, 0).addScaledVector(fwd, intent.moveZ).addScaledVector(right, intent.moveX).multiplyScalar(speed);
    if (intent.jump && !grounded) spread(); else if (intent.jump) leap();
    if (wings.on && app.state.view !== 'third') fold();
    const x0 = position.x, z0 = position.z;
    if (wings.on) {
      _want.multiplyScalar(1 / speed); wings.step(dt, vel, { x: _want.x, z: _want.z, run: intent.run, calm }, position.y);
      // the view comes round behind the glider, unless the visitor turns it: so a push to one side is a long curve
      hands = intent.lookX || intent.lookY ? 1 : Math.max(0, hands - dt); if (!calm && !hands) yaw += half(wings.heading - yaw) * ease(1.1, dt);
      aside(dt);
    } else {
      soft = Math.max(0, soft - dt); const k = 1 - Math.exp(-dt * (!grounded ? 3 : soft ? 4 : 12)); // out of a glide they run out
      vel.x += (_want.x - vel.x) * k; vel.z += (_want.z - vel.z) * k;
    }
    if (grounded && _want.lengthSq() === 0 && Math.hypot(vel.x, vel.z) < WALK_END) vel.x = vel.z = 0;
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
      if (wings.on && ((position.x - x0) * dx + (position.z - z0) * dz) / (d * d) < 0.35) { fold(); vel.x = vel.z = 0; } // a wall ends it, also one that `aside` moves it off as fast as it comes
    }
    if (!grounded) {
      const y0 = position.y;
      if (!wings.on) vel.y -= GRAVITY * dt; position.y += vel.y * dt;
      // sweep the whole fall since the last frame, so a slow frame cannot carry the feet through a landing
      const top = Math.max(y0, position.y);
      const hit = vel.y <= 0 && world.raycast(_o.set(position.x, top + STEP, position.z), DOWN, top - position.y + STEP + 0.05);
      if (hit) { position.y = level = hit.point.y; vel.y = 0; grounded = true; if (wings.on) { soft = 0.7; fold(); } wings.landed(); }
      if (position.y < app.bounds.min.y - 60) respawn();
    }
    clock += dt;
    const back = unstick.update(clock, position.x, position.y, position.z, { pushing: Math.hypot(intent.moveX, intent.moveZ) > 0.3, grounded });
    if (back) putAt(back); else if (!unstick.doubt) ways = null; else if (grounded) lookForWays();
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
    if (g !== null && g > position.y - 60) position.set(nx, level = g, nz);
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
      const far = wings.on && !calm ? FAR_BACK : BACK; back = dt > 0 ? back + (far - back) * ease(2.5, dt) : BACK; if (Math.abs(far - back) < 1e-3) back = far;
      const head = _a.set(position.x, eyeY - 0.1, position.z), k = dt > 0 && trail.distanceToSquared(head) < 9 ? 1 : 0;
      trail.x += (head.x - trail.x) * (k ? ease(14, dt) : 1); trail.z += (head.z - trail.z) * (k ? ease(14, dt) : 1); trail.y += (head.y - trail.y) * (k ? ease(grounded ? 9 : 5, dt) : 1);
      if (trail.distanceToSquared(head) < EYE_END ** 2) trail.copy(head);
      const beside = sideFree ? 1 : 0; side = k ? side + (beside - side) * ease(6, dt) : beside; if (Math.abs(beside - side) < 1e-3) side = beside;
      const sit = share => seat.copy(trail).addScaledVector(right, SHOULDER * clamp((camera.aspect - 0.6) * 2, 0, 1) * share).addScaledVector(look, -back);
      wallIn -= dt; sit(side);
      if (!(dt > 0 && wallIn > 0 && head.equals(rayFrom) && seat.equals(rayTo))) { // keep the camera out of walls
        wallIn = WALL_S; rayFrom.copy(head); rayTo.copy(seat);
        clear = way(head, seat); sideFree = side === 1 ? clear === 1 : way(head, sit(1)) === 1; sit(side);
      }
      const turned = k ? (yaw - yawWas) / dt : 0, goes = Math.hypot(vel.x, vel.z); yawWas = yaw; soonIn -= dt;
      if (!k || goes < 0.3) soon = 1; else if (soonIn <= 0) { soonIn = SOON_EVERY; soon = ahead(head, goes, clamp(turned, -4, 4) * SOON); }
      open = reach(clear, k ? dt : 0, soon);
      if (!k) { roomy = room(share => filled(head, share), 0, 0); seen.fill(nth = met = calmFor = 0); later = 1; soons.length = 0; } else roomy = watch(head, dt, goes, turned);
      camera.position.copy(head).lerp(seat, drift(Math.min(open, roomy), k ? dt : 0)); camera.lookAt(_b.copy(camera.position).add(look));
      figure?.step(dt, { at: _next.set(position.x, eyeY - EYE, position.z), yaw, grounded, glide: wings.on ? { heading: wings.heading, turning: wings.turning, over: under } : null });
      if (figure) figure.solid = solidity(camera.position.distanceTo(head));
    }
  }
  /** Whether the look `n` of the grid, from `share` of the way back, meets the top of something beside the walker, far nearer than the walker: a parked car, a hedge, a low roof or wall. */
  function overTop(head, share, n) {
    lens.copy(head).lerp(seat, share); lens.x += vel.x * LEAD; lens.z += vel.z * LEAD; const reach = 0.75 * lens.distanceTo(head), half = Math.tan(camera.fov * Math.PI / 360);
    from.crossVectors(right, look); // up in the picture
    beam.copy(look).addScaledVector(right, ((n % ACROSS + 0.5) / ACROSS * 2 - 1) * half * camera.aspect).addScaledVector(from, ((Math.floor(n / ACROSS) + 0.5) / DOWN_ROWS * 2 - 1) * half).normalize();
    if (beam.y > -0.1) return 0; // it meets no top from above
    const hit = world.raycast(lens, beam, reach, { builtOnly: true }); if (!hit || hit.normal.y < 0.5) return 0;
    const high = hit.point.y - position.y; if (high < 0.6) return 0;
    // the steps or the slope that the walker comes down rise behind them too, but never as steeply as this
    return hit.object?.name === 'prop_solids' || high > 0.75 * Math.hypot(hit.point.x - head.x, hit.point.z - head.z) ? 1 : 0;
  }
  const ALL = ACROSS * DOWN_ROWS, filled = (head, share) => { let n = 0; for (let i = 0; i < ALL; i++) n += overTop(head, share, i); return n / ALL; };
  /** The share of the way back that the tops under the lens leave, as the walker goes: `LOOKS` rays a frame, none once all stands still. */
  function watch(head, dt, goes, turned) {
    calmFor = goes < 0.05 && Math.abs(turned) < 0.01 && lastPitch === pitch ? calmFor + dt : 0; lastPitch = pitch;
    if (calmFor > 1) return roomy;
    laterIn -= dt; if (goes < 0.3) { later = 1; soons.length = 0; } else if (laterIn <= 0) { // what it saw ahead holds until the walker has passed it
      laterIn = 2 * SOON_EVERY; soons.push(ahead(head, goes, 0, LATER)); if (soons.length * laterIn > LATER + 0.2) soons.shift(); later = Math.min(...soons);
    }
    for (let i = 0; i < LOOKS; i++) {
      const beyond = nth >= ALL; met += overTop(head, beyond ? Math.min(1, roomy + BEYOND) : Math.min(open, roomy), nth % ALL); nth++;
      if (nth % ALL === 0) { seen[beyond ? 1 : 0] = met / ALL; met = 0; if (beyond || roomy === 1) { if (!beyond) seen[1] = seen[0]; nth = 0; } }
    }
    const next = room(seen[0], seen[1], dt, later); if (next !== roomy) calmFor = 0;
    return next;
  }
  /** The share of the way back that is free in `t` seconds, if the walker goes on and turns on (`by`, rad) as now. */
  function ahead(head, goes, by, t = SOON) {
    const from = _next.copy(head), to = _want.copy(seat).sub(head).applyAxisAngle(camera.up, by);
    const hit = world.raycast(head, _o.set(vel.x / goes, 0, vel.z / goes), goes * t + RADIUS, { builtOnly: true }); if (hit) t = Math.max(0, hit.distance - RADIUS) / goes;
    from.x += vel.x * t; from.z += vel.z * t;
    return way(from, rest.copy(from).add(to));
  }
  /** The trees round the walker, asked for anew after a few steps: most are in no collision. `stems`: their trunks as circles that stop the body. */
  function trunks() {
    if (Math.hypot(position.x - grove.x, position.z - grove.z) > 3 || clock - grove.t > 4 || grove.of !== app.treesChanges) Object.assign(grove, { of: app.treesChanges, x: position.x, z: position.z, t: clock, list: app.treesNear?.(position.x, position.z, 9) ?? [], stems: app.trunksNear?.(position.x, position.z, 10) ?? [] });
    return grove.list;
  }
  /** The share of the way from the head to the seat of the camera that is free. A post or a thin trunk with room on both sides of it is no wall. */
  function way(head, to) {
    let free = wall(head, to); const dx = to.x - head.x, dz = to.z - head.z, flat = dx * dx + dz * dz;
    // a seat within a trunk, or its bark right before the lens: on this side of it
    for (const { c } of trunks()) {
      const ex = head.x + dx * free - c.x, ez = head.z + dz * free - c.z; if (ex * ex + ez * ez > TRUNK * TRUNK || flat < 1e-4) continue;
      const near = ((c.x - head.x) * dx + (c.z - head.z) * dz) / flat, off = (head.x + dx * near - c.x) ** 2 + (head.z + dz * near - c.z) ** 2; free = clamp(near - Math.sqrt(Math.max(0, TRUNK * TRUNK - off) / flat), 0.1, free);
    }
    return free;
  }
  function wall(head, to) {
    const far = head.distanceTo(to), cast = off => world.raycast(head, _b.copy(to).addScaledVector(right, off).sub(head).normalize(), far + 0.3, { builtOnly: true });
    const hit = cast(0); if (!hit) return 1;
    // 0.3 m before it along the way, or 0.15 m off its face where the way runs along the wall
    const graze = Math.abs(hit.normal.dot(_b)), spare = Math.max(0.1, (hit.distance - Math.max(0.3, 0.15 / Math.max(graze, 0.05))) / far); if (spare >= 1) return 1;
    if (cast(0.4) || cast(-0.4)) return spare;
    return world.pushOut(_o.set(to.x, to.y - 0.1, to.z), _want.set(to.x, to.y + 0.1, to.z), 0.25, _out.set(0, 0, 0)) ? spare : 1;
  }

  /** The town's land at (x, z) where nothing stands over it, or null: a roof is none. */
  const openLand = (x, z) => { const top = world.topAt(x, z); return top && TOWN_LAND.test(top.name) ? top.y : null; };
  let latest = null; // the move that may speak (telling)
  /** A part of a town that left the page does not come back: the visitor is told why they stay. */
  function sayMissing() { app.toast(globalThis.navigator?.onLine === false ? 'You are offline, and that place is not on this device.' : 'That place did not load. Try again.'); }
  /** Runs `job`, a move that can wait for its place: one that takes long says so until it ends. Not when `quiet`, nor behind a film or the loading cover. */
  async function telling(quiet, job) {
    hush(); const me = latest = { said: false }, still = () => latest === me;
    const late = quiet ? 0 : setTimeout(() => { if (!still() || app.covered || app.view?.owner === 'ride') return; me.said = true; app.toast(GOING, { hold: true }); }, GOING_MS);
    try { return await job(still); } finally { clearTimeout(late); if (still()) hush(); }
  }
  /** The move that `telling` runs is over, or another one takes its place: it says nothing any more, and its words go. */
  function hush() { if (latest?.said) app.toast('', { ends: GOING }); latest = null; }
  /** What a walk at (x, z) needs of a town is in the page; `look`: also for a place to stand near there. False, and the visitor is told, when it does not come, and null when they leave the town: then nobody goes there. */
  async function bring(x, z, look, still, { quiet = false, repeat = false } = {}) {
    const ok = await world.bringRound(x, z, look ? LOOK_M : ROUND_M, false, repeat); if (ok === false && !quiet && still()) sayMissing(); return ok;
  }
  /**
   * Put the player on the ground at (x, z). Waits for the tile there and prepares collision first.
   * `y` picks a storey: the surface at or just below that height. `outside()`: asked once the tile there is in, for only then
   * is there a roof to see: another place { x, z } to stand at instead, on its ground, or null.
   * `raised`: where all the ground is higher than `y`, the town's open land. `quiet`: no message, who asks tells the visitor. `repeat`: asked for again by itself, and no wait for a place that failed.
   * Resolves true on arrival, false if there is nothing to stand on, null if something else cancelled it or the place does not load: the visitor stays.
   */
  const teleport = (x, z, y = null, how = {}) => telling(how.quiet || how.raised, still => move(x, z, y, still, how));
  async function move(x, z, y, still, { outside = null, raised = false, quiet = false, repeat = false }) {
    const my = ++seq; busy = true; fold(); wings.landed();
    const cancelled = () => my !== seq || app.state.mode !== 'walk';
    /** The tile at (x, z) in and its collision built: false when the walk was cancelled meanwhile. */
    const ready = async () => {
      going.set(x, y ?? 0, z);
      if (app.away && (!await bring(x, z, !!outside && !raised, still, { quiet, repeat }) || cancelled())) return false;
      if (!world.isLoaded(x, z)) {
        world.prioritize(x, z);
        while (!world.isLoaded(x, z)) { await sleep(150); if (cancelled()) return false; }
      }
      await world.warm(x, z, app.covered ? 15 : 45); return !cancelled(); // under the cover only what the first steps need: buildAhead (world.js) keeps ahead of them
    };
    try {
      if (!await ready()) return null;
      const out = await outside?.(); if (cancelled()) return null; // it can wait for a file of its own
      if (out) { ({ x, z } = out); y = null; if (!await ready()) return null; }
      const g = world.groundAt(x, z, y === null ? null : y + 1.2) ?? (raised && y !== null ? openLand(x, z) : null);
      if (g === null) return false;
      position.set(x, g + 0.02, z); level = g; vel.set(0, 0, 0); grounded = true; eyeY = position.y + EYE; placed = true; unstick.reset(); ways = null; pockets.length = 0; outOfProp();
      basis(); place(0); app.invalidate();
      return true;
    } finally { if (my === seq) busy = false; }
  }

  /** New ground has come in where the walker stands: they stand on it, or where `outside(at)` says when a house stands there now. A move that is under way sees it by itself. */
  function settle(outside) { if (placed && !busy && app.state.mode === 'walk') teleport(position.x, position.z, position.y, { outside: () => outside(position), raised: true }).then(ok => ok === false && respawn()); }

  /** Turn to look level toward (x, z). */
  function faceToward(x, z) {
    yaw = Math.atan2(-(x - position.x), -(z - position.z)); pitch = 0; basis(); place(0); app.invalidate();
  }
  const middle = () => { const { x, z } = app.bounds.getCenter(new THREE.Vector3()); return { x, z }; };
  /** Back to the start: the spawn facing its landmark (app.walkIn), else where loading began, else the middle. */
  async function respawn() {
    const spawn = app.spawn?.() ?? null;
    for (const start of [spawn, app.home, middle()]) {
      if (!start) continue;
      for (const [dx, dz] of [[0, 0], [12, 0], [-12, 0], [0, 12], [0, -12], [30, 30], [-30, -30]]) {
        const ok = await teleport(start.x + dx, start.z + dz, start.y ?? null); // without a height: the ground from above
        if (ok && start === spawn) faceToward(spawn.face.x, spawn.face.z);
        if (ok !== false) return ok; // arrived, or cancelled
      }
    }
    return false;
  }

  /** Event `player:walks`: the user's own keys, stick or gamepad move the walker. Follow me ends with it (follow.js), before this step. */
  function step(dt, intent) {
    if (app.state.mode === 'walk' && (intent.moveX || intent.moveZ)) app.emit('player:walks', {});
    if (guide && app.state.mode === 'walk') { if (guide.look) turn(intent); basis(); glide(dt); return; }
    turn(intent); basis();
    if (app.state.mode === 'fly') fly(dt, intent); else walk(dt, intent);
  }

  return {
    position, step, soars, teleport, bringHere: (x, z, look) => telling(false, still => bring(x, z, look, still)), sayMissing, settle, respawn, lookFromCamera, faceToward,
    /** The current move's number: read it right after calling teleport to cancel that move later. */
    get moveSeq() { return seq; },
    /** Cancel the teleport numbered `n` if it is still the current one, without touching the walker (it resolves null). */
    cancelMove(n) { if (n === seq) { seq++; busy = false; hush(); } },
    stop() { hover = 0; fold(); wings.landed(); vel.set(0, 0, 0); flyVel.set(0, 0, 0); seq++; busy = false; placed = false; hush(); },
    refresh() { hover = 0; basis(); if (app.state.mode === 'walk') place(0); },
    get guide() { return guide; }, set guide(g) { guide = g; if (g) { fold(); wings.landed(); } if (!g) vel.set(0, 0, 0); },
    get yaw() { return yaw; }, set yaw(v) { yaw = v; },
    /** How far below the camera (m) the character of a flight is, for a view that looks down. */
    get ahead() { return app.state.view === 'third' && figure ? Math.max(0, -look.y) * FLY_BACK : 0; },
    get pitch() { return pitch; }, set pitch(v) { pitch = v; },
    get grounded() { return grounded; }, get busy() { return busy; },
    /** False from a mode change until the walker stands on the ground: `position` is not valid yet. */
    get placed() { return placed; },
    /** The point tiles should load around: the destination while a teleport waits for it, else the feet. */
    get focus() { return busy ? going : position; },
    get flySpeed() { return flySpeed; }, set flySpeed(v) { flySpeed = v; },
    get moving() { return vel.lengthSq() > 1e-4 || flyVel.lengthSq() > 1e-4 || !grounded && app.state.mode === 'walk' && !busy; },
    avatar, set figure(f) { figure = f; if (app.state.mode === 'walk') place(0); },
  };
}

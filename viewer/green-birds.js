// The starlings on Bloomfield's Green. By day fifteen of them look for food in the grass, and fly to another part of the lawn when somebody comes too close. When Hawk or
// Hawkette glides in, the whole flock of two hundred comes out of the trees, closes up into a ball and turns over the Green, as starlings do before a hawk. A bird watcher in Bloomfield counted
// fifteen in 1903 and two hundred the next March, on a farm (viewer/facts.json `starlings-fifteen`); that they feed on the Green is UNVERIFIED. Three draw calls, 200 birds of 116 triangles.
import { BALL_S, FEW, HOP_S, MANY, flockAt, hopAt, openSky, own } from './birds-math.js';

const REACH = 42, SPREAD = 3.2; // metres: how far from the middle of the Green they feed, and how wide fifteen of them stand
const SHY = 6.5, RUN = 11, FAST = 3.5; // metres at which they fly from somebody on foot, and from somebody faster than FAST m/s
const HAWK = 48; // metres at which they see a hawk on open wings
const SIGHT = 150; // metres from which no bird is drawn any more
const SIZE = 1.7; // times a real starling of 21 cm: at their own size nobody sees them from across the lawn, and Hawk is 1.75 m tall too
const DARK = [0.018, 0.016, 0.024], BACK = [0.045, 0.036, 0.03], BEAK = [0.16, 0.12, 0.05], LEG = [0.2, 0.08, 0.05]; // linear: glossy black, brown edges on the back and the wings, the beak, the legs

/** Triangles of points, each with its colour: { at, colour }. */
const flat = list => ({ at: list.flatMap(([, ...points]) => points.flat()), colour: list.flatMap(([c, ...points]) => points.flatMap(() => c)) });
/** A starling 21 cm long with its beak to -z, its middle 7.5 cm over its toes: a plump body with a small head, a pointed beak, a short square tail, two thin legs. */
function bodyShape() {
  // from the beak to the tail: z, the height of the middle, half the width, half the height
  const rows = [[-0.112, 0.03, 0.001, 0.001], [-0.084, 0.034, 0.007, 0.007], [-0.07, 0.036, 0.017, 0.017], [-0.048, 0.026, 0.02, 0.02], [-0.02, 0.006, 0.031, 0.031], [0.02, 0, 0.031, 0.029], [0.055, 0.002, 0.017, 0.014], [0.062, 0.002, 0.016, 0.004], [0.105, -0.004, 0.02, 0.002]], N = 7, out = [];
  const at = (k, i) => { const [z, y, w, h] = rows[k], a = 2 * Math.PI * i / N; return [w * Math.sin(a), y + h * Math.cos(a), z]; };
  for (let k = 0; k + 1 < rows.length; k++) for (let i = 0; i < N; i++) {
    const c = k === 0 ? BEAK : k > 3 && (i === 0 || i === N - 1 || i === 1) ? BACK : DARK, [p, q, r, v] = [at(k, i), at(k, i + 1), at(k + 1, i + 1), at(k + 1, i)];
    if (k) out.push([c, p, q, r]); out.push([c, p, r, v]);
  }
  for (const x of [-0.012, 0.012]) out.push([LEG, [x - 0.002, -0.02, 0], [x + 0.002, -0.02, 0], [x, -0.075, -0.004]], [LEG, [x, -0.02, -0.002], [x, -0.02, 0.002], [x, -0.075, -0.004]]);
  return flat(out);
}
/** One wing, 17 cm, pointed and swept: `side` 1 for the left one. */
function wingShape(side) {
  const s = v => [-side * v[0], v[1], v[2]], a = s([0.015, 0.018, -0.035]), b = s([0.015, 0.018, 0.035]), c = s([0.085, 0.018, -0.045]), d = s([0.085, 0.018, 0.022]), e = s([0.185, 0.018, 0.012]);
  return flat([[BACK, a, c, b], [BACK, c, d, b], [DARK, c, e, d]]);
}

export function create(app, { x: X, z: Z }) {
  const { THREE } = app, calm = matchMedia('(prefers-reduced-motion: reduce)'), group = new THREE.Group(); group.name = 'green_starlings_UNVERIFIED'; group.visible = false;
  const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.45, side: THREE.DoubleSide });
  const [body, left, right] = [bodyShape(), wingShape(1), wingShape(-1)].map(shape => {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(shape.at, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(shape.colour, 3)); g.computeVertexNormals();
    const m = new THREE.InstancedMesh(g, material, MANY); m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.frustumCulled = false; m.count = 0; group.add(m); return m;
  });
  app.scene.add(group); app.look.arrive([body, left, right]);

  const at = Array.from({ length: MANY }, () => [0, 0, 0]), from = at.map(() => [0, 0, 0]), to = at.map(() => [0, 0, 0]), yaw = new Float32Array(MANY), bank = new Float32Array(MANY), peck = new Uint8Array(MANY).map((_, i) => own(i, 18) < 0.5), beat = new Float32Array(MANY).map((_, i) => own(i, 8) * 6);
  let state = 'gone', t = 0, n = 0, sky = null, hawk = false, nextHop = 0, hop = null, tried = 0, lastX = 0, lastZ = 0, speed = 0;
  app.on('glide', ({ on }) => { hawk = on && app.walker !== 'screech'; });

  const lawn = (x, z) => { const y = app.world.groundAt(x, z, app.camera.position.y + 1); return y === null ? null : y; };
  /** A part of the lawn for `count` birds, `away` metres or more from the visitor and up to `most`: their places, or null. */
  function patch(count, away, most) {
    const eye = app.focus(); let best = null, least = Infinity;
    for (let k = 0; k < 14; k++) {
      const a = Math.random() * 2 * Math.PI, r = REACH * Math.sqrt(Math.random()), x = X + r * Math.cos(a), z = Z + r * Math.sin(a), d = Math.hypot(x - eye.x, z - eye.z); if (d < away || d > most) continue;
      const y = lawn(x, z); if (y === null) continue;
      const ring = [0, 1, 2, 3, 4, 5].map(q => lawn(x + SPREAD * Math.cos(q), z + SPREAD * Math.sin(q))), rough = ring.reduce((m, v) => Math.max(m, v === null ? 9 : Math.abs(v - y)), 0);
      if (rough < 0.5 && rough + d / 200 < least) { least = rough + d / 200; best = [x, z]; }
    }
    if (!best) return null;
    const wide = count > FEW ? 9 : SPREAD, out = [];
    for (let i = 0; i < count; i++) { const a = i * 2.39996, r = wide * Math.sqrt((i + 0.5) / count), x = best[0] + r * Math.cos(a) + own(i, 9) * 0.7, z = best[1] + r * Math.sin(a) + own(i, 10) * 0.7, y = lawn(x, z); out.push([x, y === null ? lawn(...best) : y, z]); }
    return out;
  }
  function settle(places) { n = places.length; places.forEach((p, i) => { at[i] = p; yaw[i] = own(i, 11) * 2 * Math.PI; bank[i] = 0; }); state = 'feed'; hop = null; draw(0); }
  function leave() { state = 'gone'; n = 0; group.visible = false; app.invalidate(); }

  /** They go up: fifteen to another part of the lawn, or the whole flock. */
  function flush(all) {
    const next = patch(calm.matches && all ? MANY : FEW, 16, 75) ?? patch(FEW, 9, 90); if (!next) return;
    if (calm.matches) { settle(next); return; } // without the flight
    for (let i = 0; i < n; i++) from[i] = [...at[i]];
    next.slice(0, FEW).forEach((p, i) => { to[i] = p; }); t = 0; state = all ? 'ball' : 'hop'; if (!all) return;
    const eye = app.camera.position, ahead = app.camera.getWorldDirection(new THREE.Vector3()).setY(0).normalize(), crowns = app.treesNear(X, Z, 75), ground = at[0][1], places = [];
    for (const far of [17, 21, 25]) for (const aside of [-0.3, -0.15, 0, 0.15, 0.3]) for (const up of [6.5, 8, 9.5]) places.push([eye.x + far * (ahead.x * Math.cos(aside) - ahead.z * Math.sin(aside)), ground + up, eye.z + far * (ahead.z * Math.cos(aside) + ahead.x * Math.sin(aside))]);
    sky = { at: openSky(places, eye, ahead, crowns, 8), r: 5 };
    const near = crowns.filter(({ s }) => s.y > 2).sort((p, q) => Math.hypot(p.c.x - sky.at[0], p.c.z - sky.at[2]) - Math.hypot(q.c.x - sky.at[0], q.c.z - sky.at[2])).slice(0, 12);
    const off = own(Math.round(performance.now()), 1) * 2 * Math.PI;
    for (let i = FEW; i < MANY; i++) {
      const tree = near[i % Math.max(1, near.length)], a = own(i, 12) * 2 * Math.PI, q = 0.7 * Math.sqrt(own(i, 13));
      from[i] = tree ? [tree.c.x + q * tree.s.x * Math.cos(a), tree.c.y + (own(i, 14) - 0.4) * tree.s.y, tree.c.z + q * tree.s.z * Math.sin(a)] : [sky.at[0] + 60 * Math.cos(a), ground + 14, sky.at[2] + 60 * Math.sin(a)];
      to[i] = [X + 150 * Math.cos(off) + 14 * (own(i, 15) - 0.5), ground + 34 + 8 * own(i, 16), Z + 150 * Math.sin(off) + 14 * (own(i, 17) - 0.5)]; // over the roofs and out of sight
      at[i] = [...from[i]];
    }
    n = MANY;
  }

  const _p = [0, 0, 0];
  function fly(dt) {
    t += dt; const ball = state === 'ball', end = ball ? BALL_S : HOP_S;
    for (let i = 0; i < n; i++) {
      const p = at[i]; if (ball) flockAt(_p, i, t, from[i], to[i], sky); else hopAt(_p, i, t, from[i], to[i]);
      const vx = _p[0] - p[0], vz = _p[2] - p[2], far = Math.hypot(vx, vz);
      if (far > 1e-3 && dt > 0) { const want = Math.atan2(-vx, -vz), by = Math.atan2(Math.sin(want - yaw[i]), Math.cos(want - yaw[i])), k = 1 - Math.exp(-dt * 9); yaw[i] += by * k; bank[i] += (Math.max(-1, Math.min(1, by * 1.6)) - bank[i]) * k; }
      p[0] = _p[0]; p[1] = _p[1]; p[2] = _p[2];
    }
    if (t >= end) { n = FEW; state = 'feed'; for (let i = 0; i < n; i++) { at[i] = [...to[i]]; bank[i] = 0; } draw(0); app.invalidate(); } else draw(1);
  }

  /** One of them goes a step on through the grass, and looks another way. */
  function feed(dt, now) {
    if (hop) {
      hop.t = Math.min(1, hop.t + dt / 0.22); const p = at[hop.i], k = hop.t;
      p[0] = hop.a[0] + (hop.b[0] - hop.a[0]) * k; p[2] = hop.a[2] + (hop.b[2] - hop.a[2]) * k; p[1] = hop.a[1] + (hop.b[1] - hop.a[1]) * k + 0.06 * Math.sin(Math.PI * k); draw(0); app.redraw(); if (k === 1) hop = null; return;
    }
    if (now < nextHop || calm.matches || app.rests()) return;
    nextHop = now + 350 + 900 * Math.random();
    const i = Math.floor(Math.random() * n), a = at[i], way = yaw[i] + (Math.random() - 0.5) * 1.8, far = 0.15 + 0.3 * Math.random(), x = a[0] - Math.sin(way) * far, z = a[2] - Math.cos(way) * far, y = lawn(x, z); if (y === null || Math.abs(y - a[1]) > 0.15) return;
    yaw[i] = way; peck[i] = Math.random() < 0.55; hop = { i, t: 0, a: [...a], b: [x, y, z] };
  }

  const _m = new THREE.Matrix4(), _w = new THREE.Matrix4(), _e = new THREE.Euler(0, 0, 0, 'YXZ'), _q = new THREE.Quaternion(), _s = new THREE.Vector3(SIZE, SIZE, SIZE), _v = new THREE.Vector3(), _turn = new THREE.Matrix4(), _shut = new THREE.Matrix4().makeScale(0, 0, 0);
  /** Put them where they are. `up`: 1 in the air, with wings; 0 on the lawn. */
  function draw(up) {
    for (let i = 0; i < n; i++) {
      const p = at[i], down = up && (Math.hypot(p[0] - to[i][0], p[1] - to[i][1], p[2] - to[i][2]) < 0.05 || (Math.hypot(p[0] - from[i][0], p[1] - from[i][1], p[2] - from[i][2]) < 0.05));
      _m.compose(_v.set(p[0], p[1] + (up && !down ? 0 : 0.075 * SIZE), p[2]), _q.setFromEuler(_e.set(up && !down ? 0.05 : peck[i] ? -0.35 : 0.4, yaw[i], bank[i])), _s);
      body.setMatrixAt(i, _m);
      if (up) {
        const glide = Math.sin(t * 1.7 + i * 0.9) > 0.72, a = glide ? 0.12 : 0.15 + 0.85 * Math.sin(t * 52 + beat[i]); // they beat their wings fast, and sail between
        if (down) { left.setMatrixAt(i, _shut); right.setMatrixAt(i, _shut); continue; }
        left.setMatrixAt(i, _w.multiplyMatrices(_m, _turn.makeRotationZ(a))); right.setMatrixAt(i, _w.multiplyMatrices(_m, _turn.makeRotationZ(-a)));
      }
    }
    body.count = n; left.count = right.count = up ? n : 0;
    for (const m of [body, left, right]) m.instanceMatrix.needsUpdate = true;
  }

  app.on('frame', ({ dt, time }) => {
    const eye = app.camera.position, far = Math.hypot(eye.x - X, eye.z - Z);
    if (app.away !== 'bloomfield' || far > SIGHT || !(app.sun?.elevation > 0)) { if (state !== 'gone') leave(); return; } // at night they roost
    if (state === 'gone') {
      if (time < tried) return; tried = time + 1000;
      const places = app.world.isReady(X, Z) && patch(FEW, 14, 90); if (places) { settle(places); group.visible = true; app.invalidate(); } return;
    }
    if (state === 'feed') {
      const p = app.focus(), by = Math.hypot(p.x - at[0][0], p.z - at[0][2]), walks = app.state.mode === 'walk'; const pace = dt > 0 ? Math.hypot(p.x - lastX, p.z - lastZ) / dt : 0; if (pace < 30) speed += (pace - speed) * Math.min(1, dt * 6); // a jump to another place is no run
      lastX = p.x; lastZ = p.z;
      if (walks && hawk && by < HAWK) { hawk = false; flush(true); return; } // once a glide
      if ((walks || app.state.mode === 'fly' && Math.abs(p.y - at[0][1]) < 8) && by < SPREAD + (speed > FAST ? RUN : SHY)) { flush(false); return; }
      feed(dt, time); return;
    }
    fly(dt); app.redraw();
  });
  return { get state() { return state; }, get count() { return n; }, get at() { return at.slice(0, n); } };
}

// In every cluster of painted rocks (finds-art.js) one rock has Screech's eye, and it stares at whoever walks by: the eye slides round the rock after them and
// blinks now and then. Students do give the rocks of the campus fresh paint (viewer/facts.json `painted-rocks`); the eyes are a joke. With reduced motion they do not blink.
import { rockPoint } from './finds-math.js';
import { clamp, half } from './avatar-math.js';

const KEPT = new Set([247]); // wears what a photograph shows
const TOGETHER = 25; // metres: rocks closer than this to one another are one cluster
const NEAR = 40, BLINKS = 18, REST = 2e-3; // metres from which an eye follows, and from which it blinks; radians that nobody sees
const BIG = 0.25, RISE = 0.5, OUT = 0.1; // the eye's radius and how far its middle lies under the skin, as shares of the rock's height and of the eye; radians it sits up the rock
const LAZY = 3.2, KEEN = 9; // 1/s: how fast the eye slides after them, and how fast it looks
const BLINK_S = 0.3, SHUT = 1.8;
const SIZE = { small: 1, medium: 2, large: 3 };

/** The rock of each cluster that stares: the largest, and of those of one size the one most in the middle. Their ids. */
export function starers(rocks) {
  const left = new Set(rocks), out = [];
  while (left.size) {
    const [first] = left, all = [first]; left.delete(first);
    for (const a of all) for (const b of left) if (Math.hypot(a.x - b.x, a.z - b.z) < TOGETHER) { all.push(b); left.delete(b); }
    const x = all.reduce((s, r) => s + r.x, 0) / all.length, z = all.reduce((s, r) => s + r.z, 0) / all.length, off = r => Math.hypot(r.x - x, r.z - z);
    const best = all.filter(r => !KEPT.has(r.id)).sort((a, b) => SIZE[b.size] - SIZE[a.size] || off(a) - off(b))[0]; if (best) out.push(best.id);
  }
  return out;
}

export function create(app) {
  const { THREE } = app, { list, laid } = app.finds.art, ids = starers(list), eyes = new Map(), calm = matchMedia('(prefers-reduced-motion: reduce)');
  const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.28, metalness: 0, side: THREE.DoubleSide });
  const dull = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.7, metalness: 0, side: THREE.DoubleSide });
  const Y = new THREE.Vector3(0, 1, 0), _to = new THREE.Vector3(), _way = new THREE.Vector3(), _at = new THREE.Vector3(), _q = new THREE.Quaternion(), _m = new THREE.Matrix4(), _ball = new THREE.Sphere(new THREE.Vector3(), 1), frustum = new THREE.Frustum();

  /** Caps of balls in one mesh, each [colour, radius, its middle, radians from there to its rim]; the eye looks along +z. */
  function caps(rows, cover) {
    const at = [], nor = [], col = [], c = new THREE.Color();
    for (const [colour, r, way, wide] of rows) {
      const g = new THREE.SphereGeometry(r, 28, wide > 1 ? 14 : 5, 0, 2 * Math.PI, 0, wide).toNonIndexed(); g.applyQuaternion(_q.setFromUnitVectors(Y, _way.set(...way).normalize()));
      at.push(...g.attributes.position.array); nor.push(...g.attributes.normal.array); c.set(colour); for (let i = 0; i < g.attributes.position.count; i++) col.push(c.r, c.g, c.b); g.dispose();
    }
    const g = new THREE.BufferGeometry(); for (const [n, v] of [['position', at], ['normal', nor], ['color', col]]) g.setAttribute(n, new THREE.Float32BufferAttribute(v, 3));
    const m = new THREE.Mesh(g, cover); m.receiveShadow = true; return m;
  }
  /** Sizes, places and colours are those of Screech's eye (tools/walker/screech.py `face`); the lids wear the rock's paint. */
  function build(stone) {
    const r = BIG * stone.shape.h, skin = new THREE.Color(stone.rock.colour ?? '#8d8a84').multiplyScalar(0.8), group = new THREE.Group(); group.name = 'rock_eye';
    const ball = caps([['#f6efe6', r, [0, 0, 1], 2], ['#8a4a10', r * 1.008, [0, 0, 1], 0.72], ['#eda32a', r * 1.016, [0, 0, 1], 0.64], ['#1a0f14', r * 1.024, [0, 0, 1], 0.43], ['#ffffff', r * 1.036, [-0.3, 0.36, 1], 0.134], ['#ffffff', r * 1.036, [0.27, -0.17, 1], 0.063]], material);
    const under = caps([[skin, r * 1.07, [0, -1, -0.5], 0.98]], dull), lid = caps([[skin, r * 1.08, [0, 1, -0.45], 1.28]], dull);
    group.add(ball, under, lid); stone.mesh.add(group);
    return { stone, group, lid, r, angle: null, gaze: new THREE.Quaternion(), blink: 1, next: 2 + 3 * Math.random() };
  }

  /** One eye after the visitor's head at `to`. True when it moved. */
  function follow(e, to, dt) {
    const { at, turn, shape } = e.stone, want = Math.atan2(to.x - at.x, to.z - at.z), first = e.angle === null, was = e.angle;
    e.angle = first ? want : half(was + half(want - was) * (1 - Math.exp(-dt * LAZY))); const slid = first || Math.abs(half(e.angle - was)) > REST / 10;
    if (slid) {
      _way.set(Math.sin(e.angle) * Math.cos(RISE), Math.sin(RISE), Math.cos(e.angle) * Math.cos(RISE)).applyQuaternion(_q.copy(turn).invert());
      _at.fromArray(rockPoint(shape, _way.toArray()).at); _at.setLength(_at.length() - OUT * e.r).applyQuaternion(turn).add(at); // where it was made, on the smooth skin: it slides without a jolt
      e.group.position.copy(_at);
    }
    _q.setFromRotationMatrix(_m.lookAt(to, e.group.position, Y)); const off = e.gaze.angleTo(_q); // an object looks along +z
    e.gaze.slerp(_q, first ? 1 : 1 - Math.exp(-dt * KEEN)); e.group.quaternion.copy(e.gaze);
    return slid || off > REST;
  }
  function blink(e, dt) {
    if (e.blink >= 1) { e.next -= dt; if (e.next > 0) return false; e.next = Math.random() < 0.2 ? 0.1 : 3 + 5 * Math.random(); e.blink = 0; }
    e.blink = Math.min(1, e.blink + dt / BLINK_S); e.lid.rotation.x = SHUT * Math.sin(Math.PI * e.blink) ** 0.7; if (e.blink === 1) e.lid.rotation.x = 0; return true;
  }

  app.on('frame', ({ dt }) => {
    if (app.away) return;
    const { camera } = app, walks = app.state.mode === 'walk' && app.player.placed; if (walks) { _to.copy(app.player.focus); _to.y += 1.5; } else _to.copy(camera.position);
    let seen = false, drawn = false;
    for (const id of ids) {
      const stone = laid.get(id); if (!stone) continue;
      let e = eyes.get(id); if (e?.stone !== stone) { e?.group.removeFromParent(); eyes.set(id, e = build(stone)); }
      const far = _to.distanceTo(stone.at); if (far > NEAR && e.angle !== null) continue;
      if (!drawn) { drawn = true; frustum.setFromProjectionMatrix(_m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)); }
      _ball.center.copy(stone.at); const inside = frustum.intersectsSphere(_ball), moved = follow(e, _to, clamp(dt, 0, 0.1)), blinks = inside && far < BLINKS && !calm.matches && !app.rests() && blink(e, dt);
      if (inside && (moved || blinks)) seen = true;
    }
    if (seen) app.redraw();
  });
  return { ids, eyes };
}

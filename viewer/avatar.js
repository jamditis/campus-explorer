// The walking character in third person: a body of models/walkers with its clips (tools/walker), loaded with the first walk.
// Its loops run by the metres it really went, its feet look for the ground under them, and it stands still, undrawn, when the walker does.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { FOOTING } from './footing-glsl.js';
import { GIRTH, TRUNK, clamp, ease, gait, half, smooth, walkerFile } from './avatar-math.js';

const LOOPS = ['walk', 'jog', 'sprint'], SIDES = ['L', 'R'];
const FEEL_UP = 0.55, FEEL_DOWN = 0.6; // m over and under the feet where a foot looks for its ground
const DOWN = new THREE.Vector3(0, -1, 0), UP = new THREE.Vector3(0, 1, 0);
const BALL = 0.03, ANKLE = 0.1; // m of the joints over the sole (tools/walker/rig.py)
const SLIM = 0.3, OVER = 0.55; // m: how wide the walker itself is (player.js), and what is lower than this it reaches over
const AGAIN = 0.25; // s between two looks for walls while it stands and something else moves
const BEHIND = 2.2; // radians from straight ahead past which the head does not try
const FLARE_M = 0.7, MIDDLE = 0.95; // m over the ground where a glider on its way down brakes: the last half second. The middle of its body over its feet
const BEATS = 2, PAUSE = [3.5, 4]; // beats of the wings as they open; s between two later ones: at least, and up to so much more
const REST = 1e-3; // what is left of a movement that no one sees

/** `group`: where the character stands in the scene (player.js). `walks` false: one that only flies through a shot of the film (flier.js), so the ground is not lit for it. */
export function createAvatar(app, group, { walks = true } = {}) {
  const here = { value: new THREE.Vector4(0, 1, 1, 1) }, room = new THREE.Vector4(0, 1, 1, 1), _light = new THREE.Vector4(); // the light of the room it is in (glass-look.js lightMover), now and where it goes to
  const fade = { value: 1 }, inner = new THREE.Group(); inner.rotation.order = 'YXZ'; group.add(inner);
  let body = null, asked = 0; // body: { id, root, mixer, clips, strides, bone, laid, own: what only Screech does }
  let soar = 0, flare = 0, flap = 0, bank = 0; // on open wings: how far they are open, how far they brake, the time of their clip, the lean into a curve (rad)
  const calm = matchMedia('(prefers-reduced-motion: reduce)'); let beat = 1, beats = 0, pause = 0; // the beat under way (0 to 1: none), how many follow it at once, and s to the next one
  let heading = 0, phase = 0, pace = 0, turning = 0, air = 0, flown = 0, landing = 1, lean = 0, gaze = 0, sunk = 0, still = false, had = false;
  const last = new THREE.Vector3(), feet = { L: { h: 0, n: UP.clone() }, R: { h: 0, n: UP.clone() } };

  /** A seen body thins out in a fixed screen pattern when the camera comes close; its shadow stays. */
  function thins(material) {
    const base = material.onBeforeCompile; material.customProgramCacheKey = () => 'walker';
    material.onBeforeCompile = (sh, r) => {
      base.call(material, sh, r); app.look.lightMover(sh, here); sh.uniforms.wkFade = fade; sh.fragmentShader = `#define WALKER\n${sh.fragmentShader}`; // it throws no such shadow on itself
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float wkFade;')
        .replace('#include <alphatest_fragment>', '#include <alphatest_fragment>\n  if (wkFade < 1.0 && fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) >= wkFade) discard;');
    };
  }
  /** The file's second mesh is the same points in fewer triangles: one body with both, and the shadow map takes the few. */
  function shadowOf(root) {
    const [mesh, few] = root.getObjectsByProperty('isSkinnedMesh', true), g = mesh.geometry, whole = g.index.count, less = few.geometry.index.count;
    const index = new Uint16Array(whole + less); index.set(g.index.array); index.set(few.geometry.index.array, whole);
    g.setIndex(new THREE.BufferAttribute(index, 1)); g.setDrawRange(0, whole); few.removeFromParent(); few.material.dispose();
    mesh.onBeforeShadow = () => g.setDrawRange(whole, less); mesh.onAfterShadow = () => g.setDrawRange(0, whole);
  }
  const forget = root => root.traverse(o => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose(); o.skeleton.dispose(); } });
  let coming = null; // { id, done }: the body on its way, so that a second ask for it loads nothing
  /** The character `id` (avatar-math.js) in place of the one that is there, which stays until the new one is in. */
  function wear(id) {
    if (coming?.id === id) return coming.done;
    const done = bring(id).finally(() => { if (coming?.done === done) coming = null; }); coming = { id, done }; return done;
  }
  async function bring(id) {
    const my = ++asked; if (body?.id === id) return;
    const got = await fetch(walkerFile(id)); if (!got.ok) throw new Error(`walkers/${id}.glb: ${got.status}`);
    const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(await got.arrayBuffer(), './'); if (my !== asked) return;
    const quirks = id === 'screech' ? await import('./screech.js') : null; if (my !== asked) return;
    const root = gltf.scene, bone = {}, mixer = new THREE.AnimationMixer(root), clips = {}, { strides } = root.userData;
    shadowOf(root);
    root.traverse(o => { if (o.isBone) bone[o.name] = o; if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.frustumCulled = false; thins(o.material); } });
    for (const c of gltf.animations) { const a = clips[c.name] = mixer.clipAction(c); a.play(); a.setEffectiveWeight(0); }
    await app.look.arrive(root.getObjectsByProperty('isSkinnedMesh', true)); if (my !== asked) return forget(root); // the one who is there walks on meanwhile
    if (body) { body.own?.reset(); inner.remove(body.root); forget(body.root); }
    const own = quirks?.createScreech(bone, () => { if (body?.id !== id || !still || !group.visible || document.hidden) return false; still = false; app.invalidate(); return true; });
    body = { id, root, mixer, clips, strides, bone, own, laid: ['hips', 'neck', 'head', ...SIDES.flatMap(s => [`thigh${s}`, `shin${s}`, `foot${s}`])].filter(n => bone[n]).map(n => ({ o: bone[n], q: bone[n].quaternion.clone(), p: bone[n].position.clone() })) }; inner.add(root); still = false; looked.set(Infinity, 0, 0); app.look.invalidateShadows(); app.invalidate();
  }

  const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _hip = new THREE.Vector3(), _knee = new THREE.Vector3(), _foot = new THREE.Vector3(), _goal = new THREE.Vector3(), _way = new THREE.Vector3(), _bend = new THREE.Vector3();
  const _q = new THREE.Quaternion(), _p = new THREE.Quaternion(), _hold = new THREE.Quaternion();
  /** Turn a bone by `q`, given in the world's axes. */
  function turn(bone, q) { bone.parent.getWorldQuaternion(_p); bone.quaternion.premultiply(_p).premultiply(q).premultiply(_p.invert()); bone.updateMatrixWorld(true); }
  /** The leg of side `s` with its ankle `up` metres higher and its sole along the ground there: two bones, the knee in the plane it has. */
  function leg(s, up, n, fwd) {
    const thigh = body.bone[`thigh${s}`], shin = body.bone[`shin${s}`], foot = body.bone[`foot${s}`];
    if (!thigh) { // Screech has no legs to bend: the foot goes, and the skin with it
      foot.getWorldPosition(_goal); foot.getWorldQuaternion(_hold); _goal.y += up; foot.position.copy(foot.parent.worldToLocal(_goal)); lay(foot, n); return;
    }
    thigh.getWorldPosition(_hip); shin.getWorldPosition(_knee); foot.getWorldPosition(_foot); foot.getWorldQuaternion(_hold);
    const a = _hip.distanceTo(_knee), b = _knee.distanceTo(_foot);
    _goal.copy(_foot); _goal.y += up; _way.subVectors(_goal, _hip);
    const far = clamp(_way.length(), Math.abs(a - b) + 0.05, a + b - 0.002); _way.normalize(); _goal.copy(_hip).addScaledVector(_way, far);
    _bend.subVectors(_knee, _hip).addScaledVector(fwd, 0.05); _bend.addScaledVector(_way, -_bend.dot(_way)).normalize();
    const along = (a * a - b * b + far * far) / (2 * far), out = Math.sqrt(Math.max(0, a * a - along * along));
    _v.subVectors(_knee, _hip).normalize(); _w.copy(_way).multiplyScalar(along).addScaledVector(_bend, out).normalize();
    turn(thigh, _q.setFromUnitVectors(_v, _w));
    shin.getWorldPosition(_knee); foot.getWorldPosition(_foot);
    turn(shin, _q.setFromUnitVectors(_v.subVectors(_foot, _knee).normalize(), _w.subVectors(_goal, _knee).normalize()));
    lay(foot, n);
  }
  /** The sole as it was in the world (`_hold`), tilted to the ground. */
  function lay(foot, n) { foot.parent.getWorldQuaternion(_p); foot.quaternion.copy(_p.invert()).multiply(_q.setFromUnitVectors(UP, n)).multiply(_hold); foot.updateMatrixWorld(true); }

  /**
   * One frame: the character at `at` (its feet) with the visitor looking along `yaw`. `dt` 0 sets it down there, facing that way.
   * `glide`: on open wings (wings-math.js) { heading, turning, over: m to the ground below }, else null.
   * Returns whether it still moves, also when the walker has stopped: a step that ends, a turn, a landing.
   */
  function step(dt, { at, yaw, grounded, glide = null }) {
    const jump = !(dt > 0) || !had; had = true;
    const dx = at.x - last.x, dz = at.z - last.z, gone = jump ? 0 : Math.hypot(dx, dz), sprung = gone > 2, sinks = at.y < last.y; last.copy(at); floor = grounded || jump ? at.y : Math.min(floor, at.y); group.position.copy(at).add(aside);
    if (jump) { heading = yaw; pace = turning = lean = gaze = air = flown = sunk = soar = flare = bank = 0; landing = beat = 1; for (const s of SIDES) feet[s].h = 0; still = false; body?.own?.reset(); }
    const speed = jump || sprung ? 0 : gone / dt;
    app.look.roomOf(_v.copy(at).setY(at.y + MIDDLE), room); if (jump || _light.subVectors(here.value, room).length() < 0.005) here.value.copy(room); else { if (here.value.x === 0) here.value.set(0, room.y, room.z, room.w); here.value.lerp(room, ease(5, dt)); still = false; }
    if (still && speed === 0 && grounded && Math.abs(gazeOf(yaw) - gaze) < 0.01) {
      again -= dt; if (!body || again > 0) return false;
      again = AGAIN; if (beside(at).distanceTo(aside) < REST) { _room.copy(aside); return false; } // a door beside it opened, or a wall came in
      still = false;
    }
    // the way it goes, and how hard it leans into a turn
    let left = 0;
    if (glide) { const by = half(glide.heading - heading) * ease(11, dt); heading += by; turning *= 1 - ease(8, dt); } else if (speed > 0.15) { left = half(Math.atan2(-dx, -dz) - heading); const by = left * ease(11, dt); heading += by; turning += (by / dt - turning) * ease(8, dt); } else turning *= 1 - ease(8, dt || 1);
    const before = pace; pace += (speed - pace) * ease(12, dt); if (speed === 0 && pace < 0.02) pace = 0;
    lean += (clamp(dt > 0 ? (pace - before) / dt * 0.012 : 0, -0.12, 0.16) - lean) * ease(7, dt);
    if (Math.abs(turning) < REST) turning = 0; if (Math.abs(lean) < REST) lean = 0;
    if (glide && soar === 0) { beat = calm.matches ? 1 : 0; beats = BEATS - 1; pause = PAUSE[0]; } // it opens them with a beat
    soar += ((glide ? 1 : 0) - soar) * ease(glide ? 9 : 12, dt); if (soar < REST) soar = 0;
    flare += ((glide && sinks && glide.over < FLARE_M ? 1 : 0) - flare) * ease(9, dt); if (flare < REST) flare = 0;
    bank += ((glide ? clamp(glide.turning * 0.5, -0.6, 0.6) * (1 - 0.8 * flare) : 0) - bank) * ease(6, dt); if (Math.abs(bank) < REST) bank = 0;
    inner.rotation.set(-lean * (1 - soar), heading, clamp(turning * pace * 0.012, -0.2, 0.2) * (1 - soar) + bank);
    inner.position.set(Math.cos(heading), 0, -Math.sin(heading)).multiplyScalar(Math.sin(bank) * MIDDLE); // it leans round its middle, not its feet
    // in the air, and the knees that take the landing
    if (!grounded) flown += dt; else if (flown > 0) { if (flown > 0.3) landing = 0; flown = 0; }
    air += ((flown > 0.06 ? 1 : 0) - air) * ease(grounded ? 16 : 11, dt); if (air < REST) air = 0;
    landing = Math.min(1, landing + dt / (pace > 1 ? 0.45 : 0.85));
    gaze += (gazeOf(yaw) - gaze) * ease(6, dt);
    if (body) { if (jump || at.distanceTo(looked) > 0.08 || (speed === 0 && !at.equals(looked))) beside(looked.copy(at)); aside.lerp(_room, jump ? 1 : ease(9, dt)); if (aside.distanceTo(_room) < REST) aside.copy(_room); group.position.copy(at).add(aside); pose(dt, grounded, speed, yaw, !!glide); app.look.invalidateShadows(); }
    still = grounded && speed === 0 && pace === 0 && turning === 0 && lean === 0 && air === 0 && soar === 0 && flare === 0 && bank === 0 && landing === 1 && Math.abs(gazeOf(yaw) - gaze) < 0.01 && here.value.equals(room) && (!body || (feet.settled && aside.equals(_room))) && !body?.own?.busy;
    if (!still) app.invalidate(); else body?.own?.rest();
    return !still;
  }
  /**
   * How far beside the walker's place the body is drawn, so that arms and wings stay out of walls and posts: the walker is as slim for every
   * character and goes through the same doors. Between two walls it stays in the middle.
   */
  function beside(at) {
    const girth = GIRTH[body.id], put = r => { _lo.set(at.x, at.y + OVER + r, at.z); _hi.set(at.x, Math.max(_lo.y, at.y + 1.3), at.z); };
    put(girth); if (!app.world.pushOut(_lo, _hi, girth, _next.set(0, 0, 0))) return _room.set(0, 0, 0);
    _room.set(0, 0, 0);
    for (let r = SLIM + 0.05; r < girth + 0.05; r += 0.05) {
      put(Math.min(r, girth)); app.world.pushOut(_lo, _hi, Math.min(r, girth), _next.copy(_room));
      if (app.world.pushOut(_lo, _hi, r - 0.06, _was.copy(_next))) break; // out of one wall and into another
      _room.copy(_next);
    }
    return _room.setY(0).clampLength(0, girth - SLIM + 0.05);
  }
  const _lo = new THREE.Vector3(), _hi = new THREE.Vector3(), _next = new THREE.Vector3(), _was = new THREE.Vector3(), _room = new THREE.Vector3(), aside = new THREE.Vector3(), looked = new THREE.Vector3(); let again = 0; // `looked`: where it last looked for walls

  /** Where the head turns: to what the walker has noticed (`player.notice`, a card: cards.js), else to what the visitor looks at; as far as a neck goes, and not for what is behind. */
  function gazeOf(yaw) {
    const to = app.player.notice, side = to && half(Math.atan2(last.x - to.x, last.z - to.z) - heading), d = to && Math.abs(side) <= BEHIND ? side : half(yaw - heading);
    return Math.abs(d) > BEHIND ? 0 : clamp(d, -1.1, 1.1);
  }

  /** The next moment of a beat of the wings, `seconds` long. Returns its share of the pose. */
  function wingbeat(dt, seconds) {
    if (beat < 1) { beat += dt / seconds; if (beat >= 1 && beats > 0) { beats--; beat -= 1; } } else if (soar > 0.9 && flare === 0 && !calm.matches && (pause -= dt) < 0) { beat = 0; pause = PAUSE[0] + PAUSE[1] * Math.random(); }
    return beat < 1 ? smooth(0, 0.1, beat) * (1 - smooth(0.9, 1, beat)) : 0;
  }

  function pose(dt, grounded, speed, yaw, glides) {
    const { clips, strides, bone, mixer, own } = body, { mix, rate } = gait(pace, strides); phase = (phase + rate * dt) % 1;
    // Screech stumbles through their whole landing; the others only take it up
    const land = landing < 1 ? (own ? 1 - smooth(0.75, 1, landing) : 0.6) * (1 - landing) ** 0.7 * (1 - 0.6 * Math.min(1, pace / 3)) : 0, extra = own?.clips(dt, { speed, grounded }), ground = (1 - air) * (1 - land) * (extra ? (1 - extra.stop[0]) * (1 - extra.fidget[0]) : 1);
    const put = (name, weight, time) => { const a = clips[name]; a.setEffectiveWeight(weight); a.time = time * a.getClip().duration * 0.9999; };
    put('idle', mix.idle * ground, 0); for (const n of LOOPS) put(n, mix[n] * ground, phase);
    flap = (flap + dt / clips.glide.getClip().duration) % 1; const brakes = clips.flare ? flare : 0; // Screech only floats down
    const beating = clips.beat ? wingbeat(dt, clips.beat.getClip().duration) : 0;
    put('glide', air * soar * (1 - brakes) * (1 - beating), flap); if (clips.flare) { put('beat', air * soar * (1 - brakes) * beating, Math.min(1, beat)); put('flare', air * soar * brakes, (flap * 4) % 1); }
    put('air', air * (1 - soar), Math.min(1, flown * 0.5)); put('land', land * (1 - air), own ? landing : 0.09 + 0.5 * landing);
    if (extra) for (const n of ['stop', 'fidget']) put(n, extra[n][0] * (n === 'stop' ? 1 : 1 - extra.stop[0]) * (1 - air) * (1 - land), extra[n][1]);
    // the mixer writes only what changed since it last wrote: what was laid over its pose goes first
    for (const k of body.laid) { k.o.quaternion.copy(k.q); k.o.position.copy(k.p); }
    mixer.update(0);
    for (const k of body.laid) { k.q.copy(k.o.quaternion); k.p.copy(k.o.position); }
    for (const [name, share] of [['neck', 0.4], ['head', 0.6]]) bone[name].quaternion.premultiply(_q.setFromAxisAngle(UP, gaze * share));
    own?.face(dt, { pace, air, soar: glides, ahead: gazeOf(yaw) - gaze });
    group.updateMatrixWorld(true);
    // each foot on what is under it; the hips come down for the lower one
    const base = group.position.y; let low = 0, sinks = false; feet.settled = true;
    for (const s of SIDES) {
      const f = feet[s]; let h = 0; _w.copy(UP);
      if (grounded) {
        body.bone[`foot${s}`].getWorldPosition(_v); _v.y = base + FEEL_UP;
        const hit = app.world.raycast(_v, DOWN, FEEL_UP + FEEL_DOWN, { builtOnly: true });
        if (hit) { h = clamp(hit.point.y - base, -FEEL_DOWN, 0.45); if (hit.normal.y > 0.7) _w.copy(hit.normal); }
      }
      const k = dt > 0 ? ease(18, dt) : 1; f.h += (h - f.h) * k; f.n.lerp(_w, k).normalize(); if (Math.abs(h - f.h) > REST) feet.settled = false; else f.h = h;
      // clips that mix can put a sole a little into the ground: such a foot comes up to it
      const ball = bone[`toe${s}`].getWorldPosition(_v).y - BALL, heel = bone[`foot${s}`].getWorldPosition(_v).y - ANKLE; f.lift = air ? 0 : Math.max(0, base - Math.min(ball, heel)); sinks ||= f.lift > REST;
      low = Math.min(low, f.h);
    }
    if (!bone.thighL) low = (feet.L.h + feet.R.h) / 2; // legs too short to reach down: Screech stands between their feet
    sunk += (low - sunk) * (dt > 0 ? ease(14, dt) : 1); if (Math.abs(low - sunk) > REST) feet.settled = false; else sunk = low;
    if (!sinks && sunk === 0 && feet.L.h === 0 && feet.R.h === 0 && feet.L.n.y > 0.9999 && feet.R.n.y > 0.9999) return;
    bone.hips.position.y += sunk; bone.hips.updateMatrixWorld(true); _way.set(0, 0, 0);
    const fwd = _fwd.set(-Math.sin(heading), 0, -Math.cos(heading));
    for (const s of SIDES) leg(s, feet[s].h + feet[s].lift - sunk, feet[s].n, fwd);
  }
  const _fwd = new THREE.Vector3(); let floor = 0; // the height it stands on, or left in a jump

  /** Where the body is now, for what it keeps off the ground (look.js `setWalker`). False while there is none. */
  function footing(at) {
    if (!body) return false; const { bone, id } = body, put = (name, b, down = 0) => { b.getWorldPosition(_v); _v.y -= down; const p = at[FOOTING[name]]; p.set(_v.x, _v.y, _v.z, p.w); };
    put('hips', bone.hips); put('head', bone.head); at[FOOTING.head].w = TRUNK[id];
    for (const s of SIDES) { put(`heel${s}`, bone[`foot${s}`], ANKLE); put(`toe${s}`, bone[`toe${s}`], BALL); }
    at[FOOTING.toeL].w = floor; return true;
  }
  if (walks) app.look.setWalker(group, footing);

  return { wear, step, set solid(v) { fade.value = v; inner.visible = v > 0; }, get still() { return still; }, get heading() { return heading; } };
}

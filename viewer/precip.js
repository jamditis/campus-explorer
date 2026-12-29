// What falls: rain and snow, each near and far, and splashes, each one instanced draw round the eye. The shader keeps
// every drop at its place in the world and leaves out those under a roof (weather-glsl.js, over look.js's height map).
import * as THREE from 'three';
import { FALL_VERT, FALL_FRAG, SPLASH_VERT, SPLASH_FRAG } from './weather-glsl.js';
import { RAIN, CURTAIN, SNOW, FLURRY, SPLASH, HEAVY, fallVelocity, shiftOf, random } from './weather-math.js';
import { fallAhead } from './shot-math.js';

export async function createPrecip(app) {
  const lite = app.world.profile === 'lite', r = random(5), map = app.look.weatherMap, lamps = app.look.lampLights;
  // What falls shines near a lamp: a flake is a white ball, so it gives back 0.3 of the lamp's candela over the square of its
  // distance (UNVERIFIED for rain). Read just before the draw: look.js moves the lights after the weather's turn in a frame.
  const lampAt = lamps.map(() => new THREE.Vector4()), lampRgb = lamps.map(() => new THREE.Color()); // shared by all that falls
  const readLamps = () => lamps.forEach((l, i) => { lampAt[i].set(...l.position.toArray(), 0.3 * l.intensity); lampRgb[i].copy(l.color); });
  function make(name, spec, count, vert, frag, defines = {}) {
    const g = new THREE.InstancedBufferGeometry().copy(new THREE.PlaneGeometry(1, 1));
    g.setAttribute('seed', new THREE.InstancedBufferAttribute(new Float32Array(count * 4).map(() => r()), 4)); g.instanceCount = count;
    const u = {
      wxCover: { value: map.texture }, wxBox: map.box,
      uBox: { value: new THREE.Vector3(...spec.box) }, uShift: { value: new THREE.Vector3() }, uAhead: { value: new THREE.Vector3() }, uVel: { value: new THREE.Vector3(0, -1, 0) },
      uSize: { value: new THREE.Vector4(spec.len ?? 0, spec.width ?? 0, 0.002, spec.px ?? 1) },
      uLamp: { value: lampAt }, uLampRgb: { value: lampRgb },
      uFall: { value: 0 }, uTime: { value: 0 }, uColor: { value: new THREE.Vector4(1, 1, 1, spec.alpha) },
    };
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name, uniforms: u, vertexShader: vert, fragmentShader: frag, defines: { ...defines, LAMPS: lamps.length }, transparent: true, depthWrite: false, side: THREE.DoubleSide }));
    m.name = name; m.frustumCulled = false; m.visible = false; m.renderOrder = 3; // transparent: so not in the height map, nor in High's normal pass (look.js)
    m.onBeforeRender = readLamps; app.scene.add(m); return { m, u, spec, was: false };
  }
  // a storm's rain is HEAVY times the rain's: the meshes hold that many, uFall is the share that falls
  const count = (p, k = 1) => Math.round((lite ? p.lite : p.n) * k);
  const rain = [RAIN, CURTAIN].map((p, i) => make(i ? 'wx_curtain' : 'wx_rain', p, count(p, HEAVY), FALL_VERT, FALL_FRAG));
  const snow = [SNOW, FLURRY].map((p, i) => make(i ? 'wx_flurry' : 'wx_snow', p, count(p), FALL_VERT, FALL_FRAG, { FLAKE: '' }));
  const splash = make('wx_splash', SPLASH, count(SPLASH, HEAVY), SPLASH_VERT, SPLASH_FRAG), all = [...rain, ...snow, splash];
  await app.look.warm(all.map(p => p.m)); // three small programs, compiled before the first drop is drawn
  return {
    /** Move everything on by `dt`. The lean changes on the way, so the way is summed up, not worked out from the clock. */
    advance(run, s, dt) { for (const [way, p] of [[run.rain, RAIN], [run.snow, SNOW]]) fallVelocity(p.speed, s.slant, run.way).forEach((v, i) => { way[i] += v * dt; }); },
    /** `w`: weather.js's live state; `share` 0 hides all; `run` holds the clock and, unless the clock is held, how far each has fallen. */
    update(w, share, run) {
      const s = w.s, c = app.camera, look = c.getWorldDirection(new THREE.Vector3()), lit = app.look.skyLight(), t = run.clock % 3600;
      const px = 2 * Math.tan(c.fov * Math.PI / 360) / Math.max(1, app.renderer.domElement.height);
      for (const p of all) {
        const white = snow.includes(p), part = white ? s.snow : s.rain / HEAVY, way = white ? run.snow : run.rain;
        p.m.visible = part * share > 0.005; if (!p.m.visible) continue;
        p.u.uFall.value = part * share; p.u.uTime.value = t;
        p.spec.color.forEach((v, i) => p.u.uColor.value.setComponent(i, v * lit));
        if (p === splash) continue; // they lie on the height map, wherever it has a top
        const v = fallVelocity(p.spec.speed, s.slant, w.way), box = p.spec.box, ahead = p.u.uAhead.value.copy(look).multiplyScalar(fallAhead(c.fov, box[0]));
        p.u.uShift.value.fromArray(shiftOf(way ?? v.map(a => a * run.clock), ahead.clone().add(c.position).toArray(), box)); p.u.uVel.value.fromArray(v); p.u.uSize.value.z = px;
      }
    },
    show(on) { for (const p of all) { if (!on) p.was = p.m.visible; p.m.visible = on && p.was; } },
  };
}

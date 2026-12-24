// The red obstruction lamps of a tall tower (the TV tower): they burn from sunset to sunrise and in thick weather, and
// the top and the middle ones flash (lamp-math.js flashing, flashAt). `beaconGlow` is what is drawn: one set of points in
// one draw call, no light of the scene. `createBeacons` is their clock: it asks for one frame for each step of a flash,
// and only while a lamp is on the screen.
import * as THREE from 'three';
import { flashAt, flashing, lampKind } from './lamp-math.js';

const { size: SIZE, rgb: RGB } = lampKind('lamp_beacon');
const LEAST = 0.012; // the smallest a lamp shows, as a share of half the view's height: such a lamp is seen for miles as a dot of light
const EDGE = 1.1; // the edge of the screen, 1, and what a glow reaches past it

/**
 * The glow of the red lamps, for look.js.
 * @param {{ scene: THREE.Scene, map: THREE.Texture, dress: (m: THREE.Material) => THREE.Material }} parts `map`: the round
 *   glow; `dress`: look.js throughWeather, which dims a light in haze and lets it swell in fog
 */
export function beaconGlow({ scene, map, dress }) {
  const beat = { value: 1 };
  // drawn over what is behind it, not added to it: added to a bright fog a red light would vanish
  const material = dress(new THREE.PointsMaterial({ map, size: 1, vertexColors: true, sizeAttenuation: true, transparent: true, opacity: 0, depthWrite: false, fog: false, toneMapped: false }));
  const weather = material.onBeforeCompile;
  material.onBeforeCompile = (sh, r) => {
    weather.call(material, sh, r);
    sh.uniforms.beaconBeat = beat;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float beat; uniform float beaconBeat; varying float vBeat;')
      .replace('#include <logdepthbuf_vertex>', `gl_PointSize = max( gl_PointSize, scale * ${LEAST} );\n\tvBeat = mix( 1.0, beaconBeat, beat );\n#include <logdepthbuf_vertex>`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vBeat;')
      .replace('#include <map_particle_fragment>', '#include <map_particle_fragment>\n\tdiffuseColor.a *= vBeat;');
  };
  material.customProgramCacheKey = () => 'beacons';
  const points = new THREE.Points(new THREE.BufferGeometry(), material); points.name = 'beacon_glow'; points.visible = false; scene.add(points);
  let count = 0, strength = 0, shown = true, moving = [];
  const _v = new THREE.Vector3(), see = () => { points.visible = shown && count > 0 && strength > 0.02; };
  return {
    /** Every lamp there is: [x, y, z] each. */
    set(places) {
      count = places.length; const beats = flashing(places); moving = places.filter((_, i) => beats[i]);
      const g = new THREE.BufferGeometry(), put = (name, list, n) => g.setAttribute(name, new THREE.Float32BufferAttribute(list, n));
      if (count) { put('position', places.flat(), 3); put('color', places.flatMap(() => RGB), 3); put('glowSize', places.map(() => SIZE), 1); put('beat', beats.map(Number), 1); g.computeBoundingSphere(); }
      points.geometry.dispose(); points.geometry = g; see();
    },
    /** How far they are on, 0 to 1 (lamp-math.js beaconsUp). */
    light(k) { strength = material.opacity = k; see(); },
    /** The light of the flashing ones, 0 to 1. True when that changed. */
    beat(v) { if (v === beat.value) return false; beat.value = v; return true; },
    /** Hide them for a picture (the minimap) and show them again. */
    show(on) { shown = on; see(); },
    get on() { return count > 0 && strength > 0.02; },
    get now() { return beat.value; },
    /** True when a flashing one is on the screen or its glow reaches in (it may stand behind a building). */
    inView(camera) { return moving.some(at => { _v.fromArray(at).applyMatrix4(camera.matrixWorldInverse); if (_v.z > SIZE) return false; _v.applyMatrix4(camera.projectionMatrix); return Math.abs(_v.x) < EDGE && Math.abs(_v.y) < EDGE; }); },
  };
}

const REST_S = 120, REST_LITE_S = 45; // a still view with nobody at it needs no frames: as the clouds (weather-math.js drawRate)

/** The clock of the flashing lamps. @param app the shared app object (docs/VIEWER.md) */
export function createBeacons(app) {
  const calm = matchMedia('(prefers-reduced-motion: reduce)'); let owed = false;
  /** Steady: reduced motion, a low battery, a still whose weather is held, or nobody there. */
  const rests = () => calm.matches || app.batteryLow
    || (app.sinceInput() > (app.world.profile === 'lite' ? REST_LITE_S : REST_S) && app.view.owner !== 'film' && app.view.owner !== 'tour');
  app.on('frame', ({ time }) => {
    const lamps = app.look.beacons; if (!lamps.on) { owed = false; return; }
    const t = rests() ? null : app.weather.clock(time);
    if (lamps.beat(t === null ? 1 : flashAt(t))) owed = true;
    if (owed && (!lamps.inView(app.camera) || app.redraw())) owed = false; // out of view: the move that brings them back draws them
  });
}

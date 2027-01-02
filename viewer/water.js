// Water: the reservoirs and lakes of the town and the campus's ponds and pools. A dark, smooth surface that mirrors the sky and the woods of its shore,
// with wind waves that run (water-math.js makes them: nothing to load), streaks where gusts touch it, and rings where rain falls. It moves
// with the sway clock, so it rests with reduced motion, and a still view is drawn again only for water near enough to see its waves (`rate`).
import * as THREE from 'three';
import { SURFACE } from './weather-math.js';
import { WOOD, WOODS, BARE_WOOD } from './weather-glsl.js';
import { CROWN_GREEN } from './farview-math.js';
import { N, REACH, TONE, LAYERS, GUST, layAt, slopeIn, waterRate } from './water-math.js';
import { aside } from './aside.js';

const TURN = 0.6; // radians the wind turns before the waves are laid along it again
const LOOK_MS = 1500; // how long an answer holds whether something stands before a pond
const num = v => v.toFixed(4);

/** `woods`: the uniforms of the map of the woods (ground-look.js canopy), which the shore's mirror image comes from. `redraw()`: a picture is wanted. */
export function createWater(woods, redraw = () => {}) {
  const u = { waMap: { value: null }, waLay: { value: LAYERS.map(l => new THREE.Vector4(...layAt(l, [1, 0], 0))) }, waGust: { value: new THREE.Vector4(...layAt(GUST, [1, 0], 0)) }, waSlope: { value: slopeIn(2) }, waTime: { value: 0 } };
  const places = new Map(); // root -> [{ box, asked, hid }]
  let way = null, gone = 0, last = null;

  /** The square of waves, asked for when the first water comes: level until it is made. */
  function picture() {
    const t = new THREE.DataTexture(Uint8Array.of(128, 128, 128, 255), 1, 1);
    aside('waves', {}).then(data => { t.dispose(); t.source = new THREE.Source({ data, width: N, height: N }); t.needsUpdate = true; redraw(); }, e => console.warn('water without waves', e));
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter;
    t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t;
  }

  const WAVES = `
          uniform sampler2D waMap; uniform vec4 waLay[${LAYERS.length}]; uniform vec4 waGust; uniform float waSlope, waTime;
          uniform sampler2D canopyMap; uniform vec4 canopyBox; uniform float canopyOn;
          varying vec3 vWaPos; varying vec3 vWaNrm;
          float waBlur = 0.0; vec3 waUp = vec3(0.0, 1.0, 0.0); // the slope that a pixel is too wide to show, and the surface as it is shown (world)
          vec2 waLayer(vec2 p, vec4 l, float side) { // the slope of one layer, turned back into the world
            vec2 s = (texture2D(waMap, vec2(dot(p, l.xy), dot(p, vec2(-l.y, l.x))) + l.zw).rg - 0.5) * ${num(2 * REACH)}, d = l.xy * side;
            return vec2(d.x * s.x - d.y * s.y, d.y * s.x + d.x * s.y);
          }
          float waDie(vec2 p) { p = fract(p * vec2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
          vec2 waRings(vec2 p) { // rain: in every cell a drop now and then, and its ring runs out and dies
            vec2 g = vec2(0.0);
            for (int i = 0; i < 2; i++) {
              vec2 q = p * (i == 0 ? 2.1 : 3.3) + float(i) * 17.3, cell = floor(q); float t = waTime * 1.7 + waDie(cell + 3.1) * 9.0, n = floor(t), age = t - n;
              vec2 d = fract(q) - 0.5 - 0.3 * (vec2(waDie(cell + n * 7.7), waDie(cell - n * 5.3)) - 0.5); float r = length(d), x = (r - 0.36 * age) * 26.0;
              g += d / max(r, 0.01) * sin(x * 2.0) * exp(-x * x) * (1.0 - age);
            }
            return g;
          }`;
  /** Make `m` a water surface. Its colour is set here, not taken from the export. */
  function dress(m) {
    if (m.userData.tp) return;
    u.waMap.value ??= picture();
    m.userData.tp = 'water'; m.map = null; m.color.setRGB(...TONE); m.roughness = 0.06; m.metalness = 0;
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, u, { canopyMap: woods.canopyMap, canopyBox: woods.canopyBox, canopyOn: woods.canopyOn, wxWoods: WOODS, wxMat: { value: new THREE.Vector4(...SURFACE.water) } });
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vWaPos; varying vec3 vWaNrm;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          vWaPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
          vWaNrm = normalize(mat3(modelMatrix) * objectNormal);`);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>${WAVES}`)
        .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>${WOOD}`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
          if (normalize(vWaNrm).y > 0.9) { // the level surface; the rim along the footprint keeps its normal
            vec2 p = vWaPos.xz; float wide = max(length(dFdx(p)), length(dFdy(p)));
            // gusts: streaks of rougher water beside smooth ones, two sizes of the same soft patches
            float gust = 0.6 * texture2D(waMap, vec2(dot(p, waGust.xy), dot(p, vec2(-waGust.y, waGust.x))) + waGust.zw).b + 0.4 * texture2D(waMap, vec2(dot(p, waGust.xy), dot(p, vec2(-waGust.y, waGust.x))) * 3.7 + waGust.zw * 2.0).b;
            float rms = waSlope * mix(0.45, 1.45, smoothstep(0.36, 0.64, gust));
            vec2 g = vec2(0.0);
            ${LAYERS.map((l, i) => `g += ${num(l.share)} * waLayer(p, waLay[${i}], ${num(l.side)});`).join('\n            ')}
            g *= rms;
            float rain = smoothstep(0.9, 1.0, wxGround.x); // it falls, or stopped less than 9 s ago
            if (rain > 0.0 && wide < 0.12) g += waRings(p) * 0.3 * rain * (1.0 - smoothstep(0.03, 0.12, wide));
            waUp = normalize(vec3(-g.x, 1.0, -g.y));
            // what the far pixels average away does not leave a mirror: it is roughness (the slope's variance is half of alpha squared)
            float lost = clamp(log2(max(wide, 0.001) / 0.05) / 8.0, 0.0, 1.0);
            waBlur = rms * sqrt(lost);
            roughnessFactor = pow(2.0 * waBlur * waBlur + 0.00002 + 0.0012 * rain, 0.25);
          }`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
          if (waUp.y < 1.0) normal = normalize(mat3(viewMatrix) * waUp);`)
        .replace('#include <lights_fragment_maps>', `material.roughness = min(material.roughness, 0.3); // the glitter of the sun is as wide as the slopes, the sky's image stays an image
          // the lower the eye, the more it sees only the slopes that lean to it: they mirror the sky higher up, where it is darker and bluer than at the
          // horizon. And no wave mirrors what lies under the water: such a ray meets the next wave and goes up from there
          vec3 waEye = normalize(cameraPosition - vWaPos), waRay = vec3(0.0); float waFar = max(length(waEye.xz), 0.001);
          if (vWaNrm.y > 0.9) {
            waRay = reflect(-waEye, normalize(waUp + vec3(waEye.x, 0.0, waEye.z) / waFar * waBlur * waBlur / (max(waEye.y, 0.0) / waFar + 0.8 * waBlur + 0.0001)));
            waRay.y = abs(waRay.y); geometryNormal = normalize(mat3(viewMatrix) * normalize(waRay + waEye));
          }
          #include <lights_fragment_maps>
          #ifdef RE_IndirectSpecular
            // three.js r170 drives scene.environment by scene.environmentIntensity (0.34 here), not by the
            // material: give water its sky reflection back
            radiance *= 0.765 * wxGround.z; // 0.765 of the sky in every weather: 2.25 at an environmentIntensity of 0.34
            if (canopyOn > 0.0 && waRay.y > 0.0) {
              // the woods of the shore stand on their heads in it: does the mirrored ray pass under the crowns that the map of the woods has there?
              float run = max(length(waRay.xz), 0.001), rise = waRay.y / run, hid = 0.0;
              for (int i = 0; i < 4; i++) {
                float d = i == 0 ? 14.0 : i == 1 ? 40.0 : i == 2 ? 105.0 : 260.0; vec2 at = (vWaPos.xz + waRay.xz / run * d - canopyBox.xy) / canopyBox.zw;
                hid = max(hid, smoothstep(-0.05 - waBlur, 0.13 + 2.0 * waBlur, 15.0 * smoothstep(0.15, 0.7, texture2D(canopyMap, at).r) / d - rise));
              }
              if (hid > 0.0) {
                vec4 wood = wxCrown(vec3(${CROWN_GREEN[0].map(num).join(', ')}), 0.35, 0.0); vec3 lit = iblIrradiance * 2.25;
                #if NUM_DIR_LIGHTS > 0
                  lit += directionalLights[0].color * 0.5;
                #endif
                radiance = mix(radiance, mix(wood.rgb, vec3(${BARE_WOOD.map(num).join(', ')}), wood.a) * lit * RECIPROCAL_PI, mix(0.85, 0.5, wood.a) * hid); // the sky shows through bare crowns
              }
            }
          #endif`);
    };
    m.customProgramCacheKey = () => 'water';
    m.needsUpdate = true;
  }

  /** Remember where the water mesh `o` of the tile `root` lies. */
  function add(root, o) { const l = places.get(root) ?? []; if (!l.some(p => p.o === o)) l.push({ o, box: new THREE.Box3().setFromObject(o), asked: -Infinity, hid: false }); places.set(root, l); }
  /** The clock (seconds) and the wind { speed, way } of the moment. */
  function flow(t, { speed, way: to }) {
    gone += last === null ? 0 : Math.min(1, Math.max(0, t - last)); last = t; u.waTime.value = gone % 3600; u.waSlope.value = slopeIn(speed);
    if (!way || Math.abs(Math.atan2(way[0] * to[1] - way[1] * to[0], way[0] * to[0] + way[1] * to[1])) > TURN) way = [...to];
    LAYERS.forEach((l, i) => u.waLay.value[i].set(...layAt(l, way, gone))); u.waGust.value.set(...layAt(GUST, way, gone));
  }
  const seen = new THREE.Frustum(), seeing = new THREE.Matrix4(), near = new THREE.Vector3(), mid = new THREE.Vector3();
  const shown = o => { for (; o; o = o.parent) if (!o.visible) return false; return true; }; // a tile in memory is hidden while a detail level stands for it
  /** Pictures a second that a still view of `camera`, `height` pixels high, needs for the water in it. `blocked(from, to)`: whether something solid stands between two points. */
  function rate(camera, height, lite, blocked = () => false, now = performance.now()) {
    if (!places.size) return 0; let most = 0; const k = height * camera.projectionMatrix.elements[5] / 2;
    seen.setFromProjectionMatrix(seeing.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    for (const [root, list] of places) if (shown(root)) for (const p of list) {
      const fps = waterRate(k / Math.max(0.1, p.box.clampPoint(camera.position, near).distanceTo(camera.position)), lite); if (fps <= most || !seen.intersectsBox(p.box)) continue;
      if (now - p.asked > LOOK_MS) { p.asked = now; p.hid = blocked(camera.position, near.clone()) && blocked(camera.position, p.box.getCenter(mid).clone()); } if (!p.hid) most = fps;
    }
    return most;
  }
  return { dress, add, flow, rate, forget(root) { places.delete(root); }, get count() { let n = 0; for (const l of places.values()) n += l.length; return n; }, uniforms: u };
}

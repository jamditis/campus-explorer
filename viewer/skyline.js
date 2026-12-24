// New York on the horizon and the plain before it: models/main/skyline.glb and plain.glb (tools/skyline/) as the viewer
// draws them. One draw for each file's walls, one more after dark for its lamps and, for the plain, one for the walls
// that hide them (coverOf). The faces are stored far to near and drawn in that order without writing depth: 20 km away
// the depth buffer has steps of 170 m in walk mode and cannot tell one tower from the next. They still stand behind the
// ridge, the houses and the trees, which are drawn before them. Day, night, hour and weather change uniform values
// only, never a define. Colours and kinds come in vertex attributes; the sun, the sky's light, snow, cloud and haze
// reach the towers as they reach every other surface.
import * as THREE from 'three';
import { TOWERS, LAMPS, WINDOWS, windowPixels, rowPixels, litAt, sunUp, smooth, gather, covers } from './skyline-math.js';
import * as SK from './skyline-glsl.js';
import { WOOD } from './weather-glsl.js';

/** `through`: the weather's uniforms the lamps read as well (look.js): hazeShape, wxFog, and the season of the woods (wxWoods). `layer`: weather-glsl.js LAYER. */
export function createSkyline(renderer, { through, layer }) {
  const U = {
    skNight: { value: new THREE.Vector4(0, 1, 1, 1) }, skSun: { value: new THREE.Vector3(0, 1, 0) }, skMirror: { value: new THREE.Color(0, 0, 0) },
    skTall: { value: 1080 }, skGather: { value: 1 }, skWindows: { value: null }, skRows: { value: null }, skClock: { value: 0 }, skDot: { value: 1 },
  };
  const { skNight, skSun, skMirror, skTall, skGather, skWindows, skRows, skClock, skDot } = U;
  const lamps = [], walls = [];
  let city = 0;

  function picture(data, wide, high, wrap) {
    const t = new THREE.DataTexture(data, wide, high);
    t.wrapS = THREE.RepeatWrapping; t.wrapT = wrap; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter;
    t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true;
    return t;
  }
  const windows = () => picture(windowPixels().data, WINDOWS.px, WINDOWS.px, THREE.RepeatWrapping);
  const rows = () => { const { data, wide, high } = rowPixels(); return picture(data, wide, high, THREE.ClampToEdgeWrapping); };
  const wall = new THREE.MeshStandardMaterial({ name: TOWERS, flatShading: true, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: 0, polygonOffsetUnits: -2 });
  wall.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, { skNight, skSun, skMirror, skTall, skGather, skWindows, skRows, wxWoods: through.wxWoods });
    const put = (text, at, what, before = false) => {
      if (!text.includes(at)) throw new Error(`skyline: three.js changed, no place for ${at}`);
      return text.replace(at, () => (before ? what + '\n' + at : at + what));
    };
    sh.vertexShader = put(put(sh.vertexShader, '#include <common>', SK.VERTEX_PARS), '#include <begin_vertex>', SK.VERTEX_MAIN);
    let f = sh.fragmentShader;
    f = put(f, '#include <fog_pars_fragment>', SK.FRAGMENT_PARS + SK.LAMP_PARS);
    f = put(f, '#include <lights_physical_pars_fragment>', WOOD); // after wxGround
    f = put(f, '#include <color_fragment>', SK.COLOUR);
    f = put(f, '#include <roughnessmap_fragment>', SK.ROUGHNESS);
    f = put(f, '#include <normal_fragment_maps>', SK.NORMAL);
    f = put(f, '#include <lights_physical_fragment>', SK.LIGHTS);
    f = put(f, '#include <lights_fragment_end>', SK.LIGHTS_END);
    sh.fragmentShader = f.replace('#include <fog_fragment>', () => SK.towerFog(THREE.ShaderChunk.fog_fragment) + SK.LAMPS_ON);
  };
  wall.customProgramCacheKey = () => 'skyline';
  const lamp = new THREE.ShaderMaterial({
    name: LAMPS, uniforms: { skNight, skClock, skDot, ...through }, vertexShader: SK.LAMP_VERTEX.replace('{layer}', () => layer), fragmentShader: SK.LAMP_FRAGMENT,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false,
  });
  // after dark the nearest walls write their depth, and nothing else, once all are drawn: the lamps behind stay behind
  const cover = new THREE.MeshBasicMaterial({ name: 'BD_skyline_cover', colorWrite: false, transparent: true, fog: false, toneMapped: false });
  const _p = new THREE.Vector3(), CITY = new THREE.Vector3(0.79, 0, 0.61); // the middle of its red lights: they stand between the bearings 75 and 180 degrees
  function coverOf(o) {
    o.updateWorldMatrix(true, false);
    const { position, _life } = o.geometry.attributes, away = i => { _p.fromBufferAttribute(position, i).applyMatrix4(o.matrixWorld); return Math.hypot(_p.x, _p.z); };
    const index = covers(o.geometry.index.array, away, i => Math.round(_life.getX(i) * 255));
    if (!index.length) return null;
    const g = new THREE.BufferGeometry(); g.setAttribute('position', position); g.setIndex(index);
    const m = new THREE.Mesh(g, cover); m.name = 'BD_plain_cover'; m.userData.filler = true;
    m.position.copy(o.position); m.quaternion.copy(o.quaternion); m.scale.copy(o.scale);
    return m;
  }

  return {
    /** Prepare the file as it comes in: its own materials, its place in the order of drawing, no part in collision or shadow. */
    dress(root) {
      const near = root.name === 'plain' ? 0.05 : 0; // the plain and its lamps are drawn over the skyline and its lamps
      const over = [];
      root.traverse(o => {
        if (!o.isMesh && !o.isPoints) return;
        o.userData.filler = true; o.castShadow = o.receiveShadow = false;
        if (o.isPoints) {
          lamps.push(o); o.material = lamp; o.renderOrder = near - 0.47; o.visible = city > 0.02;
          o.onBeforeRender = () => { skDot.value = renderer.getPixelRatio(); };
          return;
        }
        const hides = near && coverOf(o);
        if (hides) over.push([o.parent, hides]);
        walls.push(o); o.material = wall; o.renderOrder = near - 0.5; // after the sky, the stars and the moon; before glass, rain and labels
        skWindows.value ??= windows(); skRows.value ??= rows();
        o.onBeforeRender = (_, scene, camera) => {
          const target = renderer.getRenderTarget();
          skTall.value = target ? target.height : renderer.domElement.height;
          skGather.value = gather(camera.projectionMatrix.elements[5]);
        };
      });
      for (const [parent, m] of over) { m.renderOrder = near - 0.48; m.visible = city > 0.02; lamps.push(m); parent.add(m); }
    },
    /**
     * The light on them: `sun` toward the sun, `el` its height in degrees, `color` its colour, `clear` how much of it the
     * weather lets through (0 to 1), `city` how far the lamps are on (0 to 1), `hour` the local time.
     */
    light({ sun, el, color, clear, city: k, hour }) {
      city = k; skSun.value.copy(sun);
      skMirror.value.copy(color).multiplyScalar(7 * clear * sunUp(el) * (1 - 0.6 * smooth(6, 30, el)));
      skNight.value.set(k, ...litAt(hour));
      for (const o of lamps) o.visible = k > 0.02;
    },
    /** Seconds on the sway's clock: the red lights pulse with it. */
    setClock(t) { skClock.value = t % 3600; },
    /** Whether red lights that pulse can be in the picture of `camera`: it is dark, and the view, up to 100 degrees wide, is not turned away from all of them. */
    pulses(camera) { return city > 0.02 && camera.getWorldDirection(_p).dot(CITY) > -0.25; },
    /** For a picture without sky and haze (the minimap): out of it, and back. */
    show(on) { for (const o of walls) o.visible = on; for (const o of lamps) o.visible = on && city > 0.02; },
    material: wall, uniforms: U,
  };
}

// The campus's flags in the wind. A tile brings each flag as a still shape, one mesh for each colour; here all flags of the tile become one mesh whose points the
// vertex shader lays for the wind of the moment (flags-math.js): limp in still air, straight out and beating in a storm. Nothing runs for a point on the page's side.
import * as THREE from 'three';
import { readFlags, polesIn, airOf, flagRate, FLAG_GLSL } from './flags-math.js';

const CLOTH = /^SW_coat_flag_(?!ball)/, POLE = /^SW_metal_flagpole/;
const LOOK_MS = 1500; // how long an answer holds whether something stands before a flag

export function createFlags() {
  const sets = new Map(); // root -> { mesh, flags }
  const wave = { way: { value: new THREE.Vector4(1, 0, 1, 0) }, air: { value: new THREE.Vector3() } }, steady = { way: { value: new THREE.Vector4(1, 0, 1, 0) }, air: { value: new THREE.Vector3() } };
  /** The cloth's shader on material `m`, moved by `u`. */
  function sewn(m, u) {
    const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
    m.onBeforeCompile = (sh, r) => {
      base.call(m, sh, r); sh.uniforms.flWay = u.way; sh.uniforms.flAir = u.air;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>${FLAG_GLSL}`)
        .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n  objectNormal = flFace();').replace('#include <begin_vertex>', '#include <begin_vertex>\n  transformed += flLay();');
    };
    m.customProgramCacheKey = () => key + '_flag'; m.userData.sway = true; return m; // sway: it moves, so nothing joins it with what stands still (parts.js, texshare.js)
  }
  const cloth = sewn(new THREE.MeshStandardMaterial({ name: 'flag_cloth', roughness: 0.85, metalness: 0, vertexColors: true }), wave);
  const shade = sewn(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), steady); // the shadow map is drawn only when something changes: a flag's shadow has the pose of the steady wind

  /** Take the flags of a tile out of its meshes and put the one that waves in their place. What is not laid as the build lays a flag stays as it is. */
  function dress(root) {
    const parts = [], metal = [], v = new THREE.Vector3(); root.updateMatrixWorld(true);
    const points = (o, name) => { const a = o.geometry.attributes[name], turn = name === 'normal' && new THREE.Matrix3().getNormalMatrix(o.matrixWorld), out = [];
      for (let i = 0; i < a.count; i++) { v.fromBufferAttribute(a, i); if (turn) v.applyMatrix3(turn); else v.applyMatrix4(o.matrixWorld); out.push(v.x, v.y, v.z); } return out; };
    root.traverse(o => { if (!o.isMesh || o.isInstancedMesh || !o.geometry.index) return; if (CLOTH.test(o.material.name)) parts.push(o); else if (POLE.test(o.material.name)) metal.push(...points(o, 'position')); });
    if (!parts.length || !metal.length) return;
    const xyz = parts.flatMap(o => points(o, 'position')), got = readFlags(polesIn(metal), xyz, parts.flatMap(o => points(o, 'normal'))); if (!got) return;
    const at = new Float32Array(xyz.length), colour = new Float32Array(xyz.length), index = [], flags = got.flags.filter(Boolean), box = new THREE.Box3(); let n = 0;
    for (const o of parts) { const { index: ix, attributes: { position: { count } } } = o.geometry, c = o.material.color.toArray();
      for (let i = 0; i < ix.count; i++) index.push(n + ix.getX(i)); for (let i = 0; i < count; i++, n++) { const g = got.flags[got.of[n]]; at.set([g.x, g.top, g.z], 3 * n); colour.set(c, 3 * n); } }
    for (const { x, top, z, length: l } of flags) for (const y of [top + 0.1, top - 1.7 * l]) for (const d of [-1.1 * l, 1.1 * l]) box.expandByPoint(v.set(x + d, y, z + d));
    const g = new THREE.BufferGeometry(); g.setIndex(index); for (const [name, a, size] of [['position', at, 3], ['color', colour, 3], ['cloth', got.cloth, 4]]) g.setAttribute(name, new THREE.BufferAttribute(a, size));
    g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(xyz.length), 3, true)); g.boundingBox = box; g.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
    const mesh = new THREE.Mesh(g, cloth); mesh.name = 'flags'; mesh.customDepthMaterial = shade; mesh.userData.waves = true; mesh.matrixAutoUpdate = false; mesh.matrix.copy(root.matrixWorld).invert();
    for (const o of parts) { o.removeFromParent(); o.geometry.dispose(); }
    root.add(mesh); mesh.updateMatrixWorld(true); sets.set(root, { mesh, flags: flags.map(f => ({ ...f, at: new THREE.Vector3(f.x, f.top - 0.3 * f.length, f.z), hid: false, asked: -Infinity })) });
  }

  const shaded = new THREE.Vector4(); // the steady wind that the shadow map in hand was drawn in
  const shown = o => { for (; o; o = o.parent) if (!o.visible) return false; return true; }; // a tile in memory is hidden while a detail level stands for it
  /** The wind of the moment (weather.js wind) moves the cloth; `still`: only the steady wind lays it, and it does not beat. True when the shadows want a new map. */
  function blow({ speed, way: [x, z], gone, steady: { speed: mean, way: [mx, mz] } }, still = false) {
    const lay = (u, sp, wx, wz, m) => { const a = airOf(sp, m); u.way.value.set(wx, wz, a.out, a.down); u.air.value.set(a.gone, a.high, a.turns); };
    lay(steady, mean, mx, mz, 0); if (still) lay(wave, mean, mx, mz, 0); else lay(wave, speed, x, z, gone);
    if (sets.size && shaded.clone().sub(steady.way.value).length() <= 0.1) return false; // small steps add up to a turn
    shaded.copy(steady.way.value); return sets.size > 0;
  }
  const seen = new THREE.Frustum(), seeing = new THREE.Matrix4(), ball = new THREE.Sphere();
  /** Pictures a second that a still view of `camera`, `height` pixels high, needs for the flags in it. `blocked(from, to)`: whether something solid stands between two points. */
  function rate(camera, height, lite, blocked = () => false, now = performance.now()) {
    if (!sets.size) return 0; let most = 0; const k = height * camera.projectionMatrix.elements[5] / 2, eye = camera.matrixWorld.elements;
    seen.setFromProjectionMatrix(seeing.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    for (const { mesh, flags } of sets.values()) if (shown(mesh)) for (const f of flags) {
      const fps = flagRate(k * f.length / Math.max(0.1, Math.hypot(eye[12] - f.x, eye[13] - f.top, eye[14] - f.z)), lite); if (fps <= most) continue;
      ball.center.copy(f.at); ball.radius = f.length; if (!seen.intersectsSphere(ball)) continue;
      if (now - f.asked > LOOK_MS) { f.asked = now; f.hid = blocked(camera.position, f.at); } if (!f.hid) most = fps;
    }
    return most;
  }
  return { dress, blow, rate, forget(root) { const s = sets.get(root); if (s) { s.mesh.geometry.dispose(); sets.delete(root); } }, get count() { let n = 0; for (const s of sets.values()) n += s.flags.length; return n; } };
}

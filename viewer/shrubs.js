// The shrubs and hedges that the tiles bring, near the eye. A bush is a body with thousands of cards on it, each a few centimetres large. The picture on a card
// was a whole sheet of leaves, so a bush looked like moss on a stone. Here a card is one leaf, or a twig of needles, and the body wears leaves of the same
// size and green, so that nobody sees the stone. Shaders alone: no picture and no point more. Where a leaf is smaller than a pixel all is as it was.
import * as THREE from 'three';
import { shrubPart, ownGreen } from './cat.js';
import { leafGreen } from './farview-math.js';
import { SURFACE } from './weather-math.js';
import { cellDiceGLSL } from './noise-math.js';

const LEAF = 0.022; // half the length of a leaf on a body, about, m (UNVERIFIED: box has 0.02, azalea 0.04 in all)
const WINTER = 'diffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722))) * vec3(0.62, 0.66, 0.70), 0.7 * wxGround.y);'; // beside snow a green is dark and grey, as the needles' (leaves.js)
const NUMBER = 'fract(sin(dot(at, vec3(12.9898, 78.233, 37.719))) * 43758.5453)';

/** The leaves of a shrub: the shape of one on its card, and its light and dark as a grey that look.js leafLight, which has been here before, turns green. */
export function shrubLeaf(m) {
  const twig = shrubPart(m.name) === 'twig', base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
  m.onBeforeCompile = (sh, r) => {
    base.call(m, sh, r); sh.uniforms.wxMat = { value: new THREE.Vector4(...SURFACE.needle) }; // box and yew keep their leaves, and the snow on them
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vShUv; flat varying float vShN;').replace('#include <begin_vertex>', `#include <begin_vertex>
      vShUv = uv; vec3 at = modelMatrix[3].xyz;
      #ifdef USE_INSTANCING
        at = instanceMatrix[3].xyz;
      #endif
      vShN = ${NUMBER}; // a number of its own`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vShUv; flat varying float vShN;').replace('#include <alphamap_fragment>', `
      {
        vec2 p = vShUv * 2.0 - 1.0, g = 2.0 * fwidth(vShUv); float small = smoothstep(0.25, 0.7, max(g.x, g.y)), s = abs(p.x);
        ${twig ? `float row = 4.5 * (p.y - 0.45 * s); // needles to both sides of the twig, leaning to its tip
        float a = max(clamp(0.5 + (0.27 - abs(fract(row) - 0.5)) / max(fwidth(row), 1e-3), 0.0, 1.0) * step(s, 0.95 - 0.25 * p.y), clamp(0.5 + (0.08 - s) / max(g.x, 1e-3), 0.0, 1.0)), rib = 0.0;`
      : `float a = clamp(0.5 + (0.5 * (1.0 - p.y * p.y) * (1.0 - 0.28 * p.y) - s) / max(g.x, 1e-3), 0.0, 1.0), rib = 1.0 - smoothstep(0.0, 0.12, s); // an egg with its tip up, and the light vein in it`}
        diffuseColor = vec4(vec3(0.18 * mix((0.62 + 0.7 * vShN) * (1.0 + 0.3 * rib), 0.97, small)), max(a, small)); // a card of a few pixels is all leaf
      }`).replace('#include <roughnessmap_fragment>', `
      ${WINTER}
      #include <roughnessmap_fragment>`).replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n      wxUp = 0.62 + 0.3 * vShN;');
  };
  m.customProgramCacheKey = () => `${key}_shrub${twig ? 'T' : ''}`; m.needsUpdate = true;
  return m;
}

/** The body under them, or a bush or hedge that has none: leaves lying every way on it, one over the other and dark between them, in masses of a hand's width and more. The edge of a round one is made of leaves too. */
export function shrubBody(m) {
  const round = shrubPart(m.name) === 'body', own = new THREE.Color(...leafGreen(0.18)); if (ownGreen(m.name)) own.set(`#${ownGreen(m.name)}`); m.color.setRGB(1, 1, 1); m.roughness = 0.9; const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
  m.onBeforeCompile = (sh, r) => {
    base.call(m, sh, r); sh.uniforms.wxMat = { value: new THREE.Vector4(...SURFACE.needle) }; sh.uniforms.shOwn = { value: own };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vShP, vShNrm;').replace('#include <begin_vertex>', `#include <begin_vertex>
      mat4 shM = modelMatrix;
      #ifdef USE_INSTANCING
        shM = modelMatrix * instanceMatrix;
      #endif
      vShP = (shM * vec4(transformed, 1.0)).xyz; vShNrm = mat3(shM) * (objectNormal / vec3(dot(shM[0].xyz, shM[0].xyz), dot(shM[1].xyz, shM[1].xyz), dot(shM[2].xyz, shM[2].xyz)));`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vShP, vShNrm; uniform vec3 shOwn; vec3 shLean = vec3(0.0);
      /** The leaf on top at p (in leaves): the way it leans, a number of its own, and whether one lies there. */
      vec4 shLeaf(vec2 p) {
        vec2 here = floor(p); float top = 0.0; vec4 best = vec4(0.0);
        for (int i = 0; i < 9; i ++) {
          vec2 at = here + vec2(i % 3, i / 3) - 1.0; vec4 h = fract(at.xyxy * vec4(0.1031, 0.1030, 0.0973, 0.1099)); h += dot(h, h.wzxy + 33.33); h = fract((h.xxyz + h.yzzw) * h.zywx);
          vec2 d = p - at - h.xy, way = vec2(cos(6.2832 * h.z), sin(6.2832 * h.z)), side = vec2(-way.y, way.x); d = vec2(dot(d, way), dot(d, side));
          if (h.w > top && d.x * d.x * 1.4 + d.y * d.y * 5.6 < 1.0) { top = h.w; best = vec4(0.5 * way * (fract(7.7 * h.w) - 0.3) + 1.1 * side * d.y, fract(17.3 * h.w), 1.0); }
        }
        return best;
      }
      ${cellDiceGLSL('shNumber')}
      /** The masses that the leaves stand in, at p: how far out it is (0 to 1), and its slope. A mass smaller than a pixel (px) is its mean. */
      vec3 shMass(vec2 p, float px) {
        vec3 sum = vec3(0.5, 0.0, 0.0); float a = 0.6, f = 0.09;
        for (int i = 0; i < 2; i ++, a *= 0.667, f *= 2.9) {
          vec2 c = floor(p * f), t = p * f - c, w = t * t * (3.0 - 2.0 * t), dw = 6.0 * t * (1.0 - t);
          float A = shNumber(c), B = shNumber(c + vec2(1.0, 0.0)), C = shNumber(c + vec2(0.0, 1.0)), D = shNumber(c + 1.0);
          sum += a * (1.0 - smoothstep(0.3, 1.0, px * f)) * vec3(mix(mix(A, B, w.x), mix(C, D, w.x), w.y) - 0.5, f * dw * vec2(mix(B - A, D - C, w.y), mix(C - A, D - B, w.x)));
        }
        return sum;
      }`).replace('#include <color_fragment>', `
      {
        vec3 q = mod(vShP, 64.0) / ${LEAF.toFixed(3)}, w = abs(normalize(vShNrm)); float px = length(fwidth(vShP)) / ${LEAF.toFixed(3)}, near = 1.0 - smoothstep(0.35, 1.0, px); vec4 leaf = vec4(0.0);
        bool top = w.y > max(w.x, w.z), east = w.x > w.z; vec2 on = top ? q.xz : east ? q.zy : q.xy; if (near > 0.0) leaf = shLeaf(on);
${round ? `        if (leaf.z * leaf.w < near * (1.0 - 3.0 * abs(dot(normalize(vShNrm), normalize(cameraPosition - vShP))))) discard; // the nearer its edge, the fewer leaves: no corners against the sky
` : ''}        vec3 mass = shMass(on, px); vec2 lean = near * leaf.xy - 3.0 * mass.yz;
        shLean = top ? vec3(lean.x, 0.0, lean.y) : east ? vec3(0.0, lean.y, lean.x) : vec3(lean, 0.0);
        diffuseColor.rgb = shOwn * mix(0.76, leaf.w > 0.5 ? 0.62 + 0.55 * leaf.z : 0.3, near) * (0.5 + mass.x);
        ${WINTER}
      }`).replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      normal = normalize(normal + mat3(viewMatrix) * shLean);`).replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
      reflectedLight.directSpecular *= 0.1; reflectedLight.indirectSpecular *= 0.3; // as the leaves on it`);
  };
  m.customProgramCacheKey = () => `${key}_shrub${round ? 'Body' : 'Hedge'}`; m.needsUpdate = true;
  return m;
}

/** A body comes with a normal to each face: one to each place, so that it is round. */
export function roundOff(geo) {
  if (geo.userData.round) return geo; geo.userData.round = true;
  const p = geo.attributes.position, n = geo.attributes.normal, at = new Map(), of = new Int32Array(p.count), sum = [];
  for (let i = 0; i < p.count; i++) { const k = `${p.getX(i).toFixed(4)},${p.getY(i).toFixed(4)},${p.getZ(i).toFixed(4)}`; let j = at.get(k); if (j === undefined) { at.set(k, j = sum.length / 3); sum.push(0, 0, 0); } of[i] = j; sum[j * 3] += n.getX(i); sum[j * 3 + 1] += n.getY(i); sum[j * 3 + 2] += n.getZ(i); }
  const out = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { const j = of[i] * 3, l = Math.hypot(sum[j], sum[j + 1], sum[j + 2]) || 1; for (let k = 0; k < 3; k++) out[i * 3 + k] = sum[j + k] / l; }
  geo.setAttribute('normal', new THREE.BufferAttribute(out, 3)); return geo;
}

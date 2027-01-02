// The page that bake.mjs opens: pictures of the grown trees for their cards (viewer/treecards.js), taken of the same meshes with the same
// materials that the campus draws, in their middle version, as they are where a tree goes over to its card. Each texel is the mean of SIDE x SIDE points.
// It measures, and draws nothing that anyone sees: `window.bakeCards()` gives the list of the pictures and the numbers of their texels,
// `window.bakeBare()` those of a tree without leaves.
import * as THREE from 'three';
import { createLook } from '../../look.js';
import { habitOf, whole, grow, mesh } from '../../viewer/tree-grow-math.js';
import { leavesOf, cards, REACH, SPAN, FEW, GROWN, LATES } from '../../viewer/crown-math.js';
import { leafAtlas } from '../../viewer/leaf-math.js';
import { leafTexture, leafGeometry, leafMaterial, leafDepth, LEAF_FAR } from '../../viewer/leaves.js';
import { woodMaterial, woodDepth, geometryOf, LIMB } from '../../viewer/growntrees.js';
import { cardMaterial, cardGeometry, TARGET, TONE } from '../../viewer/treecards.js';
import { JULY, leafColour, sheds, viewsOf, TREE_AZ, TREE_EL, TREE_FRAME } from '../../viewer/treecards-math.js';

document.head.append(Object.assign(document.createElement('base'), { href: '/' })); // the viewer's code asks for its files from the site's root
const SIDE = 4, F = TREE_FRAME, VIEWS = viewsOf(), COLS = VIEWS.length, W = COLS * F, H = 14, AWAY = 40 * H; // a tree of 14 m, seen from 560 m with a long lens
const SUNS = [20, 110, 200, 290].map(az => ({ az, el: 45 })); // the light that a picture leaves out is measured under these
const renderer = new THREE.WebGLRenderer({ antialias: false }), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(), look = createLook(renderer, scene, camera);
/** Low: no shadow map, a crown shades itself by how open it is. Medium: with one. */
function level(name) { look.applyQuality(name); scene.fog = null; scene.background = null; for (const o of scene.children) if (!o.isLight) o.visible = false; }
level('low');
LEAF_FAR.value.set(-2, -1);

// ---- the meshes, and what they are at each point ----
const mode = { value: 0 }; // 0: in the light; 1: is it wood, how open it is there, its tone; 2: the way it is open; 3: the colour of the wood; 4: when its tuft turns, and the share that is leaves
/** Let a material say `one`, `two`, `three`, `four` in place of its light, by `mode`. */
function telling(m, one, two, three, four) {
  const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
  m.onBeforeCompile = (sh, r) => {
    base.call(m, sh, r); sh.uniforms.bakeMode = mode; if (!sh.fragmentShader.includes('#include <dithering_fragment>')) throw new Error('no end to hook on');
    sh.fragmentShader = 'uniform int bakeMode;\n' + sh.fragmentShader.replace('#include <dithering_fragment>', `#include <dithering_fragment>\n  gl_FragColor.a = 1.0; if (bakeMode == 1) gl_FragColor.rgb = ${one}; if (bakeMode == 2) gl_FragColor.rgb = ${two}; if (bakeMode == 3) gl_FragColor.rgb = ${three}; if (bakeMode == 4) gl_FragColor.rgb = ${four};`);
    if (sh.vertexShader.includes('float leafTag =')) { sh.vertexShader = 'flat varying float bakeLate;\n' + sh.vertexShader.replace(/(float leafTag = [^;]*;)/, `$1 bakeLate = floor(leafTag / 8.0) / ${(LATES - 1).toFixed(1)};`); sh.fragmentShader = 'flat varying float bakeLate;\n' + sh.fragmentShader; }
  };
  m.customProgramCacheKey = () => key + '_bake'; m.alphaToCoverage = false; m.blending = THREE.NoBlending; return m;
}
const vec = a => `vec3(${a.map(v => v.toFixed(5)).join(', ')})`, TWIG = '(1.0 - smoothstep(0.05, 0.12, leafT.b))';
const map = leafTexture(whole(leafAtlas())), shade = [woodDepth(), leafDepth(map)];
const leaf = telling(leafMaterial(map), `vec3(${TWIG}, vLeafOpen.w, leafT.b * 2.0 * (0.8 + 0.4 * vLeafTint.x))`, 'vLeafOpen.xyz', `vec3(0.09, 0.07, 0.05) * ${TWIG}`, `vec3(bakeLate, 1.0, 0.0) * (1.0 - ${TWIG})`);
const wood = telling(woodMaterial(look), 'vec3(1.0, vWoodOpen, 1.0)', 'vec3(0.0)', `diffuseColor.rgb * (vWoodSeason < 0.0 ? vec3(1.0) : ${vec(JULY)})`, 'vec3(0.0)');

/** How far a crown and its wood reach from the tree's middle, in tree heights. */
function reachOf(d, w) {
  let far = 0; const out = (x, y, z) => { far = Math.max(far, Math.hypot(x, y - 0.5, z)); };
  for (let i = 0; i < d.position.length; i += 4) if (d.leaf[i + 2] / 256 < FEW) out(...[0, 1, 2].map(k => d.position[i + k] / 32767 * SPAN + d.spray[i + k] / 127 * REACH * GROWN));
  for (let i = 0; i < w.position.length; i += 4) if (w.position[i + 1] > 0) out(...[0, 1, 2].map(k => w.position[i + k] / 32767));
  return far;
}
const at = new THREE.Matrix4().makeScale(H, H, H);
export function meshesOf(name, age) {
  const seed = habitOf(name, age).seeds[0], tree = whole(grow(name, seed, age)), s = whole(leavesOf(tree)), d = whole(cards(s)), w = whole(mesh(tree, { mid: true, leafy: true, open: s.open })), group = new THREE.Group();
  const colour = leafColour(name, 0.5, 0.5);
  for (const [geo, mat] of [[geometryOf(w), wood], [leafGeometry(d).far, leaf]]) {
    geo.setAttribute('stand', new THREE.InstancedBufferAttribute(new Float32Array([0, 1, sheds(name) ? 0 : -1, 0]), 4)); geo.setAttribute('turn', new THREE.InstancedBufferAttribute(new Float32Array(4), 4));
    const o = new THREE.InstancedMesh(geo, mat, 1); o.setMatrixAt(0, at); o.frustumCulled = false; o.castShadow = o.receiveShadow = true; o.customDepthMaterial = shade[+(mat === leaf)]; if (mat === leaf) o.setColorAt(0, new THREE.Color(...colour)); group.add(o);
  }
  return { group, colour, row: { name, age, seed, r: +(reachOf(d, w) * 1.005).toFixed(4), width: habitOf(name, age).box, through: s.L.through } };
}

// ---- pictures ----
const big = new THREE.WebGLRenderTarget(F * SIDE, F * SIDE, { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
const strip = new THREE.WebGLRenderTarget(W, F, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false }); strip.scissorTest = true;
const mean = new THREE.Scene().add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
  depthTest: false, depthWrite: false, blending: THREE.NoBlending, uniforms: { map: { value: big.texture }, off: { value: new THREE.Vector2() } }, vertexShader: 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }',
  fragmentShader: `uniform sampler2D map; uniform vec2 off; void main() { vec4 s = vec4(0.0); ivec2 p = ivec2(gl_FragCoord.xy - off) * ${SIDE}; for (int j = 0; j < ${SIDE}; j ++) for (int i = 0; i < ${SIDE}; i ++) s += texelFetch(map, p + ivec2(i, j), 0); gl_FragColor = s / ${(SIDE * SIDE).toFixed(1)}; }`,
})));
/** One pass over a row: each of its pictures of `what`, the mean of its points where `fine`, else a point for each texel. Four numbers a texel, the lowest line first. */
export function pass(what, r, fine) {
  scene.add(what); TARGET.value.set(0, 1); renderer.setClearColor(0, 0);
  camera.fov = 2 * Math.atan(r * H / AWAY) * 180 / Math.PI; camera.aspect = 1; camera.near = AWAY - 2 * H; camera.far = AWAY + 2 * H; camera.updateProjectionMatrix();
  for (const [col, { a, e }] of VIEWS.entries()) { const x = col * F;
    camera.position.set(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)).multiplyScalar(AWAY); camera.position.y += H / 2; camera.lookAt(0, H / 2, 0); camera.updateMatrixWorld();
    strip.viewport.set(x, 0, F, F); strip.scissor.set(x, 0, F, F);
    renderer.setRenderTarget(fine ? big : strip); renderer.clear(); renderer.render(scene, camera);
    if (fine) { mean.children[0].material.uniforms.off.value.set(x, 0); renderer.setRenderTarget(strip); renderer.render(mean, camera); }
  }
  scene.remove(what); const out = new Float32Array(W * F * 4); renderer.readRenderTargetPixels(strip, 0, 0, W, F, out); renderer.setRenderTarget(null); return out;
}
const sunAt = { value: new THREE.Vector3() };
/** The next pass draws the shadow map anew, as fine as where cards begin. */
function aim() { camera.position.set(0, H / 2, 180); look.invalidateShadows(); look.update(new THREE.Vector3(0, H / 2, 0), true); }
export function light({ az, el }) { const a = az * Math.PI / 180, e = el * Math.PI / 180; sunAt.value.set(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e)); look.setSun(sunAt.value, el, 14); aim(); for (const o of scene.children) if (!o.isLight) o.visible = false; scene.background = null; }

/**
 * `v` (`n` numbers a texel, W x F) where `a`, its weight, is over 0; elsewhere the mean of what lies near, so that a picture ends softly past the tree's edge: its smaller versions and its
 * compression keep the tree's own numbers. Returns the picture and the one of half the size.
 */
function filled(v, a, n) {
  const levels = [{ w: W, h: F, sum: Float32Array.from({ length: W * F * n }, (_, i) => v[i] * a[Math.floor(i / n)]), a: Float32Array.from(a) }];
  while (levels.at(-1).h > 1) {
    const { w, h, sum, a: b } = levels.at(-1), W2 = w / 2, H2 = h / 2, s2 = new Float32Array(W2 * H2 * n), a2 = new Float32Array(W2 * H2);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x, j = (y >> 1) * W2 + (x >> 1); a2[j] += b[i]; for (let k = 0; k < n; k++) s2[j * n + k] += sum[i * n + k]; }
    levels.push({ w: W2, h: H2, sum: s2, a: a2 });
  }
  let up = null; const out = [];
  for (const { w, h, sum, a: b } of levels.reverse()) {
    const now = new Float32Array(w * h * n);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x, c = Math.min(1, b[i] * 4), j = ((y >> 1) * w / 2 + (x >> 1)) * n; for (let k = 0; k < n; k++) now[i * n + k] = (b[i] > 0 ? sum[i * n + k] / b[i] * c : 0) + (c < 1 && up ? up[j + k] * (1 - c) : 0); }
    out.push(up = now);
  }
  return [out.at(-1), out.at(-2)];
}
const picture = (data, w, h, format, filter) => Object.assign(new THREE.DataTexture(data, w, h, format, THREE.FloatType), { minFilter: filter, magFilter: filter, needsUpdate: true });
/**
 * Bake `rows` ([name, age]): { row, its line in treecards.json; cover, W x F, the share of a texel that the tree covers; tone, W x F, what is left of the light between the mesh and the
 * card (1: none); open, half as large, six numbers a texel: the way the crown is open there (in the view's axes), how open it is, the share that is wood, when the tuft turns in fall; bias, by sun and view, the light of the
 * finished card against the mesh's }. The lowest line first.
 */
window.bakeCards = rows => {
  const N = W * F, done = []; light(SUNS[0]);
  for (const [name, age] of rows) {
    const t = meshesOf(name, age), { r } = t.row; mode.value = 1; const one = pass(t.group, r, true); mode.value = 2; const two = pass(t.group, r, true); mode.value = 3; const three = pass(t.group, r, true); mode.value = 4; const four = pass(t.group, r, true); mode.value = 0;
    const cover = Float32Array.from({ length: N }, (_, i) => one[i * 4 + 3]), five = new Float32Array(N * 5), bark = [0, 0, 0]; let logs = 0;
    for (let i = 0; i < N; i++) { const a = cover[i], q = i * 4; if (!(a > 0)) continue; five.set([two[q] / a, two[q + 1] / a, two[q + 2] / a, one[q + 1] / a, one[q] / a], i * 5); logs += one[q]; for (let k = 0; k < 3; k++) bark[k] += three[q + k]; }
    t.row.wood = bark.map(v => +(v / Math.max(logs, 1e-6)).toFixed(4));
    const [, rest] = filled(five, cover, 5), M = N / 4, leafy = Float32Array.from({ length: N }, (_, i) => four[i * 4 + 1]), [, late] = filled(Float32Array.from({ length: N }, (_, i) => four[i * 4] / (leafy[i] || 1)), leafy, 1), evergreen = !sheds(name), open = new Float32Array(M * 6);
    for (let i = 0; i < M; i++) { open.set(rest.subarray(i * 5, i * 5 + 5), i * 6); open[i * 6 + 5] = evergreen ? open[i * 6 + 3] : late[i]; } // (one that keeps its needles turns on no day: the openness again is the smallest file)
    const both = new Float32Array(N * 2); // the two halves of the picture `open`, as the viewer has them
    for (let i = 0; i < M; i++) { both.set([open[i * 6 + 3], open[i * 6 + 4], open[i * 6 + 5], 1], i * 4); both.set([0, 1, 2].map(k => open[i * 6 + k] / 2 + 0.5).concat(1), (M + i) * 4); }
    const maps = { cover: picture(cover.map(v => (v > 0 ? 1 : 0)), W, F, THREE.RedFormat, THREE.NearestFilter), tone: picture(new Float32Array(N).fill(Math.sqrt(1 / TONE)), W, F, THREE.RedFormat, THREE.NearestFilter), open: picture(both, W / 2, F, THREE.RGBAFormat, THREE.LinearFilter) };
    const m = cardMaterial({ az: TREE_AZ, el: TREE_EL, frame: F, grid: [COLS, 1], rows: [t.row] }, maps, sunAt); m.alphaToCoverage = false; m.blending = THREE.NoBlending;
    const g = cardGeometry(); g.setAttribute('cardSp', new THREE.InstancedBufferAttribute(new Float32Array(2), 2)); t.card = new THREE.InstancedMesh(g, m, 1); t.card.setMatrixAt(0, at); t.card.setColorAt(0, new THREE.Color(...t.colour)); t.card.frustumCulled = false;
    done.push({ ...t, cover, open, lit: [], flat: [] });
  }
  const lums = p => Float32Array.from({ length: N }, (_, i) => 0.2126 * p[i * 4] + 0.7152 * p[i * 4 + 1] + 0.0722 * p[i * 4 + 2]);
  for (const sun of SUNS) { light(sun); for (const t of done) { t.lit.push(lums(pass(t.group, t.row.r, true))); t.flat.push(lums(pass(t.card, t.row.r, false))); } }
  // how much more of the sun the meshes have in a shadow map than their openness says
  const sum = p => lums(p).reduce((a, v) => a + v, 0), out = lit => lit.reduce((a, v) => a + v, 0), pair = [0, 2]; level('medium');
  for (const s of pair) { light(SUNS[s]); for (const t of done) { aim(); t.mapped = (t.mapped ?? 0) + sum(pass(t.group, t.row.r, true)); const was = look.sun.intensity; look.sun.intensity = 0; t.sky = (t.sky ?? 0) + sum(pass(t.group, t.row.r, true)); look.sun.intensity = was; } }
  for (const t of done) t.row.sunny = +((t.mapped - t.sky) / (pair.reduce((a, s) => a + out(t.lit[s]), 0) - t.sky)).toFixed(3); level('low');
  return done.map(({ row, cover, open, lit, flat }) => {
    const raw = new Float32Array(N); for (let i = 0; i < N; i++) { if (!cover[i]) continue; let m = 0, c = 0; for (let s = 0; s < SUNS.length; s++) { m += lit[s][i] / cover[i]; c += flat[s][i]; } raw[i] = c > 0 ? m / c : 1; }
    const [tone] = filled(raw, cover, 1), text = v => { const b = new Uint8Array(v.buffer); let t = ''; for (let i = 0; i < b.length; i += 32768) t += String.fromCharCode(...b.subarray(i, i + 32768)); return btoa(t); };
    const bias = SUNS.map((_, s) => VIEWS.map((_, f) => { let m = 0, c = 0; for (let y = 0; y < F; y++) for (let x = 0; x < F; x++) { const i = y * W + f * F + x; m += lit[s][i]; c += flat[s][i] * cover[i] * raw[i]; } return +(c / m).toFixed(3); }));
    return { row, bias, cover: text(cover), tone: text(tone), open: text(open) };
  });
};

// ---- the same trees without leaves ----
const TIMES = 4; // a picture is drawn this many times larger, with four samples, and averaged down, so that a twig thinner than a texel leaves its share
/** What a texel is of a bare tree: red the share that its wood covers, green that times how much of it is bark and not twig (viewer/treecards.js has the colours). Every twig is as thin as it is. */
const tone = { value: new THREE.Vector3() }, twig = { value: new THREE.Vector3() }, bareWood = new THREE.ShaderMaterial({
  side: THREE.DoubleSide, defaultAttributeValues: { stand: [0, 1, 0, 0] }, uniforms: { tone, twig, treeTarget: { value: new THREE.Vector2(0, 1) } },
  vertexShader: `${LIMB}\nuniform vec3 tone, twig; varying float vTone;
    void main() { vec3 n = normal; gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(limbAt(modelMatrix, n), 1.0); vTone = dot(color.rgb - twig, tone); }`,
  fragmentShader: 'varying float vTone; void main() { gl_FragColor = vec4(1.0, clamp(vTone, 0.0, 1.0), 0.0, 1.0); }',
});
/** Row `s` of treecards.json as a tree without leaves: { level, how level its branches run; data, W x F texels of red and green as bytes, the lowest line first }; null for an evergreen. */
window.bakeBare = s => {
  if (!sheds(s.name)) return null;
  const tree = whole(grow(s.name, s.seed, s.age)), open = whole(leavesOf(tree)).open, S = habitOf(s.name, s.age), d = S.bark.map((v, i) => v - S.twigs[i]), l = d.reduce((a, v) => a + v * v, 0);
  tone.value.fromArray(d).divideScalar(l); twig.value.fromArray(S.twigs);
  const o = new THREE.Mesh(geometryOf(whole(mesh(tree, { mid: false, open, leafy: false }))), bareWood), from = new THREE.Scene().add(o), cam = new THREE.OrthographicCamera(-s.r, s.r, s.r, -s.r, 0.1, 4 * s.r); o.frustumCulled = false;
  const n = F * TIMES, large = new THREE.WebGLRenderTarget(n, n, { samples: 4, colorSpace: THREE.NoColorSpace }), px = new Uint8Array(n * n * 4), out = new Uint8Array(W * F * 2); renderer.setClearColor(0, 0);
  for (const [col, { a, e }] of VIEWS.entries()) {
    cam.position.set(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)).multiplyScalar(2 * s.r); cam.position.y += 0.5; cam.lookAt(0, 0.5, 0); cam.updateMatrixWorld();
    renderer.setRenderTarget(large); renderer.clear(); renderer.render(from, cam); renderer.readRenderTargetPixels(large, 0, 0, n, n, px);
    for (let y = 0; y < F; y++) for (let x = 0; x < F; x++) for (let k = 0; k < 2; k++) {
      let sum = 0; for (let j = 0; j < TIMES; j++) for (let i = 0; i < TIMES; i++) sum += px[((y * TIMES + j) * n + x * TIMES + i) * 4 + k];
      out[(y * W + col * F + x) * 2 + k] = Math.round(sum / (TIMES * TIMES));
    }
  }
  renderer.setRenderTarget(null); large.dispose(); o.geometry.dispose();
  let text = ''; for (let i = 0; i < out.length; i += 32768) text += String.fromCharCode(...out.subarray(i, i + 32768));
  return { level: +tree.level.toFixed(4), data: btoa(text) };
};
window.ready = true;

// The words on signs in the campus's tiles and the town's squares: two triangles a letter (tools/web-export/flat_words.mjs, materials `sign_words` and `..._sign_words`), with the
// letters' shapes on one sheet for the whole page. The sheet says how far each point is from a letter's edge, so an edge is sharp at every distance. It goes to the graphics chip once, with one byte
// a pixel. The first file that has words brings it, and waits for it.
import * as THREE from 'three';
import { aside } from './aside.js';
import { fetchBytes } from './fetching.js';
import { resolveUri } from './texshare.js';
import { readTarget, TARGET } from './treecards.js';

const isWords = name => /sign_words$/.test(name ?? '');
const SPREAD = 4; // pixels of the sheet from a letter's edge to where the distances end (glyphs.mjs)
const empty = new THREE.DataTexture(new Uint8Array(1), 1, 1, THREE.RedFormat); empty.needsUpdate = true;
const SHEET = { value: empty }; // one uniform for all words: a sheet that comes late is on all of them
let asked = null;

async function bring(url) {
  const file = await fetchBytes(url).catch(() => fetchBytes(url)), image = await createImageBitmap(new Blob([file], { type: 'image/webp' }), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
  const { w, h, alpha } = await aside('alpha', { image }), t = new THREE.DataTexture(alpha, w, h, THREE.RedFormat);
  Object.assign(t, { name: 'sign_words', minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, anisotropy: 8, needsUpdate: true }); SHEET.value = t;
}
/** The sheet, once. Without it the words are not drawn; the next file with words asks again. */
const sheet = url => (asked ??= bring(url).catch(e => { asked = null; console.warn('words on signs:', e); }));

/** Make `m` draw the letters of the sheet in the colours of its points. Edges are as smooth as the target's samples allow; a letter of a few pixels becomes an even tone. */
function dress(m) {
  const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
  Object.assign(m, { alphaTest: 0, side: THREE.FrontSide, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -8, alphaToCoverage: true, blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }); // the page's own alpha stays
  delete m.userData.cutout; m.userData.words = true;
  m.onBeforeCompile = (sh, r) => {
    base.call(m, sh, r); Object.assign(sh.uniforms, { wordSheet: SHEET, treeTarget: TARGET });
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vWordUv;').replace('#include <begin_vertex>', '#include <begin_vertex>\n  vWordUv = uv;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D wordSheet; uniform vec2 treeTarget; varying vec2 vWordUv;').replace('#include <alphatest_fragment>', `
  float wordD = texture2D(wordSheet, vWordUv).r; vec2 wordPx = fwidth(vWordUv) * vec2(textureSize(wordSheet, 0)); // pixels of the sheet in one of the picture
  float wordE = mix(clamp(length(vec2(dFdx(wordD), dFdy(wordD))), 0.01, 1.0), 1.0, smoothstep(${SPREAD}.0, ${2 * SPREAD}.0, max(wordPx.x, wordPx.y)));
  diffuseColor.a = treeTarget.y > 1.5 ? clamp((wordD - 0.5) / wordE + 0.5, 0.0, 1.0) : step(0.5, wordD);
  if (diffuseColor.a < 0.02) discard;`);
  };
  m.customProgramCacheKey = () => `${key}_words`;
}

/** For GLTFLoader.register: the words of a file wear the sheet, which is asked for as soon as the file is here. */
export function wordsIn(parser) {
  const { json, options } = parser, of = json.materials?.find(m => isWords(m.name))?.pbrMetallicRoughness?.baseColorTexture, t = json.textures?.[of?.index], uri = json.images?.[t?.extensions?.EXT_texture_webp?.source ?? t?.source]?.uri;
  if (!uri) return { name: 'words' }; // none, or a file with a sheet of its own: three.js draws that as any picture with holes
  for (const m of json.materials) if (isWords(m.name)) delete m.pbrMetallicRoughness.baseColorTexture;
  const here = sheet(resolveUri(options.path, uri));
  return { name: 'words', async afterRoot({ scene }) {
    const done = new Set();
    scene.traverse(o => { if (!o.isMesh || !isWords(o.material.name)) return; o.userData.words = true; o.onBeforeRender = readTarget; if (!done.has(o.material)) { done.add(o.material); dress(o.material); } });
    await here;
  } };
}

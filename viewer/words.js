// The words on signs in the campus's tiles and the town's squares: two triangles a letter (tools/web-export/flat_words.mjs, materials `sign_words` and `..._sign_words`), with the
// letters' shapes on one sheet for the whole page. The sheet says how far each point is from a letter's edge, so an edge is sharp at every distance. It goes to the graphics chip once, with one byte
// a pixel. The first file that has words brings it, and waits for it.
import * as THREE from 'three';
import { aside } from './aside.js';
import { bringOr, fetchBytes } from './fetching.js';
import { resolveUri } from './texshare.js';
import { readTarget, TARGET } from './treecards.js';

export const isWords = name => /sign_words$/.test(name ?? '');
const SPREAD = 4; // pixels of the sheet from a letter's edge to where the distances end (glyphs.mjs)
const empty = new THREE.DataTexture(new Uint8Array(1), 1, 1, THREE.RedFormat); empty.needsUpdate = true;
const sheets = new Map(); // address -> { value, here }: the one uniform of all its words, so a sheet that comes late is on all of them. Two in a page that stays open while the site gets a new one

async function put(file, to) {
  const image = await createImageBitmap(new Blob([file], { type: 'image/webp' }), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }), { w, h, alpha } = await aside('alpha', { image }), t = new THREE.DataTexture(alpha, w, h, THREE.RedFormat);
  Object.assign(t, { name: 'sign_words', minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, anisotropy: 8, needsUpdate: true }); to.value = t;
}
/** The sheet at `url`, asked for once. After a first failure no file waits for it: its words are drawn when the sheet comes, and `late` is called then. */
function sheetOf(url, late) {
  let to = sheets.get(url); if (to) return to;
  sheets.set(url, to = { value: empty }); to.here = bringOr(() => fetchBytes(url), file => put(file, to).then(late)); return to;
}

/** Make `m` draw the letters of `sheet` in the colours of its points. Edges are as smooth as the target's samples allow; a letter of a few pixels becomes an even tone. */
function dress(m, sheet) {
  const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
  Object.assign(m, { alphaTest: 0, side: THREE.FrontSide, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -8, alphaToCoverage: true, blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }); // the page's own alpha stays
  delete m.userData.cutout; m.userData.words = true;
  m.onBeforeCompile = (sh, r) => {
    base.call(m, sh, r); Object.assign(sh.uniforms, { wordSheet: sheet, treeTarget: TARGET });
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vWordUv; centroid varying vec2 vWordIn;').replace('#include <begin_vertex>', '#include <begin_vertex>\n  vWordUv = vWordIn = uv;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D wordSheet; uniform vec2 treeTarget; varying vec2 vWordUv; centroid varying vec2 vWordIn;').replace('#include <alphatest_fragment>', `
  vec2 wordSize = vec2(textureSize(wordSheet, 0)), wordX = dFdx(vWordUv), wordY = dFdy(vWordUv); float wordA = 0.0;
  float wordPx = sqrt(0.5 * (dot(wordX * wordSize, wordX * wordSize) + dot(wordY * wordSize, wordY * wordSize))); // pixels of the sheet in one of the picture
  if (wordPx < 1.5) { float d = textureLod(wordSheet, vWordUv, 0.0).r; wordA = clamp((d - 0.5) / clamp(length(vec2(dFdx(d), dFdy(d))), 0.01, 1.0) + 0.5, 0.0, 1.0); }
  else { // small letters: how much of the pixel they cover, from nine points in it, all of them on the letter's own part of the sheet
    float third = wordPx / 3.0, edge = third / ${2 * SPREAD}.0, level = clamp(log2(third) - 1.0, 0.0, 2.0); vec2 at = clamp(vWordUv, vWordIn - 1.0 / wordSize, vWordIn + 1.0 / wordSize);
    for (int i = -1; i < 2; i++) for (int j = -1; j < 2; j++) wordA += clamp((textureLod(wordSheet, at + (wordX * float(i) + wordY * float(j)) / 3.0, level).r - 0.5) / edge + 0.5, 0.0, 1.0) / 9.0;
  }
  diffuseColor.a = treeTarget.y > 1.5 ? wordA : step(0.5, wordA);
  if (diffuseColor.a < 0.02) discard;`);
  };
  m.customProgramCacheKey = () => `${key}_words`;
}

/** For GLTFLoader.register: the words of a file wear the sheet, which is asked for as soon as the file is here. `late` makes the page draw when the sheet comes after its files. */
export function wordsIn(parser, late = () => {}) {
  const { json, options } = parser, of = json.materials?.find(m => isWords(m.name))?.pbrMetallicRoughness?.baseColorTexture, t = json.textures?.[of?.index], uri = json.images?.[t?.extensions?.EXT_texture_webp?.source ?? t?.source]?.uri;
  if (!uri) return { name: 'words' }; // none, or a file with a sheet of its own: three.js draws that as any picture with holes
  for (const m of json.materials) if (isWords(m.name)) delete m.pbrMetallicRoughness.baseColorTexture;
  const sheet = uri.startsWith('data:') ? { value: empty } : sheetOf(resolveUri(options.path, uri), late); // a stand-in (early-math.js shellOf): only its shaders count, which are the same
  return { name: 'words', async afterRoot({ scene }) {
    const done = new Set();
    scene.traverse(o => { if (!o.isMesh || !isWords(o.material.name)) return; o.userData.words = true; o.onBeforeRender = readTarget; if (!done.has(o.material)) { done.add(o.material); dress(o.material, sheet); } });
    await sheet.here;
  } };
}

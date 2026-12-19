// Bake the far-tree cards (viewer/treecards.*): pictures of the viewer's own near trees, one prototype per
// species, from TREE_AZ azimuths at each of TREE_EL elevations, colour with alpha in one atlas and view-space normals
// in a second one at half size. The pictures are rendered in the viewer itself, from the same meshes and leaf
// textures the near trees draw, so a far tree swaps to its near version with the same shape and colour.
//
//   PLAYWRIGHT_PATH=... node tools/treebake/bake.mjs [--gpu]
//
// Needs sharp (npm ci --prefix tools/web-export). Writes viewer/treecards.webp, viewer/treecards-n.webp and
// viewer/treecards.json. Run it again when the near tree meshes change.
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { createRequire } from 'node:module';
import { ROOT, SITE_ROOT, serve, launch, waitFor } from '../viewer-test/lib.mjs';
import { TREE_AZ, TREE_EL, TREE_FRAME } from '../../viewer/treecards-math.js';
import { LEAF_DEEP, LEAF_MID } from '../../viewer/farview-math.js';

const sharp = createRequire(join(ROOT, 'tools/web-export/x.js'))('sharp');
const gpu = process.argv.includes('--gpu') ? { angle: 'vulkan' } : null;
const server = await serve(SITE_ROOT);
const browser = await launch(gpu);
try {
  const page = await (await browser.newContext({ viewport: { width: 800, height: 600 } })).newPage();
  page.setDefaultTimeout(20 * 60 * 1000);
  page.on('console', m => { if (m.type() === 'error') console.error('page:', m.text()); });
  page.on('pageerror', e => console.error('page error:', e.message));
  await page.goto(`${server.url}?lite=0&quality=high`);
  await waitFor(page, 'loaded');
  const out = await page.evaluate(bakeInPage, { az: TREE_AZ, el: TREE_EL, frame: TREE_FRAME, deep: LEAF_DEEP, mid: LEAF_MID });
  const albedo = Buffer.from(out.albedo, 'base64'), normal = Buffer.from(out.normal, 'base64');
  await sharp(albedo, { raw: { width: out.size[0], height: out.size[1], channels: 4 } })
    .webp({ quality: 86, alphaQuality: 90, exact: true, effort: 6 }).toFile(join(ROOT, 'viewer/treecards.webp'));
  await sharp(normal, { raw: { width: out.size[0] / 2, height: out.size[1] / 2, channels: 4 } }).removeAlpha()
    .webp({ quality: 88, effort: 6 }).toFile(join(ROOT, 'viewer/treecards-n.webp'));
  writeFileSync(join(ROOT, 'viewer/treecards.json'), JSON.stringify(out.meta, null, 1) + '\n');
  console.log('species', out.meta.species.map(s => s.name).join(' '), 'atlas', out.size.join('x'));
} finally { await browser.close(); server.close(); }

// In the page. Every instanced tree group (crown and bark meshes sharing a parent and an instance count, as trees.js
// groups them) is named for its species; the group with the most instances gives the prototype, its first tree.
async function bakeInPage({ az, el, frame, deep, mid }) {
  const { THREE, app, trees } = window.__campus;
  trees.showAll(); // every instance matrix back in its buffer
  const groups = new Map();
  app.scene.traverse(o => {
    if (!o.isInstancedMesh || /_(mid\d|thin)$/.test(o.name) || o.instanceMatrix.count < 2 || !o.userData.treeLod) return;
    const k = o.parent.uuid + ':' + o.instanceMatrix.count;
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(o);
  });
  const best = new Map();
  for (const list of groups.values()) {
    const sp = list.map(o => /^Tree_([A-Za-z]+?)_LOD/.exec(o.name)?.[1]).find(Boolean);
    if (!sp || !list.some(o => [].concat(o.material)[0]?.userData.leaf)) continue;
    if (!best.has(sp) || best.get(sp)[0].instanceMatrix.count < list[0].instanceMatrix.count) best.set(sp, list);
  }
  const names = [...best.keys()].sort();
  const S = 4, big = frame * S, cols = az * el.length, rows = names.length;
  const W = cols * frame, H = rows * frame;
  const albedo = new Uint8Array(W * H * 4), fullN = new Uint8Array(W * H * 4);
  const rt = new THREE.WebGLRenderTarget(big, big, { samples: 0 });
  const buf = new Uint8Array(big * big * 4);
  const vert = `
    varying vec2 vUv; varying vec3 vN; varying vec3 vW;
    uniform mat3 uvT;
    void main() {
      vUv = (uvT * vec3(uv, 1.0)).xy;
      vN = normalize(normalMatrix * normal);
      vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz;
      gl_Position = projectionMatrix * viewMatrix * w;
    }`;
  const frag = `
    varying vec2 vUv; varying vec3 vN; varying vec3 vW;
    uniform sampler2D map; uniform bool hasMap; uniform vec3 color; uniform int mode; uniform vec3 cc; uniform vec3 cs; uniform bool leaf;
    vec3 toSRGB(vec3 c) { return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
    void main() {
      vec4 t = hasMap ? texture2D(map, vUv) : vec4(1.0);
      if (t.a < 0.45) discard;
      if (mode == 1) { vec3 n = normalize(vN) * (gl_FrontFacing ? 1.0 : -1.0); gl_FragColor = vec4(n * 0.5 + 0.5, 1.0); return; }
      // leaves in the September greens look.js leafLight draws them in (farview-math.js leafGreen; the per-tree
      // factor and the turning are the card's tint); bark darkened toward the deep green, as the crown shades it and
      // no pale twig speckles the picture; leaves deep in the crown shaded by the ones outside them
      vec3 c = t.rgb * color;
      float lum = clamp(dot(c, vec3(0.2126, 0.7152, 0.0722)), 0.0, 0.45);
      c = leaf ? mix(vec3(${deep.join(', ')}), vec3(${mid.join(', ')}), smoothstep(0.02, 0.32, lum)) : mix(c * 0.5, vec3(${deep.join(', ')}), 0.5);
      float d = length((vW - cc) / cs);
      gl_FragColor = vec4(toSRGB(c * mix(0.74, 1.0, smoothstep(0.25, 1.0, d))), 1.0);
    }`;
  const meta = { az, el, frame, grid: [cols, rows], species: [] };
  const m4 = new THREE.Matrix4(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 1000);
  const prev = { rt: renderer().getRenderTarget(), cc: renderer().getClearColor(new THREE.Color()), ca: renderer().getClearAlpha() };
  function renderer() { return app.renderer; }
  for (const [row, sp] of names.entries()) {
    const list = best.get(sp), scene = new THREE.Scene(), mats = [];
    const tb = new THREE.Box3(), cb = new THREE.Box3();
    for (const o of list) {
      for (const src of [].concat(o.material).slice(0, 1)) {
        const mat = new THREE.ShaderMaterial({
          vertexShader: vert, fragmentShader: frag, side: THREE.DoubleSide,
          uniforms: { leaf: { value: !!src.userData.leaf }, map: { value: src.map ?? null }, hasMap: { value: !!src.map }, color: { value: src.color.clone() }, mode: { value: 0 }, cc: { value: new THREE.Vector3() }, cs: { value: new THREE.Vector3(1, 1, 1) }, uvT: { value: src.map ? (src.map.updateMatrix(), src.map.matrix.clone()) : new THREE.Matrix3() } },
        });
        mats.push(mat);
        o.getMatrixAt(0, m4); m4.premultiply(o.matrixWorld);
        const mesh = new THREE.Mesh(o.geometry, mat); mesh.matrixAutoUpdate = false; mesh.matrix.copy(m4); mesh.matrixWorld.copy(m4);
        scene.add(mesh);
        if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
        const b = o.geometry.boundingBox.clone().applyMatrix4(m4);
        tb.union(b); if (src.userData.leaf) cb.union(b);
      }
    }
    const ccv = cb.getCenter(new THREE.Vector3()), csv = cb.getSize(new THREE.Vector3()).multiplyScalar(0.5);
    for (const m of mats) { m.uniforms.cc.value.copy(ccv); m.uniforms.cs.value.copy(csv); }
    // the base as trees.js takes it: under the crown's centre, at the foot of the whole tree
    const base = new THREE.Vector3(ccv.x, tb.min.y, ccv.z), h = tb.max.y - tb.min.y;
    const centre = base.clone().setY(base.y + h / 2);
    // half the square that holds the tree from any side or from above: a crown is round, so its widest side and not
    // the diagonal of its box (twice the trunk's offset from the crown centre covers a leaning tree)
    const w = Math.max(tb.max.x - tb.min.x, tb.max.z - tb.min.z) + 2 * Math.max(Math.abs((tb.min.x + tb.max.x) / 2 - centre.x), Math.abs((tb.min.z + tb.max.z) / 2 - centre.z));
    const r = 0.5 * Math.hypot(h, w) * 1.02;
    list[0].getMatrixAt(0, m4); m4.premultiply(list[0].matrixWorld);
    const e = m4.elements, yaw0 = Math.atan2(-e[2], e[0]);
    meta.species.push({ name: sp, r: +(r / h).toFixed(4), yaw0: +yaw0.toFixed(4), crown: +(csv.y * 2 / h).toFixed(3), width: +(Math.max(csv.x, csv.z) * 2 / h).toFixed(3) });
    cam.left = cam.bottom = -r; cam.right = cam.top = r; cam.near = 0.1; cam.far = 4 * r; cam.updateProjectionMatrix();
    for (let j = 0; j < el.length; j++) for (let k = 0; k < az; k++) {
      const phi = k * 2 * Math.PI / az, th = el[j] * Math.PI / 180;
      cam.position.set(centre.x + Math.sin(phi) * Math.cos(th) * 2 * r, centre.y + Math.sin(th) * 2 * r, centre.z + Math.cos(phi) * Math.cos(th) * 2 * r);
      cam.up.set(0, 1, 0); if (el[j] > 89) cam.up.set(-Math.sin(phi), 0, -Math.cos(phi));
      cam.lookAt(centre); cam.updateMatrixWorld();
      const col = j * az + k, x0 = col * frame, y0 = row * frame;
      for (const mode of [0, 1]) {
        for (const m of mats) m.uniforms.mode.value = mode;
        const R = renderer(); R.setRenderTarget(rt); R.setClearColor(0x000000, 0); R.clear(); R.render(scene, cam);
        R.readRenderTargetPixels(rt, 0, 0, big, big, buf);
        // down to one frame: colour weighted by coverage, rows flipped (the atlas is top row first)
        for (let y = 0; y < frame; y++) for (let x = 0; x < frame; x++) {
          let rr = 0, gg = 0, bb = 0, a = 0;
          for (let v = 0; v < S; v++) for (let u = 0; u < S; u++) {
            const i = (((y * S + v) * big) + x * S + u) * 4, w = buf[i + 3];
            rr += buf[i] * w; gg += buf[i + 1] * w; bb += buf[i + 2] * w; a += w;
          }
          const o = ((y0 + frame - 1 - y) * W + x0 + x) * 4;
          if (mode === 0) { if (a) { albedo[o] = rr / a; albedo[o + 1] = gg / a; albedo[o + 2] = bb / a; } albedo[o + 3] = a / (S * S); }
          else if (a) { fullN[o] = rr / a; fullN[o + 1] = gg / a; fullN[o + 2] = bb / a; fullN[o + 3] = a / (S * S); }
        }
      }
    }
    for (const m of mats) m.dispose();
  }
  renderer().setRenderTarget(prev.rt); renderer().setClearColor(prev.cc, prev.ca); rt.dispose(); trees.update(true);
  // normals at half size, averaged by coverage and made unit length again
  const w2 = W / 2, h2 = H / 2, normal = new Uint8Array(w2 * h2 * 4);
  for (let y = 0; y < h2; y++) for (let x = 0; x < w2; x++) {
    let nx = 0, ny = 0, nz = 0, a = 0;
    for (const [u, v] of [[0, 0], [1, 0], [0, 1], [1, 1]]) {
      const i = ((y * 2 + v) * W + x * 2 + u) * 4, w = fullN[i + 3];
      nx += (fullN[i] / 127.5 - 1) * w; ny += (fullN[i + 1] / 127.5 - 1) * w; nz += (fullN[i + 2] / 127.5 - 1) * w; a += w;
    }
    const o = (y * w2 + x) * 4, l = Math.hypot(nx, ny, nz);
    if (l) { normal[o] = (nx / l * 0.5 + 0.5) * 255; normal[o + 1] = (ny / l * 0.5 + 0.5) * 255; normal[o + 2] = (nz / l * 0.5 + 0.5) * 255; }
    else { normal[o] = normal[o + 1] = 128; normal[o + 2] = 255; }
    normal[o + 3] = a / 4;
  }
  // colour spread into the empty pixels around each tree, so the smaller mipmaps do not darken the leaf edges
  dilate(albedo, W, H, 12); dilate(normal, w2, h2, 6);
  const b64 = a => { let s = ''; for (let i = 0; i < a.length; i += 0x8000) s += String.fromCharCode.apply(null, a.subarray(i, i + 0x8000)); return btoa(s); };
  return { meta, size: [W, H], albedo: b64(albedo), normal: b64(normal) };
  function dilate(img, w, h, passes) {
    const filled = new Uint8Array(w * h); for (let i = 0; i < w * h; i++) filled[i] = img[i * 4 + 3] > 0;
    for (let p = 0; p < passes; p++) {
      const next = filled.slice();
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        const i = y * w + x; if (filled[i]) continue;
        let r = 0, g = 0, b = 0, n = 0;
        for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
          const xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= w || yy >= h || !filled[yy * w + xx]) continue;
          const j = (yy * w + xx) * 4; r += img[j]; g += img[j + 1]; b += img[j + 2]; n++;
        }
        if (n) { img[i * 4] = r / n; img[i * 4 + 1] = g / n; img[i * 4 + 2] = b / n; next[i] = 1; }
      }
      filled.set(next);
    }
  }
}

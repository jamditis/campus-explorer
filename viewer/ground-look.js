// The look of the ground and of every surface with a picture: the lawns, woods, water and streets of the land (`canopy`), the pictures per kind of
// surface with their wear (`texturize`), and the painted markings (`setPaint`). look.js dresses each material with these.
import * as THREE from 'three';
import { fixClayRoofTone, CLAY_ROOF_TONE, takesPaintLayers, hasOwnPaint, asphaltGain, ASPHALT, SHEET } from './tone.js';
import { loadInto, wearSent } from './bitmap.js';
import { FAR as TREES_END } from '../trees.js';
import { CANOPY, FARCOVER, FAR_OPEN, FAR_BUILT, FAR_WATER, SUBURB, FAR_RIM, FAR_LEAN, FAR_GLOW, FAR_CLOSE, FAR_PAST, STREET_GLOW, LAND_LIFT, WATER_LIFT, LAND_BASE, LAWN_TONE, STREET, CROWN_GREEN, NOISE_Q } from './farview-math.js';
import { aside } from './aside.js';
import { PICTURES } from './aside-jobs.js';
import * as WXG from './weather-glsl.js';
import { SORTS } from './season-math.js';
import { TILE } from './roof-math.js';
import { FADE, RELIEF_GLSL, SLOPE_GLSL, TRIPLANAR_GLSL } from './triplanar-math.js';
import { PAVE_GLSL, PAVE_VERTEX, paveOf } from './walk-math.js';
import { cellDiceGLSL } from './noise-math.js';
import { MIX_GLSL } from './mix-math.js';
import { FLAT, LAWN_GLSL, NOISE_GLSL, RECIPES, WEAR_GLSL, WINTER_GLSL } from './wear-math.js';
import { SURFACES, surfaceOf, weatherOf } from './surfaces.js';
import { createWater } from './water.js';
import { bring, fetchBytes } from './fetching.js';
import { streetDepth } from './street-math.js';

// The one lawn colour of the open ground, every untextured lawn and the skirt. Inside the land map the land shader (canopy 'terrain')
// gives each its tone by position; Bloomfield lies outside it and keeps this one
export const LAWN = new THREE.Color(...LAWN_TONE);
/** Picture `name`, drawn in code (viewer/aside-jobs.js), as a repeating, mipmapped texture, or its `normals`: one tone, its mean, until it is drawn; then `done(texture, picture, origin)` puts it on (viewer/bitmap.js wearSent). */
function drawn(name, normals, done) {
  const { w: width, h: height } = PICTURES[name], rgba = normals ? [128, 128, 251, 255] : [160, 160, 160, 175], t = new THREE.DataTexture(new Uint8Array(rgba), 1, 1);
  const make = async () => ({ data: await aside(normals ? 'normals' : 'picture', { name }), width, height, close() { this.data = null; this.width = this.height = 0; } });
  t.colorSpace = normals ? THREE.NoColorSpace : THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8;
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true;
  t.needsUpdate = true;
  make().then(picture => done(t, picture, { make, rgba }), e => console.warn('picture not drawn', name, e));
  return t;
}
// the clay of the roofs (viewer/roof-math.js lays the tiles): no tile has quite its neighbour's tone. Measured in the
// drone photographs of Cole Hall: from tile to tile the light differs by 5 % and red against green by 6 % (standard
// deviations), a few tiles are plainly more orange, and so are whole lots of tiles a few wide; others are greyer.
// `q` counts tiles across and courses down. What a pixel no longer shows apart fades out, so a far roof does not flicker
const ROOF_GLSL = `
          varying vec3 vRoof;
          const vec2 ROOF_TILE = vec2(${(1 / TILE.across).toFixed(4)}, ${(1 / TILE.course).toFixed(4)});
          ${cellDiceGLSL('clayDice')}
          float clayLot(vec2 p) {
            vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
            return (mix(mix(clayDice(i), clayDice(i + vec2(1.0, 0.0)), f.x), mix(clayDice(i + vec2(0.0, 1.0)), clayDice(i + 1.0), f.x), f.y) * 2.0 - 1.0)
              * (1.0 - smoothstep(0.35, 1.0, max(fwidth(p.x), fwidth(p.y))));
          }
          vec3 clayTone(vec2 q, float tiles) {
            float one = tiles * (1.0 - smoothstep(0.35, 1.0, max(fwidth(q.x), fwidth(q.y))));
            float a = clayDice(floor(q)) - 0.5, b = clayDice(floor(q) + 41.0);
            float hue = one * (0.17 * (b - 0.5) + 0.14 * step(0.95, b)) + 0.12 * clayLot(q * 0.3 + 7.0) + 0.06 * clayLot(q * 0.06 + 3.0);
            return (1.0 + one * 0.17 * a + 0.07 * clayLot(q * 0.36) + 0.06 * clayLot(q * 0.07)) * vec3(1.0 + 0.5 * hue, 1.0 - 0.5 * hue, 1.0 - 0.4 * hue);
          }`;

/** `HAZE`, `CITY`: the uniforms of look.js that the land shares. The rest as createLook has them. */
export function createGround({ renderer, onChange, pictures, hold, HAZE, CITY }) {
  // --- textures per category ---
  const texCache = {};
  // a picture goes to the graphics chip as it arrives, not in the next draw, where several at once would hold that up; the view may be still then
  const arrive = async t => { await pictures?.toChip?.(t); renderer.initTexture(t); onChange(true); }; // in the line of the tiles, where there is one (world.js)
  const fill = (t, url, rgba) => { bring(() => loadInto(t, url, { pictures, rgba, renderer })).then(() => onChange(true)); };
  const made = async (t, picture, origin) => { await wearSent(t, picture, origin, { renderer, pictures }); onChange(true); };
  // Until its file arrives a category draws with a 1x1 stand-in, not black: mid-grey with half alpha is no texture
  // to the shader (t *= 2.7, tpH 0.5), and 128,128,255 is a flat normal. While the hold is closed (viewer/hold.js)
  // only the kinds of a walk's first view load (`first` in viewer/surfaces.js).
  const standIn = rgba => {
    const c = document.createElement('canvas'); c.width = c.height = 1;
    const g = c.getContext('2d'); g.fillStyle = `rgba(${rgba.slice(0, 3)},${rgba[3] / 255})`; g.fillRect(0, 0, 1, 1); return c;
  };
  const fileTex = ({ picture, first }, suffix, rgba, colorSpace) => {
    const t = new THREE.Texture(standIn(rgba));
    t.colorSpace = colorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; t.needsUpdate = true;
    const get = () => fill(t, `./textures/${picture}${suffix}.webp`, rgba);
    if (first) get(); else hold.run(get);
    return t;
  };
  // two kinds may wear one picture (artificial turf is lawn at another size, which the shader sets): one texture for both, loaded once
  const texFor = row => texCache[row.picture] ??= row.drawn ? drawn(row.picture, false, made) : fileTex(row, '', [160, 160, 160, 128], THREE.SRGBColorSpace);
  const nrmFor = row => texCache[row.picture + '_n'] ??= row.drawn ? drawn(row.picture, true, made) : fileTex(row, '_n', [128, 128, 255, 255], THREE.NoColorSpace);
  let paint = []; // [{tex, x0,x1,z0,z1}]
  // paint layers (one webp mask per modelling session that painted markings); every layer is a sampler on
  // asphalt materials, and WebGL2 guarantees 16 per shader, so 8 leaves room for the textures and shadows
  const PAINT_MAX = 8;
  const paintUniforms = { pMap: { value: [] }, pBox: { value: [] }, pN: { value: 0 } };
  const NONE = [0, 0, 0, 0], EMPTY = new THREE.DataTexture(new Uint8Array(NONE), 1, 1); EMPTY.needsUpdate = true;
  const paintTex = url => { const t = new THREE.Texture(); t.flipY = false; hold.run(() => fill(t, url, NONE)); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  function setPaint(list, base) {
    if (list.length > PAINT_MAX) console.warn('paint layers beyond', PAINT_MAX, 'ignored:', list.slice(PAINT_MAX).map(p => p.file));
    paint = list.slice(0, PAINT_MAX).map(p => ({ ...p, tex: paintTex(base + p.file) }));
    const maps = [], boxes = [];
    for (let i = 0; i < PAINT_MAX; i++) {
      const p = paint[i];
      maps.push(p ? p.tex : EMPTY);
      // Blender (x, y) -> three (x, -z)
      boxes.push(p ? new THREE.Vector4(p.x0, -p.y1, p.x1 - p.x0, p.y1 - p.y0) : new THREE.Vector4(0, 0, 1, 1));
    }
    paintUniforms.pMap.value = maps; paintUniforms.pBox.value = boxes; paintUniforms.pN.value = paint.length;
  }
  setPaint([]); // none until the campus comes: a town's asphalt has the samplers too
  const macroUniform = { value: 1 };

  // --- far view: tree canopy where the USFS canopy cover map (viewer/canopy.webp) puts it, on the far ground and
  // over the far houses. The map's 60 m cells give the cover share; near, crowns come from noise at 9 m cells
  // thresholded so the covered area matches the map (farview-math.js crownShare); far, a pixel takes the share
  // itself. Not within 150 m of the camera (the modelled trees are there). The colour is a summer canopy green
  // (UNVERIFIED tone, set by eye against the modelled trees). Changes albedo only, so it is lit like the ground.
  // The far 3DEP ground past the skirt has no land cover of its own (one grey): it takes it from farcover.webp,
  // how built up each 120 m cell is and its share of open water (NLCD 2021), under the same crowns
  const box4 = b => new THREE.Vector4(b[0], b[1], b[2] - b[0], b[3] - b[1]);
  const CANOPY_U = {
    canopyOn: { value: 0 }, // 1 once the map has loaded: until then (or if it fails) the ground keeps its own look
    canopyMap: { value: EMPTY },
    canopyBox: { value: box4(CANOPY.box) },
    farOn: { value: 0 }, // the same for the land cover map
    farMap: { value: EMPTY },
    farBox: { value: box4(FARCOVER.box) },
    treeOn: { value: 0 }, // the same for the chart of the trees that are drawn (setChart)
    treeMap: { value: EMPTY },
    treeBox: { value: new THREE.Vector4(0, 0, 1, 1) },
    landOn: { value: 0 }, // the same for the skirt's land cover map (setLand)
    landMap: { value: EMPTY },
    landBox: { value: new THREE.Vector4(-2000, -2000, 4000, 4000) },
    streetOn: { value: 0 }, // the streets past campus (setLand), over the land cover map's box
    streetMap: { value: EMPTY },
    caSun: HAZE.sun, // the sun's bearing: crowns are lit on that side and shade the ground on the other
  };
  const water = createWater(CANOPY_U, () => onChange(true)); // reservoirs, ponds and pools, with the woods round them mirrored (viewer/water.js)
  const LAND = {};
  /** The skirt's land cover map (manifest `landcover`): its file and half width (m), centred on the origin, and the street map of the same box. */
  function setLand(file, half, streets) {
    if (LAND.file === file) return;
    LAND.file = file; LAND.streets = streets; CANOPY_U.landBox.value.set(-half, -half, 2 * half, 2 * half);
    CANOPY_U.landOn.value = 0; CANOPY_U.landMap.value = EMPTY; clearTimeout(retry.landMap);
    CANOPY_U.streetOn.value = 0; CANOPY_U.streetMap.value = EMPTY; clearTimeout(retry.streetMap);
    if (LAND.used) loadLand();
  }
  let streets = null; // the street map as the page reads it: { file, map }
  /** Read the street map for onStreet(), once: `then()` when it is there. Only who stands grass on the ground asks for it, so a phone does not. */
  function readStreets(then) {
    if (!LAND.streets || streets?.file === LAND.streets) return;
    const mine = streets = { file: LAND.streets, map: null }, half = CANOPY_U.landBox.value.z / 2;
    bring(() => fetchBytes(mine.file)).then(async file => {
      const image = await createImageBitmap(new Blob([file], { type: 'image/webp' }), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }), { w, h, alpha: data } = await aside('alpha', { image, channel: 0 });
      mine.map = { w, h, data, half }; if (streets === mine) then();
    }).catch(e => { console.warn('street map not read', e); if (streets === mine) streets = null; }); // the next tufts ask again
  }
  /** Whether canopy() draws a street of the map on the ground at (x, z), or its edge within a hand's breadth. */
  const onStreet = (x, z) => !!streets?.map && streetDepth(streets.map, x, z) > -0.1;
  /** Where trees stand and are drawn (viewer/tree-chart-math.js treeChart), or null: litter lies under them, and no crowns are painted on the ground there. */
  function setChart(chart) {
    CANOPY_U.treeMap.value.dispose(); CANOPY_U.treeOn.value = chart ? 1 : 0; CANOPY_U.treeMap.value = EMPTY;
    if (chart) {
      const t = CANOPY_U.treeMap.value = new THREE.DataTexture(chart.data, chart.size, chart.size, THREE.RGFormat);
      t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; CANOPY_U.treeBox.value.fromArray(chart.box); arrive(t);
    }
    onChange();
  }
  function loadLand() {
    LAND.used = true;
    hold.run(() => LAND.file && loadMap(LAND.file, 'landMap', 'landOn', 'land cover', THREE.SRGBColorSpace), true);
    hold.run(() => LAND.streets && loadMap(LAND.streets, 'streetMap', 'streetOn', 'street', THREE.NoColorSpace, THREE.RedFormat)); // after what the first view needs
  }
  // without its picture (a lost context) the land map is grey, which the shader takes for lawn, and the others say: no street, no woods, nothing built.
  // a map that failed is tried again by the next material that needs it and on a timer (15 s, doubling to 4 min):
  // the far ground's tile stays loaded, so no later material may come
  const retry = {}, tries = {};
  function loadMap(file, map, on, what, space = THREE.NoColorSpace, format = THREE.RGBAFormat) {
    if (CANOPY_U[map].value !== EMPTY) return;
    clearTimeout(retry[map]);
    const t = new THREE.Texture();
    t.flipY = false; t.colorSpace = space; t.format = format; t.anisotropy = 4;
    CANOPY_U[map].value = t;
    return loadInto(t, file, { first: true, pictures, rgba: map === 'landMap' ? undefined : NONE, renderer }).then(() => { if (CANOPY_U[map].value === t) { CANOPY_U[on].value = 1; onChange(true); } }, e => {
      if (CANOPY_U[map].value !== t) return; // replaced meanwhile (setLand)
      console.warn(`${what} map did not load`, e); CANOPY_U[map].value = EMPTY;
      tries[map] = (tries[map] ?? 0) + 1;
      retry[map] = setTimeout(() => loadMap(file, map, on, what, space, format), Math.min(240000, 15000 * 2 ** (tries[map] - 1)));
    });
  }
  /**
   * Draw canopy over a ground material, or ('houses') sink a far-house material into it. `kind`: 'terrain', the
   * main model's aerial-draped ground and the 4 km skirt (see lawnGround), which keep their own lawn near the camera
   * and take the land cover map (setLand) and crowns from 150 m out, so they meet as one landscape wherever one
   * ends (no tone edge from any height); 'far', the far 3DEP ground, which takes its land cover from farcover.webp.
   */
  function canopy(m, kind = 'terrain') {
    if (!m || m.userData.canopy) return;
    const houses = kind === 'houses', far = kind === 'far', land = kind === 'terrain', suburb = land && /far_lawn/.test(m.name); // suburb: the land round a town that is modelled
    m.userData.canopy = true; hold.run(() => {
      const crowns = loadMap(CANOPY.file, 'canopyMap', 'canopyOn', 'canopy');
      return far || suburb ? Promise.allSettled([crowns, loadMap(FARCOVER.file, 'farMap', 'farOn', 'land cover')]) : crowns;
    }, true);
    if (land) loadLand();
    const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
    m.onBeforeCompile = (sh, r) => {
      base.call(m, sh, r);
      Object.assign(sh.uniforms, CANOPY_U, { wxWoods: WXG.WOODS, wxLawn: WXG.LAWN }, houses ? {} : { cityK: CITY });
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vCaPos; varying vec3 vCaNrm;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          vec4 caW = vec4(transformed, 1.0); vec3 caN = objectNormal;
          #ifdef USE_INSTANCING
            caW = instanceMatrix * caW; caN = mat3(instanceMatrix) * caN;
          #endif
          vCaPos = (modelMatrix * caW).xyz; vCaNrm = mat3(modelMatrix) * caN;`);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
          uniform sampler2D canopyMap; uniform vec4 canopyBox; uniform float canopyOn; varying vec3 vCaPos; varying vec3 vCaNrm;
          uniform sampler2D farMap; uniform vec4 farBox; uniform float farOn;${land ? ' uniform sampler2D treeMap; uniform vec4 treeBox; uniform float treeOn;' : ''}
          uniform sampler2D landMap; uniform vec4 landBox; uniform float landOn; uniform vec3 caSun; uniform vec3 wxLawn;
          uniform sampler2D streetMap; uniform float streetOn;${houses ? '' : ' uniform float cityK;'}
          ${cellDiceGLSL('caHash')}
          float caNoise(vec2 p) {
            vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
            return mix(mix(caHash(i), caHash(i + vec2(1.0, 0.0)), f.x), mix(caHash(i + vec2(0.0, 1.0)), caHash(i + 1.0), f.x), f.y);
          }
          const float caQ[21] = float[](${NOISE_Q.map(v => v.toFixed(4)).join(', ')});
          // how far (0 to 1) a point of a map that is "wide" metres large lies past the map's edge (farview-math.js farPast)
          float caPast(vec2 uv, vec2 wide) { vec2 o = max(-uv, uv - 1.0) * wide; return smoothstep(${FAR_PAST.reach.map(v => v.toFixed(1)).join(', ')}, max(o.x, o.y)); }
          float caQuantile(float u) { // farview-math.js noiseQuantile
            float t = clamp(u, 0.0, 1.0) * 20.0; int i = min(19, int(floor(t)));
            return mix(caQ[i], caQ[i + 1], t - float(i));
          }${land && !m.userData.shrub ? LAWN_GLSL : ''}${(land || far) && !m.userData.shrub ? WINTER_GLSL : ''}
`)
        .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>${WXG.WOOD}`)
        .replace('#include <alphamap_fragment>', `float caWet = 0.0; // open water share
          ${land ? 'float caRoad = 0.0; // the share of the street map\'s asphalt' : ''}
          float caGlow = 0.0; // the share of its light the ground gives after dark
          ${far ? 'float caLean = 0.0, caLeaf = 0.0; // how far its normal leans toward the eye; the share of crowns, which take the sun on any side' : ''}
          float caDist = length(vCaPos - cameraPosition);
          float caNear = canopyOn * smoothstep(150.0, 600.0, caDist);
          ${land ? `vec2 caPx = fwidth(vCaPos.xz), caTrees = treeOn * texture2D(treeMap, (vCaPos.xz - treeBox.xy) / treeBox.zw).rg; // nothing at its rim
          caNear *= 1.0 - caTrees.g * (1.0 - smoothstep(${(0.8 * TREES_END).toFixed(1)}, ${TREES_END.toFixed(1)}, caDist)); // where the trees are drawn, none is painted; past their end they are painted again` : ''}
          ${land ? `
          {
            // the land cover map (OpenStreetMap: woods, lawns, homes, roads, water), brought to the lawns of the
            // photographs (LAND_LIFT) at every distance, on the model's own ground and the skirt alike:
            // one tone by position, so no edge where one mesh ends. Near the camera the lawn texture's light and dark
            // stays on it (the ground's colour divided out). Grey in the map is a road or a car park, too coarse
            // to draw from: it takes the lawn's colour, and the streets come from the street map, below.
            vec2 luv = (vCaPos.xz - landBox.xy) / landBox.zw;
            if (landOn > 0.0 && luv.x > 0.0 && luv.y > 0.0 && luv.x < 1.0 && luv.y < 1.0) {
              // near the camera the map is read softer (a coarser mip: its 2 m patches have hard edges) and pulled
              // 60 % toward the lawn base, so open land reads as rough grass, not camouflage; from afar as it is
              float lNear = 1.0 - smoothstep(600.0, 1500.0, caDist);
              vec3 lc = texture2D(landMap, luv, 1.5 * lNear).rgb;
              caWet = smoothstep(0.008, 0.02, lc.b - max(lc.r, lc.g)); // water is the map's only blue (road grey is a trace blue)
              float lGrey = 1.0 - smoothstep(0.004, 0.02, lc.g - lc.b); // roads and car parks (rail and built land keep their map colour)
              lc = mix(lc, vec3(${LAND_BASE.join(', ')}), lGrey * (1.0 - caWet));
              lc = mix(vec3(dot(lc, vec3(0.2126, 0.7152, 0.0722))), lc, 0.85); // the map's greens are livelier than a lawn
              // the map's dark woods green, blurred over 2 m texels, painted a dark smudge on open lawn near the camera,
              // where the model has its own trees and the canopy pass adds crowns: near, no darker than the lawn base.
              // Model ground and skirt alike (no edge where one ends); far woods keep their dark (gone by 1500 m)
              { float lL = dot(lc, vec3(0.2126, 0.7152, 0.0722)), bL = dot(vec3(${LAND_BASE.join(', ')}), vec3(0.2126, 0.7152, 0.0722));
                lc = mix(lc, lc * bL / max(lL, 0.001), (1.0 - smoothstep(bL * 0.7, bL, lL)) * (1.0 - smoothstep(600.0, 1500.0, caDist)) * (1.0 - caWet)); }
              lc = mix(lc, vec3(${LAND_BASE.join(', ')}), 0.6 * lNear * (1.0 - caWet));
              vec3 lTone = lc * mix(vec3(${LAND_LIFT.join(', ')}), vec3(${WATER_LIFT.join(', ')}), caWet);
              vec3 lDetail = diffuseColor.rgb / max(diffuse, vec3(0.01));
              diffuseColor.rgb = lTone * mix(lDetail, vec3(1.0), smoothstep(150.0, 600.0, caDist));${m.userData.shrub ? '' : `
              if (wxLawn.g < 1.0 && caDist < 600.0) { // in winter: lush and dried patches, as wrLawn has them in a town
                wrPatch = (wrNoise(mat2(0.8, 0.6, -0.6, 0.8) * vCaPos.xz / 8.0) - 0.5) * (1.0 - smoothstep(150.0, 600.0, caDist));
                if (tpMacro > 0.5 && caDist < 150.0) wrPatch += 0.6 * (wrNoise(mat2(0.6, -0.8, 0.8, 0.6) * vCaPos.xz / 1.7) - 0.5) * (1.0 - smoothstep(60.0, 150.0, caDist));
              }`}
            }
            ${m.userData.shrub ? '' : `else if (caDist < 600.0 && (luv.x < 0.0 || luv.y < 0.0 || luv.x > 1.0 || luv.y > 1.0)) { // a town that the map does not show
              vec2 lx = dFdx(vCaPos.xz), ly = dFdy(vCaPos.xz);
              diffuseColor.rgb *= mix(wrLawn(vCaPos.xz, sqrt(max(dot(lx, lx), dot(ly, ly))), tpMacro), vec3(1.0), smoothstep(150.0, 600.0, caDist));
            }`}${suburb ? `
            float suFar = farOn * smoothstep(${SUBURB.reach.map(v => v.toFixed(1)).join(', ')}, caDist);
            if (suFar > 0.0) { // what no model shows from there: roofs, streets and yards, as many as the land cover map has (farview-math.js SUBURB)
              float built = texture2D(farMap, (vCaPos.xz - farBox.xy) / farBox.zw).r;
              vec2 sq = vCaPos.xz / ${SUBURB.cell.toFixed(1)};
              float n = 0.65 * caNoise(sq + 31.0) + 0.35 * caNoise(sq * 2.7 + 7.3), fine = 1.0 - smoothstep(0.6, 2.5, length(fwidth(sq)));
              float share = mix(built, smoothstep(-0.05, 0.05, n - caQuantile(1.0 - built)), fine) * suFar;
              diffuseColor.rgb = mix(diffuseColor.rgb, vec3(${FAR_BUILT.join(', ')}) * (1.0 + ${SUBURB.vary.toFixed(2)} * fine * (caHash(floor(sq)) - 0.5)), share);
              caGlow = pow(built, 1.5) * suFar; // the lamps between the houses, as farGlow
            }` : ''}
          }` : ''}
          ${far ? `
          if (farOn > 0.0) {
            // open land (fields, lawns, marsh), built up (roofs, roads, car parks) and water by the land cover map;
            // past its box the country goes on as it is at the edge, out of focus (farview-math.js FAR_PAST)
            vec2 fuv = (vCaPos.xz - farBox.xy) / farBox.zw;
            vec2 fc = texture2D(farMap, clamp(fuv, 0.0, 1.0), ${FAR_PAST.blur.built.toFixed(1)} * caPast(fuv, farBox.zw)).rg;
            float fFar = length(vCaPos.xz), fOwn = smoothstep(${FAR_RIM.reach.map(v => v.toFixed(1)).join(', ')}, fFar); // farview-math.js farTone: the skirt's tone where it ends
            diffuseColor.rgb = mix(mix(vec3(${FAR_RIM.open.join(', ')}), vec3(${FAR_OPEN.join(', ')}), fOwn), mix(vec3(${FAR_RIM.built.join(', ')}), vec3(${FAR_BUILT.join(', ')}), fOwn), fc.r);
            caWet = fc.g;
            caGlow = pow(fc.r, 1.5) * (1.0 - fc.g) * smoothstep(${FAR_GLOW.reach.map(v => v.toFixed(1)).join(', ')}, fFar); // farGlow
            caLean = ${FAR_LEAN} * fOwn * (1.0 - fc.g); // farview-math.js farSun: walls, crowns and reeds, seen edge on
          }` : ''}
          ${(land || far) && !m.userData.shrub ? `diffuseColor.rgb *= wrWinter(diffuseColor.rgb, wxLawn, ${land ? 'wrPatch' : '0.0'});` : ''}
          {
            vec2 cuv = (vCaPos.xz - canopyBox.xy) / canopyBox.zw;
            ${far ? 'bool caIn = canopyOn > 0.0; float caBlur = ' + FAR_PAST.blur.woods.toFixed(1) + ' * caPast(cuv, canopyBox.zw); cuv = clamp(cuv, 0.0, 1.0);' : 'bool caIn = canopyOn > 0.0 && cuv.x > 0.0 && cuv.y > 0.0 && cuv.x < 1.0 && cuv.y < 1.0;'}
            // the map is read only where its crowns show
            float cover = caIn && caNear > 0.0 ? texture2D(canopyMap, cuv${far ? ', caBlur' : ''}).r : 0.0; // percent * 2.55 / 255: the cover share
            ${far ? `float over = cover; // from a flat angle crowns close before the ground between them (farview-math.js crownsSeen)
            if (cover > 0.0) { vec3 eye = cameraPosition - vCaPos; cover = 1.0 - pow(1.0 - min(cover, 0.99), 1.0 + min(length(eye.xz) / max(eye.y, 1.0), ${FAR_CLOSE.most.toFixed(1)})); }` : ''}
            ${houses ? '' : `// the floor of a wood is brown with leaves while its crowns are open; a lawn with a few trees stays a lawn. Of the trees
            // that are drawn the leaves lie under their own crowns, and thin out into the grass: tufts stand through, and drifts of all sizes reach out
            float bare = wxWoods[${2 * SORTS.length}].a, lie = ${land ? 'caTrees.r' : '0.0'}, leaf = 0.5;${land ? `
            if (bare > 0.0 && lie > 0.0) {
              float px = max(caPx.x, caPx.y);
              leaf = mix(caNoise(mat2(0.8, 0.6, -0.6, 0.8) * vCaPos.xz / 0.43), 0.5, smoothstep(0.15, 0.5, px));
              float drift = 0.55 * (caNoise(mat2(0.6, -0.8, 0.8, 0.6) * vCaPos.xz / 2.3) - 0.5) * (1.0 - smoothstep(0.8, 2.5, px)) + 0.45 * (caNoise(vCaPos.xz / 9.1 + 5.0) - 0.5) + 0.5 * (leaf - 0.5);
              // the grass picture's own light and dark is the grain of the leaves, and its blades stand through
              float grain = clamp(dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722)) * ${(1 / (0.2126 * LAWN_TONE[0] + 0.7152 * LAWN_TONE[1] + 0.0722 * LAWN_TONE[2])).toFixed(2)}, 0.3, 1.8);
              lie = smoothstep(0.3, 0.85, lie + drift - 0.25 * (grain - 1.0)); leaf = mix(leaf, 2.0 * grain - 1.25, 0.6);
            }` : ''}
            lie = max(lie * step(0.001, bare), smoothstep(0.35, 0.8, cover) * caNear);
            if (bare > 0.0 && lie > 0.0) diffuseColor.rgb = mix(diffuseColor.rgb, vec3(${WXG.LITTER.join(', ')}) * (0.8 + 0.4 * leaf), 0.85 * lie * bare * (1.0 - caWet));`}
            if (caIn && caNear > 0.0) {
              ${far ? `caGlow *= 1.0 - 0.7 * over; caLean *= 1.0 - ${FAR_CLOSE.glow.toFixed(2)} * cover * caNear; caLeaf = cover * caNear;` : ''}
              // crown noise (farview-math.js crownNoise): two octaves of value noise at 9 m, rounded crowns
              vec2 q = vCaPos.xz / 9.0;
              float n = 0.65 * caNoise(q) + 0.35 * caNoise(q * 2.7 + 13.1);
              float detail = 1.0 - smoothstep(0.6, 2.5, length(fwidth(q)));
              ${houses ? `
              vec3 Nw = normalize(vCaNrm);
              float share = cover * (abs(Nw.y) < 0.5 ? 0.75 : 0.35); // walls sink into the trees more than roofs
              float lit = 1.0;` : `
              // above the noise's own (1 - cover) quantile, so the crowns cover the map's share (crownShare); a
              // soft rim, so a crown edge is a gradient and not a cut-out
              float th = caQuantile(1.0 - cover);
              float x = clamp((n - th + 0.05) / 0.1, 0.0, 1.0);
              float crowns = cover <= 0.0 ? 0.0 : cover >= 1.0 ? 1.0 : x * x * (3.0 - 2.0 * x);
              float share = crowns * detail + cover * (1.0 - detail);
              // the sun side of a crown is lit and the far side shaded (the noise falls toward the sun on the lit
              // side), and a crown shades the ground on its far side: one more noise read, 7 m toward the sun
              float lit = 1.0;
              if (detail > 0.0 && cover > 0.0) { // only where a pixel still sees single crowns
                vec2 sq = q + caSun.xz * 0.8;
                float ns = 0.65 * caNoise(sq) + 0.35 * caNoise(sq * 2.7 + 13.1);
                lit += detail * clamp((n - ns) * 2.5, -0.35, 0.35);
                float shade = detail * (1.0 - crowns) * smoothstep(th - 0.03, th + 0.08, ns);
                diffuseColor.rgb *= 1.0 - 0.3 * shade * caNear * (1.0 - caWet);
              }
              ${far ? '' : `// the open ground between the trees of a suburb is roofs, drives and lawn, not all lawn: from afar a
              // little toward a warm grey (UNVERIFIED mean, set by eye), more where there are fewer trees
              diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.16, 0.155, 0.13), 0.2 * (1.0 - cover) * caNear * (1.0 - caWet));`}`}
              // the green of the trees that stand before it (farview-math.js), and not one flat dark mass: crown to crown some lean
              // yellow, some blue-green
              float hv = caHash(floor(vCaPos.xz / 11.0));
              vec3 green = mix(vec3(${CROWN_GREEN[0].join(', ')}), vec3(${CROWN_GREEN[1].join(', ')}), hv);
              green = mix(green, vec3(${CROWN_GREEN[2].join(', ')}), smoothstep(0.75, 1.0, caHash(floor(vCaPos.xz / 23.0) + 7.0)));
              // the season: some gold, some red, some still green, and bare in winter but for the evergreens
              vec4 wood = wxCrown(green, caHash(floor(vCaPos.xz / 11.0) + 3.0), 1.0 - smoothstep(0.35, 1.2, length(fwidth(vCaPos.xz / 11.0))));
              green = mix(wood.rgb, vec3(${WXG.BARE_WOOD.join(', ')}), wood.a) * (0.85 + 0.3 * mix(0.5, n, detail)) * lit;
              diffuseColor.rgb = mix(diffuseColor.rgb, green, share * caNear * (1.0 - caWet));
              wxHold *= 1.0 - 0.75 * share * caNear;
            }
          }
          ${far ? `diffuseColor.rgb = mix(diffuseColor.rgb, vec3(${FAR_WATER.join(', ')}), caWet);` : ''}
          ${land ? `
          { // the streets past campus (tools/web-export/streetmap.py): each texel holds the metres to the nearest street
            // edge, so 2 m texels give a straight, sharp edge at any distance. Over the crowns, so that a street
            // reads as one line; the model's own streets are not in the map
            vec2 suv = (vCaPos.xz - landBox.xy) / landBox.zw;
            if (streetOn > 0.0 && suv.x > 0.0 && suv.y > 0.0 && suv.x < 1.0 && suv.y < 1.0) {
              float sd = (texture2D(streetMap, suv).r * 255.0 - ${STREET.zero.toFixed(1)}) / ${STREET.scale.toFixed(2)};
              float soft = max(0.06, 0.7 * length(vec2(dFdx(sd), dFdy(sd)))); // the edge a pixel wide, across it
              caRoad = smoothstep(-soft, soft, sd);
              diffuseColor.rgb = mix(diffuseColor.rgb, vec3(${STREET.tone.join(', ')}), caRoad);
              wxHold = mix(wxHold, 0.30, caRoad);
              caGlow = smoothstep(${STREET_GLOW.edge.map(v => v.toFixed(1)).join(', ')}, sd) * smoothstep(${STREET_GLOW.reach.map(v => v.toFixed(1)).join(', ')}, length(vCaPos.xz)); // farview-math.js streetGlow
            }
          }` : ''}
          wxHold *= 1.0 - caWet;
          #include <alphamap_fragment>`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
          ${far ? 'roughnessFactor = mix(roughnessFactor, 0.12, caWet); // smooth water mirrors the sky' : ''}`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          ${far ? `if (caLean + caLeaf > 0.0) {
            vec2 toEye = cameraPosition.xz - vCaPos.xz; toEye /= max(length(toEye), 1.0);
            vec2 lean = toEye * caLean + caSun.xz / max(length(caSun.xz), 0.01) * caLeaf * ${FAR_CLOSE.sun.toFixed(2)}; // leaves let it through
            normal = normalize(normal + (viewMatrix * vec4(lean.x, 0.0, lean.y, 0.0)).xyz);
          }` : ''}
          ${houses ? '' : `totalEmissiveRadiance += vec3(${FAR_GLOW.tone.join(', ')}) * caGlow * cityK; // the streets' lamps on the ground`}`)
        // open land keeps the lawn's share of specular light (SURFACES.grass.spec), the same on every ground so no edge shows
        // where the skirt meets the far ground; water keeps all of its reflection. A ground texturize() already
        // shares out (its /*caWet*/ mark) is not cut again
        .replace('#include <aomap_fragment>', far && !sh.fragmentShader.includes('/*caWet*/') ? `#include <aomap_fragment>
          { float caS = mix(${SURFACES.grass.spec.toFixed(2)}, 1.0, caWet); reflectedLight.directSpecular *= caS; reflectedLight.indirectSpecular *= caS; }` : '#include <aomap_fragment>')
        // so do the far streets, which shine as the model's roads do
        .replace('/*caWet*/', ` + (1.0 - tpSpec) * ${land ? 'max(caWet, caRoad)' : 'caWet'}`);
    };
    m.customProgramCacheKey = () => key + { houses: '_canopyH', far: '_canopyF', terrain: suburb ? '_canopyS' : '_canopyT' }[kind];
    m.needsUpdate = true;
  }
  /** The open ground's material: the lawn texture and the land shader the model's own ground has ('terrain'). */
  function lawnGround(m) { m.color.copy(LAWN); texturize(m, 'grass'); canopy(m, 'terrain'); return m; }
  /** Wood that the viewer grows itself (viewer/growntrees.js): the bark texture and the snow of the model's own trunks. */
  function barkWood(m) { texturize(m, 'bark'); return m; }
  /** Give a material the look of its kind (viewer/surfaces.js). */
  function texturize(m, category) {
    const row = surfaceOf(m.name, category, m.userData.surface); if (!row || m.userData.tp) return;
    const cat = m.userData.tp = row.base;
    const roof = cat === 'rooftile'; // its pattern lies on each slope (laySlopes)
    const mixedRoof = roof && !m.map && /^Roof_tile_or_membrane/i.test(m.name);
    if (roof && !mixedRoof && !m.map) fixClayRoofTone(m.name, m.color);
    if (!m.roughnessMap) m.roughness = row.rough;
    if (cat !== 'metal') m.metalness = 0;
    m.envMapIntensity = row.env;
    const isAsphalt = cat === 'asphalt', painted = hasOwnPaint(m.name);
    if (isAsphalt && !m.map && !painted) {
      m.color.multiplyScalar(asphaltGain(m.color)); // viewer/tone.js
    }
    const hasN = row.relief !== undefined, layered = isAsphalt && takesPaintLayers(m.name);
    const mix = row.mix, courses = cat === 'shingle'; // its picture lies on each slope, the way the normal says: along the eave and up
    const flat = row.wear?.recipe === 'flatroof' && m.vertexColors; // some of its points may lie on a flat roof: their colour says so (layFlat)
    const worn = flat || row.wear?.recipe !== 'flatroof' ? RECIPES[row.wear?.recipe] : undefined;
    const pave = flat ? undefined : m.userData.pave = row.pave && paveOf(row.pave);
    m.onBeforeCompile = sh => {
      sh.uniforms.tpMap = { value: texFor(row) };
      sh.uniforms.tpScale = { value: 1 / (row.size ?? PICTURES[row.picture].size) };
      sh.uniforms.tpK = { value: row.k };
      if (pave) sh.uniforms.tpPave = { value: new THREE.Vector3(...pave) };
      // a drawn pattern has no large-scale variation to mix in: at 0.13 scale its blocks would show 1.5 m wide
      sh.uniforms.tpMacro = row.drawn ? { value: 0 } : macroUniform;
      sh.uniforms.tpMixedRoof = { value: mixedRoof ? 1 : 0 };
      if (hasN) { sh.uniforms.tpNMap = { value: nrmFor(row) }; sh.uniforms.tpNStr = { value: row.relief }; }
      if (layered) Object.assign(sh.uniforms, paintUniforms);
      sh.uniforms.tpWarm = { value: new THREE.Vector4(...row.warm) }; // [1, 1, 1, 0] leaves the colour as it is
      sh.uniforms.tpSky = { value: row.sky }; // a uniform, not baked into the source: the kinds share programs
      sh.uniforms.tpSpec = { value: row.spec };
      if (worn) sh.uniforms.tpAge = { value: new THREE.Vector4(...Array.from({ length: 4 }, (_, i) => row.wear[worn.numbers[i]] ?? 0)) };
      sh.uniforms.wxMat = { value: new THREE.Vector4(...weatherOf(m.name, row)) };
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', `#include <common>\nvarying vec3 vTpPos; varying vec3 vTpNrm;${roof ? ' attribute vec3 roof; varying vec3 vRoof;' : ''}${pave ? ` ${PAVE_VERTEX.head}` : ''}`)
        .replace('#include <begin_vertex>', `#include <begin_vertex>${roof ? '\n          vRoof = roof;' : ''}${pave ? PAVE_VERTEX.main : ''}
          vec4 tpW = vec4(transformed, 1.0); vec3 tpN = objectNormal;
          #ifdef USE_INSTANCING
            tpW = instanceMatrix * tpW;
            tpN = mat3(instanceMatrix) * (tpN / vec3(dot(instanceMatrix[0].xyz, instanceMatrix[0].xyz), dot(instanceMatrix[1].xyz, instanceMatrix[1].xyz), dot(instanceMatrix[2].xyz, instanceMatrix[2].xyz)));
          #endif
          vTpPos = (modelMatrix * tpW).xyz;
          vTpNrm = normalize(mat3(modelMatrix) * tpN); // its side where it stands: a trunk turned by a quarter showed streaks across it`);
      // objectNormal is declared by beginnormal_vertex, which runs before begin_vertex
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
          varying vec3 vTpPos; varying vec3 vTpNrm;
          uniform sampler2D tpMap; uniform float tpScale; uniform float tpK; uniform float tpMacro;
          uniform float tpMixedRoof; uniform vec4 tpWarm; uniform float tpSky; uniform float tpSpec;
          ${hasN ? 'uniform sampler2D tpNMap; uniform float tpNStr;' : ''}
          float tpH = 0.5;
          float tpTile = 1.0;
          ${layered ? `uniform sampler2D pMap[${PAINT_MAX}]; uniform vec4 pBox[${PAINT_MAX}]; uniform int pN;` : ''}
          ${worn ? `uniform vec4 tpAge; float tpWear = 0.0;${WEAR_GLSL}` : mix || pave ? NOISE_GLSL : ''}${mix ? `float tpSlow = 0.5;${MIX_GLSL}` : ''}${flat ? `
          #ifdef USE_COLOR_ALPHA
            #define WR_WAY vColor.a
          #else
            #define WR_WAY 1.0
          #endif` : ''}
          ${roof ? ROOF_GLSL : ''}${pave ? PAVE_GLSL : ''}
          ${roof ? '' : courses ? SLOPE_GLSL : `vec3 tpW; // the share of each side${TRIPLANAR_GLSL}${hasN ? RELIEF_GLSL : ''}`}`)
        .replace('#include <map_fragment>', `#include <map_fragment>
          {
            if (tpMixedRoof > 0.5) {
              // The Blender roof material uses terracotta on slopes, membrane on flat runs and stucco on risers.
              // The flattened glTF has one material, so select each finish from the world normal.
              float up = normalize(vTpNrm).y;
              float wall = 1.0 - smoothstep(0.40, 0.48, up);
              // LiDAR hips include shallow triangles along their crests. Reserve the membrane for level runs.
              float membrane = smoothstep(0.99995, 0.999995, up);
              tpTile = (1.0 - wall) * (1.0 - membrane);
              diffuseColor.rgb = mix(mix(vec3(${CLAY_ROOF_TONE.join(', ')}), vec3(0.74, 0.73, 0.69), wall),
                                     vec3(0.45, 0.445, 0.425), membrane);
            }
            ${roof ? `
            float lay = step(0.5, vRoof.z); // 1 on a slope, 0 on a level or small part (viewer/roof-math.js)
            vec2 rq = vRoof.xy * ROOF_TILE; vec4 t4 = texture2D(tpMap, rq);
            tpH = mix(0.5, t4.a, lay * tpTile);
            vec3 t = mix(vec3(1.0), t4.rgb * 2.7, lay) * clayTone(mix(vTpPos.xz * 4.0, rq, lay), lay);` : `
            ${courses ? 'vec2 p = tpSlope(normalize(vTpNrm)), dx = dFdx(p), dy = dFdy(p);' : 'vec3 p = vTpPos * tpScale, dx = dFdx(p), dy = dFdy(p); tpW = tpShares(normalize(vTpNrm));'}
            ${flat ? `bool bare = WR_WAY < ${FLAT}${courses ? '' : ' && tpMacro < 0.5'}; if (bare) tpTile = 0.0; // a membrane has no shingles; and a phone reads no picture for it, which pays for its wear` : ''}
            ${mix ? 'vec2 at = mixPlane(vTpPos, vTpNrm); tpSlow = wrNoise(at / 23.0 + 7.0);' : ''}
            vec4 t4 = ${flat ? 'bare ? vec4(1.0) : ' : ''}${mix ? 'mixRead(tpMap, at, tpScale, tpSlow, tpMacro)' : courses ? 'textureGrad(tpMap, p, dx, dy)' : 'tpSample(p, tpW, dx, dy)'};
            tpH = mix(0.5, t4.a, tpTile);
            vec3 t = ${mix ? 't4.rrr' : 't4.rgb'};
            ${mix ? '' : courses ? 't *= tpTab(p, dx, dy);' : 'if (tpMacro > 0.5) t = mix(t, tpSample(p * 0.13 + 0.37, tpW, dx * 0.13, dy * 0.13).rgb, 0.35);'}
            t *= 2.7; // textures are normalised to a mid-grey mean (sRGB 160 ~ linear 0.37)`}
            ${mix ? `float px = sqrt(max(dot(dx, dx), dot(dy, dy))) / tpScale, tone = 1.0 + 0.55 * (tpSlow - 0.5);${painted ? `
            vec3 own = diffuseColor.rgb; float rolled = 0.35; // where nothing says how the wheels go
            #if defined( USE_COLOR ) || defined( USE_COLOR_ALPHA )
              own *= vColor.rgb;
            #endif
            #ifdef USE_COLOR_ALPHA
              rolled = 1.0 - vColor.a;
            #endif
            float ownL = dot(own, vec3(0.2126, 0.7152, 0.0722)), paint = smoothstep(${SHEET.paint[0]}, ${SHEET.paint[1]}, ownL), inked = paint, rise = length(vec2(dFdx(ownL), dFdy(ownL))) / px; // the sheet's slope, per metre
            if (ownL > ${SHEET.asphalt}) { // lighter than any asphalt: paint, which fills the grain
              float near = 1.0 - smoothstep(0.02, 0.05, px); // near by, the soft rim of a paint sheet is a step on the grain
              paint = mix(paint, smoothstep(0.25, 0.29, ownL + 0.16 * (0.65 - t4.b) * smoothstep(0.2, 0.26, ownL)), near);
              vec3 rim = own * mix(1.0, mix(${SHEET.asphalt}, clamp(ownL + 0.035 * rise, 0.35, 0.95), paint) / ownL, near); inked = paint;
              diffuseColor.rgb *= rim / max(own, vec3(0.02)); own = rim;
              float bare = paint * mixBare(at, t4.b, tpSlow, rolled, px); paint -= bare;
              diffuseColor.rgb *= mix(vec3(1.0), vec3(0.135, 0.13, 0.125) / max(own, vec3(0.02)), bare);
              t = mix(t, mix(vec3(1.0), t, 0.16), paint); tone = mix(tone, 1.0, paint);
            }
            diffuseColor.rgb *= mix(min(1.0, ${ASPHALT.high} / clamp(ownL, 0.01, ${SHEET.asphalt})), 1.0, inked); // viewer/tone.js sheetGain` : ''}
            diffuseColor.rgb *= tone;` : ''}
            diffuseColor.rgb *= mix(vec3(1.0), t, tpK * tpTile);
            ${pave ? 'diffuseColor.rgb *= walkLook(vTpPos.xz, dx.xz / tpScale, dy.xz / tpScale, vPave, normalize(vTpNrm).y, tpMacro > 0.5);' : ''}
            {
              float l = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722)), desat = tpWarm.w;
              ${painted ? `
                // a surface with its own paint sheet: coloured paint (yellow lines, red letters) keeps its colour
                float chroma = max(diffuseColor.r, max(diffuseColor.g, diffuseColor.b)) - min(diffuseColor.r, min(diffuseColor.g, diffuseColor.b));
                desat *= 1.0 - smoothstep(0.15, 0.45, chroma / max(l, 0.001));` : ''}
              diffuseColor.rgb = mix(diffuseColor.rgb, vec3(l), desat) * tpWarm.rgb;
            }
            ${worn && !flat ? `if (${worn.phone ? 'true' : 'tpMacro > 0.5'}) {
              vec2 rx = dFdx(vTpPos.xz), ry = dFdy(vTpPos.xz);
              float px = sqrt(max(dot(rx, rx), dot(ry, ry))); vec2 k = ${worn.call};
              diffuseColor.rgb *= k.x; tpWear = k.y;
            }` : ''}
            ${layered ? `
            for (int i = 0; i < ${PAINT_MAX}; i++) {
              if (i >= pN) break;
              vec2 uv = (vTpPos.xz - pBox[i].xy) / pBox[i].zw;
              if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) continue;
              vec4 pc;
              // sampler arrays need constant indices in GLSL
              ${Array.from({ length: PAINT_MAX }, (_, k) => `${k ? 'else ' : ''}if (i == ${k}) pc = texture2D(pMap[${k}], uv);`).join(' ')}
              diffuseColor.rgb = mix(diffuseColor.rgb, pc.rgb * mix(1.0, t.r, 0.25), pc.a${mix ? ' * (pc.a > 0.0 ? 1.0 - mixBare(at, t4.b, tpSlow, 0.0, px) : 1.0)' : ''});
            }` : ''}
          }`)
        .replace('#include <color_fragment>', `#include <color_fragment>${flat ? `
          if (WR_WAY < ${FLAT}) {
            vec2 rx = dFdx(vTpPos.xz), ry = dFdy(vTpPos.xz);
            float px = sqrt(max(dot(rx, rx), dot(ry, ry))); vec4 k = ${worn.call};
            diffuseColor.rgb = k.rgb; tpWear = k.a;
          }` : ''}`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
          roughnessFactor = clamp(roughnessFactor * (0.9 + 0.25 * (1.0 - tpH))${worn ? ' + tpWear' : ''}, 0.04, 1.0);`)
        .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
          iblIrradiance *= tpSky;`)
        .replace('#include <aomap_fragment>', `#include <aomap_fragment>
          { float tpS = mix( tpSpec/*caWet*/, 1.0, wxGloss ); reflectedLight.directSpecular *= tpS; reflectedLight.indirectSpecular *= tpS; }`)
        .replace('#include <normal_fragment_maps>', (hasN ? '#define LAMP_FACE nonPerturbedNormal // where a lamp only grazes, the face counts and not its relief (lamp-glsl.js)\n' : '') + (roof ? `#include <normal_fragment_maps>
          {
            float fade = ${FADE} * tpTile; vec2 p = vRoof.xy * ROOF_TILE, dx = dFdx(p), dy = dFdy(p);
            if (vRoof.z > 0.5 && fade > 0.0) {
              // the tile's relief in the slope's own frame: along the eave, down the slope, out of the roof
              vec3 Nw = normalize(vTpNrm), Tw = normalize(vec3(Nw.z + 1e-6, 0.0, -Nw.x)), tn = textureGrad(tpNMap, p, dx, dy).xyz * 2.0 - 1.0;
              vec3 Nb = normalize(Tw * tn.x + cross(Tw, Nw) * tn.y + Nw * tn.z);
              normal = normalize(normal + mat3(viewMatrix) * (Nb - Nw) * tpNStr * fade);
            }
          }` : hasN && courses ? `#include <normal_fragment_maps>
          {
            vec3 Nw = normalize(vTpNrm); vec2 p = tpSlope(Nw), dx = dFdx(p), dy = dFdy(p); float fade = ${FADE} * tpTile;
            if (fade > 0.0) {
              vec3 tn = textureGrad(tpNMap, p, dx, dy).xyz * 2.0 - 1.0, Tw = vec3(tpEave(Nw), 0.0).xzy;
              normal = normalize(normal + mat3(viewMatrix) * (normalize(Tw * tn.x + cross(Nw, Tw) * tn.y + Nw * tn.z) - Nw) * tpNStr * fade);
            }
          }` : hasN ? `#include <normal_fragment_maps>
          {
            float fade = ${FADE}; vec3 p = vTpPos * tpScale${mix ? ' + vec3(2.3, 0.0, -1.7) * tpSlow' : ''}, dx = dFdx(p), dy = dFdy(p);
            if (fade * tpTile > 0.0) { // no relief is left past it: nothing to read
              vec3 Nw = normalize(vTpNrm);
              normal = normalize(normal + mat3(viewMatrix) * (tpRelief(Nw, p, tpW, dx, dy) - Nw) * tpNStr * fade * tpTile);
            }
          }` : '#include <normal_fragment_maps>'));
    };
    // One program per shader text, not per category: what differs by category is in uniforms (the warmth too), and
    // materials with the same key share a program, each with its own uniforms. A program per category made a visit
    // in the lite profile build 62 programs, 37 to 40 this way (iOS Simulator); each is a link to wait for (#323).
    m.customProgramCacheKey = () => 'tp' + (hasN ? '_n' : '') + (layered ? '_layers' : '') + (painted ? '_painted' : '') + (roof ? '_roof' : '') + (pave ? '_pave' : '') + (worn ? '_' + row.wear.recipe : '') + (courses ? '_courses' : '') + (mix ? '_mix' : '');
    m.needsUpdate = true;
  }

  return { water, macroUniform, texturize, canopy, setPaint, setChart, setLand, readStreets, onStreet, lawnGround, barkWood };
}

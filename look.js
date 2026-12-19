// Look and performance layer for the campus viewer: sky + image-based light, a sun that can be
// moved to any real position, shadows redrawn only when they change, ACES filmic tone mapping, fog,
// ambient occlusion, world-space CC0 textures per material category, painted lot markings,
// screen-size culling (cheap LOD), adaptive resolution and the quality levels.
import * as THREE from 'three';
import { Sky } from 'three/addons/objects/Sky.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { fixTone, finishMetal, fixClayRoofTone, CLAY_ROOF_TONE } from './viewer/tone.js';
import { crownLook } from './trees.js';
import { fixCat, isSeeThroughSolid, isClearGlass, isDarkGlass } from './viewer/cat.js';
import { inVolume, nearVolumes, packVolumes, VOL_TEX_W, GLASS_GROW, SHELL_GRACE } from './viewer/rooms-math.js';
import { acesFilmic, toSrgb, hazeColours, ACES_IN, ACES_OUT, invert3, glslMat3, HAZE_END } from './viewer/haze-math.js';
import { CANOPY, FARCOVER, FAR_OPEN, FAR_BUILT, FAR_WATER, LAND_LIFT, LAND_BASE, CROWN_GREEN, LEAF_DEEP, LEAF_MID, NOISE_Q, LANDMARKS, towerTop, TOWER_UNIT, TOWER_BLOCK, FACADES, FACADE_MEAN, FACET, GAP } from './viewer/farview-math.js';
import { latLonToLocal } from './viewer/geo.js';
import { shadowHalf, shadowReach, shadowMoves } from './viewer/shadow-math.js';
import { nearestLamps, onePerPost } from './viewer/lamp-math.js';
import { canvasTexture } from './viewer/canvas-texture.js';
import { BRICK, HERRING, PAVER, herringbonePixels, paverPixels } from './viewer/pavers-math.js';
import { RIB, ribPixels } from './viewer/ribs-math.js';
export { fixTone, fixCat };

// --- haze (aerial perspective) for every material that takes fog: see haze-math.js transmittance ---
// Fog is measured along the line of sight (not view depth, which left the sides of a wide view clearer),
// keeps a slower far term so the far ground and the skyline stay faintly in view, and takes its colour from
// the sky's horizon in the direction looked at: away + tint * ((1 + cos a) / 2)^power, a the angle to the
// sun's bearing. The three values below are shared by reference with every built-in material (uniform
// values that are plain objects survive three's per-material uniform copy), so changing them needs no
// recompile; look.js sets them when the sun moves.
export const HAZE_RGB = [0, 0.38, 0.66]; // the far haze's length in green and blue is shorter by these shares
export const HAZE = {
  tint: { value: { x: 0, y: 0, z: 0 } },     // toward-the-sun horizon colour minus the away colour (screen sRGB)
  sun: { value: { x: 0, y: 0, z: -1 } },     // the sun's bearing as a horizontal unit vector (world); y: see applyHaze
  shape: { value: { x: 0.7, y: 24000, z: 4, w: 1 } }, // far amount, far length in red (m), tint power, HAZE_RGB share
};
// The sun's shadow box is a square turned toward the sun: where it ends, every shadow past it stopped on one
// straight line across the ground (a dead-straight diagonal seen from above). Shadows fade out over the box's
// outer 5 % instead, on a wavy line, so nothing marks where the box ends. Same lookups, no extra cost.
{
  const tail = '\t\treturn mix( 1.0, shadow, shadowIntensity );\n\t}\n\tvec2 cubeToUV';
  const c = THREE.ShaderChunk.shadowmap_pars_fragment;
  if (c.includes(tail)) THREE.ShaderChunk.shadowmap_pars_fragment = c.replace(tail, `\t\tvec2 sbE = min(shadowCoord.xy, 1.0 - shadowCoord.xy);
\t\tfloat sbW = 0.012 * sin(shadowCoord.x * 41.0 + shadowCoord.y * 13.0) * sin(shadowCoord.y * 33.0 - shadowCoord.x * 9.0);
\t\treturn mix( 1.0, shadow, shadowIntensity * smoothstep(0.0, 0.05, min(sbE.x, sbE.y) + sbW - 0.012) );\n\t}\n\tvec2 cubeToUV`);
}
// The one lawn colour of the open ground, every untextured lawn and the skirt (a September lawn, UNVERIFIED, set
// by eye); the land shader (canopy 'terrain') then gives each its tone by position
const LAWN = new THREE.Color().setHSL(0.22, 0.4, 0.27);
const LAWN_NEAR = [0.8, 1, 0.65]; // linear gain on the land tone near the camera (see canopy: UNVERIFIED, matched to the photos)
THREE.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\n\tvarying float vFogDepth;\n\tvarying vec3 vFogPos;\n#endif';
THREE.ShaderChunk.fog_vertex = '#ifdef USE_FOG\n\tvFogDepth = - mvPosition.z;\n\tvFogPos = mvPosition.xyz;\n#endif';
THREE.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG
  uniform vec3 fogColor; uniform float fogDensity;
  uniform vec3 hazeTint; uniform vec3 hazeSun; uniform vec4 hazeShape;
  varying float vFogDepth; varying vec3 vFogPos;
  // three's ACES filmic and sRGB encoding (haze-math.js acesFilmic, toSrgb) and their inverses (acesFilmicInverse)
  vec3 hzOut( vec3 c ) {
    c = ${glslMat3(ACES_IN)} * ( c * hazeSun.y / 0.6 );
    c = ( c * ( c + 0.0245786 ) - 0.000090537 ) / ( c * ( 0.983729 * c + 0.4329510 ) + 0.238081 );
    c = clamp( ${glslMat3(ACES_OUT)} * c, 0.0, 1.0 );
    return mix( c * 12.92, 1.055 * pow( c, vec3( 1.0 / 2.4 ) ) - 0.055, step( vec3( 0.0031308 ), c ) );
  }
  vec3 hzIn( vec3 d ) {
    vec3 y = mix( d / 12.92, pow( ( d + 0.055 ) / 1.055, vec3( 2.4 ) ), step( vec3( 0.04045 ), d ) );
    y = clamp( ${glslMat3(invert3(ACES_OUT))} * y, 0.0, 0.999 );
    vec3 a = 1.0 - 0.983729 * y, b = 0.0245786 - 0.4329510 * y, c = - ( 0.000090537 + 0.238081 * y );
    vec3 v = ( - b + sqrt( max( b * b - 4.0 * a * c, 0.0 ) ) ) / ( 2.0 * a );
    return ${glslMat3(invert3(ACES_IN))} * v * 0.6 / hazeSun.y;
  }
#endif`;
THREE.ShaderChunk.fog_fragment = `#ifdef USE_FOG
  {
    float fogDist = length( vFogPos );
    // the far haze clears red light more slowly than blue, so far ridges and towers turn blue-grey (HAZE_RGB)
    vec3 fogLen = max( hazeShape.y, 1.0 ) * ( 1.0 - hazeShape.w * vec3( 0.0, ${HAZE_RGB[1]}, ${HAZE_RGB[2]} ) );
    vec3 fogT = max( vec3( exp( - fogDensity * fogDensity * fogDist * fogDist ) ), hazeShape.x * exp( - fogDist / fogLen ) * ( 1.0 - smoothstep( ${HAZE_END[0].toFixed(1)}, ${HAZE_END[1].toFixed(1)}, fogDist ) ) );

    vec3 fogW = ( vec4( vFogPos, 0.0 ) * viewMatrix ).xyz; // view to world direction
    float fogH = length( fogW.xz );
    float fogA = fogH > 1e-6 ? 0.5 + 0.5 * dot( fogW.xz / fogH, hazeSun.xz ) : 0.5;
    vec3 fogTint = hazeTint * pow( fogA, hazeShape.z ); // toward the sun; in screen colours on every quality level
    // High draws to a linear target that the output pass tone maps and encodes afterwards (hazeSun.y is then the
    // exposure): mix as the screen does, after both, and undo them, so every quality level shows the same haze
    if ( hazeSun.y > 0.0 ) gl_FragColor.rgb = hzIn( mix( hzOut( fogColor ) + fogTint, hzOut( gl_FragColor.rgb ), fogT ) );
    else gl_FragColor.rgb = mix( fogColor + fogTint, gl_FragColor.rgb, fogT );
  }
#endif`;
for (const lib of Object.values(THREE.ShaderLib)) {
  if (lib.uniforms?.fogColor) Object.assign(lib.uniforms, { hazeTint: HAZE.tint, hazeSun: HAZE.sun, hazeShape: HAZE.shape });
}

/** A tile of blocks (PAVER or BRICK, viewer/pavers-math.js) as a repeating, mipmapped sRGB texture. */
function blockTexture(def, pixels = paverPixels) {
  const t = new THREE.DataTexture(pixels(def), def.px, def.px);
  t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8;
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true;
  t.needsUpdate = true;
  return t;
}
/** The ribbed precast tile (viewer/ribs-math.js) as a repeating, mipmapped sRGB texture. */
function ribTexture() {
  const t = new THREE.DataTexture(ribPixels(), RIB.px, RIB.px);
  t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8;
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true;
  t.needsUpdate = true;
  return t;
}

// the categories a walk's first view needs at once (the start plaza's paving, beds and walls); on the lite profile the
// others load after the walk can start (createLook holdTextures), so a slow phone's wire carries the start square first
const FIRST_CATS = new Set(['pavers', 'stone', 'mulch', 'plaster', 'concrete', 'brick']);

// metres per texture repeat, and how strongly the texture modulates the model's own colour
const CATS = {
  asphalt: { file: 'asphalt', size: 3.5, k: 0.8 },
  concrete: { file: 'concrete', size: 2.5, k: 0.7 },
  // drawn in code too: the macro mix of the old photo texture drew bricks 2 m long on every wall, which read as planks
  brick: { draw: () => blockTexture(BRICK), size: BRICK.size, k: 0.9 },
  plaster: { file: 'plaster', size: 3, k: 0.6 },
  rooftile: { file: 'rooftile', size: 2, k: 0.9 },
  pavers: { draw: () => blockTexture(PAVER), size: PAVER.size, k: 0.85 }, // drawn in code (viewer/pavers-math.js)
  // pavers named herringbone (the Alumni Green plaza): the same pavers in herringbone; every other table reads 'pavers'
  herringbone: { draw: () => blockTexture(HERRING, herringbonePixels), size: HERRING.size, k: 0.85 },
  ribbed: { draw: ribTexture, size: RIB.size, k: 0.6 }, // Student Center precast ribs, drawn in code (viewer/ribs-math.js)
  grass: { file: 'grass', size: 2.4, k: 0.9 },
  turf: { file: 'grass', size: 1.4, k: 0.45 }, // artificial turf: finer and more even than lawn, and it carries painted lines
  mulch: { file: 'mulch', size: 1.6, k: 0.9 },
  gravel: { file: 'gravel', size: 1.5, k: 0.8 },
  stone: { file: 'stone', size: 1.8, k: 0.6 },
  metal: { file: 'metal', size: 1, k: 0.35 },
  wood: { file: 'wood', size: 1.2, k: 0.7 },
  bark: { file: 'bark', size: 1.0, k: 0.8 },
};
const ROUGH = { asphalt: 0.92, concrete: 0.85, brick: 0.88, plaster: 0.9, ribbed: 0.9, rooftile: 0.75, pavers: 0.85, grass: 1, turf: 0.9, mulch: 1, gravel: 0.95, stone: 0.7, metal: 0.45, wood: 0.8, bark: 0.95 };
// relief strength from each texture's displacement (alpha channel); fades out by 80 m
const BUMP = { asphalt: 0.35, concrete: 0.3, brick: 1.4, plaster: 0.12, ribbed: 1.4, rooftile: 1.5, pavers: 1.1, grass: 0.8, turf: 0.4, mulch: 1.2, gravel: 1.1, stone: 0.5, metal: 0.1, wood: 0.5, bark: 2 };
// image-based (sky) reflection: rough ground and masonry reflect little of it
// the sky's diffuse light on a category, times scene.environmentIntensity (three.js r170 lights every material by
// that, not by envMapIntensity, so ENV below shapes only reflections of a material's own envMap). White stucco in
// shade is lit almost only by the sky (UNVERIFIED, set by measuring the plaza arcade against Joe's photos)
const SKY_FILL = { plaster: 1.3, ribbed: 1.3 };
// share of the specular light (sun glint and sky sheen) a category keeps. Grass blades, bark mulch and porous paving
// shade their own facets, so seen low they show far less sheen than one smooth rough surface: in full, a sunlit lawn
// at eye level read pale and grey-green (saturation 0.40, Joe's campus photos 0.52 to 0.59) and paving went
// cream toward the sun (#227). UNVERIFIED shares, set by eye against those photos; open water keeps its reflection
export const SPEC = { grass: 0.3, mulch: 0.3, gravel: 0.6, concrete: 0.6, pavers: 0.6 };
const ENV = { asphalt: 0.22, concrete: 0.28, pavers: 0.28, grass: 0.3, turf: 0.3, mulch: 0.25, gravel: 0.25, stone: 0.4, plaster: 0.45, ribbed: 0.45, brick: 0.4, rooftile: 0.5, metal: 1, wood: 0.45, bark: 0.3 };
// tangent-space normal maps (ambientCG NormalGL, CC0) for these categories, applied triplanar; strength
const NRM = { asphalt: 0.8, concrete: 0.7, plaster: 0.6, rooftile: 1, grass: 0.8, turf: 0.4, mulch: 1, gravel: 1, wood: 0.7, bark: 1.2 };
// slight colour warmth per category, applied after texturing (sky-lit shade otherwise reads blue)
// [r, g, b, desaturation]; plaster keeps its own colour (cream and white stucco) and only loses the sky-blue cast
const WARM = { brick: [1.22, 1.18, 1.14, 0], asphalt: [1.04, 1.0, 0.92, 0.55], concrete: [1.05, 1.0, 0.92, 0.55], pavers: [1.04, 1.0, 0.94, 0.55], plaster: [1, 1, 1, 0], ribbed: [1, 1, 1, 0] }; // white stucco is white: the sun makes it warm, a yellow base made the sky-lit shade green

export const QUALITY = {
  low: { pixelRatio: 1, shadows: 0, ao: false, cull: 0.02, tex: true, macro: false, lamps: 4 },
  medium: { pixelRatio: 1.5, shadows: 2048, ao: false, cull: 0.008, tex: true, macro: true, lamps: 6 },
  high: { pixelRatio: 2, shadows: 4096, ao: true, cull: 0.003, tex: true, macro: true, lamps: 8 },
};
const COARSE = matchMedia('(pointer: coarse)').matches;
// indirect light inside a building with rooms (linear, warm white), before ambientFactor: see interiorLight()
const INTERIOR_LIGHT = 0.6;
// light in a rough interior (a volume made from a footprint, rooms.json `rough`): no sun (its shell's single-sided
// walls cast no shadow it can trust), the sky's share left deep inside and the metres in from its walls over which it
// falls to that, and the share of the electric light (see interiorLight)
const IN_DAY = 0.25, IN_FALL = 2.5, IN_LAMP = 0.5;
const MIN_SCALE = 0.5; // lowest resolution scale the governor may use while the view moves
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const FILLER = /^(WS62_crown_|MID_street_trunk|Icosphere\.?001$)/; // far-field filler; glTF names drop the dot
// the night sky's light dome is strongest toward Midtown Manhattan (40.754 N, 73.984 W): bearing 124 degrees
// from the campus, as a horizontal unit vector in the viewer frame (x east, -z north)
const GLOW_DIR = [Math.sin(124 * Math.PI / 180), 0, -Math.cos(124 * Math.PI / 180)];
// tree sway (leaf materials): the clock in seconds, and the strength (0 off, as under reduced motion)
const CALM = matchMedia('(prefers-reduced-motion: reduce)');
const SWAY = { time: { value: 0 }, k: { value: CALM.matches ? 0 : 1 } };
CALM.addEventListener?.('change', () => { SWAY.k.value = CALM.matches ? 0 : 1; }); // followed live
const CITY = { value: 0 }; // city lights after dark, 0 by day to 1 at night (shared by the materials that show them)
// the sunset glint on the skyline's glass: the low sun's colour times how strongly it shows (0 unless the sun is low in the west)
const GLINT = { value: new THREE.Color(0, 0, 0) };
// the second lobe of the night sky's light dome: Newark and its airport (40.735 N, 74.164 W), bearing 168 degrees
const GLOW_DIR2 = [Math.sin(168 * Math.PI / 180), 0, -Math.cos(168 * Math.PI / 180)];
const CROWN = crownLook(new THREE.MeshStandardMaterial({ color: '#76823f', roughness: .95 })); // the context model's sphere crowns

/** `onChange` is called when something drawn changed without the camera moving (a texture arrived). */
export function createLook(renderer, scene, camera, onChange = () => {}) {
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.9; // a bright September afternoon, not dusk (UNVERIFIED, set by eye)
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  // --- sky and sun. setSun() moves the sun; the caller supplies a real solar position ---
  const sky = new Sky(); sky.scale.setScalar(18000); sky.material.fog = false;
  const u = sky.material.uniforms;
  u.turbidity.value = 2.2; u.rayleigh.value = 2.2; u.mieCoefficient.value = 0.004; u.mieDirectionalG.value = 0.82; // a clear blue zenith over a paler horizon (UNVERIFIED, set by eye)
  const sunDir = new THREE.Vector3(0, 1, 0);
  scene.add(sky);
  const HORIZON = new THREE.Color('#c6d4e1');
  // aerial perspective: about 15% haze at 1.5 km and 25% at 2 km on a clear afternoon; the far term
  // (HAZE.shape) takes over past about 4 km. Its colour is read off the sky (sampleHorizon)
  // the look's own fog: renderPlain lends the scene's slot out, so the haze is always set on this object and the
  // slot is given it back, whatever happened while it was lent
  const FOG = new THREE.FogExp2(HORIZON, 0.00027);
  scene.fog = FOG;
  scene.background = HORIZON;

  // image-based light from the same sky (gives glass and metal something to reflect)
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene(); const envSky = new Sky(); envSky.scale.setScalar(1000);
  Object.assign(envSky.material.uniforms, THREE.UniformsUtils.clone(u));
  envScene.add(envSky);
  // --- the night sky: the glow of the region's lights (stronger toward New York) over a dark blue zenith, and
  // the moon's light, added to the sky shader. Above Montclair the night sky is never black: the light dome of
  // the New York area lights it from below (UNVERIFIED colours and strengths, set by eye). The environment sky
  // gets it too, so night reflections and the haze colour (sampleHorizon) follow ---
  const NIGHT_SKY = { nightK: { value: 0 }, glowDir: { value: new THREE.Vector3(...GLOW_DIR) }, moonK: { value: 0 } };
  for (const m of [sky.material, envSky.material]) {
    Object.assign(m.uniforms, NIGHT_SKY);
    m.fragmentShader = m.fragmentShader
      .replace('uniform vec3 up;', 'uniform vec3 up;\nuniform float nightK; uniform vec3 glowDir; uniform float moonK;')
      .replace('gl_FragColor = vec4( retColor, 1.0 );', `
        if ( nightK > 0.0 ) {
          float nEl = max( direction.y, 0.0 );
          vec2 nH = direction.xz; float nL = length( nH );
          vec2 nD = nL > 1e-4 ? nH / nL : vec2( 0.0 );
          // two lobes: Manhattan (wide, strongest) and Newark with its airport, south of it
          // a broad glow toward Manhattan, a bright core over it and one over Newark, 44 degrees apart: two
          // peaks with a dip between (each core falls to half within about 15 degrees)
          float nM = max( dot( nD, glowDir.xz ), 0.0 ), nN = max( dot( nD, vec2( ${GLOW_DIR2[0].toFixed(4)}, ${GLOW_DIR2[2].toFixed(4)} ) ), 0.0 );
          float nToward = 0.5 * pow( nM, 1.5 ) + 0.5 * pow( nM, 20.0 ) + 0.45 * pow( nN, 20.0 ); // sky-math.js domeShape
          float nLow = exp( - nEl / ( 0.09 + 0.05 * nToward ) );                      // the dome stands higher over the cities
          vec3 nCol = vec3( 0.0035, 0.0055, 0.0125 ) * ( 1.0 + 1.5 * moonK )          // zenith: dark blue, brighter under a full moon
                    + vec3( 0.03, 0.021, 0.014 ) * nLow * ( 0.55 + 1.9 * nToward ); // light dome, warm, mostly east
          // three's sky never darkens at night (its night fade expects the sun 450 km away; this viewer passes a
          // unit vector, as three's own example does): its grey-brown night is dimmed under the glow
          retColor = retColor * ( 1.0 - 0.88 * nightK ) + nightK * nCol;
        }
        gl_FragColor = vec4( retColor, 1.0 );`);
  }
  // --- fair-weather clouds on the visible sky (not the environment sky): sparse soft cumulus on a flat layer, four
  // octaves of value noise, thinning to nothing toward the horizon, brightest toward the sun, warm when the sun is
  // low, dimmed with the sky at night. Still: they do not drift. Off on Low (CLOUDS.cloudK). UNVERIFIED look, set by eye ---
  const CLOUDS = { cloudK: { value: 1 }, cloudWarm: { value: 0 }, skyCap: { value: 0.6 } };
  Object.assign(u, CLOUDS);
  sky.material.fragmentShader = sky.material.fragmentShader
    .replace('uniform vec3 up;', `uniform vec3 up;
      uniform float cloudK; uniform float cloudWarm; uniform float skyCap;
      float clHash( vec2 p ) { return fract( sin( dot( p, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ); }
      float clNoise( vec2 p ) {
        vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f );
        return mix( mix( clHash( i ), clHash( i + vec2( 1.0, 0.0 ) ), f.x ), mix( clHash( i + vec2( 0.0, 1.0 ) ), clHash( i + 1.0 ), f.x ), f.y );
      }`)
    .replace('if ( nightK > 0.0 ) {', `// a deeper blue up from the horizon than three's sky gives at this exposure: pale haze only in the lowest
        // 4 to 6 degrees, then a clear blue that deepens upward (the horizon, which the haze takes its colour from,
        // stays as it is). UNVERIFIED, set by eye
        // three's sky is so bright near the horizon that a tint alone stays white once tone mapped: its brightness
        // is capped first (skyCap), then tinted, on one ramp with no threshold: haze at 0.3 degrees, light blue a third of
        // the way up a 0 to 5 degree view, full blue by about 6 degrees
        { float sF = ( 1.0 - exp( - max( direction.y - 0.005, 0.0 ) / 0.028 ) ) * ( 1.0 - nightK ) * ( 1.0 - pow( max( dot( direction, vSunDirection ), 0.0 ), 12.0 ) ) * smoothstep( 0.12, 0.4, vSunDirection.y ); // not round the sun, nor at golden hour
          float sL = dot( retColor, vec3( 0.2126, 0.7152, 0.0722 ) );
          retColor *= pow( min( 1.0, skyCap / max( sL, 1e-4 ) ), sF ); // in log steps: an even fall in brightness once tone mapped
          // with a low sun, the gentler tint the sky had before (golden hour keeps its glow and its blue overhead)
          float sLow = ( 1.0 - smoothstep( 0.12, 0.4, vSunDirection.y ) ) * smoothstep( 0.02, 0.35, direction.y ) * ( 1.0 - nightK );
          retColor = mix( retColor, retColor * vec3( 0.55, 0.75, 1.15 ), sF );
          retColor = mix( retColor, retColor * vec3( 0.58, 0.8, 1.15 ), sLow ); }
        retColor = mix( retColor, retColor * vec3( 0.75, 0.86, 1.0 ), smoothstep( 0.12, 0.6, direction.y ) * ( 1.0 - nightK ) );
        if ( cloudK > 0.0 && direction.y > 0.0 ) {
          vec2 cp = direction.xz / ( direction.y + 0.1 ) * 1.8 + vec2( 3.7, 1.9 );
          float cn = 0.5 * clNoise( cp ) + 0.25 * clNoise( cp * 2.03 + 5.1 ) + 0.125 * clNoise( cp * 4.07 + 9.3 ) + 0.0625 * clNoise( cp * 8.1 + 2.7 );
          float cov = smoothstep( 0.6, 0.86, cn ) * smoothstep( 0.02, 0.1, direction.y ) * cloudK; // few, with soft edges, from just above the ridge
          float sunSide = pow( max( dot( direction, vSunDirection ), 0.0 ), 4.0 );
          float lum = max( retColor.r, max( retColor.g, retColor.b ) ) * 1.08;
          vec3 cCol = vec3( lum ) * mix( vec3( 1.0, 0.99, 0.97 ), vec3( 1.0, 0.72, 0.55 ), cloudWarm );
          cCol *= 1.12 - 0.15 * smoothstep( 0.7, 0.9, cn ) + 0.3 * sunSide; // thicker cores shade grey, the sun side glows
          retColor = mix( retColor, cCol, cov * 0.8 );
        }
        if ( nightK > 0.0 ) {`);
  // the environment sky lights the shade (and is what glass reflects): a little redder than the sky seen, so a wall
  // in shade takes a near-neutral grey from it, not cyan. Taking blue out instead (0.9) left cyan minus blue: the
  // shade read green (measured: stucco ~123,127,118). UNVERIFIED, set against Joe's photos (shade ~165,168,172).
  // The haze probe (skyAt) reads it without this, so the haze still matches the sky seen
  const ENV_WARM = new THREE.Vector3(1.15, 1, 0.95), NO_WARM = new THREE.Vector3(1, 1, 1);
  envSky.material.uniforms.envWarm = { value: ENV_WARM };
  envSky.material.fragmentShader = envSky.material.fragmentShader
    .replace('uniform vec3 up;', 'uniform vec3 up;\nuniform vec3 envWarm;')
    .replace('gl_FragColor = vec4( retColor, 1.0 );', 'gl_FragColor = vec4( retColor * envWarm, 1.0 );');
  const ground = new THREE.Mesh(new THREE.CircleGeometry(900, 32).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#8f7f63' }));
  // bounce from the ground: lawn, asphalt and stucco average out to a warm grey, not olive (olive plus blue sky
  // left every shaded wall cyan)
  ground.position.y = -5; envScene.add(ground);
  let envTarget = null; const envDir = new THREE.Vector3();
  function bakeEnvironment() {
    envSky.material.uniforms.sunPosition.value.copy(sunDir);
    const next = pmrem.fromScene(envScene, 0.02);
    scene.environment = next.texture; envTarget?.dispose(); envTarget = next; envDir.copy(sunDir);
    sampleHorizon();
  }
  // The haze takes the sky's own colour 1 degree above the horizon, toward the sun, square to it and away
  // from it: three 1-pixel renders of the environment sky and a read back, only when the sky is baked again.
  // Drawn straight to the screen, three mixes fog after tone mapping and sRGB encoding, so the colours are
  // tone mapped and encoded as the screen shows the sky; on High the scene goes to a linear target and the
  // output pass maps it afterwards, so there they stay linear (applyHaze). The probe is half float: an 8-bit
  // target would clip the sky at 1. A GPU that cannot render to half float keeps the fixed horizon colours the
  // viewer used before the probe, with no tint toward the sun (fixedHorizon), instead of black haze.
  const floatProbe = renderer.extensions.has('EXT_color_buffer_float') || renderer.extensions.has('EXT_color_buffer_half_float');
  const probe = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType });
  const probeCam = new THREE.PerspectiveCamera(1, 1, 0.1, 2000), probePx = new Uint16Array(4);
  const half = THREE.DataUtils.fromHalfFloat, LIFT = Math.tan(THREE.MathUtils.degToRad(1));
  function skyAt(x, z) {
    probeCam.lookAt(x, LIFT, z);
    envSky.material.uniforms.envWarm.value = NO_WARM;
    renderer.setRenderTarget(probe); renderer.render(envScene, probeCam);
    envSky.material.uniforms.envWarm.value = ENV_WARM;
    renderer.readRenderTargetPixels(probe, 0, 0, 1, 1, probePx);
    return [half(probePx[0]), half(probePx[1]), half(probePx[2])];
  }
  let hazeShown = null, hazeLinear = null; // hazeColours() for the screen and for the linear target
  const FIXED = [new THREE.Color('#0b101c'), new THREE.Color('#c6d4e1'), new THREE.Color('#dcb9a0')]; // night, day, dusk
  function fixedHorizon() {
    const day = smooth(-5, 8, elevation), low = 1 - smooth(2, 25, elevation), shown = {};
    const c = FIXED[0].clone().lerp(FIXED[1], day).lerp(FIXED[2], low * day * 0.6);
    c.getRGB(shown, THREE.SRGBColorSpace);
    hazeLinear = { away: [c.r, c.g, c.b], tint: [0, 0, 0], power: 4 };
    hazeShown = { away: [shown.r, shown.g, shown.b], tint: [0, 0, 0], power: 4 };
  }
  function sampleHorizon() {
    if (!floatProbe) { fixedHorizon(); applyHaze(); return; }
    const was = renderer.getRenderTarget();
    let sx = sunDir.x, sz = sunDir.z; const l = Math.hypot(sx, sz);
    if (l > 1e-6) { sx /= l; sz /= l; } else { sx = 0; sz = -1; }
    const lin = [skyAt(sx, sz), skyAt(-sz, sx), skyAt(-sx, -sz)];
    renderer.setRenderTarget(was);
    // the sky is never pure black: all zeros means the GPU could not read half float back
    if (lin.every(c => c[0] === 0 && c[1] === 0 && c[2] === 0)) { fixedHorizon(); applyHaze(); return; }
    hazeLinear = hazeColours(...lin);
    hazeShown = hazeColours(...lin.map(c => toSrgb(acesFilmic(c, renderer.toneMappingExposure))));
    Object.assign(HAZE.sun.value, { x: sx, z: sz });
    applyHaze();
  }
  function applyHaze() {
    const linear = !!composer, h = hazeShown;
    if (!h) return;
    // the away colour as the target takes it (on High the chunk encodes it); the tint and its curve in screen
    // colours on every level, so High and Medium show the same haze toward the sun
    if (linear) HORIZON.setRGB(...hazeLinear.away, THREE.LinearSRGBColorSpace); else HORIZON.setRGB(...h.away, THREE.SRGBColorSpace);
    FOG.color.copy(HORIZON); // FogExp2 keeps its own copy of the colour
    Object.assign(HAZE.tint.value, { x: h.tint[0], y: h.tint[1], z: h.tint[2] });
    HAZE.shape.value.z = h.power;
    HAZE.sun.value.y = linear ? renderer.toneMappingExposure : 0; // the fog chunk's output transform on High
  }
  // the sky light is a saturated cyan: at 0.3 with its blue taken out (ENV_WARM) shaded white stucco read teal, at
  // 0.22 green-grey and dark (~123,127,118). With red added instead it is near neutral, and there is room for more:
  // shaded white walls ~165 in Joe's photos (UNVERIFIED, set by measuring uh_gable, life_e, cole_front_eye)
  scene.environmentIntensity = 0.34;

  const SKY_DAY = new THREE.Color('#f4ede1'), SKY_NIGHT = new THREE.Color('#5a6d96');
  const SOIL_DAY = new THREE.Color('#7a705f'), SOIL_NIGHT = new THREE.Color('#262a33');
  const SUN_HIGH = new THREE.Color('#ffe0b5'), SUN_LOW = new THREE.Color('#ff9a4d');
  const hemi = new THREE.HemisphereLight(SKY_DAY, SOIL_DAY, 0.3); scene.add(hemi);
  const sun = new THREE.DirectionalLight(SUN_HIGH, 3.5);
  sun.shadow.bias = -0.0002; sun.shadow.normalBias = 0.04;
  sun.shadow.autoUpdate = false; // the scene is static: redraw the shadow map only when something changed
  scene.add(sun, sun.target);
  // night key: a cool light from high toward the light dome over New York (bearing 124 degrees), so after dark
  // paths, lawns, walls and trees keep their shape from eye level and from the air. No shadow map. UNVERIFIED
  // colour and strength, set by eye: the scene must still read as night
  const nightKey = new THREE.DirectionalLight('#bcc8e2', 0);
  nightKey.position.set(Math.sin(124 * Math.PI / 180), 1.2, -Math.cos(124 * Math.PI / 180)); nightKey.visible = false;
  scene.add(nightKey);
  let shadowDirty = true, elevation = 38, night = 0;

  /**
   * Point the sun. `dir` is a unit vector toward the sun in viewer space; `elevationDeg` its height above
   * the horizon. Below the horizon the sun light is off and a dim sky light keeps the model readable.
   */
  function setSun(dir, elevationDeg) {
    sunDir.copy(dir).normalize(); elevation = elevationDeg;
    // the sun's bearing for the haze tint and the crowns' sun side; set here too, since sampleHorizon may fall back
    // before it sets it (no float read back)
    const bl = Math.hypot(sunDir.x, sunDir.z);
    if (bl > 1e-6) Object.assign(HAZE.sun.value, { x: sunDir.x / bl, z: sunDir.z / bl });
    u.sunPosition.value.copy(sunDir);
    const day = smooth(-5, 8, elevation), low = 1 - smooth(2, 25, elevation);
    night = 1 - smooth(-8, 0, elevation);
    NIGHT_SKY.nightK.value = 1 - smooth(-10, -1, elevation);
    CLOUDS.cloudWarm.value = 1 - smooth(1, 14, elevation);
    CITY.value = 1 - smooth(-6, 2, elevation);
    sun.intensity = 3.5 * smooth(-1.5, 10, elevation);
    sun.color.copy(SUN_HIGH).lerp(SUN_LOW, low * 0.85);
    // glint: the sun under 10 degrees, above the horizon, and west of the campus (the skyline is east)
    GLINT.value.copy(sun.color).multiplyScalar(1.4 * smooth(-0.5, 1.5, elevation) * (1 - smooth(4, 10, elevation)) * smooth(0, 0.5, -sunDir.x));
    hemi.color.copy(SKY_NIGHT).lerp(SKY_DAY, day); hemi.groundColor.copy(SOIL_NIGHT).lerp(SOIL_DAY, day);
    // by day a warm fill from the sky and the sunlit ground, so walls in shade stay warm cream, not blue-grey
    hemi.intensity = 0.32 + 0.38 * (1 - day) + 0.4 * night;
    nightKey.intensity = 0.3 * night; nightKey.visible = lampsOn();
    if (!envTarget || envDir.angleTo(sunDir) > 0.03) bakeEnvironment();
    glow.visible = night > 0.02; glowMat.opacity = night; placePools(null);
    if (tops) { tops.visible = CITY.value > 0.02; tops.material.opacity = CITY.value; }
    applyShadows(); shadowDirty = true;
  }

  /** The moon (viewer/sky.js): `k` its lit fraction times how far it is above the horizon, 0 to 1. Brightens the night sky. */
  let moonK = 0;
  function setMoon(k) {
    if (Math.abs(k - moonK) < 0.01) return;
    moonK = NIGHT_SKY.moonK.value = k;
    if (NIGHT_SKY.nightK.value > 0) { bakeEnvironment(); onChange(); }
  }
  // A lost WebGL context comes back empty. three.js restores its own state and uploads geometry and textures again,
  // but what was drawn into a render target once is gone: the sky light (scene.environment) and the shadow map.
  // Chrome on a Windows GPU loses the first page's context about a second after it starts (seen Nov. 30, 2026 on
  // a4000 through tools/viewer-test/shots.mjs --gpu); without this, shade had no sky light until the sun moved.
  // three.js listens first (its renderer was made before this), so its state is back when this runs.
  renderer.domElement.addEventListener('webglcontextrestored', () => { bakeEnvironment(); shadowDirty = true; onChange(); });

  // --- city lights after dark: lit windows on the far houses and the skyline stand-in, drawn from a hash of
  // world position (UNVERIFIED pattern, not data: which windows are lit is chosen at random, as for the fake
  // rooms behind campus windows). No extra draws: the materials' own shaders, only while CITY is above 0 ---
  function cityLights(m, skyline) {
    if (m.userData.city) return;
    m.userData.city = true;
    const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
    m.onBeforeCompile = (sh, r) => {
      base.call(m, sh, r);
      sh.uniforms.cityK = CITY; sh.uniforms.glint = GLINT;
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vCiPos; varying vec3 vCiNrm;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          vec4 ciW = vec4(transformed, 1.0); vec3 ciN = objectNormal;
          #ifdef USE_INSTANCING
            ciW = instanceMatrix * ciW; ciN = mat3(instanceMatrix) * ciN;
          #endif
          vCiPos = (modelMatrix * ciW).xyz; vCiNrm = mat3(modelMatrix) * ciN;`);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
          uniform float cityK; uniform vec3 glint; varying vec3 vCiPos; varying vec3 vCiNrm;
          float ciHash(vec2 c) { return fract(sin(dot(c, vec2(127.1, 311.7))) * 43758.5453); }`)
        .replace('#include <color_fragment>', skyline ? `#include <color_fragment>
          // the skyline by day (farview-math.js towerFace): towers 2 to 5 units of 0.05 degrees wide, packed by a hash in
          // blocks of TOWER_BLOCK units, each with its own facade and depth (a farther tower's colour is nearer the
          // mean), and a narrow gap at the right of some where a deeper building shows. Floors in 3.8 m bands
          // (spandrel and window), faded to their mean where a pixel spans several. Albedo only: lit and hazed as the rest
          float skB = atan(vCiPos.x, -vCiPos.z), skU = skB / ${TOWER_UNIT}, skBlock = floor(skU / ${TOWER_BLOCK.toFixed(1)});
          float skAt = skU - skBlock * ${TOWER_BLOCK.toFixed(1)}, skStart = 0.0, skWide = 0.0, skK = 0.0;
          for (int k = 0; k < 6; k++) {
            skK = float(k);
            skWide = k == 5 ? ${TOWER_BLOCK.toFixed(1)} - skStart : min(2.0 + floor(ciHash(vec2(skBlock, skK + 40.0)) * 4.0), ${TOWER_BLOCK.toFixed(1)} - skStart);
            if (skAt < skStart + skWide || k == 5) break;
            skStart += skWide;
          }
          float skCell = skBlock * 8.0 + skK, skF = (skAt - skStart) / skWide;
          float skPick = ciHash(vec2(skCell, 21.0)), skTurn = (ciHash(vec2(skCell, 23.0)) - 0.5) * 1.4, skDepth = ciHash(vec2(skCell, 31.0));
          float skGap = ciHash(vec2(skCell, 30.0)) < ${GAP.share} && skF > 1.0 - ${GAP.width} / skWide ? 1.0 : 0.0;
          ${FACADES.map((d, i) => `${i ? 'else ' : ''}${i < FACADES.length - 1 ? `if (skPick < ${d.upTo.toFixed(2)}) ` : ''}diffuseColor.rgb = vec3(${d.albedo.map(v => v.toFixed(3)).join(', ')});`).join('\n          ')}
          float skGlass = step(${FACADES[0].upTo.toFixed(2)}, skPick) * step(skPick, ${FACADES[1].upTo.toFixed(2)}) * (1.0 - skGap);
          vec3 skMean = vec3(${FACADE_MEAN.map(v => v.toFixed(3)).join(', ')});
          diffuseColor.rgb = mix(diffuseColor.rgb * (0.92 + 0.16 * ciHash(vec2(skCell, 22.0))), skMean, 0.5 * skDepth);
          diffuseColor.rgb = mix(diffuseColor.rgb, skMean * 0.85, skGap);
          float skRow = vCiPos.y / 3.8, skBand = step(0.6, fract(skRow)); // 40 % spandrel: the mean stays 1
          diffuseColor.rgb *= mix(mix(0.82, 1.27, skBand), 1.0, clamp(fwidth(skRow) * 2.0 - 0.5, 0.0, 1.0));` : '#include <color_fragment>')
        .replace('#include <roughnessmap_fragment>', skyline ? `#include <roughnessmap_fragment>
          roughnessFactor = mix(${FACADES[0].rough.toFixed(2)}, ${FACADES[1].rough.toFixed(2)}, skGlass); // glass mirrors the sky` : '#include <roughnessmap_fragment>')
        .replace('#include <normal_fragment_maps>', skyline ? `#include <normal_fragment_maps>
          {
            // the tower's two faces, 45 degrees either side of its turn from square to the campus; each takes the
            // share of the tower it shows from the campus, the left one turned left. The edge between them is smoothed
            // over a pixel, and a tower under a pixel wide takes the mean of the two. The normal turns that way by
            // FACET, less for a farther tower, so lit and shaded faces differ by a little, as at 17 to 25 km
            vec3 skT = vec3(-sin(skB), 0.0, cos(skB)), skR = vec3(cos(skB), 0.0, sin(skB));
            float skAL = skTurn - 0.7853982, skAR = skTurn + 0.7853982;
            float skSplit = cos(skAL) / (cos(skAL) + cos(skAR)), skPx = fwidth(skU) / skWide;
            float skSide = skPx >= 1.0 ? 1.0 - skSplit : smoothstep(skSplit - 0.5 * skPx, skSplit + 0.5 * skPx, skF);
            vec3 skFace = normalize(mix(cos(skAL) * skT + sin(skAL) * skR, cos(skAR) * skT + sin(skAR) * skR, skSide));
            vec3 skN = normalize(mix(skT, skFace, (1.0 - skGap) * mix(${FACET.near.toFixed(2)}, ${FACET.far.toFixed(2)}, skDepth)));
            normal = normalize((viewMatrix * vec4(skN, 0.0)).xyz);
          }` : '#include <normal_fragment_maps>')
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          ${skyline ? `
          if (glint.r > 0.0) {
            // the low sun behind the campus blazes in the glass of some towers (the curtain faces the campus, so a
            // facade facing west mirrors a sun low in the west toward it): the glass towers, in window rows
            // window rows of 4 m, faded to their mean where a pixel spans several (most views of a skyline 20 km off)
            float rowY = vCiPos.y / 4.0;
            float row = mix(0.55 + 0.45 * step(0.5, fract(rowY)), 0.775, clamp(fwidth(rowY) * 2.0 - 0.5, 0.0, 1.0));
            totalEmissiveRadiance += glint * skGlass * row;
          }` : ''}
          if (cityK > 0.0) {
            ${skyline ? `
            // the skyline is a curtain seen from the campus: windows in cells of 0.04 degrees of bearing by 12 m of
            // height (about a pixel each), grouped by the day towers (0.1 to 0.25 degrees, towerFace) that are lit more or
            // less, warm or cool. Windows come on one by one as it gets dark (cityK). Where a pixel covers many
            // cells it takes their mean, so the speckle does not flicker; the towers' differences stay
            vec2 c = vec2(skB / 0.0007, vCiPos.y / 12.0);
            float tower = ciHash(vec2(skCell, 3.0));
            float share = (0.2 + 0.45 * tower) * cityK;
            float lit = step(1.0 - share, ciHash(floor(c))) * (0.6 + 0.8 * ciHash(floor(c) + 7.0));
            vec3 tint = mix(vec3(1.0, 0.8, 0.55), vec3(0.85, 0.92, 1.0), step(0.62, ciHash(floor(c) + 3.1)));
            float blur = clamp(length(fwidth(c)) - 0.5, 0.0, 1.0);
            totalEmissiveRadiance += mix(tint * lit, vec3(1.0, 0.86, 0.68) * share, blur) * (0.5 + 1.5 * tower * tower) * 2.6;` : `
            // houses: windows on walls only, cells of 3 m by 2.8 m storeys; they come on one by one as it gets
            // dark, up to one in four
            vec3 n = normalize(vCiNrm);
            if (abs(n.y) < 0.5) {
              vec2 c = vec2(dot(vCiPos.xz, normalize(vec2(-n.z, n.x))) / 3.0, vCiPos.y / 2.8);
              vec2 f = fract(c);
              float win = step(0.3, f.x) * step(f.x, 0.7) * step(0.35, f.y) * step(f.y, 0.8);
              float lit = step(1.0 - 0.25 * cityK, ciHash(floor(c) + floor(vCiPos.xz / 40.0)));
              float blur = clamp(length(fwidth(c)) - 0.4, 0.0, 1.0);
              totalEmissiveRadiance += vec3(1.0, 0.78, 0.5) * mix(win * lit, 0.05 * cityK, blur) * 1.6;
            }`}
          }`);
    };
    m.customProgramCacheKey = () => key + (skyline ? '_cityS' : '_cityH');
    m.needsUpdate = true;
  }

  // --- aviation lights on the tallest towers of the skyline after dark (farview-math.js LANDMARKS): a small red
  // point each, at the highest point of the skyline stand-in along the landmark's bearing, pulsing slowly with the
  // sway clock (steady when the view is not redrawn). One draw, shown with the city lights ---
  let tops = null;
  const dotTex = canvasTexture(16, g => {
    const r = g.createRadialGradient(8, 8, 0, 8, 8, 8);
    r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.45, 'rgba(255,255,255,.9)'); r.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = r; g.fillRect(0, 0, 16, 16);
  });
  function addTowerTops(mesh) {
    const p = mesh.geometry.attributes.position, v = new THREE.Vector3(), pos = new Float32Array(p.count * 3);
    mesh.updateWorldMatrix(true, false);
    for (let i = 0; i < p.count; i++) v.fromBufferAttribute(p, i).applyMatrix4(mesh.matrixWorld).toArray(pos, i * 3);
    const at = [];
    for (const l of LANDMARKS) {
      const { x, z } = latLonToLocal(l.lat, l.lon), top = towerTop(pos, Math.atan2(x, -z) * 180 / Math.PI);
      if (top) at.push(...top);
    }
    if (!at.length) return;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
    tops?.removeFromParent();
    tops = new THREE.Points(g, new THREE.PointsMaterial({ map: dotTex, color: '#ff2a14', size: 3.5, sizeAttenuation: false, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false }));
    tops.name = 'tower_tops'; tops.frustumCulled = false; tops.visible = CITY.value > 0.02; tops.material.opacity = CITY.value;
    scene.add(tops);
  }

  // --- tree sway: leaves move in the wind, in the vertex shader only (no per-tree work in JS). An instanced tree's
  // crown bends with its height above the trunk base, each tree in its own phase; every leaf also flutters a few
  // centimetres. app.js advances the clock while frames run anyway and in a slow idle loop. Shadows stay still
  // (the shadow map is drawn only when something changes) ---
  // --- leaf light: leaf cards are double-sided, and three.js turns a back face's normal toward the camera, so a leaf
  // seen from below (overhead, under a crown) faces the ground and gets only the soil half of the sky light: near
  // black at noon, solid black at dusk (#223). A real leaf passes light through and is lit by the sky in the gaps
  // between leaves. Each leaf's normal is bent most of the way to world up, whichever face is seen: a crown reads
  // lit from the sky above and darker where the sun's shadow map puts it in its own shade ---
  const LEAF_UP = 0.65; // share of world up in a leaf's normal (UNVERIFIED: set by eye against the walk shots)
  function leafLight(m) {
    if (!m || m.userData.leafLight) return;
    m.userData.leafLight = true;
    m.roughness = Math.max(m.roughness, 0.9); // a leaf is matt
    const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
    m.onBeforeCompile = (sh, r) => {
      base.call(m, sh, r);
      // one number per tree (its instance's or its mesh's origin), for the tree-to-tree spread of greens
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying float vLfSeed;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          #ifdef USE_INSTANCING
            vec3 lfO = (modelMatrix * (instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0))).xyz;
          #else
            vec3 lfO = (modelMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
          #endif
          vLfSeed = fract(sin(dot(floor(lfO.xz * 0.5), vec2(12.9898, 78.233))) * 43758.5453);`);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying float vLfSeed;')
        // the leaf texture is khaki, and pale to near white where its alpha fades: keep its light and dark but draw
        // it in September greens, deep to mid, a little different per tree, about one tree in ten turning
        .replace('#include <alphatest_fragment>', `#include <alphatest_fragment>
          {
            // a leaf card closer than about 1.5 m would fill the view: thin it out in a fixed screen pattern, gone
            // at 0.6 m, so a walker passes through a low crown without the picture going green and without a pop
            float lfNear = smoothstep(0.6, 1.5, length(vViewPosition));
            if (lfNear < 1.0 && fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) > lfNear) discard;
          }
          {
            float lfL = clamp(dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722)), 0.0, 0.45);
            vec3 lfG = mix(vec3(${LEAF_DEEP.join(', ')}), vec3(${LEAF_MID.join(', ')}), smoothstep(0.02, 0.32, lfL)); // farview-math.js leafGreen
            lfG *= 0.85 + 0.3 * fract(vLfSeed * 7.13);
            lfG = mix(lfG, lfG * vec3(1.9, 1.15, 0.55), smoothstep(0.88, 0.97, vLfSeed) * 0.8);
            diffuseColor.rgb = lfG;
          }`)
        // a leaf card seen edge-on is at a grazing angle, where Fresnel makes any surface a mirror: with its normal
        // bent toward the sky (LEAF_UP) that mirrored the sun as a warm grey sheen over the green
        .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
          reflectedLight.directSpecular *= 0.1; reflectedLight.indirectSpecular *= 0.3;`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        normal = normalize(mix(normal, normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz), ${LEAF_UP.toFixed(2)}));`);
    };
    m.customProgramCacheKey = () => key + '_leaflight';
    m.needsUpdate = true;
  }

  /** `floor`: the lowest leaf height in the mesh's own (quantized) space, where the crown starts to bend. */
  function sway(m, floor = 0) {
    if (!m || m.userData.sway) return;
    m.userData.sway = true;
    const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
    m.onBeforeCompile = (sh, r) => {
      base.call(m, sh, r);
      sh.uniforms.swayT = SWAY.time; sh.uniforms.swayK = SWAY.k; sh.uniforms.swayFloor = { value: floor };
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nuniform float swayT; uniform float swayK; uniform float swayFloor;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          if (swayK > 0.0) {
            // tile positions are quantized: the node (and instance) transform decodes them, so heights and offsets are
            // worked out in metres in world space and turned back into the mesh's own space (rotation and scale)
            #ifdef USE_INSTANCING
              mat3 swM = mat3(modelMatrix) * mat3(instanceMatrix);
              vec3 swBase = (modelMatrix * (instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0))).xyz;
              float swH = max(transformed.y - swayFloor, 0.0) * length(swM[1]); // metres above the crown's lowest point
            #else
              mat3 swM = mat3(modelMatrix);
              vec3 swBase = (modelMatrix * vec4(transformed, 1.0)).xyz;
              float swH = 0.0;
            #endif
            float swPh = dot(swBase.xz, vec2(0.071, 0.053));
            // the crown bends: 1.2 cm per metre of height at most, in two slow beats; leaves flutter 1 cm, faster
            vec2 swBend = vec2(sin(swayT * 0.9 + swPh), sin(swayT * 0.67 + swPh * 1.3)) * 0.012 * swH;
            float swF = sin(swayT * 3.1 + dot(transformed, vec3(1.7, 2.3, 1.1)) + swPh) * 0.01;
            vec3 swW = vec3(swBend.x + swF, 0.4 * swF, swBend.y - swF) * swayK; // world metres
            transformed += transpose(swM) * swW / max(dot(swM[0], swM[0]), 1e-12);
          }`);
    };
    m.customProgramCacheKey = () => key + '_sway';
    m.needsUpdate = true;
  }
  /** Advance the sway clock (seconds). */
  function setSway(t) {
    SWAY.time.value = t % 3600;
    if (tops?.visible) tops.material.opacity = CITY.value * (0.35 + 0.65 * Math.cos(t * Math.PI / 2.5) ** 2); // one pulse in 2.5 s
  }

  // --- lamps after dark: one additive sprite per lamp instance, and real lights (QUALITY lamps: 4 to 8, no
  // shadow maps) on the lamps nearest the view, so the path and the lawn under them are lit ---
  const glowTex = canvasTexture(64, g => {
    const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    r.addColorStop(0, 'rgba(255,236,190,1)'); r.addColorStop(0.25, 'rgba(255,214,140,.55)'); r.addColorStop(1, 'rgba(255,190,90,0)');
    g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  });
  glowTex.colorSpace = THREE.SRGBColorSpace;
  const glowMat = new THREE.PointsMaterial({ map: glowTex, size: 2.5, sizeAttenuation: true, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false });
  // a lamp close by would fill half the view: no sprite larger than 6% of the view's height (scale is half of it)
  glowMat.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <logdepthbuf_vertex>', 'gl_PointSize = min( gl_PointSize, scale * 0.12 );\n#include <logdepthbuf_vertex>'); };
  const glow = new THREE.Points(new THREE.BufferGeometry(), glowMat); glow.frustumCulled = false; glow.visible = false; glow.name = 'lamp_glow'; scene.add(glow);
  const lamps = new Map(); // tile root -> [x, y, z, ...]
  let lampXyz = [];
  function showLamps() {
    lampXyz = [].concat(...lamps.values());
    if (lampXyz.length) glow.geometry.setAttribute('position', new THREE.Float32BufferAttribute(lampXyz, 3)); else glow.geometry.deleteAttribute('position');
    placePools(null);
  }
  // warm white (UNVERIFIED colour); candela with three's inverse-square falloff, cut off at
  // 18 m. A light moving to another lamp fades out first (lamp-math.js)
  const POOL_CD = 40;
  const pools = Array.from({ length: Math.max(...Object.values(QUALITY).map(v => v.lamps)) }, () => {
    const l = new THREE.PointLight('#ffd49a', 0, 18, 2); l.visible = false; scene.add(l); return l;
  });
  const lampsOn = () => night > 0.02;
  const poolsAt = new THREE.Vector3(Infinity, 0, 0);
  /** Put the lamp lights on the lamps nearest `at` (null: again at the last point, after the lamps or the light changed). */
  function placePools(at) {
    const k = lampsOn() ? q.lamps : 0;
    for (let i = 0; i < pools.length; i++) pools[i].visible = i < k;
    if (!k) return;
    if (at) { if (at.distanceToSquared(poolsAt) < 4) return; poolsAt.copy(at); } else if (!isFinite(poolsAt.x)) return;
    const near = nearestLamps(lampXyz, poolsAt.x, poolsAt.y, poolsAt.z, k);
    for (let i = 0; i < k; i++) {
      const l = pools[i], n = near[i];
      l.intensity = n ? POOL_CD * night * n.w : 0;
      if (n) l.position.fromArray(lampXyz, n.i * 3);
    }
  }
  function addLamps(root) {
    const m = new THREE.Matrix4(), p = new THREE.Vector3(), lampPoints = []; let n = 0;
    root.traverse(o => {
      if (!o.isInstancedMesh || !/^Lamp_/i.test(o.name)) return;
      const bb = o.geometry.boundingBox ?? (o.geometry.computeBoundingBox(), o.geometry.boundingBox);
      for (let i = 0; i < o.count; i++) {
        o.getMatrixAt(i, m); m.premultiply(o.matrixWorld);
        p.set((bb.min.x + bb.max.x) / 2, bb.max.y - (bb.max.y - bb.min.y) * 0.08, (bb.min.z + bb.max.z) / 2).applyMatrix4(m);
        lampPoints.push(p.x, p.y, p.z); n++;
      }
    });
    if (n) { lamps.set(root, onePerPost(lampPoints)); showLamps(); }
  }

  // --- post: AO (high quality only) ---
  let composer = null, gtao = null;
  function buildComposer() {
    composer = new EffectComposer(renderer);
    composer.addPass(new RenderPass(scene, camera));
    gtao = new GTAOPass(scene, camera, innerWidth, innerHeight);
    gtao.updateGtaoMaterial({ radius: 1.6, distanceExponent: 1.5, thickness: 2, scale: 1.1, samples: 12 });
    gtao.blendIntensity = 0.85;
    // both sides in its depth and normal pass: a wall drawn as one face (the scripted shells) seen from inside
    // is otherwise missing there, and the occlusion of what stands outside it (trees) shows on the wall
    gtao.normalMaterial.side = THREE.DoubleSide;
    // that pass draws every mesh with one opaque material: leave out see-through glass (all its materials
    // transparent), as the view does, so the occlusion is of what stands behind a pane, not of the pane; and leave
    // out the sky's box, whose corners otherwise took occlusion and showed as cube seams in the sky (#476); and the far
    // tree cards (trees.js), whose shader stands each card at its tree and cuts its outline, both lost in that pass
    gtao.overrideVisibility = function () {
      const cache = this._visibilityCache;
      this.scene.traverse(o => {
        cache.set(o, o.visible);
        if (o === sky || o.isPoints || o.isLine || o.userData.treeCard || (o.isMesh && [].concat(o.material).every(m => m?.transparent))) o.visible = false;
      });
    };
    composer.addPass(gtao); composer.addPass(new OutputPass());
  }

  // --- textures per category ---
  const loader = new THREE.TextureLoader();
  const texCache = {};
  // Until its file arrives a category draws with a 1x1 stand-in, not black: mid-grey with half alpha is no texture
  // to the shader (t *= 2.7, tpH 0.5), and 128,128,255 is a flat normal. While `held` (the lite profile until the
  // walk can start), only FIRST_CATS load; the rest wait for releaseTextures(), off the wire the start square needs.
  let held = null;
  const standIn = rgba => {
    const c = document.createElement('canvas'); c.width = c.height = 1;
    const g = c.getContext('2d'); g.fillStyle = `rgba(${rgba})`; g.fillRect(0, 0, 1, 1); return c;
  };
  const catTex = (c, suffix, rgba, colorSpace) => {
    const t = new THREE.Texture(standIn(rgba));
    t.colorSpace = colorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; t.needsUpdate = true;
    const get = () => loader.load(`./textures/${CATS[c].file}${suffix}.webp`, l => {
      // the stand-in's GPU texture has fixed 1x1 storage: dispose frees it (looked up by the old source), and the
      // next draw makes a new one of the file's size
      t.dispose(); t.source = l.source; t.needsUpdate = true;
      onChange(); // the view may be still when the texture arrives
    });
    if (held && !FIRST_CATS.has(c)) held.push(get); else get();
    return t;
  };
  const texFor = c => texCache[c] ??= CATS[c].draw ? CATS[c].draw() : catTex(c, '', '160,160,160,0.5', THREE.SRGBColorSpace);
  const nrmFor = c => texCache[c + '_n'] ??= catTex(c, '_n', '128,128,255,1', THREE.NoColorSpace);
  let paint = []; // [{tex, x0,x1,z0,z1}]
  // paint layers (one webp mask per modelling session that painted markings); every layer is a sampler on
  // asphalt materials, and WebGL2 guarantees 16 per shader, so 8 leaves room for the textures and shadows
  const PAINT_MAX = 8;
  const paintUniforms = { pMap: { value: [] }, pBox: { value: [] }, pN: { value: 0 } };
  const EMPTY = new THREE.DataTexture(new Uint8Array(4), 1, 1); EMPTY.needsUpdate = true;
  const paintTex = url => { const t = loader.load(url, onChange); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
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
    landOn: { value: 0 }, // the same for the skirt's land cover map (setLand)
    landMap: { value: EMPTY },
    landBox: { value: new THREE.Vector4(-2000, -2000, 4000, 4000) },
    caSun: HAZE.sun, // the sun's bearing: crowns are lit on that side and shade the ground on the other
  };
  const LAND = {};
  /** The skirt's land cover map (manifest `landcover`): its file and half width (m), centred on the origin. */
  function setLand(file, half) {
    if (LAND.file === file) return;
    LAND.file = file; CANOPY_U.landBox.value.set(-half, -half, 2 * half, 2 * half);
    CANOPY_U.landOn.value = 0; CANOPY_U.landMap.value = EMPTY; clearTimeout(retry.landMap);
    if (LAND.used) loadLand();
  }
  function loadLand() { LAND.used = true; if (LAND.file) loadMap(LAND.file, 'landMap', 'landOn', 'land cover', THREE.SRGBColorSpace); }
  // a map that failed is tried again by the next material that needs it and on a timer (15 s, doubling to 4 min):
  // the far ground's tile stays loaded, so no later material may come
  const retry = {}, tries = {};
  function loadMap(file, map, on, what, space = THREE.NoColorSpace) {
    if (CANOPY_U[map].value !== EMPTY) return;
    clearTimeout(retry[map]);
    const t = loader.load(file, () => { if (CANOPY_U[map].value === t) { CANOPY_U[on].value = 1; onChange(); } }, undefined, e => {
      if (CANOPY_U[map].value !== t) return; // replaced meanwhile (setLand)
      console.warn(`${what} map did not load`, e); CANOPY_U[map].value = EMPTY;
      tries[map] = (tries[map] ?? 0) + 1;
      retry[map] = setTimeout(() => loadMap(file, map, on, what, space), Math.min(240000, 15000 * 2 ** (tries[map] - 1)));
    });
    t.flipY = false; t.colorSpace = space; t.anisotropy = 4;
    CANOPY_U[map].value = t;
  }
  /**
   * Draw canopy over a ground material, or ('houses') sink a far-house material into it. `kind`: 'terrain', the
   * main model's aerial-draped ground and the 4 km skirt (see lawnGround), which keep their own lawn near the camera
   * and take the land cover map (setLand) and crowns from 150 m out, so they meet as one landscape wherever one
   * ends (no tone edge from any height); 'far', the far 3DEP ground, which takes its land cover from farcover.webp.
   */
  function canopy(m, kind = 'terrain') {
    if (!m || m.userData.canopy) return;
    const houses = kind === 'houses', far = kind === 'far', roads = kind === 'skirt', land = kind === 'terrain' || roads;
    m.userData.canopy = true; loadMap(CANOPY.file, 'canopyMap', 'canopyOn', 'canopy');
    if (far) loadMap(FARCOVER.file, 'farMap', 'farOn', 'land cover');
    if (land) loadLand();
    const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
    m.onBeforeCompile = (sh, r) => {
      base.call(m, sh, r);
      Object.assign(sh.uniforms, CANOPY_U);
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
          uniform sampler2D farMap; uniform vec4 farBox; uniform float farOn;
          uniform sampler2D landMap; uniform vec4 landBox; uniform float landOn; uniform vec3 caSun;
          float caHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
          float caNoise(vec2 p) {
            vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
            return mix(mix(caHash(i), caHash(i + vec2(1.0, 0.0)), f.x), mix(caHash(i + vec2(0.0, 1.0)), caHash(i + 1.0), f.x), f.y);
          }
          const float caQ[21] = float[](${NOISE_Q.map(v => v.toFixed(4)).join(', ')});
          float caQuantile(float u) { // farview-math.js noiseQuantile
            float t = clamp(u, 0.0, 1.0) * 20.0; int i = min(19, int(floor(t)));
            return mix(caQ[i], caQ[i + 1], t - float(i));
          }
`)
        .replace('#include <alphamap_fragment>', `float caWet = 0.0; // open water share
          float caDist = length(vCaPos - cameraPosition);
          float caNear = canopyOn * smoothstep(150.0, 600.0, caDist);
          ${land ? `
          {
            // the land cover map (OpenStreetMap: woods, lawns, homes, roads, water), lifted to a muted lawn
            // (LAND_LIFT, UNVERIFIED, set by eye) at every distance, on the model's own ground and the skirt alike:
            // one tone by position, so no edge where one mesh ends. Near the camera the lawn texture's light and dark
            // stays on it (the ground's colour divided out). Grey in the map is a road or a car park: on the skirt a
            // road drawn sharp from the map; on the model's ground, which has its own roads, it stays lawn.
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
              vec3 lTone = lc * vec3(${LAND_LIFT.join(', ')});
              // a mown September lawn is a fuller green than the lifted map tone: sunlit lawn read at saturation
              // 0.40 against 0.52 to 0.59 in Joe's campus photos. Fuller within 600 m, as it was by 1500 m (the far
              // ground's own tone), so no edge; water keeps its colour
              lTone *= mix(vec3(1.0), vec3(${LAWN_NEAR.join(', ')}), (1.0 - smoothstep(600.0, 1500.0, caDist)) * (1.0 - caWet));
              vec3 lDetail = diffuseColor.rgb / max(diffuse, vec3(0.01));
              diffuseColor.rgb = lTone * mix(lDetail, vec3(1.0), smoothstep(150.0, 600.0, caDist));
              ${roads ? `diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.05, 0.05, 0.052), smoothstep(0.45, 0.75, lGrey) * (1.0 - caWet));` : ''}
            }
          }` : ''}
          ${far ? `
          if (farOn > 0.0) {
            // open land (fields, lawns, marsh), built up (roofs, roads, car parks) and water by the land cover map;
            // past its box, the box's mean
            vec2 fuv = (vCaPos.xz - farBox.xy) / farBox.zw;
            vec2 fc = fuv.x > 0.0 && fuv.y > 0.0 && fuv.x < 1.0 && fuv.y < 1.0 ? texture2D(farMap, fuv).rg : vec2(${FARCOVER.mean.built}, 0.0);
            diffuseColor.rgb = mix(vec3(${FAR_OPEN.join(', ')}), vec3(${FAR_BUILT.join(', ')}), fc.r);
            caWet = fc.g;
          }` : ''}
          {
            vec2 cuv = (vCaPos.xz - canopyBox.xy) / canopyBox.zw;
            if (caNear > 0.0 && cuv.x > 0.0 && cuv.y > 0.0 && cuv.x < 1.0 && cuv.y < 1.0) {
              float cover = texture2D(canopyMap, cuv).r; // percent * 2.55 / 255: the cover share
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
              // a summer canopy green, lighter and more varied than a flat dark mass: crown to crown some lean
              // yellow, some blue-green (UNVERIFIED tones, set by eye against the modelled trees)
              float hv = caHash(floor(vCaPos.xz / 11.0));
              vec3 green = mix(vec3(${CROWN_GREEN[0].join(', ')}), vec3(${CROWN_GREEN[1].join(', ')}), hv);
              green = mix(green, vec3(${CROWN_GREEN[2].join(', ')}), smoothstep(0.75, 1.0, caHash(floor(vCaPos.xz / 23.0) + 7.0)));
              green *= (0.85 + 0.3 * mix(0.5, n, detail)) * lit;
              diffuseColor.rgb = mix(diffuseColor.rgb, green, share * caNear * (1.0 - caWet));
            }
          }
          ${far ? `diffuseColor.rgb = mix(diffuseColor.rgb, vec3(${FAR_WATER.join(', ')}), caWet);` : ''}
          #include <alphamap_fragment>`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
          ${far ? 'roughnessFactor = mix(roughnessFactor, 0.12, caWet); // smooth water mirrors the sky' : ''}`)
        // open land keeps the lawn's share of specular light (SPEC.grass), the same on every ground so no edge shows
        // where the skirt meets the far ground; water keeps all of its reflection. A ground texturize() already
        // shares out (its /*caWet*/ mark) is not cut again
        .replace('#include <aomap_fragment>', far && !sh.fragmentShader.includes('/*caWet*/') ? `#include <aomap_fragment>
          { float caS = mix(${SPEC.grass.toFixed(2)}, 1.0, caWet); reflectedLight.directSpecular *= caS; reflectedLight.indirectSpecular *= caS; }` : '#include <aomap_fragment>')
        .replace('/*caWet*/', ' + (1.0 - tpSpec) * caWet');
    };
    m.customProgramCacheKey = () => key + { houses: '_canopyH', far: '_canopyF', terrain: '_canopyT', skirt: '_canopyS' }[kind];
    m.needsUpdate = true;
  }
  /** The open ground's material: the lawn texture and the land shader the model's own ground has ('terrain'). */
  function lawnGround(m, skirt = false) { m.color.copy(LAWN); texturize(m, 'grass'); canopy(m, skirt ? 'skirt' : 'terrain'); return m; }
  function texturize(m, cat) {
    const pattern = cat === 'pavers' && /herringbone/i.test(m.name) ? 'herringbone' : cat;
    const def = CATS[pattern]; if (!def || m.userData.tp) return;
    m.userData.tp = cat;
    const mixedRoof = cat === 'rooftile' && !m.map && /^Roof_tile_or_membrane/i.test(m.name);
    if (cat === 'rooftile' && !mixedRoof && !m.map) fixClayRoofTone(m.name, m.color);
    if (ROUGH[cat] !== undefined && !m.roughnessMap) m.roughness = ROUGH[cat];
    if (cat !== 'metal') m.metalness = 0;
    m.envMapIntensity = ENV[cat] ?? 0.5;
    const isAsphalt = cat === 'asphalt';
    if (isAsphalt && !m.map) {
      // asphalt colours sampled from the ortho come out far too pale (up to linear 0.58, like fresh concrete);
      // real pavement reflects about 0.05 (new) to 0.2 (old, grey). Keep each surface's relative tone, in that range.
      const l = m.color.r * 0.2126 + m.color.g * 0.7152 + m.color.b * 0.0722;
      if (l > 0) m.color.multiplyScalar(THREE.MathUtils.clamp(l * 0.42, 0.06, 0.19) / l);
    }
    const warm = WARM[cat];
    const hasN = NRM[cat] !== undefined;
    const painted = /_painted_/.test(m.name); // a paint sheet of the southwest build (blender/southwest/paint.py)
    m.onBeforeCompile = sh => {
      sh.uniforms.tpMap = { value: texFor(pattern) };
      sh.uniforms.tpScale = { value: 1 / def.size };
      sh.uniforms.tpK = { value: def.k };
      // a drawn pattern has no large-scale variation to mix in: at 0.13 scale its blocks would show 1.5 m wide
      sh.uniforms.tpMacro = def.draw ? { value: 0 } : macroUniform;
      sh.uniforms.tpBump = { value: BUMP[cat] ?? 1 };
      sh.uniforms.tpMixedRoof = { value: mixedRoof ? 1 : 0 };
      if (hasN) { sh.uniforms.tpNMap = { value: nrmFor(cat) }; sh.uniforms.tpNStr = { value: NRM[cat] }; }
      if (isAsphalt) Object.assign(sh.uniforms, paintUniforms);
      sh.uniforms.tpWarm = { value: new THREE.Vector4(...(warm ?? [1, 1, 1, 0])) }; // [1, 1, 1, 0] leaves the colour as it is
      sh.uniforms.tpSky = { value: SKY_FILL[cat] ?? 1 }; // a uniform, not baked into the source: the categories share programs
      sh.uniforms.tpSpec = { value: SPEC[cat] ?? 1 };
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vTpPos; varying vec3 vTpNrm;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          vec4 tpW = vec4(transformed, 1.0);
          #ifdef USE_INSTANCING
            tpW = instanceMatrix * tpW;
          #endif
          vTpPos = (modelMatrix * tpW).xyz;
          vTpNrm = normalize(mat3(modelMatrix) * objectNormal);`);
      // objectNormal is declared by beginnormal_vertex, which runs before begin_vertex
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
          varying vec3 vTpPos; varying vec3 vTpNrm;
          uniform sampler2D tpMap; uniform float tpScale; uniform float tpK; uniform float tpMacro; uniform float tpBump;
          uniform float tpMixedRoof; uniform vec4 tpWarm; uniform float tpSky; uniform float tpSpec;
          ${hasN ? 'uniform sampler2D tpNMap; uniform float tpNStr;' : ''}
          float tpH = 0.5;
          float tpTile = 1.0;
          ${isAsphalt ? `uniform sampler2D pMap[${PAINT_MAX}]; uniform vec4 pBox[${PAINT_MAX}]; uniform int pN;` : ''}
          vec4 tpSample(vec3 p, vec3 w) {
            return texture2D(tpMap, p.zy) * w.x + texture2D(tpMap, p.xz) * w.y + texture2D(tpMap, p.xy) * w.z;
          }`)
        .replace('#include <map_fragment>', `#include <map_fragment>
          {
            vec3 w = pow(abs(normalize(vTpNrm)), vec3(4.0)); w /= (w.x + w.y + w.z);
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
            vec4 t4 = tpSample(vTpPos * tpScale, w);
            tpH = mix(0.5, t4.a, tpTile);
            vec3 t = t4.rgb;
            if (tpMacro > 0.5) t = mix(t, tpSample(vTpPos * tpScale * 0.13 + 0.37, w).rgb, 0.35);
            t *= 2.7; // textures are normalised to a mid-grey mean (sRGB 160 ~ linear 0.37)
            diffuseColor.rgb *= mix(vec3(1.0), t, tpK * tpTile);
            {
              float l = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722)), desat = tpWarm.w;
              ${painted ? `
                // a surface with its own paint sheet: coloured paint (yellow lines, red letters) keeps its colour
                float chroma = max(diffuseColor.r, max(diffuseColor.g, diffuseColor.b)) - min(diffuseColor.r, min(diffuseColor.g, diffuseColor.b));
                desat *= 1.0 - smoothstep(0.15, 0.45, chroma / max(l, 0.001));` : ''}
              diffuseColor.rgb = mix(diffuseColor.rgb, vec3(l), desat) * tpWarm.rgb;
            }
            ${isAsphalt ? `
            for (int i = 0; i < ${PAINT_MAX}; i++) {
              if (i >= pN) break;
              vec2 uv = (vTpPos.xz - pBox[i].xy) / pBox[i].zw;
              if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) continue;
              vec4 pc;
              // sampler arrays need constant indices in GLSL
              ${Array.from({ length: PAINT_MAX }, (_, k) => `${k ? 'else ' : ''}if (i == ${k}) pc = texture2D(pMap[${k}], uv);`).join(' ')}
              diffuseColor.rgb = mix(diffuseColor.rgb, pc.rgb * mix(1.0, t.r, 0.25), pc.a);
            }` : ''}
          }`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
          roughnessFactor = clamp(roughnessFactor * (0.9 + 0.25 * (1.0 - tpH)), 0.04, 1.0);`)
        .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
          iblIrradiance *= tpSky;`)
        .replace('#include <aomap_fragment>', `#include <aomap_fragment>
          { float tpS = tpSpec/*caWet*/; reflectedLight.directSpecular *= tpS; reflectedLight.indirectSpecular *= tpS; }`)
        .replace('#include <normal_fragment_maps>', hasN ? `#include <normal_fragment_maps>
          {
            // triplanar normal map, whiteout blend (world space), added to the view-space normal
            float fade = clamp(1.0 - length(vViewPosition) / 120.0, 0.0, 1.0);
            vec3 Nw = normalize(vTpNrm);
            vec3 w = pow(abs(Nw), vec3(4.0)); w /= (w.x + w.y + w.z);
            vec3 p = vTpPos * tpScale;
            vec3 tx = texture2D(tpNMap, p.zy).xyz * 2.0 - 1.0;
            vec3 ty = texture2D(tpNMap, p.xz).xyz * 2.0 - 1.0;
            vec3 tz = texture2D(tpNMap, p.xy).xyz * 2.0 - 1.0;
            vec3 nx = vec3(tx.xy + Nw.zy, abs(tx.z) * Nw.x);
            vec3 ny = vec3(ty.xy + Nw.xz, abs(ty.z) * Nw.y);
            vec3 nz = vec3(tz.xy + Nw.xy, abs(tz.z) * Nw.z);
            vec3 Nb = normalize(nx.zyx * w.x + ny.xzy * w.y + nz.xyz * w.z);
            normal = normalize(normal + mat3(viewMatrix) * (Nb - Nw) * tpNStr * fade * tpTile);
          }` : `#include <normal_fragment_maps>
          {
            float fade = clamp(1.0 - length(vViewPosition) / 80.0, 0.0, 1.0);
            // once a pixel spans a texel or more (grazing angles, thin strips such as granite curbs) the height
            // derivative is noise and the bump turns into black and white speckle: fade it out there
            float fp = length(fwidth(vTpPos)) * tpScale;
            fade *= clamp(1.0 - (fp - 0.0008) / 0.0012, 0.0, 1.0); // gone by ~1 texel per pixel (1/512 of a repeat)
            vec2 dH = vec2(dFdx(tpH), dFdy(tpH)) * tpBump * fade;
            vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition);
            vec3 r1 = cross(sy, normal), r2 = cross(normal, sx);
            float det = dot(sx, r1);
            vec3 g = sign(det) * (dH.x * r1 + dH.y * r2);
            normal = normalize(abs(det) * normal - g);
          }`);
    };
    // One program per shader text, not per category: what differs by category is in uniforms (the warmth too), and
    // materials with the same key share a program, each with its own uniforms. A program per category made a visit
    // in the lite profile build 62 programs, 37 to 40 this way (iOS Simulator); each is a link to wait for (#323).
    m.customProgramCacheKey = () => 'tp' + (hasN ? '_n' : '') + (isAsphalt ? '_asphalt' : '') + (painted ? '_painted' : '');
    m.needsUpdate = true;
  }

  // --- water (the scripted build's ponds and pools): no texture to load. A dark blue-green, smooth
  // surface that mirrors the sky, with a ripple in the normal from four fixed wave trains. The ripple
  // has no clock, so a still view needs no redraw. The colour is set here, not taken from the export ---
  const WATER = new THREE.Color(0.012, 0.03, 0.03); // linear: deep water reflects little of its own
  function water(m) {
    if (m.userData.tp) return;
    m.userData.tp = 'water';
    m.map = null; m.color.copy(WATER); m.roughness = 0.06; m.metalness = 0;
    m.onBeforeCompile = sh => {
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vWaPos; varying vec3 vWaNrm;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          vWaPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
          vWaNrm = normalize(mat3(modelMatrix) * objectNormal);`);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
          varying vec3 vWaPos; varying vec3 vWaNrm;
          // slope of one wave train: direction d, wavelength l and height a in metres
          vec2 waSlope(vec2 p, vec2 d, float l, float a) { float k = 6.2831853 / l; return d * (a * k * cos(k * dot(d, p))); }`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
          if (normalize(vWaNrm).y > 0.9) { // the level surface; the skirt along the footprint edge keeps its normal
            vec2 p = vWaPos.xz;
            p += 0.8 * vec2(sin(p.y * 0.23), sin(p.x * 0.19)); // bend the trains so they do not read as a grid
            vec2 g = waSlope(p, vec2(0.866, 0.5), 3.1, 0.012) + waSlope(p, vec2(-0.342, 0.94), 2.3, 0.009)
                   + waSlope(p, vec2(0.985, -0.174), 1.6, 0.006) + waSlope(p, vec2(-0.643, -0.766), 1.1, 0.004);
            // fade out once a pixel spans a good part of the shortest wave (far off, grazing): no shimmer
            g *= clamp(1.0 - (length(fwidth(vWaPos.xz)) - 0.1) / 0.3, 0.0, 1.0);
            normal = normalize(mat3(viewMatrix) * normalize(vec3(-g.x, 1.0, -g.y)));
          }`)
        // three.js r170 drives scene.environment by scene.environmentIntensity (0.34 here), not by the
        // material: give water its sky reflection back
        .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
          #ifdef RE_IndirectSpecular
            radiance *= 2.25; // 3.5 at an environmentIntensity of 0.22
          #endif`);
    };
    m.customProgramCacheKey = () => 'water';
    m.needsUpdate = true;
  }

  // --- per-mesh screen-size culling ---
  let items = [];
  const tmpS = new THREE.Sphere();
  function register(root) {
    root.updateMatrixWorld(true);
    root.traverse(o => {
      if (!o.isMesh || !o.visible) return;
      o.castShadow = true; o.receiveShadow = true;
      if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere();
      if (o.isInstancedMesh) o.computeBoundingSphere();
      const bs = (o.isInstancedMesh ? o.boundingSphere : o.geometry.boundingSphere).clone().applyMatrix4(o.matrixWorld);
      if (o.userData.treeLod) return; // trees.js culls these per instance
      if (bs.radius < 120) items.push({ o, c: bs.center, r: bs.radius, root, vol: -1 });
      else o.visible = true;
      if (bs.radius > 400) o.castShadow = false; // far-field ground: receives only
    });
  }
  let cullK = QUALITY.medium.cull, lastCull = 0;
  function cull(force) {
    const now = performance.now(); if (!force && now - lastCull < 200) return; lastCull = now;
    const p = camera.position;
    // near or inside a building with a real interior, everything inside it stays drawn (see setInteriors)
    const near = interiors.length ? nearVolumes(interiors, p) : [];
    for (const it of items) {
      if (it.o.userData.treeLod) continue; // trees.js culls these per instance
      const d = Math.max(1, p.distanceTo(it.c) - it.r);
      const v = it.r > d * cullK || (it.vol >= 0 && near.includes(it.vol));
      if (v !== it.o.visible) { it.o.visible = v; if (it.r > 1.5) shadowDirty = true; } // tiny things do not move the shadow map
    }
  }

  let q = QUALITY.medium, qName = 'medium';
  function applyShadows() {
    const on = q.shadows > 0 && sun.intensity > 0.02;
    if (renderer.shadowMap.enabled !== on || sun.castShadow !== on) {
      renderer.shadowMap.enabled = on; sun.castShadow = on;
      if (!on) { sun.shadow.map?.dispose(); sun.shadow.map = null; } // up to 4096² of GPU memory
      scene.traverse(o => { if (o.material) for (const m of [].concat(o.material)) m.needsUpdate = true; });
    }
  }
  function applyQuality(name) {
    qName = name; q = QUALITY[name];
    scale = 1; applyScale(1);
    if (q.shadows) { sun.shadow.mapSize.set(q.shadows, q.shadows); sun.shadow.map?.dispose(); sun.shadow.map = null; }
    applyShadows(); shadowDirty = true;
    cullK = q.cull; macroUniform.value = q.macro ? 1 : 0; placePools(null);
    CLOUDS.cloudK.value = name === 'low' ? 0 : 1;
    if (q.ao && !composer) buildComposer();
    else if (!q.ao && composer) { gtao.dispose?.(); composer.dispose?.(); composer = gtao = null; }
    applyHaze(); // High draws through a linear target: its haze colours are linear
    scene.traverse(o => { if (o.material) for (const m of [].concat(o.material)) m.needsUpdate = true; });
    resize(); cull(true);
  }
  function resize() {
    const w = innerWidth, h = innerHeight;
    if (composer) { composer.setPixelRatio(renderer.getPixelRatio()); composer.setSize(w, h); }
  }

  // --- adaptive resolution: lower it while the view moves on a slow GPU, full resolution when still ---
  let scale = 1, applied = 1, ema = 16, slow = 0, fast = 0, lastDraw = 0, wasMoving = false;
  function applyScale(s) {
    applied = s;
    // phone screens are dense: one device pixel per CSS pixel looks soft, so Low still gets 1.5 there
    const cap = COARSE && qName === 'low' ? 1.5 : q.pixelRatio;
    renderer.setPixelRatio(Math.min(devicePixelRatio, cap) * s);
    resize();
  }
  function govern(moving, now) {
    if (moving && wasMoving) {
      const ms = Math.min(250, now - lastDraw); ema = ema * 0.85 + ms * 0.15;
      if (ema > 34) { slow += ms; fast = 0; } else if (ema < 20) { fast += ms; slow = 0; } else slow = fast = 0;
      if (slow > 500 && scale > MIN_SCALE) { scale = Math.max(MIN_SCALE, scale * 0.8); slow = 0; }
      if (fast > 2500 && scale < 1) { scale = Math.min(1, scale * 1.15); fast = 0; }
    }
    wasMoving = moving; lastDraw = now;
    const want = moving ? scale : 1;
    if (want !== applied) applyScale(want);
  }

  const focus = new THREE.Vector3(), lastFocus = new THREE.Vector3(Infinity, 0, 0); let lastHalf = 0;
  /** Follow the view: shadow box, sky and culling. `settle` forces a cull (call it when the camera stops). */
  function update(target, settle = false) {
    // shadow box follows what you look at; sized to the view distance in steps, snapped to texels, and moved
    // only past a slack (viewer/shadow-math.js): each move redraws the shadow map, every frame while walking
    focus.copy(target ?? camera.position);
    placePools(focus);
    const half = shadowHalf(camera.position.distanceTo(focus)), reach = shadowReach(half);
    const sc = sun.shadow.camera;
    if (sc.right !== reach) { sc.left = -reach; sc.right = reach; sc.top = reach; sc.bottom = -reach; sc.near = 10; sc.far = 4000; sc.updateProjectionMatrix(); }
    const texel = (2 * reach) / (q.shadows || 2048);
    focus.x = Math.round(focus.x / texel) * texel; focus.z = Math.round(focus.z / texel) * texel;
    focus.y = Math.round(focus.y / 4) * 4;
    if (shadowMoves(focus, isFinite(lastFocus.x) ? lastFocus : null, half, lastHalf, shadowDirty)) {
      if (half !== lastHalf || !focus.equals(lastFocus)) shadowDirty = true;
      lastHalf = half; lastFocus.copy(focus);
    }
    sun.target.position.copy(lastFocus); sun.position.copy(lastFocus).addScaledVector(sunDir.y > 0.02 ? sunDir : _up, 1500);
    sky.position.copy(camera.position);
    cull(settle);
    if (shadowDirty && sun.castShadow) { sun.shadow.needsUpdate = true; shadowDirty = false; }
  }
  const _up = new THREE.Vector3(0, 1, 0);
  /** Draw one frame. `moving` tells the governor whether this is part of continuous motion. */
  function render(moving = false) {
    govern(moving, performance.now());
    if (q.ao && composer) composer.render(); else renderer.render(scene, camera);
  }
  /** Draw the scene with another camera into `target` without sky or fog (minimap, thumbnails). */
  function renderPlain(cam, target) {
    const auto = sun.shadow.needsUpdate;
    const topsOn = tops?.visible ?? false; if (tops) tops.visible = false;
    scene.fog = null; sky.visible = false; glow.visible = false;
    // screen-size culling was decided for the main camera: show everything for this one, then cull again
    for (const it of items) if (!it.o.userData.treeLod) it.o.visible = true;
    // a render that throws (a lost WebGL context) must not leave the scene without its fog, sky or glow: the
    // restored context draws the scene as it is left, and the haze writes to the fog (#295)
    try {
      renderer.setRenderTarget(target); renderer.render(scene, cam);
    } finally {
      renderer.setRenderTarget(null);
      scene.fog = FOG; sky.visible = true; glow.visible = night > 0.02; sun.shadow.needsUpdate = auto;
      if (tops) tops.visible = topsOn;
      cull(true);
    }
  }
  function fixMaterials(root) {
    root.traverse(o => {
      if (!o.isMesh) return;
      if (root.name === 'context' && FILLER.test(o.name)) { o.visible = false; o.userData.filler = o.userData.hidden = true; return; } // float above the exported skirt
      if (/^Icosphere/.test(o.name)) { o.material = CROWN; return; }
      for (const m of [].concat(o.material)) {
        if (!m) continue;
        if (m.map) m.map.anisotropy = /_painted_/.test(m.name) ? 16 : 4; // paint sheets lie flat and are seen at grazing angles
        // leaf cards exported without an opacity map would show their white texture background: draw them as solid foliage
        if (/^Leaf_|needle/i.test(m.name) && !(m.alphaTest > 0) && !m.transparent) { m.map = null; m.color.set('#4f5a33'); m.side = THREE.DoubleSide; m.userData.leaf = true; m.needsUpdate = true; continue; } // still a crown: tree stand-ins at distance, no collision
        // a baked cutout that is not foliage (export_web.py `cutout`, #286): a solid part with holes, never a leaf card
        if (m.userData.cutout) { m.side = THREE.DoubleSide; continue; }
        if ((m.alphaTest > 0 || (m.transparent && m.map)) && m.userData.cat !== 'decal') { m.alphaTest = 0.45; m.transparent = false; m.side = THREE.DoubleSide; m.userData.leaf = true; }
        // see-through and not glazing (fence fabric, netting) keeps its category and stays see-through
        else if (m.transparent) {
          m.depthWrite = false; m.userData.glass = !isSeeThroughSolid(m.name || '', m.userData.cat || '');
          // a decal (stain, drip, soft edge; the exporter's procedural masks, #272) lies on or a few mm off its surface:
          // drawn a little nearer, so it never flickers through it
          if (m.userData.cat === 'decal') { m.polygonOffset = true; m.polygonOffsetFactor = -1; m.polygonOffsetUnits = -4; }
        }
      }
    });
  }
  // Interior mapping: fake rooms behind vertical window glass. World-space cells (3.6 m bays,
  // 3.4 m storeys, 5 m deep) aligned to each facade; per-room tint and lights from a hash of the cell.
  // `vol` (glass near a building with a real interior, see setInteriors): vertical glass inside a volume
  // grown by GLASS_GROW gets no fake rooms; 2 also draws it see-through (clear glazing), 1 keeps it opaque.
  // 3 (dark glazing) is see-through like 2 but darker; in a rough volume only from inside it: a rough
  // interior's shell lays its dark panes on its own wall (precast, stucco, brick a few cm behind), so from
  // outside the pane keeps its fake rooms as it does on a building with no interior.
  function glassInterior(m, vol = 0) {
    m.userData.gi = true;
    m.onBeforeCompile = sh => {
      if (vol) Object.assign(sh.uniforms, giUniforms);
      sh.uniforms.giCity = CITY;
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vGiPos; varying vec3 vGiNrm;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          vGiPos = (modelMatrix * vec4(transformed, 1.0)).xyz; vGiNrm = normalize(mat3(modelMatrix) * objectNormal);`);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
          varying vec3 vGiPos; varying vec3 vGiNrm; uniform float giCity;
          float giHash(vec3 c) { return fract(sin(dot(c, vec3(12.9898, 78.233, 37.719))) * 43758.5453); }
          bool giIn = false; float giFres = 0.0;
          ${vol ? `${GI_GLSL}
          // inside volume v's ring (or within GROW of it) and its height range (grown too): rooms-math inVolume
          bool giVol(int v, vec3 p) {
            const float GROW = ${GLASS_GROW.toFixed(2)};
            vec4 b = giAt(v), bx = giAt(${VOL_TEX_W} + v);
            if (p.y < b.z - GROW || p.y > b.w + GROW || p.x < bx.x || p.z < bx.y || p.x > bx.z || p.z > bx.w) return false;
            int s = ${3 * VOL_TEX_W} + int(b.x), n = int(b.y);
            bool odd = false; float d2 = 1e9;
            for (int i = 0; i < n; i++) {
              vec2 a = giAt(s + i).xy, c = giAt(s + (i + 1) % n).xy;
              if ((a.y > p.z) != (c.y > p.z) && p.x < a.x + (p.z - a.y) * (c.x - a.x) / (c.y - a.y)) odd = !odd;
              vec2 u = c - a; float t = clamp(dot(p.xz - a, u) / max(dot(u, u), 1e-9), 0.0, 1.0);
              vec2 e = p.xz - a - u * t; d2 = min(d2, dot(e, e));
            }
            return odd || d2 <= GROW * GROW;
          }
          bool giInside(vec3 p) {
            for (int v = 0; v < giN; v++) {
              if (!giVol(v, p)) continue;
              ${vol === 3 ? `// a rough volume's dark pane lies on the shell's own wall: looked through only from inside the volume
              if (giAt(${2 * VOL_TEX_W} + v).z > 0.5 && !giVol(v, cameraPosition)) continue;` : ''}
              return true;
            }
            return false;
          }` : ''}`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          {
            vec3 Nw = normalize(vGiNrm);
            if (!gl_FrontFacing) Nw = -Nw;
            vec3 V = normalize(vGiPos - cameraPosition);
            ${vol ? 'giIn = abs(Nw.y) < 0.5 && giInside(vGiPos);' : ''}
            ${vol >= 2 ? 'giFres = 0.04 + 0.96 * pow(1.0 - clamp(abs(dot(V, Nw)), 0.0, 1.0), 5.0);' : ''}
            if (!giIn && abs(Nw.y) < 0.5 && dot(V, Nw) < 0.0) {
              vec3 N = normalize(vec3(Nw.x, 0.0, Nw.z)), T = vec3(-N.z, 0.0, N.x);
              const vec3 CELL = vec3(3.6, 3.4, 5.0);
              vec3 p = vec3(dot(vGiPos, T), vGiPos.y, 0.0) / CELL;
              vec3 d = vec3(dot(V, T), V.y, -dot(V, N)) / CELL;
              vec3 cell = floor(p); vec3 f = vec3(fract(p.xy), 0.0);
              float tx = ((d.x > 0.0 ? 1.0 : 0.0) - f.x) / d.x;
              float ty = ((d.y > 0.0 ? 1.0 : 0.0) - f.y) / d.y;
              float tz = 1.0 / max(d.z, 1e-4);
              float t = min(min(tx, ty), tz);
              vec3 h = f + d * t;
              float rnd = giHash(cell + floor(dot(vGiPos, N) * 0.2));
              vec3 wall = mix(vec3(0.62, 0.6, 0.56), vec3(0.55, 0.58, 0.62), rnd);
              vec3 col;
              if (t == tz) col = wall * (0.75 + 0.25 * h.y);                    // back wall
              else if (t == tx) col = wall * (0.55 + 0.35 * (1.0 - h.z));       // side walls, darker deeper in
              else col = d.y > 0.0 ? vec3(0.8, 0.8, 0.78) * (0.6 + 0.4 * h.z)   // ceiling
                                   : vec3(0.32, 0.26, 0.2) * (0.6 + 0.4 * (1.0 - h.z)); // floor
              // By day a closed building's windows read as calm, dark glass with only a hint of a room behind
              // them (pale rooms read as holes in the wall). After dark (giCity) some rooms glow a soft warm white.
              float lit = step(0.45, fract(rnd * 7.13));
              vec3 k = mix(vec3(0.05), mix(vec3(0.03), vec3(0.6, 0.48, 0.34), lit), giCity);
              col *= k * (1.0 - 0.5 * h.z);
              float fres = 0.04 + 0.96 * pow(1.0 - clamp(dot(-V, Nw), 0.0, 1.0), 5.0);
              totalEmissiveRadiance += col * (1.0 - fres);
              // By day a soft sky sheen, a little different per window so a facade does not read as one flat sheet.
              // Looking up at a window its mirror image is the ground, so upper rows read as black holes: they get
              // more of the sheen.
              float sheen = (0.7 + 0.6 * giHash(cell + 3.1)) * (0.6 + 0.8 * clamp(V.y * 2.0, 0.0, 1.0));
              totalEmissiveRadiance += vec3(0.34, 0.39, 0.45) * 0.15 * sheen * (1.0 - giCity);
            }
          }`);
      // real glass: mostly see-through face on, mostly reflection at grazing angles
      // vol 3: dark glazing, looked through but still dark
      if (vol >= 2) sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>', `#include <opaque_fragment>
          if (giIn) gl_FragColor.a = mix(${vol === 3 ? '0.35' : '0.16'}, 0.92, giFres);`);
    };
    m.customProgramCacheKey = () => 'glass_interior' + (vol ? '_vol' + vol : '');
    m.needsUpdate = true;
  }

  // --- buildings with a real interior (viewer/rooms.json volumes, see docs/VIEWER.md "Interiors") ---
  // Within INTERIOR_REACH of a volume, meshes whose centre lies in it (grown by GLASS_GROW) are not
  // screen-size culled; glass meshes that reach into it get a copy of their material that draws the part
  // inside it as real glass (decided per pixel, so a mesh the export joined across buildings works too).
  // All volumes go to the shaders in one float texture (rooms-math packVolumes): uniform arrays held only 4 volumes
  // and 64 ring points, and every volume past those lost its glass. Each volume is tested by its box first, so a
  // pixel pays the ring test only for the volume it may be in.
  const GI_GLSL = `uniform highp sampler2D giTex; uniform int giN;
          vec4 giAt(int i) { return texelFetch(giTex, ivec2(i % ${VOL_TEX_W}, i / ${VOL_TEX_W}), 0); }`;
  const giTexture = pack => {
    const t = new THREE.DataTexture(pack.data, pack.width, pack.height, THREE.RGBAFormat, THREE.FloatType);
    t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t;
  };
  const giUniforms = {
    giTex: { value: giTexture(packVolumes([])) },
    giN: { value: 0 },
    inLight: { value: new THREE.Color(1, 0.95, 0.86).multiplyScalar(INTERIOR_LIGHT) },
  };
  let interiors = [];
  const decorated = new Set(), seeThroughs = new WeakMap(), clearUnits = new WeakMap(), lits = new WeakMap(), units = new WeakMap(), _gb = new THREE.Box3();
  /** Use these volumes ({ ring: [[x, z]], y0, y1 }, viewer metres) for the interior rule. */
  function setInteriors(volumes) {
    interiors = volumes.map(v => {
      const xs = v.ring.map(p => p[0]), zs = v.ring.map(p => p[1]), g = GLASS_GROW;
      return { ...v, box: new THREE.Box3(new THREE.Vector3(Math.min(...xs) - g, v.y0 - g, Math.min(...zs) - g), new THREE.Vector3(Math.max(...xs) + g, v.y1 + g, Math.max(...zs) + g)) };
    });
    const pack = packVolumes(interiors);
    giUniforms.giTex.value.dispose(); giUniforms.giTex.value = giTexture(pack); giUniforms.giN.value = pack.n;
    for (const root of decorated) claim(root);
    cull(true); shadowDirty = true; onChange();
  }
  // `other`: the material is another model's, not the scripted build's whose rooms the volume is (sw_ tiles). In
  // another model's shell, dark glazing is looked through once rooms stand behind it: its dark pane behind a window
  // stood in for them.
  const scripted = root => /^(lod_)?sw_/.test(root.name); // the scripted build's tiles and their far versions
  function seeThrough(m, other = false) {
    if (!m?.userData.gi || m.userData.giVol) return m;
    if (!seeThroughs.has(m)) {
      const name = m.name || '', clear = isClearGlass(name) || (other && isDarkGlass(name));
      const c = m.clone();
      c.userData.giVol = true;
      if (clear) { c.transparent = true; c.depthWrite = false; c.side = THREE.DoubleSide; c.forceSinglePass = true; }
      glassInterior(c, !clear ? 1 : isClearGlass(name) ? 2 : 3);
      seeThroughs.set(m, c);
    }
    return seeThroughs.get(m);
  }
  // Interior light: rooms get only sky and hemisphere light, so ceilings took the dark ground colour and walls
  // sat in shade. Every pixel inside a volume (interiorLit in rooms-math.js: inside the outline, more than the
  // volume's edge from it (its wall, so window reveals stay outside), not the roof) gains an even warm-white indirect light, more on ceilings, less on floors
  // (ambientFactor). It is electric light: the same by day and by night, so after dark a building with rooms
  // reads as lit from inside. No light objects, no extra draws: a copy of each material of a mesh that reaches
  // into a volume, with the test in its shader.
  function interiorLight(m, from, unit = false) {
    // a cloned material does not keep its shader hook: chain the original's (textures, paint, water)
    const base = from.onBeforeCompile, key = from.customProgramCacheKey.call(from);
    m.onBeforeCompile = (sh, r) => {
      base.call(from, sh, r);
      Object.assign(sh.uniforms, giUniforms);
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vInPos; varying vec3 vInNrm;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          vec4 inW = vec4(transformed, 1.0); vec3 inN = objectNormal;
          #ifdef USE_INSTANCING
            inW = instanceMatrix * inW; inN = mat3(instanceMatrix) * inN;
          #endif
          vInPos = (modelMatrix * inW).xyz; vInNrm = normalize(mat3(modelMatrix) * inN);`);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
          varying vec3 vInPos; varying vec3 vInNrm;
          ${GI_GLSL} uniform vec3 inLight;
          float inRough = 0.0; // set by inDepthAt: 1 inside a rough interior
          float inDepthAt(vec3 p, float ny) { // rooms-math interiorDepth: metres in from the rooms' edge, or -1
            for (int v = 0; v < giN; v++) {
              vec4 b = giAt(v), bx = giAt(${VOL_TEX_W} + v);
              if (p.y < b.z - 0.3 || p.y > b.w || (p.y > b.w - 0.5 && ny > -0.5) || p.x < bx.x || p.z < bx.y || p.x > bx.z || p.z > bx.w) continue;
              vec4 ce = giAt(${2 * VOL_TEX_W} + v); // ceiling, edge
              if (ny > 0.5 && p.y > ce.x + 0.5) continue;
              int s = ${3 * VOL_TEX_W} + int(b.x), n = int(b.y);
              bool odd = false; float d2 = 1e9;
              for (int i = 0; i < n; i++) {
                vec2 a = giAt(s + i).xy, c = giAt(s + (i + 1) % n).xy;
                if ((a.y > p.z) != (c.y > p.z) && p.x < a.x + (p.z - a.y) * (c.x - a.x) / (c.y - a.y)) odd = !odd;
                vec2 u = c - a; float t = clamp(dot(p.xz - a, u) / max(dot(u, u), 1e-9), 0.0, 1.0);
                vec2 e = p.xz - a - u * t; d2 = min(d2, dot(e, e));
              }
              if (odd && d2 > ce.y * ce.y) { inRough = ce.z; return sqrt(d2) - ce.y; }
            }
            return -1.0;
          }
          bool inShellAt(vec3 p, bool mark) { // rooms-math shellInside; mark: set inRough from the volume found
            for (int v = 0; v < giN; v++) {
              vec4 b = giAt(v), bx = giAt(${VOL_TEX_W} + v);
              float g = ${SHELL_GRACE.toFixed(2)};
              if (p.y < b.z - 0.3 || p.y > b.w || p.x < bx.x - g || p.z < bx.y - g || p.x > bx.z + g || p.z > bx.w + g) continue;
              int s = ${3 * VOL_TEX_W} + int(b.x), n = int(b.y);
              bool odd = false; float d2 = 1e9;
              for (int i = 0; i < n; i++) {
                vec2 a = giAt(s + i).xy, c = giAt(s + (i + 1) % n).xy;
                if ((a.y > p.z) != (c.y > p.z) && p.x < a.x + (p.z - a.y) * (c.x - a.x) / (c.y - a.y)) odd = !odd;
                vec2 u = c - a; float t = clamp(dot(p.xz - a, u) / max(dot(u, u), 1e-9), 0.0, 1.0);
                vec2 e = p.xz - a - u * t; d2 = min(d2, dot(e, e));
              }
              if (odd || d2 <= g * g) { if (mark) inRough = giAt(${2 * VOL_TEX_W} + v).z; return true; }
            }
            return false;
          }`)
        .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
          {
            vec3 Nw = normalize(vInNrm); if (!gl_FrontFacing) Nw = -Nw;
            float inD = inDepthAt(vInPos, Nw.y);
            bool inLit = inD >= 0.0;
            // a single-sided shell seen from inside: no sun on it (it would show the outside's light and leaf
            // shadows through the wall), the interior light instead
            // from outside, a back face is a model's facade drawn the wrong way round and keeps the daylight; a window
            // unit's parts (instanced) are made to be seen through its glass, so they take it from outside too
            if (!gl_FrontFacing && inShellAt(vInPos, !inLit)${unit ? '' : ' && inShellAt(cameraPosition, false)'}) {
              reflectedLight.directDiffuse = vec3(0.0); reflectedLight.directSpecular = vec3(0.0); inLit = true;
            }
            if (inLit) {
              float lamp = 1.0;
              if (inRough > 0.5) {
                // a rough interior: no sun, and the sky's light falls off from its walls inward (the openings are in
                // the walls) to IN_DAY of it deep inside, so a doorway shows a room darker than the facade
                float day = mix(${IN_DAY.toFixed(2)}, 1.0, exp(-max(inD, 0.0) / ${IN_FALL.toFixed(1)}));
                reflectedLight.directDiffuse = vec3(0.0); reflectedLight.directSpecular = vec3(0.0);
                reflectedLight.indirectDiffuse *= day; lamp = ${IN_LAMP.toFixed(2)};
              }
              reflectedLight.indirectDiffuse += material.diffuseColor * inLight * lamp * (Nw.y < -0.5 ? 1.0 : Nw.y > 0.5 ? 0.55 : 0.8);
            }
          }`);
    };
    m.customProgramCacheKey = () => key + (unit ? '_inU' : '_in');
    m.needsUpdate = true;
  }
  function litFor(m, unit = false) {
    if (!m?.isMeshStandardMaterial || m.userData.gi || m.userData.glass || m.userData.cat === 'glass' || m.userData.inLit || m.userData.leaf) return m;
    const k = unit ? units : lits;
    if (!k.has(m)) { const c = m.clone(); c.userData.inLit = true; interiorLight(c, m, unit); k.set(m, c); }
    return k.get(m);
  }
  function claim(root) {
    if (!interiors.length) return;
    for (const it of items) if (it.root === root) it.vol = interiors.findIndex(v => inVolume(v, it.c.x, it.c.y, it.c.z, GLASS_GROW));
    root.traverse(o => {
      if (!o.isMesh || o.userData.interiorLit || o.userData.filler || o.userData.treeLod) return;
      const bb = o.isInstancedMesh ? (o.boundingBox ?? (o.computeBoundingBox(), o.boundingBox)) : (o.geometry.boundingBox ?? (o.geometry.computeBoundingBox(), o.geometry.boundingBox));
      _gb.copy(bb).applyMatrix4(o.matrixWorld);
      if (!interiors.some(v => v.box.intersectsBox(_gb))) return;
      o.userData.interiorLit = true;
      const unit = o.isInstancedMesh;
      o.material = Array.isArray(o.material) ? o.material.map(m => litFor(m, unit)) : litFor(o.material, unit);
    });
    // instanced window units (the carried-over north wing of the College of Communication and Media): their glass
    // has no shader hook (decorate leaves instanced glass at 82 % opacity), so it read as dark panes. A unit set
    // whose box centre lies in a volume (grown by GLASS_GROW) gets clear glass: 22 % opacity, both sides, no shadow.
    root.traverse(o => {
      if (!o.isInstancedMesh || o.userData.interiorGlass || o.userData.treeLod) return;
      const mats = [].concat(o.material);
      const isGlass = m => (m?.userData.glass || m?.userData.cat === 'glass') && isClearGlass(m.name || '');
      if (!mats.some(isGlass)) return;
      const bb = o.boundingBox ?? (o.computeBoundingBox(), o.boundingBox);
      _gb.copy(bb).applyMatrix4(o.matrixWorld); const c = _gb.getCenter(new THREE.Vector3());
      if (!interiors.some(v => inVolume(v, c.x, c.y, c.z, GLASS_GROW))) return;
      const clear = m => {
        if (!isGlass(m)) return m;
        if (!clearUnits.has(m)) {
          const g = m.clone(); g.transparent = true; g.opacity = 0.22; g.depthWrite = false; g.side = THREE.DoubleSide; g.forceSinglePass = true;
          clearUnits.set(m, g);
        }
        return clearUnits.get(m);
      };
      o.material = Array.isArray(o.material) ? o.material.map(clear) : clear(o.material);
      o.userData.interiorGlass = true; o.castShadow = false;
    });
    root.traverse(o => {
      if (!o.isMesh || o.isInstancedMesh || o.userData.interiorGlass || ![].concat(o.material).some(m => m?.userData.gi)) return;
      if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
      _gb.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld);
      if (!interiors.some(v => v.box.intersectsBox(_gb))) return;
      const other = !scripted(root);
      o.material = Array.isArray(o.material) ? o.material.map(m => seeThrough(m, other)) : seeThrough(o.material, other);
      o.userData.interiorGlass = true;
      o.castShadow = false; // sunlight comes in through the windows
    });
  }
  // lamp heads often reuse a building's clear window glass, which the window treatment turns near-black:
  // give lamp meshes their own frosted (opal) globe with a faint warm glow instead
  const LAMP_RE = /lamp|acorn|lantern|bollard_light|light_pole|streetlight/i;
  const opals = new Map();
  function opalFor(m) {
    if (!opals.has(m)) {
      const g = new THREE.MeshStandardMaterial({ name: m.name + '_opal', color: '#f1ece2', roughness: 0.45, metalness: 0, emissive: '#ffd9a0', emissiveIntensity: 0.18 });
      g.userData = { cat: 'glass', glass: true, glassDone: true }; opals.set(m, g);
    }
    return opals.get(m);
  }
  function swapMat(o, m, g) { o.material = Array.isArray(o.material) ? o.material.map(x => (x === m ? g : x)) : g; }
  // Sports surfaces (turf, courts) are modelled at the same level as the terrain under them, which z-fights
  // into a blotchy half-field from a distance. Pull them (and their line markings) forward in depth.
  const SPORT_RE = /turf|court|track_surface|pitch_surface/i, LINES_RE = /lines|markings/i;
  function liftSportSurfaces(root) {
    const surf = [], lines = [];
    root.traverse(o => { if (!o.isMesh) return; if (SPORT_RE.test(o.name)) surf.push(o); else if (LINES_RE.test(o.name)) lines.push(o); });
    if (!surf.length) return;
    const lift = (o, k) => {
      const mats = [].concat(o.material).map(m => { const c = m.clone(); c.polygonOffset = true; c.polygonOffsetFactor = -k; c.polygonOffsetUnits = -k; return c; });
      o.material = mats.length === 1 ? mats[0] : mats;
    };
    for (const o of surf) lift(o, 1);
    for (const o of lines) lift(o, 2);
  }
  /** Prepare one loaded tile (or its far version): material fixes, textures, culling registration, lamps. */
  function decorate(root) {
    fixMaterials(root);
    liftSportSurfaces(root); // before texturing: a cloned material does not keep its shader hook
    root.traverse(o => {
      if (!o.isMesh) return;
      const lamp = LAMP_RE.test(o.name) || LAMP_RE.test(o.parent?.name || '');
      for (const m of [].concat(o.material)) {
        if (!m) continue;
        if (lamp && (m.userData?.glass || m.userData?.cat === 'glass')) { swapMat(o, m, opalFor(m)); continue; }
        // Aerial-draped terrain can come out as asphalt (its image names mention roads); it is plain ground.
        // The exporter does not know this yet, so the viewer corrects it by material name.
        const raw = /(ground|skirt)_ortho/i.test(m.name) ? 'grass' : m.userData?.cat || '';
        const cat = fixCat(m.name || '', raw);
        fixTone(m.name || '', m.color, !!m.map);
        if (cat !== 'glass' && cat !== (m.userData?.cat || '')) m.userData.glass = false;
        if ((m.userData?.glass || cat === 'glass') && !m.userData.glassDone) {
          m.userData.glassDone = true; // shared materials: tint once
          if (/lamp|globe|frost|opal|led/i.test(m.name)) { m.roughness = 0.4; m.envMapIntensity = 0.6; continue; }
          // windows: dark, smooth glazing that mirrors the sky at grazing angles, with rooms behind it
          m.roughness = 0.03; m.metalness = 0.15; m.envMapIntensity = 1.4;
          m.color.lerp(new THREE.Color('#1c262e'), 0.8);
          if (o.isInstancedMesh || m.side === THREE.BackSide) { m.opacity = Math.max(m.opacity, 0.82); continue; }
          m.transparent = false; m.opacity = 1; m.depthWrite = true; glassInterior(m);
        } else if (cat === 'water') {
          water(m);
        } else if (cat && CATS[cat]) {
          // lawn/terrain colours averaged from aerial-draped materials come out grey: give them a lawn tone
          // Every untextured lawn (aerial-draped ground, lawn copies, scripted lawns) is one lawn: the sources' own
          // tones ran from lightness 0.18 to 0.33, and each one's edge showed as a straight line where two met (#227, #228)
          if (cat === 'grass' && !m.map) m.color.copy(LAWN);
          else if (cat === 'grass') { const hsl = {}; m.color.getHSL(hsl); if (hsl.s < 0.18 || hsl.l > 0.45) m.color.setHSL(0.24, 0.42, Math.min(0.28, Math.max(0.18, hsl.l * 0.55))); /* a September lawn, green not khaki (UNVERIFIED, set by eye) */ }
          texturize(m, cat);
          finishMetal(m.name || '', m);
        }
        if (m.userData.leaf) leafLight(m);
        if (m.userData.leaf) sway(m, (o.geometry.boundingBox ?? (o.geometry.computeBoundingBox(), o.geometry.boundingBox)).min.y);
        // after texturize, which sets the shader hook that this one chains
        if (/skyline_silhouette/i.test(m.name) || /^(far_houses|HouseProxy_(Brick|Siding))/i.test(m.name)) cityLights(m, /skyline/i.test(m.name));
        if (/farfield_ortho/i.test(m.name)) canopy(m, 'far'); // the far 3DEP ground out to 29 km
        else if ((cat === 'grass' && !m.map) || /(ground|skirt)_ortho/i.test(m.name)) canopy(m, 'terrain'); // every untextured lawn: one landscape with the skirt
        if (/^(far_houses|HouseProxy_)/i.test(m.name)) canopy(m, 'houses');
      }
    });
    root.traverse(o => { if (o.isMesh && /skyline_silhouette/i.test([].concat(o.material)[0]?.name || '')) addTowerTops(o); });
    register(root);
    decorated.add(root); claim(root);
    addLamps(root);
    shadowDirty = true;
  }
  /** Forget a tile that was dropped from memory. */
  function forget(root) { items = items.filter(it => it.root !== root); decorated.delete(root); if (lamps.delete(root)) showLamps(); shadowDirty = true; }
  function reset() { items = []; decorated.clear(); lamps.clear(); showLamps(); shadowDirty = true; }
  return {
    applyQuality, update, render, renderPlain, decorate, forget, setPaint, setSun, setMoon, setSway, resize, reset, sun, setInteriors, canopy, setLand, lawnGround,
    get swaying() { return SWAY.k.value > 0; }, swayUniforms: SWAY, // tests: k 0 turns the sway off
    interiorUniforms: giUniforms, // tests: giN 0 switches the per-pixel volume tests off
    haze: HAZE, nightSky: NIGHT_SKY, // tests and tuning
    invalidateShadows() { shadowDirty = true; },
    holdTextures() { held ??= []; }, // see FIRST_CATS
    releaseTextures() { const h = held; held = null; for (const get of h ?? []) get(); },
    get quality() { return qName; }, get scale() { return applied; }, get night() { return night; },
  };
}

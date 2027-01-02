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
import { fixTone, finishMetal, fixClayRoofTone, CLAY_ROOF_TONE, takesPaintLayers, hasOwnPaint, asphaltGain, ASPHALT, SHEET } from './viewer/tone.js';
import { loadInto } from './viewer/bitmap.js';
import { crownLook, FAR as TREES_END } from './trees.js';
import { fixCat, isSeeThroughSolid, isClearGlass, isDarkGlass, shrubPart } from './viewer/cat.js';
import { shrubLeaf, shrubBody, roundOff, flatOf, layRound } from './viewer/shrubs.js';
import { inVolume, nearVolumes, packVolumes, VOL_TEX_W, GLASS_GROW, SHELL_GRACE, ROOM_BLUE } from './viewer/rooms-math.js';
import { twilight, broadDay, seenHorizon, nightShare, DAY_SKY_GLSL, NIGHT_SKY_GLSL, GOLD_SKY_GLSL } from './viewer/sky-math.js';
import { acesFilmic, toSrgb, hazeColours, horizonAt, glslScreen, ACES_IN, ACES_OUT, invert3, glslMat3, HAZE_END, HAZE_RGB, exposureAt } from './viewer/haze-math.js';
import { CANOPY, FARCOVER, FAR_OPEN, FAR_BUILT, FAR_WATER, SUBURB, FAR_RIM, FAR_LEAN, FAR_GLOW, FAR_CLOSE, FAR_PAST, STREET_GLOW, LAND_LIFT, WATER_LIFT, LAND_BASE, LAWN_TONE, STREET, CROWN_GREEN, LEAF_DEEP, LEAF_MID, ownLeaf, leafUv, NOISE_Q } from './viewer/farview-math.js';
import { createSkyline } from './viewer/skyline.js';
import { SLACK, atRest, flightBox, shadowBox, shadowHalf, stands, stepOver } from './viewer/shadow-math.js';
import { alwaysLit, beaconsUp, groundLit, lampKind, lampsOf, lampsUp, litSurface, nearestLamps, paintLamps, postHead, unpackLamps } from './viewer/lamp-math.js';
import { INWARD, roomLightsOf, litShare } from './viewer/window-math.js';
import { spread, worldOf } from './viewer/points-math.js';
import { joinLamps } from './viewer/lamp-glsl.js';
import { FOOTING, joinFooting } from './viewer/footing-glsl.js';
import { lampShadow, patchOnDirect, sunShadow } from './viewer/footing-math.js';
import { beaconGlow } from './viewer/beacons.js';
import { signalLight } from './viewer/signals.js';
import { facing } from './viewer/signals-math.js';
import { canvasTexture } from './viewer/canvas-texture.js';
import { createHold } from './viewer/hold.js';
import { compileGently, compileReady, drawOnce, shadeOf } from './viewer/compile.js';
import { createWetGround } from './viewer/wet-ground.js';
import { aside } from './viewer/aside.js';
import { PICTURES } from './viewer/aside-jobs.js';
import * as WXG from './viewer/weather-glsl.js';
import { SORTS, woodsOn } from './viewer/season-math.js';
import { STATES, SURFACE, light, keyDirection, front, hazeUnder, sheetHorizon, mapCentre, mapFocus, mapSize, layerDepth, MAP, hazeBlue, skyOf, shadeStep, treeWind } from './viewer/weather-math.js';
import { zoomOf } from './viewer/shot-math.js';
import { sharpness } from './viewer/far-lists.js';
import { createAgain } from './viewer/again.js';
import { clockPart, stepsAhead } from './viewer/clocks-math.js';
import { TILE, flatRoofs, slopes } from './viewer/roof-math.js';
import { FADE, RELIEF_GLSL, SLOPE_GLSL, TRIPLANAR_GLSL } from './viewer/triplanar-math.js';
import { PAVE_GLSL, PAVE_VERTEX, paveOf } from './viewer/walk-math.js';
import { cellDiceGLSL } from './viewer/noise-math.js';
import { MIX_GLSL } from './viewer/mix-math.js';
import { FLAT, GRAVEL, LAWN_GLSL, NOISE_GLSL, RECIPES, WEAR_GLSL, WINTER_GLSL, roofAge } from './viewer/wear-math.js';
import { SURFACES, surfaceOf, weatherOf } from './viewer/surfaces.js';
import { layWindows } from './viewer/house-windows.js';
import { bigEnough, drawnAs } from './viewer/land-math.js';
import { createFlags } from './viewer/flags.js';
import { createWater } from './viewer/water.js';
import { bring } from './viewer/fetching.js';
export { fixTone, fixCat };

// --- haze (aerial perspective) for every material that takes fog: see haze-math.js transmittance ---
// Fog is measured along the line of sight (not view depth, which left the sides of a wide view clearer),
// keeps a slower far term so the far ground and the skyline stay faintly in view, and takes its colour from
// the sky's horizon in the direction looked at: away + tint * ((1 + cos a) / 2)^power, a the angle to the
// sun's bearing. The three values below are shared by reference with every built-in material (uniform
// values that are plain objects survive three's per-material uniform copy), so changing them needs no
// recompile; look.js sets them when the sun moves.
export const HAZE = {
  tint: { value: { x: 0, y: 0, z: 0 } },     // toward-the-sun horizon colour minus the away colour (screen sRGB)
  sun: { value: { x: 0, y: 0, z: -1 } },     // the sun's bearing as a horizontal unit vector (world); y: see applyHaze
  shape: { value: { x: STATES.clear.far, y: STATES.clear.len, z: 4, w: 1 } }, // far amount, far length in red (m), tint power, HAZE_RGB share
};
// The sun's shadow box is a square turned toward the sun: where it ends, every shadow past it stopped on one
// straight line across the ground (a dead-straight diagonal seen from above). Shadows fade out over the
// outer 5 % instead, on a wavy line, so nothing marks where they end. Same lookups, no extra cost.
// They end round the middle of the view, not at the box, which follows it in steps (viewer/shadow-math.js `fade`):
// `shadowAt` x, y that middle in the map, z how many times their area fits into it. Shared by reference as HAZE is.
const SHADE_AT = { value: { x: 0.5, y: 0.5, z: 1 } };
{
  const tail = '\t\treturn mix( 1.0, shadow, shadowIntensity );\n\t}\n\tvec2 cubeToUV';
  const c = THREE.ShaderChunk.shadowmap_pars_fragment;
  if (c.includes(tail)) THREE.ShaderChunk.shadowmap_pars_fragment = `#ifdef USE_SHADOWMAP
\tuniform vec3 shadowAt;
\tvec2 shadowSpot( vec2 at ) { return ( at - shadowAt.xy ) * shadowAt.z + 0.5; } // 0 to 1 across the area that has shadows
#endif
` + c.replace(tail, `\t\tvec2 sbQ = shadowSpot( shadowCoord.xy ), sbE = min(sbQ, 1.0 - sbQ);
\t\tfloat sbW = 0.012 * sin(sbQ.x * 41.0 + sbQ.y * 13.0) * sin(sbQ.y * 33.0 - sbQ.x * 9.0);
\t\treturn mix( 1.0, shadow, shadowIntensity * smoothstep(0.0, 0.05, min(sbE.x, sbE.y) + sbW - 0.012) );\n\t}\n\tvec2 cubeToUV`);
  for (const lib of Object.values(THREE.ShaderLib)) if (lib.uniforms?.directionalLightShadows) lib.uniforms.shadowAt = SHADE_AT;
}
// The one lawn colour of the open ground, every untextured lawn and the skirt. Inside the land map the land shader (canopy 'terrain')
// gives each its tone by position; Bloomfield lies outside it and keeps this one
const LAWN = new THREE.Color(...LAWN_TONE);
// Half of one of the screen's 256 steps at most, another at each pixel: without it the slow colours of fog and dusk stand in bands
const GRAIN = '( fract( sin( dot( gl_FragCoord.xy, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 ) - 0.5 ) / 255.0';
THREE.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\n\tvarying float vFogDepth;\n\tvarying vec3 vFogPos;\n#endif';
THREE.ShaderChunk.fog_vertex = '#ifdef USE_FOG\n\tvFogDepth = - mvPosition.z;\n\tvFogPos = mvPosition.xyz;\n#endif';
THREE.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG
  uniform vec3 fogColor; uniform float fogDensity;
  uniform vec3 hazeTint; uniform vec3 hazeSun; uniform vec4 hazeShape;
  varying float vFogDepth; varying vec3 vFogPos;
  // three's ACES filmic and sRGB encoding, and their inverses (haze-math.js)${glslScreen('hzOut', 'hzIn', 'hazeSun.y')}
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
    vec3 fogTint = hazeTint * pow( max( fogA, 0.0 ), hazeShape.z ); // toward the sun; in screen colours on every quality level
    // High draws to a linear target that the output pass tone maps and encodes afterwards (hazeSun.y is then the
    // exposure): mix as the screen does, after both, and undo them, so every quality level shows the same haze
    if ( hazeSun.y > 0.0 ) gl_FragColor.rgb = hzIn( mix( hzOut( fogColor ) + fogTint, hzOut( gl_FragColor.rgb ), fogT ) );
    else gl_FragColor.rgb = mix( fogColor + fogTint, gl_FragColor.rgb, fogT ) + ${GRAIN};
  }
#endif`;
for (const lib of Object.values(THREE.ShaderLib)) {
  if (lib.uniforms?.fogColor) Object.assign(lib.uniforms, { hazeTint: HAZE.tint, hazeSun: HAZE.sun, hazeShape: HAZE.shape });
}

// The weather's uniforms (viewer/weather-glsl.js), shared by reference with every material as HAZE is: change the inner
// values, never the objects. applyLight writes them; at these values nothing differs from the clear day.
const WX = {
  ground: WXG.GROUND, shade: { value: { x: 0, y: 0, z: 0, w: 1 / 420 } }, box: { value: { x: 0, y: 0, z: 0, w: 0 } },
  cover: { value: [new THREE.DepthTexture(1024, 1024, THREE.UnsignedShortType)] }, fog: { value: { x: 0, y: 95, z: 1 / 40, w: 0 } },
  sky: { value: { x: 0, y: 1, z: 1, w: 0 } }, zen: { value: { x: 0, y: 0, z: 0 } }, hor: { value: { x: 0, y: 0, z: 0, w: 0 } }, drift: { value: { x: 0, y: 0 } },
  bolt: { value: { x: 0, y: 0, z: 0, w: 0 } }, optics: { value: { x: 0, y: 0 } }, haze: { value: { x: 0, y: 0, z: 0, w: 4 } }, hazeT: { value: { x: 0, y: 0, z: 0 } }, cum: { value: { x: 0.6, y: 0.86, z: 0.15, w: 0.8 } }, cloudDrift: { value: { x: 0, y: 0 } },
};
// the light of the lamps after dark (lamp-glsl.js), shared the same way; the map is one texel until it is painted
const LAMPS = { box: { value: { x: 0, y: 0, z: 0, w: 0 } }, rgb: { value: new THREE.Color('#ffe4c4') }, map: { value: [new THREE.DataTexture(new Uint16Array(4), 1, 1, THREE.RGBAFormat, THREE.HalfFloatType)] } };
LAMPS.map.value[0].magFilter = LAMPS.map.value[0].minFilter = THREE.LinearFilter;
// who walks (viewer/avatar.js) and the light that it keeps off the ground (footing-glsl.js)
const COARSE = matchMedia('(pointer: coarse)').matches;
// the lights that wet ground mirrors (weather-glsl.js MAPS_TAIL), eight numbers each: place, candela, colour, 0. Plain numbers, for three.js copies objects into such a list for every
// material of every picture, wet or dry. None on a phone: what its chip pays for them was not measured
const MIRRORED = COARSE ? 0 : 11, WET = { value: new Float32Array(8 * MIRRORED) };
const FOOT = { value: Array.from({ length: FOOTING.size }, () => new THREE.Vector4()) };
joinFooting(THREE.ShaderChunk);
for (const a of [...WXG.joinChunks(THREE.ShaderChunk), ...joinLamps(THREE.ShaderChunk, MIRRORED)]) console.warn('three.js changed, no place for', a);
for (const lib of [THREE.ShaderLib.standard, THREE.ShaderLib.physical]) Object.assign(lib.uniforms, { wxGround: WX.ground, wxShade: WX.shade, wxBox: WX.box, wxCover: WX.cover, wxMat: { value: new THREE.Vector4(...SURFACE['']) }, lampBox: LAMPS.box, lampRgb: LAMPS.rgb, lampMap: LAMPS.map, wetLamps: WET, footing: FOOT });
for (const lib of Object.values(THREE.ShaderLib)) if (lib.uniforms?.fogColor) lib.uniforms.wxFog = WX.fog;

/** Picture `name`, drawn in code (viewer/aside-jobs.js), as a repeating, mipmapped texture, or its `normals`: one tone, its mean, until it is drawn; then `done(texture, origin)` (viewer/pictures.js). */
function drawn(name, normals, done) {
  const { w: width, h: height } = PICTURES[name], rgba = normals ? [128, 128, 251, 255] : [160, 160, 160, 175], t = new THREE.DataTexture(new Uint8Array(rgba), 1, 1);
  const make = async () => ({ data: await aside(normals ? 'normals' : 'picture', { name }), width, height, close() { this.data = null; this.width = this.height = 0; } });
  t.colorSpace = normals ? THREE.NoColorSpace : THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8;
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true;
  t.needsUpdate = true;
  make().then(picture => { t.dispose(); t.source = new THREE.Source(picture); t.needsUpdate = true; done(t, { make, rgba }); }, e => console.warn('picture not drawn', name, e)); // dispose: bitmap.js loadInto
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

export const QUALITY = {
  low: { pixelRatio: 1, shadows: 0, ao: false, cull: 0.008, tex: true, macro: false, lamps: 4, mirrors: 0 }, // lamps: how many of them light the rain and the snow that fall; mirrors: how many of them wet ground mirrors (on High alone: on Medium the high school in rain took about 0.5 ms more)
  medium: { pixelRatio: 1.5, shadows: 2048, ao: false, cull: 0.008, tex: true, macro: true, lamps: 6, mirrors: 0 },
  high: { pixelRatio: 2, shadows: 4096, ao: true, cull: 0.003, tex: true, macro: true, lamps: 8, mirrors: 8 },
};
// indirect light inside a building with rooms (linear, warm white), before ambientFactor: see interiorLight()
const INTERIOR_LIGHT = 0.6;
// light in a rough interior (a volume made from a footprint, rooms.json `rough`): no sun (its shell's single-sided
// walls cast no shadow it can trust), the sky's share left deep inside and the metres in from its walls over which it
// falls to that, and the share of the electric light (see interiorLight)
const IN_DAY = 0.25, IN_FALL = 2.5, IN_LAMP = 0.5;
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const FILLER = /^(WS62_crown_|MID_street_trunk|Icosphere\.?001$)/; // far-field filler; glTF names drop the dot
// the night sky's light dome is strongest toward Midtown Manhattan (40.754 N, 73.984 W): bearing 124 degrees
// from the campus, as a horizontal unit vector in the viewer frame (x east, -z north)
const GLOW_DIR = [Math.sin(124 * Math.PI / 180), 0, -Math.cos(124 * Math.PI / 180)];
// tree sway (leaf materials): the clock in seconds, and the strength (0 off, as under reduced motion)
const CALM = matchMedia('(prefers-reduced-motion: reduce)');
const SWAY = { time: { value: 0 }, k: { value: CALM.matches ? 0 : 1 }, wind: { value: 1 } }; // wind: the weather's strength (applyLight)
CALM.addEventListener?.('change', () => { SWAY.k.value = CALM.matches ? 0 : 1; }); // followed live
const CITY = { value: 0 }; // city lights after dark, 0 by day to 1 at night (shared by the materials that show them)
// the second lobe of the night sky's light dome: Newark and its airport (40.735 N, 74.164 W), bearing 168 degrees
const GLOW_DIR2 = [Math.sin(168 * Math.PI / 180), 0, -Math.cos(168 * Math.PI / 180)];
const CROWN = crownLook(new THREE.MeshStandardMaterial({ color: new THREE.Color(...CROWN_GREEN[0]), roughness: .95 })); // the context model's sphere crowns, in the canopy's green
CROWN.userData.shared = true; // stays when a tile leaves (texshare.js freeMaterials)

/** `onChange` is called when something drawn changed without the camera moving; with true for what came with an arriving tile or picture and can wait a moment (app.js invalidate). */
export function createLook(renderer, scene, camera, onChange = () => {}, hold = createHold(), parts = null, pictures = null) {
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = exposureAt(90);
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  // --- sky and sun. setSun() moves the sun; the caller supplies a real solar position ---
  const sky = new Sky(); sky.scale.setScalar(18000); sky.material.fog = false;
  // the last of the solids: it lies at the far end of the depth buffer and writes none, so only the pixels nothing covers
  // pay for its shader. Stars, moon, skyline and all that is seen through come after the solids anyway, over it
  sky.renderOrder = 100;
  sky.rotation.set(0.3, 0.5, 0.7); // its shader reads directions only. Unturned, a view along whole numbers can have a corner of the box in the camera's plane, and that side is not drawn
  const u = sky.material.uniforms;
  u.turbidity.value = 2.2; u.rayleigh.value = 2.2; u.mieCoefficient.value = 0.004; u.mieDirectionalG.value = 0.82; // a clear blue zenith over a paler horizon (UNVERIFIED, set by eye)
  const sunDir = new THREE.Vector3(0, 1, 0);
  scene.add(sky);
  const HORIZON = new THREE.Color('#c6d4e1');
  // aerial perspective: on a clear day about 6 % haze at 2 km, 10 % at 3 km and a third (of the red light) at New York, as in
  // clear-day photographs; the far term (HAZE.shape) takes over at about 2.7 km. Its colour is read off the sky (sampleHorizon)
  // it stays in the scene at every strength: three makes other programs for a scene without fog
  const FOG = new THREE.FogExp2(HORIZON, STATES.clear.near);
  scene.fog = FOG;
  scene.background = HORIZON;

  // image-based light from the same sky (gives glass and metal something to reflect)
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene(); const envSky = new Sky(); envSky.scale.setScalar(1000);
  Object.assign(envSky.material.uniforms, THREE.UniformsUtils.clone(u));
  envScene.add(envSky);
  // --- the night sky: the glow of the region's lights (stronger toward New York) under a dark blue zenith, and
  // the moon's light, added to the sky shader (sky-math.js nightSky). Above Montclair the night sky is never black: the
  // light dome of the New York area lights it from below. The environment sky
  // gets it too, so night reflections and the haze colour (sampleHorizon) follow ---
  // `twi`: the twilight after the sun has gone (sky-math.js twilight): blue, the band where it went, the rose band opposite, the grey to take out
  const NIGHT_SKY = { nightK: { value: 0 }, glowDir: { value: new THREE.Vector3(...GLOW_DIR) }, moonK: { value: 0 }, twi: { value: new THREE.Vector4() } };
  for (const m of [sky.material, envSky.material]) {
    Object.assign(m.uniforms, NIGHT_SKY);
    m.fragmentShader = m.fragmentShader
      .replace('uniform vec3 up;', 'uniform vec3 up;\nuniform float nightK; uniform vec3 glowDir; uniform float moonK; uniform vec4 twi;' + NIGHT_SKY_GLSL + GOLD_SKY_GLSL)
      .replace('gl_FragColor = vec4( retColor, 1.0 );', `
        float tT = max( 0.5 + 0.5 * dot( direction.xz / max( length( direction.xz ), 1e-4 ), vSunDirection.xz / max( length( vSunDirection.xz ), 1e-4 ) ), 0.0 ); // 1 over the place where the sun is or went, 0 opposite
        retColor *= goldTint( direction.y, tT, vSunDirection.y );
        if ( twi.x + twi.y + twi.z > 0.0 ) {
          float tY = max( direction.y, 0.0 );
          float tLow = exp( - tY / 0.08 ) * pow( tT, 4.0 );
          retColor = retColor * ( 1.0 - twi.w ) + twi.x * vec3( 0.024, 0.062, 0.172 ) * ( 1.0 + 0.9 * exp( - tY / 0.3 ) * ( 0.35 + 0.65 * tT ) ) * ( 1.0 - 0.75 * tLow )
            + twi.y * ( vec3( 0.95, 0.25, 0.02 ) * exp( - tY / 0.04 ) * pow( tT, 5.0 ) + vec3( 0.42, 0.21, 0.045 ) * exp( - tY / 0.11 ) * pow( tT, 3.5 ) + vec3( 0.08, 0.088, 0.085 ) * exp( - tY / 0.33 ) * pow( tT, 2.5 ) )
            + twi.z * vec3( 0.040, 0.016, 0.018 ) * exp( - ( tY - 0.17 ) * ( tY - 0.17 ) / 0.0081 ) * pow( 1.0 - min( tT, 1.0 ), 1.5 ); // over the earth's own shadow
        }
        if ( nightK > 0.0 ) {
          vec2 nH = direction.xz; float nL = length( nH );
          vec2 nD = nL > 1e-4 ? nH / nL : vec2( 0.0 );
          // two lobes: a broad glow toward Manhattan with a bright core over it, and one over Newark with its airport,
          // 44 degrees apart: two peaks with a dip between (each core falls to half within about 15 degrees)
          float nM = max( dot( nD, glowDir.xz ), 0.0 ), nN = max( dot( nD, vec2( ${GLOW_DIR2[0].toFixed(4)}, ${GLOW_DIR2[2].toFixed(4)} ) ), 0.0 );
          float nToward = 0.5 * pow( nM, 1.5 ) + 0.5 * pow( nM, 20.0 ) + 0.45 * pow( nN, 20.0 ); // sky-math.js domeShape
          // three's sky never darkens at night (its night fade expects the sun 450 km away; this viewer passes a
          // unit vector, as three's own example does): its grey-brown night is dimmed under the glow
          retColor = retColor * ( 1.0 - 0.88 * nightK ) + nightK * nightSky( direction.y, nToward, moonK );
        }
        gl_FragColor = vec4( retColor, 1.0 );`)
      .replace('uniform vec3 up;', 'uniform vec3 up;\n' + WXG.SKY_PARS)
      .replace(WXG.SKY_OUT, () => WXG.skySheet(GLOW_DIR, GLOW_DIR2) + WXG.SKY_OUT);
    Object.assign(m.uniforms, { wxSky: WX.sky, wxZen: WX.zen, wxHor: WX.hor, wxDrift: WX.drift });
  }
  // --- fair-weather clouds on the visible sky (not the environment sky): sparse soft cumulus on a flat layer, four
  // octaves of value noise, thinning to nothing toward the horizon, brightest toward the sun, warm when the sun is
  // low, dimmed with the sky at night. Still: they do not drift. Off on Low (CLOUDS.cloudK). UNVERIFIED look, set by eye ---
  const CLOUDS = { cloudK: { value: 1 }, cloudWarm: { value: 0 }, cloudDim: { value: 1 } };
  Object.assign(u, CLOUDS, { wxBolt: WX.bolt, wxOptics: WX.optics, wxHaze: WX.haze, wxHazeT: WX.hazeT, wxFog: WX.fog, wxCum: WX.cum, wxCloudDrift: WX.cloudDrift });
  sky.material.fragmentShader = sky.material.fragmentShader.replace('uniform vec3 up;', 'uniform vec3 up;\nuniform vec4 wxCum; uniform vec2 wxCloudDrift;' + WXG.VIEW_PARS).replace(WXG.SKY_OUT, () => WXG.SKY_VIEW + WXG.SKY_OUT);
  sky.material.fragmentShader = sky.material.fragmentShader
    .replace('#include <colorspace_fragment>', `#include <colorspace_fragment>
      #ifdef TONE_MAPPING // straight to the screen; on High the output pass does it
        gl_FragColor.rgb += ${GRAIN};
      #endif`)
    .replace('uniform vec3 up;', `uniform vec3 up;
      uniform float cloudK; uniform float cloudWarm; uniform float cloudDim;
      ${DAY_SKY_GLSL}
      ${cellDiceGLSL('clHash')}
      float clNoise( vec2 p ) {
        vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f );
        return mix( mix( clHash( i ), clHash( i + vec2( 1.0, 0.0 ) ), f.x ), mix( clHash( i + vec2( 0.0, 1.0 ) ), clHash( i + 1.0 ), f.x ), f.y );
      }`)
    .replace('if ( nightK > 0.0 ) {', `// with a low sun a gentle tint only, so golden hour keeps its glow and its blue overhead; by broad day the clear
        // sky that photographs of the campus show (sky-math.js daySky): three's own is white near the horizon at this exposure
        float sD = dot( direction, vSunDirection ), sDay = broadDay( vSunDirection.y ) * ( 1.0 - nightK );
        retColor = mix( retColor, retColor * vec3( 0.58, 0.8, 1.15 ), ( 1.0 - broadDay( vSunDirection.y ) ) * smoothstep( 0.02, 0.35, direction.y ) * ( 1.0 - nightK ) );
        retColor = mix( retColor, retColor * vec3( 0.75, 0.86, 1.0 ), smoothstep( 0.12, 0.6, direction.y ) * ( 1.0 - nightK ) );
        retColor = mix( retColor, daySky( direction.y, sD ), dayShare( vSunDirection.y, sD ) * ( 1.0 - nightK ) );
        if ( cloudK > 0.0 && direction.y > 0.0 ) {
          vec2 cp = direction.xz / ( direction.y + 0.1 ) * 1.8 + vec2( 3.7, 1.9 ) + wxCloudDrift;
          float cn = 0.5 * clNoise( cp ) + 0.25 * clNoise( cp * 2.03 + 5.1 ) + 0.125 * clNoise( cp * 4.07 + 9.3 ) + 0.0625 * clNoise( cp * 8.1 + 2.7 );
          float cov = smoothstep( wxCum.x, wxCum.y, cn ) * smoothstep( 0.02, 0.1, direction.y ) * cloudK; // few, with soft edges, from just above the ridge
          float sunSide = pow( max( dot( direction, vSunDirection ), 0.0 ), 4.0 );
          float lum = mix( max( retColor.r, max( retColor.g, retColor.b ) ) * 1.08, 1.5, sDay ); // a sunlit cloud is white, whatever the blue behind it
          vec3 cCol = vec3( lum ) * mix( vec3( 1.0, 0.99, 0.97 ), vec3( 1.0, 0.72, 0.55 ), cloudWarm );
          cCol *= ( 1.12 - wxCum.z * smoothstep( wxCum.x + 0.1, wxCum.y + 0.04, cn ) + 0.3 * sunSide ) * cloudDim; // thicker cores shade grey, the sun side glows
          retColor = mix( retColor, cCol, cov * wxCum.w );
        }
        if ( nightK > 0.0 ) {`);
  // the environment sky lights the shade (and is what glass reflects): a little redder than the sky seen, so a wall
  // in shade takes a near-neutral grey from it, not cyan. Taking blue out instead (0.9) left cyan minus blue: the
  // shade read green (measured: stucco ~123,127,118). UNVERIFIED, set against Joe's photos (shade ~165,168,172).
  // The haze probe (skyAt) reads it without this, so the haze still matches the sky seen, and without the sun's own disc:
  // from 0.5 to 1.5 degrees high the disc stands where the probe looks, and turned all the haze toward the sun white
  const ENV_WARM = new THREE.Vector3(1.15, 1, 0.95), NO_WARM = new THREE.Vector3(1, 1, 1);
  const ENV_NOW = ENV_WARM.clone(); // neutral under a grey sky (applyLight)
  envSky.material.uniforms.envWarm = { value: ENV_NOW }; envSky.material.uniforms.sunDisc = { value: 1 };
  envSky.material.fragmentShader = envSky.material.fragmentShader
    .replace('uniform vec3 up;', 'uniform vec3 up;\nuniform vec3 envWarm; uniform float sunDisc;')
    .replace('* sundisk;', '* sundisk * sunDisc;')
    .replace('gl_FragColor = vec4( retColor, 1.0 );', 'gl_FragColor = vec4( retColor * envWarm, 1.0 );');
  const ground = new THREE.Mesh(new THREE.CircleGeometry(900, 32).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#8f7f63' }));
  // bounce from the ground: lawn, asphalt and stucco average out to a warm grey, not olive (olive plus blue sky
  // left every shaded wall cyan)
  ground.position.y = -5; envScene.add(ground);
  // each bake paints a plain background first, with a material three.js makes and frees every time. This one, too small and
  // too near to be seen, keeps that shader: without it every bake of a time lapse or a weather change compiled it again
  const plain = new THREE.Mesh(new THREE.BoxGeometry(1e-3, 1e-3, 1e-3), new THREE.MeshBasicMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: false }));
  plain.frustumCulled = false; envScene.add(plain);
  let envTarget = null; const envDir = new THREE.Vector3();
  function bakeEnvironment(probe = true) { // probe: read the clear horizon back from the GPU (only the sun and the moon change it)
    if (reading) return; // the horizon alone is wanted (setLapse)
    envSky.material.uniforms.sunPosition.value.copy(sunDir);
    const next = pmrem.fromScene(envScene, 0.02);
    scene.environment = next.texture; envTarget?.dispose(); envTarget = next; envDir.copy(sunDir);
    bakedSky = skyOf(wx); bakedAt = performance.now();
    if (probe) sampleHorizon();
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
    const eu = envSky.material.uniforms; eu.envWarm.value = NO_WARM; eu.sunDisc.value = 0;
    renderer.setRenderTarget(probe); renderer.render(envScene, probeCam);
    eu.envWarm.value = ENV_NOW; eu.sunDisc.value = 1;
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
  /** The clear sky's three horizon colours (linear) for the sun as it stands; null when the GPU cannot give them back. */
  function readHorizon() {
    if (!floatProbe) return null;
    const was = renderer.getRenderTarget(), l = Math.hypot(sunDir.x, sunDir.z), [sx, sz] = l > 1e-6 ? [sunDir.x / l, sunDir.z / l] : [0, -1];
    envSky.material.uniforms.sunPosition.value.copy(sunDir);
    const cover = WX.sky.value.x; WX.sky.value.x = 0; // the clear sky's colours: mixHorizon lays the cloud over them
    const raw = [skyAt(sx, sz), skyAt(-sz, sx), skyAt(-sx, -sz)]; WX.sky.value.x = cover;
    renderer.setRenderTarget(was);
    return seenHorizon(raw, sunDir.y); // the sky seen, not the one that lights the shade: broad day lies over three's sky there (sky-math.js daySky)
  }
  function sampleHorizon() {
    const lin = readHorizon();
    if (!lin) { fixedHorizon(); applyHaze(); return; }
    clearHor = lin; mixHorizon();
  }
  // A time lapse (the film's) moves the sun in every frame, but the sky is baked only every degree or so: a haze read only
  // then stands still and jumps. At sunrise the land before the skyline went from gold to blue in one frame. So the horizon
  // is read at LAPSE + 1 moments before the lapse plays, while nothing is drawn, and the haze goes from one to the next
  const LAPSE = 24;
  let lapse = null, reading = false; // lapse: { from, span, hor }: where its sun starts, how far it goes, the horizon at each moment
  /** Get a time lapse ready: `at(k)` puts the sun where it stands at share `k` of it (app.setTime). null: it is over. The caller sets the sun next. */
  function setLapse(at) {
    if (!at && !lapse) return;
    lapse = null;
    if (at) {
      let from = null; const hor = []; reading = true;
      try { for (let i = 0; i <= LAPSE; i++) { at(i / LAPSE); from ??= sunDir.clone(); hor.push(readHorizon()); } } finally { reading = false; }
      if (hor.every(Boolean)) lapse = { from, span: Math.max(1e-6, from.angleTo(sunDir)), hor };
    }
    envDir.copy(sunDir).negate(); // so the sky is baked, and without a lapse the horizon read, for the sun that comes
  }
  /** The clear horizon now: between two moments of the lapse, or from the last bake. */
  const horizonNow = () => (lapse ? horizonAt(lapse.hor, lapse.from.angleTo(sunDir) / lapse.span) : clearHor);
  let clearHor = null; // the clear sky's three horizon colours (linear), from the last bake
  /** The haze's colours under this weather: no GPU read-back, so it can follow a change in every frame. */
  function mixHorizon() {
    const c = front(wx.cover, 0.5), b = Math.atan2(sunDir.x, -sunDir.z) * 180 / Math.PI, h = WX.hor.value, at = { daylight: WX.sky.value.z, nightK: NIGHT_SKY.nightK.value, white: wx.white };
    const sheets = c > 0 ? [b, b + 90, b + 180].map(a => sheetHorizon([h.x, h.y, h.z], at, a)) : null;
    const screen = l => toSrgb(acesFilmic(l, renderer.toneMappingExposure)), over = (v, to) => v.map((x, i) => x + (to[i] - x) * c);
    const clear = horizonNow();
    if (!clear) { // no half float probe: the fixed colours, with the cloud's own over them
      fixedHorizon();
      if (sheets) { hazeLinear.away = over(hazeLinear.away, sheets[1]); hazeShown.away = over(hazeShown.away, screen(sheets[1])); }
      applyHaze(); return;
    }
    const lin = sheets ? hazeUnder(clear, sheets, wx.cover) : clear;
    hazeLinear = hazeColours(...lin);
    hazeShown = hazeColours(...lin.map(screen));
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
    Object.assign(WX.haze.value, { x: hazeLinear.away[0], y: hazeLinear.away[1], z: hazeLinear.away[2], w: hazeLinear.power });
    Object.assign(WX.hazeT.value, { x: hazeLinear.tint[0], y: hazeLinear.tint[1], z: hazeLinear.tint[2] });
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
  sun.shadow.normalBias = 0.04; // its bias goes with the size of the box (aimShadows)
  sun.shadow.autoUpdate = false; // the scene is static: redraw the shadow map only when something changed
  scene.add(sun, sun.target);
  const NIGHT = new THREE.Color('#bcc8e2'); // the key light's colour after dark (weather-math.js keyDirection). UNVERIFIED, by eye
  let shadowDirty = true, elevation = 38, night = 0, hour = 19;
  const flags = createFlags();
  const skyline = createSkyline(renderer, { through: { hazeShape: HAZE.shape, wxFog: WX.fog, wxGround: WX.ground, wxWoods: WXG.WOODS }, layer: WXG.LAYER }); // New York (viewer/skyline.js)
  // --- weather (viewer/weather.js calls setWeather; the numbers are in weather-math.js). Only uniform values, light
  // strengths, colours and the key light's direction change: never the set of lights, a define or castShadow, each of
  // which would compile every material again while the visitor watches. The one exception is built ahead (wetGround) ---
  const CLEAR_WX = { s: STATES.clear, cover: 0, front: 1, wet: 0, white: 0, bare: 0, layer: null, bolt: null, flash: 0, bow: 0, tint: [1, 1, 1], zen: [0, 0, 0], hor: [0, 0, 0], tex: 0, drift: [0, 0] };
  let wx = CLEAR_WX, keyTop = false, leafStep = 0, bakedSky = [0, 0, 0], bakedAt = 0, lapsing = false, film = false;
  const keyDir = new THREE.Vector3(0, 1, 0), keyWas = new THREE.Vector3(); // where the key light comes from, and did for the shadows drawn last
  const GREY = new THREE.Color('#e6ebf2'), SOIL_GREY = new THREE.Color('#a8a296'), SOIL_SNOW = new THREE.Color('#b9c4d4');
  const DISC = ground.material.color.clone(), DISC_GREY = new THREE.Color('#a89c88'), DISC_SNOW = new THREE.Color('#c3ccd8');
  // a light probe without light: the scene that has it draws with the programs that know water and snow (weather-glsl.js WX_GROUND)
  const wetMark = new THREE.LightProbe(undefined, 0); let drew = false; wetMark.name = 'wet ground';
  const wetScene = Object.assign(Object.create(scene), { traverseVisible(f) { scene.traverseVisible(f); if (!wetMark.parent) f(wetMark); } });
  const turn = () => new Promise(done => { requestAnimationFrame(done); setTimeout(done, 100); });
  // three.js changes the program of a lit material when the lights change. An unlit one (sky, rain) keeps its own, and would draw with a new one as soon as it is asked for
  const litOnly = root => ({ traverse: f => root.traverse(o => { if ([o.material ?? []].flat().some(m => m.lights || m.isMeshStandardMaterial || m.isMeshLambertMaterial || m.isMeshPhongMaterial)) f(o); }), traverseVisible() {} });
  const wetGround = createWetGround({
    build: () => compileGently(renderer, litOnly(parts?.toCompile(scene) ?? scene), camera, wetScene, { into: drawTarget(), pause: turn }),
    use: () => scene.add(wetMark), atOnce: () => !drew || renderer.getContextAttributes().preserveDrawingBuffer, change: () => onChange(false),
  });
  const shadowPx = () => (keyTop ? 512 : q.shadows); // an overcast sky's shadows are blobs
  function applyLight() {
    const day = smooth(-5, 8, elevation), low = 1 - smooth(2, 25, elevation), L = light(wx.s, elevation), grey = front(wx.cover, 0.5);
    // one light casts the shadows: the sun, or under a grey sky the sky overhead. It turns while it is dark (weather-math between)
    const top = wx.s.top > 0 || (keyTop && wx.s.sun === 0);
    if (top !== keyTop) {
      keyTop = top; shadowDirty = true;
      if (q.shadows) { sun.shadow.mapSize.set(shadowPx(), shadowPx()); sun.shadow.map?.dispose(); sun.shadow.map = null; }
    }
    keyDir.fromArray(keyDirection(sunDir.toArray(), elevation, keyTop));
    if (!lapsing && keyDir.distanceToSquared(keyWas) > 1e-10) shadowDirty = true;
    renderer.toneMappingExposure = exposureAt(elevation, grey);
    sun.intensity = L.key; sun.shadow.intensity = wx.s.shadow;
    sun.color.copy(SUN_HIGH).lerp(SUN_LOW, low * 0.85);
    skyline.light({ sun: sunDir, el: elevation, color: sun.color, clear: wx.s.sun, city: CITY.value, hour });
    if (keyTop) sun.color.copy(GREY).lerp(NIGHT, L.dark); else if (L.dark) sun.color.copy(NIGHT); // the sun's light is 0 before the night's begins
    hemi.color.copy(SKY_NIGHT).lerp(SKY_DAY, day).lerp(GREY, grey * day);
    hemi.groundColor.copy(SOIL_DAY).lerp(SOIL_GREY, grey).lerp(SOIL_SNOW, 0.9 * wx.white);
    hemi.groundColor.lerp(SOIL_NIGHT, 1 - day);
    // by day a warm fill from the sky and the sunlit ground, so walls in shade stay warm cream, not blue-grey
    hemi.intensity = L.hemi + 0.6 * wx.flash; scene.environmentIntensity = L.env;
    ENV_NOW.copy(ENV_WARM).lerp(NO_WARM, grey);
    ground.material.color.copy(DISC).lerp(DISC_GREY, grey).lerp(DISC_SNOW, 0.9 * wx.white * Math.min(1, L.daylight)).multiplyScalar(0.22 + 0.78 * smooth(-7, 1, elevation)); // the ground throws less light up in the night
    Object.assign(WX.ground.value, { x: wx.wet * wetGround.share, y: wx.white * wetGround.share, z: 1 / L.env, w: wx.bare });
    Object.assign(WX.shade.value, { x: wx.s.shade * smooth(0, 10, elevation), y: wx.drift[0], z: wx.drift[1] });
    Object.assign(WX.sky.value, { x: wx.cover, y: wx.front, z: L.daylight, w: wx.white });
    const t = wx.tint;
    Object.assign(WX.zen.value, { x: wx.zen[0] * t[0], y: wx.zen[1] * t[1], z: wx.zen[2] * t[2] });
    Object.assign(WX.hor.value, { x: wx.hor[0] * t[0], y: wx.hor[1] * t[1], z: wx.hor[2] * t[2], w: wx.tex });
    Object.assign(WX.drift.value, { x: -wx.drift[0] / 900, y: -wx.drift[1] / 900 });
    Object.assign(WX.cum.value, { x: wx.s.cu0, y: wx.s.cu1, z: wx.s.cug, w: wx.s.cua });
    Object.assign(WX.cloudDrift.value, WX.drift.value); SWAY.wind.value = treeWind(wx.s.sway, film);
    Object.assign(WX.optics.value, { x: 0.14 * wx.bow * L.daylight, y: wx.s.disc * L.daylight });
    Object.assign(WX.bolt.value, wx.bolt ? { x: wx.flash, y: wx.bolt.bearing * Math.PI / 180, z: wx.bolt.top, w: wx.bolt.shape } : { x: 0, w: 0 });
    // w: what the weather's haze adds to a clear day's, for lights that skip the haze (fog: false)
    Object.assign(WX.fog.value, wx.layer ? { x: wx.layer.d, y: wx.layer.y, z: 1 / wx.layer.h } : { x: 0 }, { w: Math.max(0, wx.s.near ** 2 - STATES.clear.near ** 2) });
    FOG.density = wx.s.near; Object.assign(HAZE.shape.value, { x: wx.s.far, y: wx.s.len, w: hazeBlue(wx.s, wx.cover) });
    CLOUDS.cloudK.value = qName === 'low' ? Math.min(1, (STATES.clear.cu0 - wx.s.cu0) / 0.18) : 1; // Low draws the clouds of cloudy weather only
    beacons.light(beaconsUp(elevation, wx.s)); signals.light(beaconsUp(elevation, wx.s));
  }
  /** What the sky is doing now (viewer/weather.js, every frame in which it changes). `settled`: bake the sky light at once. */
  function setWeather(w, settled = false) {
    wx = w ?? CLEAR_WX; if (wx.s.wet + wx.s.white + wx.wet + wx.white > 0) wetGround.want(); applyLight(); mixHorizon();
    if (shadeStep(wx.bare) !== leafStep) { leafStep = shadeStep(wx.bare); shadowDirty = true; } // the shadow of a crown goes with its leaves, and comes back with them
    // the sky light follows in steps: a third of the way (skyOf), not oftener than every 0.9 s, and once at the end
    const moved = Math.max(...skyOf(wx).map((v, i) => Math.abs(v - bakedSky[i]))), now = performance.now();
    if (moved > 0.01 && (settled || (moved >= 0.33 && now - bakedAt > 900))) bakeEnvironment(false);
  }

  /**
   * Point the sun. `dir` is a unit vector toward the sun in viewer space; `elevationDeg` its height above
   * the horizon. Below the horizon the sun light is off and a dim sky light keeps the model readable. `localHour`
   * (0 to 24): how many of the city's windows are lit. `step`: a small move, one a frame (the film's time lapse, the slider
   * under a finger): the shadows follow four times a second (`update`), and without a lapse the sky light too.
   */
  function setSun(dir, elevationDeg, localHour = hour, { step = false } = {}) {
    sunDir.copy(dir).normalize(); elevation = elevationDeg; hour = localHour; LIT.value = litShare(hour); lapsing = step;
    // the sun's bearing for the haze tint and the crowns' sun side; set here too, since sampleHorizon may fall back
    // before it sets it (no float read back)
    const bl = Math.hypot(sunDir.x, sunDir.z);
    if (bl > 1e-6) Object.assign(HAZE.sun.value, { x: sunDir.x / bl, z: sunDir.z / bl });
    u.sunPosition.value.copy(sunDir);
    night = 1 - smooth(-8, 0, elevation);
    NIGHT_SKY.nightK.value = nightShare(elevation);
    // the last sun colours the clouds; without it they stand dark before the blue
    CLOUDS.cloudWarm.value = (1 - smooth(1, 14, elevation)) * smooth(-4.5, -1.5, elevation); CLOUDS.cloudDim.value = 0.5 + 0.5 * smooth(-5, -1.5, elevation);
    const T = twilight(elevation); NIGHT_SKY.twi.value.set(T.blue, T.band, T.rose, T.grey);
    CITY.value = 1 - smooth(-6, 2, elevation);
    applyLight();
    const turned = envDir.angleTo(sunDir) > (elevation < 3 && elevation > -13 ? 0.012 : 0.03); // the sky changes fast at dusk
    const bake = !envTarget || turned && !(step && !lapse && performance.now() - bakedAt < LAPSE_MS); // under a hand on the slider as often as the shadows
    if (bake) bakeEnvironment(!lapse); if (!bake || lapse) mixHorizon();
    lampK = lampsUp(elevation); glow.visible = lampsOn(); glowMat.opacity = lampK * (0.6 + 0.4 * night); placePools(null);
  }

  /** The moon (viewer/sky.js): `k` its lit fraction times how far it is above the horizon, 0 to 1. Brightens the night sky; the sky light follows, in a time lapse (`step`) at every tenth. */
  let moonK = 0, moonBaked = 0;
  function setMoon(k, { step = false } = {}) {
    if (Math.abs(k - moonK) >= 0.01) moonK = NIGHT_SKY.moonK.value = k;
    if (Math.abs(moonK - moonBaked) < (step ? 0.1 : 0.01)) return;
    moonBaked = moonK;
    if (NIGHT_SKY.nightK.value > 0) { bakeEnvironment(!lapse); onChange(); }
  }
  // A lost WebGL context comes back empty. three.js restores its own state and uploads geometry and textures again,
  // but what was drawn into a render target once is gone: the sky light (scene.environment) and the shadow map.
  // Chrome on a Windows GPU loses the first page's context about a second after it starts (seen Nov. 30, 2026 on
  // a4000 through tools/viewer-test/shots.mjs --gpu); without this, shade had no sky light until the sun moved.
  // three.js listens first (its renderer was made before this), so its state is back when this runs.
  renderer.domElement.addEventListener('webglcontextrestored', () => { bakeEnvironment(); shadowDirty = mapDirty = true; onChange(); });

  // --- lit windows on the far houses after dark, drawn from a hash of world position (UNVERIFIED pattern, not data:
  // which windows are lit is chosen at random). No extra draws: the materials' own shaders, only while CITY is above 0.
  // The city on the horizon has its own (viewer/skyline.js) ---
  function cityLights(m) {
    if (m.userData.city) return;
    m.userData.city = true;
    const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m), panes = !!m.userData.panes;
    m.onBeforeCompile = (sh, r) => {
      base.call(m, sh, r);
      sh.uniforms.cityK = CITY;
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', `#include <common>\nvarying vec3 vCiPos; varying vec3 vCiNrm;${panes ? ' attribute vec2 pane; varying vec2 vPane;' : ''}`)
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          vec4 ciW = vec4(transformed, 1.0); vec3 ciN = objectNormal;
          #ifdef USE_INSTANCING
            ciW = instanceMatrix * ciW; ciN = mat3(instanceMatrix) * ciN;
          #endif
          vCiPos = (modelMatrix * ciW).xyz; vCiNrm = mat3(modelMatrix) * ciN;${panes ? ' vPane = pane;' : ''}`);
      // houses: windows on walls only. The town's have their own grid (viewer/house-math.js), others cells of 3 m by 2.8 m
      // storeys. `ciWin`: this pixel is glass; from afar, where a cell is a pixel or two, its share of the wall
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
          uniform float cityK; varying vec3 vCiPos; varying vec3 vCiNrm;${panes ? ' varying vec2 vPane;' : ''}
          float ciHash(vec2 c) { return fract(sin(dot(c, vec2(127.1, 311.7))) * 43758.5453); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
          vec2 ciC = vec2(0.0); float ciWin = 0.0, ciBlur = 0.0, ciTrim = 0.0; vec3 ciNn = normalize(vCiNrm);
          ${panes ? `ciC = vPane; vec2 ciF = fract(ciC); if (min(ciC.x, ciC.y) >= 0.0) { // a pane, and the white boards round it
            ciWin = step(0.31, ciF.x) * step(ciF.x, 0.69) * step(0.2, ciF.y) * step(ciF.y, 0.72);
            ciTrim = step(0.27, ciF.x) * step(ciF.x, 0.73) * step(0.155, ciF.y) * step(ciF.y, 0.765) - ciWin;
          }`
    : `ciC = vec2(dot(vCiPos.xz, normalize(vec2(-ciNn.z, ciNn.x) + 1e-5)) / 3.0, vCiPos.y / 2.8); vec2 ciF = fract(ciC); if (abs(ciNn.y) < 0.5)
            ciWin = step(0.3, ciF.x) * step(ciF.x, 0.7) * step(0.35, ciF.y) * step(ciF.y, 0.8);`}
          ciBlur = clamp(length(fwidth(ciC)) - 0.4, 0.0, 1.0);
          ${panes ? 'if (min(ciC.x, ciC.y) >= 0.0) diffuseColor.rgb = mix(mix(diffuseColor.rgb, vec3(0.75), ciTrim * (1.0 - ciBlur)), vec3(0.045, 0.052, 0.062), mix(ciWin, 0.2, ciBlur) * 0.9);' : ''}`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          if (cityK > 0.0 && abs(ciNn.y) < 0.5) {
            // they come on one by one as it gets dark, up to one in four
            float lit = step(1.0 - 0.25 * cityK, ciHash(floor(ciC)${panes ? '' : ' + floor(vCiPos.xz / 40.0)'}));
            totalEmissiveRadiance += vec3(1.0, 0.78, 0.5) * mix(ciWin * lit, 0.05 * cityK, ciBlur) * 1.6;
          }`);
    };
    m.customProgramCacheKey = () => key + (panes ? '_cityP' : '_cityH');
    m.needsUpdate = true;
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
      sh.uniforms.wxMat = { value: new THREE.Vector4(...SURFACE.leaf) }; sh.uniforms.lfOwn = { value: ownLeaf(m.name) ? 1 : 0 }; sh.uniforms.lfUv = { value: new THREE.Vector3(...leafUv(m.name)) };
      // one number per plant (its instance's or its mesh's origin), for the spread of greens from one to the next
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nuniform vec3 lfUv; varying float vLfSeed;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          #ifdef USE_MAP
            vMapUv = vMapUv * lfUv.x + lfUv.yz; // in the shader, not in a copy of the texture, which pictures.js would not know
          #endif
          #ifdef USE_INSTANCING
            vec3 lfO = (modelMatrix * (instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0))).xyz;
          #else
            vec3 lfO = (modelMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
          #endif
          vLfSeed = fract(sin(dot(floor(lfO.xz * 0.5), vec2(12.9898, 78.233))) * 43758.5453);`);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\n#define WX_LEAF\nuniform float lfOwn; varying float vLfSeed;')
        // the leaf texture is khaki, and pale to near white where its alpha fades: keep its light and dark but draw
        // it in the greens of summer, deep to mid, a little lighter or darker from plant to plant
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
            diffuseColor.rgb = mix(lfG, diffuseColor.rgb, lfOwn) * (0.85 + 0.3 * fract(vLfSeed * 7.13)); // ownLeaf: the plan's colour
            #ifdef USE_MAP
              if (lfOwn > 0.5 && max(fwidth(vMapUv.x), fwidth(vMapUv.y)) < 1e-6) diffuseColor.rgb *= 0.35; // a bed plant's core has one place of the picture: the shade inside the plant (plants.py)
            #endif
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

  // A statue's bronze is a mirror more than a colour, and three.js dims the sky light for walls (environmentIntensity): in
  // the shade the Red Hawk stood black. It takes the sky whole, as glass does
  const STATUE_RE = /^SW_metal_(red_hawk_|catcher_bronze|finley_sculpture_bronze)/i;
  function statue(m) {
    if (m.userData.statue) return;
    m.userData.statue = true; const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
    m.onBeforeCompile = (sh, r) => { base.call(m, sh, r); sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\n        radiance *= 0.765 * wxGround.z; // as the glass\n'); };
    m.customProgramCacheKey = () => key + '_statue'; m.needsUpdate = true;
  }

  /** `floor`: the lowest leaf height in the mesh's own (quantized) space, where the crown starts to bend. */
  function sway(m, floor = 0) {
    if (!m || m.userData.sway) return;
    m.userData.sway = true;
    const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
    m.onBeforeCompile = (sh, r) => {
      base.call(m, sh, r);
      sh.uniforms.swayT = SWAY.time; sh.uniforms.swayK = SWAY.k; sh.uniforms.swayW = SWAY.wind; sh.uniforms.swayFloor = { value: floor };
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nuniform float swayT; uniform float swayK; uniform float swayW; uniform float swayFloor;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          if (swayK * swayW > 0.0) {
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
            vec3 swW = vec3(swBend.x + swF, 0.4 * swF, swBend.y - swF) * swayK * swayW; // world metres
            transformed += transpose(swM) * swW / max(dot(swM[0], swM[0]), 1e-12);
          }`);
    };
    m.customProgramCacheKey = () => key + '_sway';
    m.needsUpdate = true;
  }
  /** The film plays, or the teaser is drawn: the trees move in every weather, else only in a storm (weather-math.js treeWind). */
  function setFilm(on) { film = on; SWAY.wind.value = treeWind(wx.s.sway, film); }
  /** The wind of the moment (weather.js wind) in the flags; under reduced motion they stand still in it. */
  function setWind(w) { if (flags.blow(w, !SWAY.k.value)) shadowLate = true; water.flow(SWAY.time.value, w); }
  /** Advance the sway clock (seconds). */
  function setSway(t) {
    if (!SWAY.k.value) return; // reduced motion: the clock rests
    SWAY.time.value = t % 3600;
    skyline.setClock(t);
  }

  // --- lamps after dark: one additive sprite per lamp head or bulb, and the light they throw, in one map for all of them
  // that every Standard material reads (lamp-math.js paintLamps, lamp-glsl.js): no lamp costs a light of its own, and the
  // walks are lit as far as the eye goes. The map follows the view; it is painted after dark only ---
  const glowTex = canvasTexture(64, g => {
    const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    r.addColorStop(0, 'rgba(255,244,226,1)'); r.addColorStop(0.25, 'rgba(255,226,184,.55)'); r.addColorStop(1, 'rgba(255,208,150,0)');
    g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  });
  glowTex.colorSpace = THREE.SRGBColorSpace;
  const glowMat = new THREE.PointsMaterial({ map: glowTex, size: 1, vertexColors: true, sizeAttenuation: true, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false });
  // a lamp close by would fill half the view: no sprite larger than 6% of the view's height (scale is half of it)
  /** A light drawn without haze still dims in weather, and swells into a ball in fog (campus lamps; trains.js). `cap`: its largest size, as a share of half the view's height; `sized`: each point has a size of its own in metres (attribute glowSize); `over`: it is drawn over what is behind it, not added to it. */
  function throughWeather(m, cap = 8, sized = false, over = false) {
    m.onBeforeCompile = sh => {
      sh.uniforms.wxFog = WX.fog;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', () => `#include <common>\nvarying float vThrough;${sized ? '\nattribute float glowSize;' : ''}${WXG.LAYER}`)
        .replace('gl_PointSize = size;', sized ? 'mvPosition.xyz *= 1.0 - 0.2 * glowSize / max( 1.0, length( mvPosition.xyz ) ); gl_Position = projectionMatrix * mvPosition; // before the globe, which else hides the bright middle of its own glow\n\tgl_PointSize = size * glowSize;' : 'gl_PointSize = size;')
        .replace('#include <logdepthbuf_vertex>', `float wxD = length( mvPosition.xyz );
        vThrough = exp( - wxLayer( cameraPosition.y, ( modelMatrix * vec4( transformed, 1.0 ) ).y, wxD ) - wxFog.w * wxD * wxD );
        // drops and fog round the lamp shine too: a halo that grows with the haze at the lamp and on the way to it
        float wxHalo = 1.0 + min( 2.5, 260.0 * wxFog.x * exp( - max( 0.0, ( ( modelMatrix * vec4( transformed, 1.0 ) ).y - wxFog.y ) * wxFog.z ) ) + 700.0 * sqrt( wxFog.w ) );
        gl_PointSize = min( gl_PointSize * ( wxHalo + 1.5 - 1.5 * vThrough ), scale * ${cap.toFixed(2)} * wxHalo * wxHalo );\n#include <logdepthbuf_vertex>`);
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vThrough;')
        .replace('#include <map_particle_fragment>', `#include <map_particle_fragment>\n\tdiffuseColor.${over ? 'a' : 'rgb'} *= vThrough;`);
    };
    m.customProgramCacheKey = () => `through_weather${cap}${sized}`;
    return m;
  }
  throughWeather(glowMat, 0.12, true);
  const glow = new THREE.Points(new THREE.BufferGeometry(), glowMat); glow.frustumCulled = false; glow.visible = false; glow.name = 'lamp_glow'; scene.add(glow);
  const beacons = beaconGlow({ scene, map: canvasTexture(64, g => { // the red lamps of a tall tower; their colour is the points' own
    const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.3, 'rgba(255,255,255,.75)'); r.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  }), dress: m => throughWeather(m, 0.12, true, true) });
  const signals = signalLight(); // traffic lights, which burn when the red lamps do; props.js puts them into the picture
  // tile root (or 'list') -> { glows: [{ at, kind }], lights: [{ at, kind, k }], glass: the lamps' own materials, lit after dark }
  const lamps = new Map(); let lampList = null;
  let guest = null; // the roots of another place, while it is shown (viewer/away.js)
  /** Only the lamps of `roots` shine: they are no tiles, so the site's list does not know them. null: the campus's again. */
  function visit(roots) { const known = guest ?? []; guest = roots && [...roots]; for (const r of guest ?? []) if (!known.includes(r)) addLamps(r, ...(foundLamps.get(r) ?? [lampsIn(r, true)])); showLamps(); }
  const foundLamps = new WeakMap(); // such a root -> its lamps and their bodies, found before it stands (decorateApart)
  let floods = false; // the masts of the sports fields are on
  /** The floodlights of the sports fields, on after dark while a game is on: the film's (viewer/cinema.js) and a find's (viewer/finds-moments.js). */
  function setFloods(on) { if (on !== floods) { floods = on; showLamps(); onChange(); } }
  let lights = [], lampXyz = [], mapped = [], mirrored = []; // what the real lights can go to, the places alone, what the map is painted from, and what wet ground can mirror
  function showLamps() {
    const all = guest ? guest.map(r => lamps.get(r)).filter(Boolean) : [...lamps.values()], heads = all.flatMap(l => l.glows), lit = l => !l.kind.field || floods, glows = heads.filter(l => !l.kind.beacon && lit(l)), g = glow.geometry;
    beacons.set(heads.filter(l => l.kind.beacon).map(l => l.at));
    lights = all.flatMap(l => l.lights).filter(lit); lampXyz = lights.flatMap(l => l.at); lampDirty = true;
    mirrored = lights.filter(l => !l.kind.field); // a field's masts stand in the list at a height made for the map, whose light has its own sheen
    mapped = lights.filter(l => l.kind.rgb[2] <= 1).map(l => ({ at: l.at, k: l.k, h: l.kind.h })); // the map holds one colour: a blue phone keeps its glow alone
    if (glows.length) {
      g.setAttribute('position', new THREE.Float32BufferAttribute(glows.flatMap(l => l.at), 3));
      g.setAttribute('color', new THREE.Float32BufferAttribute(glows.flatMap(l => l.kind.rgb), 3));
      g.setAttribute('glowSize', new THREE.Float32BufferAttribute(glows.map(l => l.kind.size), 1));
    } else for (const k of ['position', 'color', 'glowSize']) g.deleteAttribute(k);
    placePools(null);
  }
  const LAMP_LUX = 2.2, lampPx = COARSE ? 512 : 1024; // at a lamp's foot, set so that lit concrete and lawn come out as in night photographs of the campus (UNVERIFIED); texels across
  let lampM = 1024, lampAt = null, lampDirty = true, lampMs = 0, lampTimer = 0;
  function paintLampMap() {
    // near the ground a kilometre with a texel for each metre (two on a phone), from the air twice as far, over the whole campus
    const wide = mapSize(eyeUp(poolsAt), lampM, 1024, 2048); if (wide !== lampM) { lampM = wide; lampAt = null; }
    const [x, z] = mapFocus(camera.position, poolsAt, lampM), c = mapCentre(x, z, lampAt, lampM, lampPx), now = performance.now();
    if (c === lampAt && !lampDirty) return;
    if (lampAt && now - lampMs < 500) { lampTimer ||= setTimeout(() => { lampTimer = 0; if (lampsOn()) { paintLampMap(); onChange(true); } }, 500); return; } // tiles come in one after the other
    const t = LAMPS.map.value[0];
    if (t.image.width !== lampPx) { t.dispose(); t.image = { data: new Uint16Array(4 * lampPx * lampPx), width: lampPx, height: lampPx }; }
    paintLamps(mapped, { x: c[0], z: c[1], size: lampM, px: lampPx }, t.image.data, THREE.DataUtils.toHalfFloat);
    t.needsUpdate = true; Object.assign(LAMPS.box.value, { x: c[0], y: c[1], z: 1 / lampM }); lampAt = c; lampDirty = false; lampMs = now;
  }
  // what falls shines in the light of the lamps nearest the view (precip.js): a place, a colour and candela each, no lights
  // of the scene. One that moves to another lamp fades out first (lamp-math.js nearestLamps)
  const POOL_CD = 37, POOL_RGB = LAMPS.rgb.value;
  const pools = Array.from({ length: Math.max(...Object.values(QUALITY).map(v => v.lamps)) }, () => ({ position: new THREE.Vector3(), color: new THREE.Color(), intensity: 0 }));
  let lampK = 0; // how far the lamps are on (lampsUp)
  const lampsOn = () => lampK > 0.02;
  const poolsAt = new THREE.Vector3(Infinity, 0, 0);
  /** The light of the lamps for a view on `at` (null: again at the last point, after the lamps or the light changed). */
  function placePools(at) {
    const k = lampsOn() ? q.lamps : 0;
    for (const { glass } of lamps.values()) for (const m of glass) m.emissiveIntensity = m.userData.lampDay + groundLit(m.name) * WX.sky.value.z + (litSurface(m.name) || (lampKind(m.name)?.field && !floods ? 0 : GLASS_LIT)) * lampK;
    LAMPS.box.value.w = k ? LAMP_LUX * lampK : 0;
    if (!k) { for (const l of pools) l.intensity = 0; return; }
    if (at) { if (at.distanceToSquared(poolsAt) < 4) return; poolsAt.copy(at); } else if (!isFinite(poolsAt.x)) return;
    paintLampMap();
    const near = nearestLamps(lampXyz, poolsAt.x, poolsAt.y, poolsAt.z, k);
    for (let i = 0; i < pools.length; i++) {
      const l = pools[i], n = near[i], to = n && lights[n.i];
      l.intensity = n ? POOL_CD * lampK * n.w * to.k : 0;
      if (n) { l.position.fromArray(to.at); l.color.setRGB(...to.kind.rgb).multiply(POOL_RGB); }
    }
  }
  const MIRROR_K = 0.5, SIGNAL_CD = 12, SIGNALS = 3; // UNVERIFIED, set by eye; of the traffic lights the nearest few
  const AHEAD = 30, MIRROR_REACH = 110, _ahead = new THREE.Vector3(); // metres: the lamps round a point before the eye, for a lamp down the street is mirrored near the eye
  const close = { of: null, lenses: null, at: new THREE.Vector3(), lamps: [], xyz: [], signals: [] }, ROAM = 20; // what may come near before the eye has gone ROAM metres on: a town has thousands, and each frame asks
  function gather(eye) {
    if (close.of === mirrored && close.lenses === signals.lenses && close.at.distanceTo(eye) < ROAM) return;
    const near = far => l => Math.hypot(l.at[0] - eye.x, l.at[2] - eye.z) < far + AHEAD + ROAM;
    close.of = mirrored; close.lenses = signals.lenses; close.at.copy(eye); close.lamps = mirrored.filter(near(MIRROR_REACH)); close.xyz = close.lamps.flatMap(l => l.at); close.signals = signals.lenses.filter(near(MIRROR_REACH / 2));
  }
  /** The lamps and the traffic lights that wet ground shows. */
  function mirrorLamps() {
    if (!MIRRORED) return; let i = 0;
    const put = (at, rgb, cd) => { if (cd <= 0) return; WET.value.set([...at, cd, ...rgb], 8 * i++); };
    if (q.mirrors && lampsOn() && wx.wet + wx.white > 0.02) {
      const eye = camera.position; gather(eye); camera.getWorldDirection(_ahead).setY(0).normalize().multiplyScalar(AHEAD).add(eye);
      for (const n of nearestLamps(close.xyz, _ahead.x, _ahead.y, _ahead.z, q.mirrors, MIRROR_REACH, 15)) { const { at, k, kind } = close.lamps[n.i]; put(at, kind.rgb.map((v, c) => v * POOL_RGB.toArray()[c]), MIRROR_K * LAMP_LUX * kind.h ** 2 * lampK * n.w * k); }
      const seen = facing(close.signals, eye); for (const n of nearestLamps(seen.flatMap(l => l.at), _ahead.x, _ahead.y, _ahead.z, SIGNALS, MIRROR_REACH / 2, 15)) put(seen[n.i].at, seen[n.i].rgb, SIGNAL_CD * lampK * n.w * seen[n.i].k);
    }
    if (i < MIRRORED) WET.value[8 * i + 3] = 0;
  }
  const GLASS_LIT = 5; // how bright a lamp's own glass is at night: the brightest thing there is (UNVERIFIED, set by eye)
  /** A mesh's vertices in the viewer's metres: as numbers to be counted (points-math.js), and counted. */
  const pointsOf = o => ({ at: spread(o.geometry.attributes.position, o.matrixWorld.elements), index: o.geometry.index?.array ?? null });
  const worldXyz = o => worldOf(pointsOf(o).at);
  /** The lamps of a tile: their glass, made ready to shine, and with `heads` what the light round each is found by. */
  function lampsIn(root, heads, listed = lampList && !guest?.includes(root)) { // listed: the site's list has them
    const m = new THREE.Matrix4(), p = new THREE.Vector3(), found = [], glass = new Set();
    root.traverse(o => {
      if (o.isInstancedMesh && /^Lamp_/i.test(o.name)) {
        if (listed || !heads) return;
        const bb = o.geometry.boundingBox ?? (o.geometry.computeBoundingBox(), o.geometry.boundingBox), posts = [];
        for (let i = 0; i < o.count; i++) {
          o.getMatrixAt(i, m); m.premultiply(o.matrixWorld);
          p.fromArray(postHead(bb.min.toArray(), bb.max.toArray())).applyMatrix4(m); posts.push(p.x, p.y, p.z);
        }
        found.push({ name: o.name, posts });
        return;
      }
      const mat = o.isMesh && !Array.isArray(o.material) ? o.material : null;
      const kind = lampKind(mat?.name, o.name); if (!kind && !litSurface(mat?.name)) return;
      if (mat.emissive && !kind?.beacon) { // a beacon's glass stays red glass: its light is the glow, which can flash
        if (mat.userData.lampDay === undefined) {
          const dark = !mat.emissive.getHex();
          mat.userData.lampDay = dark ? alwaysLit(mat.name) : mat.emissiveIntensity;
          if (dark) mat.emissive.copy(mat.color);
        }
        glass.add(mat);
      }
      // an instanced post's glass: its place comes from the post above
      if (kind && heads && !listed && !o.isInstancedMesh) found.push({ name: o.name, glass: mat.name, ...pointsOf(o) });
    });
    return { found, glass };
  }
  /** Light them after dark. `own`: the bodies of each mesh of glass, in the order of `found`. */
  function addLamps(root, { found, glass }, own = null) {
    let n = 0; const l = lampsOf(found.map(f => (!f.at ? f : own ? { ...f, own: own[n++] } : { ...f, xyz: worldOf(f.at) }))); if (!l.glows.length && !glass.size) return;
    lamps.set(root, { ...l, glass }); showLamps();
  }
  /** The site's list of all lamps (manifest `lamps`, tools/web-export/lamps.mjs), so that the lamps of tiles not in memory shine too; null: the lamps of each tile as it comes in. */
  function setLamps(packed) { lampList = packed ? { ...unpackLamps(packed), glass: new Set() } : null; if (lampList) lamps.set('list', lampList); showLamps(); }

  // --- post: AO (high quality only) ---
  let composer = null, gtao = null;
  function buildComposer() {
    composer = new EffectComposer(renderer); composer.readBuffer.depthTexture = new THREE.DepthTexture(innerWidth, innerHeight); // the scene goes there; resize() sets the size
    composer.readBuffer.samples = Math.min(4, renderer.capabilities.maxSamples); // as the canvas has without passes: else wires break into dashes and bare crowns into dots
    composer.addPass(new RenderPass(scene, camera));
    gtao = new GTAOPass(scene, camera, innerWidth, innerHeight);
    // the occlusion is multiplied over the finished picture and knows no fog: what the layer hides keeps none (at rest: exp(0) = 1)
    // nor is there any past 3 km: it is under a pixel wide there in the usual lens, and in the film's long ones the depth
    // buffer is too coarse for it, which left black specks on the skyline (not a mix by 0: a value that is no number stays)
    const ao = gtao.gtaoMaterial; ao.uniforms.wxFog = WX.fog;
    ao.fragmentShader = ao.fragmentShader.replace('void main() {', () => WXG.LAYER + '\nvoid main() {');
    ao.defines.FRAGMENT_OUTPUT = 'vec4( vec3( - viewPos.z > 3000.0 ? 1.0 : mix( 1.0, ao, ( 1.0 - smoothstep( 1500.0, 3000.0, - viewPos.z ) ) * exp( - wxLayer( cameraWorldMatrix[ 3 ].y, ( cameraWorldMatrix * vec4( viewPos, 1.0 ) ).y, length( viewPos ) ) ) ) ), 1.0 )';
    gtao.updateGtaoMaterial({ radius: 1.6, distanceExponent: 1.5, thickness: 2, scale: 1.1, samples: 12 });
    gtao.blendIntensity = 0.85;
    // both sides in its depth and normal pass: a wall drawn as one face (the scripted shells) seen from inside
    // is otherwise missing there, and the occlusion of what stands outside it (trees) shows on the wall
    gtao.normalMaterial.side = THREE.DoubleSide;
    // that pass draws with one opaque material what the picture shows (viewer/again.js). See-through glass is not in it: the occlusion is of what stands behind a
    // pane, not of the pane. Left out too: the sky's box, whose corners otherwise took occlusion and showed as cube seams in the sky (#476), and the trees'
    // cards and crowns (trees.js, growntrees.js), whose shaders stand each card and cut each leaf's outline, both lost in that pass; and the words on signs (words.js), whose shader
    // cuts each letter out of its rectangle: a board's own occlusion lies on its words
    const again = createAgain(renderer, scene); gtao.scene = again.scene;
    gtao.overrideVisibility = () => again.list(o => o === sky || o.userData.treeCard || o.material.userData?.words); gtao.restoreVisibility = () => again.done();
    // The occlusion is laid over the finished picture, so a crown before a wall would show the wall's: it is laid only where the picture shows what it was reckoned of
    const laid = gtao.blendMaterial, pass = gtao.render; Object.assign(laid.uniforms, { tShown: { value: null }, tDepth: { value: gtao.normalRenderTarget.depthTexture }, reach: { value: new THREE.Vector2() } });
    laid.fragmentShader = laid.fragmentShader.replace('void main() {', `uniform highp sampler2D tShown, tDepth; uniform vec2 reach;
      float away(highp sampler2D depth) { return reach.x * reach.y / (reach.y - texture2D(depth, vUv).x * (reach.y - reach.x)); }
      void main() { float shown = away(tShown);`).replace('intensity)', 'intensity * step(abs(away(tDepth) - shown), 0.2 + 0.01 * shown))');
    gtao.render = function (r, to, from, ...rest) { laid.uniforms.tShown.value = from.depthTexture; laid.uniforms.reach.value.set(camera.near, camera.far); pass.call(this, r, to, from, ...rest); };
    const out = new OutputPass(); out.material.fragmentShader = out.material.fragmentShader.replace(/\}\s*$/, `gl_FragColor.rgb += ${GRAIN};\n}`);
    composer.addPass(gtao); composer.addPass(out);
  }

  // --- textures per category ---
  const texCache = {};
  // a picture goes to the graphics chip as it arrives, not in the next draw, where several at once would hold that up; the view may be still then
  const arrive = t => { renderer.initTexture(t); onChange(true); };
  const fill = (t, url, rgba) => { bring(() => loadInto(t, url, { pictures, rgba })).then(arrive); };
  const made = async (t, origin) => { await pictures?.lend(new Map([[t, origin]])); arrive(t); };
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
    return loadInto(t, file, { first: true, pictures, rgba: map === 'landMap' ? undefined : NONE }).then(() => { if (CANOPY_U[map].value === t) { CANOPY_U[on].value = 1; arrive(t); } }, e => {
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

  // --- per-mesh screen-size culling ---
  let items = [], wide = []; // what the culling asks after, and what is too large for it; `on`: in the picture's scene when last looked at (standing)
  const tmpS = new THREE.Sphere();
  // The dial and the hands of a tower clock are culled as if they were this large (metres), so a dial seen from afar
  // never stands without its hands: each is drawn to 1,000 m on Low, where a dial is 4 pixels wide
  const CLOCK_R = 20;
  function register(root) {
    root.updateMatrixWorld(true);
    root.traverse(o => {
      if (!o.isMesh || !o.visible) return;
      const clock = clockPart(o.name);
      o.castShadow = !clock; o.receiveShadow = true; // a clock hangs closer to its wall than the shadow map can tell apart
      if (clock) for (const m of [].concat(o.material)) { m.polygonOffset = true; m.polygonOffsetUnits = -stepsAhead(o.name); }
      if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere();
      if (o.isInstancedMesh) o.computeBoundingSphere();
      const bs = (o.isInstancedMesh ? o.boundingSphere : o.geometry.boundingSphere).clone().applyMatrix4(o.matrixWorld);
      if (o.userData.treeLod) return; // trees.js culls these per instance
      const { culled, casts } = drawnAs(bs.radius, o.userData); // a piece of the land goes by the whole it is cut from
      const { gone = Infinity } = o.geometry.userData; // metres a pixel is wide where nobody misses it (far-lists.js)
      if (culled || gone < Infinity) items.push({ o, c: bs.center, r: clock ? Math.max(bs.radius, CLOCK_R) : bs.radius, gone, root, vol: -1, on: false });
      else { o.visible = true; wide.push({ o, c: bs.center, r: bs.radius, root, on: false }); }
      if (!casts) o.castShadow = false; // far-field ground: receives only
    });
  }
  let cullK = QUALITY.medium.cull, lastCull = 0;
  function cull(force) {
    const now = performance.now(); if (!force && now - lastCull < 200) return; lastCull = now;
    const p = camera.position;
    // near or inside a building with a real interior, everything inside it stays drawn (see setInteriors)
    const near = interiors.length ? nearVolumes(interiors, p) : [], zoom = zoomOf(camera.fov), sharp = sharpness(camera.fov, innerHeight * fullRatio()); // a long lens shows small things large; a slow moment's softer picture drops nothing more
    for (const it of items) {
      if (it.o.userData.treeLod) continue; // trees.js culls these per instance
      const d = Math.max(1, p.distanceTo(it.c) - it.r);
      const inside = it.vol >= 0 && near.includes(it.vol), v = inside || bigEnough(it, d, { zoom, share: cullK, sharp });
      if (v === it.o.visible) continue; it.o.visible = v;
      if (inside) throwsNow(it); else if (it.r > 1.5) throwsLater(it.c, it.r); // a building's rooms show all at once; else what shows from here on is small yet, and tiny things do not move the shadow map
    }
  }

  let q = QUALITY.medium, qName = 'medium';
  function applyShadows() {
    const on = q.shadows > 0; // at every hour and in every weather: to switch them compiles every material again
    if (renderer.shadowMap.enabled !== on || sun.castShadow !== on) {
      renderer.shadowMap.enabled = on; sun.castShadow = on;
      if (!on) { sun.shadow.map?.dispose(); sun.shadow.map = null; } // up to 4096² of GPU memory
      scene.traverse(o => { if (o.material) for (const m of [].concat(o.material)) m.needsUpdate = true; });
    }
  }
  function applyQuality(name) {
    qName = name; q = QUALITY[name];
    applyScale(1);
    if (q.shadows) { sun.shadow.mapSize.set(shadowPx(), shadowPx()); sun.shadow.map?.dispose(); sun.shadow.map = null; }
    applyShadows(); shadowDirty = true;
    cullK = q.cull; macroUniform.value = q.macro ? 1 : 0; placePools(null);
    applyLight(); // the clouds on the visible sky (Low: weather's only)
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

  // --- adaptive resolution: a share of the full one while the view moves on a slow GPU (viewer/pace.js says which and when) ---
  let applied = 1;
  // phone screens are dense: one device pixel per CSS pixel looks soft, so Low still gets 1.5 there
  function fullRatio() { return Math.min(devicePixelRatio, COARSE && qName === 'low' ? 1.5 : q.pixelRatio); }
  function applyScale(s) {
    applied = s;
    renderer.setPixelRatio(fullRatio() * s);
    resize();
  }

  // --- the shadow map: drawn again only for a change that it shows ---
  // `shadowDirty` asks for it now: the light turned, the box moved, a tile or a level of one came into the box or left it, a door or a train moves, new trees have
  // grown. `shadowLate` may wait for the view to rest, or LATE_MS: something small or far off shows from here on, or stops, or a tree in the box went over to its card.
  const LATE_MS = 4000, LAPSE_MS = 250;
  const focus = new THREE.Vector3(), ahead = new THREE.Vector3(), eyeWas = new THREE.Vector3(Infinity, 0, 0), turnWas = new THREE.Quaternion(), ball = new THREE.Sphere();
  let shadowLate = false, shadowMs = 0, box = null, fixedHalf = null, under = null, came = 0, kids = 0; // came: 1 a tile has another level, 2 something came or went
  /** Half the width (m) of the box that casts shadows, fixed for a shot of the film: its shadows do not change sharpness on the way. null: by the view's distance. */
  function setShadowHalf(m) { fixedHalf = m; shadowDirty = true; }
  /** Whether something at `c` (THREE.Vector3), `r` metres round it, stands where the map was drawn last. */
  const inBox = (c, r) => { ball.center.copy(c); ball.radius = r; return sun.shadow.getFrustum().intersectsSphere(ball); };
  function throwsLater(c, r) { if (!shadowLate && !shadowDirty && inBox(c, r)) shadowLate = true; }
  function throwsNow({ o, c, r }) { if (!shadowDirty && r > 1.5 && o.visible && o.castShadow && inBox(c, r)) shadowDirty = true; }
  /** What of the tiles stands in the scene: whatever came into the box or left it needs a new map. Another level of a tile throws nearly the same shadow, so that waits. */
  function standing() {
    const swap = came === 1; came = 0;
    for (const list of [items, wide]) for (const it of list) {
      const on = stands(it.o, scene); if (on === it.on) continue; it.on = on; if (!swap) throwsNow(it); else if (it.r > 1.5 && it.o.castShadow) throwsLater(it.c, it.r);
    }
  }
  /** Lay the box for the view: round what an orbit view looks at, round a walker, and in flight on the ground ahead. */
  function aimShadows(target) {
    let half, wants; const eye = camera.position;
    if (fixedHalf === null && !target && under !== null) {
      const f = flightBox(eye.y - under, camera.getWorldDirection(ahead).toArray());
      wants = { at: [eye.x + f.ahead[0], under, eye.z + f.ahead[1]], half: f.half, box: stepOver(f.half, box?.box), slack: SLACK.fly };
    } else { half = fixedHalf ?? shadowHalf(eye.distanceTo(focus)); wants = { at: focus.toArray(), half, box: half, slack: target ? SLACK.orbit : SLACK.walk }; }
    // between two maps of a time lapse the box stands as the last one was drawn
    box = shadowBox(box, wants, (lapsing && !shadowDirty ? keyWas : keyDir).toArray(), shadowPx() || 2048, shadowDirty);
    if (box.moved) shadowDirty = true;
    const { reach } = box, sc = sun.shadow.camera, texel = 2 * reach / box.px;
    if (sc.right !== reach) { sc.left = -reach; sc.right = reach; sc.top = reach; sc.bottom = -reach; sc.near = 10; sc.far = 4000; sc.updateProjectionMatrix(); }
    // how far behind its caster a shadow begins, in metres along the light over the box's depth: near the eye the map is fine, and a hedge's shadow must
    // meet its foot; 0.8 m, right for the widest boxes, left cars and hedges floating. The overhead light grazes nothing but slopes: 0.4 m and most of a texel
    sun.shadow.bias = -(keyTop ? 0.4 + 0.7 * texel : Math.min(0.8, 0.06 + 0.8 * texel)) / 3990;
    sun.target.position.fromArray(box.at); sun.position.copy(sun.target.position).addScaledVector(keyDir, 1500);
  }
  /** Tell the shader where the shadows end. A box that is not the one laid here (tools/teaser/page.mjs lays its own) has them to its edge. */
  function endShadows() {
    const own = box && sun.shadow.camera.right === box.reach && box.at.every((v, k) => sun.target.position.getComponent(k) === v), [x, y, z] = own ? box.fade : [0.5, 0.5, 1];
    Object.assign(SHADE_AT.value, { x, y, z });
  }
  // What throws a shadow without a place in the picture's own lists (trees.js: the trees and plants in the box, in the picture or not). They stand in the scene
  // for the shadow pass alone: three.js asks for the light's matrices after it has listed the picture and before it goes through the scene for the map.
  const casters = new THREE.Group(), none = casters.children; let thrown = null; casters.name = 'shadow_casters'; casters.visible = false; scene.add(casters);
  const lay = sun.shadow.updateMatrices;
  sun.shadow.updateMatrices = function (...light) {
    lay.apply(this, light); parts?.forShadow(this.getFrustum());
    if (thrown) { casters.children = thrown(this.getFrustum()); casters.visible = true; } // borrowed, not re-parented
  };
  const clear = scene.onAfterRender = () => { casters.visible = false; casters.children = none; };
  // --- who walks: its bones come from viewer/avatar.js, what light it keeps off the ground from here ---
  let walker = null;
  /** `group` stands in the scene while someone walks there in third person; `write(points)` sets the places of its body (FOOTING). */
  function setWalker(group, write) { walker = { group, write }; }
  function lightFooting() {
    const at = FOOT.value, on = !!walker?.group.visible && walker.write(at); at[FOOTING.hips].w = on ? 1 : 0; if (!on) return;
    const { x, y, z } = walker.group.position, sky = { mapped: q.shadows > 0, grey: keyTop, sun: wx.s.sun, shadow: wx.s.shadow };
    const lamp = lampsOn() ? lampShadow(mapped, x, y, z) : null; if (lamp) at[FOOTING.lamp].set(...lamp.to, lamp.dark); else at[FOOTING.lamp].w = 0;
    at[FOOTING.heelL].w = patchOnDirect(elevation, sky); at[FOOTING.sun].set(keyDir.x, keyDir.y, keyDir.z, sunShadow(elevation, sky));
  }
  /** Follow the view: shadow box, sky and culling. `settle` forces a cull (call it when the camera stops). */
  function update(target, settle = false) {
    focus.copy(target ?? camera.position);
    placePools(focus); mirrorLamps(); lightFooting();
    glowMat.size = zoomOf(camera.fov); // three.js sizes sprites by the distance alone
    const now = performance.now(), rests = atRest(eyeWas.distanceTo(camera.position), turnWas.angleTo(camera.quaternion), camera.position.distanceTo(focus)); eyeWas.copy(camera.position); turnWas.copy(camera.quaternion);
    if (wetGround.step(now)) applyLight();
    clear(); // after a draw that threw
    if (came && sun.castShadow) standing();
    if (lapsing && now - shadowMs >= LAPSE_MS && keyDir.distanceToSquared(keyWas) > 1e-10) shadowDirty = true;
    aimShadows(target);
    sky.position.copy(camera.position);
    cull(settle);
    if (kids !== scene.children.length) { kids = scene.children.length; shadowLate = true; } // a module put something into the scene, or took it away
    if (shadowLate && (rests || now - shadowMs > LATE_MS)) shadowDirty = true;
    if (shadowDirty && sun.castShadow) { sun.shadow.needsUpdate = true; shadowDirty = shadowLate = false; shadowMs = now; keyWas.copy(keyDir); }
    drawMap();
  }
  // --- the height map: what stands highest over each spot round the view, seen straight down, so rain and snow stay
  // out of arcades, porches and rooms. One depth texture for the page's life; drawn only while something falls or lies,
  // when the view has moved an eighth of it, or a tile came or went, at most twice a second ---
  const mapNear = COARSE ? MAP.liteSize : MAP.size, mapPx = COARSE ? MAP.litePx : MAP.px;
  const mapTarget = new THREE.WebGLRenderTarget(mapPx, mapPx, { format: THREE.RedFormat, depthTexture: WX.cover.value[0] });
  const mapCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, MAP.deep); mapCam.up.set(0, 0, -1);
  const mapMat = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, colorWrite: false, fog: false });
  let mapM = mapNear, mapAt = null, mapDirty = true, mapMs = 0, mapTimer = 0;
  /** How high over the campus the eye is, or how far from what it looks at. */
  const eyeUp = at => Math.max(camera.position.distanceTo(at), camera.position.y - 125);
  // a crown lets rain and snow through, and a branch is thinner than a texel; a train and the walker move on
  const noShelter = o => o === sky || o.isPoints || o.isLine || o.isSprite || o.userData.treeCard || o.userData.treeLod || o.userData.noShelter || /^(Tree_|T_|Icosphere)/.test(o.name)
    || (o.isMesh && [].concat(o.material).every(m => m?.transparent || m?.userData.leaf || m?.userData.cat === 'decal'));
  function drawMap() {
    if (!(wx.wet || wx.white || wx.s.rain || wx.s.snow)) return;
    const wide = mapSize(eyeUp(focus), mapM, mapNear, MAP.wide * mapNear); if (wide !== mapM) { mapM = wide; mapAt = null; }
    const [fx, fz] = mapFocus(camera.position, focus, mapM), c = mapCentre(fx, fz, mapAt, mapM, mapPx), top = Math.round(focus.y / 10) * 10 + MAP.top, now = performance.now();
    if (mapAt && c === mapAt && !mapDirty && Math.abs(top - WX.box.value.w) < 25) return;
    const jumped = !mapAt || Math.max(Math.abs(c[0] - mapAt[0]), Math.abs(c[1] - mapAt[1])) > mapM / 2; // a cut: the old map is of another place
    if (!jumped && now - mapMs < 500) { mapTimer ||= setTimeout(() => { mapTimer = 0; onChange(true); }, 500); return; } // later, but surely: a still view asks for no frame
    const was = renderer.getRenderTarget(), shadow = sun.shadow.needsUpdate, hid = [], shown = [];
    for (const it of items) if (!it.o.visible && it.r > 1) { it.o.visible = true; shown.push(it.o); } // a porch too small for this view is a roof all the same
    scene.traverseVisible(o => { if (!o.userData.page && noShelter(o)) { hid.push(o); o.visible = false; } }); // a page (parts.js) shows what of its parts stands
    mapCam.left = mapCam.bottom = -mapM / 2; mapCam.right = mapCam.top = mapM / 2; mapCam.updateProjectionMatrix();
    mapCam.position.set(c[0], top, c[1]); mapCam.lookAt(c[0], top - 1, c[1]); mapCam.updateMatrixWorld();
    sun.shadow.needsUpdate = false; scene.overrideMaterial = mapMat; // the shadow map waits for the frame it belongs to
    try { renderer.setRenderTarget(mapTarget); renderer.render(scene, mapCam); } finally {
      renderer.setRenderTarget(was); scene.overrideMaterial = null; sun.shadow.needsUpdate = shadow;
      for (const o of hid) o.visible = true;
      for (const o of shown) o.visible = false;
    }
    Object.assign(WX.box.value, { x: c[0], y: c[1], z: 1 / mapM, w: top }); mapAt = c; mapDirty = false; mapMs = now;
  }
  /** What the scene is drawn into: null for the page's canvas, on High the composer's first target. A compile must know (compile.js `into`). */
  const plainShade = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide })); // as three.js makes it for a wall (WebGLShadowMap): warm() has its shader built
  const drawTarget = () => (q.ao && composer ? composer.renderTarget1 : null);
  /** Draw one frame, at the full resolution or at `share` of it. Another share than the last frame's makes the drawing surface anew. */
  function render(share = 1) {
    drew = true;
    if ((+share || 1) !== applied) applyScale(+share || 1);
    endShadows();
    if (q.ao && composer) composer.render(); else renderer.render(scene, camera);
  }
  /** The full resolution at once, without a picture: for what draws in the world's place (app.instead). The canvas is empty then. */
  function sharpen() { if (applied !== 1) applyScale(1); }
  /** The woods of the land beyond in their season (viewer/season-math.js woodsOn); trees.js dresses those that stand. */
  function setWoods(woods, lawn) { WXG.WOODS.value.set(woods); WXG.LAWN.value.set(lawn); onChange(); }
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
          m.forceSinglePass = true; // three.js would draw it two times, back and front, and work its program out anew for each: a flat sheet looks the same
          // a decal (stain, drip, soft edge; the exporter's procedural masks, #272) lies on or a few mm off its surface:
          // drawn a little nearer, so it never flickers through it
          if (m.userData.cat === 'decal') { m.polygonOffset = true; m.polygonOffsetFactor = -1; m.polygonOffsetUnits = -4; }
        }
      }
    });
  }
  // Window glass of a building with no modelled interior: a solid, opaque pane, with nothing drawn behind it. A building
  // stays solid until its interior is built (fake rooms in perspective stood here before: they slid as one walked past).
  // `vol` (glass near a building with a real interior, see setInteriors): vertical glass inside a volume
  // grown by GLASS_GROW is real glass; 2 also draws it see-through (clear glazing), 1 keeps it opaque.
  // 3 (dark glazing) is see-through like 2 but darker; in a rough volume only from inside it: a rough
  // interior's shell lays its dark panes on its own wall (precast, stucco, brick a few cm behind), so from
  // outside the pane stays solid as it does on a building with no interior.
  const LIT = { value: 0.6 }; // the share of rooms with their light on (setSun)
  // What stands behind a pane, worked out for each corner of it from the room's dice (window-math.js roomLightsOf), so a
  // pixel has two edges and one mirrored ray to do. Everything lies in the pane itself: nothing shifts as one walks past.
  // vGi: across the room (-1 to 1), up it, where the blind ends, where the curtains begin. UNVERIFIED, set by eye.
  const PANE_ROOM = town => `
          bool giUp = abs(normalize(mat3(giM) * objectNormal).y) < 0.5, giOwn = giUp && room.w < 0.999; // an instanced pane has no room, only the dice of its place: nothing hangs in it, nor in a pane that lies flat, which has no light either
          bool giOpen = room.y > 0.998 && room.w < 0.999;
          vec2 giDice = room.xy; if (!giOwn) { vec3 giAt3 = floor(vec3(giM[3]) + 0.5); giDice = fract(sin(vec2(dot(giAt3, vec3(12.9898, 78.233, 37.719)), dot(giAt3, vec3(39.346, 11.135, 83.155)))) * vec2(43758.5453, 24634.6345)); }
          float giBits = (giDice.y * 255.0 + 0.5) / 64.0, giK = giOwn ? floor(giBits) : ${town ? '3.0' : '0.0'}, giD = fract(giBits);${town ? ' float giTrade = 0.0; if (abs(giK - 1.0) < 0.5) { giTrade = floor(giD * 4.0); giD = fract(giD * 4.0); } // what the shop sells (window-math.js TRADES)' : ''}
          bool giHome = giK < 0.5, giShop = ${town ? 'abs(giK - 1.0) < 0.5' : 'false'}, giWide = ${town ? 'false' : 'giK > 0.5'}, giNave = ${town ? 'giOwn && giK > 2.5 && giD < 0.5' : 'false'}; // the hall of a church (window-math.js NAVE)
          float giE = fract(giDice.x * 157.6 + giD * 7.3), giF = fract(giDice.x * 97.4 + giD * 19.7);
          float giPale = giHome ? ${town ? 'mix(PALE, 0.62, giCity)' : 'giD > 0.499 ? mix(PALE, 0.62, giCity) : 0.8 * PALE'} : giK < 2.5 && !giShop ? 0.8 * PALE : 0.0, giQ = giE / max(giPale, 1e-3);
          vGi = vec4(giOwn ? room.w * 2.0 - 1.0 : 0.0, giOwn ? room.z : 0.7, 2.0, 2.0);
          if (giQ < 1.0) { if (${town ? '!giHome || giQ < 0.5' : 'true'}) vGi.z = mix(0.3, 0.8, giF); else if (giQ < 0.85) vGi.w = mix(0.45, 0.75, giF); else vGi.z = 0.04; }
          vGiTone = vec4(giShop ? vec3(giE, giF, giD) : mix(vec3(0.5, 0.46, 0.38), vec3(0.42, 0.44, 0.46), giF) * (0.75 + 0.5 * giD), 0.07 * max(0.0, (giM * vec4(transformed, 1.0)).y - cameraPosition.y) + (giShop ? 0.3 : 0.0)); // a shop has its dice here; w: the higher the pane, the lower the roofs it mirrors, and a shop looks across the whole street
          bool giOn = giDice.x < (giShop ? 1.45 * giLit : giLit);
          float giDusk = min(1.0, 1.6 * giCity); // the lamps go on before it is dark
          float giFull = giShop ? mix(0.05, 0.5, giDusk) * ${town ? '(giTrade < 0.5 ? 0.6 + 0.6 * giD : giTrade < 2.5 ? 1.1 + 0.5 * giD : 0.7 + 0.5 * giD)' : '1.0'} : giHome ? giDusk * (0.18 + 0.5 * giD * giD) : giK < 2.5 ? mix(0.03, 0.24, giDusk) * (0.7 + 0.3 * giD) : giDusk * (giNave ? 0.15 : 0.2 + 0.16 * giD);
          vGiGlow.rgb = !giUp ? vec3(0.0) : giOn ? giFull * mix(vec3(1.0, 0.62, 0.3), vec3(1.0, 0.93, 0.82), giHome ? giF : giShop ? ${town ? '(giTrade < 0.5 ? 0.02 + 0.35 * giF : giTrade < 1.5 ? 0.95 : 0.4 + 0.5 * giF)' : '0.5'} : giNave ? 0.1 : 0.85 + 0.15 * giF) * (giNave ? 1.15 - 0.7 * vGi.y : 0.55 + 0.45 * vGi.y) * (giHome ? 1.0 + 0.5 * vGi.x * (giE - 0.5) : 1.0) : vec3(0.010, 0.011, 0.014) * giCity;
          vGiGlow.a = giShop ? ${town ? '0.6 + 0.2 * giTrade' : '1.0'} : 0.0;${town ? '' : `
          // the campus: one window is an office or a student's room, each with its own light; a glass wall, a hall or a stair (giWide, none in a residence hall) is looked into (PANE_HALL), and one with its lamps off has some light from the corridor
          // (window-math.js USES has what a building is for: lamps of every strength and color in a residence hall, one even light in the offices, plain white on the stairs of a deck)
          bool giStudents = giHome && giD > 0.499, giDeck = giK > 2.5 && giD < 0.2; float giS = fract(2.0 * giD);
          if (giUp && (giOn || giWide)) vGiGlow.rgb = (giWide ? mix(0.04, 0.8, giDusk) * (0.6 + 0.4 * giD) * (giOn ? 1.0 : 0.12) : mix(0.03, giStudents ? 0.1 + 0.9 * giS * giS : 0.3 + 0.2 * giS, giDusk)) * (giDeck ? vec3(1.0, 0.99, 0.95) : mix(vec3(1.0, 0.66, 0.36), vec3(1.0, 0.9, 0.76), giWide ? 0.25 + 0.45 * giF : giStudents ? 0.9 * giF * giF : 0.6 + 0.4 * giF));
          if (giWide) { vec2 giN = normalize((mat3(giM) * normal).xz); vGi.x = dot((giM * vec4(transformed, 1.0)).xz, vec2(-giN.y, giN.x)); vGi.w = 1e6; vGiGlow.a = giDeck ? 0.8 : giK > 2.5 ? 1.0 : 1.4; } // vGi.x: metres along the wall; w: 0.8 the bare stairs of a deck, 1 a hall or a stair, which has no desks, 1.4 a glass wall`}          if (giOpen) { vGi = vec4(room.w * 255.0 / 127.0 - 1.0, room.z, room.x * ${INWARD.toFixed(1)}, 2.0); vGiGlow = vec4(vec3(giDusk), 2.0); }`;
  // An opening (window-math.js openingsOf): the way into a garage has no glass. vGi: across it (-1 to 1), up it, metres inward; its lamps are on day and night. What the model's box ends with, its back
  // wall, is looked through: the eye's way goes on to the floor, a wall or the ceiling of a garage DEEP metres longer. Daylight fades inward from the opening, so all of it takes the light that falls on
  // the opening itself. UNVERIFIED, by eye: nobody saw the inside.
  const PANE_OPENING = `
          const float DEEP = 16.0, LAMPS = 3.4;
          vec3 opPos = -vViewPosition, opX = dFdx(opPos), opY = dFdy(opPos), opUp = viewMatrix[1].xyz;
          bool opSide = abs(vGi.x) > 0.9999, opFlat = opSide || (vGi.y > 0.0001 && vGi.y < 0.9999);
          vec2 opA = vec2(dFdx(vGi.x), dFdy(vGi.x)), opB = opFlat ? vec2(dFdx(vGi.y), dFdy(vGi.y)) : vec2(dFdx(vGi.z), dFdy(vGi.z)); // two numbers that change on this face: what a metre of each is
          if (opFlat && opSide) opA = vec2(dFdx(vGi.z), dFdy(vGi.z));
          float opDet = opA.x * opB.y - opA.y * opB.x; opDet = abs(opDet) < 1e-12 ? 1e-12 : opDet;
          vec3 opS = (opX * opB.y - opY * opB.x) / opDet, opT = (opY * opA.x - opX * opA.y) / opDet, opIn = !opFlat ? normalize(opT) : opSide ? normalize(opS) : -normalize(vNormal);
          float opWide = opFlat && opSide ? 4.0 : clamp(length(opS), 0.5, 40.0), opHigh = opFlat ? clamp(length(opT), 1.0, 9.0) : 3.5; // half its width, its height
          vec3 opAt = vec3(vGi.x * opWide, vGi.y * opHigh, vGi.z);
          int opFace = !opFlat ? (vGi.y > 0.5 ? 2 : 0) : 1;
          if (opFlat && !opSide) {
            vec3 opE = normalize(opPos), opWay = vec3(dot(opE, normalize(opS)), dot(opE, opUp), max(dot(opE, opIn), 0.02)), opTo = vec3((opWay.x > 0.0 ? opWide : -opWide) - opAt.x, (opWay.y > 0.0 ? opHigh : 0.0) - opAt.y, DEEP) / (sign(opWay) * max(abs(opWay), 1e-4));
            float opGo = min(opTo.x, min(opTo.y, opTo.z)); opFace = opGo == opTo.y ? (opWay.y > 0.0 ? 2 : 0) : opGo == opTo.x ? 1 : 3; opAt += opWay * opGo;
          }
          vec2 opPx = min(vec2(fwidth(opAt.x), fwidth(opAt.z)), 1.5) + 1e-4;
          float opRows = max(1.0, floor(opWide / 3.2 + 0.5)), opRow = 2.0 * opWide / opRows, opBeside = (fract((opAt.x + opWide) / opRow) - 0.5) * opRow, opAlong = (fract(opAt.z / LAMPS) - 0.5) * LAMPS, opOver = opHigh - 0.1 - opAt.y;
          float opNear = 1.0 / (1.0 + opBeside * opBeside + opAlong * opAlong + opOver * opOver), opDay = 1.0 / (1.0 + 0.09 * opAt.z * opAt.z), opFar = exp(-0.07 * opAt.z);
          vec3 opHue = opFace == 0 ? vec3(0.3, 0.29, 0.275) : opFace == 2 ? vec3(0.34, 0.335, 0.32) : mix(vec3(0.24, 0.235, 0.22), vec3(0.42, 0.41, 0.385), step(1.1, opAt.y));
          float opLamp = opFace == 2 ? giBar(0.08 - abs(opBeside), opPx.x) * min(1.0, 0.16 / opPx.x) * giBar(0.62 - abs(opAlong), opPx.y) * min(1.0, 1.24 / opPx.y) : 0.0;
          diffuseColor.rgb = opHue * opDay * (opFace == 2 ? 0.45 : opFace == 0 ? 0.95 : 0.65); normal = opFace == 2 ? -opUp : -opIn; /* no sun on a ceiling */ metalnessFactor = 0.0;
          totalEmissiveRadiance += vec3(1.0, 0.95, 0.84) * opFar * (opHue * mix(0.3, 1.0, vGiGlow.g) * (opFace == 2 ? 0.1 : (opFace == 0 ? 2.2 : 1.0) * opNear + 0.04) + mix(0.45, 1.5, vGiGlow.g) * opLamp);`;
  // The room of a shop behind its glass, in metres as the opening above: the eye's way goes on to the back wall, the floor or the ceiling, and past a counter that stands in between, so all of it lies still as one
  // walks past. It has no side walls: panes beside each other look into one room. Each shop has its own depth, paint, lamps and light, and some are closed and have one lamp on at the back. UNVERIFIED, by eye.
  const PANE_SHOP = `
            vec3 shE = normalize(-vViewPosition), shIn = -normalize(vNormal) * faceDirection, shSide = normalize(cross(shIn, giUpward)); shSide *= dot(vec2(dFdx(vGi.x), dFdy(vGi.x)), vec2(dot(giDx, shSide), dot(giDy, shSide))) > 0.0 ? -1.0 : 1.0; // vViewPosition runs from the surface to the eye
            vec2 shWay = vec2(dot(shE, shSide), dot(shE, giUpward)) / max(dot(shE, shIn), 0.06); // metres aside and up for each metre inward
            float shDeep = 3.5 + 4.5 * vGiTone.b, shHigh = giMetres.y + 0.35, shFoot = giMetres.y > 2.7 ? 0.0 : -0.5, shEnd = shWay.y > 0.0 ? (shHigh - giP.y) / max(shWay.y, 1e-4) : (giP.y - shFoot) / max(-shWay.y, 1e-4), shGo = min(shDeep, shEnd);
            bool shEat = vGiGlow.a < 0.7, shCare = !shEat && vGiGlow.a < 0.9, shGoods = vGiGlow.a > 0.9 && vGiGlow.a < 1.1;
            // what stands in the middle: tables, each with a gap to the next, chairs by a counter, racks as high as a chest, or one long counter
            float shAt = (shEat ? 0.3 : 0.45) * shDeep, shCut = shEat ? 1.5 : shCare ? 1.3 : 2.4, shPlace = (giP.x + shWay.x * shAt) / shCut + vGiTone.r, shUp = giP.y + shWay.y * shAt - shFoot, shSlot = abs(fract(shPlace) - 0.5) * shCut;
            float shDesk = step(shAt, shGo) * (shEat ? step(shSlot, 0.42) * (step(abs(shUp - 0.74), 0.03) + step(shSlot, 0.04) * step(shUp, 0.74) + step(0.3, shSlot) * step(shUp, 0.9) * step(0.45, shUp)) : shCare ? step(shSlot, 0.3) * step(shUp, 1.15) : shGoods ? step(shSlot, 1.0) * step(shUp, 1.45) : step(shUp, 1.05)); shDesk = min(shDesk, 1.0); shGo = mix(shGo, shAt, shDesk);
            vec3 shP = vec3(giP + shWay * shGo, shGo); float shPx = giPx.y * (1.0 + shGo / max(length(vViewPosition), 0.5)), shOver = shHigh - shP.y;
            bool shBack = shEnd >= shDeep || shDesk > 0.5;
            vec3 shPaint = vGiTone.g < 0.4 ? vec3(0.5, 0.45, 0.36) : vGiTone.g < 0.6 ? vec3(0.3, 0.33, 0.27) : vGiTone.g < 0.8 ? vec3(0.34, 0.2, 0.13) : vec3(0.22, 0.26, 0.32), shWood = vec3(0.2, 0.125, 0.07);
            if (shCare) shPaint = mix(vec3(0.5, 0.5, 0.48), shPaint, 0.25);
            if (shDesk > 0.5) { shPaint = shCare ? vec3(0.06, 0.05, 0.05) : shWood * (0.7 + 0.6 * vGiTone.r);
              if (shGoods) { vec2 shBox = vec2(shP.x / 0.16, shUp / 0.36); float shOne = mix(fract(floor(shBox.x) * 0.755 + floor(shBox.y) * 0.569), 0.5, clamp(shPx / 0.1 - 0.4, 0.0, 1.0)); shPaint = mix(shWood * 0.5, shOne < 0.35 ? vec3(0.34, 0.07, 0.05) : shOne < 0.55 ? vec3(0.3, 0.25, 0.16) : shOne < 0.75 ? vec3(0.07, 0.15, 0.24) : vec3(0.42, 0.33, 0.1), step(fract(shBox.y), 0.78) * step(0.12, shUp)); } }
            else if (shBack) { // shelves on the wall, and what stands on them; a doorway to the back
              float shCell = shP.x / 0.22 + 17.0 * vGiTone.r, shRow = (shP.y - shFoot) / 0.42, shDice = fract(floor(shCell) * 0.755 + floor(shRow) * 0.569 + vGiTone.b), shFar = clamp(shPx / 0.12 - 0.4, 0.0, 1.0);
              float shShelf = (shGoods ? 1.0 : shEat ? step(0.72, fract(floor(shCell / 14.0) * 0.618 + vGiTone.b)) : 0.0) * step(1.0, shRow) * step(shRow, 5.0), shThing = mix(giBar(0.2 + 0.55 * shDice - fract(shRow), shPx / 0.42) * step(0.15, shDice), 0.4, shFar);
              vec3 shHue = mix(shDice < 0.5 ? vec3(0.19, 0.15, 0.11) * (0.5 + shDice) : shDice < 0.65 ? vec3(0.22, 0.07, 0.05) : shDice < 0.8 ? vec3(0.08, 0.13, 0.17) : vec3(0.36, 0.33, 0.27), vec3(0.19, 0.15, 0.12), shFar);
              shPaint = mix(shPaint, mix(shWood * 0.6, shHue, shThing), shShelf * 0.9); shPaint *= 1.0 - 0.85 * (1.0 - shShelf) * step(0.72, fract(floor(shCell / 14.0) * 0.755 + vGiTone.r)) * giBar(0.45 - abs(fract(shCell / 14.0) - 0.5) * 3.08, shPx) * giBar(2.05 - shP.y + shFoot, shPx);
              // mirrors over a counter, menu boards, or framed sheets
              float shHigh2 = shP.y - shFoot, shHang = abs(fract(shP.x / (shEat ? 1.25 : 1.3) + vGiTone.g) - 0.5) * 1.3, shPane = giBar((shEat ? 0.52 : shCare ? 0.34 : 0.26) - shHang, shPx) * (shGoods ? 0.0 : shEat ? giBar(0.36 - abs(shHigh2 - 2.2), shPx) : shCare ? giBar(0.55 - abs(shHigh2 - 1.55), shPx) : giBar(0.34 - abs(shHigh2 - 1.65), shPx) * step(0.4, fract(floor(shP.x / 1.3 + vGiTone.g) * 0.618 + vGiTone.r)));
              shPaint = mix(shPaint, shCare ? vec3(0.62, 0.66, 0.68) : shEat ? mix(vec3(0.035, 0.035, 0.03), vec3(0.5, 0.42, 0.28), 0.5 * step(0.55, fract(shHigh2 / 0.11)) * step(shHang, 0.42)) : vec3(0.6, 0.58, 0.52), shPane); if (shCare) shPaint = mix(shPaint, vec3(0.2, 0.17, 0.15), giBar(0.06 - abs(shHigh2 - 0.88), shPx));
            } else shPaint = shWay.y > 0.0 ? vec3(0.42, 0.4, 0.36) : mix(shWood, vec3(0.2, 0.19, 0.17), step(0.5, vGiTone.r)) * (0.85 + 0.3 * step(0.5, fract(shP.x / 0.6)) * (1.0 - clamp(shPx / 0.3, 0.0, 1.0)));
            // lamps in rows under the ceiling, the light under each, and the dark between and behind them
            float shStep = 1.8 + 1.4 * vGiTone.r; vec2 shLamp = (fract(vec2(shP.x, shP.z - 0.4) / shStep) - 0.5) * shStep; bool shShut = vGiTone.g > 0.72 && vGiTone.r > (shEat ? 0.7 : 0.35); // one in six or so is closed
            float shNear = shShut ? exp(-0.9 * (shDeep - shP.z)) : 0.3 + 1.1 / (1.0 + (shBack ? shLamp.x * shLamp.x : dot(shLamp, shLamp)) + 0.6 * shOver * shOver);
            giLamps = !shShut && !shBack && shWay.y > 0.0 ? giBar(0.11 - length(shLamp), 2.0 * shPx) * smoothstep(0.02, 0.03, vGiGlow.g) * min(1.0, 0.03 / (shPx * shPx)) : 0.0;
            giRoom = shPaint * 1.9 * shNear * exp(-0.05 * shP.z) * (shShut ? 0.5 : 1.0);`;
  // A glass wall, a hall or a stair of the campus: the eye's way goes on to the back wall, the floor or the ceiling as in a shop, and past desks and seats in between. Lamps in rows along the whole wall, so panes beside
  // each other look into one space. One window by itself, and all glass of a residence hall, may be a student's room: no room is drawn there (the repository has no interiors of housing), only light that is strongest near a lamp. UNVERIFIED, by eye.
  const PANE_HALL = `
          if (vGiGlow.a > 0.5) {
            vec3 haE = normalize(-vViewPosition), haIn = -normalize(vNormal) * faceDirection, haSide = normalize(cross(vNormal, giUpward));
            vec2 haWay = vec2(dot(haE, haSide), dot(haE, giUpward)) / max(dot(haE, haIn), 0.06);
            float haHigh = clamp(length(giRise) / max(length(vec2(dFdx(vGi.y), dFdy(vGi.y))), 1e-6), 2.4, 9.0), haDeep = mix(6.5, 11.0, smoothstep(4.0, 7.0, haHigh)), haEnd = (haWay.y > 0.0 ? 1.0 - vGi.y : vGi.y) * haHigh / max(abs(haWay.y), 1e-4);
            float haAt = 0.4 * haDeep, haSeat = floor((vGi.x + haWay.x * haAt) / 1.7), haDesk = step(1.2, vGiGlow.a) * step(haAt, haEnd) * step(0.45, fract(haSeat * 0.618)) * giBar(0.72 + 0.35 * fract(haSeat * 0.755) - vGi.y * haHigh - haWay.y * haAt, giW.x * (1.0 + haAt / max(length(vViewPosition), 0.5))), haGo = mix(min(haDeep, haEnd), haAt, haDesk);
            vec3 haP = vec3(vGi.x + haWay.x * haGo, vGi.y * haHigh + haWay.y * haGo, haGo); float haPx = giW.x * (1.0 + haGo / max(length(vViewPosition), 0.5)), haOver = haHigh - haP.y, haDoor = haP.x / 4.6;
            bool haBack = haEnd >= haDeep || haDesk > 0.5; vec2 haLamp = (fract(vec2(haP.x / 2.4, (haP.z - 0.3) / 3.0)) - 0.5) * vec2(2.4, 3.0);
            vec3 haPaint = vGiGlow.a < 0.9 ? vec3(haBack ? 0.55 : 0.45) : haDesk > 0.5 ? vec3(0.2, 0.15, 0.11) : !haBack ? (haWay.y > 0.0 ? vec3(0.4, 0.39, 0.36) : vec3(0.2, 0.17, 0.14)) : mix(vec3(0.5, 0.46, 0.39), vec3(0.17, 0.11, 0.08), step(0.45, fract(floor(haDoor) * 0.618)) * giBar(0.5 - abs(fract(haDoor) - 0.5) * 4.6, haPx) * giBar(2.1 - haP.y, haPx));
            float haNear = 0.3 + 1.2 / (1.0 + (haBack ? haLamp.x * haLamp.x : dot(haLamp, haLamp)) + 0.45 * haOver * haOver);
            giLamps = !haBack && haWay.y > 0.0 ? giBar(0.3 - abs(haLamp.x), haPx) * giBar(0.6 - abs(haLamp.y), 2.0 * haPx) * min(1.0, 0.6 / haPx) * smoothstep(0.06, 0.15, vGiGlow.g) * (1.0 - giCover) : 0.0;
            giRoom = mix(haPaint * 1.9 * haNear * exp(-0.04 * haP.z), vec3(0.6), giCover);
          } else { vec2 giOff = vec2(vGi.x - 1.4 * fract(vGiTone.r * 37.0) + 0.7, 1.1 - vGi.y); giRoom = vec3(mix(0.4 + 1.1 / (1.0 + 3.0 * dot(giOff, giOff)), 0.8, 0.6 * giCover)); }`;
  const PANE_LOOK = town => `
          vec2 giW = fwidth(vGi.xy) + 1e-4, giEdge = clamp((vec2(vGi.y, abs(vGi.x)) - vGi.zw) / giW.yx + 0.5, 0.0, 1.0);
          float giCover = max(giEdge.x, giEdge.y);
          // a shop, in metres from the middle and the foot of its glass: a low table (higher where the glass is so high that it begins at the floor) with boxes, bottles and stacks of 15 to 45 cm, a sheet of paper on some panes,
          // and a few lamps under the ceiling; where a thing is narrower than a pixel, the mean of them
          vec3 giDx = dFdx(vViewPosition), giDy = dFdy(vViewPosition), giUpward = viewMatrix[1].xyz;
          vec2 giRise = vec2(dot(giDx, giUpward), dot(giDy, giUpward)), giAlong = vec2(length(giDx - giRise.x * giUpward), length(giDy - giRise.y * giUpward));
          float giGoods = 0.0, giSign = 0.0, giLamps = 0.0; vec3 giHue = vec3(0.0), giNeon = vec3(0.0), giRoom = vec3(1.0);${town ? `
          vec2 giMetres = vec2(length(giAlong) / max(length(vec2(dFdx(vGi.x), dFdy(vGi.x))), 1e-6), length(giRise) / max(length(vec2(dFdx(vGi.y), dFdy(vGi.y))), 1e-6));
          if (vGiGlow.a > 0.5) {
            giMetres = clamp(giMetres, 0.5, 9.0); vec2 giP = vGi.xy * giMetres, giPx = giW * giMetres;
            float giCell = giP.x / 0.3 + 31.0 * vGiTone.r, giPane = floor(giCell / 4.0), giFar = clamp(giPx.x / 0.15 - 0.5, 0.0, 1.0);
            float giAny = fract(giPane * 0.618 + vGiTone.g), giOne = mix(fract(floor(giCell) * 0.755 + vGiTone.b), 0.5, giFar), giTwo = fract(giOne * 13.7), giAside = mix(abs(fract(giCell) - 0.5) * 0.3, 0.07, giFar);
            float giUpon = giP.y - (0.3 + 0.4 * vGiTone.b + (giMetres.y > 2.7 ? 0.2 : 0.0)); if (giAny > 0.7 && giUpon > 0.56) { giUpon -= 0.6; giOne = fract(giOne + 0.37); giTwo = fract(giOne * 13.7); } // some have a shelf over the table
            float giTall = giOne > 0.72 ? 0.3 : 0.15 + 0.3 * giTwo;
            float giWide = giOne > 0.72 ? (giUpon > 0.2 ? 0.014 : 0.04) : giOne < 0.17 ? -1.0 : 0.06 + 0.085 * fract(giOne * 5.3); // a bottle, a gap, a box
            float giLaid = giOne > 0.5 && giOne < 0.72 ? 1.0 - 0.6 * (1.0 - giFar) * giBar(0.008 - abs(fract(giUpon / 0.09) - 0.5) * 0.09, giPx.y) : 1.0; // a stack
            giGoods = step(vGiGlow.a > 0.9 && vGiGlow.a < 1.1 ? 0.3 : vGiGlow.a < 0.7 ? 0.85 : 0.93, giAny) * max(giBar(giWide - giAside, giPx.x) * giBar(giTall - giUpon, giPx.y) * giBar(giUpon, giPx.y) * giLaid, giBar(0.02 - abs(giUpon + 0.02), giPx.y));
            giSign = step(0.8, fract(giAny * 7.3)) * giBar(0.15 - abs(fract(giCell / 4.0) - 0.5) * 1.2, giPx.x) * giBar(0.21 - abs(giP.y - 1.25), giPx.y);
${PANE_SHOP}
            if (!shShut && !shCare && vGiGlow.a < 1.1 && vGiTone.r < 0.65) { // the lit sign of an open shop, once in its glass: a blue oval round red letters
              vec2 neAt = giP - vec2((vGiTone.b - 0.5) * giMetres.x, min(1.75, 0.72 * giMetres.y)); float neRound = length(neAt / vec2(0.34, 0.19)), neSoft = giPx.x / 0.2;
              giNeon = smoothstep(0.02, 0.05, vGiGlow.g) * (vec3(0.12, 0.35, 1.6) * giBar(0.09 - abs(neRound - 1.0), neSoft) + vec3(1.9, 0.12, 0.07) * giBar(0.2 - abs(neAt.x), giPx.x) * giBar(0.065 - abs(neAt.y), giPx.y) * mix(step(abs(fract(neAt.x / 0.1) - 0.5), 0.36), 0.72, clamp(giPx.x / 0.04 - 0.3, 0.0, 1.0)));
            }
            giHue = giUpon < 0.0 ? vec3(0.2, 0.14, 0.09) : giTwo < 0.4 ? vec3(0.12, 0.1, 0.085) * (0.6 + 2.5 * giTwo) : giTwo < 0.55 ? vec3(0.32, 0.06, 0.045) : giTwo < 0.7 ? vec3(0.06, 0.12, 0.22) : giTwo < 0.83 ? vec3(0.36, 0.26, 0.11) : vec3(0.5, 0.48, 0.43);
          }` : PANE_HALL}`;
  // The mirrored ray meets a street: the road low down, fronts of uneven height, and over them the sky of the hour and the
  // weather as the scene's own sky light has it (the fronts are nobody's, UNVERIFIED).
  const PANE_MIRROR = (road, roof) => THREE.ShaderChunk.lights_fragment_maps.replace('radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );', `
          vec3 giR = inverseTransformDirection(reflect(-geometryViewDir, geometryNormal), viewMatrix);
          radiance += textureCubeUV(envMap, envMapRotation * giR, material.roughness).rgb * envMapIntensity;
          if (!giIn) {
            float giS = 5.0 * giR.x / (abs(giR.x) + abs(giR.z)), giSw = min(fwidth(giS), 0.5) + 1e-4, giRw = fwidth(giR.y) + 0.004, giC = floor(giS) + (giR.z > 0.0 ? 11.0 : 0.0), giT = mix(fract(giC * 0.618), fract(giC * 0.618 + 0.618), giBar(fract(giS) - 1.0 + 0.5 * giSw, giSw)), giTop = (${roof} + 0.25 * giT - vGiTone.w) * 1.6 * saturate(dot(geometryNormal, geometryViewDir)); // along the street the fronts are far away and low
            radiance = mix(iblIrradiance * RECIPROCAL_PI * mix(vec3(${road}), vec3(1.15, 1.0, 0.82) * (0.7 + 0.8 * giT), giBar(giR.y + 0.01, giRw)), radiance * MIRROR, giBar(giR.y - giTop, giRw));
          }`);
  function glassInterior(m, vol = 0) {
    const town = m.name === 'window' || m.name === 'opening';
    m.userData.gi = true;
    m.onBeforeCompile = sh => {
      if (vol) Object.assign(sh.uniforms, giUniforms);
      sh.uniforms.giCity = CITY; sh.uniforms.giLit = LIT;
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', `#include <common>\n${vol ? 'varying vec3 vGiPos; varying vec3 vGiNrm;' : ''} attribute vec4 room; varying vec4 vGi; varying vec4 vGiTone; varying vec4 vGiGlow; uniform float giCity; uniform float giLit;\nconst float PALE = 0.34; // the share of homes with something pale behind the glass by day`)
        // no two panes hang quite alike, and old glass is not flat: each mirrors its own piece of the sky
        .replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>
          if (room.w < 0.999) objectNormal = normalize(objectNormal + 0.03 * (fract(room.y * vec3(91.7, 57.3, 33.1)) - 0.5) + vec3(-objectNormal.z * (room.w - 0.5), room.z - 0.5, objectNormal.x * (room.w - 0.5)) * 0.03);`)
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          #ifdef USE_INSTANCING
            mat4 giM = modelMatrix * instanceMatrix;
          #else
            mat4 giM = modelMatrix;
          #endif${vol ? `
          vGiPos = (giM * vec4(transformed, 1.0)).xyz; vGiNrm = normalize(mat3(giM) * objectNormal);` : ''}${PANE_ROOM(town)}`);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
          ${vol ? 'varying vec3 vGiPos; varying vec3 vGiNrm;' : ''} varying vec4 vGi; varying vec4 vGiTone; varying vec4 vGiGlow;
          const float MIRROR = 1.5, FACE = 0.13;
          bool giIn = false; float giFres = 0.0;
          float giBar(float inside, float pixel) { return clamp(inside / pixel + 0.5, 0.0, 1.0); } // an edge as soft as a pixel is wide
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
            ${vol ? 'giIn = abs(normalize(vGiNrm).y) < 0.5 && giInside(vGiPos);' : ''}
            ${vol >= 2 ? 'giFres = 0.04 + 0.96 * pow(1.0 - clamp(abs(dot(normalize(vGiPos - cameraPosition), normalize(vGiNrm))), 0.0, 1.0), 5.0);' : ''}
            ${town ? `if (vGiGlow.a > 1.5) {${PANE_OPENING}
            } else ` : ''}if (!giIn) {${PANE_LOOK(town)}
              diffuseColor.rgb = mix(mix(mix(vec3(0.024, 0.027, 0.031), giHue, giGoods), vec3(0.72, 0.7, 0.64), giSign), vGiTone.rgb, giCover);
              totalEmissiveRadiance += vGiGlow.rgb * giRoom * mix((1.0 - 0.9 * giGoods) * (1.0 - 0.4 * giSign), 1.25, giCover) + vec3(1.5, 1.35, 1.1) * giLamps + giNeon;
              metalnessFactor = 0.0;
            }
          }`)
        .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n          if (!giIn) material.specularColor = vec3(FACE); // two sheets of glass, each with two faces' + (town ? '\n          if (vGiGlow.a > 1.5) { material.specularColor = vec3(0.0); material.specularF90 = 0.0; }' : ''))
        .replace('#include <lights_fragment_maps>', PANE_MIRROR(...(town ? ['0.3', '0.3'] : ['0.9', '0.1'])) /* the campus: pale walks and lawns, and trees far off */);
      // real glass: mostly see-through face on, mostly reflection at grazing angles
      // vol 3: dark glazing, looked through but still dark
      if (vol >= 2) sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>', `#include <opaque_fragment>
          if (giIn) gl_FragColor.a = mix(${vol === 3 ? '0.35' : '0.16'}, 0.92, giFres);`);
    };
    m.customProgramCacheKey = () => 'glass_interior' + (town ? '_town' : '') + (vol ? '_vol' + vol : '');
    m.needsUpdate = true;
  }

  /**
   * The windows of a church (tools/town/bloomfield/theatre.py, churchgreen.py): panes in lead that nobody looks through, as dark or as pale as the model says, each a little lighter or darker than the next. The sky
   * shines on them by day; after dark the lamps in the nave light them from within, weakest at the top, as long as people are up (LIT). The pale ones get their lead here: the model has none. UNVERIFIED, by eye.
   */
  function churchGlass(m) {
    m.userData.church = true; m.roughness = 0.25; m.metalness = 0; m.envMapIntensity = 0.9;
    m.onBeforeCompile = sh => {
      sh.uniforms.giCity = CITY; sh.uniforms.giLit = LIT;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vChAt; varying vec3 vChNrm;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\n  vChAt = (modelMatrix * vec4(position, 1.0)).xyz; vChNrm = mat3(modelMatrix) * normal;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vChAt; varying vec3 vChNrm; uniform float giCity, giLit;').replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        {
          bool chPale = diffuseColor.g > 0.3; vec3 chN = normalize(vChNrm); vec2 chAt = vec2(dot(vChAt.xz, vec2(-chN.z, chN.x)), vChAt.y) / (chPale ? vec2(0.19, 0.25) : vec2(0.38, 0.48)), chPx = max(fwidth(chAt), 1e-4), chId = floor(chAt);
          float chFar = clamp(max(chPx.x, chPx.y) * 1.5 - 0.4, 0.0, 1.0), chOwn = mix(fract(sin(dot(chId, vec2(12.9898, 78.233))) * 43758.5453), 0.5, chFar);
          vec2 chIn = clamp((0.47 - abs(fract(chAt) - 0.5)) / chPx + 0.5, 0.0, 1.0); float chLead = chPale ? (1.0 - chFar) * (1.0 - chIn.x * chIn.y) : 0.0, chMost = max(max(diffuseColor.r, diffuseColor.g), max(diffuseColor.b, 0.01));
          vec3 chLamp = vec3(1.0, 0.68, 0.36) * (chPale ? vec3(0.15, 0.16, 0.14) : chMost > 0.03 ? 0.13 * pow(diffuseColor.rgb / chMost, vec3(0.7)) : vec3(0.08, 0.075, 0.062));
          diffuseColor.rgb *= chPale ? mix(0.55, 0.85, chOwn) * (1.0 - 0.7 * chLead) * (1.0 - 0.5 * giCity) : 0.7 + 0.6 * chOwn;
          totalEmissiveRadiance += chLamp * ((0.65 + 0.7 * chOwn) * (1.0 - 0.85 * chLead) * giCity * smoothstep(0.3, 0.58, giLit));
        }`);
    };
    m.customProgramCacheKey = () => 'church_glass'; m.needsUpdate = true;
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
    for (const root of decorated) { claim(root); parts?.again(root); }
    cull(true); shadowDirty = true; onChange();
  }
  // `other`: the material is another model's, not the scripted build's whose rooms the volume is (sw_ tiles). In
  // another model's shell, dark glazing is looked through once rooms stand behind it: its dark pane behind a window
  // stood in for them.
  const scripted = root => /^sw_/.test(root.name); // the scripted build's tiles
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
  // volume's edge from it (its wall, so window reveals stay outside; ceilings go up to it), not the roof) gains an even warm-white indirect light, more on ceilings, less on floors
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
          #define WX_IN
          float wxDepth = -2.0; // inDepthAt of this pixel once known (weather-glsl.js asks for it first)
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
              if (odd && (ny < -0.5 || d2 > ce.y * ce.y)) { inRough = ce.z; return max(sqrt(d2) - ce.y, 0.0); }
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
            float inD = wxDepth > -1.5 ? wxDepth : inDepthAt(vInPos, Nw.y);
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
              // rooms-math roomSky: under a ceiling the sky's light comes in by the windows and off the white walls: as strong, but
              // without most of its blue, which a floor, facing up, would take whole; a mirror shows the room too
              const vec3 lum = vec3(0.2126, 0.7152, 0.0722); vec3 own = max(material.diffuseColor, vec3(1e-3));
              vec3 sky = reflectedLight.indirectDiffuse / own;
              reflectedLight.indirectDiffuse = own * mix(vec3(dot(sky, lum)), sky, ${ROOM_BLUE.toFixed(2)});
              reflectedLight.indirectSpecular = mix(vec3(dot(reflectedLight.indirectSpecular, lum)), reflectedLight.indirectSpecular, ${ROOM_BLUE.toFixed(2)});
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
    // is solid like any other window's (decorate). A unit set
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
  const OWN_GLASS = /lamp_(globe|slot|bulb|blue|beacon)/i; // glass made for its lamp (furniture.py): it keeps its colour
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
  /** Lay the tiles of a roof: tell each corner where it lies on its slope (viewer/roof-math.js), and give each slope that meets in a corner a corner of its own. */
  function laySlopes(o) {
    if (o.isInstancedMesh) { o.geometry.attributes.roof ??= new THREE.BufferAttribute(new Float32Array(o.geometry.attributes.position.count * 3), 3); return; }
    const { at, from, index, nrm } = slopes(worldXyz(o), o.geometry.index?.array ?? null), old = o.geometry;
    const g = o.geometry = from || old.attributes.roof ? new THREE.BufferGeometry() : old; // two meshes may share one geometry
    if (g !== old) {
      g.setIndex(index ? new THREE.BufferAttribute(index, 1) : old.index); g.name = old.name;
      for (const [k, a] of Object.entries(old.attributes)) if (k !== 'roof') {
        if (!from) { g.setAttribute(k, a); continue; }
        const src = a.isInterleavedBufferAttribute ? a.data.array : a.array, step = a.isInterleavedBufferAttribute ? a.data.stride : a.itemSize, skip = a.offset ?? 0;
        const to = new src.constructor(from.length * a.itemSize); from.forEach((v, i) => { for (let j = 0; j < a.itemSize; j++) to[i * a.itemSize + j] = src[v * step + skip + j]; });
        g.setAttribute(k, new THREE.BufferAttribute(to, a.itemSize, a.normalized));
      }
      if (from) { // a slope is flat: its light does not bend over to the next slope
        const n = new Float32Array(from.length * 3), v = new THREE.Vector3(), m = new THREE.Matrix3().setFromMatrix4(o.matrixWorld).transpose(), was = old.attributes.normal;
        from.forEach((k, i) => { v.fromArray(nrm, 3 * i); (v.lengthSq() > 0 ? v.applyMatrix3(m).normalize() : v.fromBufferAttribute(was, k)).toArray(n, 3 * i); });
        g.setAttribute('normal', new THREE.BufferAttribute(n, 3));
      }
    }
    g.setAttribute('roof', new THREE.BufferAttribute(at, 3));
  }
  /** Give each flat roof of a town its age, and the way of its sheets in the fourth number of its points' colours, which nothing else reads. */
  function layFlat(o) {
    const c = o.geometry.attributes.color, { at, index } = pointsOf(o); if (!index) return;
    const { way, seed } = flatRoofs(worldOf(at), index);
    way.forEach((w, i) => { if (w < 255) { const [r, g, b, gravel] = roofAge(c.getX(i), c.getY(i), c.getZ(i), seed[i]); c.setXYZW(i, r, g, b, (gravel ? GRAVEL : w) / 255); } });
  }
  /**
   * Prepare one loaded tile: material fixes, textures, culling registration, lamps. `level`: the root is a lighter level of a square
   * (viewer/levels.js) or of the land (viewer/land-levels.js) and stands far off: its panes are not looked through, for no rooms stand behind them, and the lamps' places come from the tiles.
   */
  function decorate(root, level = 0) {
    if (root.name === 'skyline' || root.name === 'plain') { skyline.dress(root); return; } // the city on the horizon: materials of its own
    wear(root, level); const panes = panesOf(root); layRooms(panes, roomLightsOf(panes.map(g => ({ xyz: worldOf(g.at), index: g.index, open: g.open }))));
    enlist(root, level); addLamps(root, lampsIn(root, !level));
  }
  /** decorate for a root of another place that does not stand yet, while pictures go on: what only counts is done beside the page (aside.js), the rest in pieces, each in a `turn(job)` of its own. */
  async function decorateApart(root, turn) {
    await roundApart(root);
    const bare = []; root.traverse(o => { if (o.isMesh && o.material.userData?.cat === 'farwall' && !o.geometry.attributes.pane) bare.push(o); });
    for (const o of bare) await turn(() => layWindows(o)); // a mesh a turn: wear finds the grids of windows laid
    await turn(() => wear(root, 0));
    const panes = await turn(() => panesOf(root)), lights = panes.length ? await aside('rooms', { meshes: panes.map(({ at, index, open }) => ({ at, index, open })) }) : [];
    const lit = await turn(() => { layRooms(panes, lights); enlist(root, 0); return lampsIn(root, true, false); }), glass = lit.found.filter(f => f.at);
    const own = glass.length ? await aside('bodies', { meshes: glass.map(({ at, index }) => ({ at, index })) }) : []; foundLamps.set(root, [lit, own]); // they shine when the root stands (visit)
  }
  /** The normals of the round shrubs of `root`, counted beside the page. */
  async function roundApart(root) {
    const round = new Set(); root.traverse(o => { if (o.isMesh && !o.geometry.userData.round && [].concat(o.material).some(m => shrubPart(m?.name || '') === 'body')) round.add(o.geometry); });
    if (round.size) { const normals = await aside('round', { bodies: [...round].map(g => flatOf(g, at => at)) }); [...round].forEach((g, i) => layRound(g, normals[i])); }
  }
  /** The materials of a root, each as its category asks. */
  function wear(root, level) {
    if (!level) flags.dress(root);
    fixMaterials(root);
    liftSportSurfaces(root); // before texturing: a cloned material does not keep its shader hook
    root.traverse(o => {
      if (!o.isMesh) return;
      if (/^BF_roof_./.test(o.name) && o.geometry.attributes.color?.itemSize === 4) layFlat(o);
      const lamp = LAMP_RE.test(o.name) || LAMP_RE.test(o.parent?.name || '');
      for (const m of [].concat(o.material)) {
        if (!m) continue;
        if (lamp && !OWN_GLASS.test(m.name) && (m.userData?.glass || m.userData?.cat === 'glass')) { swapMat(o, m, opalFor(m)); continue; }
        // Aerial-draped terrain can come out as asphalt (its image names mention roads); it is plain ground.
        // The exporter does not know this yet, so the viewer corrects it by material name.
        const raw = /(ground|skirt)_ortho/i.test(m.name) ? 'grass' : m.userData?.cat || '';
        const cat = fixCat(m.name || '', raw);
        if (m.name === 'church_glass') { if (!m.userData.church) churchGlass(m); continue; }
        fixTone(m.name || '', m.color, !!m.map);
        if (m.userData.roofs) (m.defines ??= {}).WX_ROOFS = '';
        if (cat !== 'glass' && cat !== (m.userData?.cat || '')) m.userData.glass = false;
        if ((m.userData?.glass || cat === 'glass') && !m.userData.glassDone) {
          m.userData.glassDone = true; // shared materials: tint once
          if (/lamp|globe|frost|opal|led/i.test(m.name)) { m.roughness = 0.4; m.envMapIntensity = 0.6; continue; }
          // windows: dark, smooth glazing that mirrors the sky at grazing angles, solid (glassInterior)
          m.roughness = 0.03; m.metalness = 0.15; m.envMapIntensity = 1.4;
          m.color.lerp(new THREE.Color('#1c262e'), 0.8);
          m.transparent = false; m.opacity = 1; m.depthWrite = true; glassInterior(m);
        } else if (cat === 'water') {
          water.dress(m); water.add(root, o);
        } else if (surfaceOf(m.name, cat, m.userData.surface)) {
          // lawn/terrain colours averaged from aerial-draped materials come out grey: give them a lawn tone
          // Every untextured lawn (aerial-draped ground, lawn copies, scripted lawns) is one lawn: the sources' own
          // tones ran from lightness 0.18 to 0.33, and each one's edge showed as a straight line where two met (#227, #228)
          if (cat === 'grass' && !m.map) m.color.copy(LAWN);
          else if (cat === 'grass') { const hsl = {}; m.color.getHSL(hsl); if (hsl.s < 0.18 || hsl.l > 0.45) m.color.setHSL(0.24, 0.42, Math.min(0.28, Math.max(0.18, hsl.l * 0.55))); /* a September lawn, green not khaki (UNVERIFIED, set by eye) */ }
          texturize(m, cat);
          finishMetal(m.name || '', m);
        }
        if (!cat) { // a line of paint that is a mesh of its own holds as little snow as the road under it
          const own = /(road|line|edge)_yellow|yellow_line|tactile|(stall|hatch)_paint/i.test(m.name || '') ? SURFACE.asphalt : weatherOf(m.name, { weather: SURFACE[''] });
          if (own[3] !== SURFACE[''][3]) m.onBeforeCompile = sh => { sh.uniforms.wxMat = { value: new THREE.Vector4(...own) }; };
        }
        if (m.userData.leaf) leafLight(m);
        if (STATUE_RE.test(m.name)) statue(m);
        const shrub = shrubPart(m.name || ''); if (shrub === 'body') roundOff(o.geometry); if (shrub && !m.userData.shrub) { m.userData.shrub = true; (m.userData.leaf ? shrubLeaf : shrubBody)(m); }
        if (m.userData.leaf) sway(m, (o.geometry.boundingBox ?? (o.geometry.computeBoundingBox(), o.geometry.boundingBox)).min.y);
        // after texturize, which sets the shader hook that this one chains
        if (cat === 'farwall' && !o.geometry.attributes.pane) layWindows(o); // the walls past the edge of a town
        if (cat === 'farwall' || /^(far_houses|HouseProxy_(Brick|Siding))/i.test(m.name)) cityLights(m);
        if (/farfield_ortho/i.test(m.name)) canopy(m, 'far'); // the far 3DEP ground out to 29 km
        else if ((cat === 'grass' && !m.map) || /(ground|skirt)_ortho/i.test(m.name)) canopy(m, 'terrain'); // every untextured lawn: one landscape with the skirt
        if (/^(far_houses|HouseProxy_)/i.test(m.name)) canopy(m, 'houses');
      }
    });
  }
  /** The glass of a tile that asks window-math.js for the light behind it, each geometry once, all of the tile together; its roofs get their slopes on the way. */
  function panesOf(root) {
    const panes = new Map();
    root.traverse(o => {
      if (!o.isMesh) return;
      if ([].concat(o.material).some(m => m?.userData.tp === 'rooftile')) laySlopes(o);
      if (!o.isInstancedMesh && !o.geometry.attributes.room && !panes.has(o.geometry) && [].concat(o.material).some(m => m?.userData.gi)) panes.set(o.geometry, { geometry: o.geometry, open: o.material.name === 'opening', ...pointsOf(o) });
    });
    return [...panes.values()];
  }
  function layRooms(panes, lights) { panes.forEach(({ geometry }, i) => geometry.setAttribute('room', new THREE.BufferAttribute(lights[i], 4, true))); }
  function enlist(root, level) { register(root); if (!level) { decorated.add(root); claim(root); } }
  /** Forget a tile that was dropped from memory. */
  function forget(root) {
    const stays = it => { if (it.root === root && it.on) throwsNow(it); return it.root !== root; };
    flags.forget(root); water.forget(root); items = items.filter(stays); wide = wide.filter(stays); decorated.delete(root); if (lamps.delete(root)) showLamps();
  }
  function reset() { items = []; wide = []; decorated.clear(); lamps.clear(); lampList = null; showLamps(); shadowDirty = true; }
  return {
    setWalker,
    applyQuality, update, render, decorate, decorateApart, roundApart, forget, visit, setPaint, setSun, setLapse, setWeather, setWoods, setChart, setMoon, setShadowHalf, setSway, setWind, flags, water, setFilm, setFloods, resize, reset, sun, setInteriors, canopy, setLand, setLamps, lawnGround, barkWood,
    get swaying() { return SWAY.k.value * SWAY.wind.value > 0; }, swayUniforms: SWAY, // tests: k 0 turns the sway off
    get pulses() { return skyline.pulses(camera); }, // New York's red lights: they pulse with the frames that are drawn (weather.js)
    interiorUniforms: giUniforms, // tests: giN 0 switches the per-pixel volume tests off
    haze: HAZE, nightSky: NIGHT_SKY, // tests and tuning
    lampLights: pools, // the lamps nearest the view: place, colour, candela (precip.js: what falls shines in them)
    weatherMap: { texture: WX.cover.value[0], box: WX.box }, // precip.js: where a roof keeps the rain off
    /** The light a white drop sends on, linear: the sky's fill and a share of the key light. */
    skyLight: () => hemi.intensity / Math.PI * hemi.color.g + scene.environmentIntensity * 0.6 * WX.sky.value.z + 0.1 * sun.intensity,
    /** Compile what a module adds later before it is drawn: for the target the scene goes to (High draws into the composer's). What falls needs the height map too. */
    warm(meshes, shade = false) { // `shade`: meshes that wear their shadow material, drawn into a shadow map
      const g = new THREE.Group(); g.children = [...meshes, ...shade ? [plainShade] : [sky, glow, beacons.points]]; // borrowed, not re-parented; the sky, the glow of the lamps and the shadow of a plain wall go along: no tile brings them
      if (shade) {
        const one = new THREE.WebGLRenderTarget(1, 1);
        try { return compileReady(renderer, g, camera, shadeOf(scene), { into: one }); } finally { one.dispose(); }
      }
      const flat = new THREE.PlaneGeometry(), tinted = new THREE.InstancedMesh(flat, mapMat, 1); tinted.setColorAt(0, new THREE.Color());
      const map = compileReady(renderer, new THREE.Group().add(new THREE.Mesh(flat, mapMat), new THREE.InstancedMesh(flat, mapMat, 1), tinted), mapCam, scene, { into: mapTarget });
      return Promise.all([map, compileReady(renderer, g, camera, scene, { into: drawTarget() })]);
    },
    /**
     * For what joins the scene outside the tiles: it draws once its shaders are built, beside the page. A first draw that has to build them stands still,
     * for 4 s with Direct3D for one of the ground (compile.js drawOnce). Resolves when it may draw.
     */
    async arrive(meshes) {
      const cast = renderer.shadowMap.enabled ? meshes.filter(m => m.castShadow) : [];
      const shade = m => m.customDepthMaterial ?? new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: m.material.shadowSide ?? [THREE.BackSide, THREE.FrontSide, THREE.DoubleSide][m.material.side] }); // as three.js makes it (WebGLShadowMap)
      await drawOnce(meshes, Promise.all([this.warm(meshes), cast.length && this.warm(cast.map(m => Object.assign(Object.create(m), { material: shade(m) })), true)])); onChange(true);
    },
    get drawTarget() { return drawTarget(); },
    invalidateShadows() { shadowDirty = true; },
    /** The shadows change a little round `c`, `r` metres: with the next map, when the view rests at the latest (trees.js). */
    throwsLater,
    /** `f(frustum)` gives the instanced meshes that throw a shadow into the box of the map, each time it is drawn (trees.js). They draw nothing else. */
    setCasters(f) { thrown = f; },
    /** The height of the ground under an eye in flight, or null: then the shadows stand round what an orbit view looks at, or round the walker (viewer/scenery.js). */
    setShadowGround(y) { under = y; },
    /** What stands on the campus has changed: a tile or a level of a square came or went (viewer/weather.js), or (`swap`) the one took the place of the other (viewer/scenery.js). */
    mapChanged(swap = false) { mapDirty = true; came = Math.max(came, swap ? 1 : 2); },
    /** Another level of the ground round the campus is drawn (viewer/land-levels.js): of its shadow a little changes, and of the height map less than the map can tell. */
    landSwapped() { came = Math.max(came, 1); },
    sharpen, throughWeather, beacons, signals, // beacons: the red lamps of a tall tower (viewer/beacons.js); signals: traffic lights (viewer/signals.js)
    get quality() { return qName; }, get scale() { return applied; }, get night() { return night; },
  };
}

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
import { fixTone, finishMetal } from './viewer/tone.js';
import { crownLook } from './trees.js';
import { fixCat, isSeeThroughSolid, shrubPart } from './viewer/cat.js';
import { shrubLeaf, shrubBody, roundOff, flatOf, layRound } from './viewer/shrubs.js';
import { nearVolumes } from './viewer/rooms-math.js';
import { twilight, seenHorizon, nightShare, DAY_SKY_GLSL, NIGHT_SKY_GLSL, GOLD_SKY_GLSL } from './viewer/sky-math.js';
import { acesFilmic, toSrgb, hazeColours, horizonAt, glslScreen, HAZE_END, HAZE_RGB, exposureAt } from './viewer/haze-math.js';
import { CROWN_GREEN, LEAF_DEEP, LEAF_MID, ownLeaf, leafUv } from './viewer/farview-math.js';
import { createSkyline } from './viewer/skyline.js';
import { SLACK, atRest, flightBox, shadowBox, shadowHalf, stands, stepOver } from './viewer/shadow-math.js';
import { alwaysLit, beaconsUp, groundLit, lampKind, lampsOf, lampsUp, litSurface, nearestLamps, paintLamps, postHead, unpackLamps } from './viewer/lamp-math.js';
import { litShare } from './viewer/window-math.js';
import { shines } from './viewer/shine-math.js';
import { JOBS } from './viewer/aside-jobs.js';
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
import { createMirrorSight } from './viewer/mirror-sight.js';
import { createExtras, freeMark } from './viewer/extras.js';
import { aside } from './viewer/aside.js';
import * as WXG from './viewer/weather-glsl.js';
import { STATES, SURFACE, light, duskAt, keyDirection, front, hazeUnder, sheetHorizon, mapCentre, mapFocus, mapSize, MAP, hazeBlue, skyOf, shadeStep, treeWind } from './viewer/weather-math.js';
import { zoomOf } from './viewer/shot-math.js';
import { sharpness } from './viewer/far-lists.js';
import { createAgain } from './viewer/again.js';
import { clockPart, stepsAhead } from './viewer/clocks-math.js';
import { flatRoofs, slopes } from './viewer/roof-math.js';
import { cellDiceGLSL } from './viewer/noise-math.js';
import { GRAVEL, roofAge } from './viewer/wear-math.js';
import { surfaceOf, weatherOf } from './viewer/surfaces.js';
import { layWindows } from './viewer/house-windows.js';
import { bigEnough, drawnAs } from './viewer/land-math.js';
import { createFlags } from './viewer/flags.js';
import { createGround, LAWN } from './viewer/ground-look.js';
import { createGlass } from './viewer/glass-look.js';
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
// Half of one of the screen's 256 steps at most, another at each pixel: without it the slow colours of fog and dusk stand in bands
const GRAIN = '( fract( sin( dot( gl_FragCoord.xy, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 ) - 0.5 ) / 255.0';
THREE.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\n\tvarying float vFogDepth;\n\tvarying vec3 vFogPos;\n#endif';
THREE.ShaderChunk.fog_vertex = '#ifdef USE_FOG\n\tvFogDepth = - mvPosition.z;\n\tvFogPos = mvPosition.xyz;\n#endif';
THREE.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG
  uniform vec3 fogColor; uniform float fogDensity;
  uniform vec3 hazeTint; uniform vec3 hazeSun; uniform vec4 hazeShape;
  varying float vFogDepth; varying vec3 vFogPos;
  // three's ACES filmic and sRGB encoding, and their inverses (haze-math.js). TONE_MAPPING: three.js draws to the page itself and does both afterwards
  #ifndef TONE_MAPPING${glslScreen('hzOut', 'hzIn', 'hazeSun.y')}
  #endif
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
    #ifndef TONE_MAPPING
    if ( hazeSun.y > 0.0 ) gl_FragColor.rgb = hzIn( mix( hzOut( fogColor ) + fogTint, hzOut( gl_FragColor.rgb ), fogT ) ); else
    #endif
    gl_FragColor.rgb = mix( fogColor + fogTint, gl_FragColor.rgb, fogT ) + ${GRAIN};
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
const noPlace = freeMark(THREE.ShaderChunk); joinFooting(THREE.ShaderChunk);
for (const a of [...noPlace, ...WXG.joinChunks(THREE.ShaderChunk), ...joinLamps(THREE.ShaderChunk, MIRRORED)]) console.warn('three.js changed, no place for', a);
for (const lib of [THREE.ShaderLib.standard, THREE.ShaderLib.physical]) Object.assign(lib.uniforms, { wxGround: WX.ground, wxShade: WX.shade, wxBox: WX.box, wxCover: WX.cover, wxMat: { value: new THREE.Vector4(...SURFACE['']) }, lampBox: LAMPS.box, lampRgb: LAMPS.rgb, lampMap: LAMPS.map, wetLamps: WET, footing: FOOT });
for (const lib of Object.values(THREE.ShaderLib)) if (lib.uniforms?.fogColor) lib.uniforms.wxFog = WX.fog;


export const QUALITY = {
  low: { pixelRatio: 1, shadows: 0, ao: false, cull: 0.008, tex: true, macro: false, lamps: 4, mirrors: 0 }, // lamps: how many of them light the rain and the snow that fall; mirrors: how many of them wet ground mirrors (none on a phone)
  medium: { pixelRatio: 1.5, shadows: 2048, ao: false, cull: 0.008, tex: true, macro: true, lamps: 6, mirrors: 4 },
  high: { pixelRatio: 2, shadows: 4096, ao: true, cull: 0.003, tex: true, macro: true, lamps: 8, mirrors: 8 },
};
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const FILLER = /^(WS62_crown_|MID_street_trunk|Icosphere\.?001$)/; // far-field filler; glTF names drop the dot
// the night sky's light dome is strongest toward Midtown Manhattan (40.754 N, 73.984 W): bearing 124 degrees
// from the campus, as a horizontal unit vector in the viewer frame (x east, -z north)
const GLOW_DIR = [Math.sin(124 * Math.PI / 180), 0, -Math.cos(124 * Math.PI / 180)];
// tree sway (leaf materials): the clock in seconds, and the strength (0 off, as under reduced motion)
const CALM = matchMedia('(prefers-reduced-motion: reduce)');
const SWAY = { time: { value: 0 }, k: { value: CALM.matches ? 0 : 1 }, wind: { value: 1 } }; // wind: the weather's strength (applyLight)
CALM.addEventListener?.('change', () => { SWAY.k.value = CALM.matches ? 0 : 1; }); // followed live
const DULL = { value: 0 }; // how dark the clouds make the day (weather-math.js `dull`): lit rooms show through the glass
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
  // which would compile every material again while the visitor watches. The one exception is built ahead (extras) ---
  const CLEAR_WX = { s: STATES.clear, cover: 0, front: 1, wet: 0, white: 0, bare: 0, layer: null, bolt: null, flash: 0, bow: 0, tint: [1, 1, 1], zen: [0, 0, 0], hor: [0, 0, 0], tex: 0, drift: [0, 0] };
  let wx = CLEAR_WX, keyTop = false, leafStep = 0, bakedSky = [0, 0, 0], bakedAt = 0, lapsing = false, film = false;
  const keyDir = new THREE.Vector3(0, 1, 0), keyWas = new THREE.Vector3(); // where the key light comes from, and did for the shadows drawn last
  const GREY = new THREE.Color('#e6ebf2'), SOIL_GREY = new THREE.Color('#a8a296'), SOIL_SNOW = new THREE.Color('#b9c4d4');
  const DISC = ground.material.color.clone(), DISC_GREY = new THREE.Color('#a89c88'), DISC_SNOW = new THREE.Color('#c3ccd8');
  // what the programs know beside a dry day (extras.js), each by a light without light in the scene
  const MARKS = { wet: new THREE.LightProbe(undefined, 0), lit: new THREE.PointLight(0, 0) }; let drew = false;
  for (const [n, l] of Object.entries(MARKS)) { l.name = `mark ${n}`; l.matrixAutoUpdate = false; }
  const marked = names => Object.assign(Object.create(scene), { traverseVisible(f) { scene.traverseVisible(f); for (const n of names) if (!MARKS[n].parent) f(MARKS[n]); } });
  const turn = () => new Promise(done => { requestAnimationFrame(done); setTimeout(done, 100); });
  // three.js changes the program of a lit material when the lights change. An unlit one (sky, rain) keeps its own, and would draw with a new one as soon as it is asked for
  const litOnly = root => ({ traverse: f => root.traverse(o => { if ([o.material ?? []].flat().some(m => m.lights || m.isMeshStandardMaterial || m.isMeshLambertMaterial || m.isMeshPhongMaterial)) f(o); }), traverseVisible() {} });
  const extras = createExtras({
    fade: { wet: 3000, lit: 1000 }, also: { wet: ['lit'] },
    build: names => compileGently(renderer, litOnly(parts?.toCompile(scene) ?? scene), camera, marked(names), { into: drawTarget(), pause: turn }),
    use: names => scene.add(...names.map(n => MARKS[n]).filter(l => !l.parent)), atOnce: () => !drew || renderer.getContextAttributes().preserveDrawingBuffer, change: () => onChange(false),
  });
  const shadowPx = () => (keyTop ? 512 : q.shadows); // an overcast sky's shadows are blobs
  function applyLight() {
    CITY.value = 1 - smooth(-6, 2, duskAt(wx.s, elevation)); DULL.value = wx.s.dull;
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
    hemi.intensity = L.hemi * L.up + 0.6 * wx.flash; hemi.groundColor.multiplyScalar(1 / L.up); // more from above, no more from below
    scene.environmentIntensity = L.env;
    ENV_NOW.copy(ENV_WARM).lerp(NO_WARM, grey);
    ground.material.color.copy(DISC).lerp(DISC_GREY, grey).lerp(DISC_SNOW, 0.9 * wx.white * Math.min(1, L.daylight)).multiplyScalar(0.22 + 0.78 * smooth(-7, 1, elevation)); // the ground throws less light up in the night
    Object.assign(WX.ground.value, { x: wx.wet * extras.share('wet'), y: wx.white * extras.share('wet'), z: 1 / L.env, w: wx.bare });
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
    const red = beaconsUp(duskAt(wx.s, elevation), wx.s); beacons.light(red); signals.light(red);
  }
  /** The lamps' light is asked for while the sun is still over the horizon, so that its programs are there when the lamps come on. */
  function wantLamps() { if (duskAt(wx.s, elevation) < 4) extras.want('lit'); }
  /** What the sky is doing now (viewer/weather.js, every frame in which it changes). `settled`: bake the sky light at once. */
  function setWeather(w, settled = false) {
    wx = w ?? CLEAR_WX; if (wx.s.wet + wx.s.white + wx.wet + wx.white > 0) extras.want('wet'); wantLamps(); applyLight(); mixHorizon(); if (lampsUp(duskAt(wx.s, elevation)) !== lampK) lightLamps();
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
    const open = Math.round(40 * LIT.value) / 40; if (open !== shopShare) { shopShare = open; mapLights(); }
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
    wantLamps(); applyLight();
    const turned = envDir.angleTo(sunDir) > (elevation < 3 && elevation > -13 ? 0.012 : 0.03); // the sky changes fast at dusk
    const bake = !envTarget || turned && !(step && !lapse && performance.now() - bakedAt < LAPSE_MS); // under a hand on the slider as often as the shadows
    if (bake) bakeEnvironment(!lapse); if (!bake || lapse) mixHorizon();
    lightLamps();
  }
  /** The lamps, by the sun and the clouds before it. */
  function lightLamps() { lampK = lampsUp(duskAt(wx.s, elevation)); glow.visible = lampsOn(); glowMat.opacity = lampK * (0.6 + 0.4 * night); placePools(null); }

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
  function setFilm(on) { film = on; if (on) extras.want('lit'); SWAY.wind.value = treeWind(wx.s.sway, film); }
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
  /** The lamps of a root that is no tile (the campus's street props): the site's list lacks them. */
  const carryLamps = root => addLamps(root, lampsIn(root, true, false));
  const foundLamps = new WeakMap(); // such a root -> its lamps and their bodies, found before it stands (decorateApart)
  let floods = false; // the masts of the sports fields are on
  /** The floodlights of the sports fields, on after dark while a game is on: the film's (viewer/cinema.js) and a find's (viewer/finds-moments.js). */
  function setFloods(on) { if (on !== floods) { floods = on; showLamps(); onChange(); } }
  let lights = [], lampXyz = [], mapped = [], mirrored = []; // what the real lights can go to, the places alone, what the map is painted from, and what wet ground can mirror
  const shops = new Map(); let shopShare = 0, shopsLit = []; // tile root -> the lamps behind its shops' glass (shine-math.js); the share of the rooms that are lit, in steps; the lamps of the shops that are open
  /** What the map is painted from: the lamps, and the shops that are open. It holds one colour: a blue phone and a neon tube keep their glow alone. */
  function mapLights() {
    mapped = lights.filter(l => !l.kind.tint).map(l => ({ at: l.at, k: l.k, h: l.kind.h })); lampDirty = true;
    shopsLit = [...shops.values()].flat().filter(l => shines(l, shopShare));
  }
  function showLamps() {
    const all = guest ? guest.map(r => lamps.get(r)).filter(Boolean) : [...lamps.values()], heads = all.flatMap(l => l.glows), lit = l => !l.kind.field || floods, glows = heads.filter(l => !l.kind.beacon && lit(l)), g = glow.geometry;
    beacons.set(heads.filter(l => l.kind.beacon).map(l => l.at));
    lights = all.flatMap(l => l.lights).filter(lit); lampXyz = lights.flatMap(l => l.at); lampDirty = true;
    mirrored = lights.filter(l => !l.kind.field); // a field's masts stand in the list at a height made for the map, whose light has its own sheen
    mapLights();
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
    const half = 4 * lampPx * lampPx, of = { x: c[0], z: c[1], size: lampM, px: lampPx }; if (t.image.width !== lampPx) { t.dispose(); t.image = { data: new Uint16Array(2 * half), width: lampPx, height: 2 * lampPx }; }
    paintLamps(mapped, of, t.image.data.subarray(0, half), THREE.DataUtils.toHalfFloat); paintLamps(shopsLit, of, t.image.data.subarray(half), THREE.DataUtils.toHalfFloat); // a wall gets its light from one way, so the shops have a half of their own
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
    LAMPS.box.value.w = k ? LAMP_LUX * lampK * extras.share('lit') : 0;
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
  let sight = null; // whether a lamp's light reaches the ground that mirrors it (mirror-sight.js)
  /** `blocked(from, dir, far)` (vectors, metres): whether a wall stands on that way; weather.js asks the world. */
  function sightBy(blocked) { const from = new THREE.Vector3(), way = new THREE.Vector3(); sight = createMirrorSight((a, d, far) => blocked(from.fromArray(a), way.fromArray(d), far)); }
  /** The lamps and the traffic lights that wet ground shows. */
  function mirrorLamps() {
    if (!MIRRORED) return; let i = 0;
    const put = (at, rgb, cd) => { if (cd <= 0) return; WET.value.set([...at, cd, ...rgb], 8 * i++); };
    if (q.mirrors && lampsOn() && wx.wet + wx.white > 0.02) {
      const eye = camera.position; gather(eye); camera.getWorldDirection(_ahead).setY(0).normalize().multiplyScalar(AHEAD).add(eye); sight?.next();
      for (const n of nearestLamps(close.xyz, _ahead.x, _ahead.y, _ahead.z, q.mirrors, MIRROR_REACH, 15)) { const { at, k, kind } = close.lamps[n.i]; if (sight && !sight.sees(close.lamps[n.i], eye)) continue; put(at, (kind.mirror ?? kind.rgb).map((v, c) => v * POOL_RGB.toArray()[c]), MIRROR_K * LAMP_LUX * kind.h ** 2 * lampK * n.w * k); }
      const seen = facing(close.signals, eye); for (const n of nearestLamps(seen.flatMap(l => l.at), _ahead.x, _ahead.y, _ahead.z, SIGNALS, MIRROR_REACH / 2, 15)) put(seen[n.i].at, seen[n.i].rgb, SIGNAL_CD * lampK * n.w * seen[n.i].k);
    }
    if (i < MIRRORED) WET.value[8 * i + 3] = 0;
  }
  const LAMP_GLASS = new THREE.Color('#f1ece2'); // of a globe whose own material is dark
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
          if (dark) mat.emissive.copy(/glass_dark/i.test(mat.name) ? LAMP_GLASS : mat.color);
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
    // cuts each letter out of its rectangle: a board's own occlusion lies on its words; and the blades of grass (scenery.js): each face lies there twice, once
    // for each side, and that pass turned the back's normal into the ground, which drew the blades black
    const again = createAgain(renderer, scene); gtao.scene = again.scene;
    gtao.overrideVisibility = () => again.list(o => o === sky || o.userData.treeCard || o.userData.blades || o.material.userData?.words); gtao.restoreVisibility = () => again.done();
    // The occlusion is laid over the finished picture, so a crown before a wall would show the wall's: it is laid only where the picture shows what it was reckoned of
    const laid = gtao.blendMaterial, pass = gtao.render; Object.assign(laid.uniforms, { tShown: { value: null }, tDepth: { value: gtao.normalRenderTarget.depthTexture }, reach: { value: new THREE.Vector2() } });
    laid.fragmentShader = laid.fragmentShader.replace('void main() {', `uniform highp sampler2D tShown, tDepth; uniform vec2 reach;
      float away(highp sampler2D depth) { return reach.x * reach.y / (reach.y - texture2D(depth, vUv).x * (reach.y - reach.x)); }
      void main() { float shown = away(tShown);`).replace('intensity)', 'intensity * step(abs(away(tDepth) - shown), 0.2 + 0.01 * shown))');
    gtao.render = function (r, to, from, ...rest) { laid.uniforms.tShown.value = from.depthTexture; laid.uniforms.reach.value.set(camera.near, camera.far); pass.call(this, r, to, from, ...rest); };
    const out = new OutputPass(); out.material.fragmentShader = out.material.fragmentShader.replace(/\}\s*$/, `gl_FragColor.rgb += ${GRAIN};\n}`);
    composer.addPass(gtao); composer.addPass(out);
  }

  // the ground, its paint and every surface with a picture (viewer/ground-look.js)
  const { water, macroUniform, texturize, canopy, setPaint, setChart, setLand, readStreets, onStreet, lawnGround, barkWood } = createGround({ renderer, onChange, pictures, hold, HAZE, CITY });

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
    const near = volumes().length ? nearVolumes(volumes(), p) : [], zoom = zoomOf(camera.fov), sharp = sharpness(camera.fov, innerHeight * fullRatio()); // a long lens shows small things large; a slow moment's softer picture drops nothing more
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
    const at = FOOT.value, on = !!walker?.group.visible && walker.write(at); at[FOOTING.hips].w = on ? extras.share('lit') : 0; if (!on) return; extras.want('lit');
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
    if (extras.step(now)) { applyLight(); placePools(null); }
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
  // window glass, and the rooms that were modelled behind it (viewer/glass-look.js)
  const { LIT, glassInterior, churchGlass, decorated, claim, setInteriors, giUniforms, volumes } = createGlass({ CITY, DULL, parts, items: () => items, changed() { cull(true); shadowDirty = true; onChange(); } });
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
  function laySlopes(o, made = null) { // made: its slopes, counted beside the page
    if (o.isInstancedMesh) { o.geometry.attributes.roof ??= new THREE.BufferAttribute(new Float32Array(o.geometry.attributes.position.count * 3), 3); return; }
    const { at, from, index, nrm } = made ?? slopes(worldXyz(o), o.geometry.index?.array ?? null), old = o.geometry;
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
    wear(root, level); roofsOf(root).forEach(o => laySlopes(o)); const panes = panesOf(root); layRooms(panes, JOBS.rooms({ meshes: panes }), !level && root);
    enlist(root, level); addLamps(root, lampsIn(root, !level));
  }
  /** The materials of a small scene that only asks for shaders (world.js askEarly), dressed as decorate dresses those of the tile. */
  function dressAhead(root) {
    wear(root, 1); root.updateMatrixWorld(true);
    root.traverse(o => { if (!o.isMesh) return; o.receiveShadow = true; if (/_skirt/i.test(o.material.name)) o.material = lawnGround(new THREE.MeshStandardMaterial({ roughness: 0.95, envMapIntensity: 0.3 })); }); // the skirt: scenery.js applyLandcover
    claim(root);
  }
  const _from = new THREE.Vector3(), _to = new THREE.Vector3(), _room = new THREE.Box3();
  /** Whether a box stands at a room with a light of its own, as claim asks it. */
  const atRoom = (min, max) => { _room.set(_from.fromArray(min), _to.fromArray(max)); return volumes().some(v => v.box.intersectsBox(_room)); };
  /** decorate for a root of another place that does not stand yet, while pictures go on: what only counts is done beside the page (aside.js), the rest in pieces, each in a `turn(job)` of its own. */
  async function decorateApart(root, turn, { level = 0, here = false } = {}) { // here: a tile or a level of the campus, whose lamps shine at once
    if (root.name === 'skyline' || root.name === 'plain') { await turn(() => skyline.dress(root)); return; }
    await roundApart(root);
    const bare = []; root.traverse(o => { if (o.isMesh && o.material.userData?.cat === 'farwall' && !o.geometry.attributes.pane) bare.push(o); });
    for (const o of bare) await turn(() => layWindows(o)); // a mesh a turn: wear finds the grids of windows laid
    await turn(() => wear(root, level));
    const roofs = await turn(() => roofsOf(root).filter(o => !o.isInstancedMesh || laySlopes(o)).map(o => [o, pointsOf(o)])), panes = await turn(() => panesOf(root));
    const [sloped, made] = await Promise.all([ // both at once: a square waits for the worker one time
      roofs.length ? aside('slopes', { meshes: roofs.map(([, p]) => p) }) : [],
      panes.length ? aside('rooms', { meshes: panes.map(({ at, index, open, town }) => ({ at, index, open, town })) }) : { lights: [], shine: [] }]);
    for (const [i, [o]] of roofs.entries()) await turn(() => laySlopes(o, sloped[i]));
    await turn(() => layRooms(panes, made, !level && root)); await turn(() => enlist(root, level));
    const lit = await turn(() => (here ? lampsIn(root, !level) : lampsIn(root, true, false))), glass = lit.found.filter(f => f.at);
    const own = glass.length ? await aside('bodies', { meshes: glass.map(({ at, index }) => ({ at, index })) }) : [];
    if (here) await turn(() => addLamps(root, lit, own)); else foundLamps.set(root, [lit, own]); // they shine when the root stands (visit)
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
  /** The tiled roofs of a tile. */
  function roofsOf(root) { const roofs = []; root.traverse(o => { if (o.isMesh && [].concat(o.material).some(m => m?.userData.tp === 'rooftile')) roofs.push(o); }); return roofs; }
  /** The glass of a tile that asks window-math.js for the light behind it, each geometry once, all of the tile together. */
  function panesOf(root) {
    const panes = new Map();
    root.traverse(o => {
      if (!o.isMesh) return;
      if (!o.isInstancedMesh && !o.geometry.attributes.room && !panes.has(o.geometry) && [].concat(o.material).some(m => m?.userData.gi)) panes.set(o.geometry, { geometry: o.geometry, open: o.material.name === 'opening', town: o.material.name === 'window', ...pointsOf(o) });
    });
    return [...panes.values()];
  }
  /** `from`: the root whose shops light the pavement; none for a lighter level, which stands far off. */
  function layRooms(panes, { lights, shine }, from) {
    if (from && shine.length) { shops.set(from, shine); mapLights(); placePools(null); }
    panes.forEach(({ geometry }, i) => geometry.setAttribute('room', new THREE.BufferAttribute(lights[i], 4, true)));
  }
  function enlist(root, level) { register(root); if (!level) { decorated.add(root); claim(root); } }
  /** Forget a tile that was dropped from memory. */
  function forget(root) {
    const stays = it => { if (it.root === root && it.on) throwsNow(it); return it.root !== root; };
    flags.forget(root); water.forget(root); items = items.filter(stays); wide = wide.filter(stays); decorated.delete(root); const shop = shops.delete(root); if (lamps.delete(root) || shop) showLamps();
  }
  function reset() { items = []; wide = []; decorated.clear(); lamps.clear(); shops.clear(); lampList = null; showLamps(); shadowDirty = true; }
  return {
    setWalker,
    applyQuality, update, render, decorate, dressAhead, atRoom, decorateApart, roundApart, forget, visit, carryLamps, setPaint, setSun, setLapse, setWeather, sightBy, setWoods, setChart, setMoon, setShadowHalf, setSway, setWind, flags, water, setFilm, setFloods, resize, reset, sun, setInteriors, canopy, setLand, readStreets, onStreet, setLamps, lawnGround, barkWood,
    get swaying() { return SWAY.k.value * SWAY.wind.value > 0; }, swayUniforms: SWAY, // tests: k 0 turns the sway off
    get pulses() { return skyline.pulses(camera); }, // New York's red lights: they pulse with the frames that are drawn (weather.js)
    interiorUniforms: giUniforms, // tests: giN 0 switches the per-pixel volume tests off
    haze: HAZE, nightSky: NIGHT_SKY, // tests and tuning
    lampLights: pools, // the lamps nearest the view: place, colour, candela (precip.js: what falls shines in them)
    weatherMap: { texture: WX.cover.value[0], box: WX.box }, // precip.js: where a roof keeps the rain off
    /** The light a white drop sends on, linear: the sky's fill and a share of the key light. */
    skyLight: () => (light(wx.s, elevation).hemi + 0.6 * wx.flash) / Math.PI * hemi.color.g + scene.environmentIntensity * 0.6 * WX.sky.value.z + 0.1 * sun.intensity,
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

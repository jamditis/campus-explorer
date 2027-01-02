// The weather's shader text and where it goes in three's chunks. Strings only: no three import. look.js joins it once,
// before anything compiles; every block is skipped while its uniform is 0, so a clear day draws as it did.
// The numbers behind the uniforms are in weather-math.js. UNVERIFIED looks, set by calculation and by eye.

import { MAP, BOUGH } from './weather-math.js';
import { cellNoiseGLSL } from './noise-math.js';
import { SORTS, lawnOn, woodsOn } from './season-math.js';

const DEEP = MAP.deep.toFixed(1); // metres from the height map's top to its bottom

/** wxGround { wet, white, 1 / environmentIntensity, bare }: shared by reference with every Standard material and with the tree cards' depth. */
export const GROUND = { value: { x: 0, y: 0, z: 1 / 0.34, w: 0 } };
/** season-math.js woodsOn: the crowns that are painted on the land, the far ground's (ground-look.js canopy), the rows before New York (skyline-glsl.js) and the model's own far crowns (trees.js crownLook), all in one season. look.js setWoods fills it. */
export const WOODS = { value: woodsOn(null) };
/** season-math.js lawnOn: the factor on the colour of every lawn and of the open land beyond (ground-look.js canopy), in the same season. */
export const LAWN = { value: lawnOn(null) };
/** A wood without its leaves from above (linear albedo): twigs, and between them the litter on its floor. UNVERIFIED, by eye beside the photographs of 10 December 2020 and the bare trees before it. */
export const BARE_WOOD = [0.135, 0.108, 0.082];
/** The floor of a wood under open crowns: last year's leaves. UNVERIFIED, as BARE_WOOD. */
export const LITTER = [0.115, 0.088, 0.056];
/**
 * wxCrown: a crown of the sort `h` (0 to 1) on the day shown: its `green` as the season has it, and the share of its leaves that is down, by the season or the snow, whichever took more. `one`: how much of a single
 * crown a pixel still shows (0: many of them, and their mean).
 */
export const WOOD = `
uniform vec4 wxWoods[ ${(SORTS.length + 1) * 2} ];
vec4 wxCrown( vec3 green, float h, float one ) {
  int i = 2 * int( min( h, 0.9999 ) * ${SORTS.length}.0 );
  vec4 a = mix( wxWoods[ ${SORTS.length * 2} ], wxWoods[ i ], one ), b = mix( wxWoods[ ${SORTS.length * 2 + 1} ], wxWoods[ i + 1 ], one );
  return vec4( green * b.rgb + a.rgb, max( a.a, b.a * wxGround.w ) );
}`;
/** How much darker a bare tree's branches are once the snow has soaked them: no leaves keep it off. UNVERIFIED, by eye. */
export const SOAKED = 0.3;
/** weather-math.js boughSnow in a fragment shader, for the needles of the grown trees and of their cards. */
export const BOUGH_SNOW = `(${BOUGH[0].toFixed(3)} + ${(1 - BOUGH[0]).toFixed(3)} * smoothstep(${BOUGH[1].toFixed(3)}, ${BOUGH[2].toFixed(3)}, dot(normalize(vViewPosition), viewMatrix[1].xyz)))`;
const NOISE = `
${cellNoiseGLSL('wxNoise')}`;

// ---- every Standard material: ground that is wet or white, cloud shade ----
// WX_GROUND: the program knows water and snow on the ground. They are half of the work of building it with Direct3D, so a dry day's programs leave them out. A light probe without light
// in the scene says it, for three.js makes other programs for a scene with one (wet-ground.js).
export const SURFACE_PARS = `#ifdef STANDARD
#ifdef USE_LIGHT_PROBES
#define WX_GROUND
#endif
uniform vec4 wxGround; // wet, white, gain of a full mirror (1 / environmentIntensity), bare
uniform vec4 wxShade;  // cloud shade: depth, how far it has drifted x and z (m), 1 / cell (1/m)
uniform vec4 wxBox;    // height map: centre x, centre z, 1 / size (0: none yet), height of its top (m)
uniform vec4 wxMat;    // this category: colour when wet, roughness when wet, puddle threshold, snow it holds
uniform highp sampler2D wxCover[ 1 ];
float wxGloss = 0.0, wxSun = 1.0, wxHold = 1.0, wxRise = 0.0; // rise: 1 on an upright sheet with crowns painted on it (skyline-glsl.js)
float wxUp = 0.75; // wxUp: how far up a leaf looks (a crown catches snow whichever way its cards face; an evergreen's boughs on their upper side: leaves.js)
${NOISE}
float wxDrifts( vec2 p ) { // height of the snow's surface (m), drawn out along the wind (bearing 290)
  p = vec2( 0.940 * p.x + 0.342 * p.y, 0.940 * p.y - 0.342 * p.x ) * vec2( 0.45, 1.0 );
  return 0.13 * wxNoise( p * 0.8 ) + 0.03 * wxNoise( p * 3.7 + 2.9 );
}
// how much of a thin branch is white, on the whole; level: the square of its run's level part (1 level, 0 upright). Fitted to branches seen near by.
float wxOnLimb( float level ) { float k = clamp( ( wxGround.y - 0.4 ) / 0.6, 0.0, 1.0 ); return 0.57 * level * k * k; }
float wxOpen( vec3 p ) { // 1: open sky above; 0: something stands more than 0.4 m over the point
  vec2 uv = vec2( 0.5 + ( p.x - wxBox.x ) * wxBox.z, 0.5 - ( p.z - wxBox.y ) * wxBox.z );
  vec2 size = vec2( textureSize( wxCover[ 0 ], 0 ) ), t = uv * size - 0.5;
  float z = ( wxBox.w - p.y - 0.4 ) / ${DEEP}; // past 1: lower than the map reaches, a view from high up
  if ( wxBox.z == 0.0 || z >= 1.0 || t.x < 2.0 || t.y < 2.0 || t.x > size.x - 4.0 || t.y > size.y - 4.0 ) return 1.0;
  ivec2 i = ivec2( t ); vec2 f = fract( t );
  vec4 o = step( vec4( z ), vec4( texelFetch( wxCover[ 0 ], i, 0 ).r, texelFetch( wxCover[ 0 ], i + ivec2( 1, 0 ), 0 ).r,
    texelFetch( wxCover[ 0 ], i + ivec2( 0, 1 ), 0 ).r, texelFetch( wxCover[ 0 ], i + ivec2( 1, 1 ), 0 ).r ) );
  float o1 = mix( mix( o.x, o.y, f.x ), mix( o.z, o.w, f.x ), f.y );
  if ( o1 < 1.0 ) { // a rail, a wire or a post is no roof: open two texels out on two opposite sides
    ivec2 c = ivec2( t + 0.5 );
    vec4 r = step( vec4( z ), vec4( texelFetch( wxCover[ 0 ], c - ivec2( 2, 0 ), 0 ).r, texelFetch( wxCover[ 0 ], c + ivec2( 2, 0 ), 0 ).r,
      texelFetch( wxCover[ 0 ], c - ivec2( 0, 2 ), 0 ).r, texelFetch( wxCover[ 0 ], c + ivec2( 0, 2 ), 0 ).r ) );
    o1 = max( o1, max( r.x * r.y, r.z * r.w ) );
  }
  vec2 rim = min( t, size - t ) / size; // no straight edge where the map ends: its last part fades to open
  return mix( 1.0, o1, smoothstep( 0.01, 0.06, min( rim.x, rim.y ) ) );
}
#endif
`;
export const SURFACE_MAIN = `#ifdef STANDARD
if ( wxMat.w > 1.1 && ( vec4( nonPerturbedNormal, 0.0 ) * viewMatrix ).y < - 0.1 ) { normal = - normal; nonPerturbedNormal = - nonPerturbedNormal; } // a lawn has no underside: a fold of the scanned ground that shows its back is lit as the lawn round it, and not black
if ( wxGround.x + wxGround.y + wxShade.x > 0.0 ) {
  vec3 wxP = cameraPosition - ( vec4( vViewPosition, 0.0 ) * viewMatrix ).xyz;
  if ( wxShade.x > 0.0 ) { // cloud shade: 45 % of the ground, soft edges; its mean where a pixel spans a cloud
    vec2 q = ( wxP.xz - wxShade.yz ) * wxShade.w;
    float c = smoothstep( 0.43, 0.61, 0.65 * wxNoise( q ) + 0.35 * wxNoise( q * 2.03 + 5.1 ) );
    wxSun = 1.0 - wxShade.x * mix( c, 0.45, smoothstep( 0.25, 1.0, length( fwidth( q ) ) ) );
  }
  #ifdef WX_GROUND
  if ( wxGround.x + wxGround.y > 0.0 ) {
    float px = length( fwidth( wxP.xz ) ); // metres in a pixel
    vec2 q = mat2( 0.8, 0.6, - 0.6, 0.8 ) * wxP.xz; // turned, so that the pattern follows no wall or car park
    #ifdef WX_LEAF
      float up = wxUp; q += wxP.y * vec2( 0.83, 0.61 ); // not in columns
    #else
      float up = ( vec4( nonPerturbedNormal, 0.0 ) * viewMatrix ).y;
      q += wxRise * wxP.y * vec2( 0.83, 0.61 );
      if ( wxMat.w > 1.1 ) up = mix( abs( up ), 1.0, 0.85 * wxGround.y ); // a lawn has no underside, and snow drifts over its low steps
      #ifdef WX_LIMB
        up += 0.3; // snow stands on a branch as a heap, more of it than a round branch would hold; under it the bark is wet
        diffuseColor.rgb *= 1.0 - ${SOAKED} * wxGround.w;
      #endif
    #endif
    float open = up > - 0.2 ? wxOpen( wxP ) : 0.0;
    #ifdef WX_IN
      if ( open > 0.0 ) { wxDepth = inDepthAt( vInPos, normalize( vInNrm ).y * ( gl_FrontFacing ? 1.0 : - 1.0 ) ); if ( wxDepth >= 0.0 ) open = 0.0; }
    #endif
    // snow: grass and roofs fill first, trodden paths and salted roads last (wxMat.w), in patches
    float n = 0.5 * wxNoise( q * 0.3 ) + 0.3 * wxNoise( q * 0.77 + 4.1 ) + 0.2 * mix( wxNoise( q * 1.9 + 7.7 ), 0.5, smoothstep( 0.15, 0.5, px ) );
    float holds = wxMat.w;
    #if defined( WX_ROOFS ) && defined( USE_COLOR_ALPHA )
      holds = max( holds, 1.0 - vColor.a ); // the roofs in a mesh of a lighter square (tools/web-export/level_file.mjs)
    #endif
    float v = 1.25 * wxGround.y * open * wxHold * holds, afar = smoothstep( 0.6, 2.0, px );
    float snow = mix( smoothstep( 0.0, 0.25, v - n ), smoothstep( 0.25, 1.0, v ), afar )
               * smoothstep( 0.55, 0.8, up + 0.3 * ( n - 0.5 ) * ( 1.0 - afar ) );
    #ifdef WX_LIMB
      snow = mix( wxOnLimb( vLimb.x ) * open, snow, vLimb.y ); // its white top and dark side share a pixel: no speckles
    #endif
    #ifdef WX_LEAF
      float trod = 0.0;
    #else
      float trod = wxGround.y * ( 1.0 - smoothstep( 0.55, 0.70, holds ) ); // salted roads and trodden paths: wet where no snow lies
    #endif
    float dry = open * ( 1.0 - snow ), wet = max( wxGround.x, trod ) * dry * smoothstep( - 0.2, 0.6, up );
    float pool = wxGround.x * dry * smoothstep( 0.985, 0.998, up ) * ( 1.0 - smoothstep( 0.2, 0.8, px ) )
               * smoothstep( wxMat.z - 0.03, wxMat.z + 0.03, 0.6 * wxNoise( wxP.xz / 3.1 ) + 0.4 * wxNoise( wxP.xz / 0.7 + 3.1 ) );
    vec3 white = mix( vec3( 0.80, 0.85, 0.93 ), vec3( 0.93, 0.95, 0.97 ), 0.6 * wxNoise( q * 0.11 + 3.3 ) + 0.4 * n ); // soft drifts, bluer in the hollows
    diffuseColor.rgb = mix( diffuseColor.rgb * mix( 1.0, wxMat.x, wet ), white, snow );
    roughnessFactor = mix( roughnessFactor, min( roughnessFactor, wxMat.y ), wet );
    roughnessFactor = mix( mix( roughnessFactor, 0.05, pool ), 0.95, snow );
    metalnessFactor *= 1.0 - snow; // snow on metal is white, not a grey mirror
    normal = normalize( mix( normal, nonPerturbedNormal, max( pool, 0.8 * snow ) ) );
    #ifndef WX_LEAF
      float close = snow * ( 1.0 - smoothstep( 0.03, 0.12, px ) );
      if ( close > 0.0 && up > 0.8 ) { // near the eye the snow lies in low drifts, which a low sun brings out
        vec2 d = vec2( 0.06, 0.0 ); float h = wxDrifts( wxP.xz );
        vec2 slope = vec2( wxDrifts( wxP.xz + d.xy ) - h, wxDrifts( wxP.xz + d.yx ) - h ) / d.x;
        normal = normalize( normal - close * ( viewMatrix * vec4( slope.x, 0.0, slope.y, 0.0 ) ).xyz );
        diffuseColor.rgb *= 1.0 - close * 0.22 * clamp( length( slope ) * 2.0 - 0.15, 0.0, 1.0 );
      }
    #endif
    wxGloss = max( wet * ( 1.0 - wxMat.y ), pool );
  }
  #endif
}
#endif
`;
export const SUN_LINE = 'getDirectionalLightInfo( directionalLight, directLight );';
export const SUN_SHADE = `${SUN_LINE}
    #ifdef STANDARD
      directLight.color *= wxSun;
    #endif`;
export const MAPS_TAIL = `
#if defined( WX_GROUND ) && defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
  if ( wxGloss > 0.0 ) { // wet ground mirrors the sky in full; a low ray meets walls, trees and cars before it meets sky, or a puddle after the rain reads as ice
    float wxR = ( vec4( reflect( - geometryViewDir, geometryNormal ), 0.0 ) * viewMatrix ).y;
    radiance *= mix( 1.0, wxGround.z * mix( 0.25, 1.0, smoothstep( 0.06, 0.7, wxR ) ), wxGloss );
    #if WET_LAMPS > 0
    if ( wetLamps[ 0 ].w > 0.0 ) { // and the lamps, drawn out toward the eye; the film of water is smoother than the stones under it
      // three.js's BRDF_GGX in the world's own axes, with what is the same for all lamps worked out once
      vec3 wetV = ( vec4( geometryViewDir, 0.0 ) * viewMatrix ).xyz, wetN = normalize( ( vec4( mix( geometryNormal, nonPerturbedNormal, 0.8 ), 0.0 ) * viewMatrix ).xyz );
      vec3 wetP = cameraPosition - ( vec4( vViewPosition, 0.0 ) * viewMatrix ).xyz, wetSum = vec3( 0.0 );
      float wetA = pow2( pow2( max( material.roughness, 0.2 ) ) ), wetNV = saturate( dot( wetN, wetV ) ); // rain keeps a puddle rough: a mirror would be a dark hole in the streak
      float wetGV = sqrt( wetA + ( 1.0 - wetA ) * wetNV * wetNV );
      for ( int i = 0; i < WET_LAMPS; i ++ ) {
        vec4 lamp = wetLamps[ 2 * i ]; if ( lamp.w <= 0.0 ) break;
        vec3 to = lamp.xyz - wetP; float far = dot( to, to ); to *= inversesqrt( far );
        float nl = dot( wetN, to ); if ( nl <= 0.0 ) continue;
        vec3 h = to + wetV; float hh = dot( h, h ), nh = dot( wetN, h ), d = nh * nh / hh * ( wetA - 1.0 ) + 1.0; if ( d > 100.0 * wetA ) continue; // under a ten-thousandth of the streak's middle
        wetSum += wetLamps[ 2 * i + 1 ].rgb * F_Schlick( material.specularColor, material.specularF90, saturate( dot( wetV, h ) * inversesqrt( hh ) ) )
          * ( lamp.w * nl / ( max( far, 1.0 ) * d * d * max( nl * wetGV + wetNV * sqrt( wetA + ( 1.0 - wetA ) * nl * nl ), EPSILON ) ) );
      }
      reflectedLight.directSpecular += wetSum * ( 0.5 * RECIPROCAL_PI * wetA * wxGloss );
    }
    #endif
  }
#endif`;

// ---- the layer: fog in the valley, mist after rain (joins the haze) ----
export const LAYER = `
uniform vec4 wxFog; // density at its base (1/m), the base's height (m), 1 / scale height (1/m)
float wxLayer( float ya, float yb, float d ) { // optical depth of d metres between two heights (weather-math.js layerDepth)
  float a = clamp( ( ya - wxFog.y ) * wxFog.z, - 2.0, 60.0 ), b = clamp( ( yb - wxFog.y ) * wxFog.z, - 2.0, 60.0 ), t = b - a;
  return wxFog.x * exp( - a ) * d * ( abs( t ) < 0.01 ? 1.0 - 0.5 * t : ( 1.0 - exp( - t ) ) / t );
}`;
export const HAZE_LINE = 'vec3 fogW = ( vec4( vFogPos, 0.0 ) * viewMatrix ).xyz; // view to world direction';
export const HAZE_LAYER = `${HAZE_LINE}
    if ( wxFog.x > 0.0 ) fogT *= exp( - wxLayer( cameraPosition.y, cameraPosition.y + fogW.y, fogDist ) );`;

// ---- both skies: the sheet of cloud ----
export const SKY_PARS = `
uniform vec4 wxSky; // cover, front (1 comes from the west, -1 leaves that way), daylight, white ground
uniform vec3 wxZen; uniform vec4 wxHor; uniform vec2 wxDrift; // the sheet overhead; at the horizon, w how rough its underside is
float wxN = 0.5; // its texture here: 1 thin and light, 0 a dark belly (the flash uses it again)
${NOISE}
`;
export const skySheet = ([mx, , mz], [nx, , nz]) => `if ( wxSky.x > 0.0 ) {
  float e = max( direction.y, 0.0 ); // sine of the height over the horizon
  float s = 0.5 + 0.5 * wxSky.y * dot( direction.xz, vec2( 0.940, 0.342 ) ); // 0 upwind (bearing 290), 1 downwind
  s = mix( 0.5, s, smoothstep( 0.02, 0.12, direction.y ) );                  // the horizon takes the mean, as the haze does
  float c = clamp( 1.8 * wxSky.x - 0.8 * s, 0.0, 1.0 );
  vec2 q = direction.xz / ( e + 0.15 ) * 1.1 + wxDrift;
  wxN = clamp( 1.8 * ( 0.5 * wxNoise( q ) + 0.3 * wxNoise( q * 2.3 + 4.1 ) + 0.2 * wxNoise( q * 5.1 + 8.7 ) ) - 0.4, 0.0, 1.0 );
  float t = 1.2 - 1.4 * c; // a growing cover closes round holes of sky, a leaving one opens them; even at the horizon, and in fog
  c = mix( c, smoothstep( t - 0.2, t + 0.2, wxN ), smoothstep( 0.02, 0.15, e ) * min( 1.0, 8.0 * wxHor.w ) );
  vec3 sheet = mix( wxHor.rgb, wxZen, e ) * wxSky.z * ( 1.0 + 2.0 * wxHor.w * ( wxN - 0.5 ) * smoothstep( 0.02, 0.2, e ) );
  if ( nightK > 0.0 ) { // the towns light it from below, most toward Manhattan and Newark (sky-math.js domeShape)
    vec2 h = direction.xz / max( length( direction.xz ), 1e-4 );
    float m = max( dot( h, glowDir.xz ), 0.0 ), k = max( dot( h, vec2( ${nx.toFixed(4)}, ${nz.toFixed(4)} ) ), 0.0 );
    float g = ( 0.35 + 1.3 * ( 0.5 * pow( m, 1.5 ) + 0.5 * pow( m, 20.0 ) + 0.45 * pow( k, 20.0 ) ) ) * exp( - e / 0.5 );
    sheet += nightK * ( 1.0 + 2.2 * wxSky.w ) * ( vec3( 0.018, 0.015, 0.0125 ) + vec3( 0.030, 0.021, 0.014 ) * g );
  }
  retColor = mix( retColor, sheet, c );
}
`;
// ---- the sky you see: lightning, a rainbow and the fog layer ----
export const VIEW_PARS = `
uniform vec4 wxBolt; // light of the flash, bearing (rad), height of the cloud over the horizon (rad), shape (0: no bolt)
uniform vec2 wxOptics; // the rainbow, the sun's pale disc through fog
uniform vec4 wxHaze; uniform vec3 wxHazeT; // the haze (linear) in front of the sky: away from the sun and its power; what it gains toward it
${LAYER}
`;
export const SKY_VIEW = `if ( wxBolt.x > 0.0 ) {
  float a = atan( direction.x, - direction.z ) - wxBolt.y; a -= 6.2831853 * floor( a / 6.2831853 + 0.5 );
  float e = asin( clamp( direction.y, - 1.0, 1.0 ) );
  float glow = 0.05 + 0.95 * exp( - ( a * a + 0.6 * ( e - wxBolt.z ) * ( e - wxBolt.z ) ) / 0.06 );
  retColor += wxBolt.x * wxSky.x * vec3( 0.50, 0.55, 0.70 ) * glow * ( 0.4 + 1.2 * wxN );
  if ( wxBolt.w > 0.0 && e > - 0.02 && e < wxBolt.z ) {
    float k = e / wxBolt.z; // 0 at the ground, 1 at the cloud
    float path = ( wxNoise( vec2( k * 5.0, wxBolt.w ) ) - 0.5 ) * 0.50 + ( wxNoise( vec2( k * 17.0, wxBolt.w + 9.0 ) ) - 0.5 ) * 0.17
               + ( wxNoise( vec2( k * 53.0, wxBolt.w + 31.0 ) ) - 0.5 ) * 0.06;
    float d = abs( a - path * wxBolt.z ) * cos( e );
    retColor += wxBolt.x * ( vec3( 6.0, 6.4, 7.5 ) * ( 1.0 - smoothstep( 0.0006, 0.0022, d ) ) + vec3( 0.50, 0.55, 0.80 ) * exp( - d / 0.012 ) );
  }
}
if ( wxOptics.x > 0.0 ) {
  float th = degrees( acos( clamp( - dot( direction, vSunDirection ), - 1.0, 1.0 ) ) ); // from the point opposite the sun
  float x = ( th - 40.4 ) / 2.1, y = ( 53.6 - th ) / 3.3; // 0 violet, 1 red; the second bow is the other way round
  vec3 c = vec3( 0.80, 0.50, 0.20 );
  vec3 bow = clamp( 1.5 - abs( 4.0 * ( x - c ) ), 0.0, 1.0 ) * smoothstep( - 0.15, 0.1, x ) * ( 1.0 - smoothstep( 0.9, 1.15, x ) )
           + 0.35 * clamp( 1.5 - abs( 4.0 * ( y - c ) ), 0.0, 1.0 ) * smoothstep( - 0.15, 0.1, y ) * ( 1.0 - smoothstep( 0.9, 1.15, y ) );
  bow += 0.12 * ( 1.0 - smoothstep( 39.4, 40.6, th ) ); // the sky inside the bow is a little brighter
  retColor += wxOptics.x * bow * smoothstep( - 0.02, 0.04, direction.y );
}
if ( wxOptics.y > 0.0 ) {
  float d = degrees( acos( clamp( dot( direction, vSunDirection ), - 1.0, 1.0 ) ) );
  retColor += wxOptics.y * vec3( 1.0, 0.97, 0.92 ) * ( 1.0 - smoothstep( 0.24, 0.34, d ) + 0.25 * exp( - d / 3.0 ) );
}
if ( wxFog.x > 0.0 ) {
  float a = clamp( ( cameraPosition.y - wxFog.y ) * wxFog.z, - 2.0, 60.0 );
  float od = direction.y > 0.0 ? wxFog.x * exp( - a ) / ( wxFog.z * max( direction.y, 0.001 ) ) : 1000.0;
  vec2 h = direction.xz / max( length( direction.xz ), 1e-4 ), g = vSunDirection.xz / max( length( vSunDirection.xz ), 1e-4 );
  retColor = mix( max( wxHaze.rgb + wxHazeT * pow( max( 0.5 + 0.5 * dot( h, g ), 0.0 ), wxHaze.w ), 0.0 ), retColor, exp( - od ) );
}
`;
export const SKY_OUT = 'gl_FragColor = vec4( retColor';

// ---- falling rain, snow and splashes (viewer/precip.js) ----
export const ROOF = `
uniform vec4 wxBox; uniform highp sampler2D wxCover;
float wxRoof( vec2 p ) { // height of what stands highest at (x, z); far below where the map does not reach
  vec2 uv = vec2( 0.5 + ( p.x - wxBox.x ) * wxBox.z, 0.5 - ( p.y - wxBox.y ) * wxBox.z );
  if ( wxBox.z == 0.0 || uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0 ) return - 1e4;
  float z = texelFetch( wxCover, ivec2( uv * vec2( textureSize( wxCover, 0 ) ) ), 0 ).r;
  return z >= 1.0 ? - 1e4 : wxBox.w - ${DEEP} * z;
}`;
export const FALL_VERT = `
attribute vec4 seed; // where in the box (0 to 1), and its turn to fall
uniform vec3 uBox; uniform vec3 uShift; uniform vec3 uVel; // box (m); drift minus its middle, in boxes; velocity (m/s)
uniform vec3 uAhead; // from the eye to the middle of the box (m): 0 but in a long lens (shot-math.js fallAhead)
uniform vec4 uSize; // length (m), width (m), metres in a pixel at 1 m, smallest width (px)
uniform float uFall; uniform float uTime;
uniform vec4 uLamp[ LAMPS ]; uniform vec3 uLampRgb[ LAMPS ]; // the lamps lit round the view: place and strength, colour
varying float vA; varying vec2 vUv; varying vec3 vLit;
${ROOF}
void main() {
  vec3 q = ( fract( seed.xyz + uShift ) - 0.5 ) * uBox + uAhead; // metres from the eye; the drop itself keeps its place in the world
  #ifdef FLAKE
    q.xz += 0.35 * vec2( sin( uTime * 1.1 + seed.w * 40.0 ), cos( uTime * 0.9 + seed.w * 71.0 ) );
  #endif
  vec3 p = cameraPosition + q;
  float keep = step( seed.w, uFall ) * step( wxRoof( p.xz ), p.y ); // the share that falls now, and nothing under a roof
  float d = length( q ), real = uSize.y * ( 0.7 + 0.6 * fract( seed.w * 13.7 ) ), w = max( real, uSize.w * uSize.z * d );
  vec3 side, along;
  #ifdef FLAKE
    side = vec3( viewMatrix[ 0 ][ 0 ], viewMatrix[ 1 ][ 0 ], viewMatrix[ 2 ][ 0 ] ) * w;
    along = vec3( viewMatrix[ 0 ][ 1 ], viewMatrix[ 1 ][ 1 ], viewMatrix[ 2 ][ 1 ] ) * w;
  #else
    vec3 dir = normalize( uVel ); vec3 s = cross( dir, q );
    side = s / max( length( s ), 1e-4 ) * w; along = dir * uSize.x;
  #endif
  vec2 edge = abs( q.xz - uAhead.xz ) / uBox.xz;
  #ifdef FLAKE
    keep *= sqrt( min( 1.0, real / w ) ); // a far flake is smaller than its pixel; a streak keeps its strength, or rain would show within 3 m only
  #endif
  vA = keep * smoothstep( 0.5, 1.5, d ) * ( 1.0 - smoothstep( 0.35, 0.5, max( edge.x, edge.y ) ) );
  vUv = position.xy * 2.0;
  vLit = vec3( 0.0 ); // after dark what falls shines in the light of a lamp
  if ( vA > 0.0 ) for ( int i = 0; i < LAMPS; i ++ ) {
    vec3 l = p - uLamp[ i ].xyz; vLit += uLampRgb[ i ] * uLamp[ i ].w / ( 0.6 + dot( l, l ) );
  }
  gl_Position = vA > 0.0 ? projectionMatrix * viewMatrix * vec4( p + side * position.x + along * position.y, 1.0 ) : vec4( 0.0, 0.0, 2.0, 1.0 );
}`;
export const FALL_FRAG = `
uniform vec4 uColor; varying float vA; varying vec2 vUv; varying vec3 vLit;
void main() {
  #ifdef FLAKE
    float a = 1.0 - smoothstep( 0.35, 1.0, length( vUv ) );
  #else
    float a = ( 1.0 - vUv.x * vUv.x ) * ( 1.0 - vUv.y * vUv.y );
  #endif
  gl_FragColor = vec4( uColor.rgb + vLit, min( 1.0, uColor.a * vA * a * min( 2.0, 1.0 + vLit.g ) ) ); // High draws into a target that does not clamp
  if ( gl_FragColor.a < 0.004 ) discard;
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
export const SPLASH_VERT = `
attribute vec4 seed; uniform vec3 uBox; uniform float uFall; uniform float uTime; uniform vec4 uSize;
varying float vA; varying vec2 vUv; varying float vAge;
${ROOF}
void main() {
  float t = uTime / 0.25 + seed.w, cycle = floor( t ); vAge = t - cycle; // a new place every quarter of a second
  vec2 r = fract( seed.xy + vec2( cycle * 0.6180, cycle * 0.7549 ) );
  vec2 q = ( fract( r - cameraPosition.xz / uBox.xz ) - 0.5 ) * uBox.xz;
  float y = wxRoof( cameraPosition.xz + q );
  float keep = step( seed.z, uFall ) * step( - 1e3, y ) * ( 1.0 - smoothstep( 25.0, 45.0, abs( cameraPosition.y - y ) ) ); // not from the air
  float w = 0.03 + 0.07 * vAge; vec3 p = vec3( cameraPosition.x + q.x, y + 0.015, cameraPosition.z + q.y );
  vA = keep * ( 1.0 - vAge ) * ( 1.0 - smoothstep( 0.35, 0.5, length( q ) / uBox.x ) );
  vUv = position.xy * 2.0;
  gl_Position = vA > 0.0 ? projectionMatrix * viewMatrix * vec4( p + vec3( position.x, 0.0, position.y ) * 2.0 * w, 1.0 ) : vec4( 0.0, 0.0, 2.0, 1.0 );
}`;
export const SPLASH_FRAG = `
uniform vec4 uColor; varying float vA; varying vec2 vUv; varying float vAge;
void main() {
  float r = length( vUv ), ring = smoothstep( 0.55, 0.8, r ) * ( 1.0 - smoothstep( 0.85, 1.0, r ) );
  gl_FragColor = vec4( uColor.rgb, uColor.a * vA * ( ring + 0.6 * ( 1.0 - vAge ) * ( 1.0 - smoothstep( 0.0, 0.35, r ) ) ) );
  if ( gl_FragColor.a < 0.004 ) discard;
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/** Join the chunks (look.js, once, before anything compiles). Returns the anchors that were not found. */
export function joinChunks(chunk) {
  const missed = [];
  const put = (name, from, to) => { if (!chunk[name].includes(from)) missed.push(`${name}: ${from.slice(0, 50)}`); else chunk[name] = chunk[name].replace(from, () => to); };
  chunk.lights_physical_pars_fragment = SURFACE_PARS + chunk.lights_physical_pars_fragment;
  chunk.lights_physical_fragment = SURFACE_MAIN + chunk.lights_physical_fragment;
  put('lights_fragment_begin', SUN_LINE, SUN_SHADE);
  chunk.lights_fragment_maps += MAPS_TAIL;
  put('fog_pars_fragment', 'varying float vFogDepth; varying vec3 vFogPos;', `varying float vFogDepth; varying vec3 vFogPos;\n${LAYER}`);
  put('fog_fragment', HAZE_LINE, HAZE_LAYER);
  return missed;
}

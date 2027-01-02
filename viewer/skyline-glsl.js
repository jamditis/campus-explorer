// The shader text of the skyline and of the plain before it (viewer/skyline.js joins it to three's own chunks). Strings
// only: no three import. The numbers and why they are so: viewer/skyline-math.js. UNVERIFIED looks, set beside photographs
// from the campus.
import { AIR, AUREOLE, CODE, DROP, GROUND, LAMP, LEAVES, LIT_PANE, MELT, OUT, ROWS, SHEET, SUNLIT, WINDOWS, MIRROR } from './skyline-math.js';
import { CROWN_GREEN } from './farview-math.js';
import { glslScreen } from './haze-math.js';
import { STATES } from './weather-math.js';
import { WOOD, BARE_WOOD } from './weather-glsl.js';
import { SORTS } from './season-math.js';

const f = v => { const s = String(+v.toPrecision(7)); return /[.e]/.test(s) ? s : s + '.0'; };
const vec = v => `vec${v.length}( ${v.map(f).join(', ')} )`;

const GROUNDED = `
// how much is drawn of what stands past the end of the model's ground (skyline-math.js grounded)
float skGrounded( vec3 at ) {
  float d = length( at.xz ), k = ( at.x > 0.0 ? ${f(GROUND.east)} : ${f(GROUND.west)} ) / max( abs( at.x ), 1.0 );
  k = min( 1.0, min( k, ( at.z > 0.0 ? ${f(GROUND.south)} : ${f(GROUND.north)} ) / max( abs( at.z ), 1.0 ) ) );
  return 1.0 - smoothstep( ${GROUND.gap.map(f).join(', ')}, ( 1.0 - k ) * ( cameraPosition.y / ( k * d ) - ${f(DROP)} * d ) );
}`;

// ---- towers: vertex ----
const PIECE = `
// metres of the picture a row takes (skyline-math.js rowPiece)
float skPiece( vec4 face, vec4 life ) {
  float tree = face.w < 0.17 ? ${f(ROWS.tall[0])} : face.w < 0.5 ? ${f(ROWS.tall[1])} : ${f(ROWS.tall[2])};
  return life.z * ${f(CODE.long)} * tree / max( life.y * ${f(CODE.tall)}, 1.0 );
}`;

export const VERTEX_PARS = `
attribute vec4 _face; attribute vec4 _life; attribute vec4 _glow;
uniform float skTall; // the picture's height in pixels
varying vec3 vSkAt; varying vec3 vSkThin; // thin: how much of it is drawn; on a row, how far up and how many metres along its picture
flat varying vec4 vSkFace; flat varying vec4 vSkLife; flat varying vec4 vSkGlow;
${GROUNDED}${PIECE}`;
export const VERTEX_MAIN = `
vSkFace = _face; vSkLife = _life; vSkGlow = _glow; vSkThin = vec3( 1.0, 0.0, 0.0 );
{
  vec3 skAt = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz, skTo = skAt - cameraPosition;
  if ( _life.x > ${f((CODE.mast - 1) / 255)} ) { // a mast: a strip that faces the camera, at least part of a pixel wide (skyline-math.js stripHalf, mastWidth)
    float skHalf = ( _life.w * 255.0 - 128.0 ) / ${f(CODE.half)} * ( 1.0 + _life.y * ${f(255 / CODE.bar)} );
    float skWide = max( abs( skHalf ), 0.42 * 2.0 * length( skTo ) / ( projectionMatrix[ 1 ][ 1 ] * skTall ) );
    vSkThin.x = abs( skHalf ) / skWide * ( 1.0 - _face.w ); // a lattice lets the light through
    vec2 skSide = normalize( vec2( - skTo.z, skTo.x ) ) * sign( skHalf ) * skWide;
    transformed += vec3( skSide.x / length( modelMatrix[ 0 ].xyz ), 0.0, skSide.y / length( modelMatrix[ 2 ].xyz ) );
  } else if ( _life.x > ${f((CODE.row - 1) / 255)} ) { // a row of trees and houses: its piece of the picture (rowPiece, rowShown)
    vSkThin.y = _glow.x;
    vSkThin.z = _life.w * ${f(ROWS.long)} + _glow.y * skPiece( _face, _life );
    float skNear = length( skTo );
    vSkThin.x = smoothstep( ${SHEET.near.map(f).join(', ')}, skNear ) * ( 1.0 - smoothstep( ${SHEET.steep.map(f).join(', ')}, - skTo.y / skNear ) );
  }
}
vSkAt = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;
vSkThin.x *= skGrounded( vSkAt );`;

// ---- towers: fragment ----
const THROUGH = `
// how much of a lamp's light comes through, against a clear night's (the clear far haze is in the lamps' own strength)
float skThrough( vec3 at ) {
  float d = distance( at, cameraPosition );
  float t = min( 1.0, hazeShape.x / ${f(STATES.clear.far)} * exp( d / ${f(STATES.clear.len)} - d / max( hazeShape.y, 1.0 ) ) );
  return wxFog.x > 0.0 ? t * exp( - wxLayer( cameraPosition.y, at.y, d ) ) : t;
}`;
export const FRAGMENT_PARS = `
uniform vec4 skNight;   // lamps on (0 by day), and of the full evening's windows the share lit: offices, homes, hotels
uniform vec3 skSun;     // toward the sun
uniform vec3 skMirror;  // the sun as a pane mirrors it (black: none)
uniform sampler2D skWindows;
uniform sampler2D skRows; // trees and houses (skyline-math.js rowPixels): how bright crowns are, walls, lit windows; cover
uniform float skGather; // a wide view gathers less of a small light than the eye does (skyline-math.js gather)
varying vec3 vSkAt; varying vec3 vSkThin;
flat varying vec4 vSkFace; flat varying vec4 vSkLife; flat varying vec4 vSkGlow;
float skHigh = 0.0, skGlass = 0.0, skOut = 1.0, skLeaf = 0.0; vec3 skTone = vec3( 0.0 ), skLamps = vec3( 0.0 );
float skHash( vec2 p ) { p = fract( p * vec2( 0.1031, 0.1030 ) ); p += dot( p, p.yx + 33.33 ); return fract( ( p.x + p.y ) * p.x ); }
${THROUGH}${PIECE}`;

export const COLOUR = `
skOut = smoothstep( ${OUT.map(f).join(', ')}, length( vSkAt.xz ) ); // skyline-math.js farOut
// metres over the ground: a wall with no floodlight on it knows how high its ground lies
skHigh = vSkAt.y + ${f(DROP)} * dot( vSkAt.xz, vSkAt.xz ) - ( vSkGlow.a > 0.0 ? 8.0 : vSkGlow.r * ${f(CODE.ground)} );
vec2 skRowX = dFdx( vSkThin.yz ), skRowY = dFdy( vSkThin.yz );
if ( vSkLife.x > ${f((CODE.row - 1) / 255)} && vSkLife.x < ${f((CODE.mast - 1) / 255)} ) { // a row of trees and houses
  const vec2 size = vec2( ${f(1 / (3 * ROWS.long))}, 1.0 );
  vec4 s = textureGrad( skRows, vec2( mod( vSkThin.z, ${f(ROWS.long)} ) + floor( vSkFace.a * 3.0 + 0.5 ) * ${f(ROWS.long)}, vSkThin.y ) * size, skRowX.yx * size, skRowY.yx * size );
  float seed = vSkLife.w;
  // the last crown at each end is round (rowTop)
  float along = vSkThin.z - seed * ${f(ROWS.long)}, q = vSkFace.a > 0.5 ? 1.0 : clamp( min( along, skPiece( vSkFace, vSkLife ) - along ) / ${f(ROWS.round)}, 0.0, 1.0 );
  s *= clamp( ( sqrt( q * ( 2.0 - q ) ) - vSkThin.y ) / max( abs( skRowX.x ) + abs( skRowY.x ), 0.02 ) + 0.5, 0.0, 1.0 );
  // the far ground's own crowns (ground-look.js canopy): greens that differ from tree to tree and a little from row to row, in the season of the day
  vec2 other = sin( vec2( 0.37, 0.29 ) * along + seed * vec2( 90.0, 57.0 ) ) * ( 1.0 - smoothstep( 4.0, 12.0, abs( skRowX.y ) + abs( skRowY.y ) ) );
  vec3 green = mix( ${vec(CROWN_GREEN[0])}, ${vec(CROWN_GREEN[1])}, clamp( 0.3 + 0.4 * fract( seed * 5.0 ) + 0.3 * other.x, 0.0, 1.0 ) );
  green = mix( green, ${vec(CROWN_GREEN[2])}, 0.75 * smoothstep( 0.6, 1.0, 0.55 * fract( seed * 23.0 ) + 0.25 + 0.25 * other.y ) );
  // each tree in its season; where a pixel holds several of them, their mean
  float one = 1.0 - smoothstep( 3.0, 9.0, abs( skRowX.y ) + abs( skRowY.y ) );
  vec4 wood = wxCrown( green, skHash( vec2( floor( along / 11.0 ), seed * 255.0 ) ), one );
  green = mix( wood.rgb * 1.5, ${vec(BARE_WOOD)}, wood.a );
  skLeaf = s.r / ( s.r + s.g + 0.001 );
  skHigh = vSkThin.y * vSkLife.y * ${f(CODE.tall)};
  vec3 wall = vSkFace.rgb * vSkFace.rgb;
  diffuseColor = vec4( ( s.r * green + s.g * wall ) / max( s.a, 0.004 ), s.a * vSkThin.x * ( 1.0 - 0.25 * wood.a * skLeaf ) );
  wxHold = mix( 1.0, mix( 0.35, 0.72, smoothstep( 0.4, 0.85, s.r / max( s.a, 0.004 ) ) ), skLeaf ); wxRise = 1.0; // snow lies on the lit side of a crown
  if ( skNight.x > 0.0 ) { // windows, and the street's lamps on what stands along it
    skLamps = mix( vec3( 1.0, 0.62, 0.3 ), vec3( 1.0, 0.88, 0.7 ), fract( seed * 11.0 ) ) * s.b / max( s.a, 0.004 ) * skNight.z * 1.6;
    skLamps += vec3( 1.0, 0.7, 0.42 ) * ( 0.02 + 0.6 * diffuseColor.rgb ) * 0.5 * exp( - skHigh / 5.0 );
    skLamps *= skNight.x * skGather;
  }
} else {
  vec3 wall = vSkFace.rgb * vSkFace.rgb;
  float use = floor( vSkLife.x * 255.0 / 64.0 + 0.5 ), share = vSkFace.a;
  bool mast = vSkLife.x > ${f((CODE.mast - 1) / 255)};
  if ( mast ) { use = 0.0; share = 0.0; }
  diffuseColor.a = vSkThin.x;
  // which way along the wall: the map axis nearer to it, so the pattern does not hang on the face's exact normal
  vec3 dx = dFdx( vSkAt ), dy = dFdy( vSkAt ), flat3 = cross( dx, dy );
  bool level = abs( flat3.y ) > 0.7 * length( flat3 );
  vec2 cell = vec2( abs( flat3.x ) > 0.9 * abs( flat3.z ) ? vSkAt.z : vSkAt.x, vSkAt.y ) / vec2( ${f(WINDOWS.bay)}, max( vSkLife.y * ${f(CODE.floor)}, 2.0 ) );
  vec2 gx = dFdx( cell ), gy = dFdy( cell ), px = abs( gx ) + abs( gy );
  // one bay and one floor: the pane in it (skyline-math.js pane), its edges as soft as a pixel, its mean along the way in
  // which a pixel spans more than one: a wall seen from the side keeps its floors
  float w = share > 0.6 ? 0.97 : 0.46 + 0.4667 * share, h = min( share / w, 0.99 );
  vec2 at = abs( fract( cell ) - 0.5 ), soft = max( px, 0.02 );
  vec2 in2 = clamp( ( 0.5 * vec2( w, h ) - at ) / soft + 0.5, 0.0, 1.0 );
  vec2 sees = 1.0 - smoothstep( 0.3, 1.0, px ), part2 = mix( vec2( w, h ), in2, sees );
  // a glass tower's colour is what it mirrors and how its panes are tinted; its wall is the edge of a floor
  float curtain = smoothstep( 0.5, 0.8, share );
  // by day 20 km of air leaves little of the floors: no photograph from the campus shows them, whatever its lens
  float hole = level || use == 0.0 ? 0.0 : mix( share, part2.x * part2.y, mix( 1.0, mix( 0.6, 0.3, curtain ), skOut ) );
  skGlass = level || use == 0.0 ? share * 0.4 : hole;
  skTone = mix( vec3( 1.0 ), wall / max( dot( wall, vec3( 0.2126, 0.7152, 0.0722 ) ), 0.02 ), 0.55 * curtain );
  diffuseColor.rgb = mix( wall * mix( 1.0, 0.8, curtain ), mix( vec3( 0.035, 0.04, 0.045 ), wall * 0.32, curtain ), hole );
  // blinds, tenants and weather: storeys differ a little, more so in glass
  vec2 zone = floor( vec2( cell.x / 9.0, cell.y / 7.0 ) ); float spread = 1.0 - smoothstep( 0.25, 1.0, max( px.x / 9.0, px.y / 7.0 ) );
  if ( ! mast ) diffuseColor.rgb *= 1.0 + ( skHash( zone + vSkLife.w * 255.0 ) - 0.5 ) * spread * mix( 0.12, 0.3, curtain );

  if ( skNight.x > 0.0 ) {
    if ( use > 0.5 && ! level ) {
      bool office = use > 1.5 && use < 2.5;
      float lit = vSkLife.z * ( office ? skNight.y : use < 1.5 ? skNight.z : skNight.w ) * skNight.x;
      vec2 off = floor( vec2( vSkLife.w * 255.0 * 37.0, vSkLife.w * 255.0 * 59.0 ) );
      vec2 one = floor( cell ), pick = mix( cell, one + 0.5, sees ) + off;
      vec4 v = textureGrad( skWindows, pick / ${f(WINDOWS.px)}, gx / ${f(WINDOWS.px)}, gy / ${f(WINDOWS.px)} );
      vec2 two = office ? v.rg : v.ba, k = office ? vec2( ${WINDOWS.office.map(f).join(', ')} ) : vec2( ${WINDOWS.home.map(f).join(', ')} );
      float on = lit <= k.x ? two.x * lit / k.x : lit <= k.y ? mix( two.x, two.y, ( lit - k.x ) / ( k.y - k.x ) ) : mix( two.y, 0.8, ( lit - k.y ) / ( 1.0 - k.y ) );
      float tint = mix( vSkLife.w, skHash( one + off ), 0.35 * sees.x * sees.y );
      vec3 warm = office ? mix( vec3( 1.0, 0.76, 0.46 ), vec3( 0.72, 0.9, 1.0 ), smoothstep( 0.3, 0.9, tint ) ) : mix( vec3( 1.0, 0.62, 0.3 ), vec3( 1.0, 0.88, 0.7 ), tint );
      // the lit ceilings in the upper half of a pane (skyline-math.js litPane)
      vec2 pane = vec2( w * ${f(LIT_PANE.wide)}, min( h, ${f(LIT_PANE.tall)} ) );
      vec2 up = clamp( ( 0.5 * pane - abs( fract( cell ) - vec2( 0.5, ${f(0.5 + LIT_PANE.lift)} ) ) ) / soft + 0.5, 0.0, 1.0 );
      up = mix( pane, up, sees );
      skLamps += warm * on * up.x * up.y * ( office ? 2.1 : 1.9 );
    }
    // floodlight on a crown, brightest at its foot where the lamps stand; the streets' light on the lowest floors, and none on a roof that is level or not steep: the lamps stand under it. Close by it is weak and low, as no wall of the town beside them has it (UNVERIFIED, by eye)
    skLamps += vSkGlow.rgb * vSkGlow.rgb * vSkGlow.a * mix( wall + 0.35, vec3( 0.9 ), curtain ) * ( 1.0 - 0.6 * hole * ( 1.0 - curtain ) ) * 1.15 * skNight.x;
    if ( ! mast && ! level ) skLamps += vec3( 1.0, 0.7, 0.42 ) * ( 0.08 + 0.5 * wall ) * mix( 0.13, 0.8, skOut ) * exp( - max( skHigh, 0.0 ) / mix( 6.0, 16.0, skOut ) ) * skNight.x;
    skLamps *= mix( 0.6, 1.0, smoothstep( 0.0, 200.0, skHigh ) ) * skGather;
  }
}`;
// a row stands upright, but its crowns are round: the lit tops of the clumps look up to the sky (and hold the snow)
export const NORMAL = `
if ( skLeaf > 0.0 ) {
  normal = normalize( mix( normal, ( viewMatrix * vec4( 0.0, 1.0, 0.0, 0.0 ) ).xyz, skLeaf * mix( 0.2, 0.6, vSkThin.y ) ) );
  nonPerturbedNormal = normal;
}`;
export const ROUGHNESS = `
roughnessFactor = mix( 0.92, 0.16, smoothstep( 0.3, 0.8, skGlass ) );`;
export const LIGHTS = `
#ifdef STANDARD
  // glass sends back about a tenth of the sky in front of it, tinted as the tower is: at noon, with the sun behind them,
  // the glass towers stand as dark against the sky as the stone ones (photographs of 2017-11-09 and 2022-02-11)
  material.specularColor = mix( vec3( 0.03 ), 0.11 * skTone, skGlass );
#endif`;
export const LIGHTS_END = `
#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
  reflectedLight.indirectSpecular *= mix( 1.0, 0.8 * wxGround.z, skGlass ); // three.js dims the sky light for walls (environmentIntensity): a mirror takes it whole
#endif
reflectedLight.directDiffuse *= mix( 1.0, ${f(SUNLIT)}, skOut );
reflectedLight.directSpecular *= 0.0; // a sun mirrored in glass is worked out below: its disc, seen in panes that are not quite in line
if ( skGlass > 0.0 && skMirror.r + skMirror.g > 0.0 ) {
  vec3 n = ( vec4( geometryNormal, 0.0 ) * viewMatrix ).xyz, way = normalize( cameraPosition - vSkAt );
  vec2 part = floor( vec2( vSkAt.y / 24.0, dot( vSkAt.xz, vec2( 0.031, 0.027 ) ) ) );
  n = normalize( n + ( vec3( skHash( part + vSkLife.w * 91.0 ), skHash( part.yx + vSkLife.w * 57.0 ), skHash( part + vSkLife.w * 33.0 ) ) - 0.5 ) * vec3( 0.05, 0.03, 0.05 ) ); // skyline-math.js mirrored
  vec3 off = n - normalize( skSun + way ); float far2 = dot( off, off ); // the disc, and the bright sky round a low sun (aureole)
  reflectedLight.directSpecular += skMirror * skGlass * ( exp( - far2 / ${f(MIRROR * MIRROR)} ) + ${f(AUREOLE.share)} * ( 1.0 - smoothstep( ${AUREOLE.up.map(f).join(', ')}, skSun.y ) ) * exp( - far2 / ${f(AUREOLE.wide ** 2)} ) );
}`;

/** The haze over the towers: they take three's fog chunk (look.js) as every surface does, with two changes, then their lamps. */
export const HAZE_CUT = /\s*\*\s*\( 1\.0 - smoothstep\( [\d.]+, [\d.]+, fogDist \) \)/;
export const HAZE_AT = 'vec3 fogW = ', TINT_AT = 'vec3 fogTint = ';
/**
 * `fog`: look.js's fog chunk. The far haze's end (haze-math.js HAZE_END hides the edge of the far ground) is left out:
 * it would thin Lower Manhattan and not Midtown. The height sets the power (skyline-math.js airPower), and where the
 * weather hides them they go into the sky (melt). Throws when the chunk no longer holds the places.
 */
export function towerFog(fog) {
  if (!HAZE_CUT.test(fog) || !fog.includes(HAZE_AT) || !fog.includes(TINT_AT)) throw new Error('skyline: the haze chunk changed');
  return fog.replace(HAZE_CUT, '')
    .replace(HAZE_AT, `float skClear = fogT.r; fogT = pow( fogT, vec3( mix( 1.0, mix( ${f(AIR.foot)}, ${f(AIR.top)}, smoothstep( 0.0, ${f(AIR.rise)}, skHigh ) ), skOut ) ) );\n    ${HAZE_AT}`)
    .replace(TINT_AT, `gl_FragColor.a *= smoothstep( 0.0, ${f(MELT)}, min( skClear, fogT.r ) );\n    ${TINT_AT}`);
}
// the lamps are light: they add to what the haze shows, in linear light. Where three has already mapped the colour for
// the screen (every level but High) it is taken back, added to and mapped again
export const LAMP_PARS = `
#ifdef TONE_MAPPING${glslScreen('skShow', 'skBack', 'toneMappingExposure')}
#endif`;
export const LAMPS_ON = `
if ( skNight.x > 0.0 ) {
  vec3 skL = skLamps * skThrough( vSkAt );
  #ifdef TONE_MAPPING
    gl_FragColor.rgb = skShow( skBack( gl_FragColor.rgb ) + skL );
  #else
    gl_FragColor.rgb += skL;
  #endif
}`;

// ---- lamps ----
export const LAMP_VERTEX = `
attribute vec4 _lamp;
uniform vec4 skNight; uniform float skClock, skDot;
uniform vec4 hazeShape; uniform vec4 wxGround;
varying vec3 vSkLamp;${WOOD}
#include <common>
{layer}
${THROUGH}
${GROUNDED}
void main() {
  vec3 at = ( modelMatrix * vec4( position, 1.0 ) ).xyz;
  float d = distance( at, cameraPosition ), code = _lamp.a * 255.0;
  bool red = code > 127.5;
  float k = red ? 0.35 + 0.65 * pow( cos( ( skClock / 2.5 + ( code - 128.0 ) / 128.0 ) * 3.14159265 ), 2.0 ) : code / 127.0;
  if ( ! red ) { // the plain's lamps burn among trees (skyline-math.js pastCrowns)
    float open = mix( ${f(LEAVES.low)} + ${f(LEAVES.bare)} * max( wxGround.w, wxWoods[ ${SORTS.length * 2} ].a ), 1.0, smoothstep( ${LEAVES.down.map(f).join(', ')}, ( cameraPosition.y - at.y ) / d ) );
    k = pow( k, 1.0 / mix( open, 1.0, smoothstep( ${OUT.map(f).join(', ')}, length( at.xz ) ) ) );
  }
  float near = clamp( sqrt( 12000.0 / d ), 0.75, 1.3 ) * clamp( sqrt( ${f(LAMP.near)} / d ), 1.0, 2.0 ); // skyline-math.js lampSize
  float zoom = projectionMatrix[ 1 ][ 1 ], one = clamp( zoom / ${f(LAMP.one)}, ${f(LAMP.least)}, 1.0 ); // a wide view puts more lamps in a pixel
  float many = pow( clamp( zoom / ${f(LAMP.all)}, ${f(LAMP.none)}, 1.0 ), ${f(LAMP.power)} );
  float glare = clamp( sqrt( zoom / 12.0 ), 1.0, 1.6 ); // through a long lens a lamp has a size
  vec3 colour = _lamp.rgb * _lamp.rgb;
  // skyline-math.js redGain (in a wide view only the highest towers' lights show) and lampGain
  vSkLamp = colour * k * skNight.x * skGrounded( at ) * skThrough( at ) * ( red ? 1.5 * one * pow( colour.r, 2.6 / one - 2.6 )
    : 1.15 * ( mix( 1.0, one, smoothstep( ${LAMP.close.map(f).join(', ')}, d ) ) + ( many - one ) * smoothstep( ${LAMP.crowd.map(f).join(', ')}, d ) ) );
  gl_Position = projectionMatrix * viewMatrix * vec4( at, 1.0 );
  // the depth buffer has steps of 170 m far out and the far ground is coarse: a lamp there is tested as if it stood
  // nearer, or the ground would eat it. The file holds only lamps that no ridge hides (tools/skyline/lights.py in_sight)
  vec4 fore = projectionMatrix * viewMatrix * vec4( mix( at, cameraPosition, mix( 0.01, 0.07, smoothstep( 1000.0, 5000.0, d ) ) ), 1.0 );
  gl_Position.z = fore.z / fore.w * gl_Position.w;
  gl_PointSize = ( red ? 2.6 * clamp( sqrt( 8000.0 / d ), 1.0, 1.7 ) : near * ( 1.7 + 1.2 * k * glare * glare ) * glare ) * skDot;
  if ( dot( vSkLamp, vec3( 1.0 ) ) < 0.004 ) gl_Position = vec4( 0.0, 0.0, 2.0, 1.0 ); // nothing to draw in thick weather
}`;
export const LAMP_FRAGMENT = `
varying vec3 vSkLamp;
void main() {
  float r = length( gl_PointCoord - 0.5 ) * 2.0;
  gl_FragColor = vec4( vSkLamp * ( 1.0 - smoothstep( 0.35, 1.0, r ) ), 1.0 );
  #include <colorspace_fragment>
}`;

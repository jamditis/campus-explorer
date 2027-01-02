// What ties a walking body to the ground, in every Standard material: the shadow that the lamps throw of it, and the dark patch under its feet.
// Analytic: a trunk and two legs as capsules, two soles, no map and no light. The idea is that of Unreal's capsule shadows
// (dev.epicgames.com, "Capsule shadows overview") and of Inigo Quilez's sphere occlusion (iquilezles.org/articles/sphereao).
// The programs of a view without a walking body leave it out (extras.js). Strings only: no three import. look.js joins them into three's chunks once. UNVERIFIED looks, set by eye.

import { WALKER_NEAR } from './extras.js';

/** What the uniform `footing` holds, by place (THREE.Vector4 each). */
export const FOOTING = { hips: 0, head: 1, heelL: 2, toeL: 3, heelR: 4, toeR: 5, lamp: 6, sun: 7, size: 8 };
const at = name => `footing[ ${FOOTING[name]} ]`;
const REACH = 6; // m round the body

const PARS = `#if defined( STANDARD ) && ${WALKER_NEAR}
uniform vec4 footing[ ${FOOTING.size} ]; // hips (w: 1 when a body stands there), head (w: the trunk's half width), heel and toe of each foot at the sole (w of the left heel: how far the patch takes direct light; of the left toe: the height of the floor), to the lamps' light and to the sun (w: how dark)
#ifndef WALKER
// how near p is to the body: 1, and 0 at the reach of its shadows and on the floor below
float footingNear( vec3 p ) {
  vec3 d = p - ${at('hips')}.xyz;
  return ${at('hips')}.w * ( 1.0 - smoothstep( ${(REACH - 2).toFixed(1)}, ${REACH.toFixed(1)}, length( d.xz ) ) ) * ( 1.0 - smoothstep( 1.4, 2.2, ${at('toeL')}.w - p.y ) );
}
// the share of the light from \`to\` that the capsule from a to b, r wide to each side, keeps from p: softer, the farther off it is
float footingStops( vec3 p, vec3 to, vec3 a, vec3 b, float r ) {
  vec3 ab = b - a, ap = p - a;
  float along = dot( ab, to ), up = dot( ap, to );
  float s = clamp( ( dot( ap, ab ) - up * along ) / max( dot( ab, ab ) - along * along, 1e-4 ), 0.0, 1.0 ), t = max( s * along - up, 0.0 ), soft = 0.03 + 0.09 * t;
  return 1.0 - smoothstep( r - soft, r + soft, length( ap + to * t - ab * s ) );
}
float footingShade( vec3 p, vec3 to ) {
  vec3 hips = ${at('hips')}.xyz; float r = ${at('head')}.w;
  return max( footingStops( p, to, hips, ${at('head')}.xyz, r ), max( footingStops( p, to, hips, ${at('heelL')}.xyz, 0.45 * r ), footingStops( p, to, hips, ${at('heelR')}.xyz, 0.45 * r ) ) );
}
// the light that a sole keeps off: dark where it stands, wide and weak when it is lifted, none on a step or a table over it (grass blades a little)
float footingSole( vec3 p, vec3 a, vec3 b ) {
  vec2 ab = b.xz - a.xz, ap = p.xz - a.xz; float s = clamp( dot( ap, ab ) / max( dot( ab, ab ), 1e-4 ), 0.0, 1.0 );
  vec2 d = ap - ab * s; float h = mix( a.y, b.y, s ) - p.y, wide = 0.012 + 0.3 * h * h;
  return 0.8 * smoothstep( - 0.15, - 0.03, h ) * exp( - dot( d, d ) / wide ) / ( 1.0 + 2.0 * h * h );
}
#endif
#endif
`;
/** In the lamps' light (lamp-glsl.js), at the point \`lampP\`: the share of \`e\` that is left. */
export const LAMP_SHADE = `
#if ! defined( WALKER ) && ${WALKER_NEAR}
      float footK = footingNear( lampP );
      if ( footK > 0.0 ) e *= 1.0 - footK * ${at('lamp')}.w * footingShade( lampP, ${at('lamp')}.xyz );
#endif`;
const PATCH = `
#if defined( STANDARD ) && ! defined( WALKER ) && ${WALKER_NEAR}
if ( ${at('hips')}.w > 0.0 ) {
  vec3 footP = cameraPosition - ( vec4( vViewPosition, 0.0 ) * viewMatrix ).xyz;
  float footK = footingNear( footP );
  if ( footK > 0.0 ) {
    // a ball between the soles and the hips, over level ground
    vec3 footUp = vec3( ${at('hips')}.x, mix( min( ${at('heelL')}.y, ${at('heelR')}.y ), ${at('hips')}.y, 0.65 ), ${at('hips')}.z ) - footP;
    float ball = 5.0 * ${at('head')}.w * ${at('head')}.w * max( footUp.y, 0.0 ) / max( dot( footUp, footUp ) * length( footUp ), 1e-3 ), body = ball / ( 1.0 + ball );
    float open = ( 1.0 - body ) * ( 1.0 - footingSole( footP, ${at('heelL')}.xyz, ${at('toeL')}.xyz ) ) * ( 1.0 - footingSole( footP, ${at('heelR')}.xyz, ${at('toeR')}.xyz ) );
    open = mix( 1.0, open, footK * smoothstep( 0.3, 0.7, ( vec4( normal, 0.0 ) * viewMatrix ).y ) ); // on what one stands on, not on walls
    float direct = mix( 1.0, open, ${at('heelL')}.w );
    if ( ${at('sun')}.w > 0.0 ) direct *= 1.0 - footK * ${at('sun')}.w * footingShade( footP, ${at('sun')}.xyz );
    reflectedLight.indirectDiffuse *= open; reflectedLight.indirectSpecular *= open;
    reflectedLight.directDiffuse *= direct; reflectedLight.directSpecular *= direct;
  }
}
#endif
`;

/** Join the chunks (look.js, once, before anything compiles; the lamps' light takes LAMP_SHADE itself). */
export function joinFooting(chunk) {
  chunk.lights_physical_pars_fragment = PARS + chunk.lights_physical_pars_fragment;
  chunk.aomap_fragment += PATCH; // after all light, a room's own too
}

// The light of the campus lamps in every Standard material: one more light, read from the map that lamp-math.js paints.
// Strings only: no three import. look.js joins them into three's chunks once; the programs of a day leave the block out (extras.js).
// UNVERIFIED looks, set by calculation and by eye.

import { LAMP_SHADE } from './footing-glsl.js';
import { LAMPS_LIT } from './extras.js';

const PARS = n => `#ifdef STANDARD
#define WET_LAMPS ${n}
#if ${LAMPS_LIT}
uniform vec4 lampBox; // the map: middle x and z, 1 / size (1/m), strength (0 by day)
uniform vec3 lampRgb;
uniform highp sampler2D lampMap[ 1 ]; // to the lamp x and z (m), its height (m), the light on level ground: the lamps in the lower half, the shop windows (shine-math.js) in the upper
#endif
#if WET_LAMPS > 0
uniform vec4 wetLamps[ 2 * WET_LAMPS ]; // the lights that wet ground mirrors, two each: where it hangs and candela (0: no more of them), and its colour
#endif
#endif
`;
const WET_SHOP = '3.0'; // how much more of a shop's light wet ground mirrors than its map holds, which is set for dry stone
const BACK = '0.25'; // the share of the lamps' light that pavement and lawn throw back
const LIGHT = `
#if defined( STANDARD ) && defined( RE_Direct ) && ${LAMPS_LIT}
#ifndef LAMP_FACE // the way a face looks without its relief: a drawn surface (look.js) names it. Leaves and crowns bend their normal on purpose, and keep it
#define LAMP_FACE geometryNormal
#endif
if ( lampBox.w > 0.0 ) {
  #if defined( WALKER ) && NUM_HEMI_LIGHTS > 0 // after dark the sky draws the edge of a body that looks up, so it stands out from what is behind it
  float rim = 1.0 - saturate( dot( geometryNormal, geometryViewDir ) );
  reflectedLight.indirectSpecular += hemisphereLights[ 0 ].skyColor * min( lampBox.w, 1.0 ) * 0.5 * rim * rim * rim * saturate( 0.6 + 0.6 * dot( geometryNormal, viewMatrix[ 1 ].xyz ) );
  #endif
  vec3 lampP = cameraPosition - ( vec4( vViewPosition, 0.0 ) * viewMatrix ).xyz;
  vec2 lampUv = ( lampP.xz - lampBox.xy ) * lampBox.z;
  float lampEdge = max( abs( lampUv.x ), abs( lampUv.y ) );
  if ( lampEdge < 0.5 ) {
    vec4 l = texture2D( lampMap[ 0 ], vec2( 0.5, 0.25 ) + lampUv * vec2( 1.0, 0.5 ) ), shop = texture2D( lampMap[ 0 ], vec2( 0.5, 0.75 ) + lampUv * vec2( 1.0, 0.5 ) );
    float shopUp = shop.z - lampP.y; // the ceiling of a shop keeps its light off what is over the glass, and off a street on another level
    shop.w *= lampBox.w * ( 1.0 - smoothstep( 0.44, 0.5, lampEdge ) ) * smoothstep( - 1.5, 0.0, shopUp ) * ( 1.0 - smoothstep( 4.0, 8.0, shopUp ) );
    if ( shop.w > 0.002 ) {
      vec3 to = normalize( vec3( shop.x, max( shopUp, 0.3 ), shop.y ) );
      reflectedLight.directDiffuse += lampRgb * shop.w / ( ( 1.0 + 0.8 * shop.w * wxGround.y ) * max( to.y, 0.35 ) ) * saturate( dot( geometryNormal, ( viewMatrix * vec4( to, 0.0 ) ).xyz ) ) * BRDF_Lambert( material.diffuseColor );
      #ifdef WX_GROUND
      if ( wxGloss > 0.0 ) { // wet ground mirrors the window too: a wide pane, so a soft patch, and as rough as the rain makes it
        PhysicalMaterial wetFilm = material; wetFilm.roughness = max( material.roughness, 0.42 );
        vec3 shopTo = ( viewMatrix * vec4( normalize( vec3( shop.x, max( shopUp, 0.3 ), shop.y ) ), 0.0 ) ).xyz;
        reflectedLight.directSpecular += lampRgb * ( ${WET_SHOP} * shop.w * wxGloss * saturate( dot( nonPerturbedNormal, shopTo ) ) ) * BRDF_GGX( shopTo, geometryViewDir, nonPerturbedNormal, wetFilm );
      }
      #endif
    }
    float e = l.w * lampBox.w * ( 1.0 - smoothstep( 0.44, 0.5, lampEdge ) ), up = l.z - lampP.y; // how far the lamp hangs over this point
    e /= 1.0 + 0.8 * e * wxGround.y; // snow throws all light back: a camera closes for it, and the grain of the snow stays. Here, on what level ground gets, and not further down, where the lamp's angle is in it
    if ( e > 0.002 && up < 18.0 ) {
      float faceUp = dot( LAMP_FACE, viewMatrix[ 1 ].xyz ); // 1 the ground, 0 a wall, -1 a ceiling
      // never from lower than 30 degrees: a mast stands low in the map, and light from so low lays a white glaze on grass seen from the ground.
      // A ceiling takes the true way, or its light ends in a hard line at the height of the lamp
      vec3 to = normalize( vec3( l.x, up > 0.0 ? max( up, 0.6 * length( l.xy ) * saturate( 1.0 + 2.0 * faceUp ) ) : up, l.y ) );
      e *= 1.0 - smoothstep( 9.0, 18.0, up ); // a road below the terrace that the lamp stands on
      float back = ${BACK} * e / ( 1.0 + max( - up, 0.0 ) * max( - up, 0.0 ) / 25.0 );
      #ifndef WALKER // a body before the eye gets what the ground does, or it shines beside the ground it stands on
      e /= max( abs( to.y ), 0.35 ); // the map holds what level ground gets: what faces the lamp gets more
      #endif
      e /= 1.0 + max( - up, 0.0 ) * max( - up, 0.0 ) / 25.0; // crowns and upper floors, over the lamp${LAMP_SHADE}
      #ifdef WALKER // the visitor mostly sees the side away from the lamp: it gets what the lit ground throws back, most of it from below
      reflectedLight.indirectDiffuse += lampRgb * e * ( 0.8 - 0.4 * dot( geometryNormal, viewMatrix[ 1 ].xyz ) ) * BRDF_Lambert( material.diffuseColor );
      #else // what the lit ground throws back: all of it to the underside of a roof, half to a wall, none to the ground
      reflectedLight.indirectDiffuse += lampRgb * back * ( 0.5 - 0.5 * faceUp ) * BRDF_Lambert( material.diffuseColor );
      #endif
      directLight.direction = normalize( ( viewMatrix * vec4( to, 0.0 ) ).xyz );
      // light that only grazes a face made rock of its grain, and lit the bumps of faces turned away: there the face counts, not its relief
      vec3 lampN = normalize( mix( LAMP_FACE, geometryNormal, smoothstep( 0.0, 0.6, dot( LAMP_FACE, directLight.direction ) ) ) );
      directLight.color = lampRgb * e;
      directLight.visible = true;
      RE_Direct( directLight, geometryPosition, lampN, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
    }
  }
}
#endif
`;
const BEFORE = '#if defined( RE_IndirectDiffuse )'; // after the lights, before the sky's

/** Join the chunks (look.js, once, before anything compiles). `mirrored`: how many lights wet ground mirrors at most; 0 leaves that out. Returns the anchors that were not found. */
export function joinLamps(chunk, mirrored = 0) {
  if (!chunk.lights_fragment_begin.includes(BEFORE)) return [`lights_fragment_begin: ${BEFORE}`];
  chunk.lights_physical_pars_fragment = PARS(mirrored) + chunk.lights_physical_pars_fragment;
  chunk.lights_fragment_begin = chunk.lights_fragment_begin.replace(BEFORE, () => LIGHT + BEFORE);
  return [];
}

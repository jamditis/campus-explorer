// The round glow that a lamp has after dark (look.js throughWeather), as a share of the lamp's brightness on the screen. Pure.
// It falls from the middle to nothing and comes to its end flat, so no circle shows. In clear air nearly all of it lies close to the lamp;
// fog and rain fill it out to a soft ball. UNVERIFIED looks, set by eye.

const TIGHT = 12; // how closely the glow keeps to the lamp in clear air

/** The share at `q`, 0 in the middle and 1 at the edge. `halo`: how much the weather swells it (1 in clear air, 3.5 in thick fog). */
export const glowShare = (q, halo = 1) => { const u = Math.max(0, 1 - q * q); return u * u / (1 + TIGHT / halo ** 2 * q * q); };
/** The same in GLSL: `glowAt( place in the sprite, halo )`, colour and share. White in the middle and warm towards the edge. */
export const GLOW = `
vec4 glowAt( vec2 at, float halo ) {
  vec2 p = 2.0 * at - 1.0; float qq = dot( p, p ), u = max( 0.0, 1.0 - qq ), s = u * u / ( 1.0 + ${TIGHT.toFixed(1)} / ( halo * halo ) * qq );
  return vec4( mix( vec3( 1.0, 0.63, 0.3 ), vec3( 1.0, 0.9, 0.76 ), s ), s );
}`;

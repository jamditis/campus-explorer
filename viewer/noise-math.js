// Pure. The random number of a cell, for the value noise of the shaders (clouds, crowns of the far woods, roof clay, wet and snow).
// Value noise reads the number of one corner from the four cells that meet there. `fract(sin(dot(p, k)) * 43758.5)`, the usual one, is not safe for
// that: a compiler may work out dot(i + 1, k) as dot(i, k) + k, which rounds another way, the sine of a large number turns the last bit into
// another result, and the cells no longer fit: straight lines in the sky on a phone. Whole numbers have one result on every GPU.

/** GLSL: `float name(vec2 p)`, from 0 to 1, for a cell `p` (whole numbers, negative ones too). `cellDice` below gives the same numbers. */
export const cellDiceGLSL = name => `float ${name}( vec2 p ) {
  highp uvec2 q = uvec2( ivec2( p ) ) * uvec2( 1597334673u, 3812015801u );
  highp uint n = q.x ^ q.y; n = ( n ^ ( n >> 15 ) ) * 2246822519u; n = ( n ^ ( n >> 13 ) ) * 3266489917u;
  return float( n >> 8 ) / 16777216.0;
}`;
export function cellDice(x, y) {
  let n = Math.imul(x, 1597334673) ^ Math.imul(y, 3812015801);
  n = Math.imul(n ^ (n >>> 15), 2246822519); n = Math.imul(n ^ (n >>> 13), 3266489917);
  return (n >>> 8) / 16777216;
}

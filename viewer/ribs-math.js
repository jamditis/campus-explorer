// The "ribbed" texture, drawn in code: the Student Center's ribbed white precast. Vertical grooves 6 cm wide
// every 0.55 m, as in the model's original Blender material (a brick texture with 0.55 m bricks and 6 cm mortar,
// used as a bump), which the export could not carry. The groove is a soft V, darker at its bottom. RGB keeps
// the mid-grey mean (about sRGB 160; the groove bottom is 62) that look.js expects of every category texture; alpha
// is height (ribs high, grooves low), and `relief` the metres its whole range stands for (relief-math.js; grooves
// 25 mm deep, UNVERIFIED). The tile is two ribs wide and constant along v, so on a wall (look.js samples
// walls with v = world up) the grooves run vertically.
export const RIB = { size: 1.1, px: 256, pitch: 0.55, groove: 0.06, relief: 0.042 };

/** RGBA pixels of one tile, px x px, seamless (the tile holds a whole number of ribs). */
export function ribPixels({ size, px, pitch, groove } = RIB) {
  const ppm = px / size, p = pitch * ppm, g = groove * ppm;
  const out = new Uint8Array(px * px * 4);
  const row = new Uint8Array(px * 2);
  for (let x = 0; x < px; x++) {
    const f = ((x + 0.5) % p) / g;                       // 0..1 across the groove, > 1 on the rib face
    const depth = f < 1 ? 1 - Math.abs(2 * f - 1) : 0;   // V profile: 1 at the groove bottom
    row[2 * x] = Math.round(168 - 104 * depth);
    row[2 * x + 1] = Math.round(200 - 150 * depth);
  }
  for (let y = 0; y < px; y++) {
    for (let x = 0; x < px; x++) {
      const i = (y * px + x) * 4;
      out[i] = out[i + 1] = out[i + 2] = row[2 * x];
      out[i + 3] = row[2 * x + 1];
    }
  }
  return out;
}

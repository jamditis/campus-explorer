// The colour factor of a leaf card's material (tint_leaves.mjs), pure so that tests/leaf_tint.test.mjs runs it.
export const GREEN = [0.055, 0.105, 0.03]; // summer foliage, linear
const lum = c => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];

/**
 * The factor that brings the cards' mean opaque colour `avg` (linear) to the wanted one. `tint` is the colour the
 * export wrote for the material: a tree's or shrub's is only a hue, and most of the summer green stays in it (an
 * authored approximation of Blender's ramp); a scripted plant's (`SW_`, blender/scripted/plants.py) is the colour itself.
 */
export function leafFactor(name, tint, avg) {
  const hue = tint.map(c => c * lum(GREEN) / Math.max(1e-4, lum(tint)));
  const target = /^SW_/.test(name) ? tint : GREEN.map((g, i) => g * 0.65 + hue[i] * 0.35);
  return target.map((c, i) => Math.min(1, c / Math.max(0.01, avg[i])));
}

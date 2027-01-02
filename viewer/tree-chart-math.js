// A chart of the trees that the viewer draws, seen from above: how closely their crowns stand over each spot, where their leaves lie in
// autumn and winter, and how far all trees of the land there are drawn, so that the ground needs no painted crowns (ground-look.js canopy).
// Pure, no imports. trees.js gives the trees, of the campus or of the place that is shown.

/** Numbers along a side of the chart: of a computer, and of the light profile. */
export const CHART = { full: 1024, lite: 512 };
/** The wind carries leaves past the crown: times its radius, and metres; and how thick they lie by the trunk of a tree that stands alone. UNVERIFIED, by eye. */
const FALL = 1.45, DRIFT = 9, LONE = 0.42;
/** Metres round a drawn tree in which every tree is drawn, and over which that ends. The cells of the canopy map are 60 m wide. */
const KNOWN = 25, FADE = 35, CELL = 15, ROUND = 500;

/**
 * `trees`: [x, z, radius of the crown] of each, in viewer metres. `beside`: the trees of the land round them, which the chart holds as far as
 * `ROUND` metres from them; `all`: every one of those is drawn, and not a share. Gives `box` [x0, z0, width, depth], and `data`, two bytes a spot, rows from
 * z0 on: the crowns over it (255: as in a closed wood; a tree that stands alone has less than half), and how far its trees are all drawn.
 */
export function treeChart(trees, beside = null, size = CHART.full, all = true) {
  let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity; const pad = (beside ? ROUND : 0) + KNOWN + FADE + 2 * CELL;
  for (const [x, z] of trees) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); }
  if (x0 > x1) return null;
  x0 -= pad; z0 -= pad; const w = Math.max(x1 - x0, z1 - z0) + pad, step = w / size, lay = new Float32Array(size * size), cells = Math.ceil(w / CELL) + 1, near = new Uint8Array(cells * cells), rim = beside ? KNOWN + FADE + CELL : 0;
  const list = beside ? [...trees, ...beside] : trees;
  for (const [n, [x, z, r]] of list.entries()) {
    if (x < x0 + rim || z < z0 + rim || x > x0 + w - rim || z > z0 + w - rim) continue; // the chart ends before its picture does
    const reach = Math.max(r * FALL + DRIFT, 1.2 * step), high = LONE * Math.min(1, r / 4), cx = (x - x0) / step - 0.5, cz = (z - z0) / step - 0.5, k = reach / step;
    for (let j = Math.max(0, Math.ceil(cz - k)); j <= Math.min(size - 1, cz + k); j++) for (let i = Math.max(0, Math.ceil(cx - k)); i <= Math.min(size - 1, cx + k); i++) {
      const d = 1 - ((i - cx) ** 2 + (j - cz) ** 2) / (k * k); if (d > 0) lay[j * size + i] += high * d;
    }
    if (all || n < trees.length) near[Math.floor((z - z0) / CELL) * cells + Math.floor((x - x0) / CELL)] = 1;
  }
  // metres to the nearest cell with a tree, along the two ways and the slant ones
  const far = Float32Array.from(near, v => v ? 0 : 1e4), at = (i, j) => i < 0 || j < 0 || i >= cells || j >= cells ? 1e4 : far[j * cells + i], slant = CELL * Math.SQRT2;
  for (const [from, way] of [[0, 1], [cells - 1, -1]]) for (let b = 0, j = from; b < cells; b++, j += way) for (let a = 0, i = from; a < cells; a++, i += way) {
    far[j * cells + i] = Math.min(at(i, j), at(i - way, j) + CELL, at(i, j - way) + CELL, at(i - way, j - way) + slant, at(i + way, j - way) + slant);
  }
  const known = far.map(d => 255 * Math.min(1, Math.max(0, (KNOWN + FADE - d) / FADE))), data = new Uint8Array(2 * size * size);
  for (let j = 0, o = 0; j < size; j++) {
    const v = Math.max(0, (j + 0.5) * step / CELL - 0.5), jv = Math.floor(v), fv = v - jv, a = jv * cells, b = Math.min(cells - 1, jv + 1) * cells;
    for (let i = 0; i < size; i++, o++) {
      const u = Math.max(0, (i + 0.5) * step / CELL - 0.5), iu = Math.floor(u), fu = u - iu, next = Math.min(cells - 1, iu + 1);
      data[2 * o] = Math.min(255, 255 * lay[o]);
      data[2 * o + 1] = (known[a + iu] * (1 - fu) + known[a + next] * fu) * (1 - fv) + (known[b + iu] * (1 - fu) + known[b + next] * fu) * fv;
    }
  }
  return { size, box: [x0, z0, w, w], data };
}

// What can be seen from a point: triangles drawn into a depth buffer on the six faces of a cube (start_cut.mjs). Pure.
// An item is { pos, ix, clear }: world positions (xyz, metres, y up), triangle indices, and whether it hides nothing.

const NEAR = 0.1; // metres
const SIZE = 1024; // pixels across 90 degrees, about a phone's
// forward and right of the six faces of a cube
const FACES = [[[1, 0, 0], [0, 0, 1]], [[-1, 0, 0], [0, 0, -1]], [[0, 0, 1], [-1, 0, 0]], [[0, 0, -1], [1, 0, 0]], [[0, 1, 0], [1, 0, 0]], [[0, -1, 0], [1, 0, 0]]];

/** Heights of the surfaces over (x, z), highest first. `items`: { pos (world xyz), ix }. */
export function surfaces(items, x, z) {
  const out = [];
  for (const { pos: p, ix } of items) for (let t = 0; t < ix.length; t += 3) {
    const a = ix[t] * 3, b = ix[t + 1] * 3, c = ix[t + 2] * 3;
    const d = (p[b + 2] - p[c + 2]) * (p[a] - p[c]) + (p[c] - p[b]) * (p[a + 2] - p[c + 2]);
    if (Math.abs(d) < 1e-9) continue;
    const u = ((p[b + 2] - p[c + 2]) * (x - p[c]) + (p[c] - p[b]) * (z - p[c + 2])) / d;
    const v = ((p[c + 2] - p[a + 2]) * (x - p[c]) + (p[a] - p[c]) * (z - p[c + 2])) / d;
    if (u >= 0 && v >= 0 && u + v <= 1) out.push(u * p[a + 1] + v * p[b + 1] + (1 - u - v) * p[c + 1]);
  }
  return out.sort((a, b) => b - a);
}

/** Pixels each item covers of the view all round from `eye`, `size` across each of the six faces. `clear` items hide nothing. */
export function pixels(items, eye, size = SIZE) {
  const n = new Float64Array(items.length), half = size / 2;
  const depth = new Float32Array(size * size), owner = new Int32Array(size * size); // depth: 1 / distance ahead
  for (const [f, r] of FACES) {
    const up = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
    depth.fill(0); owner.fill(-1);
    const draw = (k, solid) => {
      const { pos, ix } = items[k], view = new Float32Array(pos.length);
      for (let i = 0; i < pos.length; i += 3) {
        const x = pos[i] - eye[0], y = pos[i + 1] - eye[1], z = pos[i + 2] - eye[2];
        view[i] = x * r[0] + y * r[1] + z * r[2]; view[i + 1] = x * up[0] + y * up[1] + z * up[2]; view[i + 2] = x * f[0] + y * f[1] + z * f[2];
      }
      const fill = ([ax, ay, aw], [bx, by, bw], [cx, cy, cw]) => {
        const x0 = Math.max(0, Math.ceil(Math.min(ax, bx, cx) - 0.5)), x1 = Math.min(size - 1, Math.floor(Math.max(ax, bx, cx) - 0.5));
        const y0 = Math.max(0, Math.ceil(Math.min(ay, by, cy) - 0.5)), y1 = Math.min(size - 1, Math.floor(Math.max(ay, by, cy) - 0.5));
        const d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy);
        if (x1 < x0 || y1 < y0 || Math.abs(d) < 1e-12) return;
        for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
          const u = ((by - cy) * (x + 0.5 - cx) + (cx - bx) * (y + 0.5 - cy)) / d, v = ((cy - ay) * (x + 0.5 - cx) + (ax - cx) * (y + 0.5 - cy)) / d;
          if (u < 0 || v < 0 || u + v > 1) continue;
          const w = u * aw + v * bw + (1 - u - v) * cw, o = y * size + x;
          if (w <= depth[o]) continue;
          if (solid) { depth[o] = w; owner[o] = k; } else if (owner[o] !== k) { owner[o] = k; n[k]++; }
        }
      };
      for (let t = 0; t < ix.length; t += 3) {
        let poly = [0, 1, 2].map(j => { const i = ix[t + j] * 3; return [view[i], view[i + 1], view[i + 2]]; });
        const ahead = poly.filter(p => p[2] > NEAR).length;
        if (!ahead) continue;
        if (ahead < 3) poly = poly.flatMap((a, i) => {
          const b = poly[(i + 1) % 3], out = a[2] > NEAR ? [a] : [];
          if ((a[2] > NEAR) !== (b[2] > NEAR)) { const s = (NEAR - a[2]) / (b[2] - a[2]); out.push([a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, NEAR]); }
          return out;
        });
        const at = poly.map(p => [half + half * p[0] / p[2], half + half * p[1] / p[2], 1 / p[2]]);
        for (let i = 1; i + 1 < at.length; i++) fill(at[0], at[i], at[i + 1]);
      }
    };
    items.forEach((it, k) => { if (!it.clear) draw(k, true); });
    for (const k of owner) if (k >= 0) n[k]++;
    items.forEach((it, k) => { if (it.clear) draw(k, false); });
  }
  return n;
}

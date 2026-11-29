// Which lamp posts light the ground after dark. Pure: no imports, no DOM.
// The viewer has a few real lights for the lamps (look.js), so they go to the lamps nearest the view.

/**
 * The `n` lamps nearest a point, each with a weight from 0 to 1 for its light. A lamp's weight falls to 0 as it
 * nears the next lamp left out (so a light that moves to another lamp fades out first instead of popping) and as
 * it nears `reach` metres.
 * @param {ArrayLike<number>} xyz lamp positions, x, y, z, ...
 * @returns {{ i: number, w: number }[]} lamp index (position / 3) and weight, nearest first
 */
export function nearestLamps(xyz, x, y, z, n, reach = 60, fade = 8) {
  const near = [];
  for (let i = 0; i < xyz.length / 3; i++) {
    const d = Math.hypot(xyz[3 * i] - x, xyz[3 * i + 1] - y, xyz[3 * i + 2] - z);
    if (d >= reach || (near.length > n && d >= near[n].d)) continue;
    let k = near.length; near.push(null);
    while (k > 0 && near[k - 1].d > d) { near[k] = near[k - 1]; k--; }
    near[k] = { i, d };
    if (near.length > n + 1) near.pop();
  }
  const next = near.length > n ? near[n].d : reach;
  return near.slice(0, n).map(({ i, d }) => ({ i, w: Math.min(1, (next - d) / fade, (reach - d) / fade) }));
}

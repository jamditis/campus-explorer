// The mark of a building with a room on the minimap (hud.js): a thin cream outline and a warm light inside it, like
// a lit window. Shape and lightness carry it. How it looks is in this file only.

/** From this many CSS pixels across a building has the whole mark; a smaller one has a thinner line and a smaller light. */
const WHOLE = 14;

/** The sizes of the mark for a building `across` CSS pixels wide on the map, in CSS pixels (pure). */
export function markSizes(across) {
  const f = Math.min(1, Math.max(0, across / WHOLE));
  return { line: 0.7 + 0.5 * f, light: 1.4 + 1.6 * f, alpha: 0.6 + 0.4 * f };
}

/** The rooms of `rooms` whose building shows on a map from `e` ({ x0, z0 }) that is `span` metres wide (pure). */
export function marksOn(rooms, e, span) {
  return rooms.filter(({ outline }) => outline?.length > 2
    && outline.some(([x, z]) => x > e.x0 && x < e.x0 + span && z > e.z0 && z < e.z0 + span));
}

/** Draw them: `k` canvas pixels a metre, `px` canvas pixels a CSS pixel. */
export function drawMarks(ctx, rooms, e, span, k, px) {
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.lineJoin = 'round';
  for (const { outline, ring } of marksOn(rooms, e, span)) {
    const xs = outline.map(p => p[0]), { line, light, alpha } = markSizes((Math.max(...xs) - Math.min(...xs)) * k / px);
    ctx.globalAlpha = alpha; ctx.beginPath();
    outline.forEach(([x, z], i) => ctx[i ? 'lineTo' : 'moveTo']((x - e.x0) * k, (z - e.z0) * k)); ctx.closePath();
    ctx.strokeStyle = 'rgba(40,36,28,.45)'; ctx.lineWidth = 2 * line * px; ctx.stroke();
    ctx.strokeStyle = '#fbf1d8'; ctx.lineWidth = line * px; ctx.stroke();
    const [x, z] = [0, 1].map(i => ring.reduce((sum, p) => sum + p[i], 0) / ring.length), cx = (x - e.x0) * k, cy = (z - e.z0) * k, r = light * px;
    const glow = ctx.createRadialGradient(cx, cy, r * 0.5, cx, cy, r * 1.9);
    glow.addColorStop(0, 'rgba(255,208,70,.55)'); glow.addColorStop(1, 'rgba(255,208,70,0)');
    ctx.fillStyle = glow; ctx.beginPath(); ctx.arc(cx, cy, r * 1.9, 0, 7); ctx.fill();
    ctx.fillStyle = '#ffe14d'; ctx.beginPath(); ctx.arc(cx, cy, r * 0.62, 0, 7); ctx.fill();
  }
  ctx.restore();
}

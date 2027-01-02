// Pure. The warm patch on the small map (viewer/card-patch.js, map-draw.js): round which place it lies, when a walker gets it, and how it breathes.

/** Metres from the middle of a patch at which a walker gets it, and at which it goes again. */
export const COMES = 40, GOES = 50;
/** Metres: the patch's radius, and how far its middle lies from the thing in it, at least and at most. So the thing is always in the patch and never its middle. */
export const WIDE = 18, OFF = [3, 8];

/** A number from 0 to 1 that always belongs to `text` (FNV-1a, with its bits mixed once more). */
function share(text) {
  let h = 0x811c9dc5; for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 0x01000193);
  h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d); h ^= h >>> 13; return (h >>> 0) / 2 ** 32;
}
/** The patch of the thing `id` at { x, z }: the same for each visitor and each visit, so loading the page again does not narrow it down. */
export function patchOf(id, { x, z }) {
  const turn = share(`${id} turn`) * 2 * Math.PI, far = OFF[0] + share(`${id} far`) * (OFF[1] - OFF[0]);
  return { id, x: x + Math.cos(turn) * far, z: z + Math.sin(turn) * far, r: WIDE };
}
/** Which of `patches` a walker at `p` gets: the nearest. `now`, the one they have, stays until GOES. */
export function patchAt(patches, p, now = null) {
  const away = o => Math.hypot(o.x - p.x, o.z - p.z); let best = null, d = Infinity;
  for (const o of patches) { const a = away(o) - (o.id === now?.id ? GOES - COMES : 0); if (a <= COMES && a < d) { best = o; d = a; } }
  return best;
}

const BREATH = 3.2, BREATHS = 3, LOW = 0.35, REST = 0.8; // seconds of a breath, how many, and how strong the patch is at its weakest and after them (0 to 1)
/** How strong a patch is `t` seconds after it came (0 to 1). It breathes BREATHS times, then it stands still; with `calm` it does so at once. */
export function glowAt(t, calm = false) {
  if (calm || !breathes(t)) return REST;
  const low = t < BREATH / 2 ? 0 : LOW, high = t > BREATH * (BREATHS - 0.5) ? REST : 1; // it comes from nothing and ends where it rests
  const k = (1 - Math.cos(2 * Math.PI * t / BREATH)) / 2;
  return t > BREATH * (BREATHS - 0.5) ? REST + (1 - REST) * k : low + (high - low) * k;
}
export const breathes = t => t < BREATH * BREATHS;

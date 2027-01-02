// Pure. Where a camera move to a place ends: the orbit target on the real ground, the camera above
// the ground (or roof) under it. No DOM and no three: points are plain { x, y, z }.

/** Metres the camera keeps above the highest surface under it at the end of a move. */
export const CLEARANCE = 3;
const NUDGE = 0.25; // a target this close to the ground is left where it is

/**
 * The pose a move to a place should end in, once the ground is known. `groundTarget`: the highest
 * surface under the target, `groundCamera`: under the camera (null when unknown). A target off the
 * ground (it was set on a fallback height while the tiles were loading) moves to the ground and the
 * camera moves with it, so the framing stays; then a camera below `groundCamera + CLEARANCE` is lifted.
 * Returns the new { position, target }, or null when the pose is fine as it is.
 */
export function landPose({ position, target }, groundTarget, groundCamera, clearance = CLEARANCE) {
  const p = { ...position }, t = { ...target };
  let changed = false;
  if (Number.isFinite(groundTarget) && Math.abs(groundTarget - t.y) > NUDGE) {
    const dy = groundTarget - t.y; t.y += dy; p.y += dy; changed = true;
  }
  if (Number.isFinite(groundCamera) && p.y < groundCamera + clearance) { p.y = groundCamera + clearance; changed = true; }
  return changed ? { position: p, target: t } : null;
}

/** Metres the Orbit camera keeps over the ground under it, at every frame. More than the near plane reaches down, or the ground is cut open. */
export const ORBIT_CLEAR = 1.5;

/**
 * An orbit pose held out of the ground, or null when it is out already. `groundUnder(x, z, y)`: the
 * height of the ground under a point at height y, above y when the point has sunk into it; null where it
 * is not known, and nothing moves there. A target in the ground comes up onto it and the camera with it.
 * A camera lower than `clearance` over the ground tilts up round the target at its own distance, so a
 * drag or a pan into a slope does not zoom out.
 */
export function floorPose({ position, target }, groundUnder, clearance = ORBIT_CLEAR) {
  const p = { ...position }, t = { ...target };
  let changed = false;
  const under = groundUnder(t.x, t.z, t.y);
  if (under !== null && t.y < under - NUDGE) { p.y += under - t.y; t.y = under; changed = true; }
  const low = at => { const g = groundUnder(at.x, at.z, at.y); return g !== null && at.y < g + clearance - 1e-3 ? g + clearance : null; };
  const floor = low(p);
  if (floor !== null) {
    const dx = p.x - t.x, dz = p.z - t.z, flat = Math.hypot(dx, dz), far = Math.hypot(flat, p.y - t.y), up = floor - t.y;
    if (flat > 1e-6 && Math.abs(up) < far) { const k = Math.sqrt(far * far - up * up) / flat; p.x = t.x + dx * k; p.z = t.z + dz * k; }
    p.y = floor;
    p.y = low(p) ?? p.y; // the ground where the tilt took it can stand higher
    changed = true;
  }
  return changed ? { position: p, target: t } : null;
}

/** Wider than this (metres, x or z) a mesh is far-field ground, not campus. */
export const FAR_FIELD = 1000;
/**
 * Does a mesh of this world size ({ x, y, z }) count toward the campus box (`app.bounds`), whose floor is
 * the fallback ground height and the base of the overview? Far-field ground does not: it dips far below.
 */
export function inCampusBox(size) {
  return Math.max(size.x, size.z) <= FAR_FIELD;
}

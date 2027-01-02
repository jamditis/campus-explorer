// Pure. The trunks that stop a walker (player.js): a circle for each tree, at the height of a body. The collision of the tiles holds few trees (trees-find.js).
import { habitOf } from './tree-grow-math.js';

const BODY = 1, BEND = 0.35; // metres: where the body meets the trunk; share of the height up to which its axis leans from `foot` to `to` (tree-grow-math.js grow)
const FLARE = 1.15;          // the drawn trunk at that height against the habit's `r`: it widens toward the ground
export const THIN = 0.05;    // metres: a stem with a smaller radius bends, and a walker goes past it
const FORK = 3;             // metres: a tree that divides lower still stops a body with its stems
const AIM = 0.3, SLIP = 0.3;  // who meets a trunk this near to its middle (share of the way to its side) goes aside by this share of the step at least
const SUNK = 1;              // metres below its foot that a trunk on a bank still counts

/** The trunk of a tree that stands (trees.js): { x, z, r, low, high } in metres, or null for a thin stem. Its foot is beside the crown's middle, and the tree is turned and widened as it is drawn. */
export function trunkOf({ name, age, h, wide, yaw, base }) {
  const S = habitOf(name, age), across = h * wide, r = S.r * FLARE * across; if (r < THIN) return null;
  const k = Math.min(1, (S.ground + BODY / h) / BEND), u = (S.foot[0] + (S.to[0] - S.foot[0]) * k) * across, v = (S.foot[1] + (S.to[1] - S.foot[1]) * k) * across, c = Math.cos(yaw), s = Math.sin(yaw);
  return { x: base.x + u * c + v * s, z: base.z - u * s + v * c, r, low: base.y - SUNK, high: base.y + Math.max(S.leader * h, FORK) };
}

/** The trunk that the body with its feet at (x, y, z) is in by more than `slack` metres, or null. `body`: { radius, height }. */
export function trunkAt(trunks, x, y, z, { radius, height }, slack = 0) {
  for (const t of trunks) if (y < t.high && y + height > t.low && Math.hypot(x - t.x, z - t.z) < t.r + radius - slack) return t;
  return null;
}

/** Move `at` { x, y, z }, where the step (dx, dz) ends, out of the trunks, so that a walker slides round them, also one who goes straight at the middle. False: it still stands in one, between two that are too near to each other. */
export function roundTrunks(trunks, at, body, dx = 0, dz = 0) {
  for (let i = 0; i < 4; i++) {
    const t = trunkAt(trunks, at.x, at.y, at.z, body, 1e-4); if (!t) return true;
    let u = at.x - t.x, v = at.z - t.z, far = Math.hypot(u, v); const to = t.r + body.radius, step = Math.hypot(dx, dz);
    if (far < 1e-6) { u = far = 1; v = 0; } // in the very middle: any way will do
    at.x = t.x + u / far * to; at.z = t.z + v / far * to; if (i || !step) continue;
    const aside = (v * dx - u * dz) / (far * step); if (Math.abs(aside) < AIM) { const by = (aside < 0 ? -1 : 1) * SLIP; at.x -= dz * by; at.z += dx * by; }
  }
  return !trunkAt(trunks, at.x, at.y, at.z, body, 1e-3);
}

/** Places [x, z] round a trunk with room for the body, the nearest to (x, z) first. */
export function waysRound({ x: cx, z: cz, r }, x, z, gap) {
  const a = Math.atan2(z - cz, x - cx), out = [];
  for (const far of [0, 0.6, 1.2]) for (let i = 0; i < 16; i++) { const b = a + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * Math.PI / 8; out.push([cx + Math.cos(b) * (r + gap + far), cz + Math.sin(b) * (r + gap + far)]); }
  return out;
}

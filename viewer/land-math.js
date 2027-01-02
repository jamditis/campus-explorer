// The land round the campus comes in pieces (tools/web-export/land_split.mjs), and each piece says how large the mesh was
// that it is a part of: `land`, its radius, and `rise`, its height (m), in the node's extras. What the viewer decides by
// the size of a mesh it decides by the whole, or a piece far away would vanish and leave a hole. Pure, no three.

/** Radius (m) under which a mesh is hidden when it is small on the screen, and over which it casts no shadow. */
export const SMALL = 120, FAR_FIELD = 400;

/**
 * How a mesh of this bounding radius (m) is drawn: `culled` by its size on the screen or not, casting a shadow (`casts`) or not. One of a
 * lighter `level` of a square (viewer/levels.js) is a part of all that stands there, however small it is, and is never hidden by its size.
 */
export function drawnAs(radius, { land, level, words } = {}) {
  const whole = land ?? radius;
  return { culled: !level && whole < SMALL, casts: whole <= FAR_FIELD && !words };
}

/**
 * Whether a mesh is drawn from `away` metres: its radius `r` (m) fills more than `share` of them, through a lens that makes things `zoom` times larger. One of Bloomfield
 * brings a better measure, which alone counts: `gone`, how many metres a pixel is wide where nobody misses it (tools/web-export/town_levels.mjs). `sharp`: pixels that a metre fills at a distance of a metre.
 */
export const bigEnough = ({ r, gone = Infinity }, away, { zoom, share, sharp }) => (gone < Infinity ? gone * sharp > away : r * zoom > away * share);

/** Whether a mesh is wide and not tall: ground, paving or a roof, and no post, no bench and no hill. Its world box is `x` by `y` by `z` metres. */
export const isWideAndLow = ({ x, y, z }, { land, rise } = {}) => (land !== undefined || Math.max(x, z) > 15) && (rise ?? y) < 150;

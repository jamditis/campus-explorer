// Pure maths for viewer/hud.js: scale bar lengths and north-facing poses. No three and no DOM, so node --test can run it.

const DEG = Math.PI / 180;
const FT = 0.3048;

/** Ground metres covered by one CSS pixel at `distance` metres from a perspective camera. */
export function metresPerPixel(distance, fovDeg, heightPx) {
  return (2 * distance * Math.tan((fovDeg * DEG) / 2)) / Math.max(1, heightPx);
}

/**
 * A round scale-bar length (1, 2 or 5 × 10^n metres) for `mpp` metres per pixel. Picks the one
 * whose bar falls in [minPx, maxPx]; when none does (1-2-5 steps are up to 2.5× apart), the one
 * nearest the range. Returns { metres, px }.
 */
export function niceScale(mpp, minPx = 60, maxPx = 140) {
  if (!(mpp > 0) || !isFinite(mpp)) return { length: 0, px: 0 };
  let best = null, bestMiss = Infinity;
  const start = Math.floor(Math.log10(minPx * mpp)) - 1;
  for (let e = start; e <= start + 3; e++) {
    for (const m of [1, 2, 5]) {
      const length = m * 10 ** e, px = length / mpp;
      const miss = px < minPx ? minPx / px : px > maxPx ? px / maxPx : 1;
      if (miss < bestMiss - 1e-9) { best = { length: roundSig(length), px }; bestMiss = miss; }
    }
  }
  return best;
}

function roundSig(v) { return Number(v.toPrecision(6)); }

/** The scale bar for `mpp` metres a pixel: a round length in feet, or in miles past 2000 feet, its label and its pixels. */
export function scaleBar(mpp) {
  const feet = niceScale(mpp / FT), miles = feet.length > 2000 ? niceScale(mpp / 1609.344) : null, { length, px } = miles ?? feet;
  return { text: `${length} ${miles ? 'mi' : 'ft'}`, px };
}

/** NAVD88 metres to text such as `434 ft · 132.4 m NAVD88`; `rough`: known to a metre only, `about 434 ft · 132 m NAVD88`. */
export function formatElevation(y, rough = false) {
  return `${rough ? 'about ' : ''}${Math.round(y / FT)} ft · ${rough ? Math.round(y) : y.toFixed(1)} m NAVD88`;
}

/** The N of the small map stands this far inside its rim, in pixels. */
export const NORTH_PX = 9;

/**
 * Camera offset from the orbit target that looks due true north, keeping horizontal distance
 * `r`. Grid north (-Z) is `convDeg` east of true north, so true north is at grid bearing -convDeg.
 */
export function northOffset(r, convDeg) {
  const b = -convDeg * DEG;
  return { dx: -Math.sin(b) * r, dz: Math.cos(b) * r };
}

/** Player yaw (radians, see viewer/player.js: forward = (-sin yaw, 0, -cos yaw)) that faces true north. */
export function northYaw(convDeg) {
  return convDeg * DEG; // grid bearing = -yaw, true bearing = grid bearing + convergence
}

/** Horizontal field of view in degrees from the vertical one and the aspect ratio. */
export function horizontalFov(fovDeg, aspect) {
  return (2 * Math.atan(Math.tan((fovDeg * DEG) / 2) * aspect)) / DEG;
}

/** Compass readout such as `SW 225°`, given the 16-point name for the bearing. */
export function headingLabel(deg, point) {
  const d = Math.round(((deg % 360) + 360) % 360) % 360;
  return `${point} ${d}°`;
}

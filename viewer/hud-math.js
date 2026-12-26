// Pure maths for viewer/hud.js: scale bar lengths, minimap pixel <-> world, north-facing poses, and which tiles
// change the minimap's pictures. No three and no DOM, so node --test can run it.
import { TILE_SIZE } from './schedule.js';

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
  if (!(mpp > 0) || !isFinite(mpp)) return { metres: 0, px: 0 };
  let best = null, bestMiss = Infinity;
  const start = Math.floor(Math.log10(minPx * mpp)) - 1;
  for (let e = start; e <= start + 3; e++) {
    for (const m of [1, 2, 5]) {
      const metres = m * 10 ** e, px = metres / mpp;
      const miss = px < minPx ? minPx / px : px > maxPx ? px / maxPx : 1;
      if (miss < bestMiss - 1e-9) { best = { metres: roundSig(metres), px }; bestMiss = miss; }
    }
  }
  return best;
}

function roundSig(v) { return Number(v.toPrecision(6)); }

/** Scale-bar label such as `50 m · 164 ft` or `2 km · 1.24 mi`. */
export function formatScale(metres) {
  if (metres >= 1000) return `${roundSig(metres / 1000)} km · ${(metres / 1609.344).toFixed(2)} mi`;
  const ft = metres / FT;
  return `${roundSig(metres)} m · ${ft < 10 ? ft.toFixed(1) : Math.round(ft)} ft`;
}

/** NAVD88 metres to text such as `132.4 m · 434 ft NAVD88`; `rough`: known to a metre only, `about 132 m · 434 ft NAVD88`. */
export function formatElevation(y, rough = false) {
  return `${rough ? `about ${Math.round(y)}` : y.toFixed(1)} m · ${Math.round(y / FT)} ft NAVD88`;
}

/**
 * The square map extent around a box (x and z), grown by `pad` (0.05 = 5%).
 * Returns { x0, z0, size }: x0, z0 is the north-west corner (smallest x and z), size in metres.
 */
export function mapExtent(minX, minZ, maxX, maxZ, pad = 0.05) {
  const cx = (minX + maxX) / 2, cz = (minZ + maxZ) / 2;
  const size = Math.max(maxX - minX, maxZ - minZ, 1) * (1 + pad);
  return { x0: cx - size / 2, z0: cz - size / 2, size };
}

/** World x, z to map pixels for a `px`-wide map drawn north (-Z) up. */
export function worldToMap(x, z, ext, px) {
  return { u: ((x - ext.x0) / ext.size) * px, v: ((z - ext.z0) / ext.size) * px };
}

/** Map pixels back to world x, z. */
export function mapToWorld(u, v, ext, px) {
  return { x: ext.x0 + (u / px) * ext.size, z: ext.z0 + (v / px) * ext.size };
}

/**
 * Metres across the minimap, which is centred on the view's focus: a street block on foot, the
 * neighbourhood of the view in the air (in orbit, a little more than the camera's distance to its target).
 */
export function mapSpan(mode, distance = 0) {
  if (mode === 'walk') return 220;
  if (mode === 'fly') return 600;
  return Math.min(1600, Math.max(260, (Number.isFinite(distance) ? distance : 0) * 1.1));
}

/** The square of world a `span`-wide map centred on (x, z) shows: the extent worldToMap and mapToWorld take. */
export function centredExtent(x, z, span) {
  return { x0: x - span / 2, z0: z - span / 2, size: span };
}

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

const FINE = 0.4; // metres: a pixel of the close map picture. A level of a square that is nearer the truth shows in it as the tiles do
// How much of a tile is in the scene: 2 the tile itself or as good, 1 a rough level of its square, 0 nothing.
const shown = t => {
  const own = t.state === 'ready' ? 2 : 0, of = t.square; if (!of) return own;
  return Math.min(...of.cells.map(({ now }) => (now < 0 ? own : of.errors[now] <= FINE ? 2 : 1)));
};

/** What a map picture drawn now holds of each tile (`tiles`: app.world.tiles). */
export const heldBy = tiles => new Map(tiles.map(t => [t.file, shown(t)]));

/**
 * Whether tile `t`, which has just come in, adds to a map picture that holds `held`. `most` 1: the whole campus at 2 m a
 * pixel, where every level is as good as the tile, and shrub leaves and rooms do not show; 2: the close picture, for the
 * tiles within `ext`. A tile that was dropped from memory and comes back adds nothing.
 */
export function addsToMap(t, held, most, ext = null) {
  if (most === 1 && (t.late || t.interior)) return false;
  if (ext && t.center) {
    const reach = (ext.size + TILE_SIZE) / 2 + 20; // its things stand some metres past its squares
    if (!(t.squares ?? [t.center]).some(([x, z]) => Math.abs(x - ext.x0 - ext.size / 2) < reach && Math.abs(z - ext.z0 - ext.size / 2) < reach)) return false;
  }
  return Math.min(most, shown(t)) > (held.get(t.file) ?? 0);
}

/**
 * Milliseconds from one map picture to the next, by what the last of its kind cost (`cost`, to its pixels). A slow graphics
 * card spends at most about 5 % of the loading time on them; a walker who stopped where the map has no close picture (`moved`)
 * gets one sooner, for it draws only 400 m. A page that slept meanwhile says nothing about the card, so a cost ends at 15 s.
 */
export const mapGap = (moved, cost) => { const c = Math.min(cost, 15000); return moved ? Math.max(300, 4 * c) : Math.max(4000, 20 * c); };

/** `px` x `px` RGBA pixels as WebGL reads them (rows from the bottom, any alpha) as the pixels of an ImageData: from the top, solid. */
export function toPicture(src, px) {
  const out = new Uint8ClampedArray(px * px * 4), from = new Uint32Array(src.buffer, src.byteOffset, px * px), to = new Uint32Array(out.buffer);
  for (let y = 0, i = 0; y < px; y++) for (let k = (px - 1 - y) * px, end = k + px; k < end;) to[i++] = from[k++] | 0xff000000; // little-endian, as every machine with WebGL: alpha is the top byte
  return out;
}

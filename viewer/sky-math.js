// The clear sky of broad day, and the night sky for an instant and a place: sidereal time, the turn from star coordinates to the
// local horizon, the moon's position and lit fraction, and star brightness and colour. Pure, no
// imports from three. The moon uses the low-precision series of the Astronomical Almanac (about
// 0.3 degrees), which is plenty for a disc half a degree wide drawn over a campus model.

const DEG = Math.PI / 180;
const sinD = d => Math.sin(d * DEG);
const cosD = d => Math.cos(d * DEG);
const wrap = d => ((d % 360) + 360) % 360;

/** Days since J2000.0 (2000-01-01 12:00 UT) of a JS Date. */
export const daysJ2000 = date => date.getTime() / 86400000 - 10957.5;

/** Greenwich mean sidereal time in degrees (IAU 1982, as in Meeus 12.4). */
export function gmstDeg(date) {
  const d = daysJ2000(date), t = d / 36525;
  return wrap(280.46061837 + 360.98564736629 * d + t * t * (0.000387933 - t / 38710000));
}

/**
 * The rotation that takes a J2000 equatorial unit vector [cos(dec) cos(ra), cos(dec) sin(ra), sin(dec)]
 * to local [east, north, up] at an instant and a place. Row-major 3 x 3, as a flat array of 9.
 * Precession since J2000 (about 0.3 degrees by 2026) is left out.
 */
export function equatorialToHorizon(date, lat, lon) {
  const lst = gmstDeg(date) + lon;
  const sl = sinD(lst), cl = cosD(lst), sp = sinD(lat), cp = cosD(lat);
  return [
    -sl, cl, 0,
    -sp * cl, -sp * sl, cp,
    cp * cl, cp * sl, sp,
  ];
}

/** Azimuth (degrees clockwise from true north) and elevation of a right ascension and declination. */
export function altAz(ra, dec, date, lat, lon) {
  const m = equatorialToHorizon(date, lat, lon);
  const v = [cosD(dec) * cosD(ra), cosD(dec) * sinD(ra), sinD(dec)];
  const e = m[0] * v[0] + m[1] * v[1] + m[2] * v[2];
  const n = m[3] * v[0] + m[4] * v[1] + m[5] * v[2];
  const u = m[6] * v[0] + m[7] * v[1] + m[8] * v[2];
  return { azimuth: wrap(Math.atan2(e, n) / DEG), elevation: Math.asin(Math.max(-1, Math.min(1, u))) / DEG };
}

/** The sun's apparent ecliptic longitude in degrees (low precision, about 0.01 degrees). */
function sunLongitude(t) {
  const g = 357.528 + 35999.05 * t;
  return wrap(280.46 + 36000.771 * t + 1.915 * sinD(g) + 0.02 * sinD(2 * g));
}

/**
 * The moon seen from a place.
 * @returns {{ azimuth: number, elevation: number, fraction: number, ra: number, dec: number }}
 *   degrees; elevation is topocentric (corrected for the moon's parallax, up to about 1 degree);
 *   fraction is the lit part of the disc, 0 at new moon and 1 at full.
 */
export function moonPosition(date, lat, lon) {
  const t = daysJ2000(date) / 36525;
  const lambda = 218.32 + 481267.881 * t
    + 6.29 * sinD(134.9 + 477198.85 * t) - 1.27 * sinD(259.2 - 413335.38 * t)
    + 0.66 * sinD(235.7 + 890534.23 * t) + 0.21 * sinD(269.9 + 954397.7 * t)
    - 0.19 * sinD(357.5 + 35999.05 * t) - 0.11 * sinD(186.6 + 966404.05 * t);
  const beta = 5.13 * sinD(93.3 + 483202.03 * t) + 0.28 * sinD(228.2 + 960400.87 * t)
    - 0.28 * sinD(318.3 + 6003.18 * t) - 0.17 * sinD(217.6 - 407332.2 * t);
  const parallax = 0.9508 + 0.0518 * cosD(134.9 + 477198.85 * t) + 0.0095 * cosD(259.2 - 413335.38 * t)
    + 0.0078 * cosD(235.7 + 890534.23 * t) + 0.0028 * cosD(269.9 + 954397.7 * t);
  const eps = 23.439 - 0.013 * t;
  const l = cosD(beta) * cosD(lambda);
  const m = cosD(eps) * cosD(beta) * sinD(lambda) - sinD(eps) * sinD(beta);
  const n = sinD(eps) * cosD(beta) * sinD(lambda) + cosD(eps) * sinD(beta);
  const ra = wrap(Math.atan2(m, l) / DEG), dec = Math.asin(n) / DEG;
  const { azimuth, elevation } = altAz(ra, dec, date, lat, lon);
  // elongation from the sun; the phase angle is very nearly its supplement
  const cosPsi = cosD(beta) * cosD(lambda - sunLongitude(t));
  return {
    azimuth,
    elevation: elevation - Math.asin(sinD(parallax) * cosD(elevation)) / DEG,
    fraction: (1 - cosPsi) / 2,
    ra, dec,
  };
}

/**
 * How bright a star is drawn, 0 to 1, relative to the brightest. Brightness follows the magnitude scale
 * (a factor of 2.512 per magnitude), compressed by `gamma` so faint stars stay visible as points.
 */
export function starBrightness(vmag, { brightest = -1.5, gamma = 0.5 } = {}) {
  return Math.min(1, Math.pow(10, -0.4 * (vmag - brightest)) ** gamma);
}

/**
 * Approximate linear RGB (peak 1) of a star from its B-V colour index: Ballesteros' formula for the
 * temperature, then a black body's colour after Tanner Helland's fit, kept pale (stars look nearly
 * white to the eye).
 */
export function starColor(bv) {
  const b = Math.max(-0.4, Math.min(2, bv));
  const k = 4600 * (1 / (0.92 * b + 1.7) + 1 / (0.92 * b + 0.62)) / 100;
  const r = k <= 66 ? 255 : 329.698727446 * Math.pow(k - 60, -0.1332047592);
  const g = k <= 66 ? 99.4708025861 * Math.log(k) - 161.1195681661 : 288.1221695283 * Math.pow(k - 60, -0.0755148492);
  const bl = k >= 66 ? 255 : k <= 19 ? 0 : 138.5177312231 * Math.log(k - 10) - 305.0447927307;
  const c = [r, g, bl].map(x => Math.max(0, Math.min(255, x)) / 255);
  const peak = Math.max(...c);
  return c.map(x => 0.55 + 0.45 * (x / peak)); // pale: halfway to white
}

/** How much of the starlight shows, 0 to 1: from about civil dusk (sun 4 degrees down) until all are out (12 down). */
export function starsShown(sunElevation) {
  const t = Math.min(1, Math.max(0, (sunElevation + 12) / 8));
  return 1 - t * t * (3 - 2 * t);
}

/**
 * How strong the night sky's light dome is toward a bearing (degrees from true north), as the sky shader in look.js
 * draws it: a broad glow toward Midtown Manhattan (124 degrees), a bright core over it and a weaker one over Newark
 * and its airport (168 degrees), so the two cities show as two peaks with a dip between. About 1 toward Manhattan.
 */
export function domeShape(bearing) {
  const c = d => Math.max(Math.cos((bearing - d) * Math.PI / 180), 0);
  return 0.5 * c(124) ** 1.5 + 0.5 * c(124) ** 20 + 0.45 * c(168) ** 20;
}

/** How far it is night in the sky, 0 to 1: from the sun 1 degree down to 10 down. */
export const nightShare = el => { const t = Math.min(1, Math.max(0, (el + 10) / 9)); return 1 - t * t * (3 - 2 * t); };

// The clear night sky, linear. `high` overhead, a dark blue, brighter under the moon. `dome`: the light of the whole region
// in the air, stronger and standing higher toward the two cities (domeShape). `foot`: the pale band where the city's own
// light lies on the horizon, half a degree high, gone two degrees up. The two are set by a photograph of the towers from
// the campus (2019-11-13, 18:33): the sky behind them is navy and pales only at their feet. How it goes on over 1.5 degrees,
// where the picture ends, and away from the city is UNVERIFIED.
const NIGHT = { high: [0.0035, 0.0055, 0.0125], dome: [0.0018, 0.0064, 0.0165], foot: [0.034, 0.026, 0.025], near: [0.55, 1.9], tall: [0.09, 0.05], band: 0.0085 };
/** The clear night sky, linear: `y` the sine of the height above the horizon, `bearing` in degrees, `moon` as look.js setMoon. */
export function nightSky(y, bearing, moon = 0) {
  const h = Math.max(y, 0), t = domeShape(bearing), d = Math.exp(-h / (NIGHT.tall[0] + NIGHT.tall[1] * t)) * (NIGHT.near[0] + NIGHT.near[1] * t), f = Math.exp(-h / NIGHT.band) * t;
  return NIGHT.high.map((v, i) => v * (1 + 1.5 * moon) + NIGHT.dome[i] * d + NIGHT.foot[i] * f);
}

/**
 * The sun's light from under the horizon. three's sky has none with the sun more than 2.3 degrees down, so dusk was darker
 * than midnight. How strong the blue of the whole sky, the orange band where the sun went and the rose band opposite are
 * at this sun height, and what share of the grey that three's sky leaves behind goes (`grey`); look.js draws them.
 * UNVERIFIED, by eye beside a photograph of the campus 23 minutes after sunset.
 */
export function twilight(sunElevation) {
  const s = (a, b) => { const t = Math.min(1, Math.max(0, (sunElevation - a) / (b - a))); return t * t * (3 - 2 * t); };
  const on = 1 - s(-3.5, 1);
  return { blue: on * s(-12.5, -7) * Math.exp((sunElevation + 4) / 4), band: on * s(-13, -8) * Math.exp((sunElevation + 4) / 4.5), rose: (1 - s(-2, 1.5)) * s(-6.5, -3.5), grey: 0.7 * (1 - s(-3.5, -1)) * s(-11, -6) };
}

/**
 * How far it is broad day, 0 to 1, from the sine of the sun's height: none under 7 degrees, so golden hour, dusk and night
 * keep the sky and the exposure they have; all of it from 24 degrees.
 */
export const broadDay = sunY => { const t = Math.min(1, Math.max(0, (sunY - 0.12) / 0.28)); return t * t * (3 - 2 * t); };

// The clear sky of broad day as six photographs of the campus show it (2020 to 2026, read at the horizon, 5, 15 and 40
// degrees and overhead), taken back through the tone curve: pale blue at the horizon, never white, and half as bright as
// three's sky, which is white there at any exposure that suits the campus. `base` overhead, `low` and `mid` added toward the
// horizon (they fall off over a sine of 0.1 and 0.5), `blue` a flat-topped share of blue. `side` and `glow`: brighter toward
// the sun, after the CIE's standard clear sky (0.91 + 0.45 cos2 + 10 exp(-3 angle)), its haze term at a third of its strength, for the clear air of the photographs
const DAY = { base: [0.051, 0.186, 0.481], low: [0.214, 0.14, 0], mid: [0.088, 0.246, 0], blue: 0.406, side: [0.91, 0.45], glow: [3.1, 3, 2.85], sun: 40 };

/** The clear sky of broad day, linear: `y` the sine of the height above the horizon, `c` the cosine of the angle to the sun. */
export function daySky(y, c) {
  const h = Math.max(y, 0), a = Math.exp(-h / 0.1), b = Math.exp(-h / 0.5), q = [0, 0, DAY.blue * Math.exp(-2 * h * h)];
  const v = DAY.base.map((x, i) => x + DAY.low[i] * a + DAY.mid[i] * b + q[i]);
  const L = 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2], g = L * Math.exp(-3 * Math.acos(Math.min(1, Math.max(-1, c))));
  return v.map((x, i) => x * (DAY.side[0] + DAY.side[1] * c * c) + g * DAY.glow[i]);
}
/** The share of daySky in the sky seen: broad day, and not in the few degrees round the sun, whose own glow three draws. */
export const dayShare = (sunY, c) => broadDay(sunY) * (1 - Math.max(c, 0) ** DAY.sun);

/** A colour of three's sky with the sky of broad day laid over it (look.js reads the haze colour off the horizon with it). */
export const withDay = (rgb, y, c, sunY) => { const k = dayShare(sunY, c), d = daySky(y, c); return rgb.map((v, i) => v + (d[i] - v) * k); };
/** The clear sky's horizon as it is seen, one degree up: toward the sun, square to it and away from it. `raw` holds three's own sky
 * read back from the GPU there. Null when every sample is zero: the sky is never pure black, so the read back failed (asked before
 * broad day is laid over the samples, which would hide it). */
export function seenHorizon(raw, sunY) {
  if (raw.every(c => c.every(v => v === 0))) return null;
  const up = Math.sin(Math.PI / 180), flat = Math.cos(Math.PI / 180) * Math.sqrt(Math.max(0, 1 - sunY * sunY));
  return raw.map((c, i) => withDay(c, up, sunY * up + (1 - i) * flat, sunY));
}

// The golden hour opposite the sun. three's sky is one flat grey there, and with the sun under 4 degrees it falls to a brown
// darker than the dusk that follows; in photographs of the towers from the campus (2023-02-11 with the sun some degrees up,
// 2020-02-17 at sunset) it is cream to orange over the horizon, pale from 4 degrees up, and bright until the sun is gone.
// `tint`: what it adds to 1 at the horizon; `high`: the sine of the height it falls off over; `sun`: the sines of the sun's height
// between which it comes and goes. `lift`, `wide`, `set`: the same for how much brighter it gets. `self`: how much of both is
// not needed toward the sun, where three's sky is orange of itself
const GOLD = { tint: [0.1, -0.02, -0.4], high: 0.055, sun: [-0.03, 0.02, 0.07, 0.24], lift: 1.2, wide: 0.3, set: [-0.05, 0.01, 0.015, 0.11], self: 0.7 };
/** What the low sky is multiplied by, per colour: `y` the sine of the height above the horizon, `t` 1 toward the sun's bearing, 0 opposite, `sunY` the sine of the sun's height. */
export function goldTint(y, t, sunY) {
  const s = (a, b) => { const x = Math.min(1, Math.max(0, (sunY - a) / (b - a))); return x * x * (3 - 2 * x); }, during = ([a, b, c, d]) => s(a, b) * (1 - s(c, d));
  const h = Math.max(y, 0), q = h / GOLD.high, away = 1 - GOLD.self * t * t;
  const k = during(GOLD.sun) * away * Math.exp(-q * q), g = 1 + GOLD.lift * during(GOLD.set) * away * Math.exp(-h / GOLD.wide);
  return GOLD.tint.map(v => (1 + v * k) * g);
}

const v3 = a => `vec3(${a.map(x => x.toFixed(4)).join(', ')})`;
/** daySky and dayShare for the sky's shader, from the same numbers. */
export const DAY_SKY_GLSL = `
float broadDay(float sunY) { return smoothstep(0.12, 0.4, sunY); }
vec3 daySky(float y, float c) {
  float h = max(y, 0.0);
  vec3 v = ${v3(DAY.base)} + ${v3(DAY.low)} * exp(-h / 0.1) + ${v3(DAY.mid)} * exp(-h / 0.5); v.b += ${DAY.blue.toFixed(4)} * exp(-2.0 * h * h);
  return v * (${DAY.side[0].toFixed(4)} + ${DAY.side[1].toFixed(4)} * c * c) + ${v3(DAY.glow)} * dot(v, vec3(0.2126, 0.7152, 0.0722)) * exp(-3.0 * acos(clamp(c, -1.0, 1.0)));
}
float dayShare(float sunY, float c) { return broadDay(sunY) * (1.0 - pow(max(c, 0.0), ${DAY.sun.toFixed(1)})); }`;
/** nightSky for the sky's shader, from the same numbers; `t`: domeShape there. */
export const NIGHT_SKY_GLSL = `
vec3 nightSky(float y, float t, float moon) {
  float h = max(y, 0.0);
  return ${v3(NIGHT.high)} * (1.0 + 1.5 * moon) + ${v3(NIGHT.dome)} * exp(-h / (${NIGHT.tall.map(v => v.toFixed(4)).join(' + ')} * t)) * (${NIGHT.near.map(v => v.toFixed(4)).join(' + ')} * t) + ${v3(NIGHT.foot)} * exp(-h / ${NIGHT.band.toFixed(4)}) * t;
}`;
const during = ([a, b, c, d]) => `smoothstep(${a.toFixed(4)}, ${b.toFixed(4)}, sunY) * (1.0 - smoothstep(${c.toFixed(4)}, ${d.toFixed(4)}, sunY))`;
/** goldTint for the sky's shader, from the same numbers. */
export const GOLD_SKY_GLSL = `
vec3 goldTint(float y, float t, float sunY) {
  float h = max(y, 0.0), q = h / ${GOLD.high.toFixed(4)}, away = 1.0 - ${GOLD.self.toFixed(4)} * t * t;
  return (1.0 + ${v3(GOLD.tint)} * ${during(GOLD.sun)} * away * exp(-q * q)) * (1.0 + ${GOLD.lift.toFixed(4)} * ${during(GOLD.set)} * away * exp(-h / ${GOLD.wide.toFixed(4)}));
}`;

// Pure maths for viewer/follow.js: phone compass and tilt to a view direction, and GPS fixes to a
// smooth walking position. No imports, so node --test can run it without three or a DOM.

const DEG = Math.PI / 180;

/**
 * Magnetic declination on the campus, degrees (negative: magnetic north is west of true north).
 * WMM2025 at 40.8625 N, 74.198 W for late 2026: -12.40 (pygeomag 1.1.0, WMM_2025.COF). It drifts about
 * +0.04 degrees a year. Phone compasses report magnetic north, so true = magnetic + DECLINATION.
 */
export const DECLINATION = -12.4;

/** Angle in degrees to [0, 360). */
export function wrap360(deg) {
  const r = deg % 360;
  return r < 0 ? r + 360 : r;
}

/** Signed shortest turn from angle a to angle b, degrees in (-180, 180]. */
export function angleDiff(a, b) {
  const d = wrap360(b - a);
  return d > 180 ? d - 360 : d;
}

/**
 * Where the phone looks, from DeviceOrientation angles in degrees (W3C: alpha about the up axis,
 * counterclockwise seen from above, 0 with the top of the phone to the reference north; beta about
 * the phone's x axis; gamma about its y axis) and the screen's turn (`screenAngle`: screen.orientation.angle,
 * degrees counterclockwise from portrait). Returns { heading, pitch, flat } where heading is degrees clockwise
 * from the reference north and pitch is degrees above the horizon.
 *
 * Held up, the view follows the back of the phone (where its camera looks). Held flat, the back points at the
 * ground and has no heading, so the view follows the top of the screen: the phone's top edge, or a side edge
 * once the screen turns to landscape (a quarter counterclockwise: the right edge). One vector covers both and
 * every tilt between, with no jump: the screen's top edge weighted by how far the back points down (1 flat, 0
 * upright or looking up), plus the back weighted by (1 + the top edge's up part) / 2 (1 upright, 1/2 flat or
 * held sideways, 0 top edge straight down). The two horizontal parts point opposite ways only when the phone
 * turns about a level side edge; there, with the top edge at elevation e, the sum is (1 + sin e)(2 - sin e) / 2
 * along the top edge, never zero above straight down. `flat`: the back points more than 53 degrees down.
 */
export function phoneView(alpha, beta, gamma, screenAngle = 0) {
  const a = alpha * DEG, b = beta * DEG, g = gamma * DEG, s = screenAngle * DEG;
  const sA = Math.sin(a), cA = Math.cos(a), sB = Math.sin(b), cB = Math.cos(b), sG = Math.sin(g), cG = Math.cos(g);
  // columns of the W3C rotation matrix Rz(alpha) Rx(beta) Ry(gamma) in the earth frame (x east, y north, z up):
  // the phone's x axis (right edge), y axis (top edge), and minus its z axis (out of its back)
  const xE = cA * cG - sA * sB * sG, xN = sA * cG + cA * sB * sG, xU = -cB * sG;
  const yE = -sA * cB, yN = cA * cB, yU = sB;
  const east = -(cG * sA * sB + cA * sG), north = -(sA * sG - cA * cG * sB), up = -cB * cG;
  const pitch = Math.asin(Math.max(-1, Math.min(1, up))) / DEG;
  // the top of the screen: the top edge turned toward the right edge by the screen's turn
  const tE = Math.cos(s) * yE + Math.sin(s) * xE, tN = Math.cos(s) * yN + Math.sin(s) * xN, tU = Math.cos(s) * yU + Math.sin(s) * xU;
  // One pose flips, on purpose: the screen's top edge straight down (tU -1), the phone upright with its content upside
  // down. Turned about a level side edge from flat, the two ends need opposite headings (flat, the user faces the top
  // edge; upside down upright, the screen faces the other way and the user faces where the back points), so no
  // continuous rule exists on that path. Auto-rotation never shows it (screen.orientation keeps the highest edge on
  // top); only rotation lock with the phone upside down reaches it. Coordinator ruling on #262, Nov. 30, 2026.
  const wt = Math.max(0, -up), wb = (1 + tU) / 2;
  let vE = wt * tE + wb * east, vN = wt * tN + wb * north;
  if (Math.hypot(vE, vN) < 1e-6) { vE = east + tE; vN = north + tN; } // screen to the floor: neither says, take both
  return { heading: wrap360(Math.atan2(vE, vN) / DEG), pitch, flat: up < -0.8 };
}

/**
 * The compass reading the browser gives for an orientation event, degrees clockwise from magnetic north,
 * or null when it has none. `webkitCompassHeading` (iOS Safari) is already a heading; an absolute event
 * (Android `deviceorientationabsolute`) has alpha counterclockwise from north.
 */
export function compassOf(e) {
  if (typeof e.webkitCompassHeading === 'number' && e.webkitCompassHeading >= 0) return e.webkitCompassHeading;
  if (e.absolute && typeof e.alpha === 'number') return wrap360(360 - e.alpha);
  return null;
}

/** Per second: how fast an iOS compass offset settles. */
export const OFFSET_RATE = 0.5;

/**
 * One orientation event to a magnetic heading. `e`: the event (alpha, beta, gamma, absolute,
 * webkitCompassHeading). `offset`: the iOS offset learned so far (null at first). `dt`: seconds since the last
 * event. `screenAngle`: screen.orientation.angle, degrees the screen is turned counterclockwise from portrait.
 * Returns { magnetic, pitch, offset } or null when the event cannot say where north is.
 *
 * The view follows the screen (phoneView with `screenAngle`). The iOS offset is learned on the portrait view, the
 * phone's own top edge or back, which is what alpha and webkitCompassHeading both measure, so the screen's turn
 * never leaks into it.
 */
export function orientHeading(e, offset, dt, screenAngle = 0) {
  if (e.alpha === null || e.beta === null) return null;
  const view = phoneView(e.alpha, e.beta ?? 0, e.gamma ?? 0), seen = phoneView(e.alpha, e.beta ?? 0, e.gamma ?? 0, screenAngle);
  const compass = compassOf(e);
  let heading;
  if (e.absolute && typeof e.webkitCompassHeading !== 'number') heading = seen.heading; // alpha already measured from north
  else if (compass !== null) {
    // iOS: alpha starts anywhere; webkitCompassHeading says where north is. Learn the offset between them,
    // only where the phone is clearly flat or clearly held up so both name the same edge.
    const clear = view.flat ? Math.abs(view.pitch) > 64 : Math.abs(view.pitch) < 37;
    const d = angleDiff(view.heading, compass);
    if (offset === null) offset = d;
    else if (clear) offset += angleDiff(offset, d) * Math.min(1, OFFSET_RATE * Math.max(0.016, dt));
    heading = seen.heading + offset;
  } else return null; // a relative event with no compass cannot say where north is
  return { magnetic: wrap360(heading), pitch: seen.pitch, offset };
}

/**
 * Ease an angle toward a target along the shortest turn. `rate` is per second; `dt` in seconds.
 * Small differences ease more slowly (half rate under `still` degrees), so a phone held still does not shimmer.
 */
export function easeAngle(current, target, dt, rate = 10, still = 1.5) {
  if (current === null || !isFinite(current)) return wrap360(target);
  const d = angleDiff(current, target);
  const r = Math.abs(d) < still ? rate * 0.5 : rate;
  return wrap360(current + d * (1 - Math.exp(-dt * r)));
}

/**
 * Viewer yaw in radians for a true bearing, given the grid convergence at the campus (degrees, grid north
 * east of true north). The walk camera looks along (-sin yaw, 0, -cos yaw) and -z is grid north.
 */
export function yawForBearing(trueDeg, convergence) {
  return -(trueDeg - convergence) * DEG;
}

/**
 * A constant-velocity Kalman filter per axis over GPS fixes in viewer metres. Walking changes speed and
 * direction, so the model lets the velocity wander by `accel` m/s² (noise). Each fix's variance is its
 * reported accuracy squared (the browser's 68 % radius, taken as one sigma).
 */
export function createTrack(accel = 1.2) {
  let s = null; // { t, x: [pos, vel, Ppp, Ppv, Pvv], z: [...] }
  const q = accel * accel;
  function axis(st, dt, m, r) {
    let [p, v, pp, pv, vv] = st;
    // predict
    p += v * dt;
    pp += dt * (2 * pv + dt * vv) + q * dt ** 4 / 4;
    pv += dt * vv + q * dt ** 3 / 2;
    vv += q * dt * dt;
    // update with the measured position
    const k0 = pp / (pp + r), k1 = pv / (pp + r), y = m - p;
    p += k0 * y; v += k1 * y;
    vv -= k1 * pv; pv -= k0 * pv; pp -= k0 * pp;
    return [p, v, pp, pv, vv];
  }
  return {
    /** Add a fix at time `t` (seconds), position (x, z) in metres, accuracy radius in metres. */
    add(t, x, z, accuracy) {
      const r = Math.max(1, accuracy) ** 2;
      if (!s || t - s.t > 30) { s = { t, x: [x, 0, r, 0, 4], z: [z, 0, r, 0, 4] }; return this.state(); }
      const dt = Math.max(0, Math.min(5, t - s.t));
      s = { t, x: axis(s.x, dt, x, r), z: axis(s.z, dt, z, r) };
      return this.state();
    },
    /** Best estimate { x, z, vx, vz, sigma } (sigma: one-sigma radius in metres), or null before a fix. */
    state() {
      if (!s) return null;
      return { x: s.x[0], z: s.z[0], vx: s.x[1], vz: s.z[1], sigma: Math.sqrt((s.x[2] + s.z[2]) / 2) };
    },
    reset() { s = null; },
  };
}

/**
 * Whether (x, z) is on the campus: inside the box { x0, x1, z0, z1 } grown by `margin` metres.
 * Returns { on, distance } where distance is metres outside the grown box (0 when on).
 */
export function campusCheck(x, z, box, margin = 150) {
  const dx = Math.max(box.x0 - margin - x, 0, x - box.x1 - margin);
  const dz = Math.max(box.z0 - margin - z, 0, z - box.z1 - margin);
  const distance = Math.hypot(dx, dz);
  return { on: distance === 0, distance };
}

/** The places that the model has, metres: the campus (all of viewer/places.json) and the town (`limit` of viewer/bloomfield.json). Here, so that no file is asked for because of where a visitor is. */
export const AREAS = { campus: { x0: -460, x1: 590, z0: -1520, z1: 470 }, bloomfield: { x0: -715, x1: 555, z0: 6485, z1: 7595 } };
/** The place other than `here` (app.away: null is the campus) that (x, z) lies in, or null. */
export function otherPlace(x, z, here) {
  return Object.keys(AREAS).find(id => id !== (here ?? 'campus') && campusCheck(x, z, AREAS[id], 0).on) ?? null;
}

/**
 * GEOID18 geoid height on the campus, metres (NGS geoid API, 40.8625 N, 74.198 W: -32.324, error 0.031). The model's
 * heights are NAVD88 (GEOID18): NAVD88 = ellipsoid height - GEOID_N.
 */
export const GEOID_N = -32.324;
/** A fix whose vertical accuracy is worse than this (metres) does not choose a level. */
export const ALT_ACCURACY = 8;
/** Another level must be this much (metres) nearer the altitude than the walker's own before the walker moves. */
export const ALT_SWITCH = 2;
/** A phone in the hand is about this high (metres) over the floor its user stands on. */
export const HOLD = 1.3;
/** The walker stands on a surface within this (metres) of its feet. */
const ON = 0.6;

/**
 * NAVD88 metres from a fix's altitude, or null. W3C Geolocation gives height over the WGS84 ellipsoid (Android);
 * iOS gives CoreLocation's height over mean sea level, close to NAVD88 already (`orthometric`).
 */
export function navd88(altitude, orthometric = false) {
  if (altitude === null || !Number.isFinite(altitude)) return null;
  return orthometric ? altitude : altitude - GEOID_N;
}

/**
 * The level to stand the walker on. `levels`: walkable surface heights under the fix (world.groundsAt).
 * `altitude`: the phone's NAVD88 metres or null (compared HOLD under it: the floor under the hand); `accuracy`: its altitudeAccuracy (metres) or null; `current`: the walker's
 * height, or null before it is placed. With a usable altitude, the level nearest it, unless the walker's own level
 * is within ALT_SWITCH of being as near (no flipping between floors on altitude noise). Without one, the walker's
 * own level. Returns { y, by: 'altitude' | 'current' } or null (no altitude and no own level here: the caller's
 * ground rule decides).
 */
export function pickLevel(levels, { altitude = null, accuracy = null, current = null } = {}) {
  if (!levels.length) return null;
  const own = current === null ? null : levels.find(y => Math.abs(y - current) <= ON) ?? null;
  const usable = altitude !== null && Number.isFinite(accuracy) && accuracy <= ALT_ACCURACY;
  if (usable) {
    altitude -= HOLD;
    const best = levels.reduce((a, y) => (Math.abs(y - altitude) < Math.abs(a - altitude) ? y : a));
    if (own !== null && Math.abs(own - altitude) - Math.abs(best - altitude) < ALT_SWITCH) return { y: own, by: 'current' };
    return { y: best, by: 'altitude' };
  }
  return own === null ? null : { y: own, by: 'current' };
}

/** Course check (#271) limits: a steady leg, and what counts as the compass agreeing with the course. */
export const COURSE = { speed: 0.9, accuracy: 20, steady: 15, legSeconds: 8, legFixes: 6, turn: 45, match: 10, agree: 8, keep: 300, max: 90 };

/**
 * A guarded correction for a compass that is off, from the GPS course (#271). Each fix brings the GPS course
 * (`coords.heading`, degrees from true north), the speed, the accuracy and the compass's own true heading at
 * that moment. A leg is a run of fixes while walking (`speed`, `accuracy`) with the course and the gap from the
 * compass to the course both steady (within `steady` of the leg's mean) for `legSeconds` and `legFixes`.
 *
 * On one straight leg, a compass that is off and a user looking aside give the same gap, so one leg never sets
 * or clears a correction. A compass that is off stays off after a turn and a look aside does not: the target
 * changes only when two legs within `keep` seconds, with courses at least `turn` apart, give gaps within `match`
 * of each other. Their mean gap is the new target, or zero when it is within `agree` of zero (the compass is
 * right again). Any other leg changes nothing.
 *
 * Known limit, UNVERIFIED against real readings (#271): a phone held at the same angle to the path on both legs
 * looks the same as a compass that is off by that angle, and sets that correction; the GPS course cannot tell
 * them apart. A compass fault that changes with the heading (hard iron near the phone) is not a constant offset
 * and is not corrected.
 *
 * Returns { fix(t, course, speed, accuracy, compass), target }: `target` is the degrees to take off the
 * compass's heading.
 */
export function createCourseCheck(o = COURSE) {
  const legs = []; // { t, course, gap } of steady legs, newest last
  let leg = null;  // the open leg: { t0, t1, n, cx, cy, gx, gy, course, gap, logged }
  let target = 0;
  const mean = (x, y) => wrap360(Math.atan2(y, x) / DEG);
  const signed = a => angleDiff(0, a);

  // setting and clearing take the same evidence: two legs after a turn that agree
  function judge(l) {
    for (let i = legs.length - 1; i >= 0; i--) {
      const e = legs[i];
      if (e === l || l.t - e.t > o.keep) continue;
      if (Math.abs(angleDiff(e.course, l.course)) >= o.turn && Math.abs(angleDiff(e.gap, l.gap)) <= o.match) {
        const g = signed(e.gap + angleDiff(e.gap, l.gap) / 2), next = Math.abs(g) <= o.agree ? 0 : g;
        if (Math.abs(g) > o.max || next === target) return;
        target = next;
        // only legs that start after this can change it again: no older leg, and not the open one (a look aside
        // would drift its mean), so undoing it takes two new legs after a turn
        legs.length = 0; leg = null;
        return;
      }
    }
  }

  return {
    fix(t, course, speed, accuracy, compass) {
      const ok = typeof course === 'number' && isFinite(course) && typeof compass === 'number' && isFinite(compass)
        && speed >= o.speed && accuracy <= o.accuracy;
      const gap = ok ? angleDiff(course, compass) : 0;
      if (ok && leg && t - leg.t1 <= 5 && Math.abs(angleDiff(leg.course, course)) <= o.steady
        && Math.abs(angleDiff(leg.gap, gap)) <= o.steady) {
        leg.t1 = t; leg.n++;
        leg.cx += Math.cos(course * DEG); leg.cy += Math.sin(course * DEG);
        leg.gx += Math.cos(gap * DEG); leg.gy += Math.sin(gap * DEG);
        leg.course = mean(leg.cx, leg.cy); leg.gap = signed(mean(leg.gx, leg.gy));
      } else {
        leg = ok ? { t0: t, t1: t, n: 1, cx: Math.cos(course * DEG), cy: Math.sin(course * DEG),
          gx: Math.cos(gap * DEG), gy: Math.sin(gap * DEG), course: wrap360(course), gap, logged: null } : null;
      }
      if (leg && leg.n >= o.legFixes && leg.t1 - leg.t0 >= o.legSeconds) {
        // the open leg is judged as it grows: its record carries its latest means
        const rec = leg.logged ?? (leg.logged = { t: t, course: leg.course, gap: leg.gap });
        if (!legs.includes(rec)) legs.push(rec);
        Object.assign(rec, { t, course: leg.course, gap: leg.gap });
        while (legs.length && t - legs[0].t > o.keep) legs.shift();
        judge(rec);
      }
      return target;
    },
    get target() { return target; },
  };
}

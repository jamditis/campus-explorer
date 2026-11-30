import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  DECLINATION, wrap360, angleDiff, phoneView, compassOf, easeAngle, yawForBearing, createTrack, campusCheck,
  GEOID_N, navd88, pickLevel, HOLD,
  learnCourse, COURSE_AGREE, orientHeading,
} from '../viewer/follow-math.js';

const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg}: ${a} vs ${b}`);

test('angles wrap and take the short way round', () => {
  assert.equal(wrap360(-10), 350);
  assert.equal(angleDiff(350, 10), 20);
  assert.equal(angleDiff(10, 350), -20);
  near(easeAngle(350, 10, 10), 10, 1e-6, 'eases across north');
  assert.equal(easeAngle(null, 370, 0.016), 10);
});

// W3C DeviceOrientation spec, section on the device coordinate frame: alpha = beta = gamma = 0 is the phone
// flat, screen up, top edge to north; beta = 90 stands it upright with the back facing that way.
test('phone held upright looks out of its back', () => {
  const v = phoneView(0, 90, 0);
  near(v.heading, 0, 1e-9, 'north'); near(v.pitch, 0, 1e-9, 'level'); assert.equal(v.flat, false);
  // alpha counts counterclockwise, so alpha 90 turns the phone to face west
  near(phoneView(90, 90, 0).heading, 270, 1e-9, 'west');
  near(phoneView(270, 90, 0).heading, 90, 1e-9, 'east');
  // tilted back 30 degrees past upright looks 30 degrees up
  near(phoneView(0, 120, 0).pitch, 30, 1e-9, 'up');
  near(phoneView(0, 60, 0).pitch, -30, 1e-9, 'down');
});

test('phone held flat takes its heading from the top edge', () => {
  const v = phoneView(90, 0, 0);
  assert.equal(v.flat, true); near(v.heading, 270, 1e-9, 'top to west'); near(v.pitch, -90, 1e-9, 'back to ground');
});

// Screen Orientation spec: angle is how far the screen is turned counterclockwise from its natural (portrait)
// orientation; 90 is landscape with the phone's right edge at the top of the screen.
test('phone held flat in landscape faces the top of the screen, on Android and iOS', () => {
  // Android deviceorientationabsolute: flat, top to the west (alpha 90)
  const android = { alpha: 90, beta: 0, gamma: 0, absolute: true };
  near(orientHeading(android, null, 0.02, 90).magnetic, 0, 1e-9, 'right edge to north');
  near(orientHeading(android, null, 0.02, 270).magnetic, 180, 1e-9, 'left edge to south');
  // held up, the back of the phone looks the same way whichever way the screen turns
  near(orientHeading({ ...android, beta: 90 }, null, 0.02, 90).magnetic, 270, 1e-9, 'upright: back to west');
  // iOS: a relative alpha and webkitCompassHeading 270 (the top edge to the west). The offset is learned on
  // the top edge, so the screen's turn does not leak into it
  const ios = orientHeading({ alpha: 90, beta: 0, gamma: 0, absolute: false, webkitCompassHeading: 270 }, null, 0.02, 90);
  near(ios.magnetic, 0, 1e-9, 'iOS landscape: north'); near(ios.offset, 0, 1e-9, 'offset from the top edge');
  const up = orientHeading({ alpha: 90, beta: 90, gamma: 0, absolute: false, webkitCompassHeading: 270 }, ios.offset, 0.02, 90);
  near(up.magnetic, 270, 1e-9, 'iOS raised upright: back to west');
  assert.equal(orientHeading({ alpha: 90, beta: 0, gamma: 0, absolute: false }, null, 0.02, 0), null, 'no compass');
});

// W3C Geolocation: coords.heading is degrees clockwise from true north, NaN when speed is 0.
test('GPS course corrects a compass that is off, only while walking', () => {
  assert.equal(learnCourse(0, 30, NaN, 0, 1), 0, 'standing still: no course');
  assert.equal(learnCourse(0, 30, null, null, 1), 0, 'no course from this browser');
  assert.equal(learnCourse(0, 30, 60, 0.4, 1), 0, 'too slow: GPS drift, not a walk');
  // a compass 30 degrees off, walking at 1.4 m/s with a fix a second: the correction closes on 30 degrees
  let corr = 0;
  for (let i = 0; i < 30; i++) corr = learnCourse(corr, 30 + corr, 60, 1.4, 1);
  near(corr, 30, 0.1, 'learned');
  // the user looks aside while walking: the course says nothing about the compass
  assert.equal(learnCourse(5, 60 + COURSE_AGREE + 10, 60, 1.4, 1), 5);
  // the short way across north
  assert.ok(learnCourse(0, 350, 10, 1.4, 1) > 0);
});

test('compass readings from iOS and Android events', () => {
  assert.equal(compassOf({ webkitCompassHeading: 42, alpha: 7 }), 42);
  assert.equal(compassOf({ absolute: true, alpha: 90 }), 270);
  assert.equal(compassOf({ absolute: false, alpha: 90 }), null);
  assert.equal(compassOf({ webkitCompassHeading: -1, absolute: false, alpha: 3 }), null);
  assert.ok(DECLINATION < -12 && DECLINATION > -13);
});

test('yaw for a bearing matches the walk camera basis', () => {
  // the walk camera looks along (-sin yaw, 0, -cos yaw); -z is grid north, +x east
  for (const b of [0, 45, 90, 200]) {
    const yaw = yawForBearing(b, 0);
    const dx = -Math.sin(yaw), dz = -Math.cos(yaw);
    near(wrap360(Math.atan2(dx, -dz) * 180 / Math.PI), b, 1e-9, `bearing ${b}`);
  }
  // grid north sits east of true north, so a true bearing is a smaller grid bearing
  near(yawForBearing(10, 0.2), -(9.8 * Math.PI / 180), 1e-12, 'convergence');
});

test('track smooths jitter and follows a steady walk', () => {
  // deterministic jitter (no clock or randomness): ±4 m around a walker going east at 1.4 m/s
  const t = createTrack();
  const jitter = [3, -4, 2, -1, 4, -3, 1, -2, 3, -4, 0, 2];
  let s;
  for (let i = 0; i < 60; i++) s = t.add(i, 1.4 * i + jitter[i % 12], jitter[(i + 5) % 12], 5);
  near(s.x, 1.4 * 59, 3, 'x within 3 m of truth');
  near(s.z, 0, 3, 'z within 3 m');
  near(s.vx, 1.4, 0.6, 'speed');
  assert.ok(s.sigma < 5, 'more certain than one fix');
});

test('track starts over after a long gap', () => {
  const t = createTrack();
  t.add(0, 0, 0, 5);
  const s = t.add(100, 500, 0, 5);
  assert.equal(s.x, 500);
});

test('campus check grows the box by a margin', () => {
  const box = { x0: -100, x1: 100, z0: -100, z1: 100 };
  assert.deepEqual(campusCheck(0, 0, box), { on: true, distance: 0 });
  assert.equal(campusCheck(240, 0, box).on, true);
  const off = campusCheck(1250, 0, box);
  assert.equal(off.on, false); near(off.distance, 1000, 1e-9, 'distance');
});

// NGS geoid API, GEOID18 at 40.8625 N, 74.198 W: geoid height -32.324 m; NAVD88 = ellipsoid height - N.
// Joe's #256 readout: 134.5 m NAVD88, which an Android fix reports as 102.176 m over the WGS84 ellipsoid.
test("GPS altitude to the model's NAVD88 heights", () => {
  assert.equal(GEOID_N, -32.324);
  near(navd88(102.176), 134.5, 1e-9, 'Android: ellipsoid height');
  assert.equal(navd88(134.5, true), 134.5, 'iOS: already over mean sea level');
  assert.equal(navd88(null), null); assert.equal(navd88(NaN), null);
});

test("the level nearest the phone's altitude, the walker's own without a good altitude", () => {
  const levels = [137, 133.5, 130]; // a parking deck: top level, middle level, ground
  assert.deepEqual(pickLevel(levels, { altitude: 137.8, accuracy: 5 }), { y: 137, by: 'altitude' });
  assert.deepEqual(pickLevel(levels, { altitude: 129, accuracy: 4 }), { y: 130, by: 'altitude' });
  // poor or missing vertical accuracy: the walker's own level, else nothing (the caller's ground rule)
  assert.deepEqual(pickLevel(levels, { altitude: 137.8, accuracy: 12, current: 133.6 }), { y: 133.5, by: 'current' });
  assert.equal(pickLevel(levels, { altitude: 137.8, accuracy: null }), null);
  assert.equal(pickLevel(levels, { altitude: null, accuracy: 3, current: 120 }), null);
  // altitude noise between two levels keeps the walker where it is; a clear difference moves it
  assert.deepEqual(pickLevel(levels, { altitude: 136.5, accuracy: 4, current: 133.5 }), { y: 133.5, by: 'current' });
  assert.deepEqual(pickLevel(levels, { altitude: 137 + HOLD, accuracy: 4, current: 133.5 }), { y: 137, by: 'altitude' });
  // the phone is in the hand, not on the floor: a user on the ground holding it 1.8 m up stays on the ground
  assert.deepEqual(pickLevel(levels, { altitude: 131.8, accuracy: 0 }), { y: 130, by: 'altitude' });
  assert.equal(pickLevel([], { altitude: 130, accuracy: 3 }), null);
});

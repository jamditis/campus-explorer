import { test } from 'node:test';
import assert from 'node:assert/strict';
import { bearing, isHop, polyline, progress, pointAt, turns, turnWords, nextStep, roundDistance, arrowAngle, arrival, stepsAhead, landmark, rejoin, easeAngle, markerAt, sameStep } from '../viewer/nav-math.js';

const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg}: ${a} vs ${b}`);

// north is -z, east is +x: walk 100 m north, then 50 m east (a right turn), then 30 m north (a left turn)
const L = polyline([[0, 0], [0, -100], [50, -100], [50, -130]]);

test('bearings in the viewer frame', () => {
  near(bearing(0, 0, 0, -1), 0, 1e-9, 'north');
  near(bearing(0, 0, 1, 0), 90, 1e-9, 'east');
  near(bearing(0, 0, 0, 1), 180, 1e-9, 'south');
  near(bearing(0, 0, -1, 0), 270, 1e-9, 'west');
});

test('progress along the line and the distance off it', () => {
  near(L.length, 180, 1e-9, 'length');
  const p = progress(L, 3, -40);
  near(p.s, 40, 1e-9, 's'); near(p.off, 3, 1e-9, 'off'); assert.equal(p.seg, 0);
  near(progress(L, 25, -104, 1, 100).s, 125, 1e-9, 'on the second leg');
  assert.deepEqual(pointAt(L, 110), [10, -100]);
  assert.deepEqual(pointAt(L, 999), [50, -130]);
});

test('progress does not jump back on a route that doubles back', () => {
  // out 50 m east and back 50 m west, 2 m to the side
  const U = polyline([[0, 0], [50, 0], [50, -2], [0, -2]]);
  near(progress(U, 10, -2, 2, 52).s, 52 + 40, 1e-9, 'on the way back');
});

test('noise near a later parallel stretch does not skip ahead', () => {
  // out 100 m north, 4 m east, back 100 m south: a fix 3 m east of the first leg is nearer the return leg
  const P = polyline([[0, 0], [0, -100], [4, -100], [4, 0]]);
  const p = progress(P, 3, -40, 0, 30);
  assert.equal(p.seg, 0); near(p.s, 40, 1e-9, 'still on the way out');
});

test('a right then a left close together are two turns', () => {
  const Z = polyline([[0, 0], [0, -50], [3, -50], [3, -100]]);
  const t = turns(Z);
  assert.equal(t.length, 2); assert.ok(t[0].angle > 0 && t[1].angle < 0);
});

test('turns and their words', () => {
  const t = turns(L);
  assert.equal(t.length, 2);
  near(t[0].s, 100, 1e-9, 'first'); near(t[0].angle, 90, 1e-9, 'right');
  near(t[1].angle, -90, 1e-9, 'left');
  assert.equal(turnWords(90), 'Turn right'); assert.equal(turnWords(-35), 'Slight left'); assert.equal(turnWords(160), 'Sharp right');
});

test('small wiggles are not turns and close bends add up', () => {
  const W = polyline([[0, 0], [0, -50], [3, -100], [3, -150]]);
  assert.equal(turns(W).length, 0);
  // two 45 degree bends 4 m apart make one right turn of 90
  const B = polyline([[0, 0], [0, -50], [2.83, -52.83], [6.83, -52.83], [56.83, -52.83]]);
  const t = turns(B);
  assert.equal(t.length, 1); near(t[0].angle, 90, 0.1, 'merged');
});

test('next step and arrival', () => {
  const t = turns(L);
  assert.deepEqual(nextStep(L, t, 20, 'Hall'), { text: 'Turn right', inM: 80, angle: 90 });
  const end = nextStep(L, t, 160, 'Hall');
  assert.equal(end.text, 'Arrive at Hall'); near(end.inM, 20, 1e-9, 'left');
});

test('distances read in round numbers', () => {
  assert.equal(roundDistance(2), '10 ft');
  assert.equal(roundDistance(47), '150 ft');
  assert.equal(roundDistance(234), '750 ft');
  assert.equal(roundDistance(1260), '0.8 mi');
});

test('the arrow turns from the view toward the route ahead', () => {
  near(arrowAngle(0, 0, 0, -10, 0), 0, 1e-9, 'ahead');
  near(arrowAngle(0, 0, 10, 0, 0), 90, 1e-9, 'to the right');
  near(arrowAngle(0, 0, 0, -10, 90), -90, 1e-9, 'facing east, route north: left');
});

// indoors: floor 1 along z = 0 to a stair at x = 20, a hop to floor 2, then back west over the same line
const floors = polyline([[0, 0, 100], [20, 0, 100], [20, 0.5, 104], [0, 0.5, 104]]);

test('a hop between floors is not walked, not a turn, and floors do not mix', () => {
  assert.equal(isHop(floors.pts, 1), true);
  assert.equal(isHop(floors.pts, 0), false);
  assert.equal(isHop([[0, 0], [1, 0]], 0), false);
  assert.deepEqual(turns(floors), []);
  // on floor 1 at x 5: floor 1, though floor 2's segment lies half a metre away
  near(progress(floors, 5, 0.4, 0, 0, 40, 100).s, 5, 1e-9, 'floor 1');
  // the same spot on floor 2
  near(progress(floors, 5, 0.4, 0, 0, 40, 104).s, floors.at[2] + 15, 1e-9, 'floor 2');
});

test('an event ahead wins over a turn at the same place, and is passed once done', () => {
  const line = polyline([[0, 0], [0, -50], [50, -50]]);
  const list = turns(line);
  const events = [{ s: 49, text: 'Go in to TH', done: false }];
  assert.equal(nextStep(line, list, 0, 'TH 201', events).text, 'Go in to TH');
  events[0].done = true;
  assert.equal(nextStep(line, list, 0, 'TH 201', events).text, 'Turn right');
  assert.equal(nextStep(line, list, 60, 'TH 201', events).text, 'Arrive at TH 201');
});

test('arrival: a mapped door is faced, a guessed or missing one turns to the building; the note names no direction', () => {
  const B = [50, 0];
  assert.deepEqual(arrival(0, 0, 0, -8, { building: B }), { face: [0, -8], note: 'Entrance nearby' });
  assert.deepEqual(arrival(0, 0, 1, 1, { building: B }), { face: null, note: 'Entrance nearby' }, 'at the door: no turn');
  assert.deepEqual(arrival(0, 0, 0, -8, { building: B, turn: false }), { face: null, note: 'Entrance nearby' }, 'Follow me: no turn');
  assert.deepEqual(arrival(0, 0, 0, -8, { building: B, mapped: false }), { face: B, note: '' });
  assert.deepEqual(arrival(0, 0, 0, -8, { building: B, entrance: false }), { face: B, note: '' });
  assert.deepEqual(arrival(0, 0, 0, -8, { building: B, entrance: false, turn: false }), { face: null, note: '' });
});

test('the next step names what stands at the turn, and the step after it is told with it', () => {
  const at = ([x, z]) => landmark([{ name: 'Cole Hall', x: 20, z: -110, r: 15, kind: 'building' }], x, z);
  const two = stepsAhead(L, turns(L), 0, 'Library', [], at);
  assert.equal(two[0].text, 'Turn right by Cole Hall'); near(two[0].inM, 100, 1e-9, 'to the first');
  assert.equal(two[1].text, 'Turn left'); near(two[1].s, 150, 1e-9, 'where the second is');
  assert.deepEqual(stepsAhead(L, turns(L), 120, 'Library', [], at).map(s => s.text), ['Turn left'], 'the arrival is not told as a step after');
  assert.deepEqual(stepsAhead(L, turns(L), 160, 'Library').map(s => s.text), ['Arrive at Library']);
  const lift = { s: 150, text: 'Take the lift to floor 2', done: false };
  assert.deepEqual(stepsAhead(L, turns(L), 0, 'Library', [lift]).map(s => s.text), ['Turn right', 'Take the lift to floor 2']);
  assert.deepEqual(stepsAhead(L, turns(L), 0, 'Library', [{ ...lift, done: true }]).map(s => s.text), ['Turn right', 'Turn left']);
});

test('a turn is told by the nearest building, by a parking lot only when nothing else stands there, never by the goal', () => {
  const hall = { name: 'Hall', x: 0, z: 0, r: 20, kind: 'building' }, lot = { name: 'Lot 60', x: 30, z: 0, r: 25, kind: 'parking' };
  assert.equal(landmark([lot, hall], 25, 0), 'Hall');
  assert.equal(landmark([lot], 25, 0), 'Lot 60');
  assert.equal(landmark([lot, hall], 25, 0, hall), 'Lot 60');
  assert.equal(landmark([lot, hall], 25, 0, { name: 'Room 1, Hall', kind: 'room', building: 'Hall' }), 'Lot 60');
  assert.equal(landmark([hall], 60, 0), null);
});

test('a short cut to a later part of the route is taken as progress; a step aside is not', () => {
  assert.equal(rejoin(L, 20, -50, 45), null, 'on the lawn between');
  near(rejoin(L, 40, -98, 45).s, 140, 1e-9, 'over the lawn to the second stretch');
  assert.equal(rejoin(L, 0, -20, 45), null, 'back where the walker was');
});

test('the arrow turns the short way round and never past its mark', () => {
  near(easeAngle(170, -170, 10), 190, 1e-6, 'through 180, not back through 0');
  let a = 0; for (let i = 0; i < 60; i++) { const b = easeAngle(a, 90, 1 / 60); assert.ok(b >= a && b <= 90); a = b; }
  assert.ok(a > 89.9, 'there within a second');
  assert.equal(easeAngle(20, 80, 0), 20);
});

test('the marker stands on its point in view, and at the side to turn to when it is not', () => {
  assert.deepEqual(markerAt(0, 0, false, 400, 800), { x: 200, y: 400, side: 0 });
  assert.deepEqual(markerAt(3, 0, false, 400, 800), { x: 372, y: 400, side: 1 });
  assert.equal(markerAt(-0.5, 0, true, 400, 800).side, 1, 'behind: a projected point is mirrored');
  assert.equal(markerAt(0, 0.98, false, 400, 800).y, 120, 'under the banner');
  assert.equal(markerAt(0, -0.98, false, 400, 800).y, 620, 'over the walk controls');
  assert.equal(markerAt(0, 0.9, false, 800, 200).y, 100, 'a low screen keeps it in the middle');
  const boxes = [{ left: 12, right: 378, top: 12, bottom: 86 }, { left: 12, right: 142, top: 94, bottom: 224 }, { left: 117, right: 161, top: 199, bottom: 243 }]; // the directions, the small map and its cross
  assert.equal(markerAt(-3, 0.9, false, 390, 844, { boxes }).y, 297, 'at the left side: under the small map and its cross');
  assert.equal(markerAt(3, 0.9, false, 390, 844, { boxes }).y, 140, 'at the right side: under the directions');
  assert.equal(markerAt(160 / 195 - 1, 1 - 140 / 422, false, 390, 844, { boxes }).y, 297, 'on a place in view that the small map covers: under it too');
  assert.equal(markerAt(0.8, 0.2, false, 390, 844, { boxes }).y, 0.4 * 844, 'clear of them it stays on its place');
  assert.equal(markerAt(-3, 0.9, false, 360, 400, { boxes }).y, 220, 'and still over the walk controls');
});

test('two turns with the same words are two steps to tell; one turn seen from nearer is not', () => {
  const at = s => ({ text: 'Slight right', s });
  assert.ok(!sameStep(null, at(800)), 'the first step of a route');
  assert.ok(sameStep(at(800), at(800.0000001)), 'the same turn, some metres on');
  assert.ok(!sameStep(at(800), at(887)), 'the next turn, with the same words');
  assert.ok(!sameStep(at(800), { text: 'Turn left', s: 800 }));
});

test('a corner drawn as a curve is one turn, also with a faint bend the other way in it', () => {
  const at = [[0, 0]], go = (deg, m) => { const [x, z] = at.at(-1), a = deg * Math.PI / 180; at.push([x + Math.cos(a) * m, z + Math.sin(a) * m]); };
  for (const [deg, m] of [[0, 20], [20, 1.5], [45, 1.5], [42, 1], [70, 1.5], [90, 20], [88, 5]]) go(deg, m);
  const told = turns(polyline(at)); assert.equal(told.length, 1); assert.ok(Math.abs(told[0].angle - 90) < 3); assert.ok(Math.abs(told[0].s - 22.75) < 0.1, `at ${told[0].s}`);
});

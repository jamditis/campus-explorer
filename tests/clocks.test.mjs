import test from 'node:test';
import assert from 'node:assert/strict';
import { closeSync, openSync, readdirSync, readFileSync, readSync } from 'node:fs';
import * as THREE from '../vendor/three.module.js';
import { handAngles, handFrom, handTurn, clockPart, stepsAhead } from '../viewer/clocks-math.js';
import { createClocks } from '../viewer/clocks.js';

const DEG = 180 / Math.PI;
/** Both hands in degrees from twelve, clockwise, at an instant. */
const at = iso => { const a = handAngles(new Date(iso)); return [a.hour * DEG, a.minute * DEG]; };
const near = (got, want, by = 1e-9) => got.every((v, i) => Math.abs(v - want[i]) < by);
const ok = (iso, want) => assert.ok(near(at(iso), want), `${iso}: ${at(iso)} is not ${want}`);
const apply = (m, [x, y, z]) => [m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]];

test('the hands stand at the time in Montclair', () => {
  ok('2026-09-22T19:43:00Z', [3 * 30 + 43 / 2, 43 * 6]); // 3:43 pm, summer time
  ok('2026-12-23T20:43:00Z', [3 * 30 + 43 / 2, 43 * 6]); // 3:43 pm, winter time
  ok('2026-12-23T13:00:00Z', [8 * 30, 0]); // 8:00
  ok('2026-06-21T21:25:00Z', [5 * 30 + 12.5, 25 * 6]); // 5:25 pm
});
test('noon and midnight are both hands up', () => {
  ok('2026-12-23T17:00:00Z', [0, 0]); // noon
  ok('2026-12-23T05:00:00Z', [0, 0]); // midnight
  ok('2026-07-04T04:00:00Z', [0, 0]); // midnight in summer time
  ok('2026-12-23T05:30:00Z', [15, 180]); // half past midnight, not half past twenty-four
});
test('the clocks go on an hour in March and back an hour in November', () => {
  ok('2027-03-14T06:59:00Z', [1 * 30 + 29.5, 354]); // 1:59, the last minute of winter time
  ok('2027-03-14T07:00:00Z', [3 * 30, 0]); // 3:00 follows it
  ok('2026-11-01T05:59:00Z', [1 * 30 + 29.5, 354]); // 1:59, the last minute of summer time
  ok('2026-11-01T06:00:00Z', [1 * 30, 0]); // 1:00 again
});
test('the seconds move the hands between the minutes', () => {
  ok('2026-12-23T17:00:30Z', [0.25, 3]);
  ok('2026-12-23T17:59:59Z', [30 - 1 / 120, 360 - 0.1]);
});

test('a hand is read from its extras, in viewer axes, and broken extras are no hand', () => {
  const h = handFrom({ id: 'uh_north', hand: 'hour', centre: [-123.4, 302.2, 176.2], axis: [0, 2, 0] });
  assert.deepEqual(h, { id: 'uh_north', hand: 'hour', centre: [-123.4, 176.2, -302.2], axis: [0, 0, -1] });
  assert.equal(handFrom({ id: 'a', hand: 'minute', centre: [0, 0, 0], axis: [1, 0, 0] }).hand, 'minute');
  for (const e of [null, {}, { id: 'a', hand: 'second', centre: [0, 0, 0], axis: [1, 0, 0] }, { id: '', hand: 'hour', centre: [0, 0, 0], axis: [1, 0, 0] },
    { id: 'a', hand: 'hour', centre: [0, 0], axis: [1, 0, 0] }, { id: 'a', hand: 'hour', centre: [0, 0, 0], axis: [0, 0, 0] }, { id: 'a', hand: 'hour', centre: [0, NaN, 0], axis: [1, 0, 0] }]) assert.equal(handFrom(e), null);
});
test('a hand turns clockwise for the one who reads the dial, about the middle of the dial', () => {
  // a dial that faces north, seen by someone north of it who looks south: their right hand is west
  const north = handFrom({ id: 'n', hand: 'minute', centre: [10, 20, 100], axis: [0, 1, 0] }), up = [10, 101, -20];
  assert.ok(near(apply(handTurn(north, 0), up), up));
  assert.ok(near(apply(handTurn(north, Math.PI / 2), up), [9, 100, -20])); // a quarter past: west
  assert.ok(near(apply(handTurn(north, Math.PI), up), [10, 99, -20]));
  assert.ok(near(apply(handTurn(north, 1.5 * Math.PI), up), [11, 100, -20])); // a quarter to: east
  assert.ok(near(apply(handTurn(north, 2), [10, 100, -20]), [10, 100, -20]), 'the middle stays');
  // one that faces east, read from the east: right is north
  const east = handFrom({ id: 'e', hand: 'minute', centre: [0, 0, 0], axis: [1, 0, 0] });
  assert.ok(near(apply(handTurn(east, Math.PI / 2), [0, 1, 0]), [0, 0, -1]));
  // what stands in front of the dial stays as far in front of it
  assert.ok(near(apply(handTurn(east, 1), [0.2, 1, 0]), [0.2, Math.cos(1), -Math.sin(1)]));
});
test('dials and hands are known by their names', () => {
  assert.equal(clockPart('CLOCK_uh_north_hour'), 'hand');
  assert.equal(clockPart('SW_clock_uh_north_dial_UNVERIFIED'), 'dial');
  assert.equal(clockPart('SW_clock_njt_north_dial_UNVERIFIED_1'), 'dial');
  for (const n of ['', undefined, 'DOOR_ccom_main_1', 'SW_ground_core', 'KH_NJT_clock_tower_lidar_footprint', 'O_CLOCK_x']) { assert.equal(clockPart(n), null); assert.equal(stepsAhead(n), 0); }
});
test('from afar the dial is drawn ahead of its wall, the hour hand ahead of the dial, the minute hand ahead of both', () => {
  const [dial, hour, minute] = ['SW_clock_uh_north_dial_UNVERIFIED', 'CLOCK_uh_north_hour', 'CLOCK_uh_north_minute'].map(stepsAhead);
  assert.ok(0 < dial && dial < hour && hour < minute);
});

/** The app as clocks.js sees it; `asked` counts the pictures it asked for. */
function stage(iso) {
  const on = new Map(), a = {
    time: { date: new Date(iso) }, asked: 0, on(k, f) { (on.get(k) ?? on.set(k, []).get(k)).push(f); }, emit(k, d) { for (const f of on.get(k) ?? []) f(d); },
    invalidate() { a.asked++; }, listens: k => on.has(k),
    at(t) { a.time = { date: new Date(t) }; a.emit('sun', { date: a.time.date }); },
  };
  a.clocks = createClocks(a);
  return a;
}
/** A tile with one clock that faces east with its middle at (5, 20, -3) in viewer axes: in a group off the origin, half size, as a packed tile may be. */
function tile() {
  const root = new THREE.Group(), group = new THREE.Group(), hands = {};
  group.position.set(5, 0, 7); group.scale.setScalar(0.5); root.add(group);
  for (const hand of ['hour', 'minute']) {
    const o = hands[hand] = new THREE.Mesh(); o.name = `CLOCK_uh_east_${hand}`; o.position.set(0, 40, -20); group.add(o);
    o.userData.clock = { id: 'uh_east', hand, centre: [5, 3, 20], axis: [1, 0, 0] };
  }
  const dial = new THREE.Mesh(); dial.name = 'SW_clock_uh_east_dial_UNVERIFIED'; group.add(dial);
  return { root, hands, dial };
}
/** Where a hand's tip (up, a metre from the middle at twelve) stands: [to the reader's right, up], from the middle of the dial. */
const tip = o => { const v = new THREE.Vector3(0, 2, 0).applyMatrix4(o.matrixWorld); assert.ok(Math.abs(v.x - 5) < 1e-6, 'it stays in its plane'); return [-3 - v.z, v.y - 20]; };
const points = (o, deg) => near(tip(o), [Math.sin(deg / DEG), Math.cos(deg / DEG)], 1e-6);

test('a clock shows the time of the campus when its tile arrives, and goes on with it', () => {
  const a = stage('2026-12-23T20:43:00Z'), { root, hands } = tile(); // 3:43 pm
  a.emit('tile', { tile: { root } });
  assert.equal(a.clocks.count, 1);
  assert.ok(points(hands.hour, 111.5) && points(hands.minute, 258));
  a.at('2026-12-23T13:00:00Z'); assert.ok(points(hands.hour, 240) && points(hands.minute, 0)); // 8:00
  a.at('2026-12-23T17:00:00Z'); assert.ok(points(hands.hour, 0) && points(hands.minute, 0)); // noon
  a.at('2026-06-21T21:25:00Z'); assert.ok(points(hands.hour, 162.5) && points(hands.minute, 150)); // 5:25 pm, summer time
});
test('it asks for a picture only when a hand moved, and does nothing between', () => {
  const a = stage('2026-12-23T20:43:00Z'), { root } = tile();
  a.at('2026-12-23T20:44:00Z'); assert.equal(a.asked, 0, 'no clock in memory');
  a.emit('tile', { tile: { root } }); assert.equal(a.asked, 0, 'the tile that arrives asks for its own');
  a.at('2026-12-23T20:44:00Z'); assert.equal(a.asked, 0, 'the same time again');
  a.at('2026-12-24T20:44:00Z'); assert.equal(a.asked, 0, 'the same time on another day');
  a.at('2026-12-24T20:45:00Z'); assert.equal(a.asked, 1);
  assert.ok(!a.listens('frame') && !a.listens('drawn'), 'nothing per frame');
});
test('a tile that leaves takes its hands along, and comes back on time', () => {
  const a = stage('2026-12-23T20:43:00Z'), { root, hands } = tile();
  a.emit('tile', { tile: { root } }); a.clocks.forget(root); assert.equal(a.clocks.count, 0);
  a.at('2026-12-23T13:00:00Z'); assert.equal(a.asked, 0); assert.ok(points(hands.minute, 258), 'it is let go where it stood');
  const again = tile(); a.emit('tile', { tile: { root: again.root } }); assert.ok(points(again.hands.hour, 240) && points(again.hands.minute, 0));
  a.emit('scene:start'); assert.equal(a.clocks.count, 0);
});
test('a tile that leaves does not stop the clocks of the others', () => {
  const a = stage('2026-12-23T20:43:00Z'), one = tile(), two = tile();
  for (const t of [one, two]) a.emit('tile', { tile: { root: t.root } });
  a.clocks.forget(one.root); a.at('2026-12-23T13:00:00Z');
  assert.ok(points(one.hands.hour, 111.5) && points(two.hands.hour, 240) && points(two.hands.minute, 0));
});
test('a tile without clocks, and a hand with broken extras, are left alone', () => {
  const a = stage('2026-12-23T20:43:00Z'), { root, hands } = tile(); hands.hour.userData.clock = { id: 'uh_east' };
  a.emit('tile', { tile: { root: new THREE.Group() } }); assert.equal(a.clocks.count, 0);
  a.emit('tile', { tile: { root } }); assert.ok(points(hands.hour, 0) && points(hands.minute, 258));
});

/** The box round a node's own mesh in viewer axes, from the extent that its POSITION accessors state. */
function boxOf(g, i) {
  const m = new THREE.Matrix4(), box = new THREE.Box3();
  for (let k = i; k >= 0; k = g.nodes.findIndex(n => n.children?.includes(k))) {
    const { matrix, translation: t = [0, 0, 0], rotation: r = [0, 0, 0, 1], scale: s = [1, 1, 1] } = g.nodes[k];
    m.premultiply(matrix ? new THREE.Matrix4().fromArray(matrix) : new THREE.Matrix4().compose(new THREE.Vector3(...t), new THREE.Quaternion(...r), new THREE.Vector3(...s)));
  }
  for (const p of g.meshes[g.nodes[i].mesh]?.primitives ?? []) {
    const { min, max, componentType, normalized } = g.accessors[p.attributes.POSITION], unit = normalized ? { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 }[componentType] : 1;
    box.union(new THREE.Box3(new THREE.Vector3(...min).divideScalar(unit), new THREE.Vector3(...max).divideScalar(unit)).applyMatrix4(m));
  }
  return box;
}
/** The JSON part of a GLB file. */
function glbJson(url) {
  const fd = openSync(url), head = Buffer.alloc(20);
  try {
    readSync(fd, head, 0, 20, 0);
    const json = Buffer.alloc(head.readUInt32LE(12)); readSync(fd, json, 0, json.length, 20);
    return JSON.parse(json);
  } finally { closeSync(fd); }
}
test('the published tiles hold one pair of hands for every clock in the plan, where the plan puts it', () => {
  const dir = new URL('../models/main/', import.meta.url), found = {}, dials = [];
  for (const f of readdirSync(dir)) if (f.endsWith('.glb')) {
    const g = glbJson(new URL(f, dir));
    (g.nodes ?? []).forEach((n, i) => {
      if (clockPart(n.name) === 'hand') (found[n.name] ??= []).push({ e: n.extras?.clock, box: boxOf(g, i) });
      if (clockPart(n.name) === 'dial') dials.push(boxOf(g, i));
    });
  }
  const { buildings } = JSON.parse(readFileSync(new URL('../blender/scripted/clocks/footprint.json', import.meta.url), 'utf8'));
  assert.deepEqual(Object.keys(found).sort(), buildings.flatMap(b => [`CLOCK_${b.name}_hour`, `CLOCK_${b.name}_minute`]).sort());
  const up = new THREE.Vector3(0, 1, 0), size = {};
  for (const b of buildings) for (const hand of ['hour', 'minute']) {
    const [{ e, box }, ...more] = found[`CLOCK_${b.name}_${hand}`]; assert.equal(more.length, 0);
    const h = handFrom(e), a = b.facing / DEG; assert.ok(h, `${b.name} ${hand} has usable extras`);
    assert.equal(h.id, b.name); assert.equal(h.hand, hand);
    assert.ok(near(h.centre, [b.centre[0], b.centre[2], -b.centre[1]], 1e-3), `${b.name} ${hand}: the middle of the dial`);
    assert.ok(near(h.axis, [Math.sin(a), 0, -Math.cos(a)], 1e-5), `${b.name} ${hand}: the way it faces`);
    // the hand as it was modelled: at twelve, even about its axis, its long end up, in front of the wall
    const c = new THREE.Vector3(...h.centre), n = new THREE.Vector3(...h.axis), right = new THREE.Vector3().crossVectors(up, n), mid = box.getCenter(new THREE.Vector3()).sub(c);
    assert.ok(Math.abs(mid.dot(right)) < 1e-3, `${b.name} ${hand}: even about its axis`);
    size[`${b.name} ${hand}`] = { tip: (box.max.y - c.y) / b.radius, tail: (c.y - box.min.y) / b.radius, off: mid.dot(n) };
    assert.ok(dials.some(d => [-1, 1].every(s => d.containsPoint(c.clone().addScaledVector(right, s * b.radius * 0.99)) && d.containsPoint(c.clone().addScaledVector(up, s * b.radius * 0.99)))), `${b.name}: a dial behind the hands`);
  }
  for (const { name } of buildings) {
    const hour = size[`${name} hour`], minute = size[`${name} minute`];
    assert.ok(0.5 < hour.tip && hour.tip < 0.65 && 0.75 < minute.tip && minute.tip < 0.95, `${name}: the minute hand is the long one`);
    assert.ok([hour, minute].every(h => 0.1 < h.tail && h.tail < 0.35), `${name}: a short tail`);
    assert.ok(0.05 < hour.off && hour.off + 0.02 < minute.off && minute.off < 0.3, `${name}: hour hand and minute hand one before the other, out of the wall`);
  }
});

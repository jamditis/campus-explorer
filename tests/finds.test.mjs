import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { MOMENTS, parseFinds, findAt, nearestDistance, bellPartials, hawkPose, duskLevel, midiHz, practiceNotes, clusterTops, rockPaint, rockPoint, rockShape, totemParts, montclairClock, nextTrain, clockText, railHoliday, LEAVE, LEAVE_MAX, SWITCH } from '../viewer/finds-math.js';

const a = { id: 'a', x: 0, z: 0, r: 10, moment: 'piano' };
const b = { id: 'b', x: 100, z: 0, r: 20, moment: 'bell' };

test('parseFinds keeps the places that have a spot, a radius and a moment the viewer knows', () => {
  const out = parseFinds({ finds: [a, b, { ...a }, { ...a, id: 'c', x: null }, { ...a, id: 'd', r: 0 }, { ...a, id: 'e', moment: 'fireworks' }, { ...a, id: 'f', moment: undefined }] });
  assert.deepEqual(out, [{ id: 'a', x: 0, z: 0, r: 10, moment: 'piano' }, { id: 'b', x: 100, z: 0, r: 20, moment: 'bell' }]);
  assert.deepEqual(parseFinds(null), []);
});

test('findAt hands over to a nearer find: Chapin from Cole Hall, the red hawk statue inside Cole Hall\'s circle', () => {
  const mk = (id, x, z, r) => ({ id, x, z, r, moment: 'bell' });
  const finds = parseFinds({ finds: [mk('cole', -113, 95, 70), mk('chapin', -193, 189, 65), mk('statue', -175, 112, 22)] });
  const [cole, chapin, statue] = finds;
  // near Chapin's door
  const door = [-162, 152]; // 75 m from Cole (inside its leave distance), 48 m from Chapin
  assert.ok(Math.hypot(door[0] - cole.x, door[1] - cole.z) < cole.r + LEAVE_MAX);
  assert.equal(findAt(finds, ...door, cole), chapin);
  // the statue stands 64 m from Cole's centre, inside its circle: met at its spot while Cole is up
  assert.equal(findAt(finds, -175, 112, cole), statue);
  // inside both circles and about as near in radii: the current one stays (no flicker)
  const mid = [-154, 144], kc = Math.hypot(mid[0] - cole.x, mid[1] - cole.z) / cole.r, kh = Math.hypot(mid[0] - chapin.x, mid[1] - chapin.z) / chapin.r;
  assert.ok(Math.abs(kc - kh) < SWITCH, `${kc} ${kh}`);
  assert.equal(findAt(finds, ...mid, cole), cole);
  assert.equal(findAt(finds, ...mid, chapin), chapin);
});

test('findAt meets a find inside its radius and keeps it until LEAVE times as far', () => {
  const finds = parseFinds({ finds: [a, b] });
  assert.equal(findAt(finds, 50, 0), null);
  const at = findAt(finds, 5, 0);
  assert.equal(at.id, 'a');
  assert.equal(findAt(finds, 10 * LEAVE - 0.1, 0, at), at);
  assert.equal(findAt(finds, 10 * LEAVE + 0.1, 0, at), null);
  // a wide find is left LEAVE_MAX past its radius, not 40 % past it
  const wide = parseFinds({ finds: [{ ...finds[0], id: 'wide', r: 70 }] });
  assert.equal(findAt(wide, 70 + LEAVE_MAX - 0.1, 0, wide[0]), wide[0]);
  assert.equal(findAt(wide, 70 + LEAVE_MAX + 0.1, 0, wide[0]), null);
  assert.equal(findAt(finds, 85, 0).id, 'b');
});

test('nearestDistance is the gap to the nearest radius, never below zero', () => {
  const finds = parseFinds({ finds: [a, b] });
  assert.equal(nearestDistance(finds, 50, 0), 30);
  assert.equal(nearestDistance(finds, 0, 0), 0);
  assert.equal(nearestDistance([], 0, 0), Infinity);
});

test('bellPartials are positive, with the hum an octave under the prime', () => {
  const p = bellPartials(220);
  assert.equal(p[0].f, 110);
  assert.ok(p.every(x => x.f > 0 && x.gain > 0 && x.decay > 0));
});

test('hawkPose circles at its radius and turns the nose along the path', () => {
  for (const t of [0, 3, 11]) {
    const h = hawkPose(t, { radius: 40, period: 26 }), h2 = hawkPose(t + 0.01, { radius: 40, period: 26 });
    assert.ok(Math.abs(Math.hypot(h.x, h.z) - 40) < 1e-9);
    // the nose (-z turned by yaw about y) points where the bird goes next
    const nx = -Math.sin(h.yaw), nz = -Math.cos(h.yaw), dx = h2.x - h.x, dz = h2.z - h.z;
    assert.ok((nx * dx + nz * dz) / Math.hypot(dx, dz) > 0.999);
  }
});

test('hawkPose starts at its phase angle', () => {
  const h = hawkPose(0, { radius: 50, phase: Math.PI / 2 });
  assert.ok(Math.abs(h.x) < 1e-9 && Math.abs(h.z - 50) < 1e-9);
});

test('duskLevel: off by day, on at night, eased through dusk', () => {
  assert.equal(duskLevel(30), 0); assert.equal(duskLevel(4), 0);
  assert.equal(duskLevel(-2), 1); assert.equal(duskLevel(-20), 1);
  assert.ok(Math.abs(duskLevel(1) - 0.5) < 1e-9);
});

test('midiHz: A4 is 440 Hz and an octave doubles', () => {
  assert.equal(midiHz(69), 440); assert.ok(Math.abs(midiHz(81) - 880) < 1e-9);
});

test('practiceNotes: every run is playable notes in a piano middle range', () => {
  for (let i = 0; i < 18; i++) {
    const n = practiceNotes(i);
    assert.ok(n.length >= 8, `run ${i}`);
    for (const [m, d, v] of n) assert.ok(m >= 48 && m <= 84 && d > 0 && v >= 0 && v <= 1, `run ${i}`);
  }
  assert.notDeepEqual(practiceNotes(0), practiceNotes(3)); // the key moves on
});

test('clusterTops: one head per pole, at the top band only', () => {
  const pole = (x, z, top) => [[x, 0, z], [x, top - 5, z], [x - 0.5, top, z], [x + 0.5, top - 0.4, z]];
  const heads = clusterTops([...pole(0, 0, 20), ...pole(30, 0, 22)], { band: 1, radius: 3 });
  assert.equal(heads.length, 2);
  const h = heads.find(p => p[0] > 10);
  assert.ok(Math.abs(h[1] - 21.8) < 1e-9 && Math.abs(h[0] - 30) < 1e-9);
});

test('rockShape: the same rock every time, larger words make larger rocks, and none is a ball', () => {
  assert.deepEqual(rockShape(7, 'small'), rockShape(7, 'small'));
  assert.ok(rockShape(3, 'large').w > rockShape(3, 'small').w);
  for (let id = 1; id < 90; id++) for (const size of ['small', 'medium', 'large']) {
    const s = rockShape(id, size), dirs = [];
    for (let k = 0; k < 400; k++) { const y = 1 - (k + 0.5) / 200, q = Math.sqrt(1 - y * y), t = k * 2.39996; dirs.push([q * Math.cos(t), y, q * Math.sin(t)]); }
    const pts = dirs.map(v => rockPoint(s, v)), top = Math.max(...pts.map(p => p.at[1])), low = Math.min(...pts.map(p => p.at[1])), wide = Math.max(...pts.map(p => Math.abs(p.at[0])));
    assert.ok(top > 0.7 * s.h && top < 1.15 * s.h && wide > 0.36 * s.w && wide < 0.72 * s.w, `rock ${id} ${size} ${top / s.h} ${wide / s.w}`);
    assert.ok(low < -0.25 * s.h && low > -0.5 * s.h, `rock ${id}: its foot is in the ground`);
    assert.ok(pts.every((p, i) => p.normal[0] * dirs[i][0] + p.normal[1] * dirs[i][1] + p.normal[2] * dirs[i][2] > 0), 'every normal points out');
    // flat faces: a third of the skin or more looks almost the way one of its faces does
    const M = s.faces.map(([[a, b, c]]) => { const n = [a / (s.w / 2), b / s.h, c / (s.d / 2)], l = Math.hypot(...n); return n.map(v => v / l); });
    const flat = pts.filter(p => M.some(m => m[0] * p.normal[0] + m[1] * p.normal[1] + m[2] * p.normal[2] > 0.985)).length;
    assert.ok(flat > pts.length / 3, `rock ${id}: ${flat} of ${pts.length} on flat faces`);
  }
});

test('rockPaint: bare stone at the foot, paint over most of the rest', () => {
  let painted = 0, n = 0;
  for (let id = 1; id < 60; id++) for (let k = 0; k < 60; k++) {
    const v = [Math.cos(k), 0.5, Math.sin(k)]; assert.ok(rockPaint(id, v, -0.2) < 0.01); painted += rockPaint(id, v, 0.6) > 0.5; n++;
  }
  assert.ok(painted > 0.75 * n && painted < n, `${painted} of ${n}`);
});

test('totemParts: the figure stands 120 inches over its plinth', () => {
  const parts = totemParts(), top = p => p.at[1] + (p.size ? p.size[1] / 2 : 0);
  const plinth = parts.find(p => p.colour === '#18181a'), figure = Math.max(...parts.filter(p => p.kind === 'box' && p.colour === '#b8402d').map(top));
  assert.ok(Math.abs(figure - top(plinth) - 3.048) < 0.03, `${figure - top(plinth)}`);
});

test('nextTrain: the next weekday train, late trains after midnight, nothing on weekends', () => {
  const tt = { east: [280, 400], west: [1146, 1524] }; // 4:40 AM, 6:40 AM; 7:06 PM, 1:24 AM after midnight
  assert.deepEqual(nextTrain(tt, { day: 1, minute: 390 }), { dir: 'east', wait: 10, clock: 400, days: 0 });
  // Saturday 1:00 AM: Friday night's last train still runs
  assert.deepEqual(nextTrain(tt, { day: 6, minute: 60 }), { dir: 'west', wait: 24, clock: 84, days: 0 });
  // Saturday noon: nothing until Monday's first train
  const n = nextTrain(tt, { day: 6, minute: 720 });
  assert.equal(n.days, 2); assert.equal(n.clock, 280);
  // on a weekend day the weekday timetable is not shown, but Friday night's late train still is
  // Friday after the last train: Monday's first
  assert.equal(nextTrain({ east: [], west: [] }, { day: 1, minute: 0 }), null);
});

test('railHoliday and the timetable on major holidays', () => {
  for (const d of ['2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2026-04-03', '2027-05-31', '2027-07-04', '2027-09-06', '2027-10-11', '2027-11-11', '2027-11-25', '2027-11-26', '2026-11-27', '2026-12-25']) assert.ok(railHoliday(d), d);
  for (const d of ['2026-12-24', '2027-01-11', '2027-03-25', '2027-03-29', '2027-05-24', '2027-09-13', '2027-10-04', '2027-11-18', '2027-11-19', '2027-12-03']) assert.ok(!railHoliday(d), d);
  const tt = { east: [280, 400], west: [1146, 1524] };
  // Thursday Dec 24 2026, 8 PM; Christmas is the Friday
  const eve = nextTrain(tt, { day: 4, minute: 1200, date: '2026-12-24' });
  assert.equal(eve.days, 1); assert.equal(eve.clock, 84); // Thursday's late train, after midnight, still runs
  const later = nextTrain(tt, { day: 5, minute: 120, date: '2026-12-25' });
  assert.equal(later.days, 3); assert.equal(later.clock, 280); // Monday Dec 28
});

test('clockText and montclairClock read Montclair time', () => {
  assert.deepEqual([0, 59, 720, 1439].map(clockText), ['12:00 AM', '12:59 AM', '12:00 PM', '11:59 PM']);
  // 18 December 2026, 23:30 UTC is 6:30 PM on a Friday in Montclair (EST)
  assert.deepEqual(montclairClock(new Date(Date.UTC(2026, 11, 18, 23, 30))), { day: 5, minute: 18 * 60 + 30, date: '2026-12-18' });
});

test('finds.json: every place stands on campus with its source, and the station has its timetable', () => {
  const json = JSON.parse(readFileSync(new URL('../viewer/finds.json', import.meta.url), 'utf8'));
  assert.deepEqual(parseFinds(json).map(f => f.moment).sort(), [...MOMENTS].sort(), 'one place for each moment');
  for (const f of json.finds) {
    assert.ok(Math.abs(f.x) < 1500 && Math.abs(f.z) < 1500, f.id);
    assert.ok(f.why && f.sources.length && f.sources.every(s => s.startsWith('https://')), `${f.id}: a reason and its source`);
    assert.ok(!('title' in f || 'text' in f || 'hint' in f), `${f.id}: no notes`);
  }
  for (const r of json.art.rocks) assert.ok(Math.abs(r.x) < 1500 && Math.abs(r.z) < 1500 && /^#[0-9a-f]{6}$|^$/.test(r.colour ?? ''), `rock ${r.id}`);
  const { timetable } = json.finds.find(f => f.id === 'station');
  assert.equal(timetable.east.length, 30); assert.equal(timetable.west.length, 34);
});

test('no picture button, plaque or notebook is left in the page', () => {
  const read = f => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');
  for (const f of ['index.html', 'style.css', 'app.js', 'viewer/ui.js', 'viewer/finds.js']) assert.doesNotMatch(read(f), /tool-photo|KeyP\b|finds-(plaque|notebook|notes)|getElementById\('finds'\)/, f);
});


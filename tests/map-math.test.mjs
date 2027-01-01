import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { COLOURS, drawnSpan, mapView, turnOf, atRim, inRound, middle, within, wallAway, outlines, room, iconOf } from '../viewer/map-math.js';

const near = (a, b, tol = 1e-6) => a.forEach((v, i) => assert.ok(Math.abs(v - b[i]) < tol, `${a} is not ${b}`));
const D = Math.PI / 180, STAND = 0.64;
/** The map of someone at (x, z) who looks `deg` clockwise from north. */
const turned = (deg, o = {}) => mapView({ x: 0, z: 0, span: 200, w: 400, h: 400, turn: turnOf(deg * D, false), ay: STAND, ...o });

test('the map stops zooming out', () => {
  assert.equal(drawnSpan('walk', 5000), 200);
  assert.equal(drawnSpan('orbit', 100), 260);
  assert.equal(drawnSpan('orbit', 1e6), 900);
  assert.equal(drawnSpan('orbit', NaN), 260);
});

test('whatever way someone looks, what is ahead is over them on the map, and what is to their right is right of them', () => {
  for (const deg of [0, 37, 90, 180, 269.5, 331, -45, 725]) {
    const v = turned(deg), a = deg * D, ahead = [Math.sin(a) * 50, -Math.cos(a) * 50], right = [Math.cos(a) * 50, Math.sin(a) * 50];
    near(v.to(...ahead), [200, 400 * STAND - 100]); near(v.to(...right), [300, 400 * STAND]);
  }
  near(turned(90).to(0, -50), [100, 256]); // looking east, north is to the left
});

test('with reduced motion north stays up', () => {
  assert.equal(turnOf(2, true), 0); near(mapView({ x: 0, z: 0, span: 200, w: 400, h: 400, turn: turnOf(2, true) }).to(0, -50), [200, 100]);
});

test('a click finds the ground that is drawn there, by the function and by the matrix of the canvas, at every turn', () => {
  for (const deg of [0, 45, 133, 270, 359]) {
    const v = turned(deg, { x: 497, z: 6525 }), [u, w] = v.to(520, 6480), p = v.from(u, w), [a, b, c, d, e, f] = v.matrix;
    near([p.x, p.z], [520, 6480]); near([a * 520 + c * 6480 + e, b * 520 + d * 6480 + f], [u, w]);
    near(v.to(497, 6525), [200, 256]);
    const [x0, z0, x1, z1] = v.bounds; for (const [cu, cv] of [[0, 0], [400, 0], [0, 400], [400, 400]]) { const q = v.from(cu, cv); assert.ok(q.x >= x0 && q.x <= x1 && q.z >= z0 && q.z <= z1); }
  }
});

test('a station outside stands at the rim, in the direction in which it lies from the visitor', () => {
  const station = [-640, 230];
  for (const deg of [0, 80, 200, 331]) {
    const v = turned(deg), e = atRim(v.to(...station), v, 17);
    assert.ok(e.out); near([Math.hypot(e.u - 200, e.v - 200)], [183]);
    const bearing = Math.atan2(station[0], -station[1]), onMap = Math.atan2(e.u - v.ox, -(e.v - v.oy)), off = (onMap - bearing + deg * D) / (2 * Math.PI);
    near([off - Math.round(off)], [0]); near([Math.cos(e.angle), Math.sin(e.angle)], [Math.sin(onMap), -Math.cos(onMap)]);
  }
  const v = turned(80); assert.deepEqual(atRim([210, 190], v, 17), { u: 210, v: 190, out: false, angle: 0 });
});

test('a name lies whole in the circle, not in its box', () => {
  const v = { w: 400, h: 400 };
  assert.ok(inRound([150, 340, 250, 360], v)); assert.equal(inRound([10, 340, 390, 360], v), false); assert.equal(inRound([150, 340, 250, 360], v, 60), false);
});

test('a walker is at a building within its walls and near them', () => {
  const ell = [[0, 0], [20, 0], [20, 10], [10, 10], [10, 30], [0, 30]];
  assert.ok(within(ell, 5, 25)); assert.equal(within(ell, 15, 25), false);
  assert.equal(wallAway(ell, 5, 5), 0); near([wallAway(ell, 15, 25), wallAway(ell, 23, 14)], [5, 5]);
});

test('each room of the list stands in a building of its place\'s map, which gets the mark', () => {
  const read = f => JSON.parse(readFileSync(new URL(`../viewer/${f}.json`, import.meta.url), 'utf8')), { rooms } = read('smallrooms'); assert.ok(rooms.length > 0);
  for (const { id, place, ring } of rooms) {
    const blocks = read(`map-${place}`).buildings.map(([, , line]) => { const out = []; let x = 0, z = 0; for (let i = 0; i < line.length; i += 2) { x += line[i]; z += line[i + 1]; out.push([x / 4, z / 4]); } return out; });
    assert.equal(blocks.filter(b => within(b, ...middle(ring))).length, 1, id);
  }
});

test('signs do not lie on each other, and one without room takes none', () => {
  const r = room(); assert.ok(r.take([0, 0, 10, 10])); assert.equal(r.take([20, 0, 30, 10], [5, 5, 8, 8]), false); assert.ok(r.take([20, 0, 30, 10]));
});

test('known places have a picture and plain halls none', () => {
  const of = (name, kind = 'building') => iconOf({ name, kind });
  assert.equal(of('Sprague Library'), 'book'); assert.equal(of('Bloomfield', 'station'), 'train'); assert.equal(of('Red Hawk Diner'), 'food');
  assert.equal(of('Field House'), 'ball'); assert.equal(of('Bloomfield Presbyterian Church'), null, 'the town is no field'); assert.equal(of('Bloomfield College Gymnasium'), 'ball');
  assert.equal(of('Blanton Hall'), null); assert.equal(of('Police station'), null, 'no train stops there');
});

// WCAG 2 contrast of two colours #rrggbb
const light = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16) / 255).map(v => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)).reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
const contrast = (a, b) => { const [x, y] = [light(a), light(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

test('the arrow, the blocks, the streets, the names and the pictures stand out by day and by night', () => {
  const css = readFileSync(new URL('../style.css', import.meta.url), 'utf8');
  for (const [name, rule] of [['day', /\n\.hud-arrow\{fill:(#\w{6});stroke:(#\w{3,6})/], ['night', /\n\.hud\[data-light=night\] \.hud-arrow\{fill:(#\w{6});stroke:(#\w{3,6})/]]) {
    const C = COLOURS[name], [, fill, line] = css.match(rule), rim = line.length === 4 ? line.replace(/\w/g, '$&$&') : line, land = [C.ground, C.campus, ...C.green];
    for (const g of land) assert.ok(contrast(fill, g) >= 3, `${name}: arrow on ${g} ${contrast(fill, g)}`);
    assert.ok(contrast(fill, rim) >= 3, `${name}: arrow and its rim`);
    for (const g of [C.own, C.other, C.road, C.main, C.water, C.walk]) assert.ok(Math.max(contrast(fill, g), contrast(rim, g)) >= 3, `${name}: arrow or rim on ${g}`);
    assert.ok(contrast(C.own, C.campus) >= 3, `${name}: a building ${contrast(C.own, C.campus)}`);
    for (const g of [C.ground, C.campus]) assert.ok(Math.max(contrast(C.road, g), contrast(C.edge, g)) >= 3, `${name}: a street on ${g}`);
    assert.ok(contrast(C.text, C.halo) >= 4.5 && contrast(C.icon, C.iconInk) >= 4.5 && contrast(C.icon, C.halo) >= 3, `${name}: names and pictures`);
  }
});

test('a building whose point is just outside its outline still has one, and no place takes the outline of another', () => {
  const square = (x, z) => [[x, z], [x + 20, z], [x + 20, z + 20], [x, z + 20]], a = square(0, 0), b = square(24, 0);
  const at = (name, x, z, kind = 'building') => ({ name, kind, x, z }), of = places => outlines(places, [a, b]).map(f => [f.p.name, f.ring === a ? 'a' : 'b']);
  assert.deepEqual(of([at('in', 10, 10), at('beside', 22, 10)]), [['in', 'a'], ['beside', 'b']]);
  assert.deepEqual(of([at('in', 10, 10), at('pumps', 10, 22)]), [['in', 'a']]);
  assert.deepEqual(of([at('lawn', -3, 10, 'landmark'), at('far', 10, 40)]), []);
});

test('in the data, buildings with a point just outside their outline have their own', () => {
  const read = f => JSON.parse(readFileSync(new URL(`../viewer/${f}.json`, import.meta.url)));
  const rings = data => data.buildings.filter(([own]) => own).map(([, , line]) => { let x = 0, z = 0; const out = []; for (let i = 0; i < line.length; i += 2) out.push([(x += line[i]) / 4, (z += line[i + 1]) / 4]); return out; });
  for (const [map, list, names] of [['map-campus', 'places', ['Machuga Heights']], ['map-bloomfield', 'bloomfield', ['Bloomfield Presbyterian Church', 'Ridgewood Avenue School']]]) {
    const found = outlines(read(list).places, rings(read(map)));
    for (const name of names) assert.ok(found.some(f => f.p.name === name), name);
    assert.ok(!found.some(f => f.p.name === 'Fuel Pumps'));
  }
});
